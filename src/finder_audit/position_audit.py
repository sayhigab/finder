"""Controlled whole-content translation on a fixed RGB canvas.

No bounding boxes, training, resampling, frame-truth assumption or automatic
sample selection. Only aggregate paired event metrics are returned.
"""
import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import math

from PIL import Image

from .prediction import normalize_prediction


DIRECTIONS = ("center", "left", "right", "up", "down")
MAX_CANVAS_PIXELS = 16_000_000
MAX_INFERENCES = 60_000
REPEAT_TOLERANCE = 1e-6


@dataclass(frozen=True)
class PositionSample:
    path: Path
    label: str
    split: str
    group: str
    sequence: str


def load_position_manifest(path):
    """A whole-event manifest; box columns, if present, are unused."""
    path = Path(path).resolve()
    required = {"image", "label", "split", "group", "sequence"}
    samples, seen, events = [], set(), {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not required.issubset(reader.fieldnames or []) or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("Position manifest needs unique image,label,split,group,sequence columns")
        for line, row in enumerate(reader, 2):
            try:
                if None in row or any(row[key] is None for key in required):
                    raise ValueError("Invalid row shape")
                relative = Path(row["image"])
                image = (path.parent / relative).resolve()
                if relative.is_absolute() or not image.is_relative_to(path.parent) or not image.is_file() or image in seen:
                    raise ValueError("Image must be a unique local file within the manifest directory")
                label, split, group, sequence = (row[k].strip() for k in ("label", "split", "group", "sequence"))
                if not all((label, group, sequence)) or split not in ("train", "validation", "test"):
                    raise ValueError("Invalid event metadata")
                key = (group, sequence)
                if key in events and events[key] != (label, split):
                    raise ValueError("Event has conflicting label or partition")
                events[key] = (label, split)
                samples.append(PositionSample(image, label, split, group, sequence))
                seen.add(image)
            except (TypeError, ValueError, OSError) as error:
                raise ValueError(f"Position manifest line {line}: {error}") from error
    if not any(sample.split == "test" for sample in samples):
        raise ValueError("At least one declared test frame required")
    return samples


def _geometry(canvas_size, shift, fill):
    if (len(canvas_size) != 2 or any(type(x) is not int or x < 1 for x in canvas_size)
            or math.prod(canvas_size) > MAX_CANVAS_PIXELS
            or len(shift) != 2 or any(type(x) is not int or x < 1 for x in shift)
            or type(fill) is not int or not 0 <= fill <= 255):
        raise ValueError("Positive integer canvas and shifts, bounded area and 0–255 integer fill required")


def placements(content_size, canvas_size, shift):
    """Return symmetric integer origins; refuse any clipping."""
    width, height = content_size
    cw, ch = canvas_size
    sx, sy = shift
    x, y = (cw - width) // 2, (ch - height) // 2
    if x - sx < 0 or y - sy < 0 or x + sx + width > cw or y + sy + height > ch:
        raise ValueError("Content and all declared offsets must fit canvas without clipping")
    return dict(zip(DIRECTIONS, ((x, y), (x-sx, y), (x+sx, y), (x, y-sy), (x, y+sy))))


def translated_canvas(content, canvas_size, origin, fill):
    """Preserve every decoded RGB pixel at the declared origin."""
    if content.mode != "RGB":
        raise ValueError("Decoded RGB content required")
    x, y = origin
    if min(x, y) < 0 or x + content.width > canvas_size[0] or y + content.height > canvas_size[1]:
        raise ValueError("Placement would clip content")
    canvas = Image.new("RGB", canvas_size, (fill, fill, fill))
    canvas.paste(content, origin)
    return canvas


def _open_content(path, canvas_size, shift, decode=False):
    with Image.open(path) as source:
        if source.format not in ("JPEG", "PNG") or getattr(source, "n_frames", 1) != 1 or source.getexif().get(274, 1) != 1:
            raise ValueError("Position audit needs single-frame JPEG/PNG with identity EXIF orientation")
        if source.mode not in ("RGB", "L") or "transparency" in source.info:
            raise ValueError("Position audit requires RGB or grayscale content, without alpha")
        origins = placements(source.size, canvas_size, shift)
        if decode:
            return source.convert("RGB"), origins
        source.load()
        return None


def _probabilities(predict, canvas, expected):
    prediction = normalize_prediction(predict(canvas))
    scores = prediction.get("class_probabilities")
    if scores is None or len(scores) < 2:
        raise ValueError("Position audit requires complete multiclass probabilities")
    if expected is not None and scores.keys() != expected:
        raise ValueError("Class set changed during position audit")
    total = math.fsum(scores.values())
    return {k: v / total for k, v in scores.items()}


def _top(scores):
    return min(scores, key=lambda label: (-scores[label], label))


def _summarize(events):
    if not events:
        return None
    count = len(events)
    center = [(_top(values["center"]), label, values["center"][label]) for _, label, values in events]
    baseline_accuracy = sum(top == label for top, label, _ in center) / count
    variants = {}
    for direction in DIRECTIONS:
        comparisons = [(base, label, mass, _top(values[direction]), values[direction][label])
                       for (base, label, mass), (_, _, values) in zip(center, events)]
        deltas = [after - before for _, _, before, _, after in comparisons]
        accuracy = sum(after == label for _, label, _, after, _ in comparisons) / count
        variants[direction] = {
            "event_accuracy": accuracy,
            "accuracy_difference": accuracy - baseline_accuracy,
            "prediction_change_rate": sum(base != after for base, _, _, after, _ in comparisons) / count,
            "mean_true_score_difference": math.fsum(deltas) / count,
            "mean_absolute_true_score_difference": math.fsum(map(abs, deltas)) / count,
        }
    return {"events": count, "groups": len({group for group, _, _ in events}),
            "variants": variants}


def audit_position(samples, predict, *, canvas_size, shift, fill, max_inferences=6000):
    """Compare complete events using mean frame probabilities at each position."""
    _geometry(canvas_size, shift, fill)
    if type(max_inferences) is not int or not 6 <= max_inferences <= MAX_INFERENCES:
        raise ValueError("Position inference budget must be an integer between 6 and 60000")
    test = [sample for sample in samples if sample.split == "test"]
    if not test or 6 * len(test) > max_inferences:
        raise ValueError("Complete test cohort exceeds position inference budget or is empty")
    # All geometry and source format checks precede the first model call.
    for sample in test:
        _open_content(sample.path, canvas_size, shift)
    train = {sample.group for sample in samples if sample.split == "train"}
    pooled = {}
    expected = None
    max_repeat = 0.0
    for sample in test:
        content, origins = _open_content(sample.path, canvas_size, shift, decode=True)
        values = {}
        for direction in DIRECTIONS:
            scores = _probabilities(predict, translated_canvas(content, canvas_size, origins[direction], fill), expected)
            if expected is None:
                expected = set(scores)
            if sample.label not in scores:
                raise ValueError("Declared event label missing from predictor classes")
            values[direction] = scores
        repeat = _probabilities(predict, translated_canvas(content, canvas_size, origins["center"], fill), expected)
        delta = max(abs(repeat[k] - values["center"][k]) for k in expected)
        max_repeat = max(max_repeat, delta)
        if delta > REPEAT_TOLERANCE or _top(repeat) != _top(values["center"]):
            raise ValueError("Repeated center control changed: predictor not stable under this protocol")
        key = (sample.group, sample.sequence)
        if key not in pooled:
            pooled[key] = [sample.label, 0, {d: {k: 0.0 for k in sorted(expected)} for d in DIRECTIONS}]
        label, n, totals = pooled[key]
        if label != sample.label:
            raise ValueError("Conflicting event labels")
        pooled[key][1] += 1
        for direction in DIRECTIONS:
            for k, v in values[direction].items():
                totals[direction][k] += v
    events = [(group, label, {d: {k: v/n for k, v in scores.items()} for d, scores in totals.items()})
              for (group, _), (label, n, totals) in pooled.items()]
    return {
        "schema_version": 1, "dataset_format": "Controlled position audit",
        "canvas_width": canvas_size[0], "canvas_height": canvas_size[1],
        "shift_x": shift[0], "shift_y": shift[1], "fill": fill,
        "test_frames": len(test), "test_events": len(events),
        "inferences": 6 * len(test), "max_inferences": max_inferences,
        "repeat_center_max_probability_difference": max_repeat,
        "repeat_center_tolerance": REPEAT_TOLERANCE,
        "train_metadata_available": bool(train),
        "metrics_by_scope": {
            "all_test": _summarize(events),
            "test_known_groups": _summarize([e for e in events if e[0] in train]) if train else None,
            "test_new_groups": _summarize([e for e in events if e[0] not in train]) if train else None,
        },
    }
