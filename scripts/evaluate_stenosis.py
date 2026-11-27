"""
Lesion-level evaluation of the stenosis pipeline on the ARCADE `stenosis` task.

Settings (narrowing threshold, lesions kept per image) are chosen on the VALIDATION split by
scripts/sweep_stenosis.py and then applied once to the test split. A detected lesion is a true
positive when its centre falls inside (or within a tolerance of) a labelled stenosis box.
Every figure is shown next to a random-placement baseline: the same number of lesions put at
random points on the same centerlines. If the detector does not beat that, it detects nothing.

Limits, written into the report:
  * ARCADE labels WHERE a stenosis is. It has no measured percentage and no CAD-RADS grade,
    so the narrowing percentage and the grade are NOT validated here.
  * Every test image contains at least one lesion, so image-level specificity is undefined.

    python -m scripts.evaluate_stenosis --zip arcade.zip --split test --threshold 25 --top-k 5
"""

import argparse
import hashlib
import json
import logging
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
import torch

from ai_engine.models.attention_unet import AttentionUNet
from ai_engine.pipeline import MIN_COMPONENT_PIXELS, SEGMENTATION_THRESHOLD, _remove_small_components
from ai_engine.preprocessing.arcade_preprocess import prepare_model_input
from ai_engine.stenosis_engine.stenosis_detector import StenosisDetector
from ai_engine.vessel_analysis.centerline import VesselAnalyzer

SIZE = 256
BASELINE_DRAWS = 20
BOOTSTRAP_SAMPLES = 1000


def quiet_logs() -> None:
    """The pipeline logs one line per image; keep evaluation output readable."""
    log = logging.getLogger("artery_stenosis_platform")
    log.setLevel(logging.ERROR)
    for handler in log.handlers:
        handler.setLevel(logging.ERROR)


def sha256_of(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_split(zf, split):
    """Returns (images, boxes) where boxes maps image_id -> list of [x, y, w, h] in 512-space."""
    coco = json.loads(zf.read(f"arcade/stenosis/{split}/annotations/{split}.json"))
    boxes = {}
    for ann in coco["annotations"]:
        boxes.setdefault(ann["image_id"], []).append(ann["bbox"])
    return coco["images"], boxes


def centerlines(model, zf, split, images, limit=None):
    """Runs segmentation and tracing once per image; detection settings are applied afterwards."""
    cases = []
    for info in images[:limit]:
        raw = cv2.imdecode(np.frombuffer(zf.read(f"arcade/stenosis/{split}/images/{info['file_name']}"), np.uint8),
                           cv2.IMREAD_GRAYSCALE)
        model_in, _ = prepare_model_input(raw, SIZE)
        with torch.inference_mode():
            prob = torch.sigmoid(model(torch.from_numpy(model_in)[None, None])).squeeze().numpy()
        mask = _remove_small_components(prob > SEGMENTATION_THRESHOLD, MIN_COMPONENT_PIXELS)
        skeleton = VesselAnalyzer.extract_skeleton(mask)
        dist = VesselAnalyzer.compute_distance_transform(mask)
        points, _ = VesselAnalyzer.extract_centerline_graph(skeleton, dist)
        cases.append((info["id"], points, raw.shape))
    return cases


def select(points, threshold, top_k):
    """Lesions above the threshold, strongest first, at most top_k."""
    lesions = StenosisDetector.analyze_centerline_stenosis([dict(p) for p in points], window_size=12,
                                                          stenosis_detection_threshold=threshold)
    return sorted(lesions, key=lambda l: -l["stenosis_percentage"])[:top_k]


def match(lesions, boxes, tol):
    """Greedy one-to-one matching of lesion centres to boxes (256-space). Returns tp, fp, fn."""
    used = set()
    tp = 0
    for lesion in lesions:
        x, y = lesion["location_coordinates"]["x"], lesion["location_coordinates"]["y"]
        for i, (bx, by, bw, bh) in enumerate(boxes):
            if i not in used and bx - tol <= x <= bx + bw + tol and by - tol <= y <= by + bh + tol:
                used.add(i)
                tp += 1
                break
    return tp, len(lesions) - tp, len(boxes) - len(used)


def prf(tp, fp, fn):
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def per_image_counts(cases, boxes, threshold, top_k, tol, seeds=BASELINE_DRAWS):
    """Detector counts and expected random-baseline counts per image."""
    det, base = [], []
    for image_id, points, shape in cases:
        scale_y, scale_x = SIZE / shape[0], SIZE / shape[1]
        gt = [(b[0] * scale_x, b[1] * scale_y, b[2] * scale_x, b[3] * scale_y) for b in boxes.get(image_id, [])]
        lesions = select(points, threshold, top_k)
        det.append(match(lesions, gt, tol))

        k = min(len(lesions), len(points))
        draws = np.zeros(3)
        rng = np.random.default_rng(image_id * 1000)
        for _ in range(seeds):
            picks = rng.choice(len(points), size=k, replace=False) if k else []
            fake = [{"location_coordinates": {"x": points[i]["x"], "y": points[i]["y"]}} for i in picks]
            draws += np.array(match(fake, gt, tol), dtype=float)
        base.append(tuple(draws / seeds))
    return det, base


def summarise(arr):
    tp, fp, fn = (sum(row[i] for row in arr) for i in range(3))
    return prf(tp, fp, fn)


def bootstrap(det, base, n=BOOTSTRAP_SAMPLES):
    """Image-level bootstrap: 95% intervals for detector, baseline and their difference."""
    rng = np.random.default_rng(0)
    samples = {"det": [], "base": [], "diff": []}
    for _ in range(n):
        idx = rng.integers(0, len(det), len(det))
        d = summarise([det[i] for i in idx])
        b = summarise([base[i] for i in idx])
        for key, value in (("det", d), ("base", b), ("diff", tuple(x - y for x, y in zip(d, b)))):
            samples[key].append(value)
    ci = lambda a, j: [round(float(np.percentile(np.array(a)[:, j], q)), 3) for q in (2.5, 97.5)]  # noqa: E731
    return {key: {name: ci(values, j) for j, name in enumerate(("precision", "recall", "f1"))} for key, values in samples.items()}


def main() -> None:
    quiet_logs()
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, default=Path("arcade.zip"))
    ap.add_argument("--split", default="test", choices=("train", "val", "test"))
    ap.add_argument("--weights", type=Path, default=Path("ai_engine/weights/attention_unet_arcade.pth"))
    ap.add_argument("--threshold", type=float, default=25.0, help="min narrowing %% to report a lesion")
    ap.add_argument("--top-k", type=int, default=5, help="lesions kept per image, strongest first")
    ap.add_argument("--tolerance", type=float, default=6.0, help="slack in 256-space pixels around each box")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--output", type=Path, default=Path("ai_engine/weights/stenosis_evaluation.json"))
    args = ap.parse_args()

    model = AttentionUNet(in_channels=1, out_channels=1)
    model.load_state_dict(torch.load(args.weights, map_location="cpu", weights_only=True))
    model.eval()
    with zipfile.ZipFile(args.zip) as zf:
        images, boxes = load_split(zf, args.split)
        cases = centerlines(model, zf, args.split, images, args.limit)

    det, base = per_image_counts(cases, boxes, args.threshold, args.top_k, args.tolerance)
    nocap, _ = per_image_counts(cases, boxes, args.threshold, 10000, args.tolerance, seeds=1)
    ci = bootstrap(det, base)
    (p, r, f), (pb, rb, fb), (pn, rn, fn_) = summarise(det), summarise(base), summarise(nocap)
    tp, fp, fn = (int(sum(row[i] for row in det)) for i in range(3))

    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": "ARCADE (MICCAI 2023) stenosis task",
        "split": args.split,
        "images": len(cases),
        "labelled_lesions": tp + fn,
        "settings": {
            "narrowing_threshold_pct": args.threshold,
            "lesions_per_image_cap": args.top_k,
            "match_tolerance_px_256": args.tolerance,
            "chosen_on": "validation split (scripts/sweep_stenosis.py), applied once to this split",
        },
        "checkpoint": str(args.weights),
        "checkpoint_sha256": sha256_of(args.weights),
        "detector": {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3),
                     "reported_lesions": tp + fp, "ci95": ci["det"]},
        "random_baseline": {"description": f"same number of lesions per image placed at random centerline points, mean of {BASELINE_DRAWS} draws",
                            "precision": round(pb, 3), "recall": round(rb, 3), "f1": round(fb, 3), "ci95": ci["base"]},
        "detector_minus_baseline_ci95": ci["diff"],
        "all_lesions_no_cap": {"precision": round(pn, 3), "recall": round(rn, 3), "f1": round(fn_, 3),
                               "reported_lesions": int(sum(row[0] + row[1] for row in nocap))},
        "image_level": {
            "images_with_a_label": sum(1 for _, _, _ in cases),
            "image_sensitivity": round(float(np.mean([row[0] > 0 for row in det])), 3),
            "baseline_image_sensitivity": round(float(np.mean([row[0] > 0 for row in base])), 3),
            "image_specificity": None,
            "note": "Every ARCADE test image contains a labelled lesion, so specificity cannot be computed.",
        },
        "not_validated": [
            "Narrowing percentage: ARCADE has no measured percentage to compare against.",
            "CAD-RADS grade: no reference grade exists in the dataset.",
            "AUC-ROC: the detector is rule-based and has no probabilistic score.",
        ],
        "caveat": "2D X-ray angiograms. Localisation only. Not a clinical validation.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("detector", "random_baseline", "detector_minus_baseline_ci95",
                                             "all_lesions_no_cap", "image_level")}, indent=2))


if __name__ == "__main__":
    main()
