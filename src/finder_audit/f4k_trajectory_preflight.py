"""Metadata-only trajectory leakage experiment on Fish4Knowledge recognition labels.

The source labels clusters, not independently resolved species or individuals.
The file's tracking token groups observations from the same trajectory only.
No image, camera identity, training, or biological independence is inferred.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys

SPLITS = ("train", "validation", "test")
WEIGHTS = (70, 15, 15)
SEED = "finder-f4k-metadata-v1"
MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 100_000
NAME = re.compile(r"([0-9]{11,12})_([0-9]{5})")
SCHEMA = "finder-f4k-trajectory-preflight-v1"


def digest(value):
    return hashlib.sha256(value).hexdigest()


def rank(domain, token):
    return digest(f"{SEED}:{domain}:{token}".encode("ascii"))


def hash_split(domain, token):
    value = int(rank(domain, token), 16) % 100
    return SPLITS[0 if value < 70 else 1 if value < 85 else 2]


def parse(raw):
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("Metadata size out of bounds")
    reader = csv.reader(io.StringIO(raw.decode("ascii"), newline=""), strict=True)
    if next(reader, None) != ["file_name", "cluster_id"]:
        raise ValueError("Unexpected source columns")
    rows, fish_ids = [], set()
    for line in reader:
        if len(rows) >= MAX_ROWS or len(line) != 2:
            raise ValueError("Invalid bounded row")
        match = NAME.fullmatch(line[0])
        if not match or line[1] not in {str(i) for i in range(1, 24)}:
            raise ValueError("Invalid filename or source cluster")
        track, fish_id = match.groups()
        if not int(fish_id) or fish_id in fish_ids:
            raise ValueError("Repeated or invalid global fish ID")
        fish_ids.add(fish_id)
        rows.append((track, fish_id, int(line[1])))
    if not rows:
        raise ValueError("Missing records")
    return rows


def balanced_tracks(groups):
    # Largest trajectories first. Minimize incremental class-weighted squared
    # deviation from the fixed row targets, using rational integer arithmetic.
    totals = Counter(c for group in groups.values() for _, c in group)
    assigned = {s: Counter() for s in SPLITS}
    mapping = {}
    for track in sorted(groups, key=lambda t: (-len(groups[t]), rank("order", t))):
        counts = Counter(c for _, c in groups[track])
        # Common denominators are unnecessary if Fraction is used; compare
        # exact costs to make replay stable across Python platforms.
        from fractions import Fraction
        def cost(split):
            target_pct = WEIGHTS[SPLITS.index(split)]
            return sum(Fraction((100 * (assigned[split][c] + n) - target_pct * totals[c])**2
                                - (100 * assigned[split][c] - target_pct * totals[c])**2,
                                totals[c]**2) for c, n in counts.items())
        choice = min(SPLITS, key=lambda s: (cost(s), rank(s, track)))
        assigned[choice].update(counts)
        mapping[track] = choice
    return mapping


def summarize(groups, split_for):
    row_counts = Counter()
    tracks_by_split = defaultdict(set)
    cluster_rows = defaultdict(Counter)
    cluster_tracks = defaultdict(lambda: defaultdict(set))
    crossing, affected = set(), 0
    leaked = Counter()
    for track, group in groups.items():
        memberships = set()
        for fish_id, c in group:
            split = split_for(track, fish_id)
            memberships.add(split)
            row_counts[split] += 1
            tracks_by_split[split].add(track)
            cluster_rows[c][split] += 1
            cluster_tracks[c][split].add(track)
        if len(memberships) > 1:
            crossing.add(track)
            affected += len(group)
            leaked.update(c for _, c in group)
    return {
        "rows_per_split": {s: row_counts[s] for s in SPLITS},
        "tracks_per_split": {s: len(tracks_by_split[s]) for s in SPLITS},
        "cross_split_tracks": len(crossing),
        "rows_in_cross_split_tracks": affected,
        "clusters": {str(c): {
            "rows": {s: cluster_rows[c][s] for s in SPLITS},
            "tracks": {s: len(cluster_tracks[c][s]) for s in SPLITS},
            "rows_in_cross_split_tracks": leaked[c]}
            for c in sorted(cluster_rows)},
    }


def run(raw, expected_sha):
    if digest(raw) != expected_sha:
        raise ValueError("Metadata digest mismatch")
    rows = parse(raw)
    groups = defaultdict(list)
    for track, fish_id, c in rows:
        groups[track].append((fish_id, c))
    balanced = balanced_tracks(groups)
    return {"schema": SCHEMA, "source_sha256": expected_sha,
            "metadata_only": True, "rows": len(rows), "trajectory_tokens": len(groups),
            "multi_cluster_trajectory_tokens": sum(len({c for _, c in g}) > 1 for g in groups.values()),
            "largest_trajectory_rows": max(map(len, groups.values())),
            "clusters": len({c for _, _, c in rows}),
            "seed": SEED, "nominal_row_targets_pct": dict(zip(SPLITS, WEIGHTS)),
            "strategies": {
                "row_hash": summarize(groups, lambda t, f: hash_split("row", t+"_"+f)),
                "trajectory_hash": summarize(groups, lambda t, f: hash_split("trajectory", t)),
                "trajectory_class_balanced": summarize(groups, lambda t, f: balanced[t]),
            },
            "pixels_verified": False, "identity_verified": False, "camera_groups_verified": False,
            "model_eligible": False, "training_performed": False, "scientific_validation": False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--sha256", required=True)
    a = p.parse_args(argv)
    try:
        with a.metadata.open("rb") as f:
            result = run(f.read(MAX_BYTES + 1), a.sha256)
    except (ValueError, OSError, UnicodeError, csv.Error):
        print("F4K preflight blocked: invalid metadata or digest.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
