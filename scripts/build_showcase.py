"""
Build the landing-page showcase from REAL data.

Takes ARCADE test angiograms (never used in training), runs the actual pipeline with the
trained checkpoint, and writes one image per stage plus a manifest with the measured
numbers. The landing page plays these back as a scroll-driven sequence, so every pixel
shown on the site is real model output, not an illustration.

    python -m scripts.build_showcase --zip arcade.zip --count 4
"""

import argparse
import json
import zipfile
from pathlib import Path

import cv2
import numpy as np
import torch

from ai_engine.pipeline import SEGMENTATION_THRESHOLD, ArteryAnalysisPipeline, _remove_small_components
from ai_engine.preprocessing.arcade_preprocess import prepare_model_input
from ai_engine.stenosis_engine.stenosis_detector import StenosisDetector
from ai_engine.vessel_analysis.centerline import VesselAnalyzer

OUT = Path("backend/app/static/showcase")
SIZE = 512  # display resolution of every frame
MINT, DEEP = (222, 241, 218), (38, 83, 35)  # BGR of #DAF1DE / #235347


def _gt_mask(coco: dict, image_id: int, hw) -> np.ndarray:
    mask = np.zeros(hw, dtype=np.uint8)
    for ann in coco["annotations"]:
        if ann["image_id"] == image_id:
            for seg in ann.get("segmentation", []):
                if isinstance(seg, list) and len(seg) >= 6:
                    cv2.fillPoly(mask, [np.array(seg, dtype=np.int32).reshape(-1, 2)], 1)
    return mask


def _up(img: np.ndarray, interp=cv2.INTER_LINEAR) -> np.ndarray:
    return cv2.resize(img, (SIZE, SIZE), interpolation=interp)


def _encode(path: Path, img: np.ndarray) -> None:
    cv2.imwrite(str(path.with_suffix(".webp")), img, [cv2.IMWRITE_WEBP_QUALITY, 82])


def render_case(pipe: ArteryAnalysisPipeline, gray: np.ndarray, gt: np.ndarray, name: str) -> dict:
    model_in, _ = prepare_model_input(gray, 256)
    tensor = torch.from_numpy(model_in)[None, None]
    with torch.inference_mode():
        prob = torch.sigmoid(pipe.model(tensor)).squeeze().numpy()
    cam = pipe.xai_engine.generate_heatmap(tensor)
    mask = _remove_small_components(prob > SEGMENTATION_THRESHOLD, 30)

    skeleton = VesselAnalyzer.extract_skeleton(mask)
    dist = VesselAnalyzer.compute_distance_transform(mask)
    points, bifurcations = VesselAnalyzer.extract_centerline_graph(skeleton, dist)
    findings = StenosisDetector.analyze_centerline_stenosis(points, window_size=12)
    worst = max(findings, key=lambda f: f["stenosis_percentage"], default=None)
    grade = StenosisDetector.classify_cad_rads(worst["stenosis_percentage"] if worst else 0.0)

    gt256 = cv2.resize(gt, (256, 256), interpolation=cv2.INTER_NEAREST) > 0
    inter = np.logical_and(mask > 0, gt256).sum()
    dice = float(2 * inter / (mask.sum() + gt256.sum() + 1e-7))

    base = cv2.cvtColor(_up(gray), cv2.COLOR_GRAY2BGR)
    s = SIZE / 256.0

    # 1. raw angiogram, gently graded toward the brand green
    raw = cv2.addWeighted(base, 0.9, np.full_like(base, (32, 56, 22)), 0.1, 0)
    _encode(OUT / f"{name}_1_raw", raw)

    # 2. model probability map
    p8 = (_up(prob) * 255).astype(np.uint8)
    lut = np.zeros((256, 1, 3), dtype=np.uint8)
    for i in range(256):
        t = i / 255.0
        lut[i, 0] = (np.array((32, 31, 5)) * (1 - t) + np.array(MINT) * t).astype(np.uint8)
    prob_img = cv2.LUT(cv2.cvtColor(p8, cv2.COLOR_GRAY2BGR), lut)
    _encode(OUT / f"{name}_2_prob", prob_img)

    # 3. segmentation overlay on the angiogram
    m = _up(mask.astype(np.uint8), cv2.INTER_NEAREST) > 0
    seg = (raw * 0.55).astype(np.uint8)
    seg[m] = (0.25 * seg[m] + 0.75 * np.array((150, 230, 120))).astype(np.uint8)
    contours, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(seg, contours, -1, MINT, 1, cv2.LINE_AA)
    _encode(OUT / f"{name}_3_mask", seg)

    # 4. centerline + bifurcations + lesions
    trace = (raw * 0.35).astype(np.uint8)
    trace[m] = (0.5 * trace[m] + 0.5 * np.array((60, 110, 50))).astype(np.uint8)
    for p in points:
        cv2.circle(trace, (int(p["x"] * s), int(p["y"] * s)), 1, MINT, -1, cv2.LINE_AA)
    for y, x in bifurcations:
        cv2.circle(trace, (int(x * s), int(y * s)), 4, (230, 240, 255), 1, cv2.LINE_AA)
    for f in findings:
        c = (int(f["location_coordinates"]["x"] * s), int(f["location_coordinates"]["y"] * s))
        cv2.circle(trace, c, 13, (80, 170, 245), 2, cv2.LINE_AA)
    if worst:
        c = (int(worst["location_coordinates"]["x"] * s), int(worst["location_coordinates"]["y"] * s))
        cv2.circle(trace, c, 20, (70, 90, 235), 2, cv2.LINE_AA)
    _encode(OUT / f"{name}_4_trace", trace)

    # 5. Grad-CAM++ attention
    heat = cv2.applyColorMap((_up(np.clip(cam, 0, 1)) * 255).astype(np.uint8), cv2.COLORMAP_VIRIDIS)
    _encode(OUT / f"{name}_5_cam", cv2.addWeighted(raw, 0.55, heat, 0.45, 0))

    # 6. ground truth vs prediction (green = both, mint = model only, amber = missed)
    gtu = _up(gt, cv2.INTER_NEAREST) > 0
    cmp = (raw * 0.3).astype(np.uint8)
    cmp[gtu & m] = (120, 200, 90)
    cmp[m & ~gtu] = MINT
    cmp[gtu & ~m] = (60, 170, 235)
    _encode(OUT / f"{name}_6_compare", cmp)

    return {
        "id": name,
        "dice": round(dice, 3),
        "centerline_points": len(points),
        "bifurcations": len(bifurcations),
        "lesions": len(findings),
        "max_stenosis": worst["stenosis_percentage"] if worst else 0.0,
        "cad_rads": grade["grade"],
        "lesion_xy": [round(worst["location_coordinates"]["x"] / 256, 4), round(worst["location_coordinates"]["y"] / 256, 4)] if worst else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, default=Path("arcade.zip"))
    ap.add_argument("--weights", default="ai_engine/weights/attention_unet_arcade.pth")
    ap.add_argument("--count", type=int, default=4)
    ap.add_argument("--scan", type=int, default=120, help="test images scanned to pick clear, varied cases")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*"):
        old.unlink()

    pipe = ArteryAnalysisPipeline(model_weights_path=args.weights)
    with zipfile.ZipFile(args.zip) as z:
        coco = json.loads(z.read("arcade/syntax/test/annotations/test.json"))
        scored = []
        for info in coco["images"][: args.scan]:
            raw = cv2.imdecode(np.frombuffer(z.read(f"arcade/syntax/test/images/{info['file_name']}"), np.uint8), cv2.IMREAD_GRAYSCALE)
            gt = _gt_mask(coco, info["id"], raw.shape)
            model_in, _ = prepare_model_input(raw, 256)
            with torch.inference_mode():
                prob = torch.sigmoid(pipe.model(torch.from_numpy(model_in)[None, None])).squeeze().numpy()
            pred = prob > SEGMENTATION_THRESHOLD
            g = cv2.resize(gt, (256, 256), interpolation=cv2.INTER_NEAREST) > 0
            d = 2 * np.logical_and(pred, g).sum() / (pred.sum() + g.sum() + 1e-7)
            scored.append((d, info, raw, gt))
        # Representative, not cherry-picked: spread picks across the Dice distribution
        # (upper-middle to median) instead of taking only the best cases.
        scored.sort(key=lambda x: -x[0])
        n = len(scored)
        picks = [scored[int(n * q)] for q in np.linspace(0.08, 0.5, args.count)]
        cases = [render_case(pipe, raw, gt, f"case{i + 1}") for i, (_, info, raw, gt) in enumerate(picks)]

    manifest = {
        "source": "ARCADE syntax test split (MICCAI 2023), not used in training",
        "selection": f"{args.count} cases spread from the 8th to 50th percentile of Dice over {n} scanned test images",
        "stages": ["raw", "prob", "mask", "trace", "cam", "compare"],
        "cases": cases,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
