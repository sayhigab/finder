# Finder localization and crop ranking: actual train-only weights

The [protocol](SPECIES_ENGINE_LOCALIZATION_PROTOCOL.md) was published before fitting. All 236 original source training files and historical visibility decisions were recovered byte-for-byte against the original review digest. The fit used 136 visible annotated animals across the eight source labels; the paired classifiers used the same 100 animals from the six known labels (paca 15, historical armadillo 18, tayra 20, ocelot 17, coati 16, crab-eating raccoon 14). The model is not trained from scratch: only the Finder localization and ranking heads were fitted, with the upstream ImageNet backbone frozen. No empty/validation/test features were used in training.

| Training smoke only | Result |
|---|---:|
| Highest-score spatial cell contains annotated center | 136/136 |
| Proposal overlap IoU ≥ 0.50 | 136/136 |
| Mean proposal IoU | 0.9880 |
| Full-frame top-1 / top-3 | 100/100 / 100/100 |
| Oracle box top-1 / top-3 | 100/100 / 100/100 |
| **Learned** proposal crop top-1 / top-3 | 100/100 / 100/100 |

These in-sample numbers are **not generalization results**. Their near-perfect values are a warning about training fit/overfitting, not evidence that species or boundaries will be recognized on a different camera. There is no proof that crop ranking improves on full-frame ranking. A detector with only positive images and cell-level negatives can propose a box on empty scenes. No scores are calibrated; all automated decisions remain abstentions.

The localizer uses 49 spatial features per image, 7 × 7 grid. Standardized logistic regression selects a cell, and ridge regression estimates its relative center and log box dimensions. The center offset is clipped to its cell and log dimensions are clipped to [-16, 0] for bounded geometry. Input image width/height determine the final crop. The independently fitted numeric weights are [localizer](SPECIES_ENGINE_LOCALIZATION_LOCALIZER.json), [full frame](SPECIES_ENGINE_LOCALIZATION_FULL_HEAD.json) and [crop](SPECIES_ENGINE_LOCALIZATION_CROP_HEAD.json). SHA-256, per-class support, timing and parity are in [metrics](SPECIES_ENGINE_LOCALIZATION_METRICS.json). Repeated fit produced byte-identical artifacts; maximum serialization score error ≤ 4.45e-16. CPU extraction and fitting including in-sample diagnostics took 12.52 s in the recorded cloud environment (not a benchmark on the user's PC).

## Try a local photo

After fetching the pinned public upstream backbone as described in [the Portuguese guide](../docs/SPECIES_ENGINE.pt-BR.md), run:

```bash
python -m finder_audit.species_localization --localizer experiments/SPECIES_ENGINE_LOCALIZATION_LOCALIZER.json --crop-head experiments/SPECIES_ENGINE_LOCALIZATION_CROP_HEAD.json --backbone runs/species-model/mobilenet_v3_small-047dcff4.pth --image /path/to/photo.jpg
```

The returned JSON contains a normalized proposal box and a candidate list, not an accepted species name. No remote service or automatic download is used after setup. The original full-frame and presence research commands are unchanged.

Next: fixed unseen-camera and external-collection challenges, comparing precisely these paired heads on identical support, no retraining on held-out data, with independent annotated boxes when available. Do not remove the abstention guard.
