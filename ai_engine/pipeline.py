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
# Flip test-time augmentation (3 forward passes, about +0.35 s on CPU). Opt-in with INFERENCE_TTA=1.
# Off by default so the app matches the configuration behind the published lesion-localisation numbers.
USE_TTA = os.environ.get("INFERENCE_TTA", "0") == "1"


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


EVALUATED_TOP_K = 5  # lesions per image in the evaluated configuration (ai_engine/weights/stenosis_evaluation.json)
UNCERTAIN_STD = 0.1  # flip-prediction spread above which a vessel pixel counts as uncertain
PROFILE_HALF_WINDOW = 20  # centerline points either side of a lesion in its diameter profile
CROP_HALF = 28  # half-size of the lesion crop in model pixels


def _attach_lesion_evidence(findings, centerline_points, prob_map, uncertainty) -> None:
    """Adds the measured diameter profile, local confidence and local uncertainty to each finding."""
    for finding in findings:
        idx = finding["centerline_index"]
        seg = finding.get("segment_id")
        seg_points = [p for p in centerline_points if p.get("segment_id") == seg]
        pos = next((k for k, p in enumerate(seg_points) if p["index"] == idx), None)
        if pos is None:
            continue
        lo, hi = max(0, pos - PROFILE_HALF_WINDOW), min(len(seg_points), pos + PROFILE_HALF_WINDOW + 1)
        finding["profile"] = {
            "diameter": [p["diameter_mm"] for p in seg_points[lo:hi]],
            "reference": [p.get("d_ref_mm", p["diameter_mm"]) for p in seg_points[lo:hi]],
            "lesion_offset": pos - lo,
        }
        y, x = finding["location_coordinates"]["y"], finding["location_coordinates"]["x"]
        y0, y1, x0, x1 = max(0, y - 4), y + 5, max(0, x - 4), x + 5
        finding["local_confidence"] = round(float(prob_map[y0:y1, x0:x1].max()), 3)
        finding["local_uncertainty"] = round(float(uncertainty[y0:y1, x0:x1].mean()), 4)


def _summarise_segments(centerline_points, findings, limit: int = 60):
    """Per-segment geometry from the traced centerline: length, width statistics, branch contact, lesions."""
    by_seg: Dict[Any, list] = {}
    for p in centerline_points:
        by_seg.setdefault(p.get("segment_id", 0), []).append(p)
    lesion_count: Dict[Any, int] = {}
    for f in findings:
        if f.get("tier", "primary") == "primary":
            lesion_count[f.get("segment_id")] = lesion_count.get(f.get("segment_id"), 0) + 1
    rows = []
    for seg_id, pts in by_seg.items():
        d = np.array([p["diameter_mm"] for p in pts], dtype=float)
        step = [float(np.hypot(a["x"] - b["x"], a["y"] - b["y"])) for a, b in zip(pts, pts[1:])]
        mid = pts[len(pts) // 2]
        rows.append({
            "segment_id": seg_id,
            "points": len(pts),
            "length": round(sum(step), 1),
            "mean_diameter": round(float(d.mean()), 2),
            "min_diameter": round(float(d.min()), 2),
            "max_diameter": round(float(d.max()), 2),
            "touches_branch": any(p.get("is_bifurcation") for p in pts),
            "lesions": lesion_count.get(seg_id, 0),
            "centre": {"x": mid["x"], "y": mid["y"]},
        })
    rows.sort(key=lambda r: -r["length"])
    return rows[:limit]


def _lesion_crop(base: np.ndarray, mask: np.ndarray, centerline_points, finding) -> str:
    """Zoomed crop around a lesion: angiogram, thin vessel outline, centerline and the lesion point."""
    h, w = base.shape
    y, x = finding["location_coordinates"]["y"], finding["location_coordinates"]["x"]
    y0, x0 = int(np.clip(y - CROP_HALF, 0, max(0, h - 2 * CROP_HALF))), int(np.clip(x - CROP_HALF, 0, max(0, w - 2 * CROP_HALF)))
    y1, x1 = min(h, y0 + 2 * CROP_HALF), min(w, x0 + 2 * CROP_HALF)
    crop = cv2.cvtColor(base[y0:y1, x0:x1], cv2.COLOR_GRAY2BGR)
    scale = 4
    crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    sub = cv2.resize(mask[y0:y1, x0:x1].astype(np.uint8), None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    contours, _ = cv2.findContours(sub, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(crop, contours, -1, (120, 210, 140), 1, cv2.LINE_AA)
    seg = finding.get("segment_id")
    for p in centerline_points:
        if p.get("segment_id") == seg and y0 <= p["y"] < y1 and x0 <= p["x"] < x1:
            cv2.circle(crop, ((p["x"] - x0) * scale + scale // 2, (p["y"] - y0) * scale + scale // 2), 1, (90, 90, 235), -1, cv2.LINE_AA)
    cx, cy = (x - x0) * scale + scale // 2, (y - y0) * scale + scale // 2
    cv2.circle(crop, (cx, cy), 14, (0, 190, 255), 2, cv2.LINE_AA)
    return _png_b64(crop)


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
                prob = torch.sigmoid(self.model(tensor_in))
                prob_h = torch.sigmoid(self.model(tensor_in.flip(-1))).flip(-1)
                prob_v = torch.sigmoid(self.model(tensor_in.flip(-2))).flip(-2)
                stack = torch.stack([prob, prob_h, prob_v]).squeeze().cpu().numpy()  # (3, H, W)
                # Flip averaging is opt-in (chosen on validation, see MODEL_CARD.md); the flips are always
                # computed because their disagreement is the uncertainty map.
                prob_map = stack.mean(axis=0) if USE_TTA else stack[0]
            # Uncertainty: spread of the three flip predictions (0 = all agree, 0.5 = maximal disagreement).
            uncertainty = stack.std(axis=0)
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

        # Strongest first; the top EVALUATED_TOP_K match the configuration measured on the ARCADE test split.
        stenosis_findings.sort(key=lambda f: -f["stenosis_percentage"])
        for rank, finding in enumerate(stenosis_findings, start=1):
            finding["rank"] = rank
            finding["tier"] = "primary" if rank <= EVALUATED_TOP_K else "additional"
        _attach_lesion_evidence(stenosis_findings, centerline_points, prob_map, uncertainty)
        vessel = binary_mask > 0
        reliability = {
            "mean_vessel_confidence": round(float(prob_map[vessel].mean()), 3) if vessel.any() else None,
            "mean_vessel_uncertainty": round(float(uncertainty[vessel].mean()), 4) if vessel.any() else None,
            "uncertain_vessel_fraction": round(float((uncertainty[vessel] > UNCERTAIN_STD).mean()), 3) if vessel.any() else None,
            "uncertain_threshold_std": UNCERTAIN_STD,
            "method": "Spread of predictions on the original, horizontally flipped and vertically flipped image.",
        }

        vessel_segments = _summarise_segments(centerline_points, stenosis_findings)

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
            "reliability": reliability,
            "vessel_segments": vessel_segments,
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
            # Uncertainty overlay: amber where the flip predictions disagree, on a dimmed angiogram.
            u = np.clip(uncertainty / 0.25, 0, 1)
            dim = cv2.cvtColor((base * 0.55).astype(np.uint8), cv2.COLOR_GRAY2BGR).astype(np.float32)
            amber = np.array([40, 170, 255], dtype=np.float32)
            unc_overlay = (dim * (1 - u[..., None] * 0.85) + amber * u[..., None] * 0.85).astype(np.uint8)
            contours, _ = cv2.findContours(binary_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(unc_overlay, contours, -1, (150, 200, 160), 1)
            result["overlays"] = {
                "segmentation_png_b64": _png_b64(mask_overlay),
                "gradcam_png_b64": _png_b64(cam_overlay),
                "uncertainty_png_b64": _png_b64(unc_overlay),
                "input_png_b64": _png_b64(base),  # exactly what the model saw (256x256, after preprocessing)
            }
            for finding in stenosis_findings:
                finding["crop_png_b64"] = _lesion_crop(base, binary_mask, centerline_points, finding)

        logger.info(f"Pipeline executed successfully. Max Stenosis: {max_stenosis}% ({cad_rads_overall['grade']})")
        return result
