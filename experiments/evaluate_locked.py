"""Run fixed downstream models after a documented pre-prediction review."""
import argparse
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
from finder_audit.core import load_manifest,image,audit
from finder_audit.report import write_report

EXPECTED_WEIGHT_SHA256="047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"

def raw_feature(im):
    return np.asarray(im.resize((48,48),Image.Resampling.BILINEAR),dtype="float32").ravel()/255

def mobilenet_feature(cache):
    import torch
    import torchvision
    from torchvision.models import mobilenet_v3_small,MobileNet_V3_Small_Weights
    torch.set_num_threads(2)
    torch.manual_seed(42)
    torch.hub.set_dir(str(Path(cache).resolve()/"hub"))
    weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1
    # Fetch and verify before constructing the model; do not load untrusted checkpoints.
    checkpoint=Path(torch.hub.get_dir())/"checkpoints"/weights.url.rsplit("/",1)[-1]
    checkpoint.parent.mkdir(parents=True,exist_ok=True)
    if not checkpoint.exists():
        torch.hub.download_url_to_file(weights.url,str(checkpoint),hash_prefix="047dcff4",progress=False)
    digest=hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    if digest!=EXPECTED_WEIGHT_SHA256:
        raise ValueError("Official MobileNet weight SHA256 mismatch")
    model=mobilenet_v3_small(weights=None)
    model.load_state_dict(torch.load(checkpoint,map_location="cpu",weights_only=True))
    model.eval()
    transform=weights.transforms()
    def feature(im):
        with torch.inference_mode():
            x=transform(im).unsqueeze(0)
            return model.avgpool(model.features(x)).flatten().cpu().numpy()
    return feature,{"torch":torch.__version__,"torchvision":torchvision.__version__,
                   "weights":"MobileNet_V3_Small_Weights.IMAGENET1K_V1",
                   "weights_sha256":digest,"weight_url":weights.url,
                   "pretraining_overlap":"unknown"}

def fit_and_audit(samples,feature,standardize=False):
    training=[s for s in samples if s.split=="train"]
    clf=LogisticRegression(C=1,max_iter=1000,random_state=42)
    model=make_pipeline(StandardScaler(),clf) if standardize else clf
    X=np.stack([feature(image(s)) for s in training])
    model.fit(X,[s.label for s in training])
    def predict(im):
        p=model.predict_proba(feature(im)[None,:])[0]
        i=int(p.argmax())
        return str(model.classes_[i]),float(p[i])
    return audit(samples,predict,seed=42)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--review",required=True,type=Path)
    p.add_argument("--cache",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    if args.output.exists(): p.error("Choose a new output directory")
    pre=json.loads((args.dataset/"preflight.json").read_text())
    if not pre["complete_support"]: p.error("Locked support incomplete; do not present as locked evaluation")
    manifest=args.dataset/"manifest.csv"
    review=json.loads(args.review.read_text())
    if not review.get("review_completed_before_predictions") or review.get("manifest_sha256")!=hashlib.sha256(manifest.read_bytes()).hexdigest():
        p.error("Document the pre-prediction candidate review for this manifest")
    samples=load_manifest(manifest)
    results={"raw_pixels":fit_and_audit(samples,raw_feature)}
    meta={"python":platform.python_version(),"numpy":np.__version__,"pillow":pillow_version,
          "sklearn":sklearn.__version__,"seed":42,"preflight":pre,
          "reviewed_candidate_count":review.get("reviewed_candidate_count"),
          "candidate_count":review.get("candidate_count"),
          "manifest_sha256":review["manifest_sha256"]}
    try:
        feature,model_meta=mobilenet_feature(args.cache)
    except (ImportError,OSError,RuntimeError,ValueError) as e:
        meta["frozen_model_unavailable"]=str(e)
    else:
        results["mobilenet_frozen"]=fit_and_audit(samples,feature,standardize=True)
        meta["frozen_model"]=model_meta
    write_report(results,args.output)
    (args.output/"reproduction.json").write_text(json.dumps(meta,indent=2))
    for name,r in results.items():
        print(name)
        for group in ("declared_seen_groups","declared_unseen_groups"):
            v=r["metrics"][group]["original"]
            print(group,v["n"],v["accuracy"],v["macro_f1"],v["camera_cluster_summary"])
    if "frozen_model_unavailable" in meta: print("MobileNet unavailable:",meta["frozen_model_unavailable"])

if __name__=="__main__": main()
