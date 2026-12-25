# External crop-ranking failure: CEMEDE–REDBIOMA (Costa Rica)

The [preregistered protocol](SPECIES_ENGINE_LOCALIZATION_COSTA_PROTOCOL.md) and frozen [label-only selection](SPECIES_ENGINE_LOCALIZATION_COSTA_SELECTION.json) were published before decoding selected images. Source Salinas-Acosta et al. (2025), [CEMEDE–REDBIOMA original full frames](https://huggingface.co/datasets/redbioma/cemede-redbioma-ct-original), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). All three test parquet shard hashes and source row counts matched. No changes to the three trained models.

Selection: 30 *Cuniculus paca*, 30 *Nasua narica* (not the known *N. nasua*), 15 *Didelphis marsupialis*. All 75 decoded; pre-prediction nonexpert visibility review retained 54 single visible animals (26/15/13 respectively), excluding 13 multi-animal and 8 unclear frames. 10,200 full-frame WCS-training × external pairs searched: zero exact file/pixel groups, zero dHash and zero SIFT candidates. Within external, 76 dHash pairs at distance ≤6 (43 endpoints, no exact duplicate groups); all flagged endpoints removed. The resulting 16 rows are not independent biological observations: the source is a single small reserve, several images share nearly identical watering-station backgrounds and the distributed table lacks camera/video IDs. Do not extrapolate accuracy, confidence intervals or deployment risk. The source selection intentionally has no blank class and no bounding-box ground truth.

## Paired results, same retained photos

| Provider species | n | Full-frame top choice | Learned crop top choice |
|---|---:|---|---|
| *C. paca* (known) | 2 | historical *D. novemcinctus* ×2, top-1 and top-3 0/2 | *Eira barbara* ×2, top-1 and top-3 0/2 |
| *N. narica* (unknown close relative) | 13 | *N. nasua* ×8, historical *D. novemcinctus* ×3, *E. barbara* ×1, *L. pardalis* ×1 | *Eira barbara* ×13 |
| *D. marsupialis* (unknown) | 1 | historical *D. novemcinctus* ×1 | *Eira barbara* ×1 |

For the 14 unknown rows, the closed-set full-frame max score was ≥0.95 in 1/14; crop max score was ≥0.95 in 7/14. These are hypothetical acceptances, **not actual acceptances**. No threshold is selected and all predictions abstain. There is no evidence of crop improvement. The sample of two known species photos is far too small to estimate species accuracy; the collapse of every crop ranking to tayra is a concrete counterexample to deploying the model. More generally, the training-only near-perfect fit was misleading as expected.

### Post-hoc proposal diagnostic (not a prespecified metric)

In the 16 retained frames, 12 proposals chose the same bottom-left grid cell (42 of 0–48). Ridge center-offset predictions needed clipping in 14/16 and log-size predictions in 12/16. Reviewing the private proposal overlays after seeing scores revealed repeated boxes over the gravel/watering station and several boxes missing most or all of the actual animal. This is direct evidence of localization failure on these examples; it does not prove exactly which pixels caused the failure, nor establish IoU because external ground-truth boxes are unavailable. The diagnostic changes no selection decisions or weights.

Machine summaries: [metrics](SPECIES_ENGINE_LOCALIZATION_COSTA_METRICS.json), [post-hoc diagnostic](SPECIES_ENGINE_LOCALIZATION_COSTA_DIAGNOSTIC.json). Source raw photos and source identifiers are not published. The two classifiers and localizer remain experimental. Inference of the 16 rows (excludes model loading, review, acquisition and screening) took ~0.87 s on cloud CPU.

### Next experiment

This cohort is now a development comparator, not a fresh test. Do not tune a confidence cutoff on it. Expand training using verified animal boxes from more locations, preserving exact source metadata and class review. Compare a higher-resolution spatial head (e.g. intermediate MobileNet grid instead of only 7×7 final features), stronger regularization and explicit matched empty/foreground negatives using a locked training-only protocol. Evaluate on separate annotated box data, with true localization IoU and paired classifier metrics, and use new source/group holdout for any candidate improvement. Require measured improvement and refusal on out-of-scope animals before considering automatic identification, not synthetic/in-sample successes.

Repetition: the complete second run returned exactly the same private screen digest and aggregate metrics (ignoring elapsed time); 0.97 s inference. This checks software reproducibility, not independence.

### Reproducibility notes

The experiment requires PyArrow for the original parquet container, and the existing image/geometry/CPU model dependencies from the prior guides. Download the three pinned test shards only from the source repository revision in the protocol into a private ignored directory. Verify each byte count/digest. Run `species_localization_costa.py select` to produce the private selection and aggregate counts, and `materialize` to decode the 75 selected frames into a separate private directory. Use `--help` for each subcommand. Inspect the contact sheets without model predictions and bind the reviewed decisions to the materialized hashes. The published review hash records the original decision set; a new reviewer should independently review and record their own decisions, not claim equality if they differ. Run `evaluate` with the pinned WCS training selection, original training review/media, exact published three heads, and the pinned backbone; it fails on provenance discrepancies. The optional post-hoc diagnostic reads the exact retained ordinals from the private screen without changing exclusions. Keep all source and result-level private inputs inside ignored `runs/`.
