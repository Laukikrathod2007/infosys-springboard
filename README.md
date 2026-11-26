# CardioVasc AI: Coronary Artery Segmentation and Stenosis Decision Support

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.x-EE4C2C.svg)](https://pytorch.org/)
[![Status](https://img.shields.io/badge/status-research%20prototype-247c72.svg)]()

> **Investigational research software. Not validated for diagnosis or patient care.**
> The measured results below describe 2D vessel segmentation on a public dataset only.

## Measured results

Attention U-Net trained on the ARCADE "syntax" task (MICCAI 2023, X-ray coronary angiography) and evaluated on its
held-out **test split of 300 images** with `python -m scripts.evaluate_arcade --zip arcade.zip --split test`.

| Metric (mean over images) | Value |
|---|---|
| Dice | **0.734** (median 0.760, SD 0.127) |
| IoU | **0.594** |
| Precision / Recall | 0.772 / 0.720 |

The full report with checkpoint SHA-256 is in `ai_engine/weights/evaluation_report.json` and is shown by `/api/v1/health`.

**What these numbers do not show.** They measure pixel overlap of the vessel mask. Stenosis percentage and CAD-RADS
grading have not been validated against reference stenosis measurements or clinician reads, and the images are 2D
angiographic projections, not CT volumes. There is no clinical validation.

## What it does

1. Upload a DICOM, NIfTI, NumPy or PNG image (header identifiers are stripped from DICOM files).
2. Segment the vessel tree with an Attention U-Net, using the same preprocessing as in training.
3. Skeletonize the mask and decompose it into **ordered vessel segments**; find bifurcations; measure lumen diameter
   with a distance transform. Diameters are in mm only when the image carries pixel spacing; otherwise the API marks
   them `uncalibrated`. Stenosis percentages are ratios and do not depend on calibration.
4. Compute stenosis against a rolling 85th-percentile reference diameter inside each segment, ignoring vessel tips,
   and map the worst lesion to a CAD-RADS 2.0 category.
5. Return real model outputs: a segmentation/centerline overlay and a Grad-CAM++ heatmap.
6. Export PDF, CSV and JSON reports.

Known limits: 2D only; one image per case; no per-vessel (LAD, LCx, RCA) labelling, so CAD-RADS 4B (left main) is never
assigned; the reference diameter is a heuristic.

The animated heart and the landing-page sandbox are illustrations, and are labelled as such in the UI.

## Security and operations

- bcrypt passwords, JWT sessions (8 h), login lockout after 5 failures (per process), 72-byte password limit.
- Roles: `radiologist` (upload, analyze own cases), `medical_researcher` (analyze and read all cases),
  `data_scientist` (read all cases), `admin`. Radiologists only see their own cases; other cases return 404.
- Audit events are written to the `audit_logs` table and to the log file.
- Security headers, request IDs, and HSTS in production. API docs and public registration are off in production.
- Production refuses to start without an explicit `SECRET_KEY` (32+ characters) and a model checkpoint, and creates no
  demo accounts. The first admin comes from `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD`.
- Probes: `/api/v1/health/live`, `/api/v1/health/ready`.

Not covered: DICOM burned-in text is not detected; the login lockout is per process; there is no external security
audit or privacy certification; Google sign-in is disabled until server-side token verification exists.

## Run locally

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
python run_local.py          # http://127.0.0.1:8000, demo accounts for development only
python -m pytest tests -q    # 45 tests
python -m ruff check .
```

## Deploy

```bash
cp .env.example .env         # set SECRET_KEY, BOOTSTRAP_ADMIN_EMAIL, BOOTSTRAP_ADMIN_PASSWORD
docker compose up --build    # http://localhost:8000
```

Put a TLS-terminating reverse proxy in front for any public deployment. SQLite is suitable for one instance; for
several instances, set `DATABASE_URL` / `AUTH_DATABASE_URL` to PostgreSQL (the `psycopg2-binary` package must be
added) and add Alembic migrations. The 30 MB checkpoint `ai_engine/weights/attention_unet_arcade.pth` is copied into the image with the
rest of `ai_engine/`, so keep it in the build context (consider Git LFS if you commit it). CI (`.github/workflows/ci.yml`) runs lint, tests, a dependency audit and a
Docker build.

The Docker image has been written but **not built or run in this workspace**: the build stalled on the network
download of PyTorch. The same configuration was exercised by starting the app directly with production settings.

## Retrain and re-evaluate

```bash
python scripts/train_arcade_unet.py --data-dir <arcade/syntax> --epochs 25
python -m scripts.evaluate_arcade --zip arcade.zip --split test
```

## Layout

```
ai_engine/   preprocessing, Attention U-Net, centerline, stenosis engine, Grad-CAM++, evaluation
backend/     FastAPI app: auth, cases, analysis, reports, health; static web UI
scripts/     training, evaluation, document generators
tests/       45 tests (API, security, access control, centerline, pipeline)
docs/        architecture and research notes (written earlier; the code in this README is authoritative)
```
