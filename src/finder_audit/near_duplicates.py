"""Bounded cross-split perceptual candidate detection.

A difference hash records local grayscale gradients. Similar fingerprints are
review candidates, not proof of duplicate content or leakage. Crop/rotation
and low-texture images are important limitations.
"""
from collections import defaultdict
from PIL import Image
import numpy as np

def difference_hash(im):
    """Return a 64-bit fingerprint, invariant to input dimensions."""
    pixels = np.asarray(im.convert("L").resize((9, 8), Image.Resampling.LANCZOS))
    bits = (pixels[:, 1:] > pixels[:, :-1]).ravel()
    return int.from_bytes(np.packbits(bits).tobytes(), "big")

def _chunks(value, parts):
    # With at most parts-1 differing bits, a pair must share one exact block.
    width, extra = divmod(64, parts)
    shift = 0
    for i in range(parts):
        size = width + (i < extra)
        yield i, (value >> shift) & ((1 << size) - 1)
        shift += size

def perceptual_candidates(samples, threshold=6, max_comparisons=2_000_000,
                          max_matches=1000):
    """Find cross-split dHash pairs within Hamming distance, subject to budgets.

    Results reference one-based manifest sample ordinals (excluding the header),
    not file paths. A budget hit is explicitly incomplete; zero results from an
    incomplete run never establishes absence of candidates. The comparison
    budget counts cross-split distinct-hash checks per current sample.
    """
    if not isinstance(threshold, int) or not 0 <= threshold <= 8:
        raise ValueError("Near-duplicate threshold must be an integer from 0 to 8")
    if not all(isinstance(n, int) and n > 0 for n in (max_comparisons, max_matches)):
        raise ValueError("Near-duplicate budgets must be positive")
    buckets = defaultdict(set)
    seen = defaultdict(lambda: defaultdict(list))
    splits_seen = set()
    matches = []
    comparisons = 0
    processed = 0
    def output(reason=None):
        return {"algorithm": "dhash64_grayscale", "threshold": threshold,
                "max_comparisons": max_comparisons, "max_matches": max_matches,
                "comparisons": comparisons, "processed_samples": processed,
                "search_complete": reason is None, "stop_reason": reason,
                "candidate_count": len(matches), "candidates": matches}
    for ordinal, sample in enumerate(samples, 1):
        with Image.open(sample.path) as im:
            fingerprint = difference_hash(im)
        keys = list(_chunks(fingerprint, threshold + 1))
        possible = set().union(*(buckets.get((split, *k), ()) for split in splits_seen
                                 if split != sample.split for k in keys))
        for prev_hash in sorted(possible):
            prior = seen[prev_hash]
            if all(split == sample.split for split in prior):
                continue
            if comparisons >= max_comparisons:
                return output("comparison_budget")
            comparisons += 1
            distance = (fingerprint ^ prev_hash).bit_count()
            if distance > threshold:
                continue
            for split, ordinals in sorted(prior.items()):
                if split == sample.split:
                    continue
                for previous in ordinals:
                    if len(matches) >= max_matches:
                        return output("match_budget")
                    matches.append({"first_sample": previous, "second_sample": ordinal,
                                    "first_split": split, "second_split": sample.split,
                                    "hamming_distance": distance})
        seen[fingerprint][sample.split].append(ordinal)
        for key in keys:
            buckets[(sample.split, *key)].add(fingerprint)
        splits_seen.add(sample.split)
        processed += 1
    return output()
