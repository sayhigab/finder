"""Opt-in CPU adapters for trusted, local single-image classifiers.

The caller must provide the actual model's preprocessing and label order.
Neither adapter downloads a model or guesses its semantics.
"""
from dataclasses import dataclass
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .prediction import normalize_prediction


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key in model config")
        result[key] = value
    return result


@dataclass(frozen=True)
class ModelConfig:
    labels: tuple[str, ...]
    image_size: tuple[int, int]  # height, width
    mean: tuple[float, float, float]
    std: tuple[float, float, float]
    output: str

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_keys)
        if not isinstance(data, dict) or set(data) != {"labels", "image_size", "mean", "std", "output"}:
            raise ValueError("Model config requires labels, image_size, mean, std, output (no extra keys)")
        labels = data["labels"]
        if (not isinstance(labels, list) or len(labels) < 2
                or any(not isinstance(s, str) or not s.strip() or s != s.strip() for s in labels)
                or len(set(labels)) != len(labels)):
            raise ValueError("labels must be unique nonempty strings in model output order")
        size = data["image_size"]
        if (not isinstance(size, list) or len(size) != 2
                or any(type(n) is not int or not 1 <= n <= 4096 for n in size)):
            raise ValueError("image_size must be [height, width] with integers in [1, 4096]")
        def triplet(key):
            values = data[key]
            if (not isinstance(values, list) or len(values) != 3
                    or any(type(x) not in (int, float) or not math.isfinite(x) for x in values)):
                raise ValueError(f"{key} must contain three finite RGB numbers")
            return tuple(float(x) for x in values)
        mean, std = triplet("mean"), triplet("std")
        if any(x <= 0 for x in std):
            raise ValueError("std must be positive")
        if data["output"] not in ("logits", "probabilities"):
            raise ValueError("output must be logits or probabilities")
        return cls(tuple(labels), tuple(size), mean, std, data["output"])

    def preprocess(self, image):
        """RGB, bilinear stretch, [0,1], per-channel normalization, NCHW float32."""
        height, width = self.image_size
        pixels = np.asarray(image.convert("RGB").resize((width, height), Image.Resampling.BILINEAR),
                            dtype=np.float32) / np.float32(255.0)
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            tensor = (pixels - np.array(self.mean, dtype=np.float32)) / np.array(self.std, dtype=np.float32)
        if not np.isfinite(tensor).all():
            raise ValueError("Preprocessing produced non-finite input")
        return np.ascontiguousarray(tensor.transpose(2, 0, 1)[None])

    def decode(self, output):
        return decode_classifier_output(output,self.labels,self.output)


def decode_classifier_output(output, labels, output_kind):
    """Validate explicit classifier output semantics without image preprocessing."""
    if output_kind not in ("logits","probabilities"):
        raise ValueError("Model output must be logits or probabilities")
    values = np.asarray(output)
    if values.shape != (1, len(labels)) or values.dtype.kind != "f":
        raise ValueError("Model must return a floating-point tensor shaped [1, number_of_labels]")
    scores = values[0].astype(np.float64)
    if not np.isfinite(scores).all():
        raise ValueError("Non-finite model output")
    if output_kind == "logits":
        scores = np.exp(scores - scores.max())
        scores /= scores.sum()
    index = int(np.argmax(scores))
    prediction = (labels[index], float(scores[index]), dict(zip(labels, map(float, scores))))
    normalize_prediction(prediction)
    return prediction


def _check_onnx_shape(shape, expected, kind):
    if len(shape) != len(expected):
        raise ValueError(f"ONNX {kind} rank does not match configuration")
    for actual, wanted in zip(shape, expected):
        # Symbolic/unknown dimensions are checked against the actual inference result.
        if isinstance(actual, int) and actual != wanted:
            raise ValueError(f"ONNX {kind} shape does not match configuration")


def onnx_predictor(model_path, config):
    """Load a trusted local ONNX classifier using CPUExecutionProvider only."""
    try:
        import onnxruntime as ort
    except ImportError as error:
        raise RuntimeError('Install the ONNX extra: pip install "finder-vision-audit[onnx]"') from error
    session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
    inputs, outputs = session.get_inputs(), session.get_outputs()
    if len(inputs) != 1 or len(outputs) != 1 or inputs[0].type != "tensor(float)":
        raise ValueError("ONNX adapter expects one float32 input and one output")
    if outputs[0].type not in ("tensor(float)", "tensor(double)", "tensor(float16)"):
        raise ValueError("ONNX adapter expects a floating-point output")
    _check_onnx_shape(inputs[0].shape, (1, 3, *config.image_size), "input")
    _check_onnx_shape(outputs[0].shape, (1, len(config.labels)), "output")

    def predict(image):
        result, = session.run([outputs[0].name], {inputs[0].name: config.preprocess(image)})
        return config.decode(result)
    return predict


def torchscript_predictor(model_path, config):
    """Load a trusted local TorchScript module, never an arbitrary checkpoint."""
    try:
        import torch
    except ImportError as error:
        raise RuntimeError('Install the TorchScript extra: pip install "finder-vision-audit[torch]"') from error
    if not callable(getattr(torch.jit, "load", None)):
        raise RuntimeError("TorchScript requires PyTorch <2.16; use ONNX or --torch-export-model for current PyTorch")
    model = torch.jit.load(str(model_path), map_location="cpu").eval()

    def predict(image):
        with torch.inference_mode():
            output = model(torch.from_numpy(config.preprocess(image)))
        if not isinstance(output, torch.Tensor) or not output.is_floating_point():
            raise ValueError("TorchScript adapter expects one floating-point tensor output")
        return config.decode(output.detach().cpu().double().numpy())
    return predict


def torch_export_predictor(model_path, config):
    """Load a trusted local torch.export ExportedProgram (.pt2) on CPU."""
    try:
        import torch
    except ImportError as error:
        raise RuntimeError('Install the torch-export extra: pip install "finder-vision-audit[torch-export]"') from error
    program = torch.export.load(str(model_path))
    # ExportedProgram.module() is already exported in the author's chosen
    # inference/training mode. Do not override mode or silently move GPU weights.
    model = program.module()
    if any(t.device.type != "cpu" for t in list(model.parameters()) + list(model.buffers())):
        raise ValueError("Export the model on CPU before auditing it")
    if any(t.device.type != "cpu" for t in program.constants.values() if isinstance(t, torch.Tensor)):
        raise ValueError("Exported model contains non-CPU tensor constants")

    def predict(image):
        with torch.inference_mode():
            output = model(torch.from_numpy(config.preprocess(image)))
        if (not isinstance(output, torch.Tensor) or not output.is_floating_point()
                or output.device.type != "cpu"):
            raise ValueError("torch.export adapter expects one floating-point CPU tensor output")
        return config.decode(output.detach().double().numpy())
    return predict
