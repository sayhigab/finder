# Independent Orinoquía sequence and location metadata preflight

Source: [Orinoquía Camera Traps](https://lila.science/datasets/orinoquia-camera-traps/),
CDLA-Permissive. Vélez J, McShea W, Shamon H, Castiblanco-Camacho PJ,
Tabak MA, Chalmers C, Fergus P, Fieberg J (2023).
[An evaluation of platforms for processing camera-trap data using artificial
intelligence](https://doi.org/10.1111/2041-210X.14044). Use the linked
metadata ZIP from LILA, not the image archive. No photographs or exact
filenames are redistributed.

The catalog describes 104,782 available images and 51 classes, while the
actual metadata ZIP contains **112,221 image records and 58 category
records**. LILA explains that references to human-containing images
remain even though those images were removed. We did not access media,
check file availability or establish the cause of each discrepancy.
The report deliberately labels counts as records, not accessible images.

| Metadata diagnostic | Result |
|---|---:|
| Image records | 112,221 |
| Annotation records | 112,267 |
| Declared locations | 49 |
| Declared sequences | 18,402 |
| Missing sequence/location keys | 0 / 0 |
| Images with multiple category IDs | 44 |
| Explicitly image-level annotation flags | 112,267 |
| Sequence-level or unspecified flags | 0 / 0 |
| Annotation rows with box fields | 0 |
| Sequences with recorded frame count different from declared count | 12 |

A scope flag is a source declaration, not independent validation that
an animal is visible. No box or event was manufactured. No sequence
spanned multiple location IDs; all recorded frame ordinals were present,
unique within sequence, and within the declared count. Twelve sequences
had fewer or more rows than declared; this is a review flag, not evidence
of corrupted files or the reason frames are unavailable.

The fixed artificial assignment rules in the
[protocol](ORINOQUIA_PROTOCOL.md) yield:

| Assignment key | Train / validation / test records | Crossing locations | Crossing sequences | Records in crossing sequences |
|---|---:|---:|---:|---:|
| Individual image ID | 67,332 / 22,444 / 22,445 | 49 | 15,703 | 103,436 (92.2%) |
| Sequence ID | 67,594 / 22,684 / 21,943 | 49 | 0 | 0 |
| Location ID | 70,285 / 18,984 / 22,952 | 0 | 0 | 0 |

The image-level plan has zero shared file references yet 85.3% of
declared sequences are divided across partitions. This makes clear
why exact reference checks alone cannot catch burst-related dependence.
Grouping by sequence fixes declared sequence overlap, but all 49
location IDs still overlap. In this archive each sequence is contained
in one recorded location, so location grouping also removes declared
sequence overlap. It does not demonstrate physical camera-device
identity, pixel uniqueness, class balance, independent events, or model
accuracy. The splits are illustrative, not publisher-provided.

Independent aggregation by unique sequence/split pairs matched every
crossing-sequence count and affected-record total. The complete
[aggregate output](ORINOQUIA_METRICS.json) is reproducible from the
pinned archive. No images or model scores were used; there is no
population-level performance claim.

## Reproduce

Download the source metadata ZIP from LILA's publisher-linked page.
Use commit `7c943726c2431d3f76c39ce0bfba325351b12f4b` for an exact
reproduction of the original aggregate JSON; newer versions add scope
coverage and frame-index convention diagnostics.
Run locally (the work directory must not already exist):

```sh
python experiments/orinoquia_metadata.py --archive runs/orinoquia/source.zip --work runs/orinoquia/reproduction-private --output runs/orinoquia/metrics.json
```

The script checks the archive and JSON SHA-256 values and writes private
metadata and plan CSV files only under the work directory. Keep those
files local; only aggregate results are shared.
