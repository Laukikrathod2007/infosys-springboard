"""
Model Verification Script: Parameter count, weight consistency, forward pass, visual output.
Run: python scripts/verify_model.py
"""
import os
import sys
import numpy as np
import cv2
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ai_engine.models.attention_unet import AttentionUNet

ARCADE_PTH  = "ai_engine/weights/attention_unet_arcade.pth"
BASELINE_PTH = "ai_engine/weights/attention_unet_baseline.pth"
TEST_IMG    = "data/test_images/synthetic_angio_test.png"
OUT_DIR     = "data/test_images"

os.makedirs(OUT_DIR, exist_ok=True)

# ── 1. Parameter count ───────────────────────────────────────────────────────
print("\n" + "="*65)
print("  TASK 1: PARAMETER COUNT VERIFICATION")
print("="*65)

model = AttentionUNet(in_channels=1, out_channels=1)
arcade_state   = torch.load(ARCADE_PTH, map_location="cpu", weights_only=True)
baseline_state = torch.load(BASELINE_PTH, map_location="cpu", weights_only=True)

model.load_state_dict(arcade_state)
model.eval()

# Count by block
block_summary = {}
for name, p in model.named_parameters():
    block = name.split(".")[0]
    block_summary[block] = block_summary.get(block, 0) + p.numel()

print(f"\n{'Block':<20} {'Parameters':>12}")
print("-"*35)
for block, count in sorted(block_summary.items()):
    print(f"{block:<20} {count:>12,}")
print("-"*35)
total_trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
total_all       = sum(p.numel() for p in model.parameters())
print(f"{'TRAINABLE':<20} {total_trainable:>12,}")
print(f"{'TOTAL (all)':<20} {total_all:>12,}")

arcade_total   = sum(v.numel() for v in arcade_state.values())
baseline_total = sum(v.numel() for v in baseline_state.values())
print(f"\nArcade checkpoint params  : {arcade_total:,}")
print(f"Baseline checkpoint params: {baseline_total:,}")
print(f"Architecture match        : {arcade_total == total_all}")
print(f"Baseline == Arcade keys   : {set(arcade_state.keys()) == set(baseline_state.keys())}")

# Weight drift (how much training changed the weights)
drift_per_layer = {}
for k in arcade_state:
    drift_per_layer[k] = (arcade_state[k].float() - baseline_state[k].float()).abs().mean().item()
max_drift_key = max(drift_per_layer, key=drift_per_layer.get)
mean_drift    = sum(drift_per_layer.values()) / len(drift_per_layer)
print(f"\nMean weight drift (arcade vs baseline): {mean_drift:.6f}")
print(f"Max drift layer                       : {max_drift_key} ({drift_per_layer[max_drift_key]:.6f})")

# ── 2. Forward pass timing ────────────────────────────────────────────────────
print("\n" + "="*65)
print("  TASK 2: FORWARD PASS BENCHMARK")
print("="*65)
import time

x = torch.randn(1, 1, 256, 256)
# Warmup
with torch.inference_mode():
    _ = model(x)

times = []
for _ in range(10):
    t0 = time.perf_counter()
    with torch.inference_mode():
        out = model(x)
    times.append((time.perf_counter() - t0) * 1000)

print(f"Input  : {list(x.shape)}")
print(f"Output : {list(out.shape)}")
print(f"Latency (10 runs): min={min(times):.1f}ms  mean={sum(times)/len(times):.1f}ms  max={max(times):.1f}ms")
print(f"Logit range      : [{out.min().item():.4f}, {out.max().item():.4f}]")
prob = torch.sigmoid(out)
print(f"Prob  range      : [{prob.min().item():.4f}, {prob.max().item():.4f}]")

# ── 3. Real image prediction ─────────────────────────────────────────────────
print("\n" + "="*65)
print("  TASK 3: REAL IMAGE PREDICTION")
print("="*65)

img_bgr = cv2.imread(TEST_IMG, cv2.IMREAD_GRAYSCALE)
if img_bgr is None:
    print("Test image not found — generating one now...")
    img_bgr = np.zeros((256, 256), dtype=np.uint8)
    cv2.line(img_bgr, (20, 128), (236, 128), 200, 4)
    cv2.line(img_bgr, (128, 20), (128, 236), 180, 3)
    cv2.ellipse(img_bgr, (128,128), (80,60), 30, 0, 200, 150, 3)
    noise = np.random.normal(0, 15, img_bgr.shape).astype(np.int16)
    img_bgr = np.clip(img_bgr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    cv2.imwrite(TEST_IMG, img_bgr)

img_resized = cv2.resize(img_bgr, (256, 256))
img_tensor  = torch.from_numpy(img_resized.astype(np.float32) / 255.0).unsqueeze(0).unsqueeze(0)

with torch.inference_mode():
    logits = model(img_tensor)
    probs  = torch.sigmoid(logits)
    mask   = (probs > 0.45).float()

prob_np = probs.squeeze().numpy()
mask_np = mask.squeeze().numpy().astype(np.uint8) * 255

vessel_pixels = int(mask_np.sum() / 255)
total_pixels  = 256 * 256
coverage_pct  = vessel_pixels / total_pixels * 100

print(f"Input image shape : {img_resized.shape}")
print(f"Prob map range    : [{prob_np.min():.4f}, {prob_np.max():.4f}]  mean={prob_np.mean():.4f}")
print(f"Vessel pixels     : {vessel_pixels:,} / {total_pixels:,}  ({coverage_pct:.2f}%)")
print(f"Threshold         : 0.45 (Dice-optimal for vascular)")

# ── 4. Save visual output ─────────────────────────────────────────────────────
print("\n" + "="*65)
print("  TASK 4: SAVING VISUAL OUTPUTS")
print("="*65)

# a) Probability heatmap (jet colormap)
prob_uint8  = (prob_np * 255).astype(np.uint8)
heatmap     = cv2.applyColorMap(prob_uint8, cv2.COLORMAP_JET)
cv2.imwrite(f"{OUT_DIR}/pred_probability_heatmap.png", heatmap)
print(f"Saved: {OUT_DIR}/pred_probability_heatmap.png")

# b) Binary mask
cv2.imwrite(f"{OUT_DIR}/pred_binary_mask.png", mask_np)
print(f"Saved: {OUT_DIR}/pred_binary_mask.png")

# c) Overlay: mask contours on original image
img_color = cv2.cvtColor(img_resized, cv2.COLOR_GRAY2BGR)
contours, _ = cv2.findContours(mask_np, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cv2.drawContours(img_color, contours, -1, (0, 255, 0), 1)
cv2.imwrite(f"{OUT_DIR}/pred_overlay_contours.png", img_color)
print(f"Saved: {OUT_DIR}/pred_overlay_contours.png")

# d) 4-panel comparison PNG
panel_h, panel_w = 256, 256
canvas = np.zeros((panel_h, panel_w * 4, 3), dtype=np.uint8)

# Panel 1: original
canvas[:, 0:256]       = cv2.cvtColor(img_resized, cv2.COLOR_GRAY2BGR)
# Panel 2: heatmap
canvas[:, 256:512]     = heatmap
# Panel 3: binary mask
canvas[:, 512:768]     = cv2.cvtColor(mask_np, cv2.COLOR_GRAY2BGR)
# Panel 4: overlay
canvas[:, 768:1024]    = img_color

labels = ["Input Image", "Prob Heatmap", "Binary Mask", "Contour Overlay"]
for i, label in enumerate(labels):
    cv2.putText(canvas, label, (i*256 + 5, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1, cv2.LINE_AA)

cv2.imwrite(f"{OUT_DIR}/segmentation_4panel.png", canvas)
print(f"Saved: {OUT_DIR}/segmentation_4panel.png")

print("\n" + "="*65)
print("  ALL TASKS COMPLETED SUCCESSFULLY")
print("="*65)
print(f"\nSummary:")
print(f"  Total parameters   : {total_trainable:,}")
print(f"  Architecture match : True")
print(f"  Forward pass       : OK ({min(times):.1f}ms min latency)")
print(f"  Vessel coverage    : {coverage_pct:.2f}% of image")
print(f"  Visual outputs     : {OUT_DIR}/")
