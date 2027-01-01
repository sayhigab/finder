"""Compare three fixed apparent flank-pattern measurements, not a taxon rule."""
import argparse
from collections import Counter
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi, signal

from experiments.acanthurus_field_mask_comparison import load_field
from experiments.acanthurus_controlled_silhouette_replay import load_previews, digest, USAGE

PLAN = "95262cf7b5486ea05c160f5deac06af4ec866cc64849c6af364d1e01ad62e79c"
SELECTION = "b6e4f19000fd454f9bd6d899793fa0a6970dc88f1a3f81148dde2723f5c7f042"
FIRST = "688338ddebb68c7e6047fc01a360bde0affc1832618c079867dc28d9eb48eec8"
REMAINING = "f691dcb0365116a59ef4c00172107f3ed6e2b72484867bf09bf78bfcad6011e7"
CONTROL = "fa0e6071c8e729677707edb01e369c8535fc25235301c046c5241a0d19e7af05"
ROUTES = ("profile_troughs", "row_coherence", "spectral_periodicity")
PRESENT = "visible_repeated_bands"
NOT_VISIBLE = "not_visible_in_adequate_flank"
UNKNOWN = "uncertain"


def read_pin(folder, name, sha):
    raw = (folder/name).read_bytes()
    if digest(raw) != sha:
        raise ValueError("Input changed")
    return json.loads(raw)


def load_views(folder):
    selection = read_pin(folder, "flank-selection-private.json", SELECTION)
    wave1 = load_field(folder, read_pin(folder, "field-segmentation-selection-private.json", FIRST))
    wave2 = load_field(folder, read_pin(folder, "field-wave2-selection-private.json", REMAINING), remainder=True)
    control = load_previews(folder, read_pin(folder, "selection-private.json", CONTROL))
    out = {}
    for i, d in enumerate(selection, 1):
        q = f"F{i:02d}"
        if d["anonymous"] != q:
            raise ValueError("Noncanonical view order")
        t = d["previous_anonymous"]
        if i <= 4:
            im, box = wave1[t]
        elif i <= 8:
            im, box = wave2[t]
        else:
            im, box = control[t], None
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        if (digest(buf.getvalue()) != d["preview_sha256"] or
                im.size != (d["width"], d["height"]) or box != d["rect"]):
            raise ValueError("View changed")
        out[q] = (im, box, d["modality"])
    if len(out) != 10:
        raise ValueError("Scope changed")
    return out


def bounded(rect, bounds):
    if (not isinstance(rect, list) or len(rect) != 4 or
            any(type(v) is not int for v in rect)):
        raise ValueError("Malformed rectangle")
    x, y, X, Y = rect
    a, b, A, B = bounds
    if not (a <= x < X <= A and b <= y < Y <= B):
        raise ValueError("Rectangle outside focal bounds")
    return (x, y, X, Y)


def overlap(a, b):
    x, y, X, Y = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    if X-x < 64 or Y-y < 32:
        return None
    area = (X-x)*(Y-y)
    if any(2*area < (r[2]-r[0])*(r[3]-r[1]) for r in (a, b)):
        return None
    return x, y, X, Y


def residual(profile):
    # Preserve local narrow dark variations, remove broad lighting gradient.
    smooth = ndi.gaussian_filter1d(profile, 1.2, mode="reflect")
    trend = ndi.gaussian_filter1d(profile, 8.0, mode="reflect")
    return smooth-trend


def troughs(values):
    idx, _ = signal.find_peaks(-values, prominence=5.0, distance=6, width=(1,18))
    return idx[(idx >= 6) & (idx < len(values)-6)]


def measure(im):
    # Fixed aspect normalization only of manually agreed interior.
    gray = np.asarray(im.convert("L").resize((192,64), Image.Resampling.BILINEAR), dtype=float)
    p = residual(np.median(gray, axis=0))
    peaks = troughs(p)
    row_peaks = [troughs(residual(np.median(rows, axis=0))) for rows in np.split(gray,4)]
    common = sum(sum(np.any(np.abs(row - peak) <= 4) for row in row_peaks) >= 3 for peak in peaks)
    power = np.abs(np.fft.rfft((p-np.mean(p))*np.hanning(len(p))))**2
    denom = power[1:].sum()
    concentration = 0.0 if not denom else float(np.max(power[3:19])/denom)
    rms = float(np.sqrt(np.mean(p**2)))
    return {
        "profile_troughs": bool(len(peaks)>=3),
        "row_coherence": bool(common>=3),
        "spectral_periodicity": bool(rms>=3.0 and concentration>=0.20),
    }


def evaluate(views, readings, confirmations):
    if len(readings)!=2 or any(set(r)!=set(views) for r in readings):
        raise ValueError("Two complete independent readings required")
    if len(confirmations)!=2 or set(confirmations[0])!=set(confirmations[1]):
        raise ValueError("Two intersection confirmation maps required")
    expected_confirmations=set()
    results = {}
    for key, (im, box, mode) in views.items():
        c = results.setdefault(mode, Counter())
        c["views"] += 1
        v = [r[key] for r in readings]
        states = [x["state"] for x in v]
        if any(s not in (PRESENT, NOT_VISIBLE, UNKNOWN) for s in states):
            raise ValueError("Invalid reader state")
        if UNKNOWN in states:
            c["uncertain"] += 1
            continue
        if states[0] != states[1]:
            c["state_disagreement"] += 1
            continue
        w,h = im.size
        a, b = [bounded(x["rect"], box or (0,0,w,h)) for x in v]
        r = overlap(a,b)
        if r is None:
            c["geometry_disagreement"] += 1
            continue
        expected_confirmations.add(key)
        if key not in confirmations[0]:
            raise ValueError("Intersection confirmation missing")
        checks = [m[key] for m in confirmations]
        if any(x not in (PRESENT, NOT_VISIBLE, UNKNOWN) for x in checks):
            raise ValueError("Invalid intersection state")
        if any(x != states[0] for x in checks):
            c["intersection_state_unconfirmed"] += 1
            continue
        c["evaluated"] += 1
        observed = states[0] == PRESENT
        truth = "present" if observed else "not_visible"
        c[truth] += 1
        for route, hint in measure(im.crop(r)).items():
            c[route+"_"+("true_positive" if hint and observed else "false_positive" if hint else "false_negative" if observed else "true_negative")] += 1
    if set(confirmations[0])!=expected_confirmations:
        raise ValueError("Unexpected crop confirmation")
    desired = ["views","uncertain","state_disagreement","geometry_disagreement","intersection_state_unconfirmed","evaluated","present","not_visible"] + [
        route+"_"+k for route in ROUTES for k in ("true_positive","false_positive","false_negative","true_negative")]
    return {"schema":"finder-acanthurus-flank-pattern-dev-v1","usage":USAGE,
            "status":"abstain","identified_taxon":None,"supported_taxonomic_rank":None,"confidence":None,
            "scientific_validation":False,"training_performed":False,"inference_eligible":False,
            "independence_certified":False,"biological_absence_inferred":False,
            "observed_character_confirmed":False,
            "modalities":{m:{k:c[k] for k in desired} for m,c in results.items()}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-folder",type=Path,required=True)
    p.add_argument("--readings-sha256",required=True)
    p.add_argument("--confirmations-sha256",required=True)
    a=p.parse_args()
    folder=a.private_folder
    read_pin(folder,"flank-plan.json",PLAN)
    readings=read_pin(folder,"flank-readings-private.json",a.readings_sha256)
    confirms=read_pin(folder,"flank-confirmations-private.json",a.confirmations_sha256)
    result=evaluate(load_views(folder),readings,confirms)
    result.update({"plan_sha256":PLAN,"selection_sha256":SELECTION,"readings_sha256":a.readings_sha256,"confirmations_sha256":a.confirmations_sha256})
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
