"""Bounded cross-split perceptual candidate detection.

A difference hash records local grayscale gradients. Similar fingerprints are
review candidates, not proof of duplicate content or leakage. Crop/rotation
and low-texture images are important limitations.
"""
from collections import defaultdict
from functools import lru_cache
from PIL import Image
import numpy as np

def difference_hash(im):
    """Return a 64-bit fingerprint, invariant to input dimensions."""
    pixels = np.asarray(im.convert("L").resize((9, 8), Image.Resampling.LANCZOS))
    bits = (pixels[:, 1:] > pixels[:, :-1]).ravel()
    return int.from_bytes(np.packbits(bits).tobytes(), "big")

@lru_cache(maxsize=1)
def _low_frequency_basis():
    """First 8 orthonormal DCT-II vectors for a 32-pixel axis."""
    positions=np.arange(32,dtype=float)+0.5
    frequencies=np.arange(8,dtype=float)[:,None]
    basis=np.cos(np.pi*frequencies*positions/32)*np.sqrt(2/32)
    basis[0]/=np.sqrt(2)
    return basis

def perceptual_hash(im):
    """Independent NumPy pHash implementation; frequency-based 64-bit signal.

    Inspired by imagededup's PHash algorithm (32-pixel grayscale, low-frequency
    DCT coefficients and median excluding DC), not its library implementation.
    Use a normalized DCT basis and suppress numerical residue near zero.
    """
    pixels=np.asarray(im.convert("L").resize((32,32),Image.Resampling.LANCZOS),dtype=float)
    basis=_low_frequency_basis()
    coefficients=basis@pixels@basis.T
    coefficients[np.abs(coefficients)<1e-7]=0
    flattened=coefficients.ravel()
    median=np.median(flattened[1:])
    return int.from_bytes(np.packbits(flattened>=median).tobytes(),"big")

def _chunks(value, parts):
    # With at most parts-1 differing bits, a pair must share one exact block.
    width, extra = divmod(64, parts)
    shift = 0
    for i in range(parts):
        size = width + (i < extra)
        yield i, (value >> shift) & ((1 << size) - 1)
        shift += size

def perceptual_candidates(samples, threshold=6, max_comparisons=2_000_000,
                          max_matches=1000,method="dhash",rank_secondary=False):
    """Find cross-split perceptual candidates within Hamming distance, subject to budgets.

    Results reference one-based manifest sample ordinals (excluding the header),
    not file paths. A budget hit is explicitly incomplete; zero results from an
    incomplete run never establishes absence of candidates. The comparison
    budget counts cross-split distinct-hash checks per current sample.
    """
    if not isinstance(threshold, int) or not 0 <= threshold <= 8:
        raise ValueError("Near-duplicate threshold must be an integer from 0 to 8")
    if not all(isinstance(n, int) and n > 0 for n in (max_comparisons, max_matches)):
        raise ValueError("Near-duplicate budgets must be positive")
    if method not in {"dhash","phash"}:
        raise ValueError("Near-duplicate method must be dhash or phash")
    primary_fn=difference_hash if method=="dhash" else perceptual_hash
    secondary_fn=perceptual_hash if method=="dhash" else difference_hash
    other_method="phash" if method=="dhash" else "dhash"
    secondary_by_ordinal={}
    buckets = defaultdict(set)
    seen = defaultdict(lambda: defaultdict(list))
    splits_seen = set()
    matches = []
    comparisons = 0
    processed = 0
    def output(reason=None):
        # Secondary distance prioritizes candidates; it never removes a primary hit.
        if rank_secondary:
            matches.sort(key=lambda pair:(pair["secondary_hamming_distance"]>threshold,
                pair["hamming_distance"]+pair["secondary_hamming_distance"],
                pair["first_sample"],pair["second_sample"]))
        return {"algorithm": method+"64_grayscale", "threshold": threshold,
                "secondary_algorithm":other_method+"64_grayscale" if rank_secondary else None,
                "ranking":"agreement_then_sum" if rank_secondary else "discovery_order",
                "ranking_scope":"complete" if reason is None else "partial_candidates_only",
                "max_comparisons": max_comparisons, "max_matches": max_matches,
                "comparisons": comparisons, "processed_samples": processed,
                "search_complete": reason is None, "stop_reason": reason,
                "candidate_count": len(matches), "candidates": matches}
    for ordinal, sample in enumerate(samples, 1):
        with Image.open(sample.path) as im:
            fingerprint = primary_fn(im)
            if rank_secondary:
                secondary_by_ordinal[ordinal]=secondary_fn(im)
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
                    pair={"first_sample":previous,"second_sample":ordinal,
                          "first_split":split,"second_split":sample.split,
                          "hamming_distance":distance}
                    if rank_secondary:
                        pair["secondary_hamming_distance"]=(secondary_by_ordinal[previous]^secondary_by_ordinal[ordinal]).bit_count()
                    matches.append(pair)
        seen[fingerprint][sample.split].append(ordinal)
        for key in keys:
            buckets[(sample.split, *key)].add(fingerprint)
        splits_seen.add(sample.split)
        processed += 1
    return output()
