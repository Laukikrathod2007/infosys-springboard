"""
AI Engine: Explainable AI (XAI) Module
Implements Grad-CAM and Grad-CAM++ for visual interpretation of arterial lesions and model predictions.
Reference: Chattopadhay et al., "Grad-CAM++: Generalized Gradient-based Visual Explanations", WACV 2018.
"""

from typing import Optional
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from backend.app.core.logger import logger

class GradCAMPlusPlus:
    """Computes Grad-CAM++ visual explanation heatmaps for medical segmentation/detection layers."""

    def __init__(self, model: nn.Module, target_layer: nn.Module):
        self.model = model
        self.target_layer = target_layer
        self.gradients: Optional[torch.Tensor] = None
        self.activations: Optional[torch.Tensor] = None
        self._register_hooks()

    def _register_hooks(self):
        def forward_hook(module, input, output):
            self.activations = output.detach()

        def backward_hook(module, grad_in, grad_out):
            self.gradients = grad_out[0].detach()

        self.target_layer.register_forward_hook(forward_hook)
        self.target_layer.register_full_backward_hook(backward_hook)

    def generate_heatmap(self, input_tensor: torch.Tensor, target_class: int = 0) -> np.ndarray:
        """
        Generates 2D normalized Grad-CAM++ saliency heatmap.
        """
        self.model.eval()
        self.model.zero_grad()

        # Forward pass
        output = self.model(input_tensor)

        # If output is single-channel segmentation logit, calculate gradients w.r.t total lesion activation
        loss = output.sum()
        loss.backward()

        if self.gradients is None or self.activations is None:
            logger.warning("Gradients or activations were not captured. Returning uniform map.")
            return np.zeros((input_tensor.shape[2], input_tensor.shape[3]), dtype=np.float32)

        # Grad-CAM++ formula: alpha weights computed from 2nd and 3rd order gradients
        grads = self.gradients
        acts = self.activations
        self.gradients = None
        self.activations = None

        # Compute higher-order gradients
        grads_power_2 = grads ** 2
        grads_power_3 = grads ** 3
        sum_acts = torch.sum(acts, dim=(2, 3), keepdim=True)
        eps = 1e-7

        aij = grads_power_2 / (2 * grads_power_2 + sum_acts * grads_power_3 + eps)
        weights = torch.sum(aij * F.relu(grads), dim=(2, 3), keepdim=True)

        cam = torch.sum(weights * acts, dim=1, keepdim=True)
        cam = F.relu(cam)
        cam = F.interpolate(cam, size=(input_tensor.shape[2], input_tensor.shape[3]), mode="bilinear", align_corners=False)

        cam_np = cam.squeeze().cpu().numpy()
        cam_min, cam_max = cam_np.min(), cam_np.max()
        if cam_max > cam_min:
            cam_normalized = (cam_np - cam_min) / (cam_max - cam_min)
        else:
            cam_normalized = np.zeros_like(cam_np)

        return cam_normalized.astype(np.float32)

    @staticmethod
    def overlay_heatmap_on_image(image: np.ndarray, heatmap: np.ndarray, alpha: float = 0.4) -> np.ndarray:
        """
        Blends colormapped heatmap over normalized grayscale medical image.
        Returns RGB image in [0, 255] range as uint8.
        """
        import matplotlib
        colormap = matplotlib.colormaps["jet"]
        heatmap_colored = colormap(heatmap)[:, :, :3] # Take RGB

        # Ensure image is 3-channel grayscale
        if len(image.shape) == 2:
            img_rgb = np.stack([image]*3, axis=-1)
        else:
            img_rgb = image

        blended = (1.0 - alpha) * img_rgb + alpha * heatmap_colored
        blended = np.clip(blended * 255.0, 0, 255).astype(np.uint8)
        return blended
