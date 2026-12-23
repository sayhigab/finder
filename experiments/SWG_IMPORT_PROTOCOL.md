# SWG reviewed CCT import: fixed interoperability check

This is a compatibility check on a subset of the already published SWG
cohort, **not** a new independent benchmark or an evaluation of classifier
performance. Use the original pinned species-box metadata archive and the
selection digest in [SWG_PROTOCOL.md](SWG_PROTOCOL.md). Dataset source:
[SWG Camera Traps 2018–2020](https://lila.science/datasets/swg-camera-traps),
CDLA permissive; attribution: SWG (2021): Northern and Central Annamites
Camera Traps 2.0. IUCN SSC Asian Wild Cattle Specialist Group's Saola
Working Group. Dataset. The provider has removed human images from the
public version; metadata-only records are not media permission.

Before downloading any images, choose the first train frame for each of the
two target categories from the first three training location groups, and the
first held-out frame per category from the first three held-out groups, in
the existing locked selection order. This fixes 12 originals (6 train,
6 test, 6 location groups) without selecting on decoder outcomes. No
replacement or model inference. Preserve a private selection digest.
Use a full illustrative source split plan: known training groups are train,
all other source records test. Preserve original source IDs and annotation
scope, and do not manufacture dimensions or boxes.

Download only those 12 public animal-category paths. Verify byte limit,
actual decoded dimensions, single-frame JPEG/PNG, orientation, and the
declared box. Record unsupported formats (including MPO) separately; do
not transcode them or silently substitute a different image. Visually review
supported local photos and their annotated boxes in private; reject
ambiguous, non-animal or human-containing photos. The review is provisional
AI-assisted review, not an independent identification. Use the importer only
on the reviewed compatible subset, with no changes to the source metadata.
If no reviewed test image remains, report the failure rather than alter the
selection. Test that an unsupported image, if any, cannot produce a partial
dataset; run the actual CLI import and scan on the compatible subset.
Recheck manifest bounds, splits, label/category mapping and image bytes with
an independent implementation. Share only aggregate measurements and source
fingerprints; never share raw metadata, filenames, coordinates or photos.

Metadata-only input accommodation, recorded before image download:
the original JSON is 75,988,493 bytes, above Finder's 64 MiB cap.
Reserialize the parsed complete object with compact JSON separators
and ASCII escaping, verify round-trip equality, and retain both hashes.
The compact object is 59,962,621 bytes; no records or fields are removed,
no identifiers or values changed. Original SHA-256
`19210bf1daccdfa3b3378d58b2df823e6a3acc291fe037490ec58fb6d66dc055`;
compact SHA-256
`e696d22489db6a17c7b8e22117872d8cf61631f393266dff90b093359c5b20d9`.


Selection lock (before image download): SHA-256
`969d129de6decf4d1c928b680ea1009916b3da536932039958583dbd8e137439`,
12 rows. For a negative format test only, an unsupported MPO's primary
frame may also be inspected privately if dimensions and geometry match.
The original MPO remains unsupported and cannot enter the positive run.
