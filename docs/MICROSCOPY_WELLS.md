# Microscopy well metadata preflight

[Português brasileiro](MICROSCOPY_WELLS.pt-BR.md)

Finder can inspect the declared split of a microscopy well table without
reading images or requiring a model. Use this to distinguish well, plate,
batch, perturbation and target overlap before pursuing an image audit.

Create a local UTF-8 CSV with exactly these columns in order (the values
below are illustrative):

```csv
plate_id,well_id,batch_id,batch_status,cell_line,modality,perturbation_id,target_id,timepoint,split
plate-1,A01,batch-1,known,line-a,modality-a,pert-1,target-1,t1,train
plate-2,A01,,ambiguous,line-a,modality-b,pert-2,target-1,t1,test
```

Each row represents a **unique well** within the corpus. `plate_id`
identifies a physical plate globally in this input; if source numbers
are local, create explicit aliases from documented identities rather
than guessing. `well_id` is scoped to the plate. Repeated plate/well
rows are rejected, even if they have different splits. This contract
is not for individual fields of view, single cells, repeated imaging
captures or channels. It does not collapse them automatically.

Use `batch_status` = `known`, `unknown` or `ambiguous`. Only a
known status may have a nonempty `batch_id`; all wells of a plate
must agree. An unknown or ambiguous batch is not treated as a synthetic
shared batch and is not included in known-batch overlap. Keep the
uncertainty instead of picking the first matching batch. `target_id`
may be empty; no missing target is inferred. Perturbations are scoped
by modality. A context is the tuple of cell line, modality, perturbation
and timepoint. These are declared strings, not biological class labels.

`split` must be train, validation or test; an empty partition is
reported, not silently filled. Bounds: 64 MiB, 500,000 rows and
256 characters per field. IDs are case-sensitive. No URIs or paths are
dereferenced, and no imagery is accessed.

```sh
finder-audit microscopy-wells --metadata runs/private-wells.csv --output runs/well-preflight
finder-audit render-metadata-report --run runs/well-preflight --output runs/well-preflight-pt --report-locale pt-BR
```

The aggregate JSON `microscopy_wells.json` and bilingual offline HTML
report show counts by split, plate and known-batch support, uncertain
batch bindings and missing targets, plus pairwise overlap and affected
well counts for seven identity namespaces. Perturbations and declared
targets absent from the training split are counted within their own
namespace. The run records the exact input hash. No raw identifiers,
perturbation names, target names or source tables are exported.

Shared units are review signals, not necessarily mistakes: a cross-modal
benchmark may deliberately reuse targets; a timepoint-holdout benchmark
may deliberately reuse perturbations. Plate-disjoint partitions may
still share known batches. Unknown batches mean the report cannot
establish full independence. The result is not classifier accuracy,
label validation, or biomedical advice. No dummy boxes, fake labels, or
masks are generated.

[Real CPJUMP1 interoperability result](../experiments/CPJUMP1_WELLS_RESULTS.md).

For a separate inventory of fields of view and declared channels, see
[microscopy site/channel preflight](MICROSCOPY_SITES.md).
