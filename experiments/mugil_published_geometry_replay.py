"""Recompute four published illustrative rows; no photos, fitting or classifier."""
import json
from decimal import Decimal, ROUND_HALF_EVEN
from fractions import Fraction
from finder_audit.silhouette_measurement import ratios, ideal_axis_scale, aspect_overlap_pairs

SOURCE = "https://doi.org/10.18817/repesca.v17i1.4426"
# Silva et al. (2026), tables 3–5, printed pp.108–109. Public CC BY 4.0
# numeric observations only, not a copy of the credited photographs.
# One row per nominal taxon is not a proven independent fish sample.
ROWS = (
    ("Mugil curema", 48230, 512, 138, "0.68", "3.71", "0.42"),
    ("Mugil liza", 62415, 585, 162, "0.66", "3.61", "0.58"),
    ("Mugil incilis", 44870, 540, 121, "0.69", "4.46", "0.37"),
    ("Mugil brevirostris", 39955, 498, 132, "0.61", "3.77", "0.49"),
)
BOUNDS = (Fraction(2, 100), Fraction(5, 100))


def display(value, places=6):
    return str((Decimal(value.numerator) / Decimal(value.denominator)).quantize(
        Decimal(10) ** -places, rounding=ROUND_HALF_EVEN))


def run():
    measured, results = {}, []
    for name, area, width, height, fill, aspect, texture in ROWS:
        m = ratios(area, width, height)
        measured[name] = m
        if ideal_axis_scale(m, Fraction(1)) != m:
            raise AssertionError("Isotropic scale invariant failed")
        results.append({
            "nominal_source_name": name,
            "declared_area_pixels": area, "declared_width_pixels": width,
            "declared_height_pixels": height,
            **{k: display(v) for k, v in m.items()},
            "published_2dp_fill_matches": display(m["bounding_box_fill"], 2) == fill,
            "published_2dp_aspect_matches": display(m["horizontal_vertical_aspect"], 2) == aspect,
            "reported_texture_not_recomputed": texture,
        })
    aspects = {name: m["horizontal_vertical_aspect"] for name, m in measured.items()}
    return {
        "schema": "finder-published-morphometry-replay-dev-v1",
        "usage": "development_only_not_independent",
        "documentary_only": True, "inference_eligible": False,
        "source": SOURCE, "source_locator": "Tables 3–5, pp. 108–109; Table 8, p. 111",
        "source_license": "CC BY 4.0 article; third-party photographs not acquired",
        "rows": results, "reported_rows": len(results),
        "individuals_or_independent_groups_certified": False,
        "all_published_geometry_matches_2dp": all(
            r["published_2dp_fill_matches"] and r["published_2dp_aspect_matches"] for r in results),
        "observed_numeric_order_descending": {
            k: sorted(measured, key=lambda n: (-measured[n][k], n))
            for k in ("bounding_box_fill", "horizontal_vertical_aspect",
                      "area_over_horizontal_extent_squared")},
        "ideal_axis_scale_sensitivity_only": {
            display(p, 2): [list(pair) for pair in aspect_overlap_pairs(aspects, p)]
            for p in BOUNDS},
        "isotropic_scale_invariant_ideal": True,
        "scale_bounds_are_counterfactual_not_empirical": True,
        "texture_recomputed": False,
        "photographs_acquired": 0, "identified_taxon": None, "confidence": None,
        "supported_taxonomic_rank": None, "independence_certified": False,
        "model_eligible": False, "training_performed": False,
        "scientific_validation": False, "status": "abstain",
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2, ensure_ascii=False))
