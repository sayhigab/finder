# Commons photo challenge: expanded ranker improves, not deployment-ready

The independently fitted Finder heads were frozen before a public-source
domain-shift evaluation. The V2 whole-frame ranker returned the metadata
label first for **13/22 known photos (59.1%)**, compared with V1's 8/22
(36.4%); V2 crop ranked 8/22 first. The result does not establish reliable
species identification: V2 whole-frame missed every paca and quati; V2 crop
helped paca but hurt other classes. Unknown taxa still receive high known-class
scores. All models continue returning abstention, not accepted identifications.

## Separation and provenance

- [Protocol](SPECIES_ENGINE_COMMONS_PROTOCOL.md), [selection](SPECIES_ENGINE_COMMONS_SELECTION.json),
  [review lock](SPECIES_ENGINE_COMMONS_REVIEW.json), [metrics](SPECIES_ENGINE_COMMONS_METRICS.json).
- Metadata review used Wikimedia Commons direct categories, not a curated
  field benchmark. 652 direct category entries (some may overlap); filter for
  license URL, source, author, restrictions, format, size, exact taxon and
  content eligibility; merge repeated creator/source groups. 45 files from
  45 conservative groups selected, including 29 targets and 16 unknowns.
  Ocelot and margay quotas fell short; no replacement. Historical armadillo
  was not evaluated due to unresolved taxonomic mapping.
- Pre-image selection lock commit `73c659002dc3d2fb0388c8d1a074bf162fbb1902`.
  Source API file sizes, SHA-1s and raw raster dimensions were checked; one
  file's API dimensions were transposed relative to the JPEG raster and thus
  excluded without orientation relaxation. 44/45 verified. An initial
  acquisition implementation incorrectly treated the API SHA-1 as base36
  instead of hexadecimal; corrected and reran the same manifest, no selection
  or inference changes.
- Nonexpert score-free visibility review: 32 single visible metadata-
  concordant living animals, 4 unclear, 4 multiple animals, 2 non-live or
  specimens, 1 illustration, 1 possible wrong label, 1 unavailable. Frozen
  before prediction in `9198588d12be3411b6a53caf532b8d282c8832a6`.
- Exact reconstruction of all 268 V2 fitting images, which include V1's
  fitting cohort. 11,792 cross-source pairs fully screened: zero exact
  file/pixel groups, zero dHash candidates, five SIFT review candidates
  affecting one external endpoint already excluded by visual review.
  No within-cohort exact/dHash endpoint. All retained 32 rows are from
  distinct conservative metadata groups, not necessarily distinct animals.
- 8 likely wild, 7 captive and 17 unknown contexts; camera-trap and conventional
  image sources intentionally form a mixed cohort. No claim all are handheld,
  wild or Brazilian. No image bytes, crops, individual predictions, observer
  or location records published. Source licenses and attribution retained
  locally; no third-party weights redistributed. Commons metadata can change;
  the frozen manifest and review are private and must match their public
  SHA-256 commitments. Category concordance is not expert annotation.
  Exposure of the generic ImageNet backbone to these web images is unknown.

## Identical retained photos, frozen inference

| Mode | Top-1 | Top-3 | Macro Top-1 | Macro Top-3 | Unknown score >= .95 |
|---|---:|---:|---:|---:|---:|
| V1 full | 8/22 | 16/22 | 36.7% | 72.0% | 4/10 |
| V1 crop | 7/22 | 15/22 | 35.0% | 69.0% | 3/10 |
| V2 full | 13/22 | 19/22 | 60.0% | 86.0% | 4/10 |
| V2 crop | 8/22 | 16/22 | 39.0% | 73.7% | 5/10 |

Six-way uniform reference top-1 16.7%, top-3 50%, not a trained comparator.

| Known taxon | Support | V1 full top-1 | V2 full top-1 | V2 crop top-1 |
|---|---:|---:|---:|---:|
| Leopardus pardalis | 4 | 4 | 4 | 2 |
| Eira barbara | 6 | 3 | 6 | 1 |
| Procyon cancrivorus | 3 | 1 | 3 | 1 |
| Cuniculus paca | 4 | 0 | 0 | 3 |
| Nasua nasua | 5 | 0 | 0 | 1 |

Ten unknown images: four Dasyprocta punctata, three Leopardus wiedii,
three Procyon lotor. Maximum unknown scores V1-full .99945, V1-crop .99735,
V2-full .99987 and V2-crop .99990. Scores are uncalibrated; the .95 diagnostic
is not an acceptance threshold. Paired V2-vs-V1 full top-1 wins/ties/losses
5/17/0; crop 4/15/3. V2 crop vs whole frame 4/9/9. CPU inference excluding
decode on 32 images: V1-full 1.155 s, V1-crop 1.654 s, V2-full 1.067 s,
V2-crop 1.432 s on the cloud test machine, not the user's computers.

The predefined minimum (24 known photos with at least four groups each
for four classes) is **not satisfied**: 22 known images, one class with
only 3. This exploratory result neither demonstrates generalization nor
validates any score threshold. The test is now development evidence, not an
untouched validation set. It argues against relying on detector crops only
and against more score-threshold tuning. A prespecified camera-grouped
development comparison of stronger generic visual features with MobileNet
is a useful next step, followed by genuinely untouched evaluation cohorts.

Reproduction: repeated the entire cross-screen and inference on the same
locked data and artifacts. Every non-timing output and private screen hash
(`2fdaf9af811563d5e2512bb4d1448472cc94ccce88ab372ee1a46c14e2777c87`)
matched exactly. Repeat CPU times (same order as the table): 1.139, 1.514,
1.002 and 1.327 s. Local suite: 365 tests, 364 pass and one optional skip;
source/wheel build, Twine and isolated installed-wheel smoke succeeded.
