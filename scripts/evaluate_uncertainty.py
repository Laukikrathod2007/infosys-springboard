"""
Does the flip-disagreement uncertainty map point at real segmentation errors?

For every image: run the model on the original, horizontally and vertically flipped input, take the
per-pixel standard deviation (the same uncertainty the app shows), and compare it with where the
single-pass mask is wrong against the expert mask.

Reports, over all pixels of the split:
  * error rate of pixels flagged uncertain (std > 0.1, the app's threshold) vs. not flagged
  * AUROC of the std as a score for "this pixel is wrong"
  * the share of all errors that fall inside flagged pixels
and per image, the Spearman correlation between mean vessel uncertainty and Dice.

    python -m scripts.evaluate_uncertainty --zip arcade.zip --split val
"""

import argparse
import json
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
from scipy.stats import spearmanr

from ai_engine.models.attention_unet import AttentionUNet
from ai_engine.preprocessing.arcade_preprocess import prepare_model_input
from scripts.train_arcade_unet import ArcadeCocoSegmentationDataset

THRESHOLD = 0.45
UNCERTAIN_STD = 0.1
BINS = 200


def auroc_from_hist(pos: np.ndarray, neg: np.ndarray) -> float:
    """AUROC from histograms of a score for positives and negatives (ties count half)."""
    p, n = pos.sum(), neg.sum()
    if p == 0 or n == 0:
        return float("nan")
    neg_below = np.cumsum(neg) - neg  # negatives in strictly lower bins
    return float(((pos * (neg_below + 0.5 * neg)).sum()) / (p * n))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--zip", type=Path, default=Path("arcade.zip"))
    ap.add_argument("--split", default="val", choices=["train", "val", "test"])
    ap.add_argument("--weights", type=Path, default=Path("ai_engine/weights/attention_unet_arcade.pth"))
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--output", type=Path, default=Path("ai_engine/weights/uncertainty_evaluation.json"))
    args = ap.parse_args()

    tmp = tempfile.TemporaryDirectory()
    with zipfile.ZipFile(args.zip) as archive:
        archive.extractall(tmp.name, [m for m in archive.namelist() if m.startswith(f"arcade/syntax/{args.split}/")])
    root = Path(tmp.name) / "arcade" / "syntax" / args.split
    ds = ArcadeCocoSegmentationDataset(root / "images", root / "annotations" / f"{args.split}.json", augment=False)
    count = len(ds) if args.limit is None else min(args.limit, len(ds))

    model = AttentionUNet(in_channels=1, out_channels=1)
    model.load_state_dict(torch.load(args.weights, map_location="cpu", weights_only=True))
    model.eval()

    edges = np.linspace(0, 0.5, BINS + 1)
    err_hist, ok_hist = np.zeros(BINS), np.zeros(BINS)
    flagged_err = flagged_n = unflagged_err = unflagged_n = 0
    per_image = []
    with torch.inference_mode():
        for i in range(count):
            image, mask = ds[i]
            raw = (image.squeeze().numpy() * 255).astype(np.uint8)
            x = torch.from_numpy(prepare_model_input(raw, 256)[0])[None, None]
            stack = torch.stack([torch.sigmoid(model(x)), torch.sigmoid(model(x.flip(-1))).flip(-1),
                                 torch.sigmoid(model(x.flip(-2))).flip(-2)]).squeeze().numpy()
            std, pred = stack.std(axis=0), stack[0] > THRESHOLD
            gt = mask.squeeze().numpy() > 0.5
            wrong = pred != gt
            flag = std > UNCERTAIN_STD
            flagged_err += int((wrong & flag).sum()); flagged_n += int(flag.sum())
            unflagged_err += int((wrong & ~flag).sum()); unflagged_n += int((~flag).sum())
            b = np.clip(np.digitize(std, edges) - 1, 0, BINS - 1)
            err_hist += np.bincount(b[wrong], minlength=BINS)
            ok_hist += np.bincount(b[~wrong], minlength=BINS)
            if gt.any() or pred.any():
                inter = float((pred & gt).sum())
                dice = 2 * inter / (pred.sum() + gt.sum() + 1e-7)
                vessel = pred | gt
                per_image.append((float(std[vessel].mean()) if vessel.any() else 0.0, float(dice)))
    tmp.cleanup()

    total_err = flagged_err + unflagged_err
    rho, p = spearmanr([u for u, _ in per_image], [d for _, d in per_image])
    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": "ARCADE (MICCAI 2023) syntax task",
        "split": args.split,
        "images": count,
        "uncertainty": "std of sigmoid outputs over identity, horizontal flip and vertical flip",
        "flag_threshold_std": UNCERTAIN_STD,
        "pixel_level": {
            "error_rate_flagged": round(flagged_err / max(1, flagged_n), 4),
            "error_rate_unflagged": round(unflagged_err / max(1, unflagged_n), 4),
            "flagged_share_of_pixels": round(flagged_n / max(1, flagged_n + unflagged_n), 4),
            "errors_inside_flagged": round(flagged_err / max(1, total_err), 4),
            "auroc_std_predicts_error": round(auroc_from_hist(err_hist, ok_hist), 4),
        },
        "image_level": {
            "spearman_mean_vessel_uncertainty_vs_dice": round(float(rho), 4),
            "p_value": float(p),
            "images_used": len(per_image),
        },
        "caveat": "Measures whether the signal tracks errors on held-out ARCADE images. It is not a calibrated probability.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
