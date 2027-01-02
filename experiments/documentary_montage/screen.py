"""Pinned, offline documentary montage experiment; never emits images or identifies fish.

Source: Santana et al. (2025), DOI 10.1590/1519-6984.286625, figures 2–4.
Dependencies: OpenCV, NumPy, SciPy, Pillow, Tesseract, pdftotext.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_text())
REFERENCE = json.loads((HERE / "reference.json").read_text())


def pinned_read(path, size, digest):
    with path.open("rb") as stream:
        raw = stream.read(size + 1)
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Source bytes do not match pinned publication")
    return raw


def caption_counts(pdf):
    # Parse only the three source-specific captions, never infer a name from
    # pixels or surrounding prose. The entire PDF has already been pinned.
    raw = subprocess.run(
        ["pdftotext", "-layout", "-f", "14", "-l", "16", "-enc", "UTF-8", "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=30,
    ).stdout.decode("utf-8")
    species, vouchers = set(), set()
    counts = {}
    for f, meta in PLAN["figures"].items():
        matches = re.findall(
            rf"Figure {f}\. Photographs of .*?Scale bars = 30 mm\.",
            raw, flags=re.S,
        )
        if len(matches) != 1:
            raise ValueError("Expected one unambiguous original caption")
        items = re.findall(
            r"\(([A-P])\)\s+([A-Z][a-z]+\s+[a-z]+),\s+([A-Z]+[0-9]+)",
            matches[0],
        )
        if [p for p, _, _ in items] != [chr(65 + j) for j in range(meta["panels"])]:
            raise ValueError("Caption labels/count do not match source plan")
        species.update(name for _, name, _ in items)
        vouchers.update(code for _, _, code in items)
        counts[f] = len(items)
    return {
        "caption_rows_by_figure": counts, "distinct_nominal_species": len(species),
        "distinct_published_voucher_codes": len(vouchers),
        "independence_certified": False, "species_identity_reconfirmed": False,
    }


def components(a, threshold=25):
    mask = (np.max(a, axis=2) > threshold).astype(np.uint8)
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    return stats[1:]


def normalized_boxes(stats, a):
    h, w = a.shape[:2]
    return [[x / w, y / h, (x + bw) / w, (y + bh) / h]
            for x, y, bw, bh, _ in stats]


def iou(a, b):
    overlap = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    aa = (a[2] - a[0]) * (a[3] - a[1])
    ba = (b[2] - b[0]) * (b[3] - b[1])
    return overlap / (aa + ba - overlap)


def uniform_grid(n):
    rows = (n + 1) // 2
    return [[c / 2, r / rows, (c + 1) / 2, (r + 1) / rows]
            for r in range(rows) for c in range(2)][:n]


def reading_order(boxes):
    order = sorted(range(len(boxes)), key=lambda i: (boxes[i][1] + boxes[i][3]) / 2)
    rows = []
    for i in order:
        y = (boxes[i][1] + boxes[i][3]) / 2
        if rows and y - rows[-1][0] <= .07:
            rows[-1][1].append(i)
        else:
            rows.append((y, [i]))
    ordered = [i for _, row in rows for i in sorted(row, key=lambda j: boxes[j][0])]
    return {i: chr(65 + j) for j, i in enumerate(ordered)}


def letter_candidates(a):
    h, w = a.shape[:2]
    result = []
    for x, y, bw, bh, area in components(a):
        if not (.012 * h <= bh <= .035 * h and .006 * w <= bw <= .045 * w
                and .25 <= bw / bh <= 1.7 and area >= .00006 * h * w):
            continue
        crop = a[max(0, y - 8):min(h, y + bh + 8), max(0, x - 8):min(w, x + bw + 8)]
        gray = 255 - (np.max(crop, axis=2) > 160).astype(np.uint8) * 255
        gray = cv2.copyMakeBorder(cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST),
                                  12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
        ok, buf = cv2.imencode(".png", gray)
        if not ok:
            raise ValueError("Could not encode OCR crop")
        tsv = subprocess.run(
            ["tesseract", "stdin", "stdout", "--psm", "10", "-c",
             "tessedit_char_whitelist=ABCDEFGHIJKLMNOP", "tsv"],
            input=buf.tobytes(), capture_output=True, check=True, timeout=10,
        ).stdout.decode()
        rows = [s.split("\t") for s in tsv.splitlines() if s.startswith("5\t")]
        recognized = [(s[-1], float(s[-2])) for s in rows if len(s) >= 12 and s[-1]]
        result.append({"box": [x/w, y/h, (x+bw)/w, (y+bh)/h], "text": recognized})
    return result


def assign_ocr(a, boxes, n):
    found = {}
    for c in letter_candidates(a):
        if len(c["text"]) != 1:
            continue
        letter, score = c["text"][0]
        if len(letter) == 1 and ord("A") <= ord(letter) < ord("A") + n and score >= 65:
            found.setdefault(letter, []).append(c)
    unique = {letter: v[0] for letter, v in found.items() if len(v) == 1}
    letters = sorted(unique)
    if not letters:
        return {}

    def cost(letter, box):
        x, y, X, Y = unique[letter]["box"]
        cx, cy = (x + X) / 2, (y + Y) / 2
        xl, yl, xr, yr = box
        # Distance to the top 40% of body rectangle, allowing either edge.
        dx = max(xl - cx, 0, cx - xr)
        dy = max(yl - cy, 0, cy - (yl + .4 * (yr - yl)))
        return (dx*dx + dy*dy)**.5

    costs = np.array([[cost(letter, box) for box in boxes] for letter in letters])
    rr, cc = linear_sum_assignment(costs)
    return {int(c): letters[r] for r, c in zip(rr, cc) if costs[r, c] < .07}


def score(ref, boxes, labels):
    mat = np.array([[iou(a, b) for b in boxes] for a in ref])
    rr, cc = linear_sum_assignment(-mat)
    # Preserve original replay's three-decimal score convention.
    pairs = [(int(r), int(c), round(float(mat[r, c]), 3)) for r, c in zip(rr, cc)]
    good = [(r, c, v) for r, c, v in pairs if v >= .8]
    return {
        "n": len(ref), "predicted_boxes": len(boxes), "labelled": len(labels),
        "body_iou_ge_80": len(good),
        "body_and_letter": sum(labels.get(c) == chr(65+r) for r, c, _ in good),
        "wrong_letter_body_iou_ge_80": sum(c in labels and labels[c] != chr(65+r) for r, c, _ in good),
        "unlabelled_body_iou_ge_80": sum(c not in labels for _, c, _ in good),
        "mean_iou": round(sum(v for _, _, v in pairs) / len(ref), 5),
        "panel_results": [{"letter": chr(65+r), "body_iou": v, "assigned_letter": labels.get(c)}
                          for r, c, v in pairs],
    }


def run(source):
    pdf = pinned_read(source / "santana2025.pdf", PLAN["pdf_bytes"], PLAN["pdf_sha256"])
    caption = caption_counts(pdf)
    # Verify every image byte and dimensional pin before evaluating a plate.
    raws = {f: pinned_read(source / m["file"], m["bytes"], m["sha256"])
            for f, m in PLAN["figures"].items()}
    figures = {}
    for f, m in PLAN["figures"].items():
        with Image.open(io.BytesIO(raws[f])) as image:
            if image.format != "JPEG" or list(image.size) != m["size"]:
                raise ValueError("Unexpected figure image")
            a = np.asarray(image.convert("RGB"))
        r = REFERENCE[f]
        ref = np.array(r["boxes"]) / np.array([*r["size"], *r["size"]])
        n = m["panels"]
        if len(ref) != n or len(ref.shape) != 2 or ref.shape[1] != 4:
            raise ValueError("Unexpected reference rectangles")
        base = uniform_grid(n)
        stats = sorted(components(a), key=lambda s: s[4], reverse=True)
        if len(stats) < n:
            raise ValueError("Fewer components than caption panels: review manually")
        boxes = normalized_boxes(stats[:n], a)
        figures[f] = {
            "sha256": m["sha256"], "size": m["size"], "role": m["role"],
            "grid": score(ref, base, {i: chr(65+i) for i in range(n)}),
            "components_reading_order": score(ref, boxes, reading_order(boxes)),
            "components_ocr": score(ref, boxes, assign_ocr(a, boxes, n)),
            "component_area_ratio_n_vs_nplus1": round(float(stats[n-1][4] / stats[n][4]), 4)
                if len(stats) > n else None,
        }
    return {"schema": "finder-documentary-montage-replay-v1",
            "source_doi": PLAN["doi"], "pdf_sha256": PLAN["pdf_sha256"],
            "metadata": caption, "figures": figures,
            "scientific_validation": False, "model_eligible": False,
            "training_performed": False, "independence_certified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="Directory of the four pinned source files")
    a = p.parse_args()
    print(json.dumps(run(a.source), sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
