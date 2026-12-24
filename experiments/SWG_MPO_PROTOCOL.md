# SWG primary-frame compatibility regression

Use the exact fixed 12-image subset and pinned archive in
[SWG_IMPORT_PROTOCOL.md](SWG_IMPORT_PROTOCOL.md). No replacements and no
new downloads. This is a regression against the motivating cohort, not
an independent validation or a classifier benchmark.

Before testing the new importer, fix these acceptance rules: the
decoder must identify MPO, report exactly two frames, and the MP
index must explicitly describe frame zero as Baseline MP Primary Image
and frame one as a VGA or Full HD thumbnail. The first frame must match
declared dimensions; both frames must decode without orientation
transforms, the second must be smaller in both axes, and normal
byte/pixel limits apply. A separate format-only count checks the eight
previous MPO exclusions. Format compatibility is not visual or label
validation.

For end-to-end testing use exactly the three previously reviewed rows
in the previous negative test (the two admitted JPEGs and one clearly
visible wild-pig MPO). Independently inspect both frames of that MPO
before import. Reject the row if it no longer meets the review rules;
no replacement. Do not import any of the other MPOs merely because
they pass structural checks.

Run the same reviewed map without the flag, then with
`--allow-verified-primary-mpo`. Expected behavior: default rejection
with no partial dataset; opt-in success only if all rows pass.
Verify bytes and primary decoded pixels independently, along with
source split, location, sequence and rational box edges. Run the usual
Finder scan. No images, raw IDs, private map, coordinates or individual
source digests may be published. Keep the previous result unchanged.
