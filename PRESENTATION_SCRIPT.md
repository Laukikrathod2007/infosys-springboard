# Speaker script for the 20-slide deck (about 60 minutes)

This script follows your PDF slide by slide and links each slide to the running app. Every number was checked against the code and the result files.

**Fix these slides first (section A).** Several numbers in the deck no longer match the app. If you present them, a reviewer who checks the code will find the mismatch.

---

## A. Corrections to make in the slides before presenting

| Slide | Deck says | Code / results say | Change to |
|---|---|---|---|
| 1, 18 | ~0.6 s CPU inference | Full pipeline measured today at 0.96–1.05 s (3 runs); earlier median 0.82 s | **~1 s per case on CPU** |
| 4 (figure) | Total latency 0.77 s (target < 2 s) | Old figure; not re-measured | Delete the line, or say "~1 s measured" |
| 1, 19, 20 | 45 tests | `pytest` collects **53** | **53 tests** |
| 19 | 11 suites | 12 test files | **12 suites** |
| 19 | CI runs Mypy (strict static types) | `ci.yml` runs Ruff, pytest, pip-audit and a Docker build; **no mypy** | Replace the Mypy box with **Docker build** |
| 3, 4, 5 | Bilateral denoising/filter σ=0.7 | The function `denoise_bilateral` actually applies a **Gaussian** blur, σ=0.7 | **Gaussian smoothing σ=0.7** |
| 4 (stage 02 card) | Frangi Hessian in preprocessing | Frangi is used only in the live model comparison, not in the pipeline | Remove Frangi from stage 02 |
| 4 (figure) | HU windowing 150–500 HU | DICOM CT window is level 300 / width 700 | Delete, or say **300 / 700 HU** |
| 8 | `window_size = 15` | The pipeline calls it with **12** (15 is only the function default) | **±12 points** |
| 11 (table) | Case 3: 412 pts, 2 bifurcations, 11 lesions | `manifest.json`: **219 pts, 0 bifurcations, 4 lesions** | Fix row |
| 11 (table) | Case 4: 318 pts, 1 bifurcation, 7 lesions | `manifest.json`: **272 pts, 1 bifurcation, 8 lesions** | Fix row |
| 14, 15 (figures) | PBKDF2 password hashes | Code uses **bcrypt** (72-byte limit) | **bcrypt** |
| 15 (figure) | "HIPAA privacy wall", "HIPAA compliance" | No HIPAA compliance is established | Rename to **"Privacy boundary"** / "Audit log" |
| 15 | `owner_id` | Column is `created_by_id` | Minor; fix if you edit the slide |
| 2 | "Readers disagree by ±15% around 50%" | No source in the repo | Add a citation, or say **"readers can disagree near the 50% cut-off"** |
| 13 | Screenshot of the old dashboard | The workstation now has a sidebar, home screen and 7 case tabs | Replace the screenshot, or say "updated since this screenshot" |
| 14 | Route table | New routes exist: `/review/{uid}/history`, `/review/{uid}/verdicts`, `/metrics` | Add 3 rows |

**Optional new slide: "What's new since Milestone 4."** Put it after slide 13 and cover the uncertainty map, the 7 case tabs, reviewer verdicts, history and audit, `/metrics` and the landing-page upgrades. Sections B and C give the content for it.

---

## B. Timing

| Time | Slides | Content |
|---|---|---|
| 0:00 – 0:04 | 1 | Title and hook |
| 0:04 – 0:08 | 2 | Clinical problem |
| 0:08 – 0:12 | 3 | Solution overview |
| 0:12 – 0:28 | 4 – 9 | Pipeline, stage by stage |
| 0:28 – 0:32 | 10 – 11 | Real outputs |
| 0:32 – 0:47 | 12 – 13 + **live demo** | Landing page and workstation |
| 0:47 – 0:52 | 14 – 16 | Architecture and security |
| 0:52 – 0:57 | 17 – 19 | Results, testing, Docker |
| 0:57 – 1:00 | 20 | Limits, roadmap, Q&A |

---

## C. Slide by slide

### Slide 1: Title (4 min)
> "Good morning. I'm Laukik Rathod. This is CoronaryCare AI, built during my Infosys Springboard internship. You upload a coronary X-ray angiogram. In about one second it segments the arteries, traces each vessel, measures where it narrows, maps the worst narrowing to a CAD-RADS 2.0 grade, and shows where the model looked and how sure it is.
>
> The four numbers on this slide are all measured: 0.734 mean Dice on 300 unseen test images, IoU 0.594, about 1 second per case on a CPU, and 53 automated tests.
>
> One thing up front: this is a research prototype. It is not clinically validated."

Point at the three small images: raw scan, trace with the 50% narrowing, and the Grad-CAM++ map. They are real model output on test case 1.

### Slide 2: Clinical problem (4 min)
For each card, say the problem, then the fix:
1. **Manual tracing is slow** → automatic segmentation.
2. **Readers disagree near the 50% cut-off** → the grade depends on a measured diameter ratio, not on eyeballing. This matters because 50% separates medical therapy from further testing.
3. **Black-box scores** → Grad-CAM++ plus an uncertainty map.
4. **Unbacked benchmark claims** → evaluation scripts in the repository, with the checkpoint's SHA-256 recorded in every result file.

### Slide 3: Solution overview (4 min)
> "The design idea is to verify, not just predict. Every case returns the mask, the centerline, the lesion circles, the attention map and a report."

Walk the 6 cards in one line each, then point at the right panel. Case 1: Dice 0.874, 251 centerline points, 5 narrowings, maximum 50%, CAD-RADS 3.

### Slide 4: 7-stage pipeline (3 min)
> "Each stage is its own module in `ai_engine/` and has its own tests."

Read the stage names: ingest, preprocess, segment, trace, measure, grade, explain.

Then cover the dark panel:
- **Thread lock:** Grad-CAM uses hooks on a shared model, so requests to the model are serialised.
- **Safe loading:** weights load with `weights_only=True`, and NumPy files with `allow_pickle=False`, so a malicious file can't run code.

### Slide 5: Stages 1 and 2 (3 min)
- **Upload guardrails:** an allow-list of file types, 100 MB maximum, the type checked before the file is read, and NumPy loading without pickle.
- **DICOM de-identification:** name, patient ID, date of birth, institution and private tags are removed before saving. Text burned into the pixels is **not** removed. The slide says this; repeat it.
- **Same transform as training:**
  - The step is grayscale → 256×256 → scale to 0–1 → Gaussian σ 0.7.
  - **Story (problem P2):** the model scored worse in the app than in training because the app prepared images differently. The fix is one shared function, `prepare_model_input`.

### Slide 6: Attention U-Net (3 min)
- **U-Net:** the encoder captures context, the decoder draws precise outlines, and skip connections carry detail across.
- **Attention gates:** the formula on the slide gives a 0–1 weight per pixel that suppresses ribs, catheter and noise on each skip connection.
- **Size and training:** 7,894,717 parameters, about 30 MB.
  - Training ran for 25 epochs on Colab with AdamW and a cosine schedule.
  - The loss is 0.4·BCE + 0.6·Dice, because vessels are a small share of the pixels and BCE alone rewards predicting background.
- **Post-processing:** probability above 0.45 counts as vessel, and specks under 30 px are removed.
- If asked about a comparison with a plain U-Net: "The plain U-Net is coded but not trained yet, so I don't claim a measured gain."

### Slide 7: Centerline, bifurcations and distance transform (3 min)
- **Ordered segments:**
  - The skeleton becomes a graph and is split longest path first.
  - **Story (P3):** sorting points top to bottom mixed different branches, so the narrowing compared unrelated vessels.
- **Junctions:**
  - Diagonal pixel steps look like junctions. The code clears a 3-pixel patch and counts real branches of at least 4 px.
  - **Story (P4):** case 2 has 347 points and exactly 1 real bifurcation.
- **Width:**
  - The distance transform gives the radius, and diameter = 2 × radius.
  - It converts to mm only when DICOM pixel spacing exists; otherwise the result is flagged as uncalibrated.

### Slide 8: Stenosis engine and CAD-RADS (3 min)
- **Formula:** stenosis % = (D_ref − D_local) / D_ref × 100.
- **D_ref:** the 85th percentile of the widths within ±12 points in the same segment. This follows natural tapering.
- **Tip guard:**
  - The 3 points at each segment tip are ignored.
  - **Story (P5):** every vessel tip used to look narrowed.
- **Reporting rules:**
  - Narrowings of 25% or more are reported. The 25% threshold and the top-5 cap were **chosen on the validation split**.
- **The grade table:**
  - Point at the box: grade 4B is never assigned because arteries aren't labelled (LAD, LCx, RCA, left main).

### Slide 9: Grad-CAM++ and expert comparison (3 min)
- **What the heatmap shows:** which regions drove the mask. On case 1 it follows the artery, not the ribs.
- **Expert comparison:** green means model and expert agree, mint means the model only, and amber means vessel the model missed. Case 1 Dice is 0.874.
- **New since this slide:** the uncertainty map. Say it here or in the demo:
  - The model also runs on the horizontally and vertically flipped image.
  - Wherever the three predictions disagree is shown in amber.
  - This signal hasn't yet been checked against real errors.

### Slide 10: Case 1, all 6 stages (2 min)
Walk the six frames in about 10 seconds each, in order: raw → probability → mask → centerline and lesions → Grad-CAM++ → versus expert.

> "These come straight from the checkpoint, and `manifest.json` records the numbers."

### Slide 11: Case 2 and the other cases (2 min)
- **Case 2:** Dice 0.838, 347 points, 1 bifurcation, 66.7% peak narrowing, CAD-RADS 3.
- **How the 4 cases were picked:** they span the 8th to the 50th percentile of Dice. That means they were **not cherry-picked as the best**.
- **The table:** read it with the corrected numbers from section A.

### Slides 12–13 + LIVE DEMO (15 min)
Slide 12 introduces the landing page and slide 13 the workstation. Then switch to the browser.

**Landing page:** http://127.0.0.1:8000 (about 4 min)
1. **Hero:** the vessel tree draws itself, and the preview shows real output. Drag the compare slider; the loupe zooms onto the 50% narrowing.
2. **Pip, the guide:** he moves between sections with different stunts and gives one tip per section. Drag and throw him once.
3. **Scroll slowly:** headings reveal word by word, images drift in their frames, and "Why it matters" scrolls sideways while pinned.
4. **Showcase:** "every frame is the trained model on unseen test images."
5. **Sandbox:** "this one is a labelled simulation, not model output."
6. **Evidence:** the segmentation numbers and the panel comparing the detector with random placement.

**Workstation** (sign in `dr.laukik@cardio.ai` / `Password123!`), about 9 min:
1. **Home:** greeting, counters, a 7-day intake chart, a status ring, measured model performance and recent cases.
2. Open **ARCADE-TEST-BRANCHED**, then go through the tabs:

| Tab | Say |
|---|---|
| Overview | "Candidates to check, largest narrowing, % of uncertain vessel, run time." |
| Source | "Exactly what the model saw, next to its output, and the 4 preprocessing steps." |
| Review | Switch Segmentation → Uncertainty → Grad-CAM++. Open a lesion card: zoomed crop, diameter graph, confidence, spread. Read the line: "about 1 in 5 candidates was real on the test split." |
| Vessels | "9 traced segments." Hover a row and it circles that segment on the image. Sort by width change. |
| Verdicts | Click **Confirm** and add a note. "Saved with my name and time. Earlier verdicts are kept, and the model output and exports never change. Only radiologists and admins can record a verdict." |
| History | "Every run, plus the audit trail." |
| Report | Download the PDF and show the research-use notice. |

3. **Optional live re-run:** click **Re-run analysis**. It takes about 1 s if the laptop is quiet. If it's slow, say "CPU is shared with the screen recording" and show the saved result.

**Engineering links** (about 2 min):
- **API docs:** http://127.0.0.1:8000/api/v1/docs shows the API routes.
- **Metrics:** http://127.0.0.1:8000/metrics shows request counts and response times per route, in the format Prometheus reads.
- **Health:** http://127.0.0.1:8000/api/v1/health shows the trained checkpoint is loaded.

### Slide 14: Architecture and API (2 min)
> "There are four layers: the browser UI, the FastAPI layer with JWT and role checks, the PyTorch and SciPy engine, and separate databases."

Mention the 3 new routes: history, verdicts and metrics. Also mention that `/auth/google` deliberately returns 501 until server-side token checks exist.

### Slide 15: Two databases (1.5 min)
- **Logins** live in `auth_users.db`. **Cases, results, verdicts and the audit log** live in `artery_platform.db`. They are never joined.
- **Scaling:** setting `DATABASE_URL` moves both to PostgreSQL.
- Say "privacy boundary". **Don't say HIPAA compliant.**

### Slide 16: Security (1.5 min)
- **The role table:** read one row. A data scientist can read and export but can't upload or run the pipeline.
- **Ownership:** a radiologist who opens someone else's case gets 404, so case IDs can't be probed.
- **Passwords and sign-in:** bcrypt with the 72-byte limit, and a lockout after 5 failures for 300 s.
- **File and export safety:** `allow_pickle=False`, and CSV formula escaping.
- **Production mode:** it refuses to start without a strong secret and the trained weights. Docs, demo accounts and sign-up are turned off.
- **Story (P8):** at first, any user could open any case. **Story (P14):** the container refused to start without a strong secret, which is the safety check working as intended.

### Slide 17: Segmentation results (2 min)
> "Dice 0.7335, median 0.760, on 300 unseen images. IoU 0.594."

- **Don't lead with pixel accuracy or specificity.** Background dominates, so even an empty mask scores high on them.
- **Boundary error:** HD95 33.9 px, at 256×256.
- **Test-time augmentation:**
  - Chosen on validation (0.779 → 0.784), then run once on test: Dice 0.738.
  - It's off by default, because it adds about 0.35 s for a small gain.

### Slide 18: Lesions and speed (2 min)
> "It finds about 3 in 4 lesions, with recall 0.777. Only about 1 in 5 flags is real, with precision 0.203. It beats random placement on the same vessels: F1 0.321 versus 0.264, and the 95% confidence interval of the gain, 0.042 to 0.071, excludes zero. So the gain is real but small. This is a 'where to look' tool, and the app says so on every case."

- **Speed:** about 1 s per case on CPU, and 3.2 s from upload to analysis in the Docker container.

### Slide 19: Testing and Docker (1.5 min)
- **Tests:** 53 tests in 12 files covering the API, security, deployment hardening, the centerline, stenosis rules, end-to-end flow, the model, metrics, performance, observability, and review and history.
- **CI:** Ruff, pytest, a dependency audit and a Docker build on every push.
- **Docker:** Gunicorn with Uvicorn workers, running as a non-root user on a read-only filesystem, ready in about 4 s.
- **Story (P18):** the tests used to write 288 fake cases into the real database. They now use a temporary one.

### Slide 20: Limits, roadmap and close (3 min)
- **Limits:** 2D X-ray only, no artery labels (so no 4B), the narrowing % and grade aren't validated, precision is about 0.20, burned-in pixel text isn't removed, and there is no clinical validation.
- **Next steps:**
  1. Train the plain U-Net to measure what the attention gates add.
  2. Build a learned lesion classifier to raise precision.
  3. Add artery labelling to support 4B.
  4. Check the uncertainty map against real errors.
  5. Host the backend and run a load test.

> "To sum up: the trained model reaches Dice 0.734 on unseen data, and the lesion detector beats chance with a confidence interval. The app shows its uncertainty, keeps a clinician in the loop with audited verdicts, and is built and tested like a product. Thank you, happy to take questions."

---

## D. Problems to mention as stories (pick 4 or 5)

| # | Problem | Fix | Slide |
|---|---|---|---|
| P1 | Early documents claimed 98.85% Dice and HIPAA compliance | Withdrawn; every number now comes from a script that records the checkpoint hash | 2 or 17 |
| P2 | Accuracy dropped in the app | One shared preprocessing function | 5 |
| P3 | Narrowing compared different branches | Ordered segments | 7 |
| P5 | Every vessel tip looked narrowed | Ignore the 3 tip points | 8 |
| P7 | Every report showed a fake 95% confidence | Shown as "n/a"; real uncertainty added later | 9 |
| P8 | Any user could open any case | Ownership check, answering 404 | 16 |
| P12 | The lesion evaluation script was overwritten | Rebuilt from its compiled file; the re-run matched exactly | 18 |
| P18 | Tests polluted the real database | Temporary test database | 19 |

---

## E. Quick answers

- **"98% pixel accuracy?"** Background dominates, so Dice 0.734 is the honest measure.
- **"Does the detector do anything?"** It beats random placement, and the confidence interval excludes zero.
- **"Why no AUC or specificity for lesions?"** Every ARCADE stenosis test image has a lesion, and the detector gives no probability score.
- **"Why choose settings on validation?"** Tuning on test inflates the test numbers. Test was used once.
- **"Can a doctor change the result?"** They record verdicts, which are kept and audited. The model output stays unchanged.
- **"Why isn't the backend online?"** It needs about 1 GB of RAM and free tiers offer 512 MB. The landing page is on GitHub Pages.
- **"Use on patients?"** No. Research prototype only.
- **"Did you use AI tools?"** State this the way your programme requires.

**Source of every number:** `ai_engine/weights/evaluation_report.json`, `evaluation_report_tta.json`, `stenosis_evaluation.json`, `data/stenosis_sweep.json`, `backend/app/static/showcase/manifest.json`, and `pytest` (53 tests).
