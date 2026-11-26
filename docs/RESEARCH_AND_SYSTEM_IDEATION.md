# 🔬 Artery Segmentation & Stenosis Detection: Scientific Ideation & Architecture Dossier

## 1. Executive Summary & Clinical Context

Cardiovascular diseases (CVDs), particularly coronary and peripheral artery diseases caused by atherosclerosis, remain the leading cause of global mortality. **Arterial Stenosis** refers to the abnormal narrowing of the vascular lumen caused by the accumulation of lipid plaques, calcification, or thrombosis. 

In clinical workflows (e.g., Cardiac CT Angiography [CCTA] and Invasive Coronary Angiography [ICA]):
- Clinicians manually trace lumens across hundreds of DICOM CT slices or multi-view projection frames.
- Manual estimation suffers from **high inter-observer and intra-observer variability** (up to 20-30% variance in stenosis grading).
- Fatigue and subtle anatomical variations can cause missed lesions in early stages or overestimation of stenosis in calcified segments (due to blooming artifacts).

### Purpose of this Platform
This system is engineered as an **AI-powered Clinical Decision-Support System (CDSS)** to provide:
1. **Automated, sub-voxel accurate lumen & vessel wall segmentation**.
2. **Topological extraction** (3D centerline skeletonization, bifurcation detection, vascular length & tortuosity).
3. **Deterministic & deep-learning-based stenosis detection & localization**.
4. **CAD-RADS 2.0 compliant severity classification** and percentage diameter narrowing computation:
   $$\text{Stenosis Percentage} = \frac{D_{\text{reference}} - D_{\text{stenosis}}}{D_{\text{reference}}} \times 100\%$$
5. **Explainable AI (XAI)** through Grad-CAM++, attention heatmaps, and orthogonal cross-sectional lumen visualizers.

---

## 2. Landmark Research Papers & Theoretical Grounding

The scientific design of this system is directly synthesized from peer-reviewed literature in medical imaging and computational cardiology:

### A. Artery Segmentation & Centerline Tracking
1. **Isensee et al. (2021)**: *"nnU-Net: a self-configuring method for deep learning-based biomedical image segmentation"*, **Nature Methods**.
   - *Key takeaway*: Medical image segmentation requires precise preprocessing (spacing normalization, intensity clipping by Hounsfield Unit percentile, connected component filtering) more than exotic architectural tweaks. Provides the benchmark baseline.
2. **Oktay et al. (2018)**: *"Attention U-Net: Learning Where to Look for the Pancreas / Tubular Structures"*, **MIDL / arXiv:1804.03999**.
   - *Key takeaway*: Attention gates suppress irrelevant background features (e.g., myocardium, lung parenchyma, rib cage) while enhancing high-gradient vascular boundaries without expanding parameter counts.
3. **Frangi et al. (1998)**: *"Multiscale vessel enhancement filtering"*, **MICCAI 1998**.
   - *Key takeaway*: Multi-scale Hessian matrix eigenvalue analysis ($\lambda_1, \lambda_2, \lambda_3$) provides analytical vesselness response ($R_B, R_A, S$) to enhance tubular geometries prior to DL feature extraction.
4. **ASOCA Challenge Consortium (2021)**: *"Automated Segmentation of Coronary Arteries from Contrast-Enhanced Computed Tomography: The ASOCA Challenge"*, **IEEE Transactions on Medical Imaging (TMI)**.
   - *Key takeaway*: State-of-the-art architectures achieve Dice similarity scores between 0.83 to 0.89 on coronary artery tree lumen segmentation in 3D CCTA volumes.

### B. Stenosis Detection & Quantification
1. **CAD-RADS™ 2.0 (2022)**: *"Coronary Artery Disease - Reporting and Data System 2.0"*, **Journal of the American College of Cardiology (JACC) & Radiology**.
   - Standard clinical consensus for stenosis grading:
     - **CAD-RADS 0**: 0% (Documented absence of plaque or stenosis)
     - **CAD-RADS 1**: 1%–24% (Minimal stenosis)
     - **CAD-RADS 2**: 25%–49% (Mild stenosis)
     - **CAD-RADS 3**: 50%–69% (Moderate stenosis - hemodynamically significant threshold)
     - **CAD-RADS 4A / 4B**: 70%–99% (Severe stenosis; single-vessel or multi-vessel/left-main)
     - **CAD-RADS 5**: 100% (Total occlusion)
2. **ARCADE Challenge (MICCAI 2023)**: *"Automated Region of Interest and Carotid / Coronary Angiography Stenosis Detection"*.
   - *Key takeaway*: Multi-task networks combining semantic segmentation of the vessel tree with anchor-free bounding box regression or centerline profile scanning provide the most robust localization.

### C. Explainable AI & Interpretability
1. **Chattopadhay et al. (2018)**: *"Grad-CAM++: Generalized Gradient-based Visual Explanations for Deep Convolutional Networks"*, **IEEE WACV**.
   - *Key takeaway*: Provides superior pixel-weighting for multiple instances of lesions in a single field of view compared to standard Grad-CAM, crucial for multi-stenosis coronary branches.

---

## 3. Mathematical Formulations & Measurement Protocols

### A. Intensity Normalization & Windowing (HU in CT)
CT images are calibrated in Hounsfield Units (HU):
$$HU = 1000 \times \frac{\mu - \mu_{\text{water}}}{\mu_{\text{water}} - \mu_{\text{air}}}$$
For coronary artery CTA, contrast-enhanced lumen typically ranges between $+150 \text{ HU}$ and $+500 \text{ HU}$.
We apply dynamic cardiac angio windowing:
$$I_{\text{windowed}} = \text{clip}\left(\frac{I - (W_{\text{level}} - W_{\text{width}}/2)}{W_{\text{width}}}, 0, 1\right)$$
Where $W_{\text{level}} \approx 300\text{ HU}$, $W_{\text{width}} \approx 700\text{ HU}$.

### B. Segmentation Loss Functions (Handling Severe Class Imbalance)
Arteries occupy $< 1.5\%$ of the total 3D scan volume. Using standard Cross-Entropy results in catastrophic background bias.
We formulate a compound loss:
$$\mathcal{L}_{\text{total}} = \alpha \mathcal{L}_{\text{Dice}} + \beta \mathcal{L}_{\text{Focal}}$$
Where:
$$\mathcal{L}_{\text{Dice}} = 1 - \frac{2 \sum_{i} p_i g_i + \epsilon}{\sum_i p_i^2 + \sum_i g_i^2 + \epsilon}$$
$$\mathcal{L}_{\text{Focal}} = -\sum_{i} \alpha_t (1 - p_{t,i})^\gamma \log(p_{t,i})$$

### C. Vessel Centerline & Diameter Profiling
1. **Skeletonization via 3D Medial Surface Thinning**:
   Transforms the binary segmentation mask $M \subset \mathbb{R}^3$ into a 1D graph $G = (V, E)$ consisting of centerline points $V$ connected by topological segments $E$.
2. **Euclidean Distance Transform (EDT)**:
   For every voxel $x \in M$, $D(x) = \min_{y \notin M} \|x - y\|_2$.
   The radius $R(v)$ at centerline point $v \in V$ is given by $D(v)$. The lumen diameter is $D_{lumen}(v) = 2 \cdot R(v) \cdot s_{\text{voxel}}$, where $s_{\text{voxel}}$ is isotropic spacing in mm.
3. **Reference Diameter Estimation**:
   To prevent false-positive stenosis detection due to anatomical tapering along distal branches, the reference diameter $D_{\text{ref}}$ is calculated using a rolling moving-average window excluding local troughs:
   $$D_{\text{ref}}(s) = \max \left( \text{median}_{k \in [-K, K]} D(s+k), \frac{D(s-K) + D(s+K)}{2} \right)$$
   $$\text{Stenosis Ratio}(s) = \frac{D_{\text{ref}}(s) - D(s)}{D_{\text{ref}}(s)}$$

---

## 4. End-to-End System Architecture

```mermaid
graph TD
    A[DICOM / Image Upload] --> B[Validation & Anonymization Engine]
    B --> C[Preprocessing & Resampling SimpleITK/MONAI]
    C --> D[Artery Segmentation Engine U-Net / Attention U-Net]
    D --> E[Binary Lumen Mask Post-Processing]
    E --> F[Vessel Centerline & Skeletonization Analyzer]
    F --> G[Cross-Sectional Diameter Profiler]
    G --> H[Stenosis Detection & CAD-RADS Classifier]
    D --> I[Explainable AI Engine Grad-CAM++]
    H --> J[Clinical Finding & Severity Synthesizer]
    I --> J
    J --> K[FastAPI REST API Layer]
    K --> L[PostgreSQL & Audit Database]
    K --> M[Interactive React Clinician Dashboard]
    K --> N[Automated Clinical Report Generator PDF/JSON]
```

---

## 5. Software & Medical Compliance Standards

- **DICOM Conformance**: Reading SOP Class UIDs, Pixel Data, Slice Spacing, Rescale Intercept/Slope via `pydicom` and `SimpleITK`.
- **PHI / HIPAA De-identification**: Strip PatientName, PatientBirthDate, PatientAddress, InstitutionName before persistent caching.
- **Explainability**: Every detection must provide visual evidence (bounding coordinates, centerline marker, Grad-CAM++ heatmap overlay).
- **Clinical Disclaimer**: "AI-Assisted Research & Decision Support Tool. Not for direct standalone diagnostic use without certified radiologist/cardiologist verification."
