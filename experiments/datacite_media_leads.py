"""Summarize saved DataCite JSON responses without downloading media.

Explicit version/identity links cluster metadata records only; they do not
establish identical pixels, fish identity, rights to a file, or independence.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

MAX_FILE = 16 * 1024 * 1024
MAX_RECORDS = 5000
MEDIA_TYPES = frozenset({"Image", "Audiovisual"})
VERSION_RELATIONS = frozenset({"HasVersion", "IsVersionOf", "IsIdenticalTo"})
PERMISSIVE = frozenset({"cc-by-4.0", "cc0-1.0"})
NEUTRAL = frozenset({"info:eu-repo/semantics/openaccess"})


def doi(value):
    if not isinstance(value, str):
        raise ValueError("DOI must be a string")
    value = value.lower().strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if value.startswith(prefix):
            value = value[len(prefix):]
            break
    if not re.fullmatch(r"10\.\d{4,9}/[^\s]+", value) or len(value) > 512:
        raise ValueError("Invalid DOI")
    return value


def metadata_rights(attributes):
    """Only explicit compatible identifiers qualify as metadata leads.

    Generic open access is not a license; contradictory/unrecognized rights
    prevent a positive signal. File rights are always pending original review.
    """
    records = attributes.get("rightsList") or []
    if not isinstance(records, list):
        raise ValueError("Invalid rights list")
    ids = set()
    for row in records:
        identifier = str(row.get("rightsIdentifier", "")).lower()
        uri = str(row.get("rightsUri", "")).lower().rstrip("/")
        label = str(row.get("rights", "")).lower()
        if not identifier and (uri in NEUTRAL or (not uri and label == "open access")):
            continue
        if not identifier or identifier not in PERMISSIVE:
            return "unresolved_or_restricted"
        expected = ("https://creativecommons.org/licenses/by/4.0" if identifier == "cc-by-4.0"
                    else "https://creativecommons.org/publicdomain/zero/1.0")
        if uri not in {expected, expected + "/legalcode"}:
            return "unresolved_or_restricted"
        accepted_labels = ({"creative commons attribution 4.0 international", "cc by 4.0"}
                           if identifier == "cc-by-4.0" else
                           {"creative commons zero v1.0 universal", "cc0 1.0 universal",
                            "creative commons zero 1.0 universal", "cc0 1.0"})
        if label and label not in accepted_labels:
            return "unresolved_or_restricted"
        ids.add(identifier)
    return "permissive_metadata_only" if len(ids) == 1 else "unresolved_or_restricted"


def load_responses(files):
    grouped = {}
    summaries = []
    for file in files:
        file = Path(file)
        if not 0 < file.stat().st_size <= MAX_FILE:
            raise ValueError("Response file outside size limit")
        raw = file.read_bytes()
        response = json.loads(raw)
        rows = response.get("data")
        total = response.get("meta", {}).get("total")
        if not isinstance(rows, list) or len(rows) > MAX_RECORDS:
            raise ValueError("Invalid or oversized DataCite response")
        if not isinstance(total, int) or total < len(rows):
            raise ValueError("Invalid reported total")
        summaries.append({"sha256": hashlib.sha256(raw).hexdigest(),
                          "returned": len(rows), "reported_total": total,
                          "response_complete": total == len(rows)})
        for row in rows:
            a = row["attributes"]
            key = doi(a["doi"])
            if doi(row["id"]) != key:
                raise ValueError("DataCite identifier mismatch")
            resource = a.get("types", {}).get("resourceTypeGeneral", "Unknown")
            rights = metadata_rights(a)
            links = set()
            invalid_links = 0
            for link in a.get("relatedIdentifiers", []):
                if (link.get("relatedIdentifierType") == "DOI"
                        and link.get("relationType") in VERSION_RELATIONS):
                    try:
                        links.add(doi(link["relatedIdentifier"]))
                    except (KeyError, ValueError):
                        invalid_links += 1
            item = grouped.setdefault(key, {"types": set(), "rights": set(), "links": set(), "invalid_links": 0})
            item["types"].add(resource)
            item["rights"].add(rights)
            item["links"].update(links)
            item["invalid_links"] = max(item["invalid_links"], invalid_links)
            if len(grouped) > MAX_RECORDS:
                raise ValueError("Too many unique DOI records")
    return grouped, summaries


def screen(files):
    records, summaries = load_responses(files)
    remaining = set(records)
    edges = {key: set() for key in records}
    for key, row in records.items():
        for other in row["links"] & records.keys():
            edges[key].add(other)
            edges[other].add(key)
    groups = []
    while remaining:
        first = min(remaining)
        stack = [first]
        component = set()
        while stack:
            key = stack.pop()
            if key not in component:
                component.add(key)
                stack.extend(edges[key] - component)
        remaining -= component
        types = set().union(*(records[k]["types"] for k in component))
        rights = set().union(*(records[k]["rights"] for k in component))
        groups.append({
            "doi_records": sorted(component),
            "resource_types": sorted(types),
            "metadata_media_only": bool(types) and types <= MEDIA_TYPES,
            "permissive_metadata_only": rights == {"permissive_metadata_only"},
            "unresolved_version_links": sorted(set().union(*(records[k]["links"] for k in component)) - records.keys()),
            "invalid_version_link_records": sum(bool(records[k]["invalid_links"]) for k in component),
            "file_rights_verified": False, "identity_verified": False,
            "independence_certified": False, "gallery_eligible": False,
        })
    counts = Counter()
    for group in groups:
        counts["metadata_groups"] += 1
        if group["metadata_media_only"]:
            counts["media_metadata_groups"] += 1
            if group["permissive_metadata_only"]:
                counts["permissive_media_metadata_groups"] += 1
    return {"schema": "finder-datacite-media-leads-v1",
            "responses": summaries, "unique_doi_records": len(records),
            "counts": dict(counts), "groups": groups, "assets_downloaded": 0,
            "new_independent_samples": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("responses", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= len(args.responses) <= 100:
        parser.error("Supply 1–100 response files")
    args.output.write_text(json.dumps(screen(args.responses), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
