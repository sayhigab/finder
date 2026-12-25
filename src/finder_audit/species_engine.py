"""Experimental offline species inference with an independently fitted numeric head.

The feature extractor uses upstream ImageNet MobileNetV3-Small weights. It is
not trained from scratch, and scores are not calibrated species probabilities.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

BACKBONE_SHA256 = "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"
BACKBONE_NAME = "MobileNet_V3_Small_Weights.IMAGENET1K_V1"
FEATURES = 576
SCHEMA = "finder-species-head-v1"
MAX_HEAD_BYTES = 512_000
MAX_IMAGE_PIXELS = 40_000_000
LABELS = ("cuniculus paca", "dasypus novemcinctus", "eira barbara",
          "leopardus pardalis", "nasua nasua", "procyon cancrivorus")


def _array(value, shape):
    a = np.asarray(value, dtype=np.float64)
    if a.shape != shape or not np.isfinite(a).all():
        raise ValueError("Invalid head tensor shape or value")
    return a


class SpeciesHead:
    def __init__(self, payload):
        if (payload.get("schema") != SCHEMA or payload.get("backbone") != BACKBONE_NAME
                or payload.get("backbone_sha256") != BACKBONE_SHA256
                or tuple(payload.get("labels", ())) != LABELS):
            raise ValueError("Unsupported species head schema, backbone or label order")
        self.mean = _array(payload["mean"], (FEATURES,))
        self.scale = _array(payload["scale"], (FEATURES,))
        self.coef = _array(payload["coef"], (len(LABELS), FEATURES))
        self.intercept = _array(payload["intercept"], (len(LABELS),))
        if (self.scale <= 0).any():
            raise ValueError("Nonpositive feature scale")
        threshold = payload.get("threshold")
        if threshold is not None and (type(threshold) not in (int, float)
                                      or not np.isfinite(threshold) or not 0.5 <= threshold <= 0.99):
            raise ValueError("Invalid validation threshold")
        self.unvalidated = payload.get("status") == "unvalidated_training_only"
        if self.unvalidated and threshold is not None:
            raise ValueError("Training-only artifact must abstain")
        self.threshold = threshold

    def scores(self, feature):
        feature = _array(feature, (FEATURES,))
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            logits = self.coef @ ((feature - self.mean) / self.scale) + self.intercept
            exp = np.exp(logits - logits.max())
            p = exp / exp.sum()
        if not np.isfinite(p).all():
            raise ValueError("Nonfinite species scores")
        return p

    def classify(self, feature, top_k=3):
        if type(top_k) is not int or not 1 <= top_k <= len(LABELS):
            raise ValueError("Invalid top-k")
        p = self.scores(feature)
        ordering = np.argsort(-p, kind="stable")[:top_k]
        accept = self.threshold is not None and float(p[ordering[0]]) >= self.threshold
        return {"status": "candidate" if accept else "abstain",
                "scientific_name": LABELS[ordering[0]] if accept else None,
                "candidates": [{"scientific_name": LABELS[i], "score": float(p[i])} for i in ordering],
                "threshold": self.threshold,
                "score_note": ("Unvalidated training-only ranking; always abstains." if self.unvalidated
                               else "Closed-set score, not a calibrated probability; experimental six-species pilot.")}


def load_head(path):
    if not 0 < path.stat().st_size <= MAX_HEAD_BYTES:
        raise ValueError("Invalid head file size")
    return SpeciesHead(json.loads(path.read_text(encoding="utf-8")))


def load_backbone(checkpoint):
    """No downloads or executable third-party imports from the model artifact."""
    import torch
    from torchvision.models import mobilenet_v3_small
    if not 0 < checkpoint.stat().st_size < 32 * 1024 * 1024:
        raise ValueError("Invalid backbone size")
    if hashlib.sha256(checkpoint.read_bytes()).hexdigest() != BACKBONE_SHA256:
        raise ValueError("Backbone SHA-256 mismatch")
    torch.set_num_threads(4)
    model = mobilenet_v3_small(weights=None)
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    model.eval()
    return model


def open_rgb(path):
    with Image.open(path) as im:
        if im.width * im.height > MAX_IMAGE_PIXELS:
            raise ValueError("Image too large")
        return im.convert("RGB")


def pooled_encoder(model):
    import torch
    from torchvision.models import MobileNet_V3_Small_Weights
    transform = MobileNet_V3_Small_Weights.IMAGENET1K_V1.transforms()

    def feature(rgb):
        with torch.inference_mode():
            x = transform(rgb).unsqueeze(0)
            return model.avgpool(model.features(x)).flatten().cpu().numpy()
    return feature


def encoder(checkpoint):
    feature = pooled_encoder(load_backbone(checkpoint))
    return lambda path: feature(open_rgb(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--head", type=Path, required=True, help="Finder-trained numeric JSON head")
    parser.add_argument("--backbone", type=Path, required=True, help="Pinned upstream checkpoint")
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--gate", type=Path, help="Optional experimental presence/scope head")
    parser.add_argument("--presence", type=Path, help="Optional experimental camera-matched animal/empty head")
    args = parser.parse_args()
    head = load_head(args.head)
    feature = encoder(args.backbone)(args.image)
    result = head.classify(feature, args.top_k)
    if args.gate is not None:
        from finder_audit.species_gate import load_gate
        result["presence_scope"] = load_gate(args.gate).describe(feature)
        # The gate has never received independent release validation.
        result.update(status="abstain", scientific_name=None,
                      score_note="Experimental presence/scope gate; always abstains.")
    if args.presence is not None:
        from finder_audit.species_gate import load_presence
        result["presence"] = load_presence(args.presence).describe(feature)
        result.update(status="abstain", scientific_name=None,
                      score_note="Experimental animal/empty presence head; always abstains.")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
