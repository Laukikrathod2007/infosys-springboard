# Report source map

This map ties the report’s factual claims and metrics to repository evidence. Attribution of implementation and report authorship to Laukik Rathod reflects the author’s declaration; Git history does not provide complete per-person contribution attribution. Commands below were executed on 27 November 2026 unless noted. Secret-bearing `.env` and `.env.docker` were not opened.

| Report location / claims | Evidence source | Verification / notes |
|---|---|---|
| 1, 3.4, 21.1, 21.3 | `git remote -v`; `git log --date=short --pretty=format` | Origin URL; five inspected commits dated 26–27 Nov 2026. Team details absent. |
| 2, 5, 10–13, 16–18, 22–25 | `README.md` | Current project description, explicit research-only status, features, limitations and deployment notes. |
| 6.1–6.5 dataset counts | `arcade.zip` annotation JSON in `syntax/{train,val,test}` and `stenosis/{train,val,test}` | Enumerated archive entries without unpacking: syntax 1000/200/300 images and 4976/1168/1672 annotations; stenosis 1000/200/300 and 1625/406/386. |
| 9.3–9.5, 10.3, 13.1 | `ai_engine/preprocessing/arcade_preprocess.py`; `scripts/train_arcade_unet.py` | Shared grayscale/uint8/resize/normalize preprocessing; training defaults and augmentation/loss/schedule. Training hardware/time not recorded. |
| 10.2 checkpoint and architecture | `ai_engine/models/attention_unet.py`; `ai_engine/weights/evaluation_report.json` | Attention U-Net; evaluation file records checkpoint path and SHA-256 `981ca890e6906a562a9e50c5fcec32b7fc1d1ea814932183b9b38ab7b4c1bc5f`. |
| 10.4–10.6, 11, 12 | `ai_engine/vessel_analysis/centerline.py`; `ai_engine/stenosis_engine/stenosis_detector.py`; `ai_engine/pipeline.py`; `backend/app/api/v1/analysis.py` | Ordered centerline segments, distance-transform profile, heuristic narrowing, endpoint handling, inference outputs and overlay routes. |
| 12.4 sample outputs | `backend/app/static/showcase/manifest.json` and adjacent `.webp` files | Manifest records four ARCADE test examples and segmentation scores. UI screenshots were not captured for this report. |
| 13.4, 20.1 segmentation metrics | `ai_engine/weights/evaluation_report.json`; command `py -m scripts.evaluate_arcade --zip arcade.zip --split test` | Re-run succeeded: 300 test images, mean Dice .7335, IoU .5936, precision .7723, recall .7202, specificity .9917, pixel accuracy .9815, HD 55.0445 px, HD95 33.8938 px, ASSD 6.5731 px. Checkpoint hash matched saved artifact. |
| 13.5 stenosis validation selection | `data/stenosis_sweep.json`; command `py -m scripts.sweep_stenosis --zip arcade.zip --split val` | Re-run selected 25% / top-5 as largest F1 gain over random among tested settings; validation had 200 images. |
| 13.5, 20.3 lesion metrics | `ai_engine/weights/stenosis_evaluation.json`; command `py -m scripts.evaluate_stenosis --zip arcade.zip --split test --threshold 25 --top-k 5` | Re-run: TP 300, FP 1181, FN 86; P .203, R .777, F1 .321; random F1 .264; detector-minus-baseline F1 CI [.042,.071]; 300 labeled images, 386 lesions. Every image has a label; specificity not measurable. |
| 7, 8, 14, 15, 18 | `backend/app/core/`, `backend/app/models/`, `backend/app/schemas/`, `backend/app/api/v1/` | Framework, database/security configuration, models/schemas and endpoint implementation. Do not infer certification from safeguards. |
| 15.2 API inventory | Route declarations under `backend/app/api/v1/` | Listed paths map to analysis, auth, cases, health and reports routers. `/auth/google` is present but returns unsupported. |
| 16, 17 | `backend/app/static/`; `backend/app/api/v1/reports.py` | UI assets and PDF/CSV/JSON on-demand routes. No scheduled report job found. |
| 19 tests | `tests/` and prior full local run transcript | 2 Dec 2026, default threading: 45 passed, 0 failed, 13 warnings, 69.6 s (`python -m pytest tests -q`). An earlier single-threaded run had 3 environment-related failures. |
| 20.5 system performance | `tests/test_performance_benchmarks.py` and above test run | Two timing budget failures observed. Do not state that all performance budgets pass. |
| 21, 22.3 deployment history | `.github/workflows/ci.yml`, `.github/workflows/pages.yml`, `Dockerfile`, `docker-compose.yml`, git history | CI, Pages workflow, container hardening/configuration inspected. Docker daemon independently unavailable; no new container run verified. |
| 22.4–22.6 live access | `README.md`, `.github/workflows/pages.yml`; attempted web open of listed Pages URL | Workflow exists; web tool could not access the URL. Live availability and public backend are not claimed as independently verified. |
| 23.1 engineering decisions | Files cited in challenge table and commits `dbd33b5`, `861122f`, `4add6e9`, `ea907e7` | Only included problems that were visible in current source/tests or commit history. |
| 19.2–19.7 test categorization | `tests/` test modules and CI workflow | API/integration/security/performance/model test code exists. Local aggregate run had failures; no independent browser E2E or penetration test was run for this report. |

## Evaluation commands and environment

Executed from repository root using `py` (Python 3.11 project environment) with `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1`. Segmentation evaluation and lesion evaluation completed successfully; validation sweep completed and selected threshold 25/top-5. These commands updated the corresponding JSON artifacts listed above.

The full pytest suite had previously been run as documented in the report; no second full run was made during this document-generation pass. Docker daemon reported no usable server during the deployment check. The attempt to open the Pages URL with the available web lookup returned inaccessible.
