"""
Reproducible Baseline Training Script for Attention U-Net Coronary Segmentation.
Generates synthetic vessel + stenosis phantoms and saves a baseline checkpoint to
ai_engine/weights/attention_unet_baseline.pth for local non-clinical demonstration.
"""

from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

from ai_engine.models.attention_unet import AttentionUNet


class SyntheticVesselDataset(Dataset):
    """Generates paired 128x128 coronary vessel projections and binary lumen masks."""

    def __init__(self, num_samples: int = 64, size: int = 128, seed: int = 42):
        self.num_samples = num_samples
        self.size = size
        self.rng = np.random.default_rng(seed)

    def __len__(self) -> int:
        return self.num_samples

    def __getitem__(self, idx: int):
        s = self.size
        yy, xx = np.mgrid[0:s, 0:s]
        center_x = s * 0.5 + self.rng.uniform(-12, 12) * np.sin(yy / 22.0 + idx)
        base_r = self.rng.uniform(4.5, 7.5)
        stenosis_y = self.rng.uniform(s * 0.3, s * 0.7)
        stenosis_depth = self.rng.uniform(0.3, 0.75)

        radius = base_r * (1.0 - stenosis_depth * np.exp(-((yy - stenosis_y) ** 2) / 55.0))
        mask = (np.abs(xx - center_x) <= radius).astype(np.float32)

        noise = self.rng.normal(0.0, 0.12, size=(s, s)).astype(np.float32)
        image = np.clip(0.18 + 0.65 * mask + noise, 0.0, 1.0)
        return torch.from_numpy(image).unsqueeze(0), torch.from_numpy(mask).unsqueeze(0)


def train_baseline(epochs: int = 3, batch_size: int = 8) -> Path:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dataset = SyntheticVesselDataset(num_samples=32, size=128)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    model = AttentionUNet(in_channels=1, out_channels=1).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    criterion = nn.BCEWithLogitsLoss()

    model.train()
    for epoch in range(1, epochs + 1):
        running_loss = 0.0
        for imgs, masks in loader:
            imgs, masks = imgs.to(device), masks.to(device)
            optimizer.zero_grad()
            logits = model(imgs)
            loss = criterion(logits, masks)
            loss.backward()
            optimizer.step()
            running_loss += loss.item()
        print(f"Epoch {epoch}/{epochs} - BCE Loss: {running_loss / len(loader):.4f}")

    out_path = Path(__file__).resolve().parent.parent / "ai_engine" / "weights" / "attention_unet_baseline.pth"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), out_path)
    print(f"Saved baseline checkpoint: {out_path}")
    return out_path


if __name__ == "__main__":
    train_baseline()
