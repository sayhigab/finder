"""Exercise an installed Finder wheel from a separate directory.

Run with the Python interpreter of a fresh, non-editable installation.
No data download, network access or third-party model is needed.
"""
import argparse
import csv
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
import tempfile

from PIL import Image
import finder_audit


def run(root, *args, console=True):
    script = Path(sysconfig.get_path("scripts")) / ("finder-audit.exe" if os.name == "nt" else "finder-audit")
    command = [str(script)] if console else [sys.executable, "-m", "finder_audit"]
    env = {k:v for k,v in os.environ.items() if k != "PYTHONPATH"}
    env["PYTHONUTF8"] = "1"
    result = subprocess.run([*command,*args],cwd=root,env=env,text=True,
                            encoding="utf-8",errors="replace",capture_output=True)
    if result.returncode:
        raise RuntimeError(f"Command failed: {args[0]}\n{result.stdout}\n{result.stderr}")
    return result.stdout


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_base(root):
    # Non-ASCII paths and spaces exercise cross-platform path handling.
    data = root/"imagens de revisão"
    data.mkdir()
    for name,color in (("treino á.png", "gray"),("teste é.png","gray")):
        Image.new("RGB",(40,40),color).save(data/name)
    manifest=data/"manifesto.csv"
    with manifest.open("w",newline="",encoding="utf-8") as handle:
        writer=csv.writer(handle)
        writer.writerow(["image","label","split","group","sequence","x0","y0","x1","y1"])
        writer.writerow(["treino á.png","shape","train","cam-a","event-a",0,0,40,40])
        writer.writerow(["teste é.png","shape","test","cam-b","event-b",0,0,40,40])
    run(root,"scan","--manifest",str(manifest),"--output","scan")
    scan=read(root/"scan/scan.json")
    assert scan["near_duplicates"]["candidate_count"]==1
    assert read(root/"scan/run.json")["ordered_image_sha256_digest"]
    run(root,"visual-review","--run","scan","--manifest",str(manifest),"--include-images",
        "--locale","pt-BR","--output","visual")
    assert "data:image/jpeg;base64," in (root/"visual/visual_review.html").read_text(encoding="utf-8")
    run(root,"review","--scan","scan/scan.json","--review","scan/review.csv","--output","review")
    summary=read(root/"review/review_summary.json")
    assert summary["candidate_count"]==1 and summary["decision_counts"]["unreviewed"]==1
    assert all(read(root/f"{stage}/run.json")["status"]=="FINISHED"
               for stage in ("scan","visual","review"))


def check_position_audit(root):
    inputs=root/"position-inputs"
    inputs.mkdir()
    Image.new("RGB",(4,4),color="red").save(inputs/"red.png")
    with (inputs/"manifest.csv").open("w",encoding="utf-8",newline="") as f:
        csv.writer(f).writerows([["image","label","split","group","sequence"],
                                ["red.png","a","test","private-group","private-event"]])
    # Trusted local module in the current directory, exposed only via python -m.
    (root/"position_smoke_predictor.py").write_text(
        'def predict(im):\n    assert im.size == (8,8)\n    return ("a",.75,{"a":.75,"b":.25})\n',encoding="utf-8")
    run(root,"position-audit","--manifest","position-inputs/manifest.csv",
        "--predictor","position_smoke_predictor:predict","--canvas","8","8","--shift","2","2",
        "--fill","127","--report-locale","pt-BR","--output","positions",console=False)
    report=read(root/"positions/position_audit.json")
    assert report["test_events"]==1 and report["inferences"]==6
    assert report["metrics_by_scope"]["all_test"]["variants"]["right"]["prediction_change_rate"]==0
    assert report["metrics_by_scope"]["test_new_groups"] is None
    assert "Auditoria controlada de posição" in (root/"positions/report.html").read_text(encoding="utf-8")
    assert "private-group" not in (root/"positions/position_audit.json").read_text(encoding="utf-8")
    (inputs/"red.png").unlink()
    (inputs/"manifest.csv").unlink()
    (root/"position_smoke_predictor.py").unlink()
    run(root,"render-metadata-report","--run","positions","--output","positions-en")
    assert "Controlled position audit" in (root/"positions-en/report.html").read_text(encoding="utf-8")


def check_sequence_calibration(root):
    # Base installation only: one full declared event per partition.
    inputs={
        "events.csv": [["event_id","group","split","label"],["e1","g1","train","a"],["e2","g2","test","b"]],
        "frames.csv": [["frame_id","event_id"],["f1","e1"],["f2","e2"]],
        "first.csv": [["frame_id","probabilities"],["f1","[1,0]"],["f2","[1,0]"]],
        "second.csv": [["frame_id","probabilities"],["f1","[1,0]"],["f2","[0,1]"]],
    }
    for name,rows in inputs.items():
        with (root/name).open("w",newline="",encoding="utf-8") as handle:
            csv.writer(handle).writerows(rows)
    (root/"classes.json").write_text('{"schema_version":1,"labels":["a","b"]}',encoding="utf-8")
    run(root,"paired-sequence-scores","--metadata","events.csv","--frames","frames.csv",
        "--first","first.csv","--second","second.csv","--class-order","classes.json",
        "--calibration","--class-support","--output","sequence","--report-locale","pt-BR")
    data=read(root/"sequence/paired_sequence_scores.json")["metrics_by_scope"]
    quality=data["test"]["calibration"]
    assert quality["first"]["multiclass_brier"]==2
    assert quality["first"]["mean_negative_log_likelihood"] is None
    assert quality["first"]["zero_true_probability_events"]==1
    assert quality["second"]["multiclass_brier"]==0
    assert data["test_known_groups"]["calibration"] is None
    assert "Qualidade das probabilidades" in (root/"sequence/report.html").read_text(encoding="utf-8")
    for name in (*inputs,"classes.json"):
        (root/name).unlink()
    run(root,"render-metadata-report","--run","sequence","--output","sequence-en")
    assert "Event probability quality" in (root/"sequence-en/report.html").read_text(encoding="utf-8")


def check_demo(root):
    run(root,"demo","--output","demo","--report-locale","pt-BR",console=False)
    result=read(root/"demo/audit.json")
    # Real fitted synthetic classifiers: the intended held-out shortcut reversal.
    for model,expected in (("raw_pixels",0.0),("foreground_control",1.0)):
        values=result[model]["metrics"]
        assert values["declared_seen_groups"]["original"]["accuracy"]==1.0
        assert values["declared_unseen_groups"]["original"]["accuracy"]==expected
    run(root,"audit","--manifest","demo/synthetic/manifest.csv",
        "--predictor","finder_audit.demo_adapter:predict","--output","custom")
    result=read(root/"custom/audit.json")["custom_model"]
    assert result["metrics"]["declared_unseen_groups"]["original"]["accuracy"]==1.0
    run(root,"render-report","--run","custom","--output","rerender","--report-locale","pt-BR")
    assert (root/"rerender/report.html").is_file()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=("base","demo"),required=True)
    args=parser.parse_args()
    version=importlib.metadata.version("finder-vision-audit")
    assert version==finder_audit.__version__
    # Refuse a checkout accidentally exposed via PYTHONPATH/editable install.
    package=Path(finder_audit.__file__).resolve()
    assert package.is_relative_to(Path(sysconfig.get_path("purelib")).resolve()), package
    with tempfile.TemporaryDirectory(prefix="Finder instalação ") as folder:
        root=Path(folder)
        assert run(root,"--version").strip()==f"finder-audit {version}"
        assert run(root,"--version",console=False).strip()==f"finder-audit {version}"
        if args.mode=="base":
            for module in ("sklearn","torch","onnxruntime","cv2","mlflow"):
                assert importlib.util.find_spec(module) is None, f"Unexpected optional dependency: {module}"
            check_base(root)
            check_sequence_calibration(root)
            check_position_audit(root)
        else:
            check_demo(root)
    print(f"Installed Finder {version}: {args.mode} smoke passed ({sys.platform}, Python {sys.version.split()[0]})")


if __name__=="__main__":
    main()
