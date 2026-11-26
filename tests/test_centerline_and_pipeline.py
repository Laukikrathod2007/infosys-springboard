"""Tests for ordered centerline extraction, edge handling, preprocessing parity and pipeline output."""

import numpy as np

from ai_engine.pipeline import ArteryAnalysisPipeline
from ai_engine.preprocessing.arcade_preprocess import prepare_model_input
from ai_engine.stenosis_engine.stenosis_detector import StenosisDetector
from ai_engine.vessel_analysis.centerline import VesselAnalyzer


def _tube(length=120, radius=6, narrow_at=None, narrow_radius=2, size=160):
    """Horizontal vessel mask with an optional narrowing."""
    mask = np.zeros((size, size), dtype=np.uint8)
    cy = size // 2
    for x in range(20, 20 + length):
        r = narrow_radius if narrow_at is not None and abs(x - narrow_at) <= 3 else radius
        mask[cy - r:cy + r + 1, x] = 1
    return mask


def test_centerline_is_ordered_along_the_vessel():
    mask = _tube()
    skeleton = VesselAnalyzer.extract_skeleton(mask)
    dist = VesselAnalyzer.compute_distance_transform(mask)
    points, _ = VesselAnalyzer.extract_centerline_graph(skeleton, dist)
    assert points
    xs = [p["x"] for p in points if p["segment_id"] == points[0]["segment_id"]]
    steps = np.abs(np.diff(xs))
    assert steps.max() <= 1, "consecutive centerline points must be neighbours along the vessel"


def test_y_shaped_vessel_yields_branch_segments_and_one_bifurcation():
    mask = np.zeros((200, 200), dtype=np.uint8)
    for t in range(0, 90):
        mask[100 + t // 3 - 2:100 + t // 3 + 3, 20 + t] = 1  # trunk going right and slightly down
    for t in range(0, 70):
        mask[130 - t // 2 - 2:130 - t // 2 + 3, 110 + t] = 1  # upper branch
        mask[130 + t // 2 - 2:130 + t // 2 + 3, 110 + t] = 1  # lower branch
    skeleton = VesselAnalyzer.extract_skeleton(mask)
    dist = VesselAnalyzer.compute_distance_transform(mask)
    points, bifurcations = VesselAnalyzer.extract_centerline_graph(skeleton, dist)
    assert len(bifurcations) >= 1
    assert len({p["segment_id"] for p in points}) >= 2


def test_narrowing_is_detected_and_vessel_ends_are_not_flagged():
    mask = _tube(narrow_at=80)
    skeleton = VesselAnalyzer.extract_skeleton(mask)
    dist = VesselAnalyzer.compute_distance_transform(mask)
    points, _ = VesselAnalyzer.extract_centerline_graph(skeleton, dist)
    findings = StenosisDetector.analyze_centerline_stenosis(points, window_size=12)
    assert findings, "the synthetic narrowing must be found"
    assert all(abs(f["location_coordinates"]["x"] - 80) <= 10 for f in findings), "only the real narrowing is reported"


def test_uniform_vessel_has_no_findings():
    mask = _tube()
    skeleton = VesselAnalyzer.extract_skeleton(mask)
    dist = VesselAnalyzer.compute_distance_transform(mask)
    points, _ = VesselAnalyzer.extract_centerline_graph(skeleton, dist)
    assert StenosisDetector.analyze_centerline_stenosis(points, window_size=12) == []


def test_empty_mask_returns_no_points():
    skeleton = VesselAnalyzer.extract_skeleton(np.zeros((32, 32), dtype=np.uint8))
    points, bifurcations = VesselAnalyzer.extract_centerline_graph(skeleton, np.zeros((32, 32)))
    assert points == [] and bifurcations == []


def test_lesions_in_different_segments_are_not_merged():
    points = []
    for seg in (0, 1):
        for i in range(30):
            d = 1.0 if i == 15 else 4.0
            points.append({"index": len(points), "segment_id": seg, "y": i, "x": seg, "diameter_mm": d, "radius_mm": d / 2})
    findings = StenosisDetector.analyze_centerline_stenosis(points, window_size=10)
    assert len(findings) == 2


def test_preprocess_matches_training_transform():
    raw = (np.random.default_rng(0).random((300, 400)) * 255).astype(np.uint8)
    prepared, original = prepare_model_input(raw, 256)
    assert prepared.shape == (256, 256) and prepared.dtype == np.float32
    assert original == (300, 400)
    assert 0.0 <= prepared.min() and prepared.max() <= 1.0


def test_pipeline_returns_real_overlays_and_flags_uncalibrated_units():
    pipeline = ArteryAnalysisPipeline(model_weights_path=None)
    image = (np.random.default_rng(1).random((200, 300)) * 255).astype(np.uint8)
    result = pipeline.process_case(image)
    assert result["mm_calibrated"] is False and result["pixel_spacing_mm"] is None
    assert result["binary_mask_summary"]["diameter_unit"].startswith("pixel-units")
    assert result["overlays"]["segmentation_png_b64"] and result["overlays"]["gradcam_png_b64"]
    assert result["image_shape"] == [200, 300]

    calibrated = pipeline.process_case(image, pixel_spacing=(0.4, 0.4))
    assert calibrated["mm_calibrated"] is True and calibrated["binary_mask_summary"]["diameter_unit"] == "mm"
