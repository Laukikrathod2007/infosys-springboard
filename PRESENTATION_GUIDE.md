# CoronaryCare AI: presentation guide (about 60 minutes)

Every number in this guide is a measured result from the repository. The source of each one is listed in section 11.

---

## 0. Before you start (10 minutes before)

**Start the app.** Open a terminal in the project folder and run:

```
docker compose down        (only if Docker is running; frees port 8000)
python run_local.py
```

Leave the terminal open. When it prints the endpoints, the app is ready.

**Close heavy programs** (extra browser tabs, other IDEs, video). Analysis takes about 1 s per case on a quiet CPU, but 15 s or more when the CPU is busy.

**Open these tabs in order:**

| # | Link | Use |
|---|---|---|
| 1 | http://127.0.0.1:8000 | Landing page and Pip |
| 2 | http://127.0.0.1:8000/#dashboard | Workstation (sign in first) |
| 3 | http://127.0.0.1:8000/api/v1/docs | API documentation (Swagger) |
| 4 | http://127.0.0.1:8000/metrics | Live monitoring metrics |
| 5 | http://127.0.0.1:8000/api/v1/health | Health check, shows the model is loaded |
| 6 | https://laukikrathod2007.github.io/infosys-springboard/ | Public static preview |
| 7 | https://github.com/Laukikrathod2007/infosys-springboard | Source code |

**Sign in as:** `dr.laukik@cardio.ai` / `Password123!` (radiologist). Other accounts with the same password: `researcher@cardio.ai`, `ai.scientist@cardio.ai`.

**Demo case:** **ARCADE-TEST-BRANCHED** (`CASE-68FC39F9`), a real ARCADE test image with 9 traced vessel segments and 5 candidates.

**If something breaks:**
- *Page looks old:* press Ctrl+Shift+R.
- *"localhost refused to connect":* the terminal running `run_local.py` was closed. Start it again.
- *"Port 8000 in use":* run `docker compose down`, then start again.
- *Analysis slow:* close other programs. The recorded result is already saved on the demo case, so you can show it without re-running.

---

## 1. Timeline

| Time | Part | Section |
|---|---|---|
| 0:00 - 0:05 | The problem | 2 |
| 0:05 - 0:12 | Dataset and approach | 3 |
| 0:12 - 0:25 | How the AI works, step by step | 4 |
| 0:25 - 0:40 | Live demo | 5 |
| 0:40 - 0:47 | Results, explained honestly | 6 |
| 0:47 - 0:52 | Engineering around the model | 7 |
| 0:52 - 0:56 | Problems faced and how they were solved | 8 |
| 0:56 - 1:00 | Limits, next steps, questions | 9, 10 |

---

## 2. The problem (5 min)

**Say:**
> Coronary arteries feed the heart muscle. When plaque narrows one, called a stenosis, blood flow drops and heart-attack risk rises. Doctors judge the narrowing on an X-ray angiogram by eye. That is slow, and two readers can grade the same lesion differently.
>
> I built CoronaryCare AI. You upload an angiogram, and in about one second it finds the arteries, traces each vessel, measures where it narrows, and shows how sure the model is. A clinician then reviews the candidates.
>
> To be clear from the start: this is a research prototype. It is not clinically validated and is not a medical device.

**Key terms to define once:**
- **Angiogram:** X-ray video taken while contrast dye flows through the arteries.
- **Stenosis:** a narrowing of an artery.
- **Segmentation:** labelling every pixel as artery or background.
- **CAD-RADS 2.0:** a standard scale that turns % narrowing into a grade from 0 to 5.

---

## 3. Dataset and approach (7 min)

**Dataset: ARCADE** (public, MICCAI 2023 challenge). 512×512 grayscale X-ray angiograms with expert labels.

| Task | Used for | Train / val / test | Labels |
|---|---|---|---|
| syntax | Training and testing segmentation | 1000 / 200 / 300 | Expert artery outlines |
| stenosis | Testing lesion detection | 1000 / 200 / 300 (386 test lesions) | Box around each narrowing |

**Why the three splits matter** (say this, it shows rigour):
- The model learned only from **train**.
- Settings were chosen on **validation**.
- **Test** was used once at the end, so the reported numbers are not inflated.

**What ARCADE cannot measure**, so we don't claim it:
- Every stenosis image contains a lesion, so there are no healthy images. We can't measure false alarms on healthy patients (specificity) or AUC.
- There are no reference % narrowings or grades, so the CAD-RADS label can't be validated.
- There is no pixel size in mm, so widths are relative units.

**Approach in one line:** a deep-learning model finds the arteries, then measurable geometry finds the narrowing. This split is deliberate: the AI does what it is good at (pixels), and the measurement stays explainable.

---

## 4. How the AI works, step by step (13 min)

```
Upload → Prepare → Segment (AI) → Clean → Trace → Measure width → Find narrowing → Rank → Explain → Report
```

### 4.1 Prepare the image
- Grayscale, resized to 256×256, scaled to 0-1, light Gaussian smoothing (sigma 0.7).
- **Why:** it must be exactly what the model saw in training. A mismatch here was a real bug (problem P2).

### 4.2 Segment: Attention U-Net
- **U-Net:** the encoder shrinks the image to understand context, and the decoder grows it back to draw precise outlines. Skip connections carry fine detail across.
- **Attention gates** sit on the skip connections. They learn to pass vessel-like detail and suppress background (ribs, catheter, noise), which helps with thin vessels.
- 4 levels (32, 64, 128, 256 channels; 512 at the bottom) and **7,894,717 parameters**.
- Output: a probability per pixel. Pixels above 0.45 count as vessel, and blobs under 30 pixels are removed.

### 4.3 Training (Google Colab)
- 25 epochs, batch 16, AdamW (lr 0.001, weight decay 0.0001), cosine learning-rate schedule, random flips, mixed precision. The best validation epoch is kept.
- **Loss = 0.4 × BCE + 0.6 × Dice.** Why: vessels are a small share of the pixels. BCE alone lets the model score well by predicting "no vessel" almost everywhere. Dice loss rewards overlap directly.

### 4.4 Trace the vessels
- The mask is thinned to a one-pixel **centerline**, turned into a graph, and split into **ordered segments** at branch points.
- **Why ordered:** the first version sorted points top to bottom, which mixed different vessels (problem P3).

### 4.5 Measure width
- A **distance transform** gives each centerline point its distance to the vessel wall. Diameter = 2 × radius.

### 4.6 Find narrowing
```
stenosis % = (D_ref − D_min) / D_ref × 100
```
- **D_ref** = 85th percentile of the widths within ±12 points in the same segment.
- **Why a rolling reference:** arteries taper naturally, so a fixed width would call every far branch "narrowed".
- Points under 25% narrowing are not reported; the 3 points at each segment tip are ignored (tips always shrink); neighbouring points merge into one lesion.

### 4.7 Rank and calibrate
- Candidates are sorted strongest first. The **top 5** are shown, because that is the setting chosen on validation and measured on test.

### 4.8 Uncertainty map (special feature)
- The model also runs on the horizontally and vertically flipped image. Where the three predictions disagree, the model is unsure.
- Shown as an amber map, as "% of vessel pixels uncertain", and as a "spread" value per candidate.
- Honest note: this signal has not yet been checked against actual errors.

### 4.9 Explain: Grad-CAM++
- A heatmap of which regions drove the segmentation. If the heat sits on vessels, good. If it sits on the catheter, be suspicious.

### 4.10 Report
- PDF, CSV and JSON, all with the research-use notice. CSV cells are escaped so a spreadsheet can't run them as formulas.

---

## 5. Live demo (15 min)

**5.1 Landing page (tab 1), about 3 min**
- Point out the hero: a vessel tree draws itself and the preview window shows **real model output**. Drag the slider to compare the raw X-ray with the model's output; the loupe zooms onto the tightest narrowing.
- Meet **Pip**, the guide. He changes position and arrives differently for each section (running, cycling, driving, flying, parachuting, falling). You can drag and throw him.
- Scroll slowly. Headings reveal word by word, images drift, and "Why it matters" scrolls sideways while pinned.
- Stop at **Showcase**: "every frame here is the trained model on a test image it never saw."
- Stop at **Evidence**: segmentation Dice, and the lesion panel comparing the detector with random placement.

**5.2 Workstation (tab 2), about 9 min**
- Sign in. **Home** shows a greeting, counters, a 7-day intake chart, a status ring, measured model performance and recent cases.
- Open **ARCADE-TEST-BRANCHED** and go through the 7 tabs:

| Tab | What to say |
|---|---|
| Overview | Candidates to check, largest narrowing, % uncertain vessel, run time |
| Source | Exactly what the model saw, next to its output, plus the 4 preprocessing steps |
| Review | Switch Segmentation → Uncertainty → Grad-CAM++. Then the lesion cards: zoomed crop, diameter graph, confidence, spread. Note the line "about 1 in 5 candidates was real" |
| Vessels | Table of the 9 traced segments. Hover a row and it circles that segment on the image; sort by width change |
| Verdicts | Click **Confirm / Not a lesion / Unsure** with a note. It is saved with your name and time, and the old verdict is kept. The model output does not change |
| History | Every run plus the audit trail (upload, analysis, exports, verdicts) |
| Report | Download the PDF and show it |

- Optional: click **Re-run analysis** to show it live (about 1 s on a quiet CPU).
- Optional: sign in as `researcher@cardio.ai` and show the verdict buttons are disabled. Role-based access works.

**5.3 Engineering tabs, about 3 min**
- **Swagger (tab 3):** API routes, including `/review/{case}/verdicts` and `/history`.
- **Metrics (tab 4):** request counts and response times per route, in the format Prometheus and Grafana read.
- **Health (tab 5):** shows the trained checkpoint is loaded.

---

## 6. Results, explained honestly (7 min)

### 6.1 Segmentation (300 test images)

| Metric | Value | Meaning |
|---|---|---|
| **Dice** | **0.734** (median 0.760) | Overlap with the expert mask; 1 is perfect |
| IoU | 0.594 | Stricter overlap; always lower than Dice |
| Precision / recall | 0.772 / 0.720 | It misses some thin vessels a bit more often than it invents vessel |
| Specificity / pixel accuracy | 0.992 / 0.982 | High mainly because most pixels are background; don't lead with these |
| HD95 | 33.9 px | Worst boundary error, ignoring the extreme 5% |

**With flip test-time augmentation:** Dice 0.738. The setting was chosen on validation (0.779 → 0.784), then run once on test. The gain is small and costs about 0.35 s, so it is off by default.

### 6.2 Lesion localisation (300 test images, 386 lesions)

| | Detector | Random placement |
|---|---|---|
| Recall | **0.777** | 0.639 |
| Precision | **0.203** | 0.167 |
| F1 | **0.321** | 0.264 |

- 300 hits, 1,181 false alarms, 86 misses.
- **95% bootstrap CI of the F1 gain over random: [0.042, 0.071].** It excludes zero, so the gain is real, though small.
- **Plain message:** it finds about 3 in 4 lesions, but only 1 in 5 flags is real. That makes it a "where to look" tool, not a detector. The app says this on every case.

### 6.3 Speed
- About 1 s per case on a laptop CPU for the full pipeline.
- In the Docker container: about 3.2 s from upload to analysis; PDF export 121 ms.

---

## 7. Engineering around the model (5 min)

| Area | What was built | Why |
|---|---|---|
| Security | bcrypt passwords, JWT (8 h), lockout after 5 failures, roles, case ownership (others get 404), audit table | Patient data needs least privilege |
| Privacy | DICOM header identifiers removed at upload; logins in a separate database | De-identification at the door |
| Reviewer workflow | Verdicts are append-only, role-gated and audited, and never change the model output | Human stays in charge |
| Observability | `/metrics` (hidden in production unless a token is set), Server-Timing header, request logs, optional JSON logs | Can be monitored like a real service |
| Production mode | Refuses to start without a strong secret and the trained model; demo accounts, sign-up and API docs disabled; HSTS and CSP headers | Misconfiguration fails safely |
| Docker | Runs as non-root on a read-only filesystem; health probes | Hardened deployment |
| Testing | **53 automated tests**, run in CI on every push; tests use a temporary database | Changes can't silently break things |
| Reproducibility | Evaluation JSONs store the checkpoint's SHA-256; a model card documents data, metrics and limits | Every number traces to exact weights |

---

## 8. Problems faced and how we solved them (4 min)

Pick 5 or 6 to tell as short stories:

| # | Problem | Cause | Fix |
|---|---|---|---|
| P1 | Early documents claimed 98.85% Dice and HIPAA compliance | Written before anything was measured | Withdrawn; every number now comes from a script that records the model fingerprint |
| P2 | The model did worse in the app than in training | The app prepared images differently | One shared preprocessing function for both |
| P3 | Narrowing compared unrelated vessels | Points sorted top to bottom mixed branches | Points ordered along each vessel segment |
| P5 | False narrowing at every vessel tip | Width naturally falls at a tip | Ignore the 3 tip points of each segment |
| P7 | Every report said 95% confidence | A hard-coded default | Shown as "n/a"; real uncertainty added later |
| P8 | Any user could open any case | No ownership check | Ownership enforced on every case route |
| P11 | Lesion detection is weak | Rule-based, no learned detector | Reported honestly against a random baseline with confidence intervals |
| P12 | The lesion evaluation script was overwritten | A mistake during development | Rebuilt from its compiled file; the re-run matched the original results exactly |
| P14 | The container refused to start | No strong secret, which is the intended safety check | Separate `.env.docker` with a generated key |
| P16 | Free hosting couldn't run the backend | It needs about 1 GB RAM; free tiers give 512 MB | Frontend on GitHub Pages; backend local or Docker |
| P18 | Tests filled the real database with 288 fake cases | Tests used the real database | Tests now use a temporary database; fake cases removed |
| P20 | Analysis looked slow in rehearsal (15 to 29 s) | CPU busy with other programs | Measured again quietly: about 1 s. Close heavy apps before demoing |

---

## 9. What makes this different (say this clearly)

1. **Honest evaluation.** It uses held-out test data, a random baseline, bootstrap confidence intervals and settings chosen on validation. Weak results are reported, not hidden.
2. **It shows how sure it is.** Each case has an uncertainty map and a reliability badge, and each candidate shows its spread.
3. **Human in the loop.** Clinicians confirm or reject each candidate, with an audit trail.
4. **Built like a product.** Roles, audit logging, metrics, a hardened container, 53 tests, CI and a model card.
5. **Real output everywhere.** The landing page, showcase and preview use genuine model results, and illustrations are labelled.

---

## 10. Limits and next steps

**Limits** (say them before you're asked):
- 2D X-ray angiograms only. CT is accepted as input, but the model was not trained on it.
- Lesion precision is about 0.20.
- The % narrowing and CAD-RADS label are not validated.
- One dataset, one training run, one seed; no external validation.
- The 0.45 threshold and ±12 window were reasoned, not tuned.
- The uncertainty signal hasn't been checked against errors.
- No clinical validation.

**Next steps:**
1. Train the plain U-Net (the code is ready) to measure what the attention gates add.
2. Train with 3 seeds and report mean ± std.
3. A learned lesion classifier to raise precision.
4. Check whether high-uncertainty pixels are wrong more often.
5. Label the arteries, to support CAD-RADS 4B.
6. Host the backend and run a load test.

---

## 11. Likely questions and answers

**Why Attention U-Net and not a plain U-Net?**
Attention gates suppress background on the skip connections, which helps with thin vessels. The plain U-Net version is coded but not yet trained, so I don't claim a measured gain.

**98% pixel accuracy, so it's nearly perfect?**
No. Most pixels are background, so even an empty mask scores high. Dice 0.734 is the honest measure.

**How do you know the lesion detector does anything?**
It beats random placement on the same vessels, and the 95% CI of the F1 gain is 0.042 to 0.071, which excludes zero.

**Why not report AUC or specificity for lesions?**
Every ARCADE stenosis test image has a lesion, so there are no negatives. The detector is also rule-based, with no probability score.

**Why choose settings on validation?**
Tuning on test makes test numbers optimistic. Test was used once.

**What is the uncertainty map?**
The model runs on the original and two flipped images. Where the predictions disagree, it is less certain. It isn't yet checked against errors.

**Can a doctor change the result?**
They record verdicts on each candidate. The model output and exports stay unchanged, and every verdict is kept and audited.

**Why is the backend not online?**
It needs about 1 GB RAM; free tiers give 512 MB. It runs locally and in a hardened Docker container. The landing page is public on GitHub Pages.

**Can this be used on patients?**
No. It is a research prototype with no clinical validation.

**How did you use AI tools?**
The code, evaluations and documents were produced with an AI coding assistant under my direction and review. *(State this the way your programme requires.)*

---

## 12. Where each number comes from

| Number | Source |
|---|---|
| Dice 0.734, IoU 0.594, precision 0.772, recall 0.720, specificity 0.992, HD95 33.9 | `ai_engine/weights/evaluation_report.json` |
| TTA Dice 0.738 | `ai_engine/weights/evaluation_report_tta.json` |
| Lesion recall 0.777, precision 0.203, F1 0.321, baseline 0.264, CI [0.042, 0.071] | `ai_engine/weights/stenosis_evaluation.json` |
| 25% threshold, top 5, chosen on validation | `data/stenosis_sweep.json` |
| 7,894,717 parameters | counted from `ai_engine/models/attention_unet.py` |
| About 1 s per case | timed on this laptop, 3 runs (0.96 to 1.05 s), quiet CPU |
| 3.2 s upload to analysis, 121 ms PDF | Docker container run, 27 Nov 2026 |
| 53 tests | `python -m pytest tests -q` |
| Showcase case Dice 0.874 | `backend/app/static/showcase/manifest.json` |
