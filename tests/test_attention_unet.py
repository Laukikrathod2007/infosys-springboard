"""
Tests: Attention U-Net Tensor Dimensions and Forward Pass Verification
"""

import torch
from ai_engine.models.attention_unet import AttentionUNet

def test_attention_unet_forward_pass():
    """Verifies Attention U-Net handles 2D medical inputs and produces aligned output masks."""
    model = AttentionUNet(in_channels=1, out_channels=1, features=[16, 32, 64, 128])
    model.eval()

    # Create dummy batch of shape (Batch=2, Channels=1, Height=128, Width=128)
    dummy_input = torch.randn(2, 1, 128, 128)

    with torch.no_grad():
        output = model(dummy_input)

    assert output.shape == (2, 1, 128, 128), f"Expected shape (2, 1, 128, 128) but got {output.shape}"
