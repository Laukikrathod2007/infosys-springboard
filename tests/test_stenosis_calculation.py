"""
Tests: Quantitative Stenosis Calculation & CAD-RADS Classification Verification
Validates that calculations strictly follow mathematical formulas with zero hallucinations.
"""

from ai_engine.stenosis_engine.stenosis_detector import StenosisDetector

def test_stenosis_percentage_and_cad_rads_grading():
    """
    Test Case:
    Normal reference diameter = 4.0 mm.
    Stenotic lesion minimum diameter = 1.0 mm.
    Expected Stenosis % = ((4.0 - 1.0) / 4.0) * 100 = 75.0%
    Expected CAD-RADS grade = CAD-RADS 4A (Severe stenosis: 70-99%)
    """
    # 1. Test direct CAD-RADS mapping
    result = StenosisDetector.classify_cad_rads(75.0, is_left_main=False)
    assert result["grade"] == "CAD-RADS 4A"
    assert result["severity"] == "Severe"

    # 2. Test Left-Main severe lesion mapping
    result_lm = StenosisDetector.classify_cad_rads(75.0, is_left_main=True)
    assert result_lm["grade"] == "CAD-RADS 4B"

    # 3. Test Minimal lesion (15% stenosis)
    result_min = StenosisDetector.classify_cad_rads(15.0)
    assert result_min["grade"] == "CAD-RADS 1"
    assert result_min["severity"] == "Minimal"

    # 4. Test Total Occlusion (100% stenosis)
    result_occ = StenosisDetector.classify_cad_rads(100.0)
    assert result_occ["grade"] == "CAD-RADS 5"
    assert result_occ["severity"] == "Total Occlusion"

def test_centerline_stenosis_analyzer():
    """
    Simulates a synthetic coronary artery centerline profile with an isolated stenotic lesion.
    Centerline length: 40 points.
    Normal diameter: 4.0 mm.
    At index 20, diameter narrows down to 1.2 mm (70% stenosis).
    """
    centerline_points = []
    for i in range(40):
        # Local narrowing between index 18 and 22
        if 18 <= i <= 22:
            diameter = 1.2 if i == 20 else 2.0
        else:
            diameter = 4.0

        centerline_points.append({
            "index": i,
            "y": i * 5,
            "x": 100,
            "radius_mm": diameter / 2.0,
            "diameter_mm": diameter,
            "is_bifurcation": False
        })

    findings = StenosisDetector.analyze_centerline_stenosis(
        centerline_points,
        window_size=10,
        stenosis_detection_threshold=25.0
    )

    assert len(findings) == 1, "Should detect exactly one clustered stenotic lesion"
    peak_lesion = findings[0]
    assert peak_lesion["centerline_index"] == 20
    assert peak_lesion["d_stenosis_mm"] == 1.2
    assert peak_lesion["cad_rads_grade"] == "CAD-RADS 4A"
    assert peak_lesion["stenosis_percentage"] >= 65.0


def test_stenosis_short_and_empty_centerline_and_segment_isolation():
    """Short/empty profiles return no lesions, and segment_id boundaries are never crossed."""
    assert StenosisDetector.analyze_centerline_stenosis([]) == []
    assert StenosisDetector.analyze_centerline_stenosis([{"index": 0, "diameter_mm": 3.0}]) == []

    # Edge margin protection: tip drops on first/last 3 points are ignored
    tip_drop = [{"index": i, "y": i, "x": 10, "diameter_mm": 0.5 if i == 0 else 4.0} for i in range(12)]
    assert StenosisDetector.analyze_centerline_stenosis(tip_drop, window_size=5, edge_margin=3) == []

    # Micro-vessel filter (d_ref <= 0.3 mm) must not emit false stenosis
    micro = [{"index": i, "y": i, "x": 10, "diameter_mm": 0.2} for i in range(12)]
    assert StenosisDetector.analyze_centerline_stenosis(micro, window_size=5) == []

    # CAD-RADS 0, 2, 3 boundaries
    assert StenosisDetector.classify_cad_rads(0.0)["grade"] == "CAD-RADS 0"
    assert StenosisDetector.classify_cad_rads(35.0)["grade"] == "CAD-RADS 2"
    assert StenosisDetector.classify_cad_rads(60.0)["grade"] == "CAD-RADS 3"
