"""
Colab-Optimized Training Script for Attention U-Net on the ARCADE Dataset (Zenodo, MICCAI 2023).

Supports COCO-format vessel segmentation annotations from ARCADE (`syntax/` task):
- Converts COCO polygon annotations into binary vessel lumen masks on the fly
- Uses Dice + BCEWithLogitsLoss (handles <5% vessel pixel class imbalance)
- Uses AMP mixed precision on CUDA (Google Colab T4 GPU) and CosineAnnealingLR
- Evaluates validation Dice & IoU each epoch and saves the best checkpoint (.pth)

Example (Google Colab):
    python scripts/train_arcade_unet.py --data-dir /content/arcade/syntax --epochs 25 --batch-size 16
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

from ai_engine.models.attention_unet import AttentionUNet


class ArcadeCocoSegmentationDataset(Dataset):
    """Loads ARCADE PNG images and rasterizes COCO polygon annotations into binary masks."""

    def __init__(self, images_dir: Path, coco_json_path: Path, image_size: int = 256, augment: bool = False):
        self.images_dir = images_dir
        self.image_size = image_size
        self.augment = augment

        with open(coco_json_path, "r", encoding="utf-8") as f:
            coco = json.load(f)

        self.images: List[Dict] = coco.get("images", [])
        self.anns_by_image: Dict[int, List[Dict]] = {}
        for ann in coco.get("annotations", []):
            self.anns_by_image.setdefault(ann["image_id"], []).append(ann)

    def __len__(self) -> int:
        return len(self.images)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        info = self.images[idx]
        img_path = self.images_dir / info["file_name"]
        img = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise FileNotFoundError(f"Could not read image: {img_path}")

        h, w = img.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)
        for ann in self.anns_by_image.get(info["id"], []):
            for seg in ann.get("segmentation", []):
                if isinstance(seg, list) and len(seg) >= 6:
                    pts = np.array(seg, dtype=np.int32).reshape(-1, 2)
                    cv2.fillPoly(mask, [pts], 1)

        img = cv2.resize(img, (self.image_size, self.image_size), interpolation=cv2.INTER_AREA)
        mask = cv2.resize(mask, (self.image_size, self.image_size), interpolation=cv2.INTER_NEAREST)

        if self.augment:
            if np.random.rand() < 0.5:
                img = np.fliplr(img).copy()
                mask = np.fliplr(mask).copy()
            if np.random.rand() < 0.5:
                img = np.flipud(img).copy()
                mask = np.flipud(mask).copy()

        img_f = (img.astype(np.float32) / 255.0)[None, ...]
        mask_f = mask.astype(np.float32)[None, ...]
        return torch.from_numpy(img_f), torch.from_numpy(mask_f)


class DiceBCELoss(nn.Module):
    """Combined Soft Dice + BCEWithLogits loss for imbalanced vascular masks."""

    def __init__(self, bce_weight: float = 0.5):
        super().__init__()
        self.bce = nn.BCEWithLogitsLoss()
        self.bce_weight = bce_weight

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        bce_loss = self.bce(logits, targets)
        probs = torch.sigmoid(logits)
        smooth = 1e-5
        inter = (probs * targets).sum(dim=(2, 3))
        union = probs.sum(dim=(2, 3)) + targets.sum(dim=(2, 3))
        dice_loss = 1.0 - ((2.0 * inter + smooth) / (union + smooth)).mean()
        return self.bce_weight * bce_loss + (1.0 - self.bce_weight) * dice_loss


def resolve_split_paths(data_dir: Path, split: str) -> Tuple[Path, Path]:
    """Resolves standard ARCADE folder layouts (images/ + annotations/instances_<split>.json)."""
    candidates = [
        (data_dir / split / "images", data_dir / split / "annotations" / f"{split}.json"),
        (data_dir / "images" / split, data_dir / "annotations" / f"instances_{split}.json"),
        (data_dir / split, data_dir / f"{split}.json"),
    ]
    for img_dir, ann_file in candidates:
        if img_dir.exists() and ann_file.exists():
            return img_dir, ann_file
    raise FileNotFoundError(
        f"Could not locate {split} images and COCO JSON under {data_dir}. "
        "Expected <split>/images + <split>/annotations/<split>.json or images/<split> + annotations/instances_<split>.json."
    )


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> Tuple[float, float]:
    model.eval()
    dice_scores, iou_scores = [], []
    with torch.inference_mode():
        for imgs, masks in loader:
            imgs, masks = imgs.to(device), masks.to(device)
            preds = (torch.sigmoid(model(imgs)) > 0.45).float()
            inter = (preds * masks).sum(dim=(2, 3))
            union = (preds + masks).clamp(max=1.0).sum(dim=(2, 3))
            denom = preds.sum(dim=(2, 3)) + masks.sum(dim=(2, 3))
            dice = ((2.0 * inter + 1e-5) / (denom + 1e-5)).mean().item()
            iou = ((inter + 1e-5) / (union + 1e-5)).mean().item()
            dice_scores.append(dice)
            iou_scores.append(iou)
    return float(np.mean(dice_scores)), float(np.mean(iou_scores))


def main():
    parser = argparse.ArgumentParser(description="Train Attention U-Net on ARCADE coronary dataset.")
    parser.add_argument("--data-dir", type=Path, required=True, help="Path to ARCADE syntax directory")
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--image-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--model", choices=["attention", "plain"], default="attention",
                        help="'plain' = same U-Net without attention gates (ablation baseline)")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("ai_engine/weights/attention_unet_arcade.pth"),
        help="Output checkpoint path",
    )
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training AttentionUNet on device: {device}")

    train_img_dir, train_json = resolve_split_paths(args.data_dir, "train")
    val_img_dir, val_json = resolve_split_paths(args.data_dir, "val")

    train_ds = ArcadeCocoSegmentationDataset(train_img_dir, train_json, image_size=args.image_size, augment=True)
    val_ds = ArcadeCocoSegmentationDataset(val_img_dir, val_json, image_size=args.image_size, augment=False)

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=2, pin_memory=torch.cuda.is_available())
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=2, pin_memory=torch.cuda.is_available())

    model = AttentionUNet(in_channels=1, out_channels=1, attention=args.model == "attention").to(device)
    criterion = DiceBCELoss(bce_weight=0.4)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=torch.cuda.is_available())

    best_dice = -1.0
    args.output.parent.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, args.epochs + 1):
        model.train()
        total_loss = 0.0
        for imgs, masks in train_loader:
            imgs, masks = imgs.to(device), masks.to(device)
            optimizer.zero_grad()
            with torch.amp.autocast("cuda", enabled=torch.cuda.is_available()):
                logits = model(imgs)
                loss = criterion(logits, masks)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            total_loss += loss.item()

        scheduler.step()
        val_dice, val_iou = evaluate(model, val_loader, device)
        avg_loss = total_loss / max(1, len(train_loader))
        print(f"Epoch {epoch:02d}/{args.epochs} | Loss: {avg_loss:.4f} | Val Dice: {val_dice:.4f} | Val IoU: {val_iou:.4f}")

        if val_dice > best_dice:
            best_dice = val_dice
            torch.save(model.state_dict(), args.output)
            print(f"  -> Saved new best checkpoint ({best_dice:.4f}) to {args.output}")


if __name__ == "__main__":
    main()
