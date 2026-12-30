#!/usr/bin/env python3
"""Metadata-only iNaturalist scout. No images, no eligibility, no scientific claims."""
import argparse
from collections import Counter, defaultdict
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = "https://api.inaturalist.org/v1/observations"
LIMIT = 200
MAX_PAGES = 10
MAX_SPECIES = 50
CUTOFF = "2024-01-01"
PARAMS = {"place_id": 6878, "d1": CUTOFF, "quality_grade": "research",
          "photo_license": "cc0,cc-by", "captive": "false", "per_page": LIMIT,
          "order_by": "id", "order": "asc"}
LICENSES = ("cc0", "cc-by")
MAX_BYTES = 32 * 1024 * 1024


def positive(n):
    return type(n) is int and n > 0


def number(n):
    return type(n) in (int, float) and math.isfinite(n)


def mapping(x):
    return x if isinstance(x, dict) else {}


def read_json(stream):
    b = stream.read(MAX_BYTES + 1)
    if len(b) > MAX_BYTES:
        raise ValueError("metadata size limit exceeded")
    def unique(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError("duplicate JSON key")
            out[k] = v
        return out

    def invalid_constant(_):
        raise ValueError("nonfinite JSON constant")

    return json.loads(b, object_pairs_hook=unique, parse_constant=invalid_constant)


def targets(raw):
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_SPECIES:
        raise ValueError("invalid target list")
    out = {}
    ids = set()
    for row in raw:
        if not isinstance(row, dict) or set(row) != {"scientific_name", "taxon_id"}:
            raise ValueError("invalid target record")
        name, tid = row["scientific_name"], row["taxon_id"]
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Z][a-z]+ [a-z][a-z-]+", name)
                or not positive(tid) or name in out or tid in ids):
            raise ValueError("invalid or duplicate name/taxon")
        out[name] = tid
        ids.add(tid)
    return dict(sorted(out.items()))


def fetch(target_map):
    pages_by_taxon = {}
    for tid in target_map.values():
        pages = []
        for page in range(1, MAX_PAGES + 1):
            url = BASE + "?" + urlencode({**PARAMS, "taxon_id": tid, "page": page})
            with urlopen(url, timeout=30) as r:
                if not r.geturl().startswith(BASE + "?"):
                    raise ValueError("unexpected metadata response location")
                obj = read_json(r)
            pages.append(obj)
            if not isinstance(obj, dict) or not isinstance(obj.get("results"), list):
                raise ValueError("invalid page")
            if len(obj["results"]) < LIMIT or sum(len(x["results"]) for x in pages) == obj.get("total_results"):
                break
            time.sleep(1.25)
        pages_by_taxon[str(tid)] = pages
        time.sleep(1.25)
    return {"schema_version": 1, "query": PARAMS, "pages_by_taxon": pages_by_taxon}


def validate(snapshot, target_map):
    if (not isinstance(snapshot, dict) or set(snapshot) != {"schema_version", "query", "pages_by_taxon"}
            or type(snapshot["schema_version"]) is not int or snapshot["schema_version"] != 1
            or snapshot["query"] != PARAMS or not isinstance(snapshot["pages_by_taxon"], dict)
            or set(snapshot["pages_by_taxon"]) != {str(x) for x in target_map.values()}):
        raise ValueError("snapshot query or target mismatch")
    out = {}
    for name, tid in target_map.items():
        pages = snapshot["pages_by_taxon"][str(tid)]
        if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES:
            raise ValueError("missing or excessive pages")
        rows, total = [], None
        for idx, page in enumerate(pages, 1):
            p = mapping(page)
            n = p.get("total_results")
            r = p.get("results")
            if (type(n) is not int or n < 0 or n > MAX_PAGES * LIMIT
                    or type(p.get("page")) is not int or p["page"] != idx
                    or type(p.get("per_page")) is not int or p["per_page"] != LIMIT
                    or not isinstance(r, list) or len(r) > LIMIT
                    or (idx != len(pages) and len(r) != LIMIT)
                    or (total is not None and n != total)):
                raise ValueError("truncated or inconsistent page")
            total = n
            rows.extend(r)
        if len(rows) != total or any(not positive(mapping(r).get("id")) for r in rows):
            raise ValueError("incomplete total or invalid observation identity")
        ids = [r["id"] for r in rows]
        if any(a >= b for a, b in zip(ids, ids[1:])):
            raise ValueError("observation identity or pagination order invalid")
        if len(pages) != max(1, (total + LIMIT - 1) // LIMIT):
            raise ValueError("unexpected page count")
        out[name] = rows
    return out


def photos(row):
    p = row.get("photos")
    return [x for x in p if isinstance(x, dict)] if isinstance(p, list) else []


def photo_valid(p):
    return (positive(p.get("id")) and p.get("license_code") in LICENSES
            and isinstance(p.get("attribution"), str) and bool(p["attribution"].strip())
            and p.get("hidden") in (None, False))


def candidate(row, name, tid):
    t = mapping(row.get("taxon"))
    if (t.get("name") != name or not positive(t.get("id")) or t["id"] != tid or t.get("rank") != "species"
            or t.get("is_active") is not True or not positive(row.get("community_taxon_id")) or row["community_taxon_id"] != tid):
        return "taxon_or_consensus", None
    if row.get("quality_grade") != "research" or row.get("captive") is not False:
        return "grade_or_captive", None
    if type(row.get("num_identification_disagreements")) is not int or row["num_identification_disagreements"] != 0:
        return "missing_or_nonzero_disagreement", None
    if row.get("identification_disagreements_count") not in (None, 0):
        return "nonzero_disagreement", None
    user, day = mapping(row.get("user")).get("id"), row.get("observed_on")
    try:
        parsed = date.fromisoformat(day) if isinstance(day, str) else None
    except ValueError:
        parsed = None
    if not positive(user) or parsed is None or parsed.isoformat() != day or day < CUTOFF:
        return "observer_or_date", None
    place_ids = row.get("place_ids")
    if not isinstance(place_ids, list) or PARAMS["place_id"] not in place_ids:
        return "brazil_place_not_confirmed", None
    g = mapping(row.get("geojson"))
    xy = g.get("coordinates")
    acc = row.get("public_positional_accuracy")
    if acc is None:
        acc = row.get("positional_accuracy")
    if (row.get("obscured") is not False or row.get("geoprivacy") not in (None, "open")
            or row.get("taxon_geoprivacy") not in (None, "open")
            or g.get("type") != "Point" or not isinstance(xy, list) or len(xy) != 2
            or not all(number(v) for v in xy) or not -180 <= xy[0] <= 180 or not -90 <= xy[1] <= 90
            or not number(acc) or not 0 <= acc <= 5000):
        return "location_missing_obscured_or_imprecise", None
    ps = [p for p in photos(row) if photo_valid(p)]
    if not ps:
        return "no_individual_permissive_photo", None
    cell = (math.floor((xy[0] + 180) / 0.25), math.floor((xy[1] + 90) / 0.25))
    return None, (user, day, cell, ps)


def scout(snapshot, target_map):
    records = validate(snapshot, target_map)
    # All raw records, even rejected ones, participate in duplicate/conflict detection.
    obs_labels = defaultdict(set)
    photo_owners = defaultdict(set)
    for name, rows in records.items():
        for r in rows:
            obs_labels[r["id"]].add(name)
            for p in photos(r):
                if positive(p.get("id")):
                    photo_owners[p["id"]].add((name, r["id"]))
    duplicate_photos = {p for p, owners in photo_owners.items() if len(owners) > 1}
    duplicate_obs = {o for o, labels in obs_labels.items() if len(labels) > 1}
    result = {}
    for name, rows in records.items():
        strict = 0
        rejected = Counter()
        pids = set()
        obs_days, events, users, cells, credits = set(), set(), set(), set(), set()
        licenses = Counter()
        for r in rows:
            reason, v = candidate(r, name, target_map[name])
            ids = [p["id"] for p in photos(r) if positive(p.get("id"))]
            if r["id"] in duplicate_obs or duplicate_photos.intersection(ids) or len(ids) != len(set(ids)):
                reason = "shared_or_duplicate_photo_or_observation"
            if reason:
                rejected[reason] += 1
                continue
            user, day, cell, ps = v
            strict += 1
            obs_days.add((user, day))
            events.add((user, day, cell))
            users.add(user)
            cells.add(cell)
            for p in ps:
                pids.add(p["id"])
                licenses[p["license_code"]] += 1
                credits.add(p["attribution"].strip())
        result[name] = {
            "observations_returned": len(rows), "strict_metadata_observations": strict,
            "unique_permissive_photo_ids": len(pids),
            "photo_license_counts": {k: licenses[k] for k in LICENSES},
            "observer_day_proxies": len(obs_days), "observer_day_cell_proxies": len(events),
            "distinct_observer_proxies": len(users), "distinct_coarse_site_proxies": len(cells),
            "distinct_attribution_strings": len(credits),
            "excluded_observations_by_first_reason": dict(sorted(rejected.items())),
        }
    return {"schema_version": 1, "scope": "iNaturalist Brazil recent metadata only",
            "date_minimum": CUTOFF, "place_id": PARAMS["place_id"], "site_cell_degrees": 0.25,
            "public_accuracy_max_m": 5000, "shared_photo_ids_quarantined": len(duplicate_photos),
            "shared_observation_ids_quarantined": len(duplicate_obs),
            "model_eligible": False, "scientific_independence_certified": False,
            "limitations": ["Supplied name/ID pairs must be independently verified; exact returned active species required.",
                            "Metadata date and Brazil place assignment are not independently verified capture provenance.",
                            "Observer and credit strings are not certified photographers; cells and days are proxies.",
                            "Rights are individual API declarations only; no pixels, taxonomy adjudication or modality reviewed."],
            "species": result}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--targets", type=Path, required=True)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot", type=Path, help="offline private JSON metadata; never persisted by this program")
    source.add_argument("--fetch-public-metadata", action="store_true")
    a = p.parse_args(argv)
    try:
        with a.targets.open("rb") as f:
            names = targets(read_json(f))
        if a.snapshot:
            with a.snapshot.open("rb") as f:
                snapshot = read_json(f)
        else:
            snapshot = fetch(names)
        output = scout(snapshot, names)
    except Exception:
        print("Scout aborted: invalid, incomplete or inaccessible metadata; no counts emitted.", file=sys.stderr)
        return 2
    print(json.dumps(output, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
