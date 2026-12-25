# Species engine — training-data expansion (V2 development)

The previous localizer collapsed on new Costa Rican backgrounds. We will enlarge
the training cohort before changing model capacity. This is **training only**.
WCS source archives, license (CDLA Permissive 1.0), class labels and official
camera groups remain as specified in the original pilot. These are not verified
Brazilian/Mata Atlântica-only records. No public filenames, camera IDs or images.

## Frozen selection

- Use the prior pinned WCS metadata and strict per-event eligibility checks.
  Reconstruct both previously selected manifests and verify their published hashes.
- Only official training groups. Exclude every previously selected event, image
  and path, including previously rejected or unavailable candidates.
- Select up to 30 additional animal events per each of the six known source labels,
  one image per event, at most two new events per camera per label. Prefer cameras
  never selected in the old cohorts, then unused cameras within each class, then
  second events. Use fixed SHA-256 ranking `finder-species-expansion-v2`.
- In newly selected camera groups **not present in the old cohorts**, add up to
  60 metadata-labelled blank events, one per camera, with exact event/path
  exclusion. These are candidate matched negatives, not certified blanks.
- No backfill after media access. Publish aggregate counts and private manifest
  digest before extracting named photos. Missing media, ambiguous labels,
  blank-looking animals, multiple animals, bad boxes and non-animal subjects
  are recorded and excluded in a fixed visibility review before any new scores.
- Retain the verified original training review. Exact file/pixel duplicates
  are removed deterministically (keep the oldest consistent label only; exclude
  conflicting labels entirely). Record group/class support after review.
  Matched negatives must share a camera with a retained animal and remain visually
  blank. No geographically unmatched blanks. If fewer than 15 reviewed known
  images per class across old+new, or fewer than 10 new candidate blank/animal
  camera groups survive, report the shortfall rather than pretend validation.

## Intended next experiment

Compare the unchanged V1 localizer with a shared, small spatial neural head on
the earlier 14×14 MobileNet feature grid; fit only reviewed training photographs,
using horizontal flip with transformed boxes, balanced objectness loss including
matched empty frames, and bounded sigmoid center and width/height predictions.
Train crop and full-frame rankers on identical reviewed known images. Fix model
architecture, seeds, and fit protocol separately before scores. The Costa Rica
result is development evidence and will not be called independent again. Reserve
a fresh camera-disjoint, metadata-box holdout before evaluation and document
duplicate screening and group dependence. No automated species acceptance until
independent localization, unknown-species and blank validation justify it.
