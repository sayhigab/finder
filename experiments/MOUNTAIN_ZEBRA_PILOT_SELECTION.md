# Locked matched future-test cohort

[Predeclared protocol](MOUNTAIN_ZEBRA_PILOT_PROTOCOL.md) ·
[Selection aggregate](MOUNTAIN_ZEBRA_PILOT_SELECTION.json) ·
[Metadata feasibility](MOUNTAIN_ZEBRA_LABEL_RESULTS.md)

The deterministic rule reproduced all five qualifying label pairs and
selected the pair with greatest fixed test support. It has two source
labels in two declared sites and 178 fixed future test events (four
label/domain strata of 83, 6, 44 and 45 events). The same 80 training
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
