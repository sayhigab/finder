"""Offline apparent-colour/documentary comparison, never character or species inference."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_parts as p
from . import source_photo_registry as r
from . import source_photo_retrieval as s
from . import taxonomic_context as c

OBS_SCHEMA = "finder-source-photo-documentary-observations-v1"
MAP_SCHEMA = "finder-source-photo-documentary-mapping-v1"
RESULT_SCHEMA = "finder-source-photo-documentary-comparison-v1"
CHARACTERS = {"caudal_posterior_margin_colour": "caudal_posterior", "dorsal_margin_colour": "dorsal_margin"}
COLOURS = ("warm_yellow_orange", "light_blue_white", "other", "unknown")
MODALITIES = ("lateral", "extended_lateral")
MAX_BYTES = 2 * 1024 * 1024
MAX_OBSERVATIONS = 512
MAX_TAXA = 32
MAX_MAP = 2048


def appearance(readings, w, height):
    if readings is None:
        return "unknown", "unknown"
    if not isinstance(readings, list) or len(readings) != 2:
        r.fail("Exactly two colour declarations or null required")
    geometry = []
    for read in readings:
        r.keys(read, ("reviewer", "visibility", "visible_label_or_marker", "box", "appearance",
                      "illumination_uncertain", "acquisition_uncertain"))
        box = read["box"]
        if (not r.text(read["reviewer"], 120) or read["visibility"] not in ("observable", "unobservable", "indeterminate")
                or not (type(read["visible_label_or_marker"]) is bool or read["visible_label_or_marker"] == "uncertain")
                or read["appearance"] not in COLOURS or type(read["illumination_uncertain"]) is not bool
                or type(read["acquisition_uncertain"]) is not bool
                or (box is not None and (not isinstance(box, list) or len(box) != 4 or any(type(x) is not int for x in box)
                    or not 0 <= box[0] < box[2] <= 1000 or not 0 <= box[1] < box[3] <= 1000))):
            r.fail("Invalid apparent colour declaration")
        geometry.append({key: read[key] for key in ("reviewer", "visibility", "visible_label_or_marker", "box")})
    union = p.region_box(geometry)
    if union is None or w is None or readings[0]["appearance"] != readings[1]["appearance"]:
        return "unknown", "unknown"
    x0, y0, x1, y1 = union
    # Exactly the existing outward-rounded regional pixel floor; declared
    # dimensions only, no photo read and no proof of actual region geometry.
    if (x1*w+999)//1000 - x0*w//1000 < 50 or (y1*height+999)//1000 - y0*height//1000 < 30:
        return "unknown", "unknown"
    agreed = readings[0]["appearance"]
    comparable = "unknown" if any(read["illumination_uncertain"] or read["acquisition_uncertain"] for read in readings) else agreed
    return agreed, comparable


def observations(raw):
    obj = h._json(raw, "manual observation manifest")
    r.keys(obj, ("schema", "usage", "rows"))
    if (obj["schema"] != OBS_SCHEMA or obj["usage"] != r.USAGE or not isinstance(obj["rows"], list)
            or not 1 <= len(obj["rows"]) <= MAX_OBSERVATIONS):
        r.fail("Invalid bounded observation manifest")
    seen = set()
    apparent = {key: Counter() for key in CHARACTERS}
    comparable = {key: Counter() for key in CHARACTERS}
    uncertain = {key: Counter() for key in CHARACTERS}
    for row in obj["rows"]:
        r.keys(row, ("record_id", "focal_width", "focal_height", "regions"))
        token = v._name(row["record_id"])
        w, height = row["focal_width"], row["focal_height"]
        if (token in seen or not ((w is None and height is None) or (type(w) is int and type(height) is int
                  and w > 0 and height > 0 and w*height <= h.MAX_IMAGE_PIXELS))
                or not isinstance(row["regions"], dict) or set(row["regions"]) != set(CHARACTERS.values())):
            r.fail("Invalid observation geometry or identity")
        seen.add(token)
        for char, region in CHARACTERS.items():
            agreed, comparison = appearance(row["regions"][region], w, height)
            apparent[char][agreed] += 1
            comparable[char][comparison] += 1
            if agreed != "unknown" and comparison == "unknown":
                uncertain[char][agreed] += 1
    return len(seen), apparent, comparable, uncertain


def valid_id(value):
    return type(value) is int and 0 < value < 10**12


def mapping(raw, ledger_pin, corpus_pin):
    obj = h._json(raw, "documentary mapping manifest")
    r.keys(obj, ("schema", "usage", "ledger_sha256", "corpus_sha256", "taxa", "mappings", "cautions"))
    if (obj["schema"] != MAP_SCHEMA or obj["usage"] != r.USAGE or obj["ledger_sha256"] != ledger_pin
            or obj["corpus_sha256"] != corpus_pin or not isinstance(obj["taxa"], list)
            or not 1 <= len(obj["taxa"]) <= MAX_TAXA or not isinstance(obj["mappings"], list)
            or len(obj["mappings"]) > MAX_MAP or not isinstance(obj["cautions"], list) or len(obj["cautions"]) > MAX_MAP):
        r.fail("Invalid bounded documentary mapping")
    taxa = {}
    for row in obj["taxa"]:
        r.keys(row, ("aphia_id", "name"))
        aid, name = row["aphia_id"], row["name"]
        if not valid_id(aid) or aid in taxa or not r.text(name, 160) or name in taxa.values():
            r.fail("Duplicate or malformed accepted taxon declaration")
        taxa[aid] = name
    mappings = {}
    for row in obj["mappings"]:
        r.keys(row, ("aphia_id", "character_id", "corpus_file", "line", "source_url", "source_locator", "value", "category"))
        aid = row["aphia_id"]
        if (not valid_id(aid) or aid not in taxa or row["character_id"] not in CHARACTERS
                or not r.text(row["corpus_file"], 200) or type(row["line"]) is not int or not 1 <= row["line"] <= c.MAX_ROWS
                or not r.https(row["source_url"]) or not r.text(row["source_locator"], 2000)
                or not r.text(row["value"], 2000) or row["category"] not in COLOURS[:-1]):
            r.fail("Invalid documentary literal mapping")
        key = (aid, row["corpus_file"], row["line"])
        if key in mappings:
            r.fail("Duplicate exact documentary mapping")
        mappings[key] = row
    cautions = {}
    for row in obj["cautions"]:
        r.keys(row, ("aphia_id", "character_id", "evidence"))
        aid, char, evidence = row["aphia_id"], row["character_id"], row["evidence"]
        if (not valid_id(aid) or aid not in taxa or char not in CHARACTERS or (aid,char) in cautions
                or not isinstance(evidence, list) or not 1 <= len(evidence) <= 8):
            r.fail("Invalid documentary conflict caution")
        seen = set()
        for source in evidence:
            r.keys(source, ("url", "locator"))
            if not r.https(source["url"]) or not r.text(source["locator"], 1000):
                r.fail("Invalid caution citation")
            key = (source["url"], source["locator"])
            if key in seen:
                r.fail("Duplicate caution citation")
            seen.add(key)
        cautions[(aid,char)] = evidence
    return taxa, mappings, cautions


def lookup(knowledge, ledger, ledger_pin, corpus_pin, aid, name):
    out = c.query(knowledge, ledger, ledger_pin, aid, limit=c.MAX_LIMIT, offset=0)
    provenance, page, records = out["authority_provenance"], out["pagination"], out["records"]
    if (out["schema"] != c.SCHEMA or out["documentary_only"] is not True or out["scientific_validation"] is not False
            or provenance["accepted_name"] != name or provenance["accepted_aphia_id"] != aid
            or provenance["rank"] != "species" or provenance["ledger_sha256"] != ledger_pin
            or out["corpus"]["ordered_names_and_bytes_sha256"] != corpus_pin or page["limit"] != c.MAX_LIMIT
            or page["offset"] != 0 or page["next_offset"] is not None or type(page["total_matches"]) is not int
            or not 0 <= page["total_matches"] <= c.MAX_LIMIT or page["total_matches"] != page["returned"]
            or len(records) != page["returned"]):
        r.fail("Incomplete or mismatched documentary query")
    return provenance, records


def admissible(record, name):
    fact = record["fact"]
    return (fact["character_id"] in CHARACTERS and fact["observation"] in MODALITIES
            and fact["operator"] == "equals" and fact["unit"] == "categorical" and isinstance(fact["value"], str)
            and fact["taxon"] == name and fact.get("inference_eligible") is not False
            and c._license_allowed(fact["source"]["license"]))


def compare(counts, category, conflict):
    if conflict:
        return {"documentary_conflict_caution": sum(counts.values())}
    result = Counter()
    for value,n in counts.items():
        status = ("unavailable_or_uncertain" if value == "unknown" else "unmapped_source_literal" if category is None
                  else "categorical_overlap_only" if value == category
                  else "categorical_difference_not_exclusion")
        result[status] += n
    return dict(result)


def run(root, obs_file, obs_pin, map_file, map_pin, knowledge, ledger, ledger_pin, corpus_pin, usage):
    if usage != r.USAGE or obs_file == map_file or not h._sha(ledger_pin) or not h._sha(corpus_pin):
        r.fail("Distinct pinned development inputs required")
    with v._root_fd(root) as fd:
        raw = v._private_read(fd, obs_file, MAX_BYTES, "manual observations")
        v._pin(raw, obs_pin, "manual observations")
        n, apparent, counts, uncertain = observations(raw)
        raw = v._private_read(fd, map_file, MAX_BYTES, "documentary mapping")
        v._pin(raw, map_pin, "documentary mapping")
        taxa, mappings, cautions = mapping(raw, ledger_pin, corpus_pin)
    used, candidates = set(), []
    for aid,name in sorted(taxa.items(), key=lambda pair: pair[1]):
        provenance, docs = lookup(knowledge, ledger, ledger_pin, corpus_pin, aid, name)
        by_char = {char: [] for char in CHARACTERS}
        for record in docs:
            if not admissible(record, name):
                continue
            fact = record["fact"]
            char = fact["character_id"]
            key = (aid, record["corpus_file"], record["line"])
            entry = mappings.get(key)
            if entry is not None:
                if (entry["character_id"] != char or entry["source_url"] != fact["source"]["url"]
                        or entry["source_locator"] != fact["source"]["locator"] or entry["value"] != fact["value"]):
                    r.fail("Documentary mapping does not match exact retrieved fact")
                used.add(key)
            category = entry["category"] if entry is not None else None
            by_char[char].append({"record": record, "source_inference_eligibility":
                "explicit_true" if fact.get("inference_eligible") is True else "unspecified_legacy",
                "mapped_documentary_category": category,
                "comparison_counts": compare(counts[char], category, (aid,char) in cautions)})
        characters = []
        for char, records in by_char.items():
            caution = cautions.get((aid,char), [])
            characters.append({"character_id": char, "biological_state_confirmed": False,
                               "caution_status": "externally_declared_not_authenticated" if caution else "none_declared",
                               "caution_citations": caution, "records": records,
                               "absent_evidence_comparison": (None if records else
                                   {"documentary_conflict_caution" if caution else "unavailable_or_uncertain": n})})
        candidates.append({"taxon_name": name, "accepted_aphia_id": aid, "authority_provenance": provenance,
                           "characters": characters})
    if used != set(mappings):
        r.fail("Mapping not bound to an admissible exact source record")
    return {"schema": RESULT_SCHEMA, "usage": r.USAGE, "status": "abstain", "documentary_only": True,
            "inference_eligible": False, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False, "unknown_rejection_validated": False,
            "confidence": None, "identified_taxon": None, "supported_taxonomic_rank": None,
            "review_status": "externally_declared_not_authenticated", "photo_geometry_verified": False,
            "biological_state_confirmed": False, "mapping_authority_certified": False,
            "comparison_scope": "apparent_underwater_hue_vs_documentary_literal_not_biological_state",
            "ledger_sha256": ledger_pin, "corpus_sha256": corpus_pin, "mapping_sha256": map_pin,
            "observation_count": n, "apparent_category_counts": {char: dict(values) for char,values in apparent.items()},
            "apparently_agreed_but_uncertain_counts": {char: dict(values) for char,values in uncertain.items()},
            "comparison_ready_category_counts": {char: dict(values) for char,values in counts.items()},
            "taxa": candidates}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error("Invalid documentary comparison arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    for name in ("private-root", "knowledge", "species-ledger"):
        parser.add_argument("--"+name, type=Path, required=True)
    for name in ("observations", "observations-sha256", "mapping", "mapping-sha256", "ledger-sha256", "corpus-sha256"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.observations, a.observations_sha256, a.mapping, a.mapping_sha256,
                     a.knowledge, a.species_ledger, a.ledger_sha256, a.corpus_sha256, a.usage)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, KeyError, Warning):
        print("Documentary comparison blocked: invalid private declarations, pins, or source mappings.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
