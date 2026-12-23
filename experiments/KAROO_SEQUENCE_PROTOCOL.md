# Independent validation of sequence-level annotation support

Use the [Snapshot Karoo season 1 metadata](https://lila.science/datasets/snapshot-karoo)
from LILA, distributed under CDLA-Permissive. The publisher explicitly
warns that its image-linked labels are sequence-level observations.
Pin the metadata ZIP and inner JSON hashes; do not obtain photographs
or dereference file names. Count source-declared annotation scopes,
not frame visibility. Preserve original bytes and labels.

Before calculating coverage, fix two illustrative assignments by
SHA-256 ordering of UTF-8 `42:<mode>:<key>`: mode/key is sequence/seq_id
or location/location. Allocate the first floor(60%) unique keys to
train, next floor(20%) to validation, and the remainder to test. Refuse
missing grouping keys. These are not official splits and are not
adjusted in response to outcomes.

For each annotation scope separately and all declared labels combined,
count distinct image/category, sequence/category and location/category
pairs, the range and median of units per category, number of categories
supported by just one unit and number without a known unit. Compare
categorical coverage of each split with train within the same scope.
Count sequences with explicit sequence annotations on more than one
record and those whose labeled records have different category sets.
Do not infer a missing label or require a label on every frame.

Independently compute distinct pairs by scope from original annotations
and image metadata, and compare all scopes within each split and the
whole dataset. No raw category names, identifiers or assignments are
published. Differences indicate review signals, not verified errors.
