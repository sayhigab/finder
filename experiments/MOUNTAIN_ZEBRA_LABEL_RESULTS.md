# Mountain Zebra: larger independent replication

[Protocol](MOUNTAIN_ZEBRA_LABEL_PROTOCOL.md) · [Frozen preflight](MOUNTAIN_ZEBRA_PREFLIGHT.json) ·
[Aggregate results](MOUNTAIN_ZEBRA_LABEL_METRICS.json)

[Snapshot Mountain Zebra](https://lila.science/datasets/snapshot-mountain-zebra)
is a separate Snapshot Safari park released under CDLA Permissive.
The pinned JSON contains 73,570 image records (the publisher reports
73,034 available images), 73,606 annotations, and 71,688 intact events
in 19 declared groups. All event intervals have valid recorded naive
timestamps; these do not prove synchronized clocks or independent animals.
The fixed preflight assigns 57,343 events to train and 14,345 to future
test. No image bytes are acquired.

The conservative source-label rule accepts 5,557 events. 66,095 events
are empty/human under the rule; 36 have conflicting categories. The
future test has 1,096 known source-label events (43 categories), with
13,249 blank for this task. Category labels need not all denote species.

| Gap | Retained train | Known-label train | Known test events without global class support | Known test events without same-domain class support |
|---:|---:|---:|---:|---:|
| 0 s | 57,343 | 4,461 | 11 | 112 |
| 60 s | 57,337 | 4,460 | 11 | 112 |
| 10 min | 57,249 | 4,458 | 11 | 112 |
| 1 h | 56,915 | 4,451 | 11 | 112 |
| 24 h | 55,196 | 4,415 | 11 | 216 |

Every test domain still has some retained training at 24 hours.
However, 104 additional known test events lose same-domain label support:
112/1,096 (10.2%) initially versus 216/1,096 (19.7%) after the 24-hour
buffer. Three of 43 test labels are absent globally for every gap. The
global absence count alone would hide the loss of local class coverage.
All 79,210,806 comparable train/test margins were independently checked
in bounded NumPy blocks, with identical retained counts and label metrics.

**Pilot feasibility:** nine domains have at least two eligible labels.
Five label pairs satisfy the unchanged predeclared minimum in two domains
and have at least one removed training event. The largest support across
qualifying pairs is 178 known test events and the largest loss is 20
training events (separate maxima, not necessarily the same pair).
This is a feasibility screen, not an accuracy experiment. Next, lock a
selection rule, fixed test set, balanced training size and comparison
design before accessing any media. No category IDs, location keys,
individual times, images or source records are published.

## Reproduce locally

```sh
mkdir -p runs/mtz
curl -fL --max-filesize 20000000 https://storage.googleapis.com/public-datasets-lila/snapshot-safari/MTZ/SnapshotMountainZebra_S1_v1.0.json.zip -o runs/mtz/source.zip
python experiments/mountain_zebra_label_support.py --archive runs/mtz/source.zip --output runs/mtz/plan
python experiments/mountain_zebra_label_support.py --archive runs/mtz/source.zip --plan runs/mtz/plan/fixed-window.csv --output runs/mtz/labels
finder-audit event-chronology --metadata runs/mtz/plan/fixed-window.csv --labels runs/mtz/labels/labels.csv --gap-seconds 0 --gap-seconds 60 --gap-seconds 600 --gap-seconds 3600 --gap-seconds 86400 --output runs/mtz/audit --report-locale pt-BR
```

Compare the generated preflight and metrics JSON to the pinned aggregate
files. The generated CSV files are local inputs; do not publish them.
