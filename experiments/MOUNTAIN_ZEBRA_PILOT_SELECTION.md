# Locked matched future-test cohort

[Predeclared protocol](MOUNTAIN_ZEBRA_PILOT_PROTOCOL.md) ·
[Selection aggregate](MOUNTAIN_ZEBRA_PILOT_SELECTION.json) ·
[Metadata feasibility](MOUNTAIN_ZEBRA_LABEL_RESULTS.md)

The deterministic rule reproduced all five qualifying label pairs and
selected the pair with greatest fixed test support. It has two source
labels in two declared sites and 178 fixed future test events (four
label/domain strata of 83, 6, 44 and 45 events). The 80 training
events per arm are balanced by stratum (20 each). 75 training events
are shared; five earlier events beyond 24 hours in the far arm are
replaced by five within the inclusive 24-hour gap in the exposed arm.
Only two of four strata have any replacement. This is a **small exposure
contrast**, not a comparison of full training sets. There are 263
distinct events, each with one source frame under the locked complete
sequence rule. Test imbalance is retained and motivates macro-stratum
accuracy alongside pooled accuracy.

No model performance is reported at this stage. The private selection
is fixed before any media retrieval; no candidate can be substituted
after seeing an image or a model result. Do not publish the private
selection or its source event identities.

## Reproduce selection

Use the pinned source and plan from the
[metadata replication](MOUNTAIN_ZEBRA_LABEL_RESULTS.md):

```sh
python experiments/mountain_zebra_pilot_selection.py --archive runs/mtz/source.zip --plan runs/mtz/plan/fixed-window.csv --output runs/mtz/pilot
python experiments/mountain_zebra_pilot_media.py acquire --directory runs/mtz/pilot
python experiments/mountain_zebra_pilot_media.py preflight --directory runs/mtz/pilot
```

Compare the generated selection aggregate with the committed JSON.
The acquisition is bounded; a missing, invalid or exact cross-event
duplicate photo stops the pilot. Only then privately review every
event and all crossing train/test hash candidates. Do not infer duplicate
ground truth from a perceptual distance. The selection, raw images,
hash lists and review sheets remain in local ignored run directories.

## Media preflight and manual screening

[Preflight](MOUNTAIN_ZEBRA_PILOT_PREFLIGHT.json) ·
[Review aggregate](MOUNTAIN_ZEBRA_PILOT_REVIEW.json)

All 263 locked JPEGs were acquired (261,095,344 bytes); all decoded
geometries matched their source metadata, all pixel hashes were unique.
Of 34,453 distinct-event frame comparisons, 122 had dHash distance
at most six. Ten pairs cross train/test in at least one arm (10 far,
9 near, with shared pairs), and all ten were privately inspected; each
showed clearly different visible content. This does not establish
independence of animals. The 11 private contact sheets covered every
event, with no recognizable person observed. Some frames are occluded,
dark or overexposed; this is not validation of frame-level species labels.
The source camera footer remains part of the original images and is a
possible shortcut. All raw photographs and individual decisions remain
private; the public aggregate pins the exact ordered byte/pixel
fingerprints and candidate digest. No automatic data changes occurred.

To reproduce, compare the generated preflight to the committed JSON,
inspect the local review sheets, then complete the explicitly blank
local JSON decision template. The review gate rejects any unresolved
or changed result. It does not perform visual screening automatically.

```sh
python experiments/mountain_zebra_pilot_review.py template --directory runs/mtz/pilot
# Complete the private review.json from the actual visual inspection.
python experiments/mountain_zebra_pilot_review.py gate --directory runs/mtz/pilot
```
