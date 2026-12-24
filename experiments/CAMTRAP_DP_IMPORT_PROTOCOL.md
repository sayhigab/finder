# Official Camtrap DP example: local media interoperability protocol

Use the [TDWG 1.0.2 tagged example](https://github.com/tdwg/camtrap-dp/tree/1.0.2/example),
derived from INBO's MICA camera trap observations. Its descriptor declares
CC0-1.0 for data and CC BY 4.0 for media; attribute the original study,
INBO and the TDWG example. The four metadata hashes are fixed in
[the previous metadata-only result](CAMTRAP_DP_EXAMPLE.md). No
nonpublic media or externally hosted Agouti images will be requested.

Metadata preflight finds 20 conservative candidates, including 10
relative paths under the versioned example's media folder. All 20
share a single deployment and taxon; the ten local candidates share
one event. This is already evidence that image count is not independent
support. It cannot support a classifier training or location-held-out
benchmark.

Before looking at any photos, select only candidate IDs at ranks 1, 5
and 10 (one-based, lexicographically sorted mediaID) among the ten
relative, declared-public JPEG candidates. No replacement or expansion.
Fetch only the exact selected files from the tagged GitHub source,
with bounded reads and no host changes. A failure stays a failure.
No remote URL in the package may be dereferenced. The complete
illustrative split assigns that single candidate deployment to test and
the other three to train/train/validation by ID. This split is for
interoperability only, not a scientific generalization test.

Review each photo privately, including the bounding box and actual
animal visibility, with no people visible; ambiguous labels are
excluded. Do not infer labels or claim expert review. Preserve the
review decision locally. Import only explicitly reviewed local files
with the existing Camtrap DP importer. Check source hashes, decoded
dimensions, media type, orientation, normalized box edges via independent
exact decimal/rational arithmetic, alias mapping, original byte and
decoded primary pixel equality. Run the ordinary Finder scan. If
all reviewed material belongs to test, cross-split overlap is vacuous;
report that rather than claiming independent support.

Record aggregate counts only; no raw media, IDs, coordinates, dates,
individual timestamps, private maps, thumbnails or image digests are
published. No classifier is run.
