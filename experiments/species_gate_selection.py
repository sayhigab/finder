"""Choose the fixed gate-development cohort from pinned WCS source metadata."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from species_pilot_selection import KNOWN, UNKNOWN, PINNED, digest, eligible_rows, choose

SEED = "finder-species-gate-v1"
OTHER = {"train": ("puma concolor", "cerdocyon thous"), **UNKNOWN}
SPLITS = ("train", "val", "test")


def rank(*fields):
    return hashlib.sha256(json.dumps([SEED, *fields], separators=(",", ":"),
                                    ensure_ascii=True).encode()).hexdigest()


def pick(rows, quota, cap=2):
    events = {}
    for row in rows:
        seq = row["sequence"]
        if seq not in events or rank("frame", row["image_id"]) < rank("frame", events[seq]["image_id"]):
            events[seq] = row
    locations = Counter()
    selected = []
    for row in sorted(events.values(), key=lambda r: rank("event", r["sequence"])):
        if locations[row["location"]] < cap:
            selected.append(row)
            locations[row["location"]] += 1
        if len(selected) == quota:
            break
    return selected


def select(root):
    wanted = set(KNOWN) | set(x for values in OTHER.values() for x in values)
    eligible, groups, matched = eligible_rows(root, wanted, include_train_empty=True)
    rows, previous = [], []
    availability, shortages = {}, {}
    for split in SPLITS:
        for label in (*KNOWN, *OTHER[split], "empty"):
            candidates = eligible.get((split, label), [])
            quota = ({"train": 24, "val": 6, "test": 9}[split] if label in KNOWN
                     else {"train": 48, "val": 40, "test": 40}[split] if label == "empty"
                     else 24 if split == "train" else 20)
            chosen = pick(candidates, quota)
            rows.extend(chosen)
            key = f"{split}/{label}"
            availability[key] = len({r["sequence"] for r in candidates})
            if len(chosen) != quota:
                shortages[key] = quota - len(chosen)
            if label in KNOWN or split != "train":
                old_quota = ({"train": 40, "val": 6, "test": 9}[split] if label in KNOWN
                             else 20 if label == "empty" else 10)
                previous.extend(choose(candidates, old_quota, 3 if split == "train" else 2))
    for field in ("sequence", "image_id", "path"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError("Repeated " + field)
    if any(groups[r["location"]] != r["split"] for r in rows):
        raise ValueError("Location split mismatch")
    previous_events = {r["sequence"] for r in previous}
    summary = {"source_sha256": PINNED, "seed": SEED, "eligible_events": availability,
               "shortages": shortages, "matched_box_rows": matched,
               "selected_counts": dict(Counter(f"{r['split']}/{r['label']}" for r in rows)),
               "location_counts": {s: len({r["location"] for r in rows if r["split"] == s}) for s in SPLITS},
               "overlap_previous_events": dict(Counter(r["split"] for r in rows if r["sequence"] in previous_events)),
               "reconstructed_previous_selection_sha256": hashlib.sha256(
                   (json.dumps(previous, sort_keys=True, indent=2)+"\n").encode()).hexdigest()}
    return rows, summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error("Choose new private output")
    rows, summary = select(a.metadata)
    a.output.mkdir(parents=True)
    manifest = a.output/"selection.json"
    manifest.write_text(json.dumps(rows, sort_keys=True, indent=2)+"\n")
    summary["selection_sha256"] = digest(manifest)
    (a.output/"summary.json").write_text(json.dumps(summary, sort_keys=True, indent=2)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
