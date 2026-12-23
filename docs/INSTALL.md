# Install Finder without cloning the repository

Finder is an alpha research toolkit. The Python distribution is
`finder-vision-audit`; the Python module is `finder_audit`; the console
command is `finder-audit`. A separate environment is recommended.
The project is not currently distributed via PyPI.

## Install the current GitHub source

Requires Python 3.10+ and internet for installation; **no Git, GPU or API
key** is needed. The demo works locally after installation. Create the
environment in a new folder where you want to run Finder.

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "finder-vision-audit[demo] @ https://github.com/sayhigab/finder/archive/refs/heads/main.zip"
.\.venv\Scripts\python.exe -m finder_audit --version
.\.venv\Scripts\python.exe -m finder_audit demo --output demo
Start-Process .\demo\report.html
```

Linux/macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install "finder-vision-audit[demo] @ https://github.com/sayhigab/finder/archive/refs/heads/main.zip"
.venv/bin/python -m finder_audit --version
.venv/bin/python -m finder_audit demo --output demo
```

Open `demo/report.html` in your browser. Reruns need a new output
directory. The demonstration trains two small models on synthetic
images, not real-world wildlife data; see the [benchmark](SYNTHETIC_BENCHMARK.md).
The bundled toy adapter is available as
`finder_audit.demo_adapter:predict`, even without a repository checkout.
Use `python -m finder_audit --help` (with the same environment Python)
to see commands.

The `main.zip` URL follows the development branch. For a reproducible
installation replace `refs/heads/main` with a full Git commit SHA from
the repository; retain the exact URL or downloaded archive checksum
alongside run records. The alpha version number alone does not identify
a development commit. To install again after changing the URL, use a
new environment or force reinstall explicitly.

## Optional features

- Without `[demo]`, the base package requires only NumPy and Pillow
  and supports model-free scan, visual review, metadata preflight and
  trusted user-provided predictors.
- `[demo]`: adds scikit-learn.
- `[geometry]`: adds headless OpenCV.
- `[onnx]`, `[torch-export]`, `[torch]`: model adapters, each with
  its declared compatibility range; see [local models](LOCAL_MODELS.md).
- `[mlflow]`: local experiment tracking.

Combine extras in brackets, e.g. `[demo,geometry]`. No need to
install all extras. Dependencies may differ by platform and Python
version; follow the compatibility instructions for optional models.

## Build and validate a distributable package

Developers should run from a **clean Git checkout** (do not build from
a folder containing private experiment or dataset files outside
ignored folders).

```sh
python -m pip install build twine
python -m build --outdir dist/package-check
python -m twine check dist/package-check/*
python tools/check_distribution.py --dist dist/package-check
```

This builds a source archive and pure-Python wheel, checks metadata,
inspects archive contents for unintended data, and installs the wheel
in a fresh isolated environment. The smoke tests exercise the actual
console entry point, Unicode/space-containing local paths,
model-free scan, private visual review, review CSV, the synthetic
demo, installed toy adapter and report re-rendering. The base
installation is tested without optional large dependencies. No
registry upload happens. The CI matrix covers Linux Python 3.10/3.12,
Windows Python 3.12 and macOS Python 3.12 for this package workflow;
see [Actions](https://github.com/sayhigab/finder/actions) for the
actual latest outcomes. The optional backends have separate CI jobs.
