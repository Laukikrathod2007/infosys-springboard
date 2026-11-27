<div align="center">

# CoronaryCare AI

**Coronary artery segmentation and stenosis decision support, with explanations you can check.**

Upload an angiogram. The model segments the vessels, the pipeline traces each one, measures the narrowing, and maps the worst lesion to a CAD-RADS™ 2.0 grade. A Grad-CAM++ map shows where the network looked.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.x-EE4C2C?logo=pytorch&logoColor=white)
![Tests](https://img.shields.io/badge/tests-45%20passing-2E7D5B)
![Dice](https://img.shields.io/badge/Dice-0.734%20(ARCADE%20test)-235347)
![Status](https://img.shields.io/badge/status-research%20prototype-E0A33A)

[Results](#measured-results) · [Quickstart](#quickstart) · [How it works](#how-it-works) · [API](#api-reference) · [Deploy](#deployment) · [Limitations](#limitations-and-roadmap)

</div>

> **Research prototype. Not for diagnosis or patient care.**
> The model is measured on a public dataset of 2D X-ray angiograms. The stenosis grade has not been validated against clinician reads, and no regulatory clearance exists.

---

## What you get

| | |
|---|---|
| **Segmentation** | Attention U-Net trained on ARCADE, with the same preprocessing at training and inference time |
| **Vessel tracing** | Skeleton split into ordered vessel segments, bifurcation detection, lumen diameter along each segment |
| **Grading** | Narrowing against a rolling reference diameter, mapped to CAD-RADS™ 2.0 |
| **Explainability** | Real Grad-CAM++ heatmap and segmentation overlay returned by the API, not drawings |
| **Reports** | PDF, CSV and JSON export per case |
| **Workstation** | Web UI for upload, analysis, case list, model comparison and exports |
| **Access control** | JWT login, four roles, per-case ownership, login lockout, audit table |
| **Ops** | Docker image, compose file, health probes, CI that lints, tests and builds |

## Real output

Every image below is produced by the trained checkpoint on an ARCADE **test** image the model never saw in training (`scripts/build_showcase.py`).

| Raw angiogram | Segmentation | Centerline and lesion |
|:---:|:---:|:---:|
| <img src="backend/app/static/showcase/case1_1_raw.webp" width="230" alt="Raw angiogram"> | <img src="backend/app/static/showcase/case1_3_mask.webp" width="230" alt="Vessel segmentation"> | <img src="backend/app/static/showcase/case1_4_trace.webp" width="230" alt="Centerline with lesion circled"> |

| Grad-CAM++ attention | Model vs. expert mask |
|:---:|:---:|
| <img src="backend/app/static/showcase/case1_5_cam.webp" width="230" alt="Grad-CAM++ attention map"> | <img src="backend/app/static/showcase/case1_6_compare.webp" width="230" alt="Comparison with expert mask"> |

In the comparison, green is where model and expert agree, mint is vessel only the model found, and amber is vessel the model missed.

The landing page plays this sequence as a scroll-driven showcase.

---

## Measured results

Attention U-Net evaluated on the held-out **test split of the ARCADE "syntax" task** (MICCAI 2023, X-ray coronary angiography), 300 images.

### Segmentation

| Metric (mean over images) | Value |
|---|---|
| **Dice** | **0.734** (median 0.760, SD 0.127) |
| **IoU** | **0.594** |
| Precision | 0.772 |
| Recall | 0.720 |
| Specificity | 0.992 |
| Pixel accuracy | 0.982 |
| Hausdorff / HD95 | 55.0 / 33.9 px |
| Average surface distance | 6.6 px |

Distances are in pixels at 256×256 (ARCADE has no mm spacing). Specificity and pixel accuracy are high mostly because background dominates each image; Dice and IoU are the informative figures.

### Lesion localisation

ARCADE **stenosis** task, test split: 300 images, 386 labelled lesions. Settings (25% narrowing threshold, at most 5 lesions per image, 6 px match tolerance) were chosen on the validation split, then applied once to the test split. The baseline puts the same number of lesions at random points on the same centerlines.

| | Detector | 95% CI | Random baseline |
|---|---|---|---|
| Precision | 0.203 | 0.191–0.215 | 0.167 |
| Recall | 0.777 | 0.738–0.814 | 0.639 |
| F1 | 0.321 | 0.304–0.339 | 0.264 |

The detector beats chance by 0.042–0.071 F1 (95% CI), a real but small margin. **About four in five reported lesions are false positives.** Specificity and AUC cannot be measured, because every image contains a lesion and the detector has no probability score.

Reproduce both:

```bash
python -m scripts.evaluate_arcade --zip arcade.zip --split test
python -m scripts.sweep_stenosis --zip arcade.zip --split val
python -m scripts.evaluate_stenosis --zip arcade.zip --split test --threshold 25 --top-k 5
```

Reports are written to `ai_engine/weights/evaluation_report.json` and `stenosis_evaluation.json` with the checkpoint's SHA-256, so a figure can be traced to the exact weights. `/api/v1/health` serves the segmentation summary.

**What these numbers do not show.** The stenosis percentage and the CAD-RADS grade are not validated: ARCADE contains no measured percentages or grades. There is no clinical validation.

---

## How it works

```mermaid
flowchart LR
    A[Upload<br/>DICOM · NIfTI · PNG · NPY] --> B[Prepare<br/>resize 256, scale 0-1]
    B --> C[Segment<br/>Attention U-Net]
    C --> D[Clean<br/>threshold 0.45,<br/>drop specks]
    D --> E[Trace<br/>skeleton to ordered<br/>vessel segments]
    E --> F[Measure<br/>diameter along<br/>each segment]
    F --> G[Grade<br/>CAD-RADS 2.0]
    C --> H[Explain<br/>Grad-CAM++]
    G --> I[Report<br/>PDF · CSV · JSON]
    H --> I
```

1. **Ingest.** DICOM, NIfTI, PNG or NumPy. DICOM header identifiers and private tags are removed before storage. Burned-in pixel text is not detected.
2. **Prepare.** The image is resized to 256×256 and scaled to [0, 1], the same transform used in training (`ai_engine/preprocessing/arcade_preprocess.py`).
3. **Segment.** An Attention U-Net outputs a probability map. Pixels above 0.45 form the mask, and connected components under 30 pixels are removed.
4. **Trace.** The mask is skeletonized and split into ordered vessel segments, longest path first. Real bifurcations are found by counting the branches that leave a junction, so diagonal pixel staircases are not miscounted.
5. **Measure.** A distance transform gives the lumen radius at every centerline point. Diameters are reported in mm only when the image carries pixel spacing; otherwise the API labels them `uncalibrated`.
6. **Grade.** Inside each segment, narrowing is compared against a rolling reference:

   ```
   stenosis % = (D_ref − D_local) / D_ref × 100
   D_ref      = 85th percentile of the local diameter window (±12 points, same segment)
   ```

   Segment tips are ignored because the distance transform shrinks there. Lesions above 25% are reported; the worst one sets the case grade.
7. **Explain.** Grad-CAM++ on the last decoder block yields an attention map, saved next to a segmentation overlay.

### CAD-RADS™ 2.0 mapping

| Narrowing | Grade | Severity |
|---|---|---|
| 0% | 0 | Normal |
| 1–24% | 1 | Minimal |
| 25–49% | 2 | Mild |
| 50–69% | 3 | Moderate |
| 70–99% | 4A | Severe |
| 100% | 5 | Occluded |

Grade 4B (left main or three-vessel disease) is **never assigned**, because vessels are not labelled individually.

### Architecture

```mermaid
flowchart TB
    UI[Web workstation<br/>HTML · CSS · JS] --> API
    subgraph API[FastAPI service]
        AUTH[JWT auth · roles · lockout]
        CASES[Cases · upload limits]
        ANALYSIS[Analysis · overlays]
        REPORTS[Reports · audit]
    end
    ANALYSIS --> ENGINE
    subgraph ENGINE[ai_engine]
        PRE[Preprocessing]
        NET[Attention U-Net]
        TRACE[Centerline · stenosis]
        XAI[Grad-CAM++]
    end
    AUTH --> AUTHDB[(auth_users.db<br/>credentials only)]
    CASES --> CLINDB[(artery_platform.db<br/>cases · findings · audit)]
    ANALYSIS --> CLINDB
    REPORTS --> CLINDB
```

Credentials and clinical records live in separate databases. SQLite is the default; PostgreSQL works through `DATABASE_URL`.

---

## Quickstart

**Requirements:** Python 3.11. A GPU is not required; inference takes about 0.6 s per image on CPU.

```bash
git clone https://github.com/Laukikrathod2007/infosys-springboard.git
cd infosys-springboard

pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt

cp .env.example .env
# set MODEL_WEIGHTS_PATH=ai_engine/weights/attention_unet_arcade.pth in .env

python run_local.py
```

Open **http://127.0.0.1:8000**. In development the launcher seeds three demo accounts and prints them in the terminal. Interactive API docs are at `/api/v1/docs`.

> **Without `MODEL_WEIGHTS_PATH`, the model runs untrained** and `/api/v1/health` reports `DEMO_UNTRAINED`. Set it for any meaningful output.

### First analysis

1. Sign in as the radiologist demo account (only radiologists and admins can upload).
2. **New case**, choose an angiogram, **Upload**.
3. Select the case, then **Run analysis**.
4. Review the segmentation and Grad-CAM++ panels, then export PDF, CSV or JSON.

Sample images are in `data/demo_images/`.

### Run the tests

```bash
python -m pytest tests -q      # 45 tests
python -m ruff check .         # lint
```

---

## Configuration

Settings come from environment variables or `.env` (template: `.env.example`).

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | `development`, `test` or `production` |
| `SECRET_KEY` | random per start | JWT signing key. **Required in production**, 32+ characters |
| `MODEL_WEIGHTS_PATH` | none | Path to the trained checkpoint. **Required in production** |
| `BOOTSTRAP_ADMIN_EMAIL` / `_PASSWORD` | none | First administrator outside development. Password 12+ characters |
| `ALLOW_PUBLIC_REGISTRATION` | on in dev, off in prod | Self-registration creates `medical_researcher` accounts only |
| `ENABLE_API_DOCS` | on in dev, off in prod | Swagger and ReDoc |
| `DATABASE_URL` | SQLite file | Clinical database |
| `AUTH_DATABASE_URL` | SQLite file | Credentials database |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 480 | Session length |
| `LOGIN_MAX_FAILURES` / `LOGIN_LOCKOUT_SECONDS` | 5 / 300 | Login throttle |
| `MAX_UPLOAD_SIZE_BYTES` | 104857600 | Upload cap (100 MB) |
| `BACKEND_CORS_ORIGINS` | localhost origins | Allowed browser origins (JSON list) |

---

## API reference

Base path `/api/v1`. All routes except health and login require `Authorization: Bearer <token>`.

| Method | Route | Roles | Purpose |
|---|---|---|---|
| `GET` | `/health` | public | Status, device, checkpoint state, measured performance |
| `GET` | `/health/live` | public | Liveness probe |
| `GET` | `/health/ready` | public | Readiness probe (both databases reachable) |
| `POST` | `/auth/login` | public | JSON or form login, returns a bearer token |
| `POST` | `/auth/register` | public, if enabled | Create a `medical_researcher` account |
| `GET` | `/auth/me` | any | Current user |
| `POST` | `/cases/upload` | radiologist, admin | Upload an image and create a case |
| `GET` | `/cases` | any | List cases visible to you |
| `GET` | `/cases/{case_uid}` | any, owner or cross-case role | Case details |
| `POST` | `/analysis/run/{case_uid}` | radiologist, researcher, admin | Run the pipeline |
| `GET` | `/analysis/case/{case_uid}` | any, with access | Latest analysis |
| `GET` | `/analysis/overlay/{case_uid}/{kind}` | any, with access | PNG, `kind` is `segmentation` or `gradcam` |
| `GET` | `/analysis/comparison` | any | Model comparison matrix |
| `POST` | `/analysis/compare-live/{case_uid}` | any, with access | Side-by-side latency on a case |
| `GET` | `/reports/{pdf,csv,json}/{case_uid}` | any, with access | Export a report |

```bash
TOKEN=$(curl -s localhost:8000/api/v1/auth/login \
  -H 'content-type: application/json' \
  -d '{"email":"<email>","password":"<password>"}' | jq -r .access_token)

curl -s -H "Authorization: Bearer $TOKEN" -F patient_id=ANON-001 -F file=@scan.png \
  localhost:8000/api/v1/cases/upload

curl -s -X POST -H "Authorization: Bearer $TOKEN" localhost:8000/api/v1/analysis/run/CASE-XXXXXXXX
```

### Roles

| Role | Upload | Run analysis | Read cases | Reports |
|---|:---:|:---:|---|:---:|
| `radiologist` | yes | yes | own cases | yes |
| `medical_researcher` | no | yes | all cases | yes |
| `data_scientist` | no | no | all cases | yes |
| `admin` | yes | yes | all cases | yes |

A radiologist asking for someone else's case gets `404`, not `403`, so case IDs cannot be probed.

---

## Security

- bcrypt password hashing, passwords over 72 bytes rejected instead of truncated
- JWT sessions with an 8-hour default lifetime
- Login lockout after 5 failures, per process (behind several workers the effective limit is higher; use a shared store or an edge rate limiter for stricter guarantees)
- Role checks on every route and per-case ownership checks
- Audit events for login, upload, analysis and export are written to the `audit_logs` table and to a log file
- Upload allow-list (`.dcm`, `.nii`, `.nii.gz`, `.npy`, `.png`), streaming size limit, `allow_pickle=False` for NumPy
- DICOM header pseudonymization on upload
- Security headers, request IDs, HSTS in production
- Production refuses to start without an explicit `SECRET_KEY` and a model checkpoint, creates no demo accounts, and turns off public registration and API docs
- PDF text is escaped and CSV cells are protected against formula injection

**Not covered:** burned-in text in DICOM pixels, an external security audit, privacy certification, and Google sign-in (the route returns `501` until server-side token verification exists).

---

## Deployment

```bash
cp .env.example .env.docker
# set SECRET_KEY (32+ chars), BOOTSTRAP_ADMIN_EMAIL, BOOTSTRAP_ADMIN_PASSWORD
docker compose up --build        # http://localhost:8000
```

- The image runs `gunicorn` with Uvicorn workers as an unprivileged user, on a read-only filesystem with state in volumes.
- Put a TLS-terminating reverse proxy in front for any public deployment. The app sends HSTS but does not terminate TLS.
- SQLite suits one instance. For several, point `DATABASE_URL` and `AUTH_DATABASE_URL` at PostgreSQL and add Alembic migrations.
- The 30 MB checkpoint is part of the repository; consider Git LFS before committing new weights.
- CI (`.github/workflows/ci.yml`) lints, runs the tests, audits dependencies and builds the image.

> **Verified:** the image builds in GitHub Actions and was run locally with `docker compose up` on 27 Nov 2026. Against the running container: ready in about 4 s with the trained checkpoint, docs and registration closed, demo accounts rejected, upload → analysis in 3.2 s, overlays and PDF/CSV/JSON reports served, non-root user on a read-only filesystem.

---

## Project structure

```
ai_engine/
  preprocessing/     DICOM loader and de-identification, shared model-input transform
  models/            Attention U-Net
  vessel_analysis/   skeleton, ordered segments, bifurcations, diameters
  stenosis_engine/   rolling-reference stenosis and CAD-RADS mapping
  explainability/    Grad-CAM++
  evaluation/        Dice, IoU, Hausdorff, model comparison
  weights/           checkpoint and evaluation report
  pipeline.py        end-to-end orchestration
backend/app/
  api/v1/            auth, cases, analysis, reports, health
  core/              settings, security, database, logging
  models/ schemas/   SQLAlchemy models and Pydantic schemas
  static/            web workstation and showcase assets
scripts/
  train_arcade_unet.py     train on ARCADE
  evaluate_arcade.py       measure Dice and IoU on a split
  build_showcase.py        render the landing-page frames from real model output
tests/               45 tests: API, security, access control, centerline, pipeline
docs/                architecture and research notes
```

## Retrain and re-evaluate

```bash
python scripts/train_arcade_unet.py --data-dir <arcade/syntax> --epochs 25
python -m scripts.evaluate_arcade --zip arcade.zip --split test
python -m scripts.build_showcase --count 4        # refresh the landing-page frames
```

`ARCADE_Colab_Training.ipynb` runs the same training on a free Colab GPU.

---

## Limitations and roadmap

**Known limits**

- 2D only, one image per case.
- Trained on X-ray angiograms. CT slices are accepted by the loader, but they are outside the training distribution, so treat results on CT as unvalidated.
- No per-vessel labelling (LAD, LCx, RCA), so grade 4B is never assigned.
- The reference diameter is a heuristic and has not been checked against clinician measurements.
- Mean Dice 0.734 means some vessels are missed or over-segmented; the model-vs-expert panel shows where.
- Login lockout is per process.

**Roadmap**

- [x] Lesion-level validation against the ARCADE stenosis annotations (F1 0.321 vs 0.264 random)
- [ ] Learned stenosis detector to raise precision above 0.20
- [ ] Vessel labelling and left-main detection
- [ ] 3D / multi-slice support
- [ ] Lockfile and pinned dependencies
- [ ] Server-side OIDC sign-in
- [ ] Shared-store rate limiting
- [ ] Load testing and an external security review

---

## FAQ

**Can this be used on patients?** No. It is a research prototype.

**Where does the 0.734 Dice come from?** From 300 ARCADE test images not used in training, via `scripts/evaluate_arcade.py`.

**Is the animated hero a model output?** The hero diagram and the slider sandbox are illustrations and are labelled as such. The scroll showcase and the workstation overlays are real model output.

**Why is the first run showing "untrained"?** `MODEL_WEIGHTS_PATH` is not set. See [Quickstart](#quickstart).

**How is patient data handled?** DICOM header identifiers are stripped on upload, credentials sit in a separate database, and access is limited by role and case owner. This is pseudonymization, not certified de-identification.

---

## Responsible use

This software is investigational. It must not guide diagnosis, treatment or any clinical decision. Every output requires review by a qualified clinician, and any real-world use needs its own validation, privacy assessment and regulatory review.

## Contributing

Issues and pull requests are welcome. Before opening one, run `python -m ruff check .` and `python -m pytest tests -q`. Add a test for any behaviour you change.

## License

No license has been chosen yet. Until one is added, all rights are reserved. If you plan to share or reuse this code, add a `LICENSE` file first (MIT or Apache-2.0 are common choices).

## Acknowledgements and references

- **ARCADE** dataset, MICCAI 2023: automatic region-based coronary artery disease diagnostics using X-ray angiography images.
- Oktay et al., *Attention U-Net: Learning Where to Look for the Pancreas*, MIDL 2018.
- Chattopadhay et al., *Grad-CAM++: Generalized Gradient-based Visual Explanations for Deep Convolutional Networks*, WACV 2018.
- Cury et al., *CAD-RADS™ 2.0 – 2022 Coronary Artery Disease Reporting and Data System*, JACC Cardiovasc Imaging / J Cardiovasc Comput Tomogr.

Built during the Infosys Springboard internship, 2026. CAD-RADS™ is a trademark of its respective owners.
