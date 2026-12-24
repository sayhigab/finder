# Acquisition order and session preflight

A classifier can learn differences between imaging sessions or acquisition
order rather than the specimen. Even a plate-held-out split leaves this
possibility open. Run this optional metadata-only diagnostic for experiments
where each physical plate has one consistent, explicitly declared class.

Create a UTF-8 CSV with these exact columns:

```csv
session_id,acquisition_id,plate_id,acquisition_order,split,label
session-one,a1,p1,0,train,class-a
session-one,a2,p2,1,test,class-a
session-one,a3,p3,2,train,class-b
session-one,a4,p4,3,test,class-b
```

Use trusted recorded acquisition order, not file names, plate barcode order,
CSV row order, or inferred timestamps. Sessions may be declared comparison
groups, but document their meaning: a cohort is not necessarily an
uninterrupted acquisition session. Orders are comparable only within a session;
gaps are allowed. All fields are mandatory. Acquisition IDs must be globally
unique; the integer order must be unique within each session, canonical
nonnegative decimal up to 2^63−1. Splits are train, validation, test. A repeated
plate must keep one label; mixed-label plates are deliberately unsupported.
Repeat acquisitions remain separately counted and shared physical plates
are reported as warnings rather than assumed independent. File and row
bounds are 64 MiB and 500,000 rows.

```sh
finder-audit microscopy-acquisition --metadata acquisitions.csv --output runs/acquisition
finder-audit render-metadata-report --run runs/acquisition --output runs/acquisition-pt --report-locale pt-BR
```

Read both counts and order diagnostics. For each declared session, a label
span runs from its earliest to latest selected order. Two spans are disjoint
when the last order for one is strictly before the first for the other.
The example has one mixed-label session and one disjoint pair, even
though no physical plate crosses the train/test split. The same calculation
runs on all records and within each partition. Single-label sessions cannot
provide within-session label pairs. Consecutive label transitions concern
only the supplied records, not elapsed time or omitted acquisitions.
No significance test or causal claim is made. If order is unavailable,
do not fabricate it to use the audit.

The local JSON and HTML export aggregate numbers and input SHA-256 only;
no session IDs, acquisition IDs, plate IDs, labels, or actual order values.
A user should review even aggregate data before sharing.

[Real CPJUMP1 metadata-only validation](../experiments/CPJUMP1_ACQUISITION_RESULTS.md)
and the earlier [trained classifier pilot](../experiments/CPJUMP1_CELLLINE_RESULTS.md).
