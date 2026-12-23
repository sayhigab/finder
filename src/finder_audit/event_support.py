"""Event-balanced descriptions for correlated capture sequences.

Event identity is local to a camera group. Only aggregate statistics leave
this module; raw sequence identifiers are not added to prediction rows.
"""
from collections import defaultdict
import numpy as np

REPLICATES = 2000
MIN_GROUPS = 5
MAX_EVENT_DRAWS = 20_000_000
MAX_BLOCK_CELLS = 100_000


def _hierarchical_interval(camera_events, seed):
    """Resample cameras, then events within each selected camera instance."""
    groups = len(camera_events)
    if groups < MIN_GROUPS:
        return None, "too_few_groups"
    # Worst case, not just expected draw count. Do not silently reduce replicates.
    if REPLICATES * groups * max(len(x) for x in camera_events) > MAX_EVENT_DRAWS:
        return None, "draw_budget"
    rng = np.random.default_rng(seed)
    estimates = np.empty(REPLICATES)
    weights = np.full(groups, 1/groups)
    singleton = np.array([len(e) == 1 for e in camera_events])
    fixed = np.array([e[0] if len(e) == 1 else 0.0 for e in camera_events])
    block = max(1, min(64, MAX_BLOCK_CELLS // groups))
    for start in range(0, REPLICATES, block):
        count = min(block, REPLICATES-start)
        # Camera multiplicities are equivalent to sampling G camera indices.
        multiplicity = rng.multinomial(groups, weights, size=count)
        sums = multiplicity @ fixed
        for i, events in enumerate(camera_events):
            if singleton[i]:
                continue
            # Every repeated camera instance receives its own event resample.
            replicate_ids = np.repeat(np.arange(count), multiplicity[:, i])
            chunk = max(1, min(len(replicate_ids), MAX_BLOCK_CELLS // len(events)))
            for offset in range(0, len(replicate_ids), chunk):
                ids = replicate_ids[offset:offset+chunk]
                sampled = events[rng.integers(0, len(events), (len(ids), len(events)))].mean(axis=1)
                np.add.at(sums, ids, sampled)
        estimates[start:start+count] = sums/groups
    return [float(x) for x in np.quantile(estimates,[.025,.975])], None


def event_summary(observations, seed=42):
    """Observations are (camera, sequence, label, scalar outcome) tuples.

    An event outcome is the mean of its available frame outcomes, not
    a majority-vote prediction or a verified independent animal encounter.
    """
    events = defaultdict(lambda: [0, 0.0, set()])
    n = 0
    for camera, sequence, label, outcome in observations:
        item = events[camera, sequence]
        item[0] += 1
        item[1] += float(outcome)
        item[2].add(label)
        n += 1
    if not n:
        return {"n_images": 0, "n_events": 0, "n_groups": 0,
                "multi_image_events": 0, "mixed_label_events": 0,
                "max_images_per_event": 0, "single_event_groups": 0,
                "equal_event_mean": None, "equal_camera_event_mean": None,
                "hierarchical_bootstrap_95": None, "interval_unavailable_reason": "no_support"}
    groups = defaultdict(list)
    for (camera, _), (count, total, _) in sorted(events.items()):
        groups[camera].append(total/count)
    camera_events = [np.asarray(groups[g], dtype=float) for g in sorted(groups)]
    interval, reason = _hierarchical_interval(camera_events, seed)
    return {"n_images": n, "n_events": len(events), "n_groups": len(groups),
            "multi_image_events": sum(v[0] > 1 for v in events.values()),
            "mixed_label_events": sum(len(v[2]) > 1 for v in events.values()),
            "max_images_per_event": max(v[0] for v in events.values()),
            "single_event_groups": sum(len(v) == 1 for v in groups.values()),
            "equal_event_mean": float(sum(v[1]/v[0] for v in events.values())/len(events)),
            "equal_camera_event_mean": float(np.mean([v.mean() for v in camera_events])),
            "hierarchical_bootstrap_95": interval, "interval_unavailable_reason": reason}


def event_diagnostics(rows_and_sequences, seed=42):
    """Report event-balanced original accuracy and matched-control contrast."""
    original, matched = [], []
    for row, sequence in rows_and_sequences:
        label, preds = row["label"], row["predictions"]
        prefix = (row["group"], sequence, label)
        original.append((*prefix, int(preds["original"]["label"] == label)))
        if "foreground_masked" in preds and "random_background_masked" in preds:
            contrast = int(preds["random_background_masked"]["label"] == label) - int(
                preds["foreground_masked"]["label"] == label)
            matched.append((*prefix, contrast))
    return {"original_accuracy": event_summary(original, seed),
            "matched_control_contrast": event_summary(matched, seed)}
