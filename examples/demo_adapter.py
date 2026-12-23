"""A deterministic toy rule, only for the bundled 48x48 synthetic dataset."""
import numpy as np

def predict(image):
    if image.size != (48, 48):
        raise ValueError("This toy adapter expects only the Finder 48x48 demo images")
    center = np.asarray(image.convert("L"))[18:30,18:30]
    white_pixels = int((center > 200).sum())
    return ("square" if white_pixels > 88 else "circle"), 0.5
