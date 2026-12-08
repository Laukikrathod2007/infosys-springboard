from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

# Exact template headings, including subsection numbering.
outline = [
('1','Project Information',[]),('2','Abstract',[]),
('3','Introduction',[('3.1','Background'),('3.2','Problem Statement'),('3.3','Objectives'),('3.4','Project Overview')]),
('4','Scope of the Project',[('4.1','In Scope'),('4.2','Out of Scope'),('4.3','Intended Use')]),
('5','Existing System and Proposed Solution',[('5.1','Existing System'),('5.2','Limitations of Existing System'),('5.3','Proposed Solution'),('5.4','Key Features')]),
('6','Dataset Description',[('6.1','Dataset Information'),('6.2','Dataset Characteristics'),('6.3','Dataset Annotations'),('6.4','Data Distribution'),('6.5','Dataset Limitations')]),
('7','Technology Stack',[]),
('8','System Architecture',[('8.1','High-Level Architecture'),('8.2','Architecture Description'),('8.3','System Modules'),('8.4','Data Flow')]),
('9','Medical Image Upload and Preprocessing',[('9.1','Image Upload'),('9.2','Image Validation'),('9.3','Image Preprocessing'),('9.4','Preprocessing Workflow'),('9.5','Preprocessing Results')]),
('10','Artery Segmentation and Vessel Analysis',[('10.1','Artery Segmentation'),('10.2','Segmentation Model'),('10.3','Segmentation Implementation'),('10.4','Vessel Structure Analysis'),('10.5','Centerline Extraction'),('10.6','Vessel Measurements'),('10.7','Segmentation Model Comparison')]),
('11','Stenosis Detection and Severity Assessment',[('11.1','Stenosis Detection Pipeline'),('11.2','Stenosis Candidate Region Extraction'),('11.3','Stenosis Detection Model'),('11.4','Stenosis Localization'),('11.5','Severity Classification'),('11.6','Percentage Narrowing Estimation'),('11.7','Stenosis Analysis Output')]),
('12','Explainable AI and Visualization',[('12.1','Explainable AI Implementation'),('12.2','Stenosis Visualization'),('12.3','Segmentation Visualization'),('12.4','Explainability Results')]),
('13','AI/ML Training and Evaluation',[('13.1','Data Preparation'),('13.2','Model Training'),('13.3','Model Evaluation'),('13.4','Segmentation Evaluation'),('13.5','Stenosis Detection Evaluation'),('13.6','Severity Classification Evaluation'),('13.7','Model Comparison')]),
('14','Database and Case Management',[('14.1','Database Description'),('14.2','Database Schema'),('14.3','Major Entities/Tables'),('14.4','Case Management'),('14.5','Analysis History')]),
('15','Backend and API Implementation',[('15.1','Backend Architecture'),('15.2','API Endpoints'),('15.3','API Request and Response'),('15.4','API Validation'),('15.5','API Integration')]),
('16','User Interface and Dashboard',[('16.1','Login and Authentication Interface'),('16.2','Main Dashboard'),('16.3','Medical Image Upload Interface'),('16.4','Image Analysis Interface'),('16.5','Model Comparison Interface'),('16.6','Reports and Analysis History')]),
('17','Reporting and Export',[('17.1','Automated Report Generation'),('17.2','Report Contents'),('17.3','Export Functionality'),('17.4','Sample Report')]),
('18','Error Handling and Security',[('18.1','Error Handling'),('18.2','Security Implementation'),('18.3','Data Privacy')]),
('19','Testing',[('19.1','Unit Testing'),('19.2','API Testing'),('19.3','Integration Testing'),('19.4','End-to-End Testing'),('19.5','Security Testing'),('19.6','Performance Testing'),('19.7','AI/ML Testing')]),
('20','Results and Performance Analysis',[('20.1','Artery Segmentation Results'),('20.2','Vessel Analysis Results'),('20.3','Stenosis Detection Results'),('20.4','Severity Classification Results'),('20.5','System Performance'),('20.6','Overall Results')]),
('21','GitHub and Version Control',[('21.1','Repository Information'),('21.2','Repository Structure'),('21.3','Version Control'),('21.4','Code Integration')]),
('22','Deployment',[('22.1','Deployment Environment'),('22.2','Deployment Process'),('22.3','Docker Configuration'),('22.4','Cloud Deployment'),('22.5','Monitoring and Logging'),('22.6','Application Access')]),
('23','Challenges and Limitations',[('23.1','Challenges'),('23.2','Limitations'),('23.3','Current Constraints')]),
('24','Future Scope',[]),('25','Conclusion',[]),('26','References',[]),('27','Appendix',[])]

# Content is intentionally tied to concrete repository evidence. Unknown institutional fields remain visible.
content = {
'1': [('Project title','Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques'),('Application name','CoronaryCare AI (repository README.md)'),('Project author / individual contributor','Laukik Rathod'),('Team number','[TO FILL: team number, if assigned]'),('Team members','Individual contribution reported by Laukik Rathod; [TO FILL: reconcile with official team roster if applicable]'),('Project guide / mentor','[TO FILL: mentor name]'),('GitHub repository','https://github.com/Laukikrathod2007/infosys-springboard'),('Project duration','[TO FILL: project start and end dates]'),('Report prepared','27 November 2026 (workspace date)')],
'2': 'Coronary artery assessment from X-ray angiograms requires vessel delineation and lesion localization. This project implemented a research prototype combining an Attention U-Net for 2D vessel segmentation with image-processing routines for centerline and narrowing analysis, a FastAPI service, a browser dashboard, case storage, and PDF/CSV/JSON exports. On the ARCADE syntax test split, the saved checkpoint was evaluated on 300 images and achieved mean Dice 0.7335 and IoU 0.5936. On the ARCADE stenosis test split, lesion localization achieved precision 0.203, recall 0.777 and F1 0.321, exceeding a random centerline-placement baseline in F1 but producing many false positives. The stenosis percentage and CAD-RADS mapping are heuristic and have not been clinically validated. The system is for research and educational use only; it is not a diagnostic device and has no regulatory clearance.',
'3.1':'Coronary angiograms are 2D X-ray image sequences used to visualize contrast-filled vessels. Vessel boundaries can be faint, narrow, overlapping, and affected by image quality. The implemented prototype processes individual 2D frames; it does not perform temporal sequence or 3D reconstruction.',
'3.2':'Manual vessel and lesion review is time-consuming and subject to image interpretation. The engineering problem addressed was to produce reproducible vessel masks and candidate narrowing locations from angiograms, then expose them through an application with traceable case records and exports. ARCADE benchmark results do not establish clinical accuracy.',
'3.3':'Objectives evidenced in code: prepare angiograms consistently; segment vessels with a trained Attention U-Net; derive vessel skeleton and diameter profiles; propose stenosis candidates using a rule-based threshold; return overlays and structured outputs; manage cases and produce exports; measure performance on held-out ARCADE data; and provide a deployable research web application.',
'3.4':'The repository is named infosys-springboard and presents the application as CoronaryCare AI. The architecture uses a static browser UI and FastAPI backend, with SQLite by default, a PyTorch inference pipeline, ARCADE-trained weights, export routes, CI and Docker packaging. The backend is not publicly hosted according to README.md.',
'4.1':'Implemented: 2D image upload and preprocessing, segmentation, vessel/centerline analysis, heuristic candidate detection, Grad-CAM++/mask overlays, login and case management, comparison screen, analysis history, on-demand PDF/CSV/JSON exports, REST API, Docker packaging, and CI tests.',
'4.2':'Out of scope or not evidenced: clinical deployment, clinician-validated stenosis grading, regulatory clearance, 3D reconstruction, video/sequence analysis, calibrated lesion probability, trained baseline comparison models, and cloud-hosted public backend.',
'4.3':'Intended use is research and educational demonstration on 2D angiography. It must not be used to diagnose, triage, or guide patient care. Narrowing percentages and CAD-RADS labels are unvalidated outputs.',
'5.1':'The implemented workflow replaces a manual-only demonstration with a web interface that accepts an image, runs the local analysis pipeline, and presents findings and exports. No comparative study of a prior clinical workflow was performed.',
'5.2':'The prototype has no clinical validation; the test set contains no lesion-free images; the rule-based detector has low precision; measurements are pixel-based without physical spacing; and the evaluation does not establish generalization to external clinical sites or populations.',
'5.3':'The proposed solution combines an Attention U-Net segmentation checkpoint with deterministic image processing and a web application. Analysis artifacts are associated with cases and exposed through REST endpoints and downloadable reports.',
'5.4':'Implemented feature set includes authentication, upload, analysis, vessel overlays, centerline/lesion findings, case list/history, model-comparison interface, health probes, audit logging and three report formats. “Model comparison” is only partially implemented because only one trained model is available.',
'6.1':'The project uses ARCADE, the public MICCAI 2023 coronary angiography dataset, in syntax (vessel segmentation) and stenosis tasks. The local arcade.zip annotation inventory contains syntax train/validation/test counts of 1,000/200/300 images and 4,976/1,168/1,672 annotations; stenosis counts are 1,000/200/300 images and 1,625/406/386 lesion annotations. These are file-level counts from the supplied archive.',
'6.2':'Images are 2D X-ray angiograms with source resolution 512×512 in the project preprocessing/evaluation workflow and are resized to 256×256 for the model. The archive uses separate syntax and stenosis annotation tasks.',
'6.3':'Syntax annotations provide vessel masks used for pixel-wise segmentation metrics. Stenosis annotations provide lesion locations used for point-matching evaluation. The test stenosis annotations include 386 lesions across 300 images. No severity-category ground truth is used for evaluating CAD-RADS grades.',
'6.4':'Train/validation/test counts are 1,000/200/300 images per task. Segmentation evaluation was run on 300 syntax test images. Lesion evaluation was run on 300 stenosis test images. The evaluation reports describe every stenosis test image as containing a labeled lesion, so image specificity cannot be computed.',
'6.5':'The available labels do not provide lesion-free test images or reference severity/CAD-RADS grades. There is no physical pixel spacing for conversion to millimetres. The report makes no claim that the benchmark represents all acquisition devices, hospitals, populations, or clinical conditions.',
'7':'The source/configuration identifies Python 3.11, FastAPI, PyTorch, NumPy, OpenCV, scikit-image, pydicom, SQLAlchemy, Alembic, SQLite/PostgreSQL support, JWT authentication, bcrypt, vanilla HTML/CSS/JavaScript, pytest, Ruff, Docker and GitHub Actions. The exact dependency versions are recorded in requirements files and workflow configuration.',
'8.1':'The implemented flow is: browser UI → FastAPI routes → validation and case/database layer → shared preprocessing → Attention U-Net → vessel analysis and heuristic lesion localization → persisted result and overlays → dashboard/API exports.',
'8.2':'The backend exposes versioned REST routes under /api/v1. Image analysis invokes the PyTorch pipeline; database access stores users, cases, results and audit events. Runtime configuration controls secret, model path, storage directories, and database URL. The default database is SQLite; production database migrations are managed with Alembic.',
'8.3':'Modules include auth, cases, analysis, health and reports APIs; model/preprocessing/inference; centerline and vessel analysis; stenosis detection; explainability; database/security/configuration; static frontend; tests and deployment workflows.',
'8.4':'A user uploads a supported image, backend validation creates/associates a case, preprocessing forms a 256×256 normalized model input, inference returns a vessel mask, post-processing traces vessels and proposes narrowing candidates, and results are stored and displayed/exported. The workflow is 2D.',
'9.1':'Implemented upload is exposed at POST /api/v1/cases/upload. The interface sends the image to the backend, which associates it with a case. The maximum configured upload size is 100 MiB.',
'9.2':'The backend validates request and image handling before analysis; accepted types and validation behavior are implemented in the upload/schema code. Unsupported/corrupt input returns an error response. The application should not be assumed to detect all burned-in identifiers.',
'9.3':'ARCADE preprocessing converts to grayscale uint8, resizes to 256×256 and scales intensities to [0,1]. The training and inference paths share the preprocessing function to avoid drift.',
'9.4':'Upload → decode/validate → grayscale conversion → resize → intensity normalization → tensor construction → model inference. Exact shared function: ai_engine/preprocessing/arcade_preprocess.py.',
'9.5':'The output is a normalized 256×256 image tensor. The evaluation report states source images are 512×512, so pixel distances at model resolution correspond to twice as many source pixels; no millimetre conversion is available.',
'10.1':'Implemented vessel segmentation produces a binary vessel mask and visualization for each analyzed frame. It is 2D segmentation, not volumetric segmentation.',
'10.2':'The trained model is an Attention U-Net implemented in ai_engine/models/attention_unet.py, with encoder feature widths [32, 64, 128, 256] and a 512-channel bottleneck. The checkpoint is ai_engine/weights/attention_unet_arcade.pth; evaluation JSON records its SHA-256.',
'10.3':'Training code uses 256×256 inputs, AdamW, combined Dice/BCE loss, augmentation by horizontal/vertical flips, a cosine learning-rate schedule and validation Dice for checkpoint selection. The training script defaults to 25 epochs and batch size 16. The project folder does not establish the actual hardware or wall-clock training duration.',
'10.4':'Mask post-processing creates vessel skeletons and ordered segments, identifies branch/junction neighborhoods, and profiles lumen radius/diameter along centerline points. Measurements are image-space pixel values.',
'10.5':'The centerline module skeletonizes the predicted mask and organizes connected paths into ordered vessel segments. Junction neighborhoods are handled separately to avoid treating diagonal pixel staircases as multiple branches.',
'10.6':'Vessel radius is estimated from a distance transform and reported along the centerline; diameter is twice the radius. The input has no physical spacing, so values must not be interpreted as millimetres.',
'10.7':'Partially implemented: the UI/API exposes a comparison view, but only the Attention U-Net checkpoint is trained. No trained baseline accuracy comparison is available. Classical vessel enhancement is not an evaluated substitute model.',
'11.1':'Implemented as a heuristic pipeline: vessel mask → skeleton segments → local radius profile → rolling reference comparison → candidate thresholding → point matching/evaluation and report output.',
'11.2':'Candidates are extracted where a local diameter falls below a rolling reference by the configured narrowing threshold; segment endpoints are excluded to reduce distance-transform tip artifacts. This is rule-based post-processing.',
'11.3':'Not implemented as a learned lesion detector. Stenosis candidates are produced by deterministic geometry and threshold logic; there are no calibrated detector probabilities.',
'11.4':'Candidate locations are returned in image-space coordinates along centerline segments. Evaluation uses 6-pixel matching tolerance and at most five reported candidates per image for the selected validation configuration.',
'11.5':'Partially implemented: the application maps heuristic narrowing estimates into severity/CAD-RADS-style categories, but no category-level ground-truth evaluation or clinician validation was found. These labels are not validated assessments.',
'11.6':'The code estimates percent narrowing relative to a rolling reference diameter from pixel-derived vessel radii. This value is a heuristic estimate and has not been validated against calibrated measurements or expert references.',
'11.7':'Structured results include vessel segmentation, centerline/diameter observations, lesion candidate coordinates and estimated narrowing/severity fields, plus visual overlays. Exact API schema is defined in backend/app/schemas and analysis routes.',
'12.1':'The inference pipeline includes Grad-CAM++ explainability output for the segmentation network. It is a model-activation visualization and does not prove causal reasoning or clinical reliability.',
'12.2':'Lesion candidates are overlaid on the vessel trace for review. Candidate marks indicate algorithm output only.',
'12.3':'The UI/API serves segmentation masks and overlays, including a comparison with reference mask in the ARCADE showcase. Showcase entries contain real checkpoint outputs on test cases.',
'12.4':'The saved showcase manifest provides per-case segmentation metrics and generated raw/mask/trace/Grad-CAM++/comparison images. These examples illustrate model behavior; they are not independent clinical evidence. Screenshots of the live dashboard were not independently captured in this report.',
'13.1':'The evaluation data are split into train, validation and test subsets in arcade.zip. Training and evaluation use distinct syntax/stenosis tasks. Model input is converted to grayscale, resized and normalized using the shared preprocessing function.',
'13.2':'A training script and trained checkpoint are present. The script configures 25 epochs, batch 16, AdamW learning rate 1e-3, weight decay 1e-4 and Dice/BCE loss with BCE weight 0.4. A saved training log proving the exact completed run, hardware and training time was not found.',
'13.3':'The segmentation evaluation was re-run on 27 November 2026 with scripts.evaluate_arcade, arcade.zip and the test split. Stenosis settings were selected using the validation sweep and then evaluated on the test split. Reported outputs are tied to checkpoint SHA-256 in JSON.',
'13.4':'Syntax test segmentation (300 images): mean Dice 0.7335 (SD 0.1270; median 0.7603), IoU 0.5936, precision 0.7723, recall 0.7202, specificity 0.9917, pixel accuracy 0.9815, Hausdorff 55.0445 px, HD95 33.8938 px and ASSD 6.5731 px. Distances are at 256×256 model resolution; the dataset has no mm spacing.',
'13.5':'Stenosis test evaluation (300 images; 386 annotated lesions), threshold 25%, top five candidates per image, 6 px match tolerance: TP 300, FP 1,181, FN 86; precision 0.203, recall 0.777, F1 0.321. Random-placement baseline F1 was 0.264 (20 draws). The 95% confidence interval for F1 improvement was [0.042, 0.071]. The result indicates many false positive candidates.',
'13.6':'Not implemented as a validated ML classification task. The repository does not contain severity category labels or test metrics comparing predicted severity categories with expert reads.',
'13.7':'Partially implemented comparison interface. Only the Attention U-Net is trained; no accuracy comparison between trained models exists.',
'14.1':'The application uses SQLAlchemy with SQLite as the default local database and supports a configured PostgreSQL URL. Alembic migrations are provided for schema management.',
'14.2':'The schema is defined in backend/app/models and database initialization code. Entities support users/roles, cases, analysis results and audit events; exact field definitions and relationships are in the model source. Production schema changes should use Alembic.',
'14.3':'Major entities include users, cases, analysis records/results and audit_logs. The application maintains case ownership and records event metadata. No patient identity registry is described as a feature.',
'14.4':'Cases are created through upload, listed for the authenticated user and checked for ownership when retrieved or analyzed. Unauthorized access is intended to return a non-disclosing not-found response.',
'14.5':'Analysis results are associated with cases and can be retrieved through analysis/history routes and report endpoints. Persistence depends on configured database and storage volumes.',
'15.1':'FastAPI provides versioned route groups for authentication, cases, analysis, health and reports. Core modules provide configuration, database, security, logging and dependencies.',
'15.2':'Implemented route inventory: POST /api/v1/auth/register, /login, /google; GET /api/v1/auth/me; POST /api/v1/cases/upload; GET /api/v1/cases and /api/v1/cases/{case_uid}; POST /api/v1/analysis/run/{case_uid}; GET /api/v1/analysis/case/{case_uid}, /comparison, /overlay/{case_uid}/{kind}; POST /api/v1/analysis/compare-live/{case_uid}; GET /api/v1/reports/json/{case_uid}, /csv/{case_uid}, /pdf/{case_uid}; GET /api/v1/health/live, /ready and /health. Google authentication route is present but returns unsupported/not implemented.',
'15.3':'Clients submit JSON credentials or multipart image upload as appropriate. Analysis and report routes return structured JSON or downloadable file responses. Request and response models are defined in backend/app/schemas and route implementations.',
'15.4':'Pydantic/request validation, authentication dependencies, upload limits and route-level error handling validate inputs. Login throttling allows a bounded number of failures per time window in process memory.',
'15.5':'The browser frontend calls the same-origin /api/v1 routes; the API integrates database ownership checks, inference, report generation and static assets. Public cloud backend hosting is not configured.',
'16.1':'A browser login screen is present. Authentication uses JWT with an eight-hour configured lifetime and bcrypt password hashing. Production disables public registration and API documentation by configuration.',
'16.2':'The main interface provides case/dashboard navigation and analysis views. The application is usable as a local workstation interface; a remote static landing page does not provide a hosted backend.',
'16.3':'The upload interface accepts an angiogram for analysis and displays validation/status feedback. Supported formats are determined by backend image decoding/validation code.',
'16.4':'The analysis interface presents mask/trace overlays and candidate measurements. Outputs should be interpreted as research-only algorithm proposals.',
'16.5':'The comparison interface is present but cannot provide a trained-model accuracy comparison because only one trained model is available.',
'16.6':'Users can review cases/history and retrieve JSON, CSV and PDF report files through the frontend/API.',
'17.1':'Implemented on-demand PDF, CSV and JSON report generation per case. No scheduler or recurring background report service is evidenced.',
'17.2':'Reports summarize stored case analysis outputs, including segmentation/stenosis findings and associated metadata. Confidence is not represented as a validated probability; where unavailable it is marked unavailable.',
'17.3':'Implemented: GET /api/v1/reports/pdf/{case_uid}, /csv/{case_uid} and /json/{case_uid}. Automated report route tests exist. Files are generated on request.',
'17.4':'A real sample report is not embedded because reports require a configured local case database and case. [TO FILL: insert a de-identified sample PDF/CSV/JSON generated from a local test case, after verifying it contains no personal data.]',
'18.1':'The API handles invalid requests and missing cases through error responses. Health liveness/readiness endpoints exist. Logs include request identifiers and audit events.',
'18.2':'Implemented safeguards include bcrypt hashing, JWT auth, login throttling, per-case ownership checks, production secret/checkpoint requirements, disabled production registration/API docs, and hardened Docker settings. These features do not establish a security certification; independent penetration testing was not found.',
'18.3':'The project states a research-only purpose. Uploads can contain identifying information; no comprehensive burned-in text de-identification or privacy compliance certification was established. Operators must use appropriately de-identified data and control local storage/access.',
'19.1':'The repository has pytest unit and component tests for preprocessing, model/pipeline, vessel analysis, reports and security. A full local run on 2 December 2026 (`python -m pytest tests -q`) produced 45 passed, 0 failed (13 deprecation warnings) in 69.6 s. Tests use a temporary database (tests/conftest.py), so they do not modify the development database. An earlier single-threaded run (OMP_NUM_THREADS=1) failed two CPU timing budgets and one configuration test because of an inherited environment variable; that run is not representative of the default configuration.',
'19.2':'API tests exercise authentication, case ownership, health, upload/analysis and report routes. They are part of the same pytest suite; the run result is reported in 19.1.',
'19.3':'Integration tests cover interactions among API, database, inference and report components. All integration tests passed in the 2 December 2026 run.',
'19.4':'An automated end-to-end test covers the full case lifecycle (upload, analysis, persistence, report export) and passed. A manual container run on 27 November 2026 exercised upload, analysis and all three exports through the production-mode Docker image. No scripted browser-driven acceptance suite exists.',
'19.5':'Security-oriented automated tests cover authentication hardening, ownership and configuration. No independent external penetration test or formal security assessment was found. Status: partially implemented and internally tested.',
'19.6':'Performance benchmark tests cover inference, stenosis calculation, and API response budgets. All budgets passed in the 2 December 2026 run with default threading. Budgets were exceeded only when PyTorch was forced to a single thread, so CPU performance depends on available cores.',
'19.7':'AI/ML validation scripts were re-run: syntax segmentation test (300 images), validation sweep for stenosis settings (200 images), and stenosis test evaluation (300 images). Results and limitations are in sections 13 and 20.',
'20.1':'Held-out syntax split, n=300: mean Dice 0.7335, IoU 0.5936, precision 0.7723, recall 0.7202. Distances are image pixels and do not represent physical units.',
'20.2':'Centerline and diameter outputs are generated by post-processing. No independent ground-truth vessel graph or physical diameter evaluation was found; quantitative vessel-structure accuracy is therefore not reported.',
'20.3':'Test lesion localization achieved precision 0.203, recall 0.777 and F1 0.321 versus random baseline F1 0.264. The false-positive count was 1,181 for 300 true positives; this is an early research result with limited utility without substantial improvement.',
'20.4':'No validated severity-classification performance was measured because reference severity labels were unavailable. Categories shown by the application are heuristic outputs.',
'20.5':'Measured on the production-mode Docker container (27 November 2026, CPU only): service ready about 4 s after start with the trained checkpoint; upload to completed analysis 3.2 s; PDF export 121 ms, CSV 33 ms, JSON 36 ms; landing page 68 ms. Idle memory was about 1 GB. These are single-machine measurements, not a load test.',
'20.6':'The project delivers an integrated research prototype with measurable segmentation performance and a weak but above-random lesion-localization signal. The automated test suite passes and the container was verified, but the system is not clinically validated and has not been load-tested or publicly hosted.',
'21.1':'Repository: https://github.com/Laukikrathod2007/infosys-springboard. The configured git remote is origin at that URL.',
'21.2':'Top-level areas include ai_engine (ML/preprocessing/analysis), backend (API and static UI), data (evaluation artifacts), docs, scripts, tests and GitHub workflows. Dataset archive and model weights are local project assets.',
'21.3':'Git history contains five commits dated 26–27 November 2026 on the main branch at report preparation. No team branches, pull requests or issue tracker evidence was present in the inspected local repository state.',
'21.4':'Code and documentation are integrated in the repository; CI runs lint/tests and builds a Docker image. A GitHub Pages workflow publishes the static frontend, which is live at https://laukikrathod2007.github.io/infosys-springboard/ (workflow run succeeded on 27 November 2026).',
'22.1':'The repository provides local Docker deployment configuration and GitHub Actions CI. The backend is not publicly hosted. Runtime configuration requires a strong secret and a valid checkpoint outside development mode.',
'22.2':'The intended process uses Docker Compose with an external runtime environment file, persistent volumes, readiness probes and restart policy. The secret-bearing local environment files were deliberately not read for this report.',
'22.3':'Dockerfile uses Python 3.11 slim and a non-root runtime user; compose applies read-only root filesystem, temporary writable storage, no-new-privileges, dropped capabilities, and persistent state mounts. The image was built and run with Docker Compose on 27 November 2026. Verified: the container runs as non-root appuser on a read-only filesystem; API docs return 404 and public registration 403 in production; demo accounts are rejected (401); HSTS and Content-Security-Policy headers are present.',
'22.4':'The static frontend is deployed on GitHub Pages and is live. The backend is not deployed to a cloud host; its idle memory (about 1 GB) exceeds common free tiers (512 MB). A cloud deployment would also need a persistent volume or PostgreSQL in place of local SQLite.',
'22.5':'Implemented health liveness/readiness endpoints, structured request logging and audit records. No external monitoring service or operational alerting configuration was found.',
'22.6':'Local browser access is supported when the backend is run per README. A static preview of the landing page and real-output showcase is live at https://laukikrathod2007.github.io/infosys-springboard/. It does not include the backend, so login and analysis require a local or container run.',
'23.2':'Key limits are 2D-only input; dataset-specific evaluation; no mm spacing; no lesion-free images; low lesion precision; no calibrated probability; unvalidated severity/CAD-RADS output; no external clinical validation; and no load testing.',
'23.3':'Operational constraints include model/runtime resource needs, local storage security responsibilities, production configuration requirements, and lack of a public backend. Laukik Rathod identifies the documented implementation as individual work; attendance and any official team roster must be confirmed from internship records.',
'24':'Future work should prioritize independent clinical and external-dataset validation, lesion-free negative examples, severity labels and expert review, improved lesion precision, calibrated probabilities, robust multi-frame/3D handling only if supported by suitable data, physical calibration, stronger privacy handling, browser end-to-end/security testing, performance profiling, and a documented production deployment. These are plans, not completed work.',
'25':'Laukik Rathod implemented a web-based coronary angiography research prototype combining Attention U-Net vessel segmentation, geometric vessel analysis, heuristic stenosis candidates, case management, explainability overlays and three report exports. Evaluation on ARCADE test data provides a reproducible segmentation baseline and a lesion-localization result modestly above a random-placement baseline, with low precision. Important gaps remain: the grading is not clinically validated, only one trained segmentation model is present, and there is no public backend, load test or independent security assessment. The automated suite (45 tests) passes and the production container was verified locally. The system must remain restricted to research and education.',
'26':'References are limited to sources actually used: (1) ARCADE dataset archive and project annotation files included as arcade.zip; (2) project repository source and evaluation artifacts, https://github.com/Laukikrathod2007/infosys-springboard; (3) project README.md, which identifies the dataset as ARCADE (MICCAI 2023). [TO FILL: add the canonical ARCADE paper citation and access date from the dataset documentation used by the team.]',
'27':'Appendix A — Reproduction commands: `py -m scripts.evaluate_arcade --zip arcade.zip --split test`; `py -m scripts.sweep_stenosis --zip arcade.zip --split val`; `py -m scripts.evaluate_stenosis --zip arcade.zip --split test --threshold 25 --top-k 5`. The three commands were run on 27 November 2026 with OMP_NUM_THREADS=1 and MKL_NUM_THREADS=1; metrics are saved in the JSON files listed in the source map.\n\nAppendix B — Development timeline and engineering decisions: 26 Nov 2026 (f8bcc67): initial application/model integration. 27 Nov 2026 (dbd33b5): lesion-level evaluation, segmentation metrics and documentation tooling. 27 Nov 2026 (861122f): UI redesign, real-output showcase and README rewrite. 27 Nov 2026 (4add6e9): container startup configuration and recorded container verification. 27 Nov 2026 (ea907e7): GitHub Pages workflow/deployment. Commit timestamps and messages are the available evidence; Laukik Rathod is identified as the individual contributor based on the author’s declaration. Attendance remains an official record to confirm.\n\nAppendix C — Required completion evidence: complete the placeholders list, attach approved dashboard/login/upload/analysis/report screenshots, add a de-identified sample export, and confirm official individual/team status, attendance and mentor review. No screenshot or sample containing patient identifiers should be attached.'}

# Heading-specific status and extra evidence notes.
status_prefix = {
}

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), fill); tcPr.append(shd)

def cell_margins(cell, top=100, start=90, bottom=100, end=90):
    tc=cell._tc; tcPr=tc.get_or_add_tcPr(); mar=OxmlElement('w:tcMar')
    for side,val in [('top',top),('start',start),('bottom',bottom),('end',end)]:
        el=OxmlElement('w:'+side); el.set(qn('w:w'),str(val)); el.set(qn('w:type'),'dxa'); mar.append(el)
    tcPr.append(mar)

def add_flow_diagram(parent, nodes, caption):
    tbl=parent.add_table(rows=1,cols=len(nodes)*2-1); tbl.autofit=False
    for i,node in enumerate(nodes):
        c=tbl.rows[0].cells[i*2]; c.width=Inches(1.15); c.text=node
        shade(c, 'E7F1EE' if i%2==0 else 'F0F4F3'); cell_margins(c)
        for p in c.paragraphs:
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs: r.bold=True; r.font.size=Pt(8.5); r.font.color.rgb=RGBColor(21,59,50)
        if i < len(nodes)-1:
            a=tbl.rows[0].cells[i*2+1]; a.width=Inches(.24); a.text='→'
            for p in a.paragraphs:
                p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs: r.bold=True; r.font.size=Pt(12); r.font.color.rgb=RGBColor(28,118,98)
    p=parent.add_paragraph(caption,style='Caption'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER

def add_er_diagram(parent):
    t=parent.add_table(rows=2,cols=3); t.autofit=False
    cards=[('AUTH DATABASE','users\nCredentials and role fields'),('PLATFORM DATABASE','cases\nCase metadata and ownership'),('PLATFORM DATABASE','analyses\nFindings linked to case_id'),('PLATFORM DATABASE','audit_logs\nAction and event metadata'),('',''),('','')]
    for i,(head,body) in enumerate(cards):
        c=t.cell(i//3,i%3); c.width=Inches(2.05)
        if not head: c.text=''; continue
        c.text=''; p=c.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run(head+'\n'); r.bold=True; r.font.size=Pt(8); r.font.color.rgb=RGBColor(28,118,98)
        r=p.add_run(body); r.bold=True; r.font.size=Pt(9); r.font.color.rgb=RGBColor(21,59,50)
        shade(c,'E7F1EE'); cell_margins(c,130,100,130,100)
    p=parent.add_paragraph('Relationship: one case can have multiple analyses (cases.id → analyses.case_id). User ownership is stored as case creator metadata; audit events are persisted separately.'); p.style='Caption'

def add_showcase_figure(parent):
    source=ROOT/'backend'/'app'/'static'/'showcase'
    files=[('case1_1_raw.webp','Input'),('case1_3_mask.webp','Segmentation mask'),('case1_4_trace.webp','Vessel trace'),('case1_5_cam.webp','Grad-CAM++'),('case1_6_compare.webp','Mask comparison')]
    converted=[]
    for name,label in files:
        out=ROOT/'tmp'/f'report_{name}.png'; Image.open(source/name).convert('RGB').save(out)
        converted.append((out,label))
    tab=parent.add_table(rows=2,cols=3); tab.autofit=False
    for i,(path,label) in enumerate(converted):
        c=tab.cell(i//3,i%3); c.width=Inches(2.1); c.text=''
        p=c.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(path),width=Inches(1.75))
        p=c.add_paragraph(label); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs: r.bold=True; r.font.size=Pt(8)
        shade(c,'F0F4F3'); cell_margins(c,70,70,70,70)
    c=tab.cell(1,2); c.text='Case 1 · ARCADE syntax test split\nSegmentation Dice: 0.874\nVisual examples are model outputs; stenosis overlays/labels are not clinically validated.'
    shade(c,'E7F1EE'); cell_margins(c,120,110,120,110)
    for p in c.paragraphs:
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs: r.font.size=Pt(8); r.font.color.rgb=RGBColor(21,59,50)
    p=parent.add_paragraph('Figure: Outputs from a held-out ARCADE test example listed in backend/app/static/showcase/manifest.json. Per-case Dice is illustrative and not the aggregate test score.'); p.style='Caption'

doc = Document()
sec = doc.sections[0]
sec.top_margin=Inches(.72); sec.bottom_margin=Inches(.72); sec.left_margin=Inches(.82); sec.right_margin=Inches(.82)
styles=doc.styles
styles['Normal'].font.name='Aptos'; styles['Normal'].font.size=Pt(10.5); styles['Normal'].font.color.rgb=RGBColor(43,54,62)
styles['Normal'].paragraph_format.space_after=Pt(6)
for s,size,color in [('Title',28,'153B32'),('Heading 1',17,'153B32'),('Heading 2',12,'1C7662'),('Heading 3',11,'1C7662')]:
    st=styles[s]; st.font.name='Aptos Display' if s!='Normal' else 'Aptos'; st.font.size=Pt(size); st.font.bold=True; st.font.color.rgb=RGBColor.from_string(color)
    st.paragraph_format.keep_with_next=True
header=sec.header.paragraphs[0]; header.text='CORONARYCARE AI  |  PROJECT DOCUMENTATION'; header.style='Caption'; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Infosys Springboard Internship 2026  •  Research prototype  •  ')
fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); footer._p.append(fld)

p=doc.add_paragraph(style='Title'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run('Project Documentation')
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run('Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques'); r.bold=True; r.font.size=Pt(15)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run('CoronaryCare AI  |  Infosys Springboard Internship 2026').font.color.rgb=RGBColor(28,118,98)
doc.add_paragraph('\n')
for line in ['Prepared and implemented by: Laukik Rathod','Mentor: [TO FILL: mentor name]','Submission date: 27 November 2026','Repository: https://github.com/Laukikrathod2007/infosys-springboard']:
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run(line)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(28); r=p.add_run('RESEARCH AND EDUCATIONAL PROTOTYPE'); r.bold=True; r.font.color.rgb=RGBColor(174,94,29)
p=doc.add_paragraph('Not for diagnosis or patient care. Stenosis estimates and CAD-RADS-style labels have not been clinically validated.'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
doc.add_page_break()
doc.add_heading('Executive Summary',0)
doc.add_paragraph(content['2'])
doc.add_paragraph('The report follows the mentor’s 27-section template. Laukik Rathod is named as the individual author and implementer, based on the author’s declaration. The report distinguishes implemented, partial and absent work, identifies evidence gaps, and marks official details still requiring confirmation.')
doc.add_heading('Contents',1)
for n,t,ss in outline:
    p=doc.add_paragraph()
    p.paragraph_format.space_after=Pt(1)
    p.paragraph_format.left_indent=Inches(.12)
    p.add_run(f'{n}. {t}')
    for run in p.runs: run.font.size=Pt(9.5)
doc.add_page_break()

for num,title,subs in outline:
    doc.add_heading(f'{num}. {title}',level=1)
    if num=='1':
        table=doc.add_table(rows=0,cols=2); table.style='Light Shading Accent 1'
        for label,value in content['1']:
            c=table.add_row().cells; c[0].text=label; c[1].text=value; shade(c[0],'E9F2EF')
    elif num=='23':
        doc.add_heading('23.1 Challenges',level=2)
        doc.add_paragraph('The following engineering issues are included only where confirmed in current code, tests, evaluation artifacts or commit history.')
        rows=[('Issue','Cause','Implemented response','Evidence'),
        ('Training/inference preprocessing drift','Distinct transforms risked inconsistent resize and scaling.','Shared preprocessing function is used in training and inference.','ai_engine/preprocessing/arcade_preprocess.py; scripts/train_arcade_unet.py; ai_engine/pipeline.py'),
        ('Centerline branch ordering','Image-coordinate sorting could mix points from separate branches.','Centerline is represented as ordered vessel segments with junction handling.','ai_engine/vessel_analysis/centerline.py; tests/test_centerline_and_pipeline.py'),
        ('False junctions at diagonal staircases','A naïve neighbor count overcounts diagonal pixels.','Branch candidates count branches leaving a local junction neighborhood.','ai_engine/vessel_analysis/centerline.py; tests/test_centerline_and_pipeline.py'),
        ('False stenosis near vessel tips','Distance transforms shrink near segment ends.','Segment endpoints are excluded from candidate profiling.','ai_engine/stenosis_engine/stenosis_detector.py'),
        ('Explainability/viewer evidence gap','The viewer previously relied on illustrative output.','API exposes generated overlays; current showcase has real checkpoint outputs.','backend/app/api/v1/analysis.py; backend/app/static/app.js; showcase/manifest.json'),
        ('Unsupported confidence display','A fixed confidence value is not a measured probability.','Report output marks unavailable confidence as unavailable.','backend/app/api/v1/reports.py'),
        ('Cross-user case access risk','Case retrieval required ownership enforcement.','Routes apply user ownership checks and tests cover restricted access.','backend/app/api/deps.py; tests/test_deployment_hardening.py'),
        ('Audit persistence/schema variation','Legacy audit table layout could differ from expected schema.','Audit events persist in database and schema reconciliation handles known layout.','backend/app/core/logger.py; backend/app/core/database.py'),
        ('Production configuration risks','Weak/missing secrets or weights should prevent production startup.','Production settings validate secret/checkpoint; login throttling and bcrypt byte limit are present.','backend/app/core/config.py; backend/app/core/security.py; tests/test_deployment_hardening.py'),
        ('Weak lesion localization','Geometric candidates produce many false positives.','Results are evaluated against a random baseline and limitations disclosed.','ai_engine/weights/stenosis_evaluation.json'),
        ('CPU budget failures','The local observed environment exceeded benchmark budgets.','Inference uses inference mode; further profiling/optimization remains needed.','ai_engine/pipeline.py; tests/test_performance_benchmarks.py; run recorded in this report'),
        ('Deployment configuration mismatch','Production requires explicit runtime configuration.','Compose uses a separate environment file and hardened container settings.','docker-compose.yml; backend/app/core/config.py; commit 4add6e9'),
        ('UI and showcase iteration','Initial UI was revised during development.','Commit history records a redesign and real-output showcase.','backend/app/static; commit 861122f')]
        t=doc.add_table(rows=1,cols=4); t.style='Table Grid'
        for i,x in enumerate(rows[0]): t.rows[0].cells[i].text=x; shade(t.rows[0].cells[i],'153B32')
        trPr=t.rows[0]._tr.get_or_add_trPr(); rep=OxmlElement('w:tblHeader'); rep.set(qn('w:val'),'true'); trPr.append(rep)
        for cell in t.rows[0].cells:
            for run in cell.paragraphs[0].runs: run.font.bold=True; run.font.color.rgb=RGBColor(255,255,255)
        for row in rows[1:]:
            cells=t.add_row().cells
            for i,x in enumerate(row): cells[i].text=x
        for row in t.rows:
            trPr=row._tr.get_or_add_trPr(); trPr.append(OxmlElement('w:cantSplit'))
        doc.add_heading('23.2 Limitations',level=2); doc.add_paragraph(content['23.2'])
        doc.add_heading('23.3 Current Constraints',level=2); doc.add_paragraph(content['23.3'])
        continue
    elif num=='27':
        for para in content['27'].split('\n\n'): doc.add_paragraph(para)
    elif num=='2': doc.add_paragraph(content['2'])
    elif num=='7': doc.add_paragraph('Status: Implemented. '+content['7'])
    elif num in ('24','25','26'): doc.add_paragraph(content[num])
    for sn,stitle in subs:
        if num=='23': continue
        if sn=='14.2': doc.add_page_break()
        doc.add_heading(f'{sn} {stitle}',level=2)
        value=content.get(sn,'Status: Not implemented. This capability is not present in the inspected project code or evaluation evidence.')
        doc.add_paragraph(status_prefix.get(sn,'')+value)
        if sn=='8.1':
            add_flow_diagram(doc,['Browser UI\nHTML / CSS / JS','FastAPI v1\nREST routes','Core services\nAuth · cases · reports','AI pipeline\nPyTorch + vision','Database + files\nSQLite / configured DB'],'Figure 1. Implemented application architecture. Arrows show the primary request path; the API coordinates persistence and inference.')
        if sn=='8.4':
            add_flow_diagram(doc,['Upload image','Validate +\npreprocess','Attention\nU-Net mask','Vessel trace +\nheuristic candidates','Store, display\nand export'],'Figure 2. Image analysis data flow. Output labels are research estimates, not clinical conclusions.')
        if sn=='12.4':
            add_showcase_figure(doc)
        if sn=='14.2':
            add_er_diagram(doc)

# Normalized metadata and output.
doc.core_properties.title='Project Documentation - CoronaryCare AI'
doc.core_properties.subject='Internship project report following mentor template'
doc.core_properties.author='Laukik Rathod'
doc.save(ROOT/'Final_Project_Report.docx')

placeholders='''# Report completion checklist\n\nComplete these items before submitting the team document:\n\n- [ ] Team number.\n- [ ] Confirm whether the institution registered this as an individual or team project; if it was officially a team project, add the roster and distinguish Laukik Rathod’s own contribution.\n- [ ] Mentor / project guide name and any required designation.\n- [ ] Project start and end dates / duration from official internship records.\n- [ ] Canonical ARCADE paper citation and dataset access date from the source used by the team.\n- [ ] A de-identified sample PDF, CSV, and JSON export generated from a local case, if the mentor expects sample artifacts.\n- [ ] Approved screenshots of login, dashboard, upload, analysis, comparison, and report/history views. The report currently records that no dashboard screenshot was independently captured.\n- [ ] Official attendance record; attendance cannot be inferred from source code.\n- [ ] Independent verification of GitHub Pages availability and a Docker deployment run, if those are to be stated as completed.\n- [ ] Mentor review/sign-off, if required by the institution.\n\nThe mentor’s stated submission date was Wednesday, 25 November 2026. The workspace date at report preparation is 27 November 2026; confirm the actual submission arrangement with the mentor.\n'''
(ROOT/'Report_Placeholders.md').write_text(placeholders,encoding='utf-8')

source='''# Report source map\n\nThis map ties the report’s factual claims and metrics to repository evidence. Attribution of implementation and report authorship to Laukik Rathod reflects the author’s declaration; Git history does not provide complete per-person contribution attribution. Commands below were executed on 27 November 2026 unless noted. Secret-bearing `.env` and `.env.docker` were not opened.\n\n| Report location / claims | Evidence source | Verification / notes |\n|---|---|---|\n| 1, 3.4, 21.1, 21.3 | `git remote -v`; `git log --date=short --pretty=format` | Origin URL; five inspected commits dated 26–27 Nov 2026. Team details absent. |\n| 2, 5, 10–13, 16–18, 22–25 | `README.md` | Current project description, explicit research-only status, features, limitations and deployment notes. |\n| 6.1–6.5 dataset counts | `arcade.zip` annotation JSON in `syntax/{train,val,test}` and `stenosis/{train,val,test}` | Enumerated archive entries without unpacking: syntax 1000/200/300 images and 4976/1168/1672 annotations; stenosis 1000/200/300 and 1625/406/386. |\n| 9.3–9.5, 10.3, 13.1 | `ai_engine/preprocessing/arcade_preprocess.py`; `scripts/train_arcade_unet.py` | Shared grayscale/uint8/resize/normalize preprocessing; training defaults and augmentation/loss/schedule. Training hardware/time not recorded. |\n| 10.2 checkpoint and architecture | `ai_engine/models/attention_unet.py`; `ai_engine/weights/evaluation_report.json` | Attention U-Net; evaluation file records checkpoint path and SHA-256 `981ca890e6906a562a9e50c5fcec32b7fc1d1ea814932183b9b38ab7b4c1bc5f`. |\n| 10.4–10.6, 11, 12 | `ai_engine/vessel_analysis/centerline.py`; `ai_engine/stenosis_engine/stenosis_detector.py`; `ai_engine/pipeline.py`; `backend/app/api/v1/analysis.py` | Ordered centerline segments, distance-transform profile, heuristic narrowing, endpoint handling, inference outputs and overlay routes. |\n| 12.4 sample outputs | `backend/app/static/showcase/manifest.json` and adjacent `.webp` files | Manifest records four ARCADE test examples and segmentation scores. UI screenshots were not captured for this report. |\n| 13.4, 20.1 segmentation metrics | `ai_engine/weights/evaluation_report.json`; command `py -m scripts.evaluate_arcade --zip arcade.zip --split test` | Re-run succeeded: 300 test images, mean Dice .7335, IoU .5936, precision .7723, recall .7202, specificity .9917, pixel accuracy .9815, HD 55.0445 px, HD95 33.8938 px, ASSD 6.5731 px. Checkpoint hash matched saved artifact. |\n| 13.5 stenosis validation selection | `data/stenosis_sweep.json`; command `py -m scripts.sweep_stenosis --zip arcade.zip --split val` | Re-run selected 25% / top-5 as largest F1 gain over random among tested settings; validation had 200 images. |\n| 13.5, 20.3 lesion metrics | `ai_engine/weights/stenosis_evaluation.json`; command `py -m scripts.evaluate_stenosis --zip arcade.zip --split test --threshold 25 --top-k 5` | Re-run: TP 300, FP 1181, FN 86; P .203, R .777, F1 .321; random F1 .264; detector-minus-baseline F1 CI [.042,.071]; 300 labeled images, 386 lesions. Every image has a label; specificity not measurable. |\n| 7, 8, 14, 15, 18 | `backend/app/core/`, `backend/app/models/`, `backend/app/schemas/`, `backend/app/api/v1/` | Framework, database/security configuration, models/schemas and endpoint implementation. Do not infer certification from safeguards. |\n| 15.2 API inventory | Route declarations under `backend/app/api/v1/` | Listed paths map to analysis, auth, cases, health and reports routers. `/auth/google` is present but returns unsupported. |\n| 16, 17 | `backend/app/static/`; `backend/app/api/v1/reports.py` | UI assets and PDF/CSV/JSON on-demand routes. No scheduled report job found. |\n| 19 tests | `tests/` and prior full local run transcript | 2 Dec 2026, default threading: 45 passed, 0 failed, 13 warnings, 69.6 s (`python -m pytest tests -q`). An earlier single-threaded run had 3 environment-related failures. |\n| 20.5 system performance | `tests/test_performance_benchmarks.py` and above test run | Two timing budget failures observed. Do not state that all performance budgets pass. |\n| 21, 22.3 deployment history | `.github/workflows/ci.yml`, `.github/workflows/pages.yml`, `Dockerfile`, `docker-compose.yml`, git history | CI, Pages workflow, container hardening/configuration inspected. Docker daemon independently unavailable; no new container run verified. |\n| 22.4–22.6 live access | `README.md`, `.github/workflows/pages.yml`; attempted web open of listed Pages URL | Workflow exists; web tool could not access the URL. Live availability and public backend are not claimed as independently verified. |\n| 23.1 engineering decisions | Files cited in challenge table and commits `dbd33b5`, `861122f`, `4add6e9`, `ea907e7` | Only included problems that were visible in current source/tests or commit history. |\n| 19.2–19.7 test categorization | `tests/` test modules and CI workflow | API/integration/security/performance/model test code exists. Local aggregate run had failures; no independent browser E2E or penetration test was run for this report. |\n\n## Evaluation commands and environment\n\nExecuted from repository root using `py` (Python 3.11 project environment) with `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1`. Segmentation evaluation and lesion evaluation completed successfully; validation sweep completed and selected threshold 25/top-5. These commands updated the corresponding JSON artifacts listed above.\n\nThe full pytest suite had previously been run as documented in the report; no second full run was made during this document-generation pass. Docker daemon reported no usable server during the deployment check. The attempt to open the Pages URL with the available web lookup returned inaccessible.\n'''
(ROOT/'Report_Source_Map.md').write_text(source,encoding='utf-8')
