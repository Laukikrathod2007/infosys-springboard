# Model card: CoronaryCare AI vessel segmentation and lesion localisation

Every number here comes from a saved evaluation file. The source file is named next to each table.

## Summary

| | |
|---|---|
| Task | Binary segmentation of coronary arteries in 2D X-ray angiograms, then rule-based localisation of possible narrowings |
| Model | Attention U-Net (Oktay et al., 2018), 4 encoder levels, filters 32-64-128-256, bottleneck 512 |
| Parameters | 7,894,717 (the same network without attention gates: 7,762,465) |
| Input | 1-channel grayscale, resized to 256×256, scaled to [0, 1] |
| Output | Per-pixel vessel logit; a pixel is vessel when sigmoid > 0.45 |
| Checkpoint | `ai_engine/weights/attention_unet_arcade.pth`, SHA-256 `981ca890e6906a562a9e50c5fcec32b7fc1d1ea814932183b9b38ab7b4c1bc5f` |
| Status | Research prototype. Not clinically validated. Not a medical device. |

## Intended use

- **In scope:** research, teaching and engineering demos on de-identified 2D angiograms.
- **Out of scope:** diagnosis, triage or any decision about patient care; 3D CT angiography; video sequences; images from devices unlike ARCADE's without re-validation.

## Training data

ARCADE (MICCAI 2023), `syntax` task: 1,000 train, 200 validation and 300 test images. The source images are 512×512, and the masks are rasterised from the expert COCO polygons.

## Training setup

| Setting | Value |
|---|---|
| Epochs | 25, best validation Dice kept |
| Batch size | 16 |
| Optimiser | AdamW, lr 1e-3, weight decay 1e-4 |
| Schedule | Cosine annealing |
| Loss | 0.4 × BCE + 0.6 × soft Dice (vessels are a small fraction of the pixels) |
| Augmentation | Random horizontal and vertical flips |
| Precision | Mixed precision (AMP) on CUDA |

GPU type and wall-clock training time were not recorded. Training used one seed.

## Segmentation results

Source: `ai_engine/weights/evaluation_report.json`. ARCADE syntax **test** split, 300 images, threshold 0.45. The figures are means over images, with the median for Dice.

| Metric | Mean | Std |
|---|---|---|
| Dice | 0.734 (median 0.760) | 0.127 |
| IoU | 0.594 | 0.146 |
| Precision | 0.772 | 0.156 |
| Recall | 0.720 | 0.139 |
| Specificity | 0.992 | 0.007 |
| Pixel accuracy | 0.982 | 0.010 |
| Hausdorff (px) | 55.0 | 29.1 |
| HD95 (px) | 33.9 | 25.1 |
| Average surface distance (px) | 6.6 | 6.3 |

**Flip test-time augmentation** (`--tta`: average of identity, horizontal and vertical flip). It was chosen on the validation split, where Dice went from 0.779 to 0.784, then run once on test (`ai_engine/weights/evaluation_report_tta.json`):

| | Single pass | With TTA |
|---|---|---|
| Dice | 0.7335 | 0.7375 |
| IoU | 0.5936 | 0.5987 |
| HD95 (px) | 33.9 | 33.0 |

The gain is small. It costs about 0.35 s per case on CPU (median 0.82 s → 1.18 s for the full pipeline, 5 runs). In the app it is off by default (`INFERENCE_TTA=1` turns it on), because the lesion-localisation numbers below were measured without it.

Distances are in pixels at 256×256. ARCADE has no physical pixel spacing, so they can't be converted to millimetres. Pixel accuracy and specificity are high mainly because most pixels are background. Dice and IoU are the meaningful measures.

## Lesion localisation results

Source: `ai_engine/weights/stenosis_evaluation.json`. ARCADE stenosis **test** split, 300 images, 386 labelled lesions.

**Method (rule-based, no learned weights):** skeletonise the mask, split it into ordered segments at branch points, and estimate the radius along each segment from a distance transform. A point is flagged when its radius falls at least 25% below the local reference. The 3 points at each segment tip are skipped, and the 5 strongest candidates per image are kept. A candidate counts as a match within 6 px of a labelled lesion. All three settings were chosen on the validation split (`data/stenosis_sweep.json`) and applied once to the test split.

| | Precision | Recall | F1 |
|---|---|---|---|
| Detector | 0.203 [0.191, 0.215] | 0.777 [0.738, 0.814] | 0.321 [0.304, 0.339] |
| Random placement on the centerline (20 draws) | 0.167 | 0.639 | 0.264 |
| Gain over random, 95% CI | [0.026, 0.045] | [0.102, 0.173] | [0.042, 0.071] |

Counts: 300 true positives, 1,181 false positives, 86 false negatives.

**Takeaway:** the detector beats random placement by a margin that is small but statistically clear. Four out of five flags are false alarms. That makes it a candidate generator, not a reliable detector.

## Per-case reliability (shown in the app)

For every analysis, the app also runs the model on the horizontally and vertically flipped image and measures how much the three predictions disagree, per pixel. The result is shown as an uncertainty overlay, as the share of vessel pixels with spread > 0.1, and as a spread value for each lesion candidate. Candidates are ranked by narrowing; only the top 5, the evaluated setting, are shown by default.

The uncertainty signal has **not** been checked against errors, so a low spread does not prove a correct mask. A natural next step is to measure whether high-spread pixels are wrong more often on the test split.

## Known limitations

- One dataset, one training run, one seed. Nothing was validated on an external site or scanner.
- Every stenosis test image contains a lesion, so image-level specificity can't be measured.
- The narrowing percentage and the CAD-RADS-style label are **not validated**. ARCADE has no reference values for either.
- The detector has no probability score, so AUC can't be computed.
- Expected failure modes, not yet measured: thin or faint vessels missed, overlapping vessels merged, and the catheter segmented as vessel. A per-case error analysis would confirm or rule these out.

## Ablation: attention gates (pending)

`python scripts/train_arcade_unet.py ... --model plain` trains the same network without attention gates. Evaluate it with `python -m scripts.evaluate_arcade ... --model plain`. No result exists yet, and no claim about what the attention gates add should be made until it is measured.

## Reproduce

```
python -m scripts.evaluate_arcade --zip arcade.zip --split test
python -m scripts.sweep_stenosis --zip arcade.zip --split val
python -m scripts.evaluate_stenosis --zip arcade.zip --split test --threshold 25 --top-k 5
```
