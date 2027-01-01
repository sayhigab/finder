"""Descriptive source-morphometry comparison, NOT an image classifier or benchmark.

Compare three fixed representations on published companion-table Acanthuridae
rows only. The pairs share rows, source identity is not verified, and numeric
annotations are not features extracted by Finder from new images.
"""
import argparse
from collections import Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np

SCHEMA = "finder-coral-morphometry-preflight-v1"
TRAITS = ("BodyAR", "CaudalAR", "CaudalFL", "CaudalPT", "DorsalS", "EyeP", "EyeS",
          "HeadD", "HeadL", "LJawL", "OralGP", "PectoAR", "PectoP")
BODY_ONLY = ("BodyAR", "EyeP", "EyeS", "HeadD", "HeadL")
MAX_BYTES = 2 * 1024 * 1024


def procrustes_distance(first, second):
    """Pairwise proper-rotation distance, excluding reflection and scale."""
    def normalized(points):
        centered = points - points.mean(axis=0)
        norm = np.linalg.norm(centered)
        if not np.isfinite(norm) or norm <= 1e-12:
            raise ValueError("Degenerate landmark coordinates")
        return centered / norm
    a, b = normalized(first), normalized(second)
    u, _, vh = np.linalg.svd(a.T @ b)
    sign = 1 if np.linalg.det(u @ vh) >= 0 else -1
    transform = u @ np.diag([1, sign]) @ vh
    return float(np.linalg.norm(a @ transform - b))


def concordance(positive, negative):
    """P(distance for same label < distance for different label), ties half.

    This is an empirical pair-distance summary, not independent sample AUC,
    classification accuracy, calibrated probability, or an uncertainty bound.
    """
    if not positive or not negative:
        return None
    ordered = np.sort(np.round(negative, 10))
    p = np.round(positive, 10)
    left = np.searchsorted(ordered, p, side="left")
    right = np.searchsorted(ordered, p, side="right")
    return round(float(np.sum(len(ordered)-right + (right-left)*.5) /
                       (len(ordered)*len(p))), 6)


def summarize(rows):
    """rows: (source row key, source species, numeric ratios, 12x2 landmarks)."""
    rows = sorted(rows, key=lambda r: r[0])
    if not 2 <= len(rows) <= 200 or len({r[0] for r in rows}) != len(rows):
        raise ValueError("Invalid row support or duplicate key")
    species = [r[1] for r in rows]
    if any(not isinstance(s, str) or len(s.split()) != 2 for s in species):
        raise ValueError("Expected source binomials")
    genus = [s.split()[0] for s in species]
    ratios = np.asarray([r[2] for r in rows], dtype=float)
    landmarks = np.asarray([r[3] for r in rows], dtype=float)
    if ratios.shape != (len(rows), 13) or landmarks.shape != (len(rows), 12, 2):
        raise ValueError("Invalid trait or landmark dimensions")
    if not np.isfinite(ratios).all() or not np.isfinite(landmarks).all():
        raise ValueError("Non-finite source measurements")
    scale = ratios.std(axis=0)
    if np.any(scale <= 1e-12):
        raise ValueError("Degenerate ratio variation")
    standardized = (ratios - ratios.mean(axis=0)) / scale
    subset = [TRAITS.index(t) for t in BODY_ONLY]
    scopes = {"all_acanthuridae_genus": (list(range(len(rows))), genus),
              "acanthurus_species": ([i for i,g in enumerate(genus) if g == "Acanthurus"], species),
              "naso_species": ([i for i,g in enumerate(genus) if g == "Naso"], species)}
    distances = {name: {} for name in ("all_13_ratios", "body_head_5_ratios", "12_landmark_procrustes")}
    for i,j in combinations(range(len(rows)), 2):
        delta = standardized[i]-standardized[j]
        distances["all_13_ratios"][i,j] = float(np.linalg.norm(delta) / np.sqrt(13))
        distances["body_head_5_ratios"][i,j] = float(np.linalg.norm(delta[subset]) / np.sqrt(5))
        distances["12_landmark_procrustes"][i,j] = procrustes_distance(landmarks[i], landmarks[j])
    result = {}
    for scope, (indices, labels) in scopes.items():
        pairs = list(combinations(indices, 2))
        same = [(i,j) for i,j in pairs if labels[i]==labels[j]]
        diff = [(i,j) for i,j in pairs if labels[i]!=labels[j]]
        result[scope] = {"source_rows": len(indices), "source_label_counts": dict(sorted(Counter(labels[i] for i in indices).items())),
                         "same_label_pairs": len(same), "different_label_pairs": len(diff),
                         "representations": {name: {"distance_order_concordance": concordance([d[p] for p in same], [d[p] for p in diff]),
                                                     "same_median": round(float(np.median([d[p] for p in same])), 6) if same else None,
                                                     "different_median": round(float(np.median([d[p] for p in diff])), 6) if diff else None}
                                             for name,d in distances.items()}}
    return result


def ratio_integrity(matrix):
    """Source-definition checks, not an imputation or inferred transformation.

    CaudalFL is medial ray / longest ray, so values greater than one violate
    its published definition. All-integer values in usually continuous ratios
    merit review, not automatic rescaling or assumed rank conversion.
    """
    values = np.asarray(matrix, dtype=float)
    if values.ndim != 2 or values.shape[1] != len(TRAITS) or not len(values) or not np.isfinite(values).all():
        raise ValueError("Invalid source ratio table")
    integral = [k for i,k in enumerate(TRAITS) if np.all(values[:,i] == np.floor(values[:,i]))]
    caudal = values[:, TRAITS.index("CaudalFL")]
    invalid = int(np.sum((caudal <= 0) | (caudal > 1)))
    suspect = sorted(set(integral) | ({"CaudalFL"} if invalid else set()))
    return {"rows": len(values), "all_integer_columns": integral,
            "caudal_fl_outside_positive_unit_ratio": invalid,
            "suspect_columns": suspect,
            "full_13_biological_interpretation_blocked": bool(suspect),
            "body_head_5_blocked_by_these_checks": bool(set(BODY_ONLY) & set(suspect)),
            "corrected_values_inferred": False}


def run(path, expected_sha):
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if not 0 < len(raw) <= MAX_BYTES or hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError("Source pin or size mismatch")
    # Optional offline reader; no source code execution or network retrieval.
    import rdata
    from io import BytesIO
    data = rdata.read_rda(BytesIO(raw))
    traits = data["traits"]
    landmarks = data["landmarks"]["coo"]
    outlines = data["outlines"]["coo"]
    if list(traits.columns) != ["species", "family", *TRAITS] or not traits.index.is_unique:
        raise ValueError("Unexpected table layout or row keys")
    if list(traits.index) != list(landmarks) or list(traits.index) != list(outlines):
        raise ValueError("Source row alignment mismatch")
    rows = [(str(idx), str(t["species"]), [float(t[k]) for k in TRAITS], landmarks[idx])
            for idx,t in traits.iterrows() if t["family"] == "Acanthuridae"]
    return {"schema": SCHEMA, "source_sha256": expected_sha, "source_rows": len(traits),
            "source_observed_species": int(traits.species.nunique()),
            "source_families": dict(sorted(Counter(map(str,traits.family)).items())),
            "standardization_scope": "companion Acanthuridae source rows; no prediction",
            "standardization_rows": len(rows),
            "body_head_ratio_names": list(BODY_ONLY), "scopes": summarize(rows),
            "source_ratio_integrity": ratio_integrity(traits[list(TRAITS)].to_numpy()),
            "acanthuridae_ratio_integrity": ratio_integrity([r[2] for r in rows]),
            "source_rows_not_confirmed_independent": True, "pixels_verified": False,
            "identity_verified": False, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "brazilian_target_species_in_source": len(
                set(map(str, traits.species)) & {"Acanthurus bahianus", "Acanthurus chirurgus", "Acanthurus coeruleus"})}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rdata", type=Path, required=True)
    p.add_argument("--sha256", required=True)
    a = p.parse_args(argv)
    try:
        result = run(a.rdata, a.sha256)
    except (ValueError, OSError, ImportError, KeyError, TypeError):
        print("Morphometry preflight blocked: invalid source, layout, or optional reader.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
