"""
AI Engine: Quantitative Evaluation Metrics Module
Implements standard clinical validation metrics for artery segmentation and stenosis detection.
"""

from typing import Dict
import numpy as np
from scipy.spatial.distance import directed_hausdorff

class MedicalMetricsEvaluator:
    """Computes clinical segmentation and diagnostic detection metrics."""

    @staticmethod
    def compute_segmentation_metrics(ground_truth: np.ndarray, prediction: np.ndarray) -> Dict[str, float]:
        """
        Computes Dice, IoU, Sensitivity, Specificity, Precision, and Hausdorff Distance.
        Both arrays should be binary (0 or 1).
        """
        gt = (ground_truth > 0.5).astype(bool)
        pred = (prediction > 0.5).astype(bool)

        intersection = np.logical_and(gt, pred).sum()
        total_gt = gt.sum()
        total_pred = pred.sum()
        union = np.logical_or(gt, pred).sum()

        eps = 1e-7

        # Dice Similarity Coefficient
        dice = (2.0 * intersection + eps) / (total_gt + total_pred + eps)

        # Intersection over Union (IoU / Jaccard)
        iou = (intersection + eps) / (union + eps)

        # Confusion Matrix Elements
        tp = float(intersection)
        fp = float(np.logical_and(~gt, pred).sum())
        fn = float(np.logical_and(gt, ~pred).sum())
        tn = float(np.logical_and(~gt, ~pred).sum())

        sensitivity = (tp + eps) / (tp + fn + eps)  # Recall
        specificity = (tn + eps) / (tn + fp + eps)
        precision = (tp + eps) / (tp + fp + eps)
        accuracy = (tp + tn) / (tp + tn + fp + fn + eps)

        # Hausdorff Distance approximation on active boundary coordinates
        gt_coords = np.argwhere(gt)
        pred_coords = np.argwhere(pred)
        if len(gt_coords) > 0 and len(pred_coords) > 0:
            d1 = directed_hausdorff(gt_coords, pred_coords)[0]
            d2 = directed_hausdorff(pred_coords, gt_coords)[0]
            hausdorff_dist = float(max(d1, d2))
        else:
            hausdorff_dist = 0.0

        return {
            "dice_score": round(float(dice), 4),
            "iou_jaccard": round(float(iou), 4),
            "sensitivity_recall": round(float(sensitivity), 4),
            "specificity": round(float(specificity), 4),
            "precision": round(float(precision), 4),
            "pixel_accuracy": round(float(accuracy), 4),
            "hausdorff_distance_px": round(hausdorff_dist, 2)
        }

    @classmethod
    def compute_all_metrics(cls, prediction: np.ndarray, ground_truth: np.ndarray) -> Dict[str, float]:
        """Convenience alias returning standardized metric keys."""
        m = cls.compute_segmentation_metrics(ground_truth=ground_truth, prediction=prediction)
        return {
            "dice_coefficient": m["dice_score"],
            "iou": m["iou_jaccard"],
            "sensitivity": m["sensitivity_recall"],
            "recall": m["sensitivity_recall"],
            "specificity": m["specificity"],
            "precision": m["precision"],
            "hausdorff_distance": m["hausdorff_distance_px"]
        }

    @staticmethod
    def compute_stenosis_detection_metrics(gt_lesion_flags: np.ndarray, pred_lesion_flags: np.ndarray) -> Dict[str, float]:
        """Calculates F1, Precision, Recall, and False Positive / Negative rates for stenosis detection."""
        tp = int(np.logical_and(gt_lesion_flags == 1, pred_lesion_flags == 1).sum())
        fp = int(np.logical_and(gt_lesion_flags == 0, pred_lesion_flags == 1).sum())
        fn = int(np.logical_and(gt_lesion_flags == 1, pred_lesion_flags == 0).sum())
        tn = int(np.logical_and(gt_lesion_flags == 0, pred_lesion_flags == 0).sum())

        eps = 1e-7
        precision = (tp + eps) / (tp + fp + eps)
        recall = (tp + eps) / (tp + fn + eps)
        f1 = 2.0 * (precision * recall) / (precision + recall + eps)
        fpr = fp / (fp + tn + eps)
        fnr = fn / (fn + tp + eps)

        return {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "precision": round(float(precision), 4),
            "recall_sensitivity": round(float(recall), 4),
            "f1_score": round(float(f1), 4),
            "false_positive_rate": round(float(fpr), 4),
            "false_negative_rate": round(float(fnr), 4)
        }

# Class alias for backward and cross-module compatibility
ClinicalEvaluationMetrics = MedicalMetricsEvaluator
