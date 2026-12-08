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


def test_gradcam_plusplus_heatmap_and_overlay():
    """Verifies GradCAMPlusPlus produces a normalized 2D heatmap and RGB uint8 overlay."""
    import numpy as np
    from ai_engine.explainability.grad_cam import GradCAMPlusPlus

    model = AttentionUNet(in_channels=1, out_channels=1, features=[16, 32, 64, 128])
    xai = GradCAMPlusPlus(model, target_layer=model.decoder1.conv[3])
    tensor = torch.randn(1, 1, 64, 64, requires_grad=True)

    heatmap = xai.generate_heatmap(tensor)
    assert heatmap.shape == (64, 64)
    assert heatmap.dtype == np.float32
    assert 0.0 <= float(heatmap.min()) <= float(heatmap.max()) <= 1.0

    base = np.full((64, 64), 0.5, dtype=np.float32)
    overlay = xai.overlay_heatmap_on_image(base, heatmap)
    assert overlay.shape == (64, 64, 3)
    assert overlay.dtype == np.uint8
