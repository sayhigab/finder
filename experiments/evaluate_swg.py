"""Fixed SWG downstream benchmark. Never tune on the held-out camera groups."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
from PIL import __version__ as pillow_version
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from finder_audit.core import audit, image, load_manifest
from finder_audit.report import write_report
from evaluate_locked import raw_feature
from swg_materialize import verify_materialized

SEED = 42
WEIGHTS = {
    "mobilenet_frozen": (
        "MobileNet_V3_Small_Weights.IMAGENET1K_V1",
        "mobilenet_v3_small-047dcff4.pth",
        "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"),
    "resnet50_frozen": (
        "ResNet50_Weights.IMAGENET1K_V2",
        "resnet50-11ad3fa6.pth",
        "11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca"),
}


def verify_review(preflight, review):
    count = review.get("candidate_count")
    selected = review.get("selected_review_pairs")
    decisions = review.get("decisions")
    if (review.get("manifest_sha256") != preflight["manifest_sha256"]
            or review.get("review_completed_before_predictions") is not True
            or review.get("search_complete") is not True
            or type(count) is not int or count < 0
            or not isinstance(selected, list) or not isinstance(decisions, list)
            or len(selected) != len(decisions) or len(decisions) > count
            or review.get("reviewed_candidate_count") != len(decisions)
            or review.get("unreviewed_candidate_count") != count - len(decisions)
            or [d.get("pair") for d in decisions] != list(range(1, len(decisions)+1))
            or any(d.get("decision") not in {"distinct", "uncertain", "duplicate"}
                   for d in decisions)):
        raise ValueError("Incomplete or mismatched pre-prediction review")
    if any(d["decision"] == "duplicate" for d in decisions):
        raise ValueError("Confirmed duplicate candidate requires protocol review before inference")
    return {"candidate_count": count, "reviewed": len(decisions),
            "decisions": dict(Counter(d["decision"] for d in decisions)),
            "unreviewed": count-len(decisions),
            "same_camera_candidates": review.get("same_camera_candidates"),
            "review_method": review.get("review_method")}


def whole_frame_transform(transform, im):
    """Preserve the original weights transform except for its center crop."""
    import torch
    from torchvision.transforms import functional as F
    im = F.resize(im, transform.resize_size, interpolation=transform.interpolation,
                  antialias=transform.antialias)
    if not isinstance(im, torch.Tensor):
        im = F.pil_to_tensor(im)
    im = F.convert_image_dtype(im, torch.float)
    return F.normalize(im, mean=transform.mean, std=transform.std)


def frozen_feature(name, cache, *, whole_frame=False):
    if whole_frame and name != "resnet50_frozen":
        raise ValueError("Whole-frame intervention is registered only for ResNet50")
    import torch
    import torchvision
    from torchvision.models import (mobilenet_v3_small, MobileNet_V3_Small_Weights,
                                    resnet50, ResNet50_Weights)
    torch.set_num_threads(4)
    torch.manual_seed(SEED)
    weight_name, filename, expected = WEIGHTS[name]
    if name == "mobilenet_frozen":
        weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
        constructor = mobilenet_v3_small
    else:
        weights = ResNet50_Weights.IMAGENET1K_V2
        constructor = resnet50
    if weights.url != "https://download.pytorch.org/models/" + filename:
        raise ValueError("Official weight URL differs from pinned artifact")
    checkpoint = cache / "hub" / "checkpoints" / filename
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    if not checkpoint.exists():
        torch.hub.download_url_to_file(weights.url, str(checkpoint),
                                       hash_prefix=expected, progress=False)
    digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError("Weight SHA-256 mismatch")
    model = constructor(weights=None)
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    model.eval()
    if name == "resnet50_frozen":
        model.fc = torch.nn.Identity()
    transform = weights.transforms()

    def feature(im):
        with torch.inference_mode():
            x = (whole_frame_transform(transform, im) if whole_frame else transform(im)).unsqueeze(0)
            if name == "mobilenet_frozen":
                return model.avgpool(model.features(x)).flatten().cpu().numpy()
            return model(x).flatten().cpu().numpy()

    return feature, {"torch": torch.__version__, "torchvision": torchvision.__version__,
                     "weights": weight_name, "weights_sha256": digest,
                     "weight_url": weights.url, "pretraining_overlap": "unknown"}


def fit_predictor(samples, feature, standardize):
    train = [sample for sample in samples if sample.split == "train"]
    estimator = LogisticRegression(C=1, max_iter=1000, random_state=SEED)
    model = make_pipeline(StandardScaler(), estimator) if standardize else estimator
    X = np.stack([feature(image(sample)) for sample in train])
    model.fit(X, [sample.label for sample in train])

    def predict(im):
        p = model.predict_proba(feature(im)[None, :])[0]
        index = int(p.argmax())
        return str(model.classes_[index]), float(p[index]), {
            str(label): float(score) for label, score in zip(model.classes_, p)}
    return predict


def matched_control(rows):
    paired = [r for r in rows if "random_background_masked" in r["predictions"]]
    if not paired:
        return {"n": 0}
    def accuracy(variant):
        return sum(r["predictions"][variant]["label"] == r["label"] for r in paired) / len(paired)

    def score_drop(variant):
        return sum(r["predictions"]["original"]["class_probabilities"][r["label"]]
                   - r["predictions"][variant]["class_probabilities"][r["label"]]
                   for r in paired) / len(paired)

    original = accuracy("original")
    foreground = accuracy("foreground_masked")
    control = accuracy("random_background_masked")
    return {"n": len(paired), "original_accuracy": original,
            "foreground_mask_accuracy": foreground, "same_area_control_accuracy": control,
            "foreground_accuracy_drop": original-foreground,
            "same_area_control_accuracy_drop": original-control,
            "foreground_minus_control_accuracy_drop": control-foreground,
            "foreground_true_class_score_drop": score_drop("foreground_masked"),
            "same_area_control_true_class_score_drop": score_drop("random_background_masked")}


def aggregate(result):
    rows = result["rows"]
    partitions = {"all_test": rows,
                  "declared_seen_groups": [r for r in rows if r["seen_group"] is True],
                  "declared_unseen_groups": [r for r in rows if r["seen_group"] is False]}
    return {"metrics": result["metrics"],
            "matched_control": {name: matched_control(group) for name, group in partitions.items()},
            "support": {name: dict(Counter(r["label"] for r in group))
                        for name, group in partitions.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory")
    preflight = verify_materialized(args.dataset)
    review_bytes = args.review.read_bytes()
    review = verify_review(preflight, json.loads(review_bytes))
    samples = load_manifest(args.dataset / "manifest.csv")
    metadata = {"seed": SEED, "python": platform.python_version(), "numpy": np.__version__,
                "pillow": pillow_version, "sklearn": sklearn.__version__,
                "preflight": preflight, "review": review,
                "review_sha256": hashlib.sha256(review_bytes).hexdigest(),
                "model_provenance": {"raw_pixels": {"feature": "48x48 RGB [0,1]"}},
                "unavailable_models": {}}
    # Prepare all declared weights and metadata before fitting or predicting.
    features = {"raw_pixels": (raw_feature, False)}
    for name in WEIGHTS:
        try:
            feature, provenance = frozen_feature(name, args.cache.resolve())
        except (ImportError, RuntimeError, OSError, ValueError) as exc:
            metadata["unavailable_models"][name] = type(exc).__name__
        else:
            metadata["model_provenance"][name] = provenance
            features[name] = (feature, True)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "pre_inference.json").write_text(json.dumps(metadata, indent=2))
    results = {}
    with threadpool_limits(limits=4):
        for name, (feature, standardize) in features.items():
            print("Running fixed model:", name, flush=True)
            predictor = fit_predictor(samples, feature, standardize)
            results[name] = audit(samples, predictor, seed=SEED)
            (args.output / f"{name}.json").write_text(json.dumps(results[name], indent=2))
            print("Completed:", name, flush=True)
    # These full outputs stay local; publish only the aggregate summary.
    write_report(results, args.output / "report", locale="pt-BR")
    summary = {"provenance": metadata,
               "models": {name: aggregate(result) for name, result in results.items()}}
    (args.output / "aggregate.json").write_text(json.dumps(summary, indent=2, allow_nan=False))
    for name, result in summary["models"].items():
        for role in ("declared_seen_groups", "declared_unseen_groups"):
            print(name, role, result["metrics"][role]["original"], flush=True)


if __name__ == "__main__":
    main()
