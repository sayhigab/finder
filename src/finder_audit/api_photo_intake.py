"""Offline cross-check of pinned GBIF and iNaturalist metadata for dev candidates."""
import argparse
from collections import Counter, defaultdict, deque
import heapq
from datetime import date, datetime
import json
from pathlib import Path
import re
import sys

from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as registry
from .acanthurus_manifest import COUNTRIES

PLAN = "finder-api-photo-intake-plan-v1"
OUTPUT = "finder-api-photo-candidates-v1"
PLAN_V2 = "finder-api-photo-intake-plan-v2"
OUTPUT_V2 = "finder-api-photo-candidates-v2"
QUALITY_RULE = "largest_original_per_observation_then_observer_species_v1"
MIN_ORIGINAL_SIDE = 400
DATASET = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
USAGE = registry.USAGE
MAX_PAGES = 128
MAX_ROWS = 100_000
OBS = re.compile(r"https?://www\.inaturalist\.org/observations/([1-9][0-9]*)")
PHOTO = re.compile(
    r"https://inaturalist-open-data\.s3\.amazonaws\.com/photos/"
    r"([1-9][0-9]*)/(original|large|medium|small|thumb|square)\.(jpg|jpeg)"
)
LICENSE_MAP = {"cc-by": "CC-BY-4.0", "cc0": "CC0-1.0"}
LICENSE_URIS = {label: registry.LICENSES[label] for label in LICENSE_MAP.values()}


def positive(value):
    return type(value) is int and 0 < value <= 2**63 - 1


def observation_id(value):
    match = OBS.fullmatch(value) if isinstance(value, str) else None
    return int(match[1]) if match and len(match[1]) <= 19 and positive(int(match[1])) else None


def photo_parts(value):
    match = PHOTO.fullmatch(value) if isinstance(value, str) else None
    if match and len(match[1]) <= 19 and positive(int(match[1])):
        return int(match[1]), match[2], match[3]
    return None


def license_uri(value):
    if not isinstance(value, str):
        return None
    # GBIF media exports use both HTTP and HTTPS CC legal identifiers.
    return next((label for label, uri in LICENSE_URIS.items()
                 if value in (uri, uri.rstrip("/"), uri.replace("https:", "http:"),
                              uri.replace("https:", "http:").rstrip("/"))), None)


def calendar_day(value):
    try:
        if not isinstance(value, str):
            return None
        day = date.fromisoformat(value[:10]).isoformat()
        if len(value) > 10:
            if value[10] != "T":
                return None
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        return day if value.startswith(day) else None
    except (ValueError, TypeError):
        return None


def require(condition):
    if not condition:
        registry.fail("Invalid intake plan or API page")


def read_plan(fd, filename, pin):
    raw = v._private_read(fd, filename, registry.MAX_JSON, "intake plan")
    v._pin(raw, pin, "intake plan")
    p = h._json(raw, "intake plan")
    registry.keys(p, ("schema", "usage", "country_code", "inat_country_place_id", "as_of",
                      "taxa", "gbif_pages", "inat_pages", "prior", "limit"))
    require(p["schema"] in (PLAN, PLAN_V2) and p["usage"] == USAGE and p["country_code"] in COUNTRIES
            and positive(p["inat_country_place_id"])
            and (p["country_code"] != "BR" or p["inat_country_place_id"] == 6878) and calendar_day(p["as_of"]) == p["as_of"]
            and isinstance(p["as_of"], str) and len(p["as_of"]) == 10
            and positive(p["limit"]) and p["limit"] <= registry.MAX_ROWS)
    require(isinstance(p["taxa"], list) and 1 <= len(p["taxa"]) <= 256)
    for t in p["taxa"]:
        registry.keys(t, ("name", "gbif_species_key", "inat_taxon_id"))
        require(isinstance(t["name"], str) and re.fullmatch(r"[A-Z][a-z]+ [a-z][a-z-]+", t["name"])
                and positive(t["gbif_species_key"]) and positive(t["inat_taxon_id"]))
    for k in ("name", "gbif_species_key", "inat_taxon_id"):
        require(len({t[k] for t in p["taxa"]}) == len(p["taxa"]))
    prior = p["prior"]
    registry.keys(prior, ("photo_ids", "observation_ids", "observer_counts"))
    for k in ("photo_ids", "observation_ids"):
        require(isinstance(prior[k], list) and len(prior[k]) <= MAX_ROWS
                and all(positive(x) for x in prior[k]) and len(set(prior[k])) == len(prior[k]))
    require(isinstance(prior["observer_counts"], dict) and len(prior["observer_counts"]) <= MAX_ROWS)
    for k, n in prior["observer_counts"].items():
        require(re.fullmatch(r"[1-9][0-9]{0,18}", k) and positive(int(k)) and positive(n))
    for k in ("gbif_pages", "inat_pages"):
        require(isinstance(p[k], list) and 1 <= len(p[k]) <= MAX_PAGES)
        for entry in p[k]:
            registry.keys(entry, ("file", "sha256"))
            v._name(entry["file"])
            require(h._sha(entry["sha256"]))
    return p


def load_pages(fd, entries):
    rows = []
    for entry in entries:
        raw = v._private_read(fd, entry["file"], registry.MAX_JSON, "API response")
        v._pin(raw, entry["sha256"], "API response")
        p = h._json(raw, "API response")
        require(isinstance(p.get("results"), list) and all(isinstance(x, dict) for x in p["results"]))
        rows.extend(p["results"])
        require(len(rows) <= MAX_ROWS)
    return rows


def group_rows(rows, key):
    grouped = defaultdict(dict)
    for row in rows:
        k = key(row)
        if k is not None:
            rep = h._canonical(row)
            grouped[k][rep] = row
    return {k: list(v.values()) for k, v in grouped.items()}


def gbif_observation(row):
    return observation_id(row.get("occurrenceID"))


def photo_identifiers(row, source):
    """Include conflicting photo links before row eligibility checks."""
    rows = row.get("photos" if source == "inat" else "media")
    if not isinstance(rows, list):
        return
    for p in rows:
        if not isinstance(p, dict):
            continue
        parts = photo_parts(p.get("url" if source == "inat" else "identifier"))
        if parts:
            yield parts[0]
        if source == "inat" and positive(p.get("id")):
            yield p["id"]


def build(p, gbif, inat):
    reason = Counter()
    quality_first = p["schema"] == PLAN_V2
    targets = {t["gbif_species_key"]: t for t in p["taxa"]}
    seen_photo, seen_obs = set(p["prior"]["photo_ids"]), set(p["prior"]["observation_ids"])
    # Ignore other datasets (including collection accession/register images).
    # Never infer an iNat occurrence from an unrecognized publisher.
    g_rows = [r for r in gbif if r.get("datasetKey") == DATASET
              and r.get("basisOfRecord") == "HUMAN_OBSERVATION"]
    reason["wrong_dataset_or_basis"] += len(gbif) - len(g_rows)
    reason["unrecognized_observation_link"] += sum(gbif_observation(r) is None for r in g_rows)
    reason["invalid_inat_observation_id"] += sum(not positive(r.get("id")) for r in inat)
    by_g = group_rows(g_rows, gbif_observation)
    by_i = group_rows(inat, lambda r: r.get("id") if positive(r.get("id")) else None)
    owners = defaultdict(set)
    for rows, source in ((by_g, "gbif"), (by_i, "inat")):
        for oid, variants in rows.items():
            for row in variants:
                for pid in photo_identifiers(row, source):
                    owners[pid].add(oid)
    # Any prior photo linked to a new observation is still prior exposure.
    candidates = []
    for oid, variants in sorted(by_g.items()):
        if len(variants) != 1 or len(by_i.get(oid, [])) != 1:
            reason["missing_or_conflicting_observation_snapshot"] += 1
            continue
        g, i = variants[0], by_i[oid][0]
        if oid in seen_obs:
            reason["prior_observation"] += 1
            continue
        # A different photograph of a previously exposed observation is not
        # novel. Even a disputed/otherwise ineligible link is provenance
        # evidence that must not disappear via the per-photo eligibility gate.
        if any(pid in seen_photo for row, source in ((g, "gbif"), (i, "inat"))
               for pid in photo_identifiers(row, source)):
            reason["prior_photo_in_observation"] += 1
            continue
        if not positive(g.get("key")) or any(observation_id(g[k]) != oid
                    for k in ("references",) if g.get(k) is not None):
            reason["conflicting_observation_link"] += 1
            continue
        if i.get("uri") is not None and observation_id(i["uri"]) != oid:
            reason["conflicting_observation_link"] += 1
            continue
        tax = targets.get(g.get("speciesKey")) if positive(g.get("speciesKey")) else None
        it = i.get("taxon")
        if (tax is None or g.get("taxonRank") != "SPECIES" or not positive(g.get("taxonKey"))
                or g["taxonKey"] != tax["gbif_species_key"] or g.get("species") != tax["name"]
                or not isinstance(it, dict) or it.get("rank") != "species"
                or it.get("name") != tax["name"] or not positive(it.get("id"))
                or it["id"] != tax["inat_taxon_id"] or not positive(i.get("community_taxon_id"))
                or i["community_taxon_id"] != tax["inat_taxon_id"]):
            reason["target_taxon_conflict_or_unknown"] += 1
            continue
        if (i.get("quality_grade") != "research" or i.get("captive") is not False
                or (i.get("wild") is not None and i["wild"] is not True)
                or type(i.get("num_identification_disagreements")) is not int
                or i["num_identification_disagreements"] != 0):
            reason["not_unambiguously_research_wild_agreed"] += 1
            continue
        if g.get("occurrenceStatus") not in ("PRESENT", "DETECTED"):
            reason["occurrence_not_present"] += 1
            continue
        places, issues = i.get("place_ids"), g.get("issues")
        if (g.get("countryCode") != p["country_code"] or not isinstance(places, list)
                or not all(positive(z) for z in places) or p["inat_country_place_id"] not in places
                or not isinstance(issues, list) or not all(isinstance(z, str) for z in issues)
                or any("COUNTRY" in z and ("MISMATCH" in z or "INVALID" in z) for z in issues)):
            reason["country_disagreement_or_unknown"] += 1
            continue
        g_day, i_day = calendar_day(g.get("eventDate")), calendar_day(i.get("observed_on"))
        details = i.get("observed_on_details")
        if (g_day is None or i_day is None or g_day != i_day or i.get("observed_on") != i_day
                or g_day > p["as_of"]
                or any(g[k] != int(g_day[s:e]) for k, s, e in
                       (("year", 0, 4), ("month", 5, 7), ("day", 8, 10)) if g.get(k) is not None)
                or (details is not None and (not isinstance(details, dict)
                    or (details.get("date") is not None and details["date"] != i_day)
                    or any(details[k] != int(i_day[s:e]) for k, s, e in
                           (("year", 0, 4), ("month", 5, 7), ("day", 8, 10))
                           if details.get(k) is not None)))):
            reason["date_disagreement_or_unknown"] += 1
            continue
        uid = i.get("user", {}).get("id") if isinstance(i.get("user"), dict) else None
        if not positive(uid):
            reason["observer_unknown"] += 1
            continue
        if not isinstance(g.get("media"), list) or not isinstance(i.get("photos"), list):
            reason["missing_media_lists"] += 1
            continue
        media = defaultdict(list)
        photos = defaultdict(list)
        for m in g["media"]:
            parts = photo_parts(m.get("identifier")) if isinstance(m, dict) else None
            if parts:
                media[parts[0]].append(m)
            else:
                reason["unrecognized_gbif_media"] += 1
        for ph in i["photos"]:
            if isinstance(ph, dict) and positive(ph.get("id")):
                photos[ph["id"]].append(ph)
        valid = []
        for pid, matches in sorted(media.items()):
            if pid in seen_photo:
                reason["prior_photo"] += 1
                continue
            if len(owners[pid]) != 1 or len(matches) != 1 or len(photos.get(pid, [])) != 1:
                reason["missing_or_conflicting_photo_link"] += 1
                continue
            m, ph = matches[0], photos[pid][0]
            gm, im = photo_parts(m["identifier"]), photo_parts(ph.get("url"))
            if (gm[1] != "original" or not im or im[0] != pid or gm[2] != im[2]
                    or m.get("type") != "StillImage"
                    or m.get("format") not in (None, "image/jpeg")):
                reason["not_exact_original_photo_match"] += 1
                continue
            lic = license_uri(m.get("license"))
            ilic = LICENSE_MAP.get(ph.get("license_code")) if isinstance(ph.get("license_code"), str) else None
            if (lic is None or ilic != lic or (ph.get("license_url") is not None
                    and license_uri(ph["license_url"]) != lic)):
                reason["individual_license_conflict_or_unsupported"] += 1
                continue
            if not registry.text(ph.get("attribution")):
                reason["photo_credit_unknown"] += 1
                continue
            creator = m.get("creator")
            if creator is not None and not registry.text(creator):
                reason["gbif_creator_invalid"] += 1
                continue
            declared_dims = None
            if quality_first:
                dims = ph.get("original_dimensions")
                if (not isinstance(dims, dict) or not positive(dims.get("width"))
                        or not positive(dims.get("height"))
                        or min(dims["width"], dims["height"]) < MIN_ORIGINAL_SIDE
                        or dims["width"] * dims["height"] > h.MAX_IMAGE_PIXELS):
                    reason["insufficient_or_invalid_declared_original_dimensions"] += 1
                    continue
                if ph.get("hidden") is not False or ph.get("flags") != []:
                    reason["photo_hidden_flagged_or_status_unknown"] += 1
                    continue
                if not registry.text(creator):
                    reason["gbif_creator_required_by_v2"] += 1
                    continue
                declared_dims = {"width": dims["width"], "height": dims["height"]}
            valid.append({"photo_id": pid, "observation_id": oid, "observer_id": uid,
                          "gbif_occurrence_key": g["key"], "dataset_key": DATASET,
                          "taxon": tax, "country_code": p["country_code"], "observed_on": i_day,
                          "source_page": "https://www.inaturalist.org/observations/" + str(oid),
                          "photo_page": "https://www.inaturalist.org/photos/" + str(pid),
                          "gbif_source_page": "https://www.gbif.org/occurrence/" + str(g["key"]),
                          "original_url": m["identifier"], "inat_photo_url": ph["url"],
                          "license": lic, "license_url": LICENSE_URIS[lic],
                          "gbif_media_license": m["license"], "inat_photo_license_code": ph["license_code"],
                          "photo_attribution": ph["attribution"], "gbif_media_creator": creator,
                          "capture_group": None, "duplicate_group": None,
                          "modality": "unknown", "visual_review": "pending",
                          "model_eligible": False,
                          **({"declared_original_dimensions": declared_dims} if quality_first else {})})
        if valid:
            if quality_first:
                valid.sort(key=quality_key)
            candidates.append(valid[0])
            reason["additional_photos_same_observation"] += len(valid) - 1
    # V2 caps per observer/species within this wave before the usual diversity
    # queue. Size is a declared metadata proxy, not measured image quality.
    crosschecked_count = len(candidates)
    if quality_first:
        best = {}
        for row in sorted(candidates, key=quality_key):
            best.setdefault((row["observer_id"], row["taxon"]["name"]), row)
        reason["additional_observations_same_observer_species"] += len(candidates) - len(best)
        candidates = sorted(best.values(), key=lambda row: row["observation_id"])
    # Round-robin by smallest historical+selected observer count, then stable IDs.
    # No per-species quota or forced equal class support; observation != capture.
    counts = Counter({int(k): n for k, n in p["prior"]["observer_counts"].items()})
    selected = []
    queues = defaultdict(deque)
    for row in candidates:  # already in increasing observation order
        queues[row["observer_id"]].append(row)
    heap = [(counts[uid], rows[0]["observation_id"], rows[0]["photo_id"], uid)
            for uid, rows in queues.items()]
    heapq.heapify(heap)
    while heap and len(selected) < p["limit"]:
        _, _, _, uid = heapq.heappop(heap)
        selected.append(queues[uid].popleft())
        counts[uid] += 1
        if queues[uid]:
            row = queues[uid][0]
            heapq.heappush(heap, (counts[uid], row["observation_id"], row["photo_id"], uid))
    reason["not_selected_limit"] += len(candidates) - len(selected)
    summary = {"gbif_rows": len(gbif), "inat_rows": len(inat),
               "crosschecked_observations": crosschecked_count,
               "selected": len(selected),
               "selected_observers": len({x["observer_id"] for x in selected}),
               "selected_new_observers": len({x["observer_id"] for x in selected
                                              if str(x["observer_id"]) not in p["prior"]["observer_counts"]}),
               "reasons": dict(sorted((k, n) for k, n in reason.items() if n))}
    if quality_first:
        summary.update({"selection_rule": QUALITY_RULE,
                        "dimensions_verified": False,
                        "minimum_declared_side_pixels": MIN_ORIGINAL_SIDE,
                        "max_per_observer_species_this_wave": 1,
                        "selected_observer_day_proxies": len({(x["observer_id"], x["observed_on"])
                                                               for x in selected})})
    return selected, summary


def quality_key(row):
    dims = row["declared_original_dimensions"]
    return -dims["width"] * dims["height"], row["photo_id"], row["observation_id"]


def run(args):
    with v._root_fd(args.private_root) as fd:
        p = read_plan(fd, args.plan, args.plan_sha256)
        nam = [args.plan, args.output] + [x["file"] for k in ("gbif_pages", "inat_pages") for x in p[k]]
        for name in nam:
            v._name(name)
        require(len(set(nam)) == len(nam) and not v._exists_at(fd, args.output))
        gbif, inat = load_pages(fd, p["gbif_pages"]), load_pages(fd, p["inat_pages"])
        rows, summary = build(p, gbif, inat)
        obj = {"schema": OUTPUT_V2 if p["schema"] == PLAN_V2 else OUTPUT, "usage": USAGE, "plan_sha256": args.plan_sha256,
               "input_pins": {"gbif_pages": p["gbif_pages"], "inat_pages": p["inat_pages"]},
               "rows": rows, "audit": summary, "model_eligible": False,
               "scientific_validation": False, "independence_certified": False}
        raw = (h._canonical(obj) + "\n").encode("utf-8")
        require(len(raw) <= registry.MAX_JSON)
        registry.output_file(fd, args.output, raw)
        require(v._private_read(fd, args.output, registry.MAX_JSON, "candidate output") == raw)
        return {**summary, "candidate_sha256": h._digest(raw)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", required=True, type=Path)
    for k in ("plan", "plan-sha256", "output"):
        parser.add_argument("--" + k, required=True)
    try:
        result = run(parser.parse_args(argv))
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, KeyError):
        print("API photo intake blocked: invalid private schema, paths or pins.", file=sys.stderr)
        return 2
    print(json.dumps({"schema": "finder-api-photo-aggregate-v1", "usage": USAGE,
                      **result, "model_eligible": False, "scientific_validation": False,
                      "independence_certified": False, "training_performed": False},
                     sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
