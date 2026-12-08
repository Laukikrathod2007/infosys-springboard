"""
Evaluate a trained Attention U-Net checkpoint on the ARCADE `syntax` split.

Writes a JSON report with Dice, IoU, precision, recall and the data/checkpoint provenance,
so any accuracy figure quoted for the project can be traced to a reproducible run.

Usage:
    python -m scripts.evaluate_arcade --zip arcade.zip --split test
    python -m scripts.evaluate_arcade --data-dir path/to/arcade/syntax --split val
"""

import argparse
import hashlib
import json
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
from scipy import ndimage

from ai_engine.models.attention_unet import AttentionUNet
from ai_engine.preprocessing.arcade_preprocess import prepare_model_input
from scripts.train_arcade_unet import ArcadeCocoSegmentationDataset


def surface_distances(pred: np.ndarray, gt: np.ndarray):
    """
    Symmetric boundary distances in pixels (256-space). Returns (hausdorff, hd95, average surface distance),
    or None when either mask is empty.
    """
    if not pred.any() or not gt.any():
        return None
    pred_edge = pred & ~ndimage.binary_erosion(pred)
    gt_edge = gt & ~ndimage.binary_erosion(gt)
    to_gt = ndimage.distance_transform_edt(~gt_edge)[pred_edge]
    to_pred = ndimage.distance_transform_edt(~pred_edge)[gt_edge]
    both = np.concatenate([to_gt, to_pred])
    return float(both.max()), float(np.percentile(both, 95)), float(both.mean())


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate checkpoint on ARCADE syntax split.")
    parser.add_argument("--zip", type=Path, default=None, help="Path to arcade.zip")
    parser.add_argument("--data-dir", type=Path, default=None, help="Extracted arcade/syntax directory")
    parser.add_argument("--split", default="test", choices=["train", "val", "test"])
    parser.add_argument("--weights", type=Path, default=Path("ai_engine/weights/attention_unet_arcade.pth"))
    parser.add_argument("--model", choices=["attention", "plain"], default="attention")
    parser.add_argument("--threshold", type=float, default=0.45)
    parser.add_argument("--tta", action="store_true", help="Flip test-time augmentation (3 passes)")
    parser.add_argument("--image-size", type=int, default=256)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--output", type=Path, default=Path("ai_engine/weights/evaluation_report.json"))
    args = parser.parse_args()

    tmp = None
    if args.data_dir is None:
        if args.zip is None:
            parser.error("Provide --zip or --data-dir")
        tmp = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(args.zip) as archive:
            members = [m for m in archive.namelist() if m.startswith(f"arcade/syntax/{args.split}/")]
            archive.extractall(tmp.name, members)
        data_dir = Path(tmp.name) / "arcade" / "syntax"
    else:
        data_dir = args.data_dir

    images_dir = data_dir / args.split / "images"
    ann_file = data_dir / args.split / "annotations" / f"{args.split}.json"
    dataset = ArcadeCocoSegmentationDataset(images_dir, ann_file, image_size=args.image_size, augment=False)
    count = len(dataset) if args.limit is None else min(args.limit, len(dataset))

    model = AttentionUNet(in_channels=1, out_channels=1, attention=args.model == "attention")
    model.load_state_dict(torch.load(args.weights, map_location="cpu", weights_only=True))
    model.eval()

    per_image = []
    with torch.inference_mode():
        for idx in range(count):
            image, mask = dataset[idx]
            raw = (image.squeeze().numpy() * 255.0).astype(np.uint8)
            tensor, _ = prepare_model_input(raw, image_size=args.image_size)
            x = torch.from_numpy(tensor)[None, None]
            if args.tta:  # average over identity + horizontal + vertical flips
                prob = (torch.sigmoid(model(x)) + torch.sigmoid(model(x.flip(-1))).flip(-1)
                        + torch.sigmoid(model(x.flip(-2))).flip(-2)).squeeze().numpy() / 3.0
            else:
                prob = torch.sigmoid(model(x)).squeeze().numpy()
            pred = prob > args.threshold
            gt = mask.squeeze().numpy() > 0.5
            inter = float(np.logical_and(pred, gt).sum())
            p_sum, g_sum = float(pred.sum()), float(gt.sum())
            union = float(np.logical_or(pred, gt).sum())
            if g_sum == 0 and p_sum == 0:
                continue  # empty image, empty prediction: no information
            tn = float(np.logical_and(~pred, ~gt).sum())
            row = {
                "dice": (2 * inter + 1e-7) / (p_sum + g_sum + 1e-7),
                "iou": (inter + 1e-7) / (union + 1e-7),
                "precision": (inter + 1e-7) / (p_sum + 1e-7),
                "recall": (inter + 1e-7) / (g_sum + 1e-7),
                "specificity": tn / (tn + (p_sum - inter) + 1e-7),
                "pixel_accuracy": (inter + tn) / pred.size,
            }
            distances = surface_distances(pred, gt)
            if distances is not None:
                row["hausdorff_px"], row["hd95_px"], row["assd_px"] = distances
            per_image.append(row)

    def stat(key: str) -> dict:
        values = np.array([row[key] for row in per_image if key in row])
        return {"mean": round(float(values.mean()), 4), "std": round(float(values.std()), 4),
                "median": round(float(np.median(values)), 4)}

    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": "ARCADE (MICCAI 2023) syntax task",
        "split": args.split,
        "images_evaluated": len(per_image),
        "image_size": args.image_size,
        "threshold": args.threshold,
        "tta": args.tta,
        "model": args.model,
        "checkpoint": str(args.weights),
        "checkpoint_sha256": sha256_of(args.weights),
        "metrics": {key: stat(key) for key in ("dice", "iou", "precision", "recall", "specificity", "pixel_accuracy",
                                               "hausdorff_px", "hd95_px", "assd_px")},
        "distance_units": "pixels at 256x256 model resolution (512x512 source: multiply by 2); ARCADE has no mm spacing",
        "caveat": "2D vessel-segmentation overlap on X-ray angiography. Not a clinical stenosis-grading validation.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if tmp is not None:
        tmp.cleanup()


if __name__ == "__main__":
    main()
