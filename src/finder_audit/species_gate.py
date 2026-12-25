"""Experimental numeric presence/scope gate; never authorizes a species label."""
import json
from pathlib import Path

import numpy as np

from finder_audit.species_engine import (
    BACKBONE_NAME, BACKBONE_SHA256, FEATURES, MAX_HEAD_BYTES, _array,
)

GATE_SCHEMA = "finder-species-gate-v1"
GATE_LABELS = ("empty", "known", "other")
PRESENCE_SCHEMA = "finder-species-presence-v1"
PRESENCE_LABELS = ("animal", "empty")


class SpeciesGate:
    """Three-way full-frame score head. Scores are not calibrated probabilities."""
    schema = GATE_SCHEMA
    labels = GATE_LABELS
    score_note = "Experimental presence/scope scores; not calibrated probabilities or identification."

    def __init__(self, payload):
        if (payload.get("schema") != self.schema
                or payload.get("backbone") != BACKBONE_NAME
                or payload.get("backbone_sha256") != BACKBONE_SHA256
                or tuple(payload.get("labels", ())) != self.labels
                or payload.get("status") != "experimental_always_abstain"):
            raise ValueError("Unsupported experimental gate")
        self.mean = _array(payload["mean"], (FEATURES,))
        self.scale = _array(payload["scale"], (FEATURES,))
        self.coef = _array(payload["coef"], (len(self.labels), FEATURES))
        self.intercept = _array(payload["intercept"], (len(self.labels),))
        if (self.scale <= 0).any():
            raise ValueError("Nonpositive gate scale")
        if payload.get("threshold") is not None:
            raise ValueError("Experimental gate cannot authorize a species label")

    def scores(self, feature):
        feature = _array(feature, (FEATURES,))
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            logits = self.coef @ ((feature - self.mean) / self.scale) + self.intercept
            exps = np.exp(logits - logits.max())
            p = exps / exps.sum()
        if not np.isfinite(p).all():
            raise ValueError("Nonfinite gate scores")
        return p

    def describe(self, feature):
        scores = self.scores(feature)
        return {"status": "experimental", "top_group": self.labels[int(scores.argmax())],
                "scores": dict(zip(self.labels, map(float, scores))),
                "score_note": self.score_note}


def load_gate(path: Path):
    if not 0 < path.stat().st_size <= MAX_HEAD_BYTES:
        raise ValueError("Invalid gate file size")
    return SpeciesGate(json.loads(path.read_text(encoding="utf-8")))

class PresenceHead(SpeciesGate):
    """Binary location-matched experimental animal/empty scores."""
    schema = PRESENCE_SCHEMA
    labels = PRESENCE_LABELS
    score_note = "Experimental animal/empty scores; no open-set or species identification validation."


def load_presence(path: Path):
    if not 0 < path.stat().st_size <= MAX_HEAD_BYTES:
        raise ValueError("Invalid presence head file size")
    return PresenceHead(json.loads(path.read_text(encoding="utf-8")))
