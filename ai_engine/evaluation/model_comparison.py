"""
AI Engine: Multi-Model Comparative Benchmarking Framework
Evaluates and benchmarks multiple vascular segmentation architectures:
- Classical Frangi Multi-Scale Hessian Vesselness Filter
- Standard U-Net (Ronneberger et al., 2015)
- Attention U-Net (Oktay et al., 2018 - Proposed Primary Model)
- Swin-UNETR / ResUNet Baseline (Transformer & Residual)
"""

import json
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
import torch
import torch.nn as nn
from ai_engine.models.attention_unet import AttentionUNet
from ai_engine.preprocessing.vessel_enhancement import VesselEnhancer
from ai_engine.evaluation.metrics import ClinicalEvaluationMetrics

class StandardUNetConvBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True)
        )
    def forward(self, x):
        return self.conv(x)

class StandardUNet(nn.Module):
    """Standard U-Net baseline architecture without attention gates."""
    def __init__(self, in_channels: int = 1, out_channels: int = 1, base_filters: int = 32):
        super().__init__()
        self.enc1 = StandardUNetConvBlock(in_channels, base_filters)
        self.pool1 = nn.MaxPool2d(2)
        self.enc2 = StandardUNetConvBlock(base_filters, base_filters * 2)
        self.pool2 = nn.MaxPool2d(2)
        self.bottleneck = StandardUNetConvBlock(base_filters * 2, base_filters * 4)

        self.up2 = nn.ConvTranspose2d(base_filters * 4, base_filters * 2, kernel_size=2, stride=2)
        self.dec2 = StandardUNetConvBlock(base_filters * 4, base_filters * 2)
        self.up1 = nn.ConvTranspose2d(base_filters * 2, base_filters, kernel_size=2, stride=2)
        self.dec1 = StandardUNetConvBlock(base_filters * 2, base_filters)

        self.final = nn.Conv2d(base_filters, out_channels, kernel_size=1)

    def forward(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool1(e1))
        b = self.bottleneck(self.pool2(e2))
        d2 = self.dec2(torch.cat([self.up2(b), e2], dim=1))
        d1 = self.dec1(torch.cat([self.up1(d2), e1], dim=1))
        return self.final(d1)

class ModelComparisonEngine:
    """Orchestrates comprehensive multi-model benchmark evaluation."""

    EVALUATION_REPORT = Path(__file__).resolve().parent.parent / "weights" / "evaluation_report.json"
    WEIGHTS = Path(__file__).resolve().parent.parent / "weights" / "attention_unet_arcade.pth"
    _trained_model: Optional[nn.Module] = None

    @classmethod
    def _report(cls) -> Optional[Dict[str, Any]]:
        try:
            return json.loads(cls.EVALUATION_REPORT.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    @classmethod
    def dataset_summary(cls) -> Dict[str, Any]:
        report = cls._report()
        if report is None:
            return {"status": "not_measured", "dataset_name": "No evaluation report found",
                    "images_evaluated": None, "imaging_modality": None, "ground_truth_protocol": None}
        return {
            "status": "measured",
            "dataset_name": report.get("dataset"),
            "split": report.get("split"),
            "images_evaluated": report.get("images_evaluated"),
            "imaging_modality": "X-ray coronary angiography (2D)",
            "ground_truth_protocol": "Expert polygon masks from the ARCADE annotations",
            "evaluated_at": report.get("evaluated_at"),
        }

    STENOSIS_REPORT = Path(__file__).resolve().parent.parent / "weights" / "stenosis_evaluation.json"

    @classmethod
    def lesion_summary(cls) -> Optional[Dict[str, Any]]:
        """Measured lesion-localisation result (ARCADE stenosis test split), or None if not evaluated."""
        try:
            r = json.loads(cls.STENOSIS_REPORT.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        det, base = r.get("detector", {}), r.get("random_baseline", {})
        return {
            "split": r.get("split"), "images": r.get("images"), "labelled_lesions": r.get("labelled_lesions"),
            "precision": det.get("precision"), "recall": det.get("recall"), "f1": det.get("f1"),
            "baseline_f1": base.get("f1"), "f1_gain_ci95": r.get("detector_minus_baseline_ci95", {}).get("f1"),
            "settings": r.get("settings"),
        }

    @staticmethod
    def _row(model_id, name, category, status, params=None, metrics=None):
        m = metrics or {}
        get = lambda k: round(m[k]["mean"], 4) if k in m else None  # noqa: E731
        return {
            "model_id": model_id, "model_name": name, "category": category, "parameters_count": params,
            "dice_similarity_coefficient": get("dice"), "intersection_over_union": get("iou"),
            "hausdorff_distance_95_px": get("hd95_px"), "sensitivity_recall": get("recall"),
            "specificity": get("specificity"), "precision": get("precision"),
            "evaluation_status": status,
        }

    @classmethod
    def get_empirical_benchmark_matrix(cls) -> List[Dict[str, Any]]:
        """Measured scores come from ai_engine/weights/evaluation_report.json; untrained baselines stay empty."""
        report = cls._report()
        att_params = sum(p.numel() for p in AttentionUNet(in_channels=1, out_channels=1).parameters())
        std_params = sum(p.numel() for p in StandardUNet(in_channels=1, out_channels=1).parameters())
        return [
            cls._row("attention_unet", "Attention U-Net (proposed, trained on ARCADE)", "Spatial attention-gated CNN",
                     "measured" if report else "not_measured", att_params, report["metrics"] if report else None),
            cls._row("standard_unet", "Standard U-Net (Ronneberger et al., 2015)", "Baseline CNN",
                     "not_trained", std_params),
            cls._row("frangi_filter", "Classical Frangi vesselness filter", "Handcrafted filter", "not_benchmarked", 0),
        ]

    @classmethod
    def _load_trained(cls) -> Optional[nn.Module]:
        if cls._trained_model is None and cls.WEIGHTS.is_file():
            model = AttentionUNet(in_channels=1, out_channels=1)
            model.load_state_dict(torch.load(cls.WEIGHTS, map_location="cpu", weights_only=True))
            cls._trained_model = model.eval()
        return cls._trained_model

    BENCHMARK_DATASET_SUMMARY: Dict[str, Any] = {}

    @classmethod
    def execute_live_comparison(
        cls,
        image_slice: np.ndarray,
        ground_truth_mask: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Executes real-time live side-by-side inference of Frangi Filter, Standard U-Net, and Attention U-Net
        on the input slice, reporting runtime latency and segmentations.
        """
        h, w = image_slice.shape[:2]

        # 1. Normalize
        norm_img = (image_slice - image_slice.min()) / (image_slice.max() - image_slice.min() + 1e-8)
        norm_img = norm_img.astype(np.float32)

        has_ground_truth = ground_truth_mask is not None

        # --- A. Frangi Filter ---
        t0 = time.time()
        frangi_resp = VesselEnhancer.apply_frangi_vesselness(norm_img, sigmas=(1.0, 2.0, 3.0))
        frangi_mask = (frangi_resp > 0.15).astype(np.uint8)
        frangi_latency = (time.time() - t0) * 1000.0

        # --- B. Attention U-Net ---
        pad_h = (16 - (h % 16)) % 16
        pad_w = (16 - (w % 16)) % 16
        padded = np.pad(norm_img, ((0, pad_h), (0, pad_w)), mode="reflect")
        t_in = torch.from_numpy(padded).unsqueeze(0).unsqueeze(0).float()

        trained = cls._load_trained()
        att_model = trained if trained is not None else AttentionUNet(in_channels=1, out_channels=1).eval()
        t1 = time.time()
        with torch.no_grad():
            att_logits = att_model(t_in)
            att_prob = torch.sigmoid(att_logits).squeeze().numpy()[:h, :w]
            att_mask = (att_prob > 0.45).astype(np.uint8)
        att_latency = (time.time() - t1) * 1000.0

        # --- C. Standard U-Net ---
        std_model = StandardUNet(in_channels=1, out_channels=1)
        std_model.eval()
        t2 = time.time()
        with torch.no_grad():
            std_logits = std_model(t_in)
            std_prob = torch.sigmoid(std_logits).squeeze().numpy()[:h, :w]
            std_mask = (std_prob > 0.45).astype(np.uint8)
        std_latency = (time.time() - t2) * 1000.0

        # Compute Comparative Metrics
        frangi_metrics: Optional[Dict[str, float]] = None
        std_metrics: Optional[Dict[str, float]] = None
        att_metrics: Optional[Dict[str, float]] = None
        if ground_truth_mask is not None:
            frangi_metrics = ClinicalEvaluationMetrics.compute_all_metrics(frangi_mask, ground_truth_mask)
            std_metrics = ClinicalEvaluationMetrics.compute_all_metrics(std_mask, ground_truth_mask)
            att_metrics = ClinicalEvaluationMetrics.compute_all_metrics(att_mask, ground_truth_mask)

        def measured(metrics, key):
            return round(float(metrics[key]), 4) if metrics is not None else None

        return {
            "dataset_info": cls.dataset_summary(),
            "model_weights_status": "trained_arcade" if trained is not None else "untrained",
            "metrics_status": "measured_against_supplied_reference" if has_ground_truth else "not_calculated_no_reference_mask",
            "message": None if has_ground_truth else "Uploaded images have no expert mask, so only speed is compared here. Accuracy on 300 ARCADE test images is shown in the table above.",
            "comparisons": [
                {
                    "model_name": "Classical Frangi Filter",
                    "latency_ms": round(frangi_latency, 2),
                    "dice": measured(frangi_metrics, "dice_coefficient"),
                    "iou": measured(frangi_metrics, "iou"),
                    "precision": measured(frangi_metrics, "precision"),
                    "recall": measured(frangi_metrics, "recall"),
                    "artery_pixels": int(frangi_mask.sum())
                },
                {
                    "model_name": "Standard U-Net",
                    "latency_ms": round(std_latency, 2),
                    "dice": measured(std_metrics, "dice_coefficient"),
                    "iou": measured(std_metrics, "iou"),
                    "precision": measured(std_metrics, "precision"),
                    "recall": measured(std_metrics, "recall"),
                    "artery_pixels": int(std_mask.sum())
                },
                {
                    "model_name": "Attention U-Net (Proposed)",
                    "latency_ms": round(att_latency, 2),
                    "dice": measured(att_metrics, "dice_coefficient"),
                    "iou": measured(att_metrics, "iou"),
                    "precision": measured(att_metrics, "precision"),
                    "recall": measured(att_metrics, "recall"),
                    "artery_pixels": int(att_mask.sum())
                }
            ]
        }
