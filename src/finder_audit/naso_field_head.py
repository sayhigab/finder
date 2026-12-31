"""Offline experimental Naso F1 encoder and numeric head; always abstains.

No training or scientific gate is implemented here. Results are uncalibrated
rankings of preregistered targets, not an identification or probability.
"""
import argparse
import hashlib
import io
import json
import re
import stat
import warnings
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from .naso_field_manifest import PROTOCOL, _parse_field_plan
from .naso_manifest import NASO, SNAPSHOT

BACKBONE = "facebook/dinov2-small"
BACKBONE_REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
BACKBONE_SHA256 = "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1"
BACKBONE_BYTES = 88_249_960
BACKBONE_PARAMETERS = 22_056_576
FEATURES = 384
SCHEMA = "finder-naso-field-head-v1"
PREPROCESS = "finder-naso-letterbox-rgb-224-v1"
STATUS = "unvalidated_training_only"
MAX_JSON = 512_000
MAX_REGISTRATION = 64_000
MAX_CONFIG = 8_192
MAX_IMAGE_BYTES = 32 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
INPUT_SIZE = 224
FILL = (124, 116, 104)
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)
MAX_NUMERIC = 1e12
MIN_SCALE = 1e-12
HEX64 = re.compile(r"[0-9a-f]{64}\Z")

# Exact published config at BACKBONE_REVISION. The model is instantiated from
# these constants, never an arbitrary config, model class or Hub repository.
EXPECTED_CONFIG = {
    "architectures": ["Dinov2Model"],
    "attention_probs_dropout_prob": 0.0,
    "drop_path_rate": 0.0,
    "hidden_act": "gelu",
    "hidden_dropout_prob": 0.0,
    "hidden_size": 384,
    "image_size": 518,  # learned positional embedding grid, not input crop
    "initializer_range": 0.02,
    "layer_norm_eps": 1e-6,
    "layerscale_value": 1.0,
    "mlp_ratio": 4,
    "model_type": "dinov2",
    "num_attention_heads": 6,
    "num_channels": 3,
    "num_hidden_layers": 12,
    "patch_size": 14,
    "qkv_bias": True,
    "torch_dtype": "float32",
    "transformers_version": "4.32.0.dev0",
    "use_swiglu_ffn": False,
}
MODEL_CONFIG = {k: v for k, v in EXPECTED_CONFIG.items()
                if k not in {"architectures", "model_type", "torch_dtype",
                             "transformers_version"}}


class NasoFieldError(ValueError):
    """Path-free errors produced by this interface."""


def _read(path, maximum, kind):
    """Bound local regular file reads; don't print private paths in errors."""
    try:
        p = Path(path)
        info = p.stat()
        if not stat.S_ISREG(info.st_mode):
            raise NasoFieldError(f"Invalid {kind} local file")
        if not 0 < info.st_size <= maximum:
            raise NasoFieldError(f"Invalid {kind} file size")
        with p.open("rb") as f:
            contents = f.read(maximum + 1)
    except OSError:
        raise NasoFieldError(f"Missing or unreadable {kind} local file") from None
    if not 0 < len(contents) <= maximum:
        raise NasoFieldError(f"Invalid {kind} file size")
    return contents


def _digest(contents):
    return hashlib.sha256(contents).hexdigest()


def _stream_sha256(stream):
    """Hash the remaining bytes in bounded chunks (Python 3.10+)."""
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def _sha(value):
    return isinstance(value, str) and HEX64.fullmatch(value) is not None


def _unique_object(pairs):
    obj = {}
    for key, val in pairs:
        if key in obj:
            raise NasoFieldError("Duplicate JSON key")
        obj[key] = val
    return obj


def _reject_constant(_):
    raise NasoFieldError("Nonfinite JSON constant")


def _json(contents, kind):
    try:
        obj = json.loads(contents.decode("utf-8"), object_pairs_hook=_unique_object,
                         parse_constant=_reject_constant)
        if not isinstance(obj, dict):
            raise ValueError
        return obj
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        raise NasoFieldError(f"Invalid {kind} JSON") from None


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _array(value, shape):
    """Strict JSON numeric tensors, rejecting bools, strings and ragged rows."""
    if not isinstance(value, list) or len(value) != shape[0]:
        raise NasoFieldError("Invalid head tensor shape")
    if len(shape) == 1:
        if any(type(v) not in (int, float) or abs(v) > MAX_NUMERIC for v in value):
            raise NasoFieldError("Invalid head tensor numeric value")
    else:
        for row in value:
            _array(row, shape[1:])
    try:
        result = np.array(value, dtype=np.float64)
    except (ValueError, TypeError, OverflowError):
        raise NasoFieldError("Invalid head tensor numeric value") from None
    if result.shape != shape or not np.isfinite(result).all():
        raise NasoFieldError("Invalid head tensor shape or finite value")
    result.setflags(write=False)
    return result


def _registration(plan, rationale):
    # Reuse the existing F1 plan and rationale schema; bound input bytes first,
    # and verify that the exact files did not change across schema validation.
    p = _read(plan, MAX_REGISTRATION, "field plan")
    r = _read(rationale, MAX_REGISTRATION, "field rationale")
    try:
        targets = _parse_field_plan(plan, rationale)
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        raise NasoFieldError("Invalid or inconsistent private field preregistration") from None
    if (p != _read(plan, MAX_REGISTRATION, "field plan")
            or r != _read(rationale, MAX_REGISTRATION, "field rationale")):
        raise NasoFieldError("Private field preregistration changed during verification")
    return tuple(sorted(targets)), _digest(p), _digest(r)


def _expected_labels(targets):
    return [{"aphia_id": i, "accepted_name": NASO[i]} for i in targets]


class NasoFieldHead:
    """Only numeric artifacts bound to a valid F1 plan, always abstaining."""

    def __init__(self, payload, targets, plan_sha256, rationale_sha256):
        from .naso_field_manifest import CANDIDATES

        if (not isinstance(targets, tuple) or not 3 <= len(targets) <= 4
                or any(type(i) is not int or i not in CANDIDATES for i in targets)
                or len(set(targets)) != len(targets) or tuple(sorted(targets)) != targets
                or not _sha(plan_sha256) or not _sha(rationale_sha256)):
            raise NasoFieldError("Invalid preregistered field target set")
        required = {
            "schema", "protocol", "taxonomy_snapshot", "plan_sha256",
            "rationale_sha256", "backbone", "backbone_revision",
            "backbone_sha256", "feature_dimension", "preprocess",
            "labels", "status", "threshold", "mean", "scale", "coef", "intercept",
        }
        if not isinstance(payload, dict) or set(payload) != required:
            raise NasoFieldError("Invalid Naso field head schema fields")
        expected = {
            "schema": SCHEMA, "protocol": PROTOCOL, "taxonomy_snapshot": SNAPSHOT,
            "plan_sha256": plan_sha256, "rationale_sha256": rationale_sha256,
            "backbone": BACKBONE, "backbone_revision": BACKBONE_REVISION,
            "backbone_sha256": BACKBONE_SHA256, "feature_dimension": FEATURES,
            "preprocess": PREPROCESS, "labels": _expected_labels(targets),
        }
        try:
            matches = _canonical({k: payload[k] for k in expected}) == _canonical(expected)
        except (ValueError, TypeError, RecursionError, OverflowError):
            matches = False
        if not matches:
            raise NasoFieldError("Head does not match the preregistration, labels or pinned backbone")
        if payload["status"] != STATUS or payload["threshold"] is not None:
            raise NasoFieldError("F1 head must be unvalidated and threshold must be null")
        self.targets = targets
        self.plan_sha256 = plan_sha256
        self.rationale_sha256 = rationale_sha256
        self.mean = _array(payload["mean"], (FEATURES,))
        self.scale = _array(payload["scale"], (FEATURES,))
        self.coef = _array(payload["coef"], (len(targets), FEATURES))
        self.intercept = _array(payload["intercept"], (len(targets),))
        if (self.scale < MIN_SCALE).any():
            raise NasoFieldError("Head scale must be strictly positive and bounded")

    def raw_logits(self, feature):
        feature = np.asarray(feature)
        if (feature.shape != (FEATURES,) or feature.dtype.kind not in "fiu"
                or not np.isfinite(feature).all()
                or np.any(feature > MAX_NUMERIC) or np.any(feature < -MAX_NUMERIC)):
            raise NasoFieldError("Invalid 384-dimensional numeric feature")
        try:
            with np.errstate(over="raise", invalid="raise", divide="raise"):
                logits = self.coef @ ((feature.astype(np.float64) - self.mean)
                                      / self.scale) + self.intercept
        except FloatingPointError:
            raise NasoFieldError("Nonfinite head computation") from None
        if not np.isfinite(logits).all():
            raise NasoFieldError("Nonfinite head computation")
        return logits

    def classify(self, feature, top_k=3):
        if type(top_k) is not int or not 1 <= top_k <= len(self.targets):
            raise NasoFieldError("Invalid top-k for preregistered target count")
        logits = self.raw_logits(feature)
        ordering = np.argsort(-logits, kind="stable")[:top_k]
        return {
            "protocol": PROTOCOL,
            "schema": SCHEMA,
            "status": "abstain",
            "artifact_status": STATUS,
            "scientific_name": None,
            "aphia_id": None,
            "threshold": None,
            "identification_rank": None,
            "candidates": [{"aphia_id": self.targets[i],
                            "accepted_name": NASO[self.targets[i]],
                            "raw_logit": float(logits[i])} for i in ordering],
            "score_note": "Uncalibrated closed-set logits; no identification, probability or accuracy.",
            "scientific_accuracy_measured": False,
            "scientific_validation": False,
            "image_modality_verified": False,
            "anatomy_robustness_validated": False,
            "controlled_transfer_validated": False,
            "training_authorized_by_interface": False,
        }


def load_head(path, expected_sha256, plan, rationale):
    if not _sha(expected_sha256):
        raise NasoFieldError("Expected head SHA-256 must be lowercase hexadecimal")
    data = _read(path, MAX_JSON, "numeric head")
    if _digest(data) != expected_sha256:
        raise NasoFieldError("Numeric head SHA-256 mismatch")
    payload = _json(data, "numeric head")
    targets, plan_sha, rationale_sha = _registration(plan, rationale)
    return NasoFieldHead(payload, targets, plan_sha, rationale_sha)


def _validate_backbone_config_bytes(data):
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_CONFIG:
        raise NasoFieldError("Invalid backbone config bytes")
    config = _json(data, "backbone config")
    try:
        matches = _canonical(config) == _canonical(EXPECTED_CONFIG)
    except (ValueError, TypeError, RecursionError, OverflowError):
        matches = False
    if not matches:
        raise NasoFieldError("Backbone config does not match the exact pinned DINOv2-S/14 config")


def validate_backbone_config(path):
    _validate_backbone_config_bytes(_read(path, MAX_CONFIG, "backbone config"))


def _validate_backbone_weight_bytes(data):
    if not isinstance(data, bytes) or len(data) != BACKBONE_BYTES or _digest(data) != BACKBONE_SHA256:
        raise NasoFieldError("Pinned DINOv2 safetensors size or SHA-256 mismatch")
    return data


def verify_backbone_bytes(checkpoint):
    return _validate_backbone_weight_bytes(
        _read(checkpoint, BACKBONE_BYTES, "pinned safetensors weights"))


def load_backbone(checkpoint, config_path):
    """Instantiate only the trusted built-in DINOv2 class, with local bytes."""
    config_data = _read(config_path, MAX_CONFIG, "backbone config")
    _validate_backbone_config_bytes(config_data)
    return load_backbone_bytes(verify_backbone_bytes(checkpoint), config_data)


def load_backbone_bytes(data, config_data):
    """Load exact immutable local bytes without another path lookup."""
    _validate_backbone_config_bytes(config_data)
    _validate_backbone_weight_bytes(data)
    # Optional dependencies are never imported before local integrity checks.
    try:
        import torch
        from safetensors.torch import load as load_safetensors
        from transformers import Dinov2Config, Dinov2Model
    except (ImportError, RuntimeError, OSError):
        raise NasoFieldError("Optional naso-field CPU dependencies are unavailable; no automatic installation") from None
    config = Dinov2Config(**MODEL_CONFIG)
    config._attn_implementation = "eager"
    # Direct constructors and byte loading: never call from_pretrained,
    # torch.load, Hub clients, URL loaders or trust_remote_code.
    with torch.device("cpu"):
        model = Dinov2Model(config)
    model = model.to(device="cpu", dtype=torch.float32)
    state = load_safetensors(data)
    if (sum(t.numel() for t in state.values()) != BACKBONE_PARAMETERS
            or any(t.dtype != torch.float32 or t.device.type != "cpu"
                   or not bool(torch.isfinite(t).all()) for t in state.values())):
        raise NasoFieldError("Unexpected pinned backbone tensor data")
    model.load_state_dict(state, strict=True)
    model.requires_grad_(False)
    model.eval()
    return model


def _decode_rgb(path):
    return _decode_rgb_bytes(_read(path, MAX_IMAGE_BYTES, "image"))


def _decode_rgb_bytes(data):
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_IMAGE_BYTES:
        raise NasoFieldError("Invalid image bytes")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            with Image.open(io.BytesIO(data)) as image:
                if (image.format not in {"JPEG", "PNG"}
                        or getattr(image, "n_frames", 1) != 1
                        or not 0 < image.width * image.height <= MAX_IMAGE_PIXELS):
                    raise NasoFieldError("Image must be a bounded single-frame JPEG or PNG")
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                # Human review sees the opaque RGB frame. Dropping alpha via
                # convert("RGB") would expose RGB samples hidden by alpha=0
                # (or PNG tRNS); never promote such pixels into the encoder.
                if image.mode != "RGB" or "transparency" in image.info:
                    raise NasoFieldError("Image must be opaque RGB")
                orientation = image.getexif().get(274, 1)
                if type(orientation) is not int or not 1 <= orientation <= 8:
                    raise NasoFieldError("Invalid image EXIF orientation")
                oriented = ImageOps.exif_transpose(image)
                oriented.load()
                return Image.frombytes("RGB", oriented.size, oriented.tobytes())
    except (OSError, SyntaxError, ValueError, TypeError, OverflowError, Warning,
            Image.DecompressionBombError):
        raise NasoFieldError("Invalid, unsafe or unsupported bounded image") from None


def preprocess_image(path):
    """RGB, EXIF orientation, aspect-preserving letterbox; never center-crop."""
    return preprocess_image_bytes(_read(path, MAX_IMAGE_BYTES, "image"))


def _letterbox_rect(size):
    w, height = size
    scale = INPUT_SIZE / max(w, height)
    nw, nh = (max(1, min(INPUT_SIZE, round(d * scale))) for d in (w, height))
    return (INPUT_SIZE - nw) // 2, (INPUT_SIZE - nh) // 2, nw, nh


def preprocess_image_bytes(data):
    rgb = _decode_rgb_bytes(data)
    left, top, nw, nh = _letterbox_rect(rgb.size)
    resized = rgb.resize((nw, nh), Image.Resampling.BICUBIC)
    canvas = Image.new("RGB", (INPUT_SIZE, INPUT_SIZE), FILL)
    canvas.paste(resized, (left, top))
    x = np.asarray(canvas, dtype=np.float32) / np.float32(255)
    x = (x - np.asarray(MEAN, dtype=np.float32)) / np.asarray(STD, dtype=np.float32)
    return np.ascontiguousarray(x.transpose(2, 0, 1)[None], dtype=np.float32)


def encode_image(model, image):
    return _encode_array(model, preprocess_image(image))


def encode_image_bytes(model, data):
    """Encode the exact immutable bytes verified by a caller."""
    return _encode_array(model, preprocess_image_bytes(data))


def _encode_array(model, pixels):
    return _forward_tokens(model, pixels)[0, 0].detach().cpu().numpy().copy()


def _encode_tokens(model, pixels):
    return _forward_tokens(model, pixels).detach().cpu().numpy().copy()


def _forward_tokens(model, pixels):
    import torch

    x = torch.from_numpy(pixels).to(dtype=torch.float32, device="cpu")
    with torch.inference_mode():
        tokens = model(pixel_values=x).last_hidden_state
        if (tuple(tokens.shape) != (1, 257, FEATURES) or tokens.dtype != torch.float32
                or tokens.device.type != "cpu" or not bool(torch.isfinite(tokens).all())):
            raise NasoFieldError("Unexpected DINOv2 token shape, dtype, device or values")
        return tokens


def add_arguments(parser):
    parser.add_argument("--head", type=Path, required=True, help="Unvalidated numeric JSON head")
    parser.add_argument("--head-sha256", required=True, help="Exact expected head file digest")
    parser.add_argument("--plan", type=Path, required=True, help="Private preregistered F1 plan")
    parser.add_argument("--rationale", type=Path, required=True, help="Private F1 selection rationale")
    parser.add_argument("--backbone", type=Path, required=True, help="Local pinned model.safetensors")
    parser.add_argument("--backbone-config", type=Path, required=True, help="Exact local pinned config.json")
    parser.add_argument("--image", type=Path, required=True, help="Local image, never a URL")
    parser.add_argument("--top-k", type=int, default=3)
    return parser


def run(args):
    head = load_head(args.head, args.head_sha256, args.plan, args.rationale)
    if type(args.top_k) is not int or not 1 <= args.top_k <= len(head.targets):
        raise NasoFieldError("Invalid top-k for preregistered target count")
    model = load_backbone(args.backbone, args.backbone_config)
    import torch
    torch.set_num_threads(1)
    result = head.classify(encode_image(model, args.image), args.top_k)
    result.update(head_sha256=args.head_sha256, plan_sha256=head.plan_sha256,
                  rationale_sha256=head.rationale_sha256, backbone=BACKBONE,
                  backbone_revision=BACKBONE_REVISION,
                  backbone_sha256=BACKBONE_SHA256, preprocess=PREPROCESS)
    return result


def run_cli(parser, args):
    try:
        result = run(args)
    except NasoFieldError as error:
        parser.error(str(error))
    except (ValueError, RuntimeError, OSError, TypeError, ImportError):
        # Framework errors may contain paths or other private information.
        parser.error("Offline Naso field inference failed; no identification produced")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


def main(argv=None):
    parser = add_arguments(argparse.ArgumentParser(description=__doc__))
    run_cli(parser, parser.parse_args(argv))


if __name__ == "__main__":
    main()
