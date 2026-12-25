"""Metadata-only preregistered expansion. Keep private manifest under runs/."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from species_gate_selection import OTHER, SPLITS, pick
from species_gate_media import SELECTED_SHA256 as GATE_SHA
from species_pilot_media import SELECTED_SHA256 as PILOT_SHA
from species_pilot_selection import KNOWN, PINNED, choose, digest, eligible_rows

SEED = "finder-species-expansion-v2"
IDENTITY = ("sequence", "image_id", "path")


def rank(*fields):
    return hashlib.sha256(json.dumps([SEED, *fields], separators=(",", ":"),
                                     ensure_ascii=True).encode()).hexdigest()


def encoded(rows):
    return json.dumps(rows, sort_keys=True, indent=2) + "\n"


def old_manifests(eligible):
    gate, pilot = [], []
    for split in SPLITS:
        for label in (*KNOWN, *OTHER[split], "empty"):
            candidates = eligible.get((split, label), [])
            quota = ({"train": 24, "val": 6, "test": 9}[split] if label in KNOWN
                     else {"train": 48, "val": 40, "test": 40}[split] if label == "empty"
                     else 24 if split == "train" else 20)
            gate.extend(pick(candidates, quota))
            if label in KNOWN or split != "train":
                old_quota = ({"train": 40, "val": 6, "test": 9}[split] if label in KNOWN
                             else 20 if label == "empty" else 10)
                pilot.extend(choose(candidates, old_quota, 3 if split == "train" else 2))
    for rows, pin in ((gate, GATE_SHA), (pilot, PILOT_SHA)):
        if hashlib.sha256(encoded(rows).encode()).hexdigest() != pin:
            raise ValueError("Historical manifest changed")
    return gate, pilot


def unique_events(rows):
    events = {}
    for r in rows:
        seq = r["sequence"]
        if seq not in events or rank("frame", r["image_id"]) < rank("frame", events[seq]["image_id"]):
            events[seq] = r
    return sorted(events.values(), key=lambda r: rank("event", r["sequence"]))


def choose_expansion(eligible, prior, quota=30, blank_quota=60):
    excluded = {f: {r[f] for r in prior} for f in IDENTITY}
    old_locations = {r["location"] for r in prior}

    def candidates(label):
        return unique_events(r for r in eligible.get(("train", label), [])
                             if r["split"] == "train" and r["label"] == label
                             and not any(r[f] in excluded[f] for f in IDENTITY))

    selected = []
    availability = {}
    for label in KNOWN:
        rows = candidates(label)
        availability[label] = len(rows)
        locations = Counter()
        used = set()
        chosen = []
        for stage in (0, 1, 2):
            for r in rows:
                loc, seq = r["location"], r["sequence"]
                if len(chosen) >= quota:
                    break
                if seq in used or locations[loc] >= (2 if stage == 2 else 1):
                    continue
                if stage == 0 and loc in old_locations:
                    continue
                chosen.append(r)
                used.add(seq)
                locations[loc] += 1
            if len(chosen) >= quota:
                break
        selected.extend(chosen)
    new_locations = {r["location"] for r in selected} - old_locations
    blank_rows = [r for r in candidates("empty") if r["location"] in new_locations
                  and r["bbox"] is None]
    availability["empty"] = len(blank_rows)
    blank_locations = set()
    for r in blank_rows:
        if len(blank_locations) >= blank_quota:
            break
        if r["location"] not in blank_locations:
            selected.append(r)
            blank_locations.add(r["location"])
    if any(len({r[f] for r in selected}) != len(selected) or
           {r[f] for r in selected} & excluded[f] for f in IDENTITY):
        raise ValueError("Overlapping event/image/path identities")
    return selected, {"available_events": availability,
                      "selected_counts": dict(Counter(r["label"] for r in selected)),
                      "animal_locations": len({r["location"] for r in selected if r["label"] != "empty"}),
                      "new_animal_locations": len(new_locations),
                      "blank_candidate_locations": len(blank_locations)}


def select(root, output):
    wanted = set(KNOWN) | {x for values in OTHER.values() for x in values}
    eligible, groups, _ = eligible_rows(root, wanted, include_train_empty=True)
    gate, pilot = old_manifests(eligible)
    rows, summary = choose_expansion(eligible, gate + pilot)
    if any(groups[r["location"]] != "train" for r in rows):
        raise ValueError("Non-training camera")
    output.mkdir(parents=True)
    manifest = output / "selection.json"
    manifest.write_text(encoded(rows))
    summary.update(source_sha256=PINNED, seed=SEED, selection_sha256=digest(manifest),
                   gate_sha256=GATE_SHA, pilot_sha256=PILOT_SHA)
    (output / "summary.json").write_text(encoded(summary))
    print(encoded(summary))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    select(a.metadata, a.output)
