"""
Choose the stenosis reporting settings on the VALIDATION split, next to a random baseline, so the
test split is touched once with fixed settings.

    python -m scripts.sweep_stenosis --zip arcade.zip --split val --limit 120
"""

import argparse
import json
import zipfile
from pathlib import Path

import torch

from ai_engine.models.attention_unet import AttentionUNet
from scripts.evaluate_stenosis import centerlines, load_split, per_image_counts, quiet_logs, summarise


def main() -> None:
    quiet_logs()
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, default=Path("arcade.zip"))
    ap.add_argument("--split", default="val")
    ap.add_argument("--weights", type=Path, default=Path("ai_engine/weights/attention_unet_arcade.pth"))
    ap.add_argument("--tolerance", type=float, default=6.0)
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--output", type=Path, default=Path("data/stenosis_sweep.json"))
    args = ap.parse_args()

    model = AttentionUNet()
    model.load_state_dict(torch.load(args.weights, map_location="cpu", weights_only=True))
    model.eval()
    with zipfile.ZipFile(args.zip) as zf:
        images, boxes = load_split(zf, args.split)
        cases = centerlines(model, zf, args.split, images, args.limit)

    rows = []
    print(f"{'thr%':>5} {'topk':>5} | {'P':>6} {'R':>6} {'F1':>6} | {'P_rand':>6} {'R_rand':>6} {'F1_rand':>7}")
    for threshold in (25, 35, 50):
        for top_k in (1, 2, 3, 5, 100):
            det, base = per_image_counts(cases, boxes, threshold, top_k, args.tolerance, seeds=10)
            (p, r, f), (pb, rb, fb) = summarise(det), summarise(base)
            rows.append({"threshold": threshold, "top_k": top_k, "precision": p, "recall": r, "f1": f,
                         "baseline_precision": pb, "baseline_recall": rb, "baseline_f1": fb})
            print(f"{threshold:>5} {top_k:>5} | {p:6.3f} {r:6.3f} {f:6.3f} | {pb:6.3f} {rb:6.3f} {fb:7.3f}")
    best = max(rows, key=lambda x: x["f1"] - x["baseline_f1"])
    print("selected (largest F1 gain over random):", best["threshold"], best["top_k"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"split": args.split, "images": len(cases), "selected": best, "rows": rows}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
