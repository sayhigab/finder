"""Bounded, aggregate-only discovery of potential genus data support.

A species_counts result is an observation-count upper bound on independent
capture groups, not a verified photo corpus. No observation IDs, observer
metadata, image URLs or pixels are requested or retained. The cutoff is
predeclared and two different page sizes are reconciled before returning.
"""
import argparse
from collections import defaultdict
from datetime import date
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request

API = "https://api.inaturalist.org/v1/observations/species_counts"
MAX_BYTES = 8 * 1024 * 1024
MAX_PAGES = 20
SCHEMA = "finder-inat-genus-upper-bound-v1"


def positive(x):
    return type(x) is int and x > 0


def strict_json(raw):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("Duplicate JSON key")
            result[k] = v
        return result
    def invalid(_):
        raise ValueError("Nonfinite JSON number")
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("Invalid response size")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def page_rows(raw):
    obj = strict_json(raw)
    total, rows = obj.get("total_results"), obj.get("results")
    if type(total) is not int or total < 0 or not isinstance(rows, list):
        raise ValueError("Invalid species_counts response")
    values = []
    for row in rows:
        taxon = row.get("taxon", {})
        key, name, rank, count = taxon.get("id"), taxon.get("name"), taxon.get("rank"), row.get("count")
        if not (positive(key) and isinstance(name, str) and name and isinstance(rank, str) and rank
                and positive(count)):
            raise ValueError("Invalid taxon count row")
        if rank == "species" and not re.fullmatch(r"[A-Z][a-zA-Z-]+ [a-z][a-z-]+", name):
            raise ValueError("Unresolved nominal species name")
        values.append((key, name, rank, count))
    return total, values


def scan(fetch, *, floor, page_size):
    """Read complete descending prefix through the first sub-floor count."""
    if not positive(floor) or not positive(page_size) or page_size > 200:
        raise ValueError("Invalid predeclared floor or page size")
    total, previous, seen, candidates, pins = None, None, set(), [], []
    for page in range(1, MAX_PAGES + 1):
        raw = fetch(page, page_size)
        pins.append(hashlib.sha256(raw).hexdigest())
        declared, rows = page_rows(raw)
        if total is None:
            total = declared
        if total != declared or len(rows) > page_size or len(seen) + len(rows) > total:
            raise ValueError("Unstable count or inconsistent page length")
        for key, name, rank, count in rows:
            if key in seen or (previous is not None and count > previous):
                raise ValueError("Repeated taxa or non-descending counts")
            previous = count
            seen.add(key)
            if count >= floor and rank == "species":
                candidates.append({"taxon_id": key, "scientific_name": name, "nominal_observations": count})
        if len(seen) == total or (previous is not None and previous < floor):
            if len({x["scientific_name"] for x in candidates}) != len(candidates):
                raise ValueError("Non-unique scientific names")
            return {"total_taxa_reported": total, "prefix_rows": len(seen),
                    "last_prefix_count": previous, "page_sha256": pins,
                    "candidates": sorted(candidates, key=lambda x: x["taxon_id"])}
        if len(rows) != page_size:
            raise ValueError("Incomplete response before floor")
    raise ValueError("Bounded page budget exhausted before floor")


def reconcile(first, second):
    if first["total_taxa_reported"] != second["total_taxa_reported"] or first["candidates"] != second["candidates"]:
        raise ValueError("The two independent query prefixes disagree")
    genera = defaultdict(list)
    for row in first["candidates"]:
        genera[row["scientific_name"].split(" ", 1)[0]].append(row)
    return {"total_taxa_reported": first["total_taxa_reported"],
            "candidate_species": len(first["candidates"]),
            "nominal_species_counts": first["candidates"],
            "genera_with_2_plus_nominal_candidates": dict(sorted((key, value) for key, value in genera.items() if len(value) >= 2)),
            "screen_complete_to_floor": True,
            "source_checks": [{k: x[k] for k in ("prefix_rows", "last_prefix_count", "page_sha256")} for x in (first, second)],
            "captures_verified": False, "photo_rights_individually_verified": False,
            "taxon_identity_verified": False, "marine_scope_verified": False,
            "model_eligible": False, "independent_validation": False}


def get_page(query, page, page_size):
    url = API + "?" + urllib.parse.urlencode({**query, "page": page, "per_page": page_size})
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "Finder/metadata-preflight"})
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise ValueError("Non-success API response")
        return response.read(MAX_BYTES + 1)


def run(taxon_id, place_id, start_date, floor):
    if not positive(taxon_id) or not positive(place_id) or date.fromisoformat(start_date).isoformat() != start_date:
        raise ValueError("Invalid declared taxon, place or date")
    query = {"taxon_id": taxon_id, "place_id": place_id,
             "quality_grade": "research", "captive": "false", "photo_license": "cc-by,cc0", "d1": start_date}
    def fetch(page, page_size):
        return get_page(query, page, page_size)
    first = scan(fetch, floor=floor, page_size=200)
    second = scan(fetch, floor=floor, page_size=50)
    return {"schema": SCHEMA, "source": API, "query": query, "nominal_floor": floor,
            **reconcile(first, second)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--taxon-id", type=int, required=True)
    p.add_argument("--place-id", type=int, required=True)
    p.add_argument("--start-date", required=True)
    p.add_argument("--floor", type=int, required=True)
    a = p.parse_args(argv)
    try:
        print(json.dumps(run(a.taxon_id, a.place_id, a.start_date, a.floor), indent=2, ensure_ascii=False))
    except (ValueError, TypeError, KeyError, AttributeError, OSError):
        print("Metadata screen blocked: incomplete or inconsistent API data.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
