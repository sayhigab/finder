# Compare Finder runs in local MLflow

[Português brasileiro](MLFLOW.pt-BR.md)

Finder can export aggregate classifier-audit results to a **local SQLite**
database for comparing experiments. This optional integration uses the
[MLflow tracking client](https://mlflow.org/docs/latest/ml/tracking/tutorials/local-database/).
It does not train or rerun a model.

## Try it

From the repository root and an activated virtual environment:

```bash
python -m pip install -e ".[demo,mlflow]"
python -m finder_audit demo --output runs/tracking-demo
python -m finder_audit export-mlflow --run runs/tracking-demo --store runs/local-mlflow
```

The database `runs/local-mlflow/finder.db` contains two runs: the synthetic
`raw_pixels` and `foreground_control` classifiers. Export other completed
`audit` or `demo` run folders into the same store to compare them. Re-exporting
the same unmodified completed run is idempotent in sequential use. Do not run
concurrent exports into the same store. A previously failed/conflicting run
must be inspected or exported to a different store.

## Open the comparison UI (optional)

In PowerShell on Windows:

```powershell
$env:MLFLOW_DISABLE_TELEMETRY = "true"
mlflow server --backend-store-uri sqlite:///runs/local-mlflow/finder.db --host 127.0.0.1 --port 5000
```

On macOS/Linux:

```bash
MLFLOW_DISABLE_TELEMETRY=true mlflow server --backend-store-uri sqlite:///runs/local-mlflow/finder.db --host 127.0.0.1 --port 5000
```

Open http://127.0.0.1:5000 and select the **Finder audits** experiment. Stop the
local server with Ctrl+C. Do not expose this database/server publicly.

## What gets exported

- Accuracy, macro F1, paired accuracy drop, prediction-change rate and sample
  count for original and masked inputs.
- Fixed-target score drop and its support, when available.
- Only all-test and aggregate seen/unseen-camera groups. No individual camera
  identifiers, classes, images, individual predictions, paths or report artifacts
  are copied from the source audit.
- Finder run identifier, audit/config SHA-256 and available manifest/model/source
  file checksums and Git commit/dirty indicator.

The exporter requires a FINISHED Finder run and validates the stored
configuration digest and audit file size/hash before copying metrics. These
checks detect accidental modification; they are not a digital signature or
proof of provenance. Imported metrics must not be treated as independent
evaluations if the datasets overlap. The local database may contain local
MLflow metadata and should not be shared indiscriminately.

The exporter explicitly uses SQLite rather than an environment-configured
remote tracking URI. [MLflow telemetry](https://mlflow.org/docs/latest/community/usage-tracking/)
is disabled inside the exporter process; the commands above also disable it
for the optional UI process. No source artifacts are logged or uploaded.
