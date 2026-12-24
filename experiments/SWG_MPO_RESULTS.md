# SWG primary-frame compatibility regression: results

See the [fixed protocol](SWG_MPO_PROTOCOL.md) and the
[previous CCT import result](SWG_IMPORT_RESULTS.md). The same 12-source
subset was retained; there were no replacements or new downloads.
No classifier was evaluated.

| Check | Result |
|---|---:|
| Previously excluded MPO, format-only checks passed | 8 / 8 |
| MPO dimensions (all eight), primary / thumbnail | 3840 × 2880 / 640 × 480 |
| Prior reviewed JPEG rows retained | 2 |
| Previously reviewed MPO rows retained after checking both frames | 1 |
| Default mode | rejected; no partial dataset |
| Opt-in import | 3 (1 train / 2 test; 3 locations and sequences) |
| Imported original bytes | 4,979,773 |
| Independent manifest, raw bytes and primary RGB pixel checks | 3 / 3 |
| Cross-split location / sequence / exact pixel overlap | 0 / 0 / 0 |
| Near-duplicate candidates | 0 |

All eight MPO headers describe the first frame as a Baseline MP Primary
Image and the second as a VGA thumbnail. Only the previously reviewed
MPO showing a clearly visible wild pig was admitted: full primary,
annotated region and secondary thumbnail were inspected locally. This
is a provisional AI-assisted review, not independent species
identification. The other seven MPOs were **not** imported; a format pass
is not equivalent to review or permission. The three admitted rows share
one source category, so they are not classifier-ready.

An initial implementation rejected the two genuine single-image JPEGs
because they also carry MP indexes. Inspection showed one declared
primary entry at offset zero; at least one entry's recorded byte size
did not equal the actual file length. Finder now distinguishes these
single-entry JPEG indexes from ambiguous MP metadata, and validates
actual decoding and dimensions rather than treating the stored length as
authoritative. The synthetic regression preserves that behavior. This
is not a full MPF conformance validator.

The opt-in leaves each original file byte-for-byte intact, including
the thumbnail and embedded metadata; the ordinary scanner reads the
primary. The independent verifier checked the source SHA-256, alias
bijections, rational box edges, split, category, copied bytes and both
decoders' frame-zero RGB pixel hashes. The default failure was repeated
after the single-entry fix and recorded FAILED. No private metadata,
images or review map are distributed.

## Reproduce

Follow [the previous protocol](SWG_IMPORT_PROTOCOL.md) to prepare the
same fixed subset. Review the primary and thumbnail locally and produce
your own private three-column review map. Use the previously approved
two JPEGs and clear MPO for the fixed regression; if review differs,
record that without replacement.

Repeat the CCT import command with and without
`--allow-verified-primary-mpo` in separate fresh output directories.
Then verify and scan:

```sh
python experiments/swg_import_check.py verify --output runs/swg-import --review-map runs/swg-import/reviewed-mpo.csv --allow-mpo --run runs/swg-mpo
finder-audit scan --manifest runs/swg-mpo/dataset/manifest.csv --output runs/swg-mpo-scan
```

See [CCT import guide](../docs/COCO_CAMTRAP.md) for exact bounds and review
requirements. The optional mode is only a format-compatibility
improvement on the motivating cohort, not independent audit accuracy.
