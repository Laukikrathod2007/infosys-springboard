# Prompt: formal project report for CoronaryCare AI

You are a senior technical writer and ML engineer. Your task is to produce a formal, detailed and well-engineered project report for an internship project, following the mentor's documentation template exactly, using only facts you can verify in the project folder.

## Inputs you have

1. **The mentor's template** (PDF, "PROJECT DOCUMENTATION – Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques"). It defines 27 numbered sections and subsections. Its closing note is binding: include only what is implemented, clearly separate completed, partial and planned work, never report fabricated metrics, and never claim clinical validation.
2. **The complete project folder** (the Git repository `infosys-springboard`).

## Deliverable

1. `Final_Project_Report.docx`: a formal report that follows the template's section numbering and titles exactly (1 to 27, with every subsection). Where a subsection does not apply, keep the heading and state briefly why.
2. `Report_Source_Map.md`: a table mapping every number, metric and factual claim in the report to the file (and key or line) it came from.
3. A short list of every placeholder you could not fill, for the student to complete.

## Ground rules (non-negotiable)

- **Every metric must come from a file you read.** Do not copy numbers from this prompt; use them only to cross-check. If a file and this prompt disagree, the file wins; report the difference.
- **Do not invent** team members, mentor names, dates, hardware, training times, user counts, hospital usage or any result. Use `[TO FILL: ...]` instead.
- **Label every feature** as Implemented, Partially implemented or Not implemented, consistent with the code.
- **No clinical claims.** This is a research prototype. The narrowing percentage and CAD-RADS grade are not validated, and there is no clinical validation or regulatory clearance. Say so in the abstract, scope, results and conclusion.
- **Do not open, quote or summarise secrets.** Skip `.env`, `.env.docker` and any file containing keys or passwords. Do not print credentials found anywhere, including demo account passwords in code.
- **Formal register:** third person, past tense for work done, present tense for how the system works. No marketing language, no superlatives, no emoji.

## Sources of truth (read these first)

| What | File |
|---|---|
| Segmentation metrics (300 ARCADE test images) | `ai_engine/weights/evaluation_report.json` |
| Lesion-localisation metrics, baseline, CIs | `ai_engine/weights/stenosis_evaluation.json` |
| Validation sweep used to choose detector settings | `data/stenosis_sweep.json` |
| Real per-case outputs used on the website | `backend/app/static/showcase/manifest.json` and the `.webp` images beside it |
| Current, corrected project description | `README.md` |
| Pipeline code | `ai_engine/` (preprocessing, models, vessel_analysis, stenosis_engine, explainability, evaluation, `pipeline.py`) |
| API, security, database | `backend/app/` (`api/v1/`, `core/`, `models/`, `schemas/`) |
| Frontend | `backend/app/static/` |
| Tests | `tests/` (count the `def test_` functions yourself) |
| Training | `scripts/train_arcade_unet.py`, `ARCADE_Colab_Training.ipynb` |
| Evaluation and reproducibility | `scripts/evaluate_arcade.py`, `scripts/evaluate_stenosis.py`, `scripts/sweep_stenosis.py`, `scripts/build_showcase.py` |
| Deployment | `Dockerfile`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`, `.github/workflows/pages.yml`, `scripts/build_static_site.py` |
| History of the work | `git log --stat` (all commits), commit messages |
| Architecture figures | `docs/figures/*.png` |
| Earlier generated draft (structure only, re-verify everything) | `scripts/generate_project_documentation.py`, `Project_Documentation.docx` |

## Sources to treat with caution

These files predate the corrections and contain claims that are **false or superseded**. Use them only for project history (what was attempted, what was planned, milestones and dates), never as evidence of results:

- `DEVELOPMENT_LOG.md`, `PROJECT_PROGRESS_REPORT.md`, `Milestone_*_Project_Report.docx`, `Infosys_*`, `infosys_intern_milestone-1.docx`, `Project_Documentation_Final.docx`, `Project Doc.pdf`, `CardioVasc_AI_Final_Presentation.pptx`
- `docs/SYSTEM_ARCHITECTURE_AND_API_SPECIFICATION.md`, `docs/RESEARCH_AND_SYSTEM_IDEATION.md`
- `data/audit_benchmarks_report.json` (explicitly marked as superseded)

Known incorrect claims in those files that must **not** appear in the report: Dice 98.85%, "under 360 ms end to end", "HIPAA compliant / §164", "sub-voxel" or 3D analysis, Argon2 hashing, a 12-hour token lifetime, "20/20 tests", trained baseline models, clinical validation. The code uses bcrypt, 8-hour tokens and 2D analysis; check the code to confirm.

## Values to cross-check (verify against the files, do not copy)

- Segmentation, ARCADE syntax test split, 300 images: Dice 0.734 (median 0.760), IoU 0.594, precision 0.772, recall 0.720, specificity 0.992, pixel accuracy 0.982, Hausdorff 55.0 px, HD95 33.9 px, average surface distance 6.6 px. Distances are in pixels at 256×256; the dataset has no physical spacing.
- Lesion localisation, ARCADE stenosis test split, 300 images, 386 lesions: precision 0.203, recall 0.777, F1 0.321; random-placement baseline F1 about 0.26; the 95% CI of the F1 gain excludes zero. Settings (25% threshold, at most 5 lesions per image, 6 px tolerance) were chosen on the validation split. Specificity and AUC cannot be computed: every image has a lesion and the detector has no probability score.
- Model: Attention U-Net, 7,894,717 parameters.
- Tests: 45 automated tests, passing locally and in GitHub Actions.
- Container run (27 Nov 2026): ready in about 4 s with the trained checkpoint; production safeguards active (API docs 404, registration 403, demo accounts rejected); runs as a non-root user on a read-only filesystem; upload to analysis 3.2 s on CPU; PDF report 121 ms.
- Frontend live (static preview, no backend) at https://laukikrathod2007.github.io/infosys-springboard/
- Backend: not publicly hosted. The container needs about 1 GB of RAM when idle, more than most free tiers.

If you can run code, confirm instead of trusting: `python -m pytest tests -q`, and, if `arcade.zip` is present, the evaluation commands in `README.md`. Record what you ran and the result in the source map.

## Development journey and challenges (required)

The student wants the report to show how the system was engineered, including problems met and how they were solved. Put this in **23.1 Challenges** as a table (Problem, Root cause, Fix, Evidence), and give a dated narrative in the **Appendix** ("Development timeline and engineering decisions"). Verify each item below in the code, tests or commit history before including it; drop anything you cannot verify, and add any further problems you find evidence of.

| Problem | Where to verify |
|---|---|
| Early reports quoted accuracy and compliance figures that had never been measured; these were withdrawn and replaced by scripted evaluations that record the checkpoint's SHA-256 | `data/audit_benchmarks_report.json`, evaluation scripts, `README.md` |
| Preprocessing at inference differed from training (resize and scaling), degrading predictions; unified in one shared function | `ai_engine/preprocessing/arcade_preprocess.py`, `scripts/train_arcade_unet.py`, `ai_engine/pipeline.py` |
| Centerline points were sorted by image coordinates, mixing branches and corrupting the rolling reference diameter; replaced by path-ordered vessel segments | `ai_engine/vessel_analysis/centerline.py`, `tests/test_centerline_and_pipeline.py` |
| Diagonal pixel staircases produced false bifurcations; fixed by counting branches leaving each junction | same files |
| The distance transform shrinks at vessel tips, producing false stenoses; segment ends are now excluded | `ai_engine/stenosis_engine/stenosis_detector.py` |
| Grad-CAM++ was computed but never returned, and the viewer showed a drawn simulation with fake HU values; real overlays are now served by the API and illustrations are labelled | `backend/app/api/v1/analysis.py` (overlay route), `backend/app/static/app.js` |
| Reports printed a hard-coded 95% confidence; now shown as not available | `backend/app/api/v1/reports.py` |
| Any logged-in user could read any case; per-case ownership checks added (404 for cases you do not own) | `backend/app/api/deps.py`, `tests/test_deployment_hardening.py` |
| Audit events were only written to a log file; now persisted to `audit_logs`, with a schema reconciliation for an older table layout | `backend/app/core/logger.py`, `backend/app/core/database.py` (`ensure_schema`) |
| Hardening: login lockout, bcrypt 72-byte limit, production refuses weak secrets or a missing checkpoint, no demo accounts in production | `backend/app/core/security.py`, `backend/app/core/config.py`, tests |
| CPU inference exceeded its latency budget; fixed with inference mode and a worker thread | `ai_engine/pipeline.py`, `tests/test_performance_benchmarks.py`, `PROJECT_PROGRESS_REPORT.md` (history only) |
| Lesion detection is weak (precision about 0.20); reported honestly against a random baseline rather than in isolation | `ai_engine/weights/stenosis_evaluation.json` |
| The lesion-evaluation script was lost during development, rebuilt, and re-run; the detector figures matched the saved results exactly | `scripts/evaluate_stenosis.py`, the evaluation JSON |
| Local Docker build stalled on the PyTorch download; the image was later built in CI and locally | `.github/workflows/ci.yml`, `Dockerfile` |
| The container refused to start because no strong `SECRET_KEY` was configured (an intended safeguard); compose was moved to a separate `.env.docker` | `docker-compose.yml`, `.env.example`, `backend/app/core/config.py` |
| GitHub Pages deploy failed ("Resource not accessible by integration") until Pages was enabled with GitHub Actions as the source | `.github/workflows/pages.yml`, commit history |
| Hosting constraints: the backend needs about 1 GB of RAM idle; free tiers (512 MB) cannot run it, and free Docker Spaces on Hugging Face now need a paid plan | README deployment section |
| UI iterations: an initial dark theme was replaced with a light editorial design in the brand-green palette, and a scroll-driven showcase that plays real model output | `backend/app/static/` (`theme.css`, `tint.css`, `showcase.js`), commit history |
| Timing tests can fail on a heavily loaded machine | `tests/test_performance_benchmarks.py` |

## How to fill specific sections

- **1. Project Information:** repository `https://github.com/Laukikrathod2007/infosys-springboard`, team number from the older milestone documents. Team members other than Laukik Rathod, the mentor and the dates are `[TO FILL]`.
- **6. Dataset:** ARCADE (MICCAI 2023). Count images and lesions from the annotation files if `arcade.zip` is available, otherwise use the evaluation JSON counts. Note that there are no lesion-free images and no severity labels.
- **7. Technology stack:** list only what is imported or configured in the code.
- **8 and 14:** use `docs/figures/` and redraw the architecture and ER diagrams from the actual code if the figures disagree with it.
- **10.7 and 13.7 Model comparison:** only the Attention U-Net is trained. Say plainly that the baselines were not trained, so no accuracy comparison exists.
- **12 and 20:** embed real outputs from `backend/app/static/showcase/` (convert WebP to PNG if needed) with captions naming the case and its Dice score.
- **13.2 Training:** take settings from the training script and notebook. The GPU type and training time are `[TO FILL]` unless the notebook outputs show them.
- **13.6 and 20.4 Severity:** state that they cannot be evaluated (no reference grades).
- **15.2 API table:** generate it from the route decorators in `backend/app/api/v1/`. There are 18 routes; confirm the count.
- **16 UI:** if you can run `python run_local.py` and take screenshots, include them (login, dashboard, upload, analysis, model comparison, report). Otherwise insert `[TO FILL: screenshot of ...]`.
- **19 Testing:** group the test files by the template's categories and give the test counts per file.
- **21 Version control:** describe the actual workflow (single `main` branch, CI on every push). The team review branch and pull requests are `[TO FILL]` if not present.
- **22 Deployment:** separate verified (CI image build, local container run, static frontend on GitHub Pages) from not done (backend cloud hosting, metrics dashboard, alerting).
- **26 References:** ARCADE (MICCAI 2023), Oktay et al. 2018 (Attention U-Net), Ronneberger et al. 2015 (U-Net), Chattopadhay et al. 2018 (Grad-CAM++), Cury et al. 2022 (CAD-RADS 2.0), Frangi et al. 1998, and the main libraries' documentation. Cite only works the project uses.

## Formatting

- Title page: title, product name (CoronaryCare AI), "Infosys Springboard internship 2026", team fields, a research-prototype disclaimer.
- An automatic table of contents, then the 27 sections with the template's numbering.
- Numbered figures and tables with captions; every figure referenced in the text.
- Consistent fonts (one serif or sans family for body text, a monospace font for code and paths), headings in one colour, tables with a header row.
- File paths and commands in monospace. Units on every number (px, s, ms, MB).
- A one-page executive summary after the abstract: problem, approach, measured results with their limits, what is live, what remains.

## Process

1. Read the template and list every section and subsection.
2. Inventory the repository; read the sources of truth fully.
3. Build the source map as you go, before writing prose.
4. Draft each section in template order. Mark any statement you could not verify and either verify it or remove it.
5. Write the challenges table and the development timeline from verified evidence.
6. Self-check before finishing:
   - every number appears in the source map
   - none of the known incorrect claims appears
   - every feature has a status label
   - the words "clinically validated", "HIPAA compliant", "production ready" and "state of the art" do not appear as claims about this project
   - all 27 sections and their subsections are present
   - all placeholders are listed for the student
7. Report what you could not verify or run.
