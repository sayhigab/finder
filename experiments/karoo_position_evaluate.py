"""Execute the fixed raw-pixel or frozen-ResNet50 Karoo position protocol."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
from PIL import Image, __version__ as pillow_version
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from evaluate_locked import raw_feature
from evaluate_swg import frozen_feature
from karoo_event_materialize import locked, local_path, SELECTION
from finder_audit.position_audit import audit_position, load_position_manifest, DIRECTIONS
from finder_audit.provenance import stable_digest, ordered_image_digest


def verify_original_baseline(model, original, labels, events, published, model_name):
    previous_accuracy = {}
    for name in ("train", "seen_test", "heldout_test"):
        mask = np.array([e["split"] == name for e in events])
        predicted = model.classes_[original[mask].argmax(axis=1)]
        accuracy = float(np.mean(predicted == labels[mask]))
        expected = published["models"][model_name][name]["alternative_mean_frame_probabilities"]
        np.testing.assert_allclose(accuracy, expected["event_accuracy"], rtol=0, atol=1e-12)
        if model_name == "resnet50_frozen":
            matrix = np.zeros((2, 2), dtype=int)
            for row in expected["confusion_cells"]:
                matrix[row["actual_index"], row["predicted_index"]] = row["events"]
            actual = np.array([[np.sum((labels[mask] == a) & (predicted == b))
                                for b in model.classes_] for a in model.classes_])
            np.testing.assert_array_equal(actual, matrix)
        previous_accuracy[name] = accuracy
    return previous_accuracy


def evaluate(directory, output, model_name="raw_pixels"):
    if model_name not in ("raw_pixels", "resnet50_frozen"):
        raise ValueError("Choose a preregistered model")
    if output.exists():
        raise FileExistsError("Choose a new aggregate output path")
    events = locked(directory)
    published = json.loads(Path(__file__).with_name("KAROO_EVENT_METRICS.json").read_text())
    preflight = json.loads((directory / "preflight.json").read_text())
    if preflight != published["preflight"] or preflight["cross_location_candidates"] != 0:
        raise ValueError("Preflight does not match the previously screened cohort")
    hashes = json.loads((directory / "byte-hashes.json").read_text())
    if stable_digest(hashes) != preflight["ordered_byte_hash_digest"]:
        raise ValueError("Byte fingerprints differ")
    for i, event in enumerate(events):
        for j, f in enumerate(event["frames"]):
            if (f["width"], f["height"]) != (2592, 2000):
                raise ValueError("Geometry differs from locked protocol")
            if hashlib.sha256(local_path(directory, i, j).read_bytes()).hexdigest() != hashes[3*i+j]:
                raise ValueError("Image bytes differ from previous review")
    train = np.array([event["split"] == "train" for event in events])
    labels = np.array([event["label"] for event in events])
    # Both model branches reuse the original (unpadded) feature extractor and fit.
    if model_name == "resnet50_frozen":
        versions = {"python": platform.python_version(), "numpy": np.__version__,
                    "pillow": pillow_version, "sklearn": sklearn.__version__}
        if versions != published["versions"]:
            raise ValueError("Feature extraction or classifier runtime differs from reference")
        extract, model_meta = frozen_feature(model_name, directory / "weights")
        if model_meta != published["model"]:
            raise ValueError("Frozen model artifact or runtime differs from locked reference")
    else:
        extract, model_meta = raw_feature, None
    features = []
    for i in range(len(events)):
        blocks = []
        for j in range(3):
            with Image.open(local_path(directory, i, j)) as im:
                blocks.append(extract(im.convert("RGB")))
        features.append(np.stack(blocks))
        if model_name == "resnet50_frozen" and (i+1)%20==0:
            print("Original ResNet50 features", i+1, "of 80 events", flush=True)
    features = np.asarray(features, dtype=np.float64)
    if not np.isfinite(features).all():
        raise ValueError("Nonfinite feature")
    estimator = LogisticRegression(C=1, max_iter=1000, random_state=42)
    model = make_pipeline(StandardScaler(), estimator) if model_name == "resnet50_frozen" else estimator
    with threadpool_limits(limits=2):
        model.fit(features.mean(axis=1)[train], labels[train])
    if estimator.n_iter_.max() >= 1000 or tuple(model.classes_) != ("gemsbokoryx","kudu"):
        raise ValueError("Fit/label order differs")
    test = ~train
    # Verify old aggregate baseline (original inputs, mean frame probabilities),
    # not used as the reference for the new position comparison.
    original = model.predict_proba(features.reshape(-1, features.shape[-1])).reshape(80,3,2).mean(axis=1)
    previous_accuracy = verify_original_baseline(model, original, labels, events, published, model_name)
    manifest = directory / ("position-manifest.csv" if model_name == "raw_pixels" else "resnet-position-manifest.csv")
    with manifest.open("x",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(("image","label","split","group","sequence"))
        for i,e in enumerate(events):
            for j in range(3):
                writer.writerow((local_path(directory,i,j).relative_to(directory).as_posix(),
                                 e["label"],"train" if train[i] else "test",e["location"],e["event"]))
    samples=load_position_manifest(manifest)
    digest=ordered_image_digest(samples)
    if digest != preflight["ordered_byte_hash_digest"]:
        raise ValueError("Ordered manifest bytes differ")
    predictions=[]
    def predict(im):
        # Full fixed probability vector; store only in local process memory
        # for independent aggregate verification below.
        probs=model.predict_proba(extract(im).astype(np.float64)[None])[0]
        predictions.append(probs)
        index=int(probs.argmax())
        if len(predictions)%180==0:
            print("Completed",len(predictions),"of 900 calls",flush=True)
        return str(model.classes_[index]),float(probs[index]),dict(zip(model.classes_,probs))
    result=audit_position(samples,predict,canvas_size=(3240,2500),shift=(324,250),fill=127,max_inferences=900)
    if ordered_image_digest(samples)!=digest:
        raise ValueError("Input changed during audit")
    # Reference implementation: manifest event order is three frames/event;
    # model call order is five positions and one repeated center per frame.
    matrix=np.array(predictions).reshape(50,3,6,2)
    np.testing.assert_allclose(matrix[:,:,0],matrix[:,:,5],rtol=0,atol=1e-6)
    probabilities=(matrix[:,:,:5,:]/matrix[:,:,:5,:].sum(axis=3,keepdims=True)).mean(axis=1)
    true_classes=np.array([list(model.classes_).index(label) for label in labels[test]])
    names=np.array([event["split"] for event in events])[test]
    for scope,mask in (("all_test",np.ones(50,dtype=bool)),
                       ("test_known_groups",names=="seen_test"),("test_new_groups",names=="heldout_test")):
        summary=result["metrics_by_scope"][scope]
        assert int(mask.sum())==summary["events"]
        probs=probabilities[mask]
        actual=true_classes[mask]
        predicted=probs.argmax(axis=2)
        true=probs[np.arange(len(actual))[:,None],np.arange(5)[None,:],actual[:,None]]
        center_acc=np.mean(predicted[:,0]==actual)
        for j,direction in enumerate(DIRECTIONS):
            v=summary["variants"][direction]
            differences=true[:,j]-true[:,0]
            accuracy=np.mean(predicted[:,j]==actual)
            expected={"event_accuracy":accuracy,"accuracy_difference":accuracy-center_acc,
                      "prediction_change_rate":np.mean(predicted[:,j]!=predicted[:,0]),
                      "mean_true_score_difference":differences.mean(),
                      "mean_absolute_true_score_difference":np.abs(differences).mean()}
            for k,value in expected.items():
                np.testing.assert_allclose(v[k],value,rtol=0,atol=1e-12)
    report={"schema_version":1,"selection_sha256":SELECTION,"preflight_matches_prior":True,
            "prior_raw_event_accuracy_reproduced":previous_accuracy,
            "model":"raw_pixels_logistic_regression_original_train_events",
            "versions":{"python":platform.python_version(),"numpy":np.__version__,"pillow":pillow_version,
                        "sklearn":sklearn.__version__},
            "independent_numpy_reference_agrees":True,"position_audit":result}
    if model_name == "resnet50_frozen":
        report.pop("prior_raw_event_accuracy_reproduced")
        report["prior_resnet50_event_accuracy_reproduced"] = previous_accuracy
        report["prior_resnet50_confusion_counts_reproduced"] = True
        report["model"] = "resnet50_frozen_standardized_logistic_regression_original_train_events"
        report["model_provenance"] = model_meta
        report["preprocessing"] = "Original IMAGENET1K_V2 resize shorter side 232, center crop 224, normalize; may clip content after composition"
    with output.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--model",choices=("raw_pixels","resnet50_frozen"),default="raw_pixels")
    args=parser.parse_args()
    evaluate(args.directory,args.output,args.model)
