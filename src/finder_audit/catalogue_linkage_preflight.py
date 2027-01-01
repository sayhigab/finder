"""Offline, explicit voucher-linkage preflight before photo selection.

A catalog record is not an individual. Reviewed extraction/derivation and
same-unit declarations create conservative exclusion components, including
records without media. Neither grouping nor an absent link certifies
physical identity, taxon, photo rights, or independence.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

from . import source_photo_registry as r

SCHEMA = "finder-catalogue-linkage-preflight-v1"
ROLES = ("train", "calibration", "test")
RELATIONS = ("extracted_from", "same_catalogued_unit", "possible_shared_unit")
RECORD_FIELDS = ("record_id", "namespace", "catalog_number", "source_url",
                 "nominal_taxon", "media_urls")


def declared_media_url(value):
    # Archive metadata often names HTTP assets. Treat the locator as
    # literal metadata only; do not fetch or upgrade its scheme.
    if not r.text(value,2048):
        return False
    u=urlsplit(value)
    return u.scheme in ("http","https") and bool(u.hostname) and u.username is None and u.password is None


def _validate(obj):
    r.keys(obj, ("schema", "usage", "records", "relations", "hypothetical_roles"))
    records = obj["records"]
    relations = obj["relations"]
    roles = obj["hypothetical_roles"]
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE
            or not isinstance(records, list) or not 1 <= len(records) <= r.MAX_ROWS
            or not isinstance(relations, list) or len(relations) > 2*r.MAX_ROWS
            or not isinstance(roles, dict) or len(roles) > len(records)):
        r.fail("Invalid bounded catalogue-linkage manifest")
    by_id = {}
    for row in records:
        r.keys(row, RECORD_FIELDS)
        token = r.v._name(row["record_id"])
        if (token in by_id or not r.text(row["namespace"], 200)
                or not r.text(row["catalog_number"], 200)
                or not r.https(row["source_url"])
                or (row["nominal_taxon"] is not None and not r.text(row["nominal_taxon"], 200))
                or not isinstance(row["media_urls"], list) or len(row["media_urls"]) > 100
                or any(not declared_media_url(m) for m in row["media_urls"])
                or len(set(row["media_urls"])) != len(row["media_urls"])):
            r.fail("Invalid catalogue record identity")
        by_id[token] = row
    if any(k not in by_id or value not in ROLES for k,value in roles.items()):
        r.fail("Invalid hypothetical catalogue roles")
    seen = set()
    for link in relations:
        r.keys(link, ("a", "b", "relation", "reviews"))
        a,b = link["a"],link["b"]
        if (a not in by_id or b not in by_id or a == b
                or link["relation"] not in RELATIONS
                or (pair:=tuple(sorted((a,b)))) in seen
                or not isinstance(link["reviews"],list) or len(link["reviews"]) != 2):
            r.fail("Invalid explicit catalogue linkage")
        seen.add(pair)
        names = set()
        for review in link["reviews"]:
            r.keys(review, ("reviewer", "evidence_urls"))
            who = review["reviewer"]
            if not r.text(who,120) or (name:=" ".join(who.casefold().split())) in names:
                r.fail("Two distinct source reviewers required")
            names.add(name)
            urls = review["evidence_urls"]
            if (not isinstance(urls,list) or not 1 <= len(urls) <= 10
                    or any(not r.https(url) for url in urls) or len(set(urls)) != len(urls)):
                r.fail("Explicit source evidence required")
    return by_id, relations, roles


def evaluate(obj):
    rows, relations, roles = _validate(obj)
    parent = {key:key for key in rows}
    def root(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    def union(a,b):
        a,b = root(a),root(b)
        if a != b:
            parent[max(a,b)] = min(a,b)
    known = {}
    for token,row in rows.items():
        # Preserve namespace and exact catalog number; no fuzzy taxon or
        # string-based alias resolution, nor assuming URL variants equal.
        keys = [("catalog",row["namespace"],row["catalog_number"])]
        keys.extend(("media",url) for url in row["media_urls"])
        for key in keys:
            union(token,known.setdefault(key,token))
    unlinked = len({root(k) for k in rows})
    for link in relations:
        union(link["a"],link["b"])
    groups = defaultdict(list)
    for token in rows:
        groups[root(token)].append(token)
    media_sets = [{url for k in group for url in rows[k]["media_urls"]} for group in groups.values()]
    crossing = [group for group in groups.values() if len({roles[k] for k in group if k in roles})>1]
    return {
        "schema": SCHEMA, "usage": r.USAGE, "metadata_only": True,
        "catalogue_records": len(rows), "media_declarations": sum(len(row["media_urls"]) for row in rows.values()),
        "distinct_exact_media_urls": len({url for row in rows.values() for url in row["media_urls"]}),
        "records_without_media": sum(not row["media_urls"] for row in rows.values()),
        "exact_identity_components_before_reviewed_links": unlinked,
        "reviewed_link_declarations": len(relations),
        "reviewed_links_by_kind": dict(Counter(x["relation"] for x in relations)),
        "conservative_components": len(groups),
        "components_with_declared_media": sum(bool(x) for x in media_sets),
        "largest_component_records": max(map(len,groups.values())),
        "multi_nominal_taxon_components": sum(len({rows[k]["nominal_taxon"] for k in group
                                                   if rows[k]["nominal_taxon"] is not None})>1
                                              for group in groups.values()),
        "components_with_unknown_nominal_taxon": sum(any(rows[k]["nominal_taxon"] is None for k in group)
                                                     for group in groups.values()),
        "hypothetical_role_records": len(roles),
        "hypothetical_cross_role_components": len(crossing),
        "hypothetical_cross_role_records": sum(len(group) for group in crossing),
        "hypothetical_no_declared_cross_role_overlap": None if not roles else not crossing,
        "review_status": "externally_declared_not_authenticated",
        "actual_split_created": False, "photo_bytes_verified": False, "rights_verified": False,
        "taxonomic_identity_certified": False, "independence_certified": False, "model_eligible": False,
    }


def run(root, manifest, pin):
    with r.v._root_fd(root) as fd:
        raw = r.v._private_read(fd,manifest,r.MAX_JSON,"catalogue linkage review")
        r.v._pin(raw,pin,"catalogue linkage review")
        return evaluate(r.h._json(raw,"catalogue linkage review"))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    p.add_argument("--manifest",required=True)
    p.add_argument("--manifest-sha256",required=True)
    p.add_argument("--usage",required=True,choices=[r.USAGE])
    try:
        a=p.parse_args(argv)
        result=run(a.private_root,a.manifest,a.manifest_sha256)
    except (r.h.NasoFieldError,ValueError,TypeError,KeyError,OSError,ArithmeticError,RuntimeError):
        print("Catalogue linkage blocked: invalid metadata, paths or pins.",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
