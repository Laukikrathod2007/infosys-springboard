"""
AI Engine: Stenosis Detection & Severity Assessment Module
Calculates local diameter reduction, estimates normal reference diameter (accounting for tapering),
and classifies severity according to CAD-RADS 2.0 consensus criteria.
"""

from typing import List, Dict, Any
import numpy as np
from backend.app.core.logger import logger

class StenosisDetector:
    """
    Detects abnormal arterial narrowing, localizes lesion zones,
    and applies CAD-RADS 2.0 clinical grading.
    """

    CAD_RADS_CATEGORIES = {
        "CAD-RADS 0": {"range": (0.0, 0.0), "description": "Documented absence of plaque or stenosis"},
        "CAD-RADS 1": {"range": (1.0, 24.9), "description": "Minimal stenosis - Non-obstructive CAD"},
        "CAD-RADS 2": {"range": (25.0, 49.9), "description": "Mild stenosis - Non-obstructive CAD"},
        "CAD-RADS 3": {"range": (50.0, 69.9), "description": "Moderate stenosis - Borderline hemodynamic significance"},
        "CAD-RADS 4A": {"range": (70.0, 99.0), "description": "Severe stenosis - Obstructive CAD (Single or double vessel)"},
        "CAD-RADS 4B": {"range": (70.0, 99.0), "description": "Severe stenosis - Left Main (>50%) or 3-vessel disease"},
        "CAD-RADS 5": {"range": (100.0, 100.0), "description": "Total occlusion (100% stenosis)"}
    }

    @staticmethod
    def classify_cad_rads(percentage: float, is_left_main: bool = False) -> Dict[str, Any]:
        """Maps quantitative diameter percentage narrowing to CAD-RADS 2.0 grade."""
        if percentage <= 0.0:
            return {"grade": "CAD-RADS 0", "severity": "Normal", "action": "Reassurance, lifestyle optimization"}
        elif 0.0 < percentage < 25.0:
            return {"grade": "CAD-RADS 1", "severity": "Minimal", "action": "Preventive medical therapy"}
        elif 25.0 <= percentage < 50.0:
            return {"grade": "CAD-RADS 2", "severity": "Mild", "action": "Aggressive statin / lifestyle modification"}
        elif 50.0 <= percentage < 70.0:
            return {"grade": "CAD-RADS 3", "severity": "Moderate", "action": "Functional ischemia testing recommended (FFR/Stress test)"}
        elif 70.0 <= percentage < 100.0:
            grade = "CAD-RADS 4B" if is_left_main else "CAD-RADS 4A"
            return {"grade": grade, "severity": "Severe", "action": "Cardiology referral for invasive coronary angiography / revascularization"}
        else: # 100%
            return {"grade": "CAD-RADS 5", "severity": "Total Occlusion", "action": "Urgent intervention evaluation"}

    @classmethod
    def analyze_centerline_stenosis(
        cls,
        centerline_points: List[Dict[str, Any]],
        window_size: int = 15,
        stenosis_detection_threshold: float = 25.0,
        edge_margin: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Calculates a rolling reference diameter along each vessel segment and identifies stenotic regions.
        Formula: Stenosis Percentage = ((D_ref - D_stenosis) / D_ref) * 100

        Points are grouped by their optional `segment_id` (default: one segment) and the rolling
        window never crosses a segment boundary. The first and last `edge_margin` points of a
        segment are never reported as lesions because the distance transform shrinks at vessel tips.
        """
        if not centerline_points or len(centerline_points) < 5:
            return []

        diameters = np.array([
            p.get("diameter_mm", p.get("radius_mm", 1.0) * 2.0) for p in centerline_points
        ])
        segments: Dict[Any, List[int]] = {}
        for i, point in enumerate(centerline_points):
            segments.setdefault(point.get("segment_id", 0), []).append(i)

        detected_lesions = []
        for segment_id, indices in segments.items():
            m = len(indices)
            if m < 5:
                for i in indices:
                    centerline_points[i]["d_ref_mm"] = round(float(diameters[i]), 2)
                    centerline_points[i]["stenosis_percentage"] = 0.0
                continue
            seg_d = diameters[indices]
            margin = min(edge_margin, (m - 1) // 2)
            for local, i in enumerate(indices):
                window = seg_d[max(0, local - window_size):min(m, local + window_size + 1)]

                # Reference diameter as 85th percentile of the local vascular window
                d_ref = float(np.percentile(window, 85))
                d_local = float(diameters[i])

                if d_ref > 0.3:  # Filter out negligible micro-vessels
                    stenosis_pct = max(0.0, ((d_ref - d_local) / d_ref) * 100.0)
                else:
                    stenosis_pct = 0.0

                centerline_points[i]["d_ref_mm"] = round(d_ref, 2)
                centerline_points[i]["stenosis_percentage"] = round(stenosis_pct, 1)

                if stenosis_pct >= stenosis_detection_threshold and margin <= local < m - margin:
                    cad_info = cls.classify_cad_rads(stenosis_pct)
                    detected_lesions.append({
                        "centerline_index": i,
                        "segment_id": segment_id,
                        "location_coordinates": {"y": centerline_points[i]["y"], "x": centerline_points[i]["x"]},
                        "d_stenosis_mm": round(d_local, 2),
                        "d_reference_mm": round(d_ref, 2),
                        "stenosis_percentage": round(stenosis_pct, 1),
                        "cad_rads_grade": cad_info["grade"],
                        "severity": cad_info["severity"],
                        "clinical_action": cad_info["action"],
                    })

        clustered_lesions = cls._cluster_adjacent_lesions(detected_lesions)
        logger.info(f"Stenosis analysis complete. Found {len(clustered_lesions)} clinically significant stenotic lesions.")
        return clustered_lesions

    @staticmethod
    def _cluster_adjacent_lesions(lesions: List[Dict[str, Any]], proximity_distance: int = 10) -> List[Dict[str, Any]]:
        """Groups neighboring consecutive stenotic points of one segment into a single lesion finding."""
        if not lesions:
            return []

        clusters = []
        current_cluster = [lesions[0]]

        for lesion in lesions[1:]:
            prev = current_cluster[-1]
            same_segment = lesion.get("segment_id") == prev.get("segment_id")
            if same_segment and abs(lesion["centerline_index"] - prev["centerline_index"]) <= proximity_distance:
                current_cluster.append(lesion)
            else:
                clusters.append(current_cluster)
                current_cluster = [lesion]
        if current_cluster:
            clusters.append(current_cluster)

        # In each cluster, pick the point with maximal stenosis percentage (nadir of lumen)
        peak_lesions = []
        for idx, cluster in enumerate(clusters):
            worst_point = max(cluster, key=lambda x: x["stenosis_percentage"])
            worst_point["lesion_id"] = f"LESION_{idx+1:03d}"
            worst_point["lesion_length_points"] = len(cluster)
            peak_lesions.append(worst_point)

        return peak_lesions
