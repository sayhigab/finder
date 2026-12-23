# SWG pre-prediction validation results

**Status:** full locked cohort materialized and verified; no model predictions
or training have been run. The [predefined protocol](SWG_PROTOCOL.md) and
[materialization instructions](SWG_PREFLIGHT.md) describe the fixed selection,
license, source format correction and procedure. Dataset credit:
SWG (2021): Northern and Central Annamites Camera Traps 2.0. IUCN SSC Asian Wild
Cattle Specialist Group’s Saola Working Group. Dataset.

| Check | Result |
|---|---:|
| Training (nine groups) | 108 |
| Seen-camera test (same nine groups) | 36 |
| Held-out test (nine disjoint groups) | 144 |
| Unique selected sequence IDs | 288 |
| Successfully materialized | 288/288 |
| Source bytes | 524,622,704 |
| Single-frame JPEG | 128 |
| Multi-picture JPEG with verified primary frame | 160 |
| Invalid or unavailable sources in corrected run | 0 |
| Exact decoded-pixel duplicate groups (all 288 images) | 0 |
| Cross-split dHash candidates at distance ≤6 | 38 |
| Candidates from different location groups | 0 |
| Bounded visual review | 10 |
| Visually distinct in review | 7 |
| Uncertain in review | 3 |
| Not reviewed | 28 |

The initial attempt blocked all model work: 160 unexpected-format failures.
Inspection of three rejected sources showed multi-picture JPEG with a smaller
secondary frame. A decoder correction was published before any inference;
the rerun retained every selected source and its original bytes, with the
primary decoded size matching metadata. No source was replaced or dropped.
A separate verification pass rechecked all bytes, decoded RGB hashes, boxes,
selection digest and manifest.

The complete bounded dHash search compared training against test (seen and
held-out combined), **not** within train or within test. All 38 candidates
were from the same location group. Ten were reviewed in the fixed order
before predictions by an AI assistant inspecting private contact sheets;
these are provisional visual judgments, not human-validated duplicate
ground truth. Three remain uncertain and 28 unreviewed. The observed absence
of cross-camera candidates at this threshold is not proof of no near-duplicate
leakage or of independence of animal individuals or locations.

The cohort SHA-256 remains
`d1e44c0921495ae4e1f36d92cd8d537d254f9df6941d7d67be27b129f90b6500`.
No raw source IDs, paths, individual pair decisions, source EXIF, images or
contact sheets are published. Local verification records remain under
ignored runs/. The locked evaluation may proceed with the three fixed
models, disclosing remaining uncertainty and reporting all outcomes.
