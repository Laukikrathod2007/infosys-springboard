"""
AI Engine: Master Inference Pipeline
Connects Preprocessing -> DL Segmentation -> Vessel Centerline -> Stenosis Engine -> XAI.
"""

import base64
import os
import threading
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np
import torch

from ai_engine.explainability.grad_cam import GradCAMPlusPlus
from ai_engine.models.attention_unet import AttentionUNet
from ai_engine.preprocessing.arcade_preprocess import DEFAULT_MODEL_SIZE, prepare_model_input
from ai_engine.preprocessing.dicom_loader import DicomLoader
from ai_engine.preprocessing.vessel_enhancement import VesselEnhancer
from ai_engine.stenosis_engine.stenosis_detector import StenosisDetector
from ai_engine.vessel_analysis.centerline import VesselAnalyzer
from backend.app.core.logger import logger

SEGMENTATION_THRESHOLD = 0.45
MIN_COMPONENT_PIXELS = 30


def _png_b64(image: np.ndarray) -> str:
    ok, buffer = cv2.imencode(".png", image)
    if not ok:
        raise ValueError("Could not encode overlay image.")
    return base64.b64encode(buffer.tobytes()).decode("ascii")


def _remove_small_components(mask: np.ndarray, min_pixels: int) -> np.ndarray:
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    cleaned = np.zeros_like(mask, dtype=np.uint8)
    for label in range(1, count):
        if stats[label, cv2.CC_STAT_AREA] >= min_pixels:
            cleaned[labels == label] = 1
    return cleaned


class ArteryAnalysisPipeline:
    """End-to-End Orchestrator for Artery Segmentation and Stenosis Quantification."""

    def __init__(self, model_weights_path: Optional[str] = None, device: str = "cpu"):
        self.device = torch.device(device if torch.cuda.is_available() and device == "cuda" else "cpu")
        self.model = AttentionUNet(in_channels=1, out_channels=1).to(self.device)
        self.model.eval()
        self.weights_loaded = False
        # Grad-CAM hooks keep per-call state on the shared model, so inference is serialized.
        self._lock = threading.Lock()

        if model_weights_path and os.path.exists(model_weights_path):
            self.model.load_state_dict(torch.load(model_weights_path, map_location=self.device, weights_only=True))
            self.weights_loaded = True
            logger.info(f"Loaded trained model weights from: {model_weights_path}")
        else:
            logger.warning("No trained checkpoint loaded; inference is a demonstration only.")

        self.xai_engine = GradCAMPlusPlus(self.model, target_layer=self.model.decoder1.conv[3])

    def process_case(
        self,
        image_input: Any,
        pixel_spacing: Optional[Tuple[float, float]] = None,
        is_dicom_path: bool = False,
        include_overlays: bool = True,
    ) -> Dict[str, Any]:
        """
        Executes the complete pipeline on a single 2D slice or projection.

        pixel_spacing: physical spacing in mm of the ORIGINAL image. When None, diameters are
        reported in model-space pixels' relative units and `mm_calibrated` is False; stenosis
        percentages are ratios and are unaffected.
        """
        logger.info("Executing AI Artery Analysis Pipeline...")

        metadata: Dict[str, Any] = {}
        if is_dicom_path and isinstance(image_input, str):
            raw_pixel_array, metadata = DicomLoader.read_dicom_file(image_input)
            source = DicomLoader.apply_cardiac_angio_window(raw_pixel_array)
            dicom_spacing = metadata.get("pixel_spacing")
            if dicom_spacing and len(dicom_spacing) >= 2 and all(s > 0 for s in dicom_spacing[:2]):
                pixel_spacing = (float(dicom_spacing[0]), float(dicom_spacing[1]))
        elif isinstance(image_input, np.ndarray):
            source = image_input
        else:
            raise ValueError("Unsupported input format for artery analysis pipeline.")

        mm_calibrated = pixel_spacing is not None
        spacing = pixel_spacing if pixel_spacing is not None else (1.0, 1.0)

        # 1. Preprocess exactly as in training: grayscale, resize to model size, scale to [0,1].
        model_input, (orig_h, orig_w) = prepare_model_input(source, DEFAULT_MODEL_SIZE)
        model_input = VesselEnhancer.denoise_bilateral(model_input, sigma_spatial=0.7)
        size = DEFAULT_MODEL_SIZE
        # Physical size of one model-space pixel.
        model_spacing = (spacing[0] * orig_h / size, spacing[1] * orig_w / size)

        tensor_in = torch.from_numpy(model_input).unsqueeze(0).unsqueeze(0).to(self.device)

        with self._lock:
            with torch.inference_mode():
                prob_map = torch.sigmoid(self.model(tensor_in)).squeeze().cpu().numpy()
            xai_heatmap = self.xai_engine.generate_heatmap(tensor_in)

        binary_mask = _remove_small_components(prob_map > SEGMENTATION_THRESHOLD, MIN_COMPONENT_PIXELS)

        # 2. Vessel skeleton & ordered centerline analysis (in model space).
        skeleton = VesselAnalyzer.extract_skeleton(binary_mask)
        dist_map_mm = VesselAnalyzer.compute_distance_transform(binary_mask, pixel_spacing=model_spacing)
        centerline_points, bifurcations = VesselAnalyzer.extract_centerline_graph(skeleton, dist_map_mm)

        # 3. Stenosis detection & CAD-RADS scoring.
        stenosis_findings = StenosisDetector.analyze_centerline_stenosis(
            centerline_points, window_size=12, stenosis_detection_threshold=25.0
        )

        max_stenosis = max((f["stenosis_percentage"] for f in stenosis_findings), default=0.0)
        cad_rads_overall = StenosisDetector.classify_cad_rads(max_stenosis)
        diameters = [p["diameter_mm"] for p in centerline_points]

        result: Dict[str, Any] = {
            "metadata": metadata,
            "image_shape": [orig_h, orig_w],
            "model_input_shape": [size, size],
            "pixel_spacing_mm": list(spacing) if mm_calibrated else None,
            "mm_calibrated": mm_calibrated,
            "summary": {
                "artery_detected": bool(binary_mask.sum() > MIN_COMPONENT_PIXELS),
                "total_vessel_length_points": len(centerline_points),
                "total_bifurcations": len(bifurcations),
                "max_stenosis_percentage": max_stenosis,
                "overall_cad_rads": cad_rads_overall["grade"],
                "clinical_severity": cad_rads_overall["severity"],
                "recommended_action": cad_rads_overall["action"],
                "total_stenotic_lesions": len(stenosis_findings),
            },
            "stenosis_findings": stenosis_findings,
            "centerline_points_count": len(centerline_points),
            "binary_mask_summary": {
                "active_lumen_pixels": int(binary_mask.sum()),
                "mean_diameter": round(float(np.mean(diameters)), 2) if diameters else 0.0,
                "diameter_unit": "mm" if mm_calibrated else "pixel-units (uncalibrated)",
            },
            "disclaimer": "AI-assisted clinical research and decision-support system. Not an autonomous diagnostic device.",
        }

        if include_overlays:
            base = (model_input * 255).astype(np.uint8)
            mask_overlay = cv2.cvtColor(base, cv2.COLOR_GRAY2BGR)
            mask_overlay[binary_mask > 0] = (0.55 * mask_overlay[binary_mask > 0] + 0.45 * np.array([80, 220, 100])).astype(np.uint8)
            for p in centerline_points:
                mask_overlay[p["y"], p["x"]] = (60, 60, 255)
            for finding in stenosis_findings:
                loc = finding["location_coordinates"]
                cv2.circle(mask_overlay, (loc["x"], loc["y"]), 6, (0, 200, 255), 1)
            heat = cv2.applyColorMap((np.clip(xai_heatmap, 0, 1) * 255).astype(np.uint8), cv2.COLORMAP_JET)
            cam_overlay = cv2.addWeighted(cv2.cvtColor(base, cv2.COLOR_GRAY2BGR), 0.6, heat, 0.4, 0)
            result["overlays"] = {
                "segmentation_png_b64": _png_b64(mask_overlay),
                "gradcam_png_b64": _png_b64(cam_overlay),
            }

        logger.info(f"Pipeline executed successfully. Max Stenosis: {max_stenosis}% ({cad_rads_overall['grade']})")
        return result
