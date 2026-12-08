"""
AI Engine: Attention U-Net Architecture for Vascular Segmentation
Reference: Oktay et al., "Attention U-Net: Learning Where to Look for the Pancreas", MIDL 2018.
Specifically designed to focus gradients on thin arterial boundaries while suppressing background tissues.
"""

from typing import List, Optional
import torch
import torch.nn as nn
import torch.nn.functional as F

class ConvBlock(nn.Module):
    """Two consecutive Convolution -> BatchNorm -> ReLU layers."""
    def __init__(self, in_channels: int, out_channels: int):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.conv(x)

class AttentionGate(nn.Module):
    """
    Additive Attention Gate (AG) mechanism.
    Filters skip connection features (x) using gating signals (g) from coarser decoder layers.
    """
    def __init__(self, in_channels_x: int, in_channels_g: int, inter_channels: int):
        super().__init__()
        self.W_g = nn.Sequential(
            nn.Conv2d(in_channels_g, inter_channels, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(inter_channels)
        )
        self.W_x = nn.Sequential(
            nn.Conv2d(in_channels_x, inter_channels, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(inter_channels)
        )
        self.psi = nn.Sequential(
            nn.Conv2d(inter_channels, 1, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(1),
            nn.Sigmoid()
        )
        self.relu = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor, g: torch.Tensor) -> torch.Tensor:
        # Align spatial dimensions if needed
        g_resampled = F.interpolate(g, size=x.shape[2:], mode="bilinear", align_corners=True)
        g1 = self.W_g(g_resampled)
        x1 = self.W_x(x)
        psi = self.relu(g1 + x1)
        alpha = self.psi(psi)
        return x * alpha

class AttentionUNet(nn.Module):
    """
    Complete Attention U-Net for Artery Segmentation.
    Supports 1-channel (CTA/XCA) input and outputs 1-channel binary segmentation logits.
    """
    def __init__(self, in_channels: int = 1, out_channels: int = 1, features: Optional[List[int]] = None, attention: bool = True):
        super().__init__()
        self.attention = attention
        if features is None:
            features = [32, 64, 128, 256]

        self.encoder1 = ConvBlock(in_channels, features[0])
        self.encoder2 = ConvBlock(features[0], features[1])
        self.encoder3 = ConvBlock(features[1], features[2])
        self.encoder4 = ConvBlock(features[2], features[3])

        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)
        self.bottleneck = ConvBlock(features[3], features[3] * 2)

        # Decoder + Attention Gates
        self.upconv4 = nn.ConvTranspose2d(features[3] * 2, features[3], kernel_size=2, stride=2)
        if attention:
            self.ag4 = AttentionGate(in_channels_x=features[3], in_channels_g=features[3] * 2, inter_channels=features[3] // 2)
        self.decoder4 = ConvBlock(features[3] * 2, features[3])

        self.upconv3 = nn.ConvTranspose2d(features[3], features[2], kernel_size=2, stride=2)
        if attention:
            self.ag3 = AttentionGate(in_channels_x=features[2], in_channels_g=features[3], inter_channels=features[2] // 2)
        self.decoder3 = ConvBlock(features[2] * 2, features[2])

        self.upconv2 = nn.ConvTranspose2d(features[2], features[1], kernel_size=2, stride=2)
        if attention:
            self.ag2 = AttentionGate(in_channels_x=features[1], in_channels_g=features[2], inter_channels=features[1] // 2)
        self.decoder2 = ConvBlock(features[1] * 2, features[1])

        self.upconv1 = nn.ConvTranspose2d(features[1], features[0], kernel_size=2, stride=2)
        if attention:
            self.ag1 = AttentionGate(in_channels_x=features[0], in_channels_g=features[1], inter_channels=features[0] // 2)
        self.decoder1 = ConvBlock(features[0] * 2, features[0])

        self.final_conv = nn.Conv2d(features[0], out_channels, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        e1 = self.encoder1(x)
        e2 = self.encoder2(self.pool(e1))
        e3 = self.encoder3(self.pool(e2))
        e4 = self.encoder4(self.pool(e3))

        b = self.bottleneck(self.pool(e4))

        d4 = self.upconv4(b)
        x4 = self.ag4(e4, b) if self.attention else e4
        d4 = self.decoder4(torch.cat([x4, d4], dim=1))

        d3 = self.upconv3(d4)
        x3 = self.ag3(e3, d4) if self.attention else e3
        d3 = self.decoder3(torch.cat([x3, d3], dim=1))

        d2 = self.upconv2(d3)
        x2 = self.ag2(e2, d3) if self.attention else e2
        d2 = self.decoder2(torch.cat([x2, d2], dim=1))

        d1 = self.upconv1(d2)
        x1 = self.ag1(e1, d2) if self.attention else e1
        d1 = self.decoder1(torch.cat([x1, d1], dim=1))

        return self.final_conv(d1)
