# Orinoquía independent metadata preflight protocol

Use the [Orinoquía camera trap metadata](https://lila.science/datasets/orinoquia-camera-traps/)
published by LILA, under CDLA-Permissive. Use only the small metadata
ZIP, not the 72 GB photo archive. The publisher states human-containing
images are removed but their references remain; metadata records must
therefore not be equated to available photographs. No source image
references are dereferenced. Pin the original ZIP and inner JSON bytes.

Count image, category and annotation rows, location/sequence coverage,
sequence-level vs explicitly image-level flags, declared frame cardinality
and ordinal anomalies, and presence (not validity) of box fields. No
sequence-level observation is upgraded to frame ground truth.

Before inspecting these diagnostics, fix three illustrative split rules:
for each image record, use the SHA-256 ordering of
UTF-8 `42:<mode>:<key>`, where mode/key is image/id, sequence/seq_id
or location/location respectively. Assign the first floor(60%) unique
keys to train, the next floor(20%) to validation, and the rest to test.
Require all grouping keys present, otherwise report an unavailable plan.
Compare location, sequence and exact filename overlap and number of
image records in crossing sequences. No split tuning, optimization or
model inference. Plans remain private. These are not official assignments.

Use the same source to independently calculate crossing sequence groups
and support with a separate aggregation via the Python standard library.
Publish only counts/hashes. No row identifiers, paths or class labels.
