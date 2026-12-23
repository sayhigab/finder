"""Matched foreground vs same-area background control on a common subset."""
from collections import defaultdict
import numpy as np

VARIANTS = ("original", "foreground_masked", "random_background_masked")


def matched_control(rows, seed=42):
    """Summarize paired contrast; missing controls and scores are not zeros.

    Accuracy contrast is control correctness minus foreground correctness,
    equivalent to the foreground drop minus the same-area control drop.
    Positive values indicate the foreground intervention reduced accuracy more.
    Groups, not individual rows, are resampled for the descriptive interval.
    """
    matched = [r for r in rows if all(k in r["predictions"] for k in VARIANTS)]
    n = len(matched)
    result = {"total_n": len(rows), "n": n, "missing_control_n": len(rows)-n,
              "original_accuracy": None, "foreground_accuracy": None,
              "control_accuracy": None, "foreground_drop": None,
              "control_drop": None, "accuracy_contrast": None,
              "fixed_true_class": {"n": 0, "foreground_drop": None,
                                   "control_drop": None, "contrast": None},
              "camera_cluster": {"n_groups": 0, "equal_camera_contrast": None,
                                 "bootstrap_95": None}}
    if not n:
        return result
    correct = {k: [int(r["predictions"][k]["label"] == r["label"]) for r in matched]
               for k in VARIANTS}
    original, foreground, control = (sum(correct[k])/n for k in VARIANTS)
    contrast = [c-f for c, f in zip(correct[VARIANTS[2]], correct[VARIANTS[1]])]
    result.update(original_accuracy=original, foreground_accuracy=foreground,
                  control_accuracy=control, foreground_drop=original-foreground,
                  control_drop=original-control, accuracy_contrast=sum(contrast)/n)
    groups = defaultdict(list)
    score_drops = []
    for row, effect in zip(matched, contrast):
        groups[row["group"]].append(effect)
        scores = [row["predictions"][k].get("class_probabilities") for k in VARIANTS]
        target = row["label"]
        if (all(s is not None for s in scores)
                and all(s.keys() == scores[0].keys() for s in scores[1:])
                and target in scores[0]):
            original_score, foreground_score, control_score = (s[target] for s in scores)
            score_drops.append((original_score-foreground_score, original_score-control_score,
                                control_score-foreground_score))
    if score_drops:
        means = np.asarray(score_drops, dtype=float).mean(axis=0)
        result["fixed_true_class"] = {"n": len(score_drops), "foreground_drop": float(means[0]),
                                      "control_drop": float(means[1]), "contrast": float(means[2])}
    group_means = np.array([np.mean(groups[g]) for g in sorted(groups)], dtype=float)
    cluster = {"n_groups": len(group_means), "equal_camera_contrast": float(group_means.mean()),
               "bootstrap_95": None}
    if len(group_means) >= 5:
        rng = np.random.default_rng(seed)
        # Bound resample blocks so many groups do not require a massive matrix.
        replicates = np.empty(2000, dtype=float)
        block = max(1, min(2000, 1_000_000 // len(group_means)))
        for offset in range(0, 2000, block):
            stop = min(offset+block, 2000)
            draw = rng.integers(0, len(group_means), (stop-offset, len(group_means)))
            replicates[offset:stop] = group_means[draw].mean(axis=1)
        cluster["bootstrap_95"] = [float(x) for x in np.quantile(replicates, [.025, .975])]
    result["camera_cluster"] = cluster
    return result
