"""Export a tiny local classifier and matching dataset for an adapter smoke test.

Not a wildlife model or an accuracy benchmark. No weights are downloaded.
"""
import argparse
import csv
import json
from pathlib import Path

from PIL import Image


def write_fixture(folder):
    config = folder / "model.json"
    config.write_text(json.dumps({"labels": ["red", "blue"], "image_size": [4, 6],
                                  "mean": [0, 0, 0], "std": [1, 1, 1],
                                  "output": "logits"}, indent=2) + "\n", encoding="utf-8")
    rows = []
    for label, color in (("red", (255, 0, 0)), ("blue", (0, 0, 255))):
        image = folder / f"{label}.png"
        Image.new("RGB", (6, 4), color).save(image)
        rows.append([image.name, label, "test", label, "event", 0, 0, 2, 2])
    manifest = folder / "manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["image", "label", "split", "group", "sequence", "x0", "y0", "x1", "y1"])
        writer.writerows(rows)
    return manifest, config


def export_model(folder, backend):
    if backend in ("torchscript", "torch_export"):
        import torch

        class RedBlue(torch.nn.Module):
            def forward(self, x):
                return x.mean(dim=(2, 3))[:, [0, 2]]

        model = RedBlue().eval()
        example = torch.zeros(1, 3, 4, 6)
        if backend == "torchscript":
            if not callable(getattr(torch.jit, "trace", None)):
                raise RuntimeError("TorchScript requires PyTorch <2.16; choose --backend torch_export")
            path = folder / "classifier.pt"
            torch.jit.trace(model, example).save(str(path))
        else:
            path = folder / "classifier.pt2"
            torch.export.save(torch.export.export(model, (example,)), str(path))
    elif backend == "onnx":
        import onnx
        from onnx import TensorProto, helper

        path = folder / "classifier.onnx"
        graph = helper.make_graph([
            helper.make_node("ReduceMean", ["image"], ["means"], axes=[2, 3], keepdims=0),
            helper.make_node("Gather", ["means", "indices"], ["logits"], axis=1)],
            "redblue", [helper.make_tensor_value_info("image", TensorProto.FLOAT, [1, 3, 4, 6])],
            [helper.make_tensor_value_info("logits", TensorProto.FLOAT, [1, 2])],
            initializer=[helper.make_tensor("indices", TensorProto.INT64, [2], [0, 2])])
        model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
        onnx.checker.check_model(model)
        onnx.save(model, path)
    else:
        raise ValueError("Unsupported backend")
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("onnx", "torchscript", "torch_export"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=False)
    model = export_model(args.output, args.backend)
    write_fixture(args.output)
    print(f"Created {model} and matching manifest.csv/model.json")


if __name__ == "__main__":
    main()
