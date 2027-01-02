"""External article layout transfer of the frozen documentary montage method."""
import argparse
import io
import json
from pathlib import Path
import re
import subprocess

import numpy as np
from PIL import Image

from experiments.documentary_montage import screen as frozen
from . import layout

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_text())
REFERENCE = json.loads((HERE / "reference.json").read_text())


def caption_counts(pdf):
    page = subprocess.run(
        ["pdftotext", "-layout", "-f", "8", "-l", "8", "-enc", "UTF-8", "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=30,
    ).stdout.decode()
    matches = re.findall(r"Figure 2\. Some species collected.*?157\.52 mm SL\.", page, re.S)
    if len(matches) != 1:
        raise ValueError("Ambiguous figure caption")
    rows = re.findall(r"\(([a-o])\)\s+([A-Z][a-z]+\s+[a-z]+),\s+MZUEL\s*(\d+)", matches[0])
    if [x[0] for x in rows] != [chr(97 + j) for j in range(PLAN["panels"])]:
        raise ValueError("Caption does not match pinned labels")
    return {"caption_rows": len(rows),
            "distinct_nominal_species": len({x[1] for x in rows}),
            "distinct_published_voucher_codes": len({x[2] for x in rows})}


def run(source):
    pdf = frozen.pinned_read(source / "limeira2023.pdf", PLAN["pdf_bytes"], PLAN["pdf_sha256"])
    caption = caption_counts(pdf)
    raw = frozen.pinned_read(source / PLAN["file"], PLAN["image_bytes"], PLAN["image_sha256"])
    with Image.open(io.BytesIO(raw)) as image:
        if image.format != "JPEG" or list(image.size) != REFERENCE["size"]:
            raise ValueError("Unexpected figure image")
        a = np.asarray(image.convert("RGB"))
    n = PLAN["panels"]
    ref = np.array(REFERENCE["boxes"]) / np.array([*REFERENCE["size"], *REFERENCE["size"]])
    if ref.shape != (n, 4):
        raise ValueError("Unexpected reference rectangles")
    stats = sorted(frozen.components(a), key=lambda s: s[4], reverse=True)
    if len(stats) < n:
        raise ValueError("Fewer components than caption panels")
    boxes = frozen.normalized_boxes(stats[:n], a)
    # The three frozen methods remain unchanged. The following candidates
    # were developed after observing failure on this source, and are not held-out.
    columns = layout.rectangular_column_order(boxes, 3, 5)
    lower = layout.assign_bottom_left(layout.lower_label_candidates(a, stats[n:], n), boxes)
    agreed = layout.agreed_labels(columns, lower)
    return {
        "schema": "finder-documentary-montage-transfer-v1",
        "source_doi": PLAN["doi"],
        "pdf_sha256": PLAN["pdf_sha256"],
        "figure_sha256": PLAN["image_sha256"],
        "metadata": caption,
        "grid": frozen.score(ref, frozen.uniform_grid(n), {i: chr(65+i) for i in range(n)}),
        "components_reading_order": frozen.score(ref, boxes, frozen.reading_order(boxes)),
        "components_ocr": frozen.score(ref, boxes, frozen.assign_ocr(a, boxes, n)),
        "component_area_ratio_n_vs_nplus1": round(float(stats[n-1][4] / stats[n][4]), 4)
            if len(stats) > n else None,
        "post_transfer_development_only": {
            "declared_three_column_order": frozen.score(ref, boxes, columns),
            "lowercase_bottom_left_ocr": frozen.score(ref, boxes, lower),
            "both_signals_agree": frozen.score(ref, boxes, agreed),
            "manually_declared_layout": True,
            "independent_validation": False,
        },
        "scientific_validation": False,
        "independence_certified": False,
        "model_eligible": False,
        "training_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source), sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
