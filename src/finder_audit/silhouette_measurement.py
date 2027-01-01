"""Measurement-only geometry for a declared foreground count and pixel box.

Does not segment an image, identify any anatomical endpoint, infer a taxon or
certify that the supplied measurements came from a real silhouette.
"""
from fractions import Fraction
from itertools import combinations


def ratios(area: int, width: int, height: int) -> dict[str, Fraction]:
    """Use unambiguous names; raw pixel dimensions are not biological lengths."""
    if any(type(v) is not int or v <= 0 for v in (area, width, height)):
        raise ValueError("Positive integer pixel measurements required")
    if area > width * height:
        raise ValueError("Foreground area cannot exceed its bounding rectangle")
    return {
        "bounding_box_fill": Fraction(area, width * height),
        "horizontal_vertical_aspect": Fraction(width, height),
        "area_over_horizontal_extent_squared": Fraction(area, width * width),
    }


def ideal_axis_scale(metrics: dict[str, Fraction], x_over_y: Fraction):
    """Counterfactual continuous scaling, not a raster or pose measurement.

    The ratio of horizontal to vertical scale suffices. An isotropic resize has
    ratio 1. The computed output does not model aliasing, segmentation errors,
    foreshortening, perspective, marks, fin posture or actual camera behavior.
    """
    if type(x_over_y) is not Fraction or x_over_y <= 0:
        raise ValueError("Positive rational scale ratio required")
    return {
        "bounding_box_fill": metrics["bounding_box_fill"],
        "horizontal_vertical_aspect": metrics["horizontal_vertical_aspect"] * x_over_y,
        "area_over_horizontal_extent_squared": (
            metrics["area_over_horizontal_extent_squared"] / x_over_y),
    }


def aspect_overlap_pairs(named_aspects: dict[str, Fraction], relative: Fraction):
    """Return pairs whose hypothetical independent scale intervals intersect.

    These are deterministic sensitivity bounds, not confidence intervals or a
    measurement of photographic uncertainty. Inclusive boundary is intentional.
    """
    if type(relative) is not Fraction or not 0 <= relative < 1:
        raise ValueError("Relative bound must be rational and in [0, 1)")
    if any(type(value) is not Fraction or value <= 0 for value in named_aspects.values()):
        raise ValueError("Positive rational aspects required")
    pairs = []
    for a, b in combinations(sorted(named_aspects), 2):
        x, y = sorted((named_aspects[a], named_aspects[b]))
        if x * (1 + relative) >= y * (1 - relative):
            pairs.append((a, b))
    return pairs
