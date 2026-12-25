# Presence and scope gate — preregistered development experiment

The fixed six-label, training-only ranker is retained unchanged. Its Colombian
challenge showed high scores on empty and out-of-scope images. This experiment
fits a separate **three-way** head (known animal / other animal / empty frame)
on the same generic frozen MobileNetV3-Small feature representation. It never
uses a third-party species classifier, requires no bounding box in inference,
and does not use the Colombian images or labels for training or threshold
selection. The Colombian results are historical, not a fresh independent test.

## Data and label boundary

Use the pinned WCS metadata and original location-group split. All rows must
pass the original single-frame box/class consistency and sequence checks.
Train other-animal examples use Puma concolor and Cerdocyon thous; validation
uses Dasyprocta punctata and Pecari tajacu; test uses Tapirus terrestris and
Tayassu pecari (distinct taxa across splits). Empty frames must be explicitly
labelled empty in the full source and have no conflicting event evidence.
Do not infer empty from absence of boxes. Preserve historical WCS labels;
Dasypus novemcinctus sensu lato may contain several contemporary species
(Barthe et al., DOI 10.1093/sysbio/syae027; Mammal Diversity Database 1000424).
The existing armadillo rank is not a verified modern species identification.

Select by fixed SHA-256 seed finder-species-gate-v1, one frame per event,
maximum two events per location per taxon within each official split. Known
train quota 24 per source class; val 6 and test 9 (up to availability, no
replacement); unknown train 24 per taxon, val/test 20 per taxon, empty 48
train and 40 each val/test. Record shortages; never backfill after predictions.
Select a different hash ordering from the previous pilot; compare overlap
with its reproducibly reconstructed manifest, explicitly disclose any reused
events. No source may be called externally independent simply because the
official split is camera-disjoint.

## Review and fit

Before predictions, review full-frame and provided box side by side. Accept
only visibly consistent animals without a person, or visibly empty frames.
Reject uncertainty rather than guessing species. Review is a non-expert
visibility screen, not taxonomic certification. Bind decisions to the exact
selection and file/pixel hashes. Across splits, exclude BOTH endpoints of any
exact, dHash-distance <=6, or geometrically suspected duplicate, with no
post-score rescues. Training can proceed only with >=12 reviewed unique
examples of each known taxon and >=12 for each other taxon and >=24 empty.
If validation/test support is inadequate, publish a training-only gate; do
not claim validation. For exploratory validation require >=3 per known
taxon, >=12 aggregate unknown and >=12 empty, each group represented across
>=6 camera locations. A release would require a new independent cohort and
adequate uncertainty at the location level; even 0/12 negative-event errors
has one-sided exact 95% upper bound ~22.1%, not evidence of <=10% risk.

Train a standardized, class-balanced multinomial logistic regression
(C=1, max_iter=1000, seed 42) on frozen full-frame embeddings in the train
split only. Numeric arrays in JSON, no executable serialization. Compare
fixed old six-class score threshold with joint known-gate and old-ranker
thresholds. On val only, choose among the fixed grid 0.50,0.55,...,0.95,0.99
for each score; require >=90% correctness among accepted known and <=10%
false acceptance rates separately on unknown and empty, maximize correctly
accepted coverage, break ties by higher thresholds. No viable pair means
abstain all. Freeze the thresholds before test inference. Report separate
support, top-1/top-3, known acceptance/correctness, unknown/empty false
accepts, camera counts and uncertainty. No automatic species label is
enabled by this internal experiment even if thresholds pass.

A future Brazilian challenge candidate, Roboflow Fauna do interior de São
Paulo v9, is reserved from tuning. It is listed CC BY 4.0 with 3,189 images,
but the export, origin, taxon verification and event/site grouping are not
yet established. Do not treat the default image split as camera independence.

If the conservative cross-split screen or review leaves insufficient support
for the full experiment, a separately labelled **training-only** fit may use
only reviewed train-split rows, excluding every within-train exact duplicate
endpoint regardless of label. In this fallback do not run validation/test
inference or select thresholds; no performance or independence claim is
permitted. Report the reason and support, preserve the original full gate
criteria, and require a fresh external challenge before any release. This
fallback is fixed before any media access or predictions.
