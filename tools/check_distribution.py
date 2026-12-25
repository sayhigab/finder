"""Inspect a clean source archive/wheel and exercise a fresh installation."""
import argparse
from pathlib import Path, PurePosixPath
import os
import subprocess
import sys
import tarfile
import tempfile
import venv
import zipfile


def check_archives(directory):
    wheels=list(directory.glob("*.whl"))
    sdists=list(directory.glob("*.tar.gz"))
    if len(wheels)!=1 or len(sdists)!=1:
        raise ValueError("Expected one wheel and one source archive in a fresh output directory")
    wheel,sdist=wheels[0],sdists[0]
    if not wheel.name.endswith("-py3-none-any.whl"):
        raise ValueError("Finder should be a pure-Python wheel")
    with zipfile.ZipFile(wheel) as archive:
        names=set(archive.namelist())
        required={"finder_audit/cli.py","finder_audit/demo_adapter.py","finder_audit/visual_review.py","finder_audit/calibration.py","finder_audit/position_audit.py","finder_audit/species_engine.py","finder_audit/species_gate.py","finder_audit/species_localization.py"}
        if not required<=names or not any(n.endswith(".dist-info/licenses/LICENSE") for n in names):
            raise ValueError("Required package files absent from wheel")
        if any(not (n.startswith("finder_audit/") and n.endswith(".py") or ".dist-info/" in n) for n in names):
            raise ValueError("Unexpected file in wheel")
    with tarfile.open(sdist) as archive:
        paths=set()
        for member in archive.getmembers():
            if member.isdir():
                continue
            if not member.isfile():
                raise ValueError("Unexpected non-regular member in source archive")
            path=PurePosixPath(member.name)
            if path.is_absolute() or ".." in path.parts or len(path.parts)<2:
                raise ValueError("Unsafe archive member")
            paths.add(str(PurePosixPath(*path.parts[1:])))
        required={"LICENSE","README.md","README.pt-BR.md","docs/VISUAL_REVIEW.pt-BR.md",
                  "experiments/MALAWI_FOOTER_METRICS.json","examples/demo_adapter.py",
                  "tools/package_smoke.py","tests/test_visual_review.py","tests/test_calibration.py",
                  "experiments/KAROO_CALIBRATION_VERIFICATION.json","tests/test_position_audit.py",
                  "docs/POSITION_AUDIT.pt-BR.md","experiments/KAROO_POSITION_PROTOCOL.md",
                  "experiments/KAROO_RESNET_POSITION_PROTOCOL.md","experiments/KAROO_RESNET_POSITION_METRICS.json",
                  "experiments/KAROO_RESNET_POSITION_RESULTS.md","tests/test_karoo_position_experiment.py",
                  "experiments/KAROO_RESNET_FULL_FRAME_PROTOCOL.md",
                  "experiments/KAROO_RESNET_FULL_FRAME_METRICS.json",
                  "experiments/KAROO_RESNET_FULL_FRAME_RESULTS.md",
                  "experiments/SPECIES_ENGINE_TRAINING_ONLY_HEAD.json",
                  "experiments/SPECIES_ENGINE_TRAINING_ONLY_METRICS.json",
                  "experiments/SPECIES_ENGINE_EXTERNAL_PROTOCOL.md",
                  "experiments/SPECIES_ENGINE_EXTERNAL_METRICS.json",
                  "experiments/SPECIES_ENGINE_EXTERNAL_SCREEN.json",
                  "experiments/SPECIES_ENGINE_EXTERNAL_RESULTS.md",
                  "tests/test_species_external.py",
                  "tests/test_species_gate.py",
                  "experiments/SPECIES_ENGINE_PRESENCE_HEAD.json",
                  "experiments/SPECIES_ENGINE_PRESENCE_METRICS.json",
                  "experiments/SPECIES_ENGINE_GATE_UNMATCHED_HEAD.json",
                  "experiments/SPECIES_ENGINE_GATE_UNMATCHED_METRICS.json",
                  "experiments/SPECIES_ENGINE_GATE_RESULTS.md",
                  "experiments/SPECIES_ENGINE_PRESENCE_HELDOUT_RESULTS.md",
                  "experiments/SPECIES_ENGINE_PRESENCE_HELDOUT_METRICS.json",
                  "experiments/SPECIES_ENGINE_PRESENCE_HELDOUT_OVERLAY.json",
                  "experiments/SPECIES_ENGINE_PRESENCE_ISLAND_RESULTS.md",
                  "experiments/SPECIES_ENGINE_PRESENCE_ISLAND_METRICS.json",
                  "tests/test_species_presence_heldout.py",
                  "experiments/SPECIES_ENGINE_LOCALIZATION_LOCALIZER.json",
                  "experiments/SPECIES_ENGINE_LOCALIZATION_CROP_HEAD.json",
                  "experiments/SPECIES_ENGINE_LOCALIZATION_FULL_HEAD.json",
                  "experiments/SPECIES_ENGINE_LOCALIZATION_METRICS.json",
                  "experiments/SPECIES_ENGINE_LOCALIZATION_PROTOCOL.md",
                  "experiments/SPECIES_ENGINE_LOCALIZATION_RESULTS.md",
                  "tests/test_species_localization.py",
                  "docs/SPECIES_ENGINE.pt-BR.md"}
        if not required<=paths:
            raise ValueError("Expected documentation or tests absent from source archive")
        for name in paths:
            parts=PurePosixPath(name).parts
            if any(p in {".git",".venv","runs","build","dist","__pycache__"} for p in parts):
                raise ValueError("Local/generated data leaked into archive")
            if PurePosixPath(name).suffix.lower() in {".jpg",".jpeg",".png",".mpo",".tif",".tiff",".onnx",".pt",".pt2",".pth",".csv",".html",".zip",".db"}:
                raise ValueError("Unexpected image, model, manifest or local report in source archive")
    return wheel.resolve()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--dist",type=Path,required=True)
    args=parser.parse_args()
    wheel=check_archives(args.dist)
    smoke=Path(__file__).with_name("package_smoke.py").resolve()
    env={k:v for k,v in os.environ.items() if k!="PYTHONPATH"}
    env["PYTHONUTF8"]="1"
    env["PIP_DISABLE_PIP_VERSION_CHECK"]="1"
    with tempfile.TemporaryDirectory(prefix="Finder wheel ") as temp:
        root=Path(temp)
        sandbox=root/"venv"
        venv.EnvBuilder(with_pip=True).create(sandbox)
        python=sandbox/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        def execute(*args):
            subprocess.run([str(python),*args],cwd=root,env=env,check=True)
        execute("-m","pip","install",str(wheel))
        execute("-m","pip","check")
        execute(str(smoke),"--mode","base")
        execute("-m","finder_audit.species_engine","--help")
        execute("-m","finder_audit.species_localization","--help")
        execute("-m","pip","install",f"finder-vision-audit[demo] @ {wheel.as_uri()}")
        execute("-m","pip","check")
        execute(str(smoke),"--mode","demo")
    print("Wheel/source archive checks and isolated smoke passed")


if __name__=="__main__":
    main()
