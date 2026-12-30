"""Local, dependency-free run records inspired by experiment tracking systems.

The manifest is a record of a run, not proof of downstream training history.
Only explicitly named output artifacts are hashed; raw images and paths are not
copied. A local content hash is an integrity identifier, not a signature.
"""
from contextlib import contextmanager
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import uuid

ARTIFACTS=("acanthurus_manifest.json","naso_field_witness.json","naso_field_manifest.json","naso_reconciliation.json","naso_manifest.json","position_audit.json","paired_sequence_scores.json","paired_event_predictions.json","event_chronology.json","candidate_support.json","audit.json","report.html","scan.json","review.csv","iwildcam.json","sequence_scores.json","event_temporal.json","temporal_components.json","temporal_component_review.csv","coco_camtrap.json","camtrap_dp.json","microscopy_wells.json","microscopy_acquisition.json","microscopy_sites.json","microscopy_tiffs.json","microscopy_tensors.json","microscopy_onnx.json","microscopy_ablation.json","camtrap_import.json","coco_import.json","dataset/manifest.csv","review_summary.json","visual_review.html")

def stable_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
                                    ensure_ascii=False,allow_nan=False).encode("utf-8")).hexdigest()

def file_sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as handle:
        while chunk:=handle.read(1024*1024):
            h.update(chunk)
    return h.hexdigest()

def git_state():
    root=Path(__file__).resolve().parents[2]
    if not (root/".git").exists():
        return {"commit":None,"dirty":None}
    try:
        git=lambda args:subprocess.check_output(["git","-C",str(root),*args],
            text=True,stderr=subprocess.DEVNULL,timeout=3).strip()
        return {"commit":git(["rev-parse","HEAD"]),
                "dirty":bool(git(["status","--porcelain","--untracked-files=normal"]))}
    except (OSError,subprocess.SubprocessError):
        return {"commit":None,"dirty":None}

def versions():
    out={"python":platform.python_version()}
    for name in ("finder-vision-audit","numpy","Pillow","scikit-learn","torch","onnxruntime","onnx","opencv-python-headless"):
        try: out[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: out[name]=None
    return out

def now():
    return datetime.now(timezone.utc).isoformat()

@contextmanager
def record_run(output, config, manifest=None, model_artifact=None, predictor_source_sha256=None):
    """Create a fresh run; write success or failure without swallowing exceptions."""
    output=Path(output)
    # Capture source state before creating output; paths themselves stay private.
    source=git_state()
    record={"schema_version":1,"run_id":str(uuid.uuid4()),"started_at":now(),
            "finished_at":None,"status":"RUNNING","config":config,
            "config_sha256":stable_digest(config),
            "manifest_sha256":None,
            "manifest_scope":"Manifest file contents only; not image bytes or pretraining provenance.",
            "model_artifact_sha256":None,"predictor_source_sha256":predictor_source_sha256,
            "model_provenance":"Unknown except explicitly supplied artifact/file checksums.",
            "source":source,"versions":versions(),"artifacts":{}}
    output.mkdir(parents=True,exist_ok=False)
    def save():
        temp=output/".run.json.tmp"
        temp.write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
        temp.replace(output/"run.json")
    save()
    try:
        if manifest is not None: record["manifest_sha256"]=file_sha256(manifest)
        if model_artifact is not None: record["model_artifact_sha256"]=file_sha256(model_artifact)
        save()
        yield record
        record["artifacts"]={name:{"sha256":file_sha256(output/name),
                                   "size_bytes":(output/name).stat().st_size}
                             for name in ARTIFACTS if (output/name).is_file()}
    except BaseException as error:
        record["status"]="FAILED"
        record["error_type"]=type(error).__name__
        record["finished_at"]=now()
        save()
        raise
    else:
        record["status"]="FINISHED"
        record["finished_at"]=now()
        save()


def load_completed_audit(directory):
    """Read an existing completed audit after verifying its recorded integrity.

    Hashes detect accidental modification; they are not signatures. The
    source directory is never changed.
    """
    directory=Path(directory)
    record=json.loads((directory/"run.json").read_text(encoding="utf-8"))
    if record.get("schema_version")!=1 or record.get("status")!="FINISHED":
        raise ValueError("Only FINISHED Finder v1 runs can be reused")
    config=record.get("config")
    if not isinstance(config,dict) or config.get("command") not in ("audit","demo"):
        raise ValueError("A finished classifier audit or demo is required")
    if stable_digest(config)!=record.get("config_sha256"):
        raise ValueError("Config integrity check failed")
    # Validate the identifier without copying unconstrained user metadata.
    uuid.UUID(record["run_id"])
    artifact=record.get("artifacts",{}).get("audit.json")
    if not isinstance(artifact,dict):
        raise ValueError("Missing audit.json integrity record")
    data=(directory/"audit.json").read_bytes()
    if len(data)!=artifact.get("size_bytes") or hashlib.sha256(data).hexdigest()!=artifact.get("sha256"):
        raise ValueError("Audit integrity check failed")
    results=json.loads(data)
    if not isinstance(results,dict) or not results:
        raise ValueError("Classifier audit must contain model results")
    return record,results


def ordered_image_digest(samples):
    """Bind manifest row order to local file bytes, without exporting paths."""
    return stable_digest([file_sha256(s.path) for s in samples])


def scan_inputs(manifest, record, load_manifest):
    """Capture ordered bytes before a CLI scan; verify them after it finishes."""
    samples = load_manifest(manifest)
    if file_sha256(manifest) != record["manifest_sha256"]:
        raise ValueError("Manifest changed before scan")
    record["ordered_image_sha256_digest"] = ordered_image_digest(samples)
    return samples


def verify_scan_inputs(manifest, samples, record):
    if (file_sha256(manifest) != record["manifest_sha256"] or
            ordered_image_digest(samples) != record["ordered_image_sha256_digest"]):
        raise ValueError("Manifest or image bytes changed during scan")
