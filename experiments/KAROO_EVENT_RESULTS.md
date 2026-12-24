# Snapshot Karoo: whole-event classification benchmark

A new independent dataset cohort tests whether Finder can measure classifier
performance without misusing sequence labels as per-frame ground truth.
This follows the [published locked protocol](KAROO_EVENT_PROTOCOL.md)
([metadata lock commit](https://github.com/sayhigab/finder/commit/f4b902abc335f6b91392e9f51b80422baec95a85)).
The dataset source is [Snapshot Karoo season 1](https://lila.science/datasets/snapshot-karoo),
Snapshot Safari, CDLA-Permissive. We rely on the publisher's sequence-level
categories, not visual verification of every species or frame.

## Support and checks

80 three-frame encounters (240 native JPEG photos; 244,651,283 bytes) across
ten declared location groups, balanced kudu and gemsbokoryx events.
Thirty training events and ten seen-test events span the first five groups;
40 test events come from five different groups. Every selected record
passed the fixed shape/format/normal-orientation checks. There were 240
unique decoded-image fingerprints and no cross-event exact pixel duplicate
group. The exhaustive bounded dHash distance ≤6 check compared 28,440
cross-event pairs: 33 candidates, all from the same location as their
partner; 20 cross partitions (train/seen-test). No cross-location candidate
was found, so the predeclared cross-location candidate review had zero
pairs. The 33 same-location candidates are unresolved, not confirmed
duplicates or proven distinct. This is not proof of independence.

All 240 frames were screened on private thumbnail sheets before fitting;
no obvious visible person was observed. Many frames are cropped, obscured,
overexposed or do not visibly show an animal. The screen does not establish
frame-level or event-level taxonomy. No frame was excluded or replaced.
Footer timestamps and camera artifacts remain in the original pixels.

## Measured outcomes

Only the declared **event label** is used as training and ground truth.
The primary model is fitted on the mean event feature vector, including
all three frames. The alternative, fixed before measurement, averages
frame probabilities from the same fitted model; no frame-label loss or
accuracy is used.

| Model | Train (30) | Seen-test (10) | Held-out (40) | Held-out macro-F1 | 95% descriptive hierarchical interval, held out |
|---|---:|---:|---:|---:|---:|
| Raw pixels, mean features | 30/30 (100%) | 6/10 (60%) | 20/40 (50%) | 0.499 | 30–70% |
| ResNet50, mean features | 30/30 (100%) | 8/10 (80%) | 30/40 (75%) | 0.749 | 57.5–87.5% |
| Raw pixels, mean probabilities | 30/30 (100%) | 6/10 (60%) | 20/40 (50%) | 0.499 | 30–70% |
| ResNet50, mean probabilities | 30/30 (100%) | 9/10 (90%) | 30/40 (75%) | 0.749 | 57.5–87.5% |

Event counts per camera group are balanced within each split, so equal-camera
event accuracy equals pooled event accuracy. The ResNet50 pooling rules
differed on one seen-test event, zero held-out events. We retain both results
and do not choose a pooling rule from held-out outcomes. The ResNet50 test
confusion matrix (rows actual, columns predicted, gemsbokoryx then kudu):
`[[16,4],[6,14]]`. Raw baseline: `[[9,11],[9,11]]`.
An independent scikit-learn accuracy, F1 and confusion calculation and direct
group averaging agreed with Finder for all twelve model/split/pooling
combinations; the frame-probability mean also agreed with direct NumPy.

The larger model generalized better on this selected cohort. These are
**model scores, not Finder accuracy**. Five held-out camera groups give
limited support; bursts can represent related animal visits even if recorded
as separate events. Same-location candidates remain unreviewed, and camera
location keys do not prove distinct hardware, individuals or deployments.
External ImageNet pretraining overlap is unknown, so the cohort is independent
of earlier Finder experiments but not a verified model-pretraining holdout.
No claim of generalization to other species, causal shortcut attribution,
statistical significance or animal visibility in each frame is warranted.
No box or mask-based audit was performed.

## Reproduce

Install Finder's demo dependencies and a compatible CPU Torch/TorchVision
pair (recorded torch 2.16.0+cpu, torchvision 0.29.2+cpu, Python 3.12.16,
NumPy 2.3.5, Pillow 13.0.0 and scikit-learn 1.8.0).
Place the exact published metadata ZIP at `runs/karoo/source.zip`, as
described in [the previous metadata study](KAROO_SEQUENCE_RESULTS.md).

```sh
pip install ".[demo,torch-export]"
# Install compatible torchvision using the official CPU wheel index.
python experiments/karoo_event_selection.py --archive runs/karoo/source.zip --output runs/karoo/selection.json
python experiments/karoo_event_materialize.py acquire --directory runs/karoo
python experiments/karoo_event_materialize.py preflight --directory runs/karoo
```

Review all private event thumbnail sheets and the prescribed candidate queue
before looking at predictions; record actual review outcomes in a local
`review.json` with the preflight SHA-256, `completed_before_predictions`,
`frames_visually_screened`, `visible_people`, and ordered
`candidate_decisions`. Do not assert a completed review unless actually
performed; terminate on a person, missing image, structural failure or
confirmed cross-event duplicate. The script verifies the lock, content hashes
and review gate. The fixed weight file is fetched from the official
TorchVision source if absent and checked against its exact hash.

```sh
python experiments/karoo_event_evaluate.py --directory runs/karoo
```

[Aggregate result JSON](KAROO_EVENT_METRICS.json) includes the metrics for
both pooling rules and each split. The private cohort and images remain local.
The recorded execution identifiers:

| Artifact | SHA-256 |
|---|---|
| Cohort semantic digest | `50fae7a77f02f8a0480312cced25461c449cc4fe10479dc91fc41afeaa93c554` |
| Ordered source-byte hash digest | `d65695ddf489eb8d0f154518c25c9a34cd7c82b2da9bcfe07498e863bd23f9ab` |
| Ordered decoded-pixel hash digest | `897af666e8414d3f67ba1551f06da104414953118cd63576dd2d70bdb2552be3` |
| ResNet50 weights | `11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca` |
| Aggregate JSON | `e08f157ec9278c5fc6abc8c2df9729024c05c6b7d1f856785e8bdae8c651f2df` |

No raw images, source identifiers, per-event or frame predictions, private
review sheets or learned weights are distributed.

**Follow-up:** the 33 same-location candidates unresolved at benchmark time
were later examined in the [locked visual and temporal review](KAROO_CANDIDATE_REVIEW_RESULTS.md).
The observations do not revise this benchmark or establish independent events.
