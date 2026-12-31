"""Compare public-label support and reviewer concentration, offline.

Input is a private, minimal pseudonymized observation manifest derived from
current exact non-observer identifications and per-asset license metadata.
Public expertise evidence is an optional prioritization signal only; never
claims independent verification, truth, image eligibility, or model accuracy.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_registry as r

SCHEMA = "finder-inat-label-support-compare-v1"
TIERS = ("profile_plus_external_fish_science", "public_name_match_only",
         "documented_marine_field_guide_author")
HEX = re.compile(r"[a-f0-9]{64}")
TAXON = re.compile(r"[A-Z][a-z]+ [a-z][a-z-]+")
MAX_ROWS = 10000


def token(s):
    return isinstance(s, str) and HEX.fullmatch(s) is not None


def compare(manifest):
    r.keys(manifest, ("schema", "usage", "observations", "evidence"))
    if manifest["schema"] != SCHEMA or manifest["usage"] != "metadata_prioritization_only":
        r.fail("Explicit metadata-only scope required")
    if not isinstance(manifest["observations"], list) or not 1 <= len(manifest["observations"]) <= MAX_ROWS:
        r.fail("Bounded observations required")
    if not isinstance(manifest["evidence"], list) or len(manifest["evidence"]) > MAX_ROWS:
        r.fail("Bounded public evidence declarations required")
    counts = Counter()
    groups = defaultdict(list)
    seen = set()
    for row in manifest["observations"]:
        r.keys(row, ("observation_token", "species", "year", "open_photos", "exact_nonobserver_tokens"))
        who = row["exact_nonobserver_tokens"]
        if (not token(row["observation_token"]) or row["observation_token"] in seen
                or not isinstance(row["species"], str) or not TAXON.fullmatch(row["species"])
                or type(row["year"]) is not int or not 1800 <= row["year"] <= 2200
                or type(row["open_photos"]) is not int or not 1 <= row["open_photos"] <= 500
                or not isinstance(who, list) or len(who) > 500 or any(not token(x) for x in who)
                or len(set(who)) != len(who)):
            r.fail("Invalid or duplicate private observation or identifier token")
        seen.add(row["observation_token"])
        counts.update(who)
        groups[row["species"]].append(row)
    evidence = {}
    for item in manifest["evidence"]:
        r.keys(item, ("identifier_token", "tier"))
        x, tier = item["identifier_token"], item["tier"]
        if not token(x) or x not in counts or x in evidence or tier not in TIERS:
            r.fail("Unknown, duplicate, or invalid evidence token")
        evidence[x] = tier
    # Pseudonymous tokens are used only for deterministic tie-breaking, never output.
    most_common = sorted(counts, key=lambda x: (-counts[x], x))
    cut1 = set(most_common[:1])
    cut3 = set(most_common[:3])
    by_species = {}
    for label, rows in sorted(groups.items()):
        c = Counter()
        unique = set()
        tier_count = {tier: Counter(observations=0, open_photos=0, observed_2024_plus=0)
                      for tier in TIERS}
        for row in rows:
            who = set(row["exact_nonobserver_tokens"])
            unique.update(who)
            c["observations"] += 1
            c["open_photos"] += row["open_photos"]
            c["at_least_two_exact_nonobserver"] += len(who) >= 2
            c["at_least_three_exact_nonobserver"] += len(who) >= 3
            c["at_least_two_after_removing_top_one"] += len(who-cut1) >= 2
            c["at_least_two_after_removing_top_three"] += len(who-cut3) >= 2
            c["zero_after_removing_top_three"] += not bool(who-cut3)
            tier_set = {evidence[x] for x in who if x in evidence}
            for tier in tier_set:
                tier_count[tier]["observations"] += 1
                tier_count[tier]["open_photos"] += row["open_photos"]
                tier_count[tier]["observed_2024_plus"] += row["year"] >= 2024
            c["any_science_signal"] += bool(tier_set & set(TIERS[:2]))
            c["two_plus_science_signal_tokens"] += sum(evidence.get(x) in TIERS[:2] for x in who) >= 2
        by_species[label] = {**c, "distinct_exact_nonobserver_tokens": len(unique),
                             "declared_public_evidence_signals": tier_count}
    return {"schema": SCHEMA, "usage": "metadata_prioritization_only",
            "observations": len(seen), "unique_nonobserver_tokens": len(counts),
            "top_three_exact_nonobserver_votes": sum(counts[x] for x in cut3),
            "total_exact_nonobserver_votes": sum(counts.values()),
            "public_evidence_tokens_supplied": len(evidence),
            "by_species": by_species, "photos_inspected": False,
            "scientific_label_verified": False, "independence_certified": False,
            "model_eligible": False, "training_performed": False,
            "status": "metadata_only_not_validation"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    p.add_argument("--manifest", required=True)
    p.add_argument("--manifest-sha256", required=True)
    a = p.parse_args(argv)
    try:
        with v._root_fd(a.private_root) as fd:
            raw = v._private_read(fd, a.manifest, r.MAX_JSON, "private label support manifest")
            v._pin(raw, a.manifest_sha256, "private label support manifest")
            value = compare(h._json(raw, "private label support manifest"))
        print(json.dumps(value, sort_keys=True, indent=2, allow_nan=False))
    except (h.NasoFieldError, OSError, ValueError, TypeError, KeyError):
        print("Label support comparison blocked: invalid private metadata.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
