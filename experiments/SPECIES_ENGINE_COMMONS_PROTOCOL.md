# Frozen ranking challenge: Wikimedia Commons photos

Question: do the two existing Finder-owned rankers distinguish their target
mammals on photos from a different public source, rather than merely localize
unknown mammals? This is a small exploratory domain-shift challenge, not a
Brazilian field benchmark. Neither Finder head was fitted on Commons; the
generic pretrained backbone's historical exposure to web images is unknown.

Use direct file members of the Commons categories for five exact known labels:
Cuniculus paca, Eira barbara, Leopardus pardalis, Nasua nasua and Procyon
cancrivorus. Omit historical Dasypus novemcinctus because the modern species
mapping is uncertain, but leave its output column in the frozen six-way heads.
Unknown challenge categories are Procyon lotor, Leopardus wiedii and Dasyprocta
punctata, never equated with a target label. No blank calibration in this set.

Before fetching any image:
1. Snapshot every direct category page via the official MediaWiki API,
   following continuation; retain raw metadata locally and hash its bytes.
   Review attribution, license URL, description and credit/source for every
   candidate. JPEG/PNG only, at most 20 MiB and 40 million pixels. Accept known
   CC0, public domain, CC BY or CC BY-SA 2/3/4 licenses with clear creator and
   source; no restricted files, iNaturalist-derived records, ambiguous rights,
   maps, specimens, illustrations, composites, derivatives, signs, tracks or
   ambiguous/wrong species. CC BY-SA files are evaluated locally only; neither
   originals nor crops/derivatives are published. Retain creator, file page,
   license and credit in the private manifest. Commons category membership
   itself is not independent taxonomic verification.
2. Assign a conservative source group from creator/source and identifiable
   shared capture project or venue; merge aliases, photographer pseudonyms
   when known and repeated venue/project where discernible. A single same-
   group file across the entire sample, globally. Unknown acquisition overlap
   is a limitation. Document metadata exclusions and never substitute media
   after selecting. Sort eligible rows with fixed SHA-256 seed, quotas six
   per target and six per unknown, in fixed class order (scarcer known classes
   first). Lock exact manifest digest and aggregate counts publicly before
   opening photo bytes. No per-file location, observer identifiers or media
   published.
3. Retrieve exact originals from official upload host, use explicit bounded
   request and verify type, dimensions, byte limit and hash; visually review
   for a sufficiently visible single animal concordant with metadata, without
   viewing classifier predictions. Exclude obscured, multiple, uncertain,
   mismatches, people or privacy concerns. Lock decisions and media hashes
   before inference. Record captive/wild/unknown context if evident, but no
   context-specific inference or buying new data.

Screen all 268 frozen V2 fitting photos (including the 136 V1) against all
retrieved external images using exact file/pixel hashes, dHash <=6 and complete
bounded geometric verifier; exclude every cross-candidate external endpoint
and every within-external exact/dHash endpoint. No mask or threshold tuning.
Use identical retained samples to compare V1 full-frame head, V1 localized crop
head, V2 full-frame head, V2 detected crop head. No learned adaptation,
calibration or threshold selection on this cohort. Report per-class support,
top-1/top-3 on known classes, micro and macro mean per-class accuracy, paired
wins/ties/losses, unknown maximum scores, and CPU time (not latency claims for
user computers). Uniform six-way chance references are 1/6 and 3/6, not a
trained baseline. An adequate exploratory sample requires at least 24 known
images across at least four classes with at least four images each; otherwise
report limited evidence explicitly, including all supported classes. All
rankers must abstain for both known and unknown; no identification is accepted.
After use this cohort is no longer fresh evaluation evidence.

Sources: [Commons reuse guidance](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia),
[Categorymembers API](https://www.mediawiki.org/wiki/API:Categorymembers),
[Imageinfo API](https://www.mediawiki.org/wiki/API:Imageinfo).
Frozen V1/V2 artifacts are those in the expansion/independent Oregon reports.

Metadata-only clarification before media: the large P. lotor direct category
is restricted to explicitly binomial-labeled own-work files (in description).
This makes its negative cohort auditable without using loosely labeled photos.
Use valid canonical Creative Commons license URLs and retain attribution.
Review candidates conservatively using metadata, with explicit eligible
allow-list; unreviewed or ambiguous entries remain excluded. Source groups
are transitive across creator and documented common project/venue.
