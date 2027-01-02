"""Source-specific development candidates; never assign biological taxon labels."""
import subprocess

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment


def rectangular_column_order(boxes, columns, rows):
    """Suggest panel order only for a manually declared complete rectangular layout."""
    if not 1 <= columns <= 26 or not 1 <= rows or len(boxes) != columns * rows or len(boxes) > 26:
        return {}
    groups = [[] for _ in range(columns)]
    for i, (x, y, X, Y) in enumerate(boxes):
        if not (0 <= x < X <= 1 and 0 <= y < Y <= 1):
            return {}
        groups[min(columns-1, int(columns * (x+X)/2))].append(i)
    if any(len(g) != rows for g in groups):
        return {}
    output = {}
    for c, group in enumerate(groups):
        ordered = sorted(group, key=lambda i: (boxes[i][1]+boxes[i][3])/2)
        # A tie means the vertical order is ambiguous.
        centers = [(boxes[i][1]+boxes[i][3])/2 for i in ordered]
        if len(set(centers)) != len(centers):
            return {}
        for r, i in enumerate(ordered):
            output[i] = chr(65 + r * columns + c)
    return output


def lower_label_candidates(a, small_components, n):
    """OCR explicitly lowercase bottom-left labels, tuned on one article."""
    h, w = a.shape[:2]
    allowed = "".join(chr(97+j) for j in range(n))
    result = {}
    for x, y, bw, bh, area in small_components:
        if not (.012*h <= bh <= .05*h and .006*w <= bw <= .045*w
                and .25 <= bw/bh <= 1.7 and area >= .00006*h*w):
            continue
        # Padding gives disconnected i/j dots a chance to remain visible.
        crop = a[max(0, y-round(.015*h)):min(h, y+bh+round(.008*h)),
                 max(0, x-5):min(w, x+bw+5)]
        gray = 255 - (np.max(crop, axis=2) > 160).astype(np.uint8)*255
        gray = cv2.copyMakeBorder(cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST),
                                  12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
        ok, buf = cv2.imencode(".png", gray)
        if not ok:
            raise ValueError("Could not encode OCR candidate")
        tsv = subprocess.run(
            ["tesseract", "stdin", "stdout", "--psm", "10", "-c",
             "tessedit_char_whitelist=" + allowed, "tsv"],
            input=buf.tobytes(), capture_output=True, check=True, timeout=10,
        ).stdout.decode()
        rows = [s.split("\t") for s in tsv.splitlines() if s.startswith("5\t")]
        rec = [(s[-1], float(s[-2])) for s in rows if len(s) >= 12 and s[-1]]
        if len(rec) == 1 and len(rec[0][0]) == 1 and rec[0][1] >= 65 and rec[0][0] in allowed:
            result.setdefault(rec[0][0], []).append((x/w, y/h, (x+bw)/w, (y+bh)/h))
    return result


def assign_bottom_left(found, boxes):
    unique = {key: value[0] for key, value in found.items() if len(value) == 1}
    if not unique or not boxes:
        return {}
    letters = sorted(unique)
    def cost(letter, b):
        x, y, X, Y = unique[letter]
        cx, cy = (x+X)/2, (y+Y)/2
        xl, yl, xr, yr = b
        dx = max(xl-cx, 0, cx-(xl+.20*(xr-xl)))
        dy = abs(yr-cy)
        return (dx*dx+dy*dy)**.5
    costs = np.array([[cost(letter, b) for b in boxes] for letter in letters])
    rr, cc = linear_sum_assignment(costs)
    return {int(c): letters[r].upper() for r, c in zip(rr, cc) if costs[r, c] < .07}


def agreed_labels(geometry, ocr):
    """No reading-order fallback when the second signal is missing or disagrees."""
    return {i: label for i, label in geometry.items() if ocr.get(i) == label}
