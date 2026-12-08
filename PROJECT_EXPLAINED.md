# CoronaryCare AI: the whole project explained

This guide explains what was built, how each part works, what every important setting means and where its value came from, what went wrong along the way, and how it was fixed. Every number here comes from the code or from the result files in `ai_engine/weights/`.

How the values were chosen is marked in each table:

- **Measured**: the value came from running an evaluation.
- **Tuned**: chosen by trying several values on the validation split.
- **Design choice**: picked by reasoning about the problem, not tuned. These are honest weak points to mention if asked.
- **Standard**: a common default from the literature or the library.

---

## 1. The problem in one paragraph

Coronary arteries supply blood to the heart. When plaque narrows one (a **stenosis**), blood flow drops and the risk of a heart attack rises. Doctors judge the narrowing by looking at an X-ray angiogram (an X-ray video taken while dye flows through the arteries). Judging by eye is slow, and two doctors can grade the same lesion differently. The project builds software that finds the arteries in the image, measures how narrow they get, and turns the worst narrowing into a standard grade (CAD-RADS 2.0), while showing where the model looked so a doctor can check it.

It is a **research prototype**. It is not validated for patient care.

---

## 2. The big picture

```
Upload image -> Prepare -> Segment (AI) -> Clean mask -> Trace vessels -> Measure diameter
             -> Find narrowing -> Grade (CAD-RADS) -> Explain (Grad-CAM++) -> Report
```

| Part | Folder | What it does |
|---|---|---|
| AI engine | `ai_engine/` | Every image-processing and AI step |
| Backend API | `backend/app/api/v1/` | Login, cases, analysis, reports |
| Core | `backend/app/core/` | Settings, security, databases, audit log |
| Frontend | `backend/app/static/` | Landing page and the workstation |
| Scripts | `scripts/` | Training, evaluation, showcase, documents |
| Tests | `tests/` | 45 automated tests |

---

## 3. The dataset: ARCADE

**What it is:** a public dataset from the MICCAI 2023 challenge, made of X-ray coronary angiograms (512 x 512 grayscale PNG images).

It has two tasks, and the project uses both:

| Task | Used for | Split sizes (train / val / test) | Labels |
|---|---|---|---|
| **syntax** | Training and testing the segmentation | 1000 / 200 / 300 images | Expert outlines (polygons) of the arteries |
| **stenosis** | Testing lesion detection | 1000 / 200 / 300 images; 386 lesions in test | A box around each narrowing |

**Why the splits matter:**
- The model learned only from **train**.
- Settings were chosen on **val**.
- **Test** was used once, at the end, to report honest numbers. If you tune on the test set, the numbers look better than they really are.

**What the dataset does not have,** and therefore what cannot be measured:
- No healthy images in the stenosis task. Every image has a lesion, so we cannot measure how often the system wrongly flags a healthy patient (specificity) or compute AUC.
- No narrowing percentages or severity grades, so the CAD-RADS grade cannot be checked against a reference.
- No pixel size in millimetres, so distances are reported in pixels.

---

## 4. Step by step through the pipeline

### 4.1 Upload and validation (`backend/app/api/v1/cases.py`)

| Setting | Value | Meaning | How chosen |
|---|---|---|---|
| Allowed file types | `.dcm .nii .nii.gz .npy .png` | Medical formats plus PNG | Design choice |
| Max upload size | 100 MB | Bigger files are rejected with error 413 | Design choice, covers large DICOMs |
| Checking order | Type is checked before reading the file | A bad file is rejected without being processed | Security practice |
| NumPy loading | `allow_pickle=False` | Stops a malicious `.npy` file from running code | Security practice |

**DICOM de-identification:** for DICOM files, patient details in the file header (name, birth date, address, hospital, dates) are removed, and the internal IDs are replaced, before the file is saved. Text burned into the image pixels is **not** removed; that is a known limit.

### 4.2 Preparing the image (`ai_engine/preprocessing/`)

| Setting | Value | Meaning | How chosen |
|---|---|---|---|
| Size | 256 x 256 | The image is resized before going into the model | Same size the model was trained on |
| Scaling | divide by 255 to get 0-1 | Pixel brightness in a fixed range | Same as training |
| Smoothing | Gaussian, sigma 0.7 (the function is named `denoise_bilateral`, but it applies a Gaussian) | Light blur to reduce X-ray noise | Design choice (gentle, keeps thin vessels) |
| CT window (DICOM CT only) | centre 300, width 700 HU | Keeps the brightness range where dye-filled vessels appear | Standard cardiac CT window |

**Why "same as training" matters:** the model learns what images look like during training. If the app feeds it images prepared differently, accuracy silently drops. This happened in the project (see problem P2) and was fixed by putting the preparation in one shared function, `prepare_model_input`, used by both training and the app.

### 4.3 Segmentation: the AI model (`ai_engine/models/attention_unet.py`)

**Segmentation** means deciding, for every pixel, "is this artery or not?"

**Model: Attention U-Net.**
- A **U-Net** shrinks the image step by step to understand the big picture (the encoder), then grows it back to full size to draw precise outlines (the decoder). Skip connections pass fine detail from the encoder to the decoder.
- **Attention gates** sit on those skip connections. They learn to pass through vessel-like detail and suppress background such as ribs, catheters and noise. That suits thin vessels on a busy background.

| Setting | Value | Meaning |
|---|---|---|
| Levels and channels | 4 levels: 32, 64, 128, 256 channels; 512 at the bottom | How much the model can learn at each scale |
| Parameters | 7,894,717 | Number of learned weights (about 30 MB file) |
| Output | One score per pixel | Turned into a probability from 0 to 1 |

**Why this model:** U-Net is the standard for medical segmentation; attention gates help with thin structures. A plain U-Net exists in the code for comparison but was never trained (see section 8).

### 4.4 Training (`scripts/train_arcade_unet.py`, run on Google Colab)

| Setting | Value | Meaning | How chosen |
|---|---|---|---|
| Epochs | 25 | Passes over the training images | Design choice |
| Batch size | 16 | Images per learning step | Fits a Colab GPU |
| Optimiser | AdamW, learning rate 0.001, weight decay 0.0001 | How weights are updated | Standard |
| Learning-rate schedule | Cosine annealing | The rate shrinks smoothly to the end | Standard |
| Loss | 0.4 x BCE + 0.6 x Dice loss | What the model tries to reduce | Design choice (see below) |
| Augmentation | Random horizontal and vertical flips | More variety from the same images | Standard |
| Mixed precision | On (GPU) | Faster training | Standard |
| Checkpoint kept | Best validation Dice | The weights saved are the best epoch on val | Standard |

**Why two losses:** vessels cover only a small part of each image. With BCE (pixel-by-pixel error) alone, a model can score well by predicting "no vessel" almost everywhere. **Dice loss** directly rewards overlap with the real vessel, which fixes that imbalance. Mixing both is a common, stable choice.

GPU type and training time were not recorded in the repository.

### 4.5 Cleaning the mask (`ai_engine/pipeline.py`)

| Setting | Value | Meaning | How chosen |
|---|---|---|---|
| Probability threshold | 0.45 | Pixels above 45% are called vessel | Design choice, slightly below 0.5 to keep faint thin vessels; **not tuned** |
| Minimum blob size | 30 pixels | Small isolated specks are deleted | Design choice to remove noise |

### 4.6 Tracing the vessels (`ai_engine/vessel_analysis/centerline.py`)

1. **Skeleton:** the mask is thinned to a line one pixel wide down the middle of each vessel (the centerline).
2. **Graph:** each skeleton pixel becomes a point connected to its neighbours.
3. **Ordered segments:** the longest path through the graph becomes segment 0; it is removed, and the next-longest path becomes segment 1, and so on. This way the points follow each vessel in order.
4. **Bifurcations:** places where a vessel splits.

| Setting | Value | Meaning | How chosen |
|---|---|---|---|
| Max segments | 64 | Stops runaway splitting | Design choice |
| Minimum segment length | 8 points | Very short pieces are ignored | Design choice |
| Junction check radius | 3 pixels | Area cut out around a possible junction | Design choice |
| Minimum branch length | 4 pixels | A branch must be this long to count | Design choice |

**Why ordering mattered:** the first version sorted points by image position, top to bottom. That mixed points from different vessels, so "the diameter just before and after this point" compared unrelated vessels. Ordered segments fixed it (problem P3).

### 4.7 Measuring the diameter

A **distance transform** gives, for every vessel pixel, the distance to the nearest edge of the vessel. On the centerline, that distance is the radius, so **diameter = 2 x radius**. With pixel spacing (DICOM), this is converted to millimetres; for PNGs it stays in pixels and the app labels it "uncalibrated".

### 4.8 Finding narrowing (`ai_engine/stenosis_engine/stenosis_detector.py`)

```
stenosis % = (D_ref - D_min) / D_ref x 100
```

- **D_min:** the diameter at a point.
- **D_ref (reference diameter):** what the vessel *should* measure there. It is the **85th percentile** of the diameters within 12 points before and after, inside the same segment.

**Why a rolling reference, not one fixed width:** arteries naturally get thinner further along. A fixed width would call every distal part "narrowed". A local reference follows the normal tapering.

**Why the 85th percentile:** it reflects the healthy wall around the point while ignoring the narrow spot itself and the odd bulge.

| Setting | Value | Meaning | How chosen |
|---|---|---|---|
| Window | +/- 12 points | Neighbourhood for D_ref | Design choice, not tuned |
| Percentile | 85th | "Healthy" diameter of that neighbourhood | Design choice |
| Report threshold | 25% narrowing | Narrower than this is not reported | **Tuned** on validation (section 6.2); also where CAD-RADS 2 begins |
| Lesions per image | at most 5, worst first | Limits false alarms | **Tuned** on validation |
| Segment ends ignored | 3 points at each end | The distance transform shrinks at tips | Design choice (fixes problem P5) |
| Lesion grouping | points within 10 positions merge | One narrowing gives one lesion, not many | Design choice |
| Tiny vessel guard | D_ref below 0.3 is ignored | Avoids huge % on near-invisible vessels | Design choice |

### 4.9 Grading: CAD-RADS 2.0

The worst lesion's percentage is mapped to the standard reporting scale:

| Narrowing | Grade | Meaning |
|---|---|---|
| 0% | 0 | Normal |
| 1-24% | 1 | Minimal |
| 25-49% | 2 | Mild |
| 50-69% | 3 | Moderate |
| 70-99% | 4A | Severe |
| 100% | 5 | Blocked |

Grade **4B** (left main or three-vessel disease) is never given, because the system does not know which artery is which.

### 4.10 Explaining: Grad-CAM++ (`ai_engine/explainability/grad_cam.py`)

Grad-CAM++ produces a heatmap of which image regions most influenced the model's output. It works backwards from the output through the last decoder layer and weights each feature map by how strongly it affected the result. If the heat sits on vessels, the model is looking at the right thing; if it sits on a catheter, the result deserves suspicion.

### 4.11 Reports (`backend/app/api/v1/reports.py`)

- **PDF** for people, **CSV** for spreadsheets, **JSON** for other software.
- Every report carries the "research use only" disclaimer.
- CSV cells starting with `= + - @` are escaped so a spreadsheet cannot run them as formulas.
- Confidence shows "n/a": the rule-based detector has no real confidence score, and the old hard-coded "95%" was removed (problem P7).

---

## 5. What the numbers mean

### 5.1 Segmentation scores

Each score compares the model's mask with the expert's mask, pixel by pixel. For each image:

- **TP:** vessel in both.
- **FP:** model says vessel, expert says no.
- **FN:** expert says vessel, model missed it.
- **TN:** background in both.

| Metric | Formula | Plain meaning | Result |
|---|---|---|---|
| **Dice** | 2TP / (2TP + FP + FN) | How much the two masks overlap (1 = perfect) | **0.734** |
| **IoU** | TP / (TP + FP + FN) | Overlap divided by combined area; always lower than Dice | **0.594** |
| Precision | TP / (TP + FP) | Of what the model called vessel, how much was | 0.772 |
| Recall | TP / (TP + FN) | Of the real vessel, how much the model found | 0.720 |
| Specificity | TN / (TN + FP) | Of the background, how much was left alone | 0.992 |
| Pixel accuracy | (TP + TN) / all pixels | Share of pixels labelled right | 0.982 |
| Hausdorff | Largest distance between the two outlines | The single worst boundary miss | 55.0 px |
| HD95 | 95th percentile of those distances | Worst miss, ignoring the extreme 5% | 33.9 px |
| Average surface distance | Mean distance between outlines | Typical boundary error | 6.6 px |

**How to read them:**
- **Dice and IoU are the headline numbers.** Specificity and pixel accuracy look excellent mainly because background covers most of the image; even an empty mask would score high on them.
- Precision 0.77 and recall 0.72 mean the model misses some vessel (mostly thin distal branches) slightly more often than it adds false vessel.
- Distances are in pixels at 256 x 256. Multiply by 2 for the original 512 x 512 image.

Each score is averaged over the 300 test images (`scripts/evaluate_arcade.py`).

### 5.2 Lesion-detection scores

A predicted lesion is a **hit** if its centre falls inside an expert's lesion box, with 6 pixels of slack. Each box can be matched once.

| | Detector | Random guessing | Meaning |
|---|---|---|---|
| Precision | 0.203 | 0.167 | About 1 in 5 reported lesions is real |
| Recall | 0.777 | 0.639 | About 3 in 4 real lesions are found |
| F1 | **0.321** | 0.264 | Balance of the two |

Counts on the test set: 300 hits, 1181 false alarms, 86 missed, out of 386 real lesions.

**Why compare against random guessing:** lesions sit on vessels, and so do our predictions. Dropping the same number of points at random places on the same vessels already finds some lesions by luck. A detector is only useful if it beats that. Ours does, but only by a small margin.

**Confidence interval:** the test images were resampled 1000 times (bootstrap). In 95% of those, the detector's F1 beat random by **0.042 to 0.071**. Because that range does not include zero, the gain is real, not luck.

**Without the 5-per-image limit:** recall rises to 0.956 but precision falls to 0.117. Flagging everything catches nearly every lesion but makes the output useless.

---

## 6. How the evaluations were run

### 6.1 Segmentation (`scripts/evaluate_arcade.py`)

1. Load the trained weights and record their SHA-256 fingerprint.
2. For each of the 300 syntax test images, prepare it exactly as in training and run the model.
3. Compare with the expert mask and compute every metric in 5.1.
4. Save everything to `ai_engine/weights/evaluation_report.json`.

The fingerprint proves which exact weights produced the numbers.

### 6.2 Choosing the detector settings (`scripts/sweep_stenosis.py`)

Fifteen combinations were tried on 120 **validation** images: thresholds 25, 35 and 50%, each with at most 1, 2, 3, 5 or unlimited lesions per image. The winner was the combination with the **largest F1 gain over random**, which was 25% and 5 lesions. Choosing on validation, then testing once, keeps the test numbers honest. The results are in `data/stenosis_sweep.json`.

### 6.3 Lesion test (`scripts/evaluate_stenosis.py`)

The chosen settings were applied once to the 300 stenosis test images, against the random baseline (20 random draws averaged), with the 1000-sample bootstrap for the confidence intervals. The results are in `ai_engine/weights/stenosis_evaluation.json`.

---

## 7. The platform around the model

### 7.1 Users and security

| Feature | Value | Why |
|---|---|---|
| Password storage | bcrypt hash | Passwords are never stored readable |
| Password length limit | 72 bytes | bcrypt ignores anything longer, so longer passwords are rejected instead of silently cut |
| Login token | JWT, valid 8 hours | Proves who you are on each request |
| Login lockout | 5 wrong tries, then 5 minutes locked | Slows password guessing |
| Roles | radiologist, researcher, data scientist, admin | Each role can do only its own tasks |
| Case ownership | A radiologist sees only their own cases; others get "not found" | Patient privacy; "not found" hides whether a case exists |
| Audit log | Every login, upload, analysis and export is saved to a table | Who did what, and when |
| Production safety | Refuses to start without a strong secret key or the trained model; no demo accounts; API docs and sign-up off | Mistakes in setup fail loudly instead of running insecurely |

Two separate databases are used: one holds only logins (`auth_users.db`), the other holds cases and results (`artery_platform.db`).

### 7.2 Frontend

- **Landing page:** explains the project and includes a scroll showcase that plays **real** model output on 4 test images (`scripts/build_showcase.py`). The cases were picked from across the score range, not only the best ones.
- **Workstation:** upload, run analysis, view the real segmentation and Grad-CAM++ images, export reports, and compare models.
- Illustrations, such as the hero diagram and the slider demo, are labelled as illustrations.

### 7.3 Testing

45 automated tests cover:

- the model and the metric formulas
- the stenosis rules and centerline ordering
- the API, and the full flow from login to report
- security: roles, case ownership, lockout, file limits and DICOM cleaning
- speed budgets

They run on every push to GitHub. Tests use a temporary database, so they never touch your real data.

### 7.4 Deployment

| Part | Status |
|---|---|
| Docker image | Builds on GitHub and locally |
| Container run | Checked locally: ready in about 4 s, upload to analysis 3.2 s, reports served, runs as a non-admin user on a read-only system |
| Frontend online | Live at https://laukikrathod2007.github.io/infosys-springboard/ (landing page only) |
| Backend online | Not hosted. It needs about 1 GB of memory; free hosting plans give 512 MB |

---

## 8. Problems faced and how they were solved

| # | Problem | Why it happened | How it was fixed |
|---|---|---|---|
| P1 | Early documents claimed 98.85% Dice and HIPAA compliance | Numbers were written before anything was measured | Withdrawn; replaced by evaluation scripts that save results with the model fingerprint |
| P2 | The model did worse in the app than in training | The app resized and scaled images differently | One shared preparation function for training and the app |
| P3 | Narrowing compared unrelated vessels | Centerline points were sorted top to bottom, mixing branches | Points ordered along each vessel segment |
| P4 | Too many fake bifurcations | Diagonal pixel steps looked like junctions | Count the branches actually leaving a junction |
| P5 | False narrowing at every vessel tip | The vessel naturally ends there, so the diameter drops | Ignore 3 points at each segment end |
| P6 | Grad-CAM++ was calculated but never shown; the viewer was a drawing with made-up values | Unfinished wiring | The API serves the real images; drawings are labelled or removed |
| P7 | Every report said 95% confidence | A hard-coded default | Shown as "n/a" |
| P8 | Any user could open any case | Missing ownership check | Ownership checks on every case route |
| P9 | Audit events only went to a text file | Unfinished feature | Saved to the database; an old empty table is rebuilt automatically |
| P10 | Inference too slow on CPU | Default PyTorch settings | Inference mode and a background worker thread |
| P11 | Lesion detection is weak | Rule-based detector, no learned model | Reported honestly against a random baseline instead of hidden |
| P12 | The lesion evaluation script was lost | Overwritten by mistake during development | Rebuilt from its compiled copy; re-run gave identical detector results |
| P13 | The Docker build stalled locally | Slow PyTorch download | Built on GitHub, later locally |
| P14 | The container refused to start | No strong secret key set; that is the intended safety check | Separate `.env.docker` file with a generated key |
| P15 | The GitHub Pages deploy failed | Pages was not enabled in the repo settings | Enabled with GitHub Actions as the source |
| P16 | Free hosting could not run the backend | 1 GB of memory needed, 512 MB offered | Frontend hosted for free; backend kept local for now |
| P17 | The dashboard said "no trained checkpoint" | The text predated training | Now reads the real evaluation file |
| P18 | The case list filled with fake cases | Tests wrote into the real database | Tests use a temporary database; 288 test cases removed |
| P19 | The first UI looked wrong (dark, cluttered) | Design did not match the references | Rebuilt in a light editorial style with the brand greens |

---

## 9. Honest limits (say these before you are asked)

- **2D only,** X-ray angiograms only. CT images are accepted but the model was never trained on them.
- **Not tuned:** the 0.45 mask threshold and the +/-12 window are design choices.
- **Weak precision:** lesion precision is about 0.20, so most flagged lesions are false alarms.
- **Grades not validated:** the narrowing % and CAD-RADS grade have no reference to check against.
- **Baselines untrained:** only the Attention U-Net was trained, so there is no accuracy comparison between models.
- **No clinical validation** of any kind.

---

## 10. Questions you may be asked

**Why Attention U-Net and not a plain U-Net?**
Attention gates suppress background on the skip connections, which helps with thin vessels on cluttered X-rays. The plain U-Net was not trained, so the difference was not measured.

**Why is Dice higher than IoU?**
Dice counts the overlap twice, so for the same masks it is always at least as high. Both say the same thing on different scales.

**Your pixel accuracy is 98%. Isn't the model nearly perfect?**
No. Most pixels are background, so an empty mask would score high too. Dice 0.73 is the honest measure.

**How do you know the lesion detector does anything?**
It beats random placement on the same vessels, and the 95% confidence interval of that gain is 0.042 to 0.071 F1, which excludes zero. The gain is real but small.

**Why choose settings on validation and not test?**
Tuning on the test set would make the test numbers optimistic. The test set was used once.

**Why 85th percentile and +/-12 points?**
The window follows normal tapering, and the 85th percentile reflects the healthy wall while ignoring the narrow spot itself. These were reasoned, not tuned, and tuning them is future work.

**Why can't you report specificity for lesions?**
Every ARCADE stenosis image has a lesion, so there are no healthy images to test false alarms on.

**Can this be used on patients?**
No. It is a research prototype without clinical validation.

**What would you do next?**
- A learned lesion detector trained on the ARCADE boxes, to raise precision.
- Labelling each artery, to support CAD-RADS 4B.
- Tuning the threshold and window.
- Training the baselines.
- Validating on data with measured narrowing.

---

## 11. How to reproduce everything

```bash
python -m scripts.evaluate_arcade --zip arcade.zip --split test       # segmentation scores
python -m scripts.sweep_stenosis --zip arcade.zip --split val         # choose detector settings
python -m scripts.evaluate_stenosis --zip arcade.zip --split test --threshold 25 --top-k 5
python -m scripts.build_showcase --count 4                            # landing-page images
python -m pytest tests -q                                             # 45 tests
python run_local.py                                                   # app at http://127.0.0.1:8000
```

A note on authorship: the code, evaluations and documents were produced with an AI coding assistant working under the student's direction and review. State this the way your programme requires.
