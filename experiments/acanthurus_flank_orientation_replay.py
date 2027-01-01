"""Compare fixed alignment routes under artificial flank shear; development only."""
import argparse
from collections import Counter
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from experiments import acanthurus_flank_band_replay as base
from experiments import acanthurus_noaa_pr2010_flank_resolution_replay as noaa

PLAN_SHA = "862ae1b9dd61d96ace3bd84b56ac2462e22d80252be4f5da4bcfd7ab365d1e7c"
READINGS = "4106438592c4ba92d648a0871bd01d752063803158b0651124035b0dfa174161"
CONFIRMS = "ecaf7ee98c8f4918f1f5b19170327424f2fc6666e52fd9d6ad5faa3d1f9c8106"
SLOPES = (-24, -12, 0, 12, 24)
ROUTES = ("fixed_profile", "fixed_coherence", "independent_rows", "slope_scan_coherence")


def normalize(im):
    return np.asarray(im.convert("L").resize((192, 64), Image.Resampling.BILINEAR), dtype=float)


def shift(gray, slope, xs):
    """Interpolate rows; outside support is undefined, never filled with a color."""
    if gray.shape != (64, 192) or slope not in SLOPES:
        raise ValueError("Unexpected input geometry or slope")
    offsets = np.linspace(-slope/2, slope/2, 64)
    return np.stack([np.interp(xs + offset, np.arange(192), row,
                               left=np.nan, right=np.nan)
                     for row, offset in zip(gray, offsets)])


def row_flags(gray):
    if gray.shape != (64, 192) or not np.isfinite(gray).all():
        raise ValueError("Padded or invalid pixels in analytical crop")
    peaks = base.troughs(base.residual(np.median(gray, axis=0)))
    rows = [base.troughs(base.residual(np.median(row, axis=0))) for row in np.split(gray, 4)]
    common = sum(sum(np.any(np.abs(row-peak) <= 4) for row in rows) >= 3 for peak in peaks)
    return bool(len(peaks) >= 3), bool(common >= 3), bool(sum(len(row) >= 3 for row in rows) >= 3)


def aligned(stressed, slope):
    interior = shift(stressed, slope, np.arange(30, 162))
    if not np.isfinite(interior).all():
        raise ValueError("Invalid padding entered central ROI")
    # Interpolate common interior to same analysis dimensions for all methods.
    return np.stack([np.interp(np.linspace(0, 131, 192), np.arange(132), row)
                     for row in interior])


def compare(gray, slope):
    # Stress and alignment are two distinct resampling operations.
    stressed = shift(gray, slope, np.arange(192))
    a, b, c = row_flags(aligned(stressed, 0))
    scan = any(row_flags(aligned(stressed, s))[1] for s in SLOPES)
    return dict(zip(ROUTES, (a, b, c, scan)))


def fixtures():
    xx, yy = np.meshgrid(np.arange(192), np.arange(64))
    vertical = 150 - 50 * (np.cos(xx*2*np.pi/24) > .65)
    horizontal = 150 - 50 * (np.cos(yy*2*np.pi/12) > .65)
    single = 150 - 50 * (abs(xx-96) < 4)
    flat = np.full((64,192), 150.)
    for x in (horizontal, single, flat):
        for slope in SLOPES:
            if any(compare(x, slope).values()):
                raise ValueError("Synthetic negative fixture triggered")
    for slope in SLOPES:
        if not compare(vertical, slope)["slope_scan_coherence"]:
            raise ValueError("Synthetic aligned positive fixture missed")
    return {"negative_derivatives": 15, "positive_derivatives": 5}


def bank_crops(folder):
    base.read_pin(folder, "flank-plan.json", base.PLAN)
    readings = base.read_pin(folder, "flank-readings-private.json", READINGS)
    confirms = base.read_pin(folder, "flank-confirmations-private.json", CONFIRMS)
    views = base.load_views(folder)
    # Reuse the complete original gate and its exact accounting before replay.
    baseline = base.evaluate(views, readings, confirms)
    counts = Counter()
    result = []
    for key, (im, box, mode) in views.items():
        states = [r[key]["state"] for r in readings]
        if states[0] not in (base.PRESENT, base.NOT_VISIBLE) or states[0] != states[1]:
            continue
        r = base.overlap(*[base.bounded(rr[key]["rect"], box or (0,0,*im.size)) for rr in readings])
        if r is None or any(c[key] != states[0] for c in confirms):
            continue
        counts[(mode, states[0])] += 1
        result.append((mode, states[0], im.crop(r)))
    for mode, c in baseline["modalities"].items():
        if counts[(mode, base.PRESENT)] != c["present"] or counts[(mode, base.NOT_VISIBLE)] != c["not_visible"]:
            raise ValueError("Original gate selection mismatch")
    if len(result) != 7:
        raise ValueError("Unexpected original cohort")
    return result


def noaa_crop(folder):
    baseline = noaa.run(folder)
    native = baseline["scale_results"][0]
    if native["two_reader_appearance"] != base.PRESENT or native["scale_percent"] != 100:
        raise ValueError("Native documentary confirmation changed")
    confirmations = json.loads(noaa.read_pin(folder, "flank-confirmations.json", noaa.CONFIRMATIONS))
    raw = noaa.read_pin(folder, "flank-blind/M.png", confirmations["image_sha256"]["M"])
    im = Image.open(io.BytesIO(raw))
    if im.size != tuple(native["dimensions"]):
        raise ValueError("Native documentary geometry changed")
    return "documentary_PR2010", base.PRESENT, im


def run(plan, bank, documentary):
    if base.digest(plan.read_bytes()) != PLAN_SHA:
        raise ValueError("Frozen plan changed")
    fixture_result = fixtures()
    cases = bank_crops(bank) + [noaa_crop(documentary)]
    by_group = {}
    for mode, state, im in cases:
        group = by_group.setdefault(mode, {}).setdefault(state, {"original_crops": 0, "native_original_flags": Counter(),
                                                               "stress_positive_flags": {str(s): Counter() for s in SLOPES}})
        group["original_crops"] += 1
        group["native_original_flags"].update(k for k,v in base.measure(im).items() if v)
        for slope in SLOPES:
            group["stress_positive_flags"][str(slope)].update(k for k,v in compare(normalize(im), slope).items() if v)
    for states in by_group.values():
        for group in states.values():
            group["native_original_flags"] = {k: group["native_original_flags"][k] for k in base.ROUTES}
            group["stress_positive_flags"] = {s: {k: c[k] for k in ROUTES} for s,c in group["stress_positive_flags"].items()}
    return {"schema":"finder-flank-orientation-stress-dev-v1", "usage":base.USAGE,
            "plan_sha256":PLAN_SHA, "original_crops":len(cases), "experimental_derivatives":len(cases)*len(SLOPES),
            "derivatives_separately_reviewed":False, "cohort":by_group, "synthetic_fixture_counts":fixture_result,
            "scientific_validation":False, "training_performed":False, "identified_taxon":None,
            "independence_certified":False, "biological_absence_inferred":False, "inference_eligible":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--bank", type=Path, required=True)
    p.add_argument("--documentary", type=Path, required=True)
    a=p.parse_args()
    print(json.dumps(run(a.plan,a.bank,a.documentary),sort_keys=True,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
