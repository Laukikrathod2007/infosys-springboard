"""
Tests: Medical Segmentation and Detection Metrics Verification
"""

import numpy as np
from ai_engine.evaluation.metrics import MedicalMetricsEvaluator

def test_perfect_dice_and_iou():
    """Verifies that identical masks yield Dice = 1.0 and IoU = 1.0."""
    mask_a = np.zeros((50, 50), dtype=np.uint8)
    mask_a[10:30, 10:30] = 1

    metrics = MedicalMetricsEvaluator.compute_segmentation_metrics(mask_a, mask_a)
    assert metrics["dice_score"] == 1.0
    assert metrics["iou_jaccard"] == 1.0
    assert metrics["sensitivity_recall"] == 1.0
    assert metrics["precision"] == 1.0
    assert metrics["hausdorff_distance_px"] == 0.0

def test_disjoint_masks():
    """Verifies that non-overlapping masks yield Dice = 0.0."""
    mask_a = np.zeros((50, 50), dtype=np.uint8)
    mask_a[5:15, 5:15] = 1

    mask_b = np.zeros((50, 50), dtype=np.uint8)
    mask_b[30:40, 30:40] = 1

    metrics = MedicalMetricsEvaluator.compute_segmentation_metrics(mask_a, mask_b)
    assert metrics["dice_score"] == 0.0
    assert metrics["iou_jaccard"] == 0.0
    assert metrics["sensitivity_recall"] == 0.0
    assert metrics["hausdorff_distance_px"] > 0.0
