# Build Indian ANPR that proves its accuracy

**Bottom line:** A strong final-year project here is not "YOLO detects the plate, an OCR library reads it, a database stores it". It is **a measured Indian ANPR pipeline** that does four things. It tracks each vehicle and votes across frames. It corrects OCR output with Indian registration-mark grammar (state codes, RTO numbers, BH series, one-line and two-line layouts). It sends low-confidence reads to a human review queue instead of writing them blindly into the database. And it reports how much each of these steps adds, on a test set the team collected and split so that no vehicle appears in both training and test data. The evidence supports this framing. **No large, freely downloadable Indian benchmark with text labels exists**; the largest academic set (16,192 images) is unreleased ([Indian_LPR](https://github.com/sanchit2843/Indian_LPR)). Raw pretrained OCR reads Indian plates poorly in the few strict tests available: **22% exact match for EasyOCR on 190 crops** in one informal test ([HF model card](https://huggingface.co/subash1652007/indian-plate-ocr)). Published accuracy figures are often inflated by near-duplicate images shared between training and test splits ([Laroca et al., IJCNN 2023](https://arxiv.org/abs/2304.04653)). Meanwhile, well-documented techniques give large measured gains at low cost: multi-frame voting raised whole-plate accuracy from **64.89% to 78.33%** on one benchmark ([Laroca et al. 2018](https://ar5iv.labs.arxiv.org/html/1802.09567)), and 4-corner rectification raised Indian character accuracy from **66.3 to 75.6** ([Indian_LPR](https://github.com/sanchit2843/Indian_LPR)). The team's 10-step workflow is a sound skeleton. It is missing vehicle tracking, plate rectification, multi-frame aggregation, confidence gating, a split between the vehicle registry and the detection log, a privacy and retention design, and an evaluation harness. Adding these, without exotic models or large GPUs, is what turns a demo into an academically defensible system. ANPR is also becoming national infrastructure in India: NHAI's barrier-less tolling pairs ANPR cameras with FASTag ([NHAI](https://nhai.gov.in/nhai/sites/default/files/2025-09/NHAIPressRelease-NHAI-Gujarat.pdf)). That gives the project real-world relevance, and it raises the cost of a misread.

**How to read this report.** Claims are labelled as **[Fact]** (backed by the cited source), **[Finding]** (a research result reported by a paper or benchmark, with its own caveats), or **[Recommendation]** (engineering judgement for this team). Papers carry **VERIFIED** when their title, authors, venue and headline numbers were confirmed in a registry or abstract, and **UNCERTAIN** when they were seen only in search snippets. Vendor numbers carry **[VENDOR CLAIM]**. Numbers that were reported only in search snippets, or that the researchers could not confirm, are marked as such and should not be quoted in the team's own report without checking. The PDFs in `docs/study/` were treated as background, not as decisions the team has already made. Research status is as of December 2026.

---

## 1. Executive summary: the model is the easy part

**What ANPR is.** [Fact] Automatic Number Plate Recognition (ANPR, also called ALPR) is a multi-stage computer-vision system. It finds a small, often distorted text object in a cluttered outdoor scene, reads it, and checks the result against a known plate grammar. It usually works on video, tracking vehicles and combining readings across frames ([Laroca et al. 2021](https://ar5iv.labs.arxiv.org/html/1909.01754); [Shashirangana et al. 2021](https://doi.org/10.1109/ACCESS.2020.3047929)). OCR is one stage among several. **Localisation, robustness to imaging conditions, and validation and aggregation** are where these systems succeed or fail.

**What the evidence says about Indian plates.** [Finding] Models trained on Chinese or Brazilian data transfer poorly to Indian plates because fonts and designs differ ([Tanwar et al., arXiv 2111.06054](https://arxiv.org/abs/2111.06054)). A CCPD-trained end-to-end network "could not be reused directly" on Indian data ([Nadiminti et al., arXiv 2207.06657](https://arxiv.org/abs/2207.06657)). Indian rules allow **at least 11 legal colour schemes** ([S.O. 2339(E)](https://cgtransport.gov.in/GadgetPDF_File/14072020_mark-compressed14-07-2020.pdf)) as well as both one-line and two-line layouts ([CMVR Rule 50](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)). A commercial competitor claims Indian ANPR accuracy "seldom exceeds 70%" [VENDOR/COMPETITOR CLAIM] ([Plate Recognizer](https://platerecognizer.com/?p=248)). Peer-reviewed Indian ANPR papers mostly pair YOLOv5 with Tesseract or an LSTM OCR. They report mAP or loosely defined accuracy rather than exact-plate accuracy on fair splits ([Hajare et al. 2022](https://doi.org/10.1051/itmconf/20224403044); [Batra et al. 2022](https://doi.org/10.3390/s22145283)).

**Verdict on the team's workflow.** [Recommendation] Keep the 10 steps. Add six things the workflow currently lacks:

1. Optional vehicle detection plus **tracking**, so that each vehicle becomes one unit of work.
2. **Rectification** of the plate crop (perspective warp from four corners).
3. Replacing hard binarisation with **recogniser-appropriate enhancement**, because heavy thresholding can hurt deep OCR.
4. **Format-constrained decoding and confidence gating**, instead of a regex check applied after the fact.
5. **Multi-frame voting**, so the system writes one event per vehicle passage.
6. Separate **vehicle registry** and **detection event** tables, with a human review queue and an audit log.

Wrap all of it in a retention and access-control design that follows DPDP Rule 6, and in an evaluation harness that splits data by plate identity.

**Recommended build.** [Recommendation] The stack:

- **Detection:** a small single-stage detector, fine-tuned on Indian data, exported to ONNX or OpenVINO. Either Ultralytics YOLO26n/s, accepting AGPL-3.0, or an Apache-2.0 alternative.
- **Recognition:** a recognition-only OCR model, either PaddleOCR PP-OCRv6 tiny/small rec or fast-plate-ocr CCT, fine-tuned on real and synthetic Indian crops that include two-row plates.
- **Post-processing:** an Indian grammar decoder.
- **Tracking:** the tracker plus character-position voting.
- **Serving:** FastAPI with a separate inference worker process.
- **Storage:** PostgreSQL with `pg_trgm` for fuzzy plate search.
- **Dashboard:** React with a review queue.

A CPU laptop is enough to run a single-camera demo. Training uses free Kaggle or Colab GPUs.

**The contribution.** [Recommendation] A **fairly evaluated Indian ANPR benchmark and pipeline**: a few thousand self-collected and public plates with exact-string labels, layout flags and condition tags, split by plate identity. Its results should come as an ablation table that adds one component at a time: baseline, then rectification, then fine-tuning, then grammar decoding, then multi-frame voting, then confidence-gated review. This is grounded in published protocols ([Laroca et al. 2022](https://arxiv.org/abs/2201.00267); [Laroca et al. 2023](https://arxiv.org/abs/2304.04653)). No vendor publishes anything comparable for India, and a five-person team can do it in two semesters.

---

## 2. Project overview: ANPR is a pipeline with a grammar and a memory

### 2.1 What ANPR/ALPR is and how it differs from basic OCR

[Fact] Generic OCR assumes text is the main, well-framed content of an image. Tesseract's own documentation says it "expects a page of text" and works best at 300 DPI or more ([Tesseract docs](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)). ANPR inverts those assumptions. The plate is a small region, "often occupy[ing] very few pixels", in a scene full of plate-like text such as shop signs and traffic signs. Strong systems therefore detect vehicles first to cut false positives ([Laroca et al. 2021](https://ar5iv.labs.arxiv.org/html/1909.01754)). The text itself is not language but a **constrained grammar**, and that constraint is a resource: layout-aware post-processing alone added **2.1 percentage points** to mean recognition in Laroca's system ([ar5iv](https://ar5iv.labs.arxiv.org/html/1909.01754)).

| Aspect | Generic OCR app (scanning a document) | ANPR |
|---|---|---|
| Input | Text is the main content: frontal, well lit | Plate is a small region in a cluttered scene; often angled, blurred, at night, dirty or occluded |
| Hard problem | Character recognition | **Finding** the plate, **rectifying** it, reading it, at video rate |
| Text structure | Free-form language; dictionaries help | Short, constrained grammar (e.g., Indian `SS DD XXX NNNN`, BH `YY BH NNNN X(X)`); dictionaries hurt |
| Time | Single image | Video: one vehicle appears in many frames, so the system tracks and votes |
| Output | Text | Structured event: plate, confidence, time, camera, crop, vehicle type, database link |
| Cost of an error | Low | Wrong toll, fine or gate decision; legal and privacy consequences |

### 2.2 Components and how the system works internally

[Fact] A canonical modern pipeline (Laroca et al., IET ITS 2021) has three stages:

1. **Vehicle detection** with a YOLO variant.
2. **Plate detection and layout classification in one step.**
3. **Segmentation-free character recognition**, followed by layout-specific heuristic rules.

It reached **96.9% average end-to-end recognition across eight public datasets from five regions**, at more than 70 FPS on a Titan Xp GPU ([arXiv 1909.01754](https://arxiv.org/abs/1909.01754)). WPOD-Net adds a **rectification** step that unwarps oblique plates into frontal rectangles ([Silva & Jung, ECCV 2018](https://openaccess.thecvf.com/content_ECCV_2018/html/Sergio_Silva_License_Plate_Detection_ECCV_2018_paper.html)). Production systems such as Frigate's LPR add confidence thresholds, a format regex, multi-frame best-read retention, fuzzy matching against known plates, and character-replacement rules ([Frigate docs](https://docs.frigate.video/configuration/license_plate_recognition/)).

```mermaid
flowchart LR
    A[Camera / video file / upload] --> B[Frame grab + skip / motion trigger]
    B --> C{Scene type}
    C -- busy road --> D[Vehicle detector<br/>COCO YOLO: car, motorcycle, bus, truck]
    C -- fixed gate --> E
    D --> E[Plate detector<br/>fine-tuned on Indian data<br/>box + 4 corner keypoints]
    E --> F[Tracker<br/>persistent track_id]
    F --> G[Rectify: perspective warp<br/>+ CLAHE + resize]
    G --> H[Layout split<br/>one-line / two-line]
    H --> I[Recognizer<br/>CTC / CCT, top-k + per-char probs]
    I --> J[Indian grammar decoder<br/>state, RTO, series, number, BH]
    J --> K[Multi-frame vote per track]
    K --> L{Confidence and validity gate}
    L -- high --> M[(Auto-accept event)]
    L -- low / invalid / near-duplicate --> N[(Review queue)]
    M --> O[Registry upsert + event insert + watchlist check]
    N --> O
    O --> P[Dashboard: search, review, alerts, audit]
```

### 2.3 The team's ten-step workflow, critically revised

[Recommendation] The original workflow assumes **one image leads to one read, which leads to one database decision**. Real deployments break all three assumptions. A vehicle passing a camera produces dozens of frames, a single read is often wrong, and a wrong read written straight into a registry creates phantom vehicles.

| # | Original step | Problem | Revision |
|---|---|---|---|
| 1 | Capture image/frame | No control of plate pixel size, shutter or angle; processing every frame wastes compute | Specify capture: ≥15–20 px character height, shutter ≥1/500 s for moving vehicles, a near-perpendicular view ([Eagle Eye AN033](https://www.een.com/wp-content/uploads/2022/06/EE-AN033-Camera-Installation-Considerations-for-LPR_ANPR-20240618.pdf)). Use frame skipping or a motion trigger. Read RTSP streams with a latest-frame reader |
| 2 | Detect plate | Plate-only detection on wide scenes produces false positives on signboards | Detect plates directly at a gate. On roads, detect the vehicle first, then the plate. Add a **tracker** |
| 3 | Extract plate region | An axis-aligned crop of a tilted plate hurts OCR | Predict 4 corners and **rectify** with a perspective warp (66.3 → 75.6 character accuracy on Indian data ([Indian_LPR](https://github.com/sanchit2843/Indian_LPR))) |
| 4 | Preprocess | "Improve readability" often means binarisation, which suits Tesseract but can hurt deep recognisers | Use CLAHE, upscaling and denoising. Binarise only for classical or Tesseract baselines. Treat preprocessing as an **ablation**, not a fixed belief |
| 5 | OCR | Generic OCR, single line, single frame | Use a recognition-only model fine-tuned on Indian crops. Handle **two-row** plates explicitly. Keep top-k candidates and per-character probabilities |
| 6 | Validate and format | A regex applied afterwards can only accept or reject | Use **format-constrained decoding**: choose the most probable string that satisfies the grammar. Store raw, corrected and final strings separately |
| 7 | Check DB | Exact match misses OCR near-misses; separate check-then-insert steps race each other | Fold the check into the write: a transactional **upsert** under a unique constraint. Add **fuzzy near-miss detection** that routes to review rather than auto-merging |
| 8 | Register or update | Conflates "a vehicle exists" with "a vehicle was seen" | Split the **vehicles registry** from the append-only **detections** log. Registering a vehicle is a registry upsert; a sighting is an event insert |
| 9 | Store metadata/images | Full frames of every read are a privacy and storage liability | Store the crop plus a low-resolution context frame, blur faces, and apply a retention job. Record per-stage latency and the model version on every event |
| 10 | Dashboard | Search only | Add the **review queue**, audit log, watchlist alerts and pipeline statistics, with role-based access |
| new | Aggregate | — | **Multi-frame voting per track**, so the system writes one event per vehicle passage |
| new | Evaluate | — | Build an evaluation harness from day one, with plate-disjoint splits, stage-wise metrics and ablations |

### 2.4 Applications, problems solved and limitations

[Fact] In India, NHAI's **Multi-Lane Free Flow (MLFF)** tolling reads FASTag by RFID and the registration number by ANPR camera. The first site was the Choryasi fee plaza on NH-48 in Gujarat: an agreement was signed in August 2025 and a pilot launched around May 2026 ([NHAI press release](https://nhai.gov.in/nhai/sites/default/files/2025-09/NHAIPressRelease-NHAI-Gujarat.pdf); [Autocar India](https://www.autocarindia.com/car-news/india-gets-its-first-barrier-free-tolling-system-in-gujarat-439614)). One report says six plazas processed 1.1 crore vehicles in their first three months ([Autocar Pro](https://www.autocarpro.in/news/barrier-free-tolling-gathers-pace-6-plazas-process-11-cr-vehicles-in-first-3-months-134152)). These are news reports; the researchers fetched no official accuracy requirement. Indian vendors market ANPR for smart cities, red-light enforcement and e-challans ([Vehant](https://www.vehant.com/vehiscan/); [VIVOTEK–Videonetics](https://www.vivotek.com/news-center/news-room/partners-videonetics)).

Applications within a student team's reach include campus or housing-society gate logging, parking entry and exit with dwell time, watch-list alerts for blacklisted vehicles, and fleet-yard logging. The problems ANPR solves are manual logbooks, unrecorded entries and the impossibility of searching history. Barrier-less tolling and enforcement add throughput and audit trails.

[Fact] Limitations persist even in strong research systems. Detection fails when text blocks resemble plates or when vehicles occlude each other. Recognition fails on inclined, shadowed and blurred plates. Accuracy was lowest (**90.0%**) on a moving-camera, small-plate dataset ([Laroca et al. 2021](https://ar5iv.labs.arxiv.org/html/1909.01754)). Surveys note that many methods "operate mostly in daylight" ([Shashirangana et al.](https://doi.org/10.1109/ACCESS.2020.3047929)). They list non-standard formats, motion blur, reflections and limits on processing and memory as persistent failure factors ([Lubna et al., Sensors 2021](https://doi.org/10.3390/s21093028)). Cross-dataset generalisation is poor: average recognition fell from **82.4% to 74.5%** under leave-one-dataset-out testing ([Laroca et al. 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)). On the challenging RodoSol-ALPR test set, **no tested model, including two commercial systems, exceeded 70%** ([same](https://ar5iv.labs.arxiv.org/html/2201.00267)).

---

## 3. Problem statement: Indian plates defeat off-the-shelf readers

Indian vehicle registration marks follow a legal standard on paper: CMVR Rules 50 and 51, S.O. 444(E) as amended, and the HSRP orders. On the road the fleet is heterogeneous. HSRP and pre-HSRP plates coexist. Two-wheelers and autos often carry two-line plates with characters as small as 30–35 mm, compared with 65 mm on cars ([CMVR Rule 51](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)). Legacy state codes (TS, OR, UA, DN) remain valid alongside current ones. Hand-painted commercial plates and illegal decorative fonts persist despite Rule 50 ([arXiv 2211.13194](https://arxiv.org/abs/2211.13194); [VisionPlate_ANPR](https://ieee-dataport.org/documents/visionplateanpr-indian-vehicle-classification-license-plate-detection-and-ocr-dataset)).

General-purpose OCR engines are not trained for this distribution. Public Indian data with text labels is scarce or gated. Published Indian results are hard to trust because they rarely use plate-disjoint splits or exact-match metrics.

**Problem statement for the project report:** *Design, build and rigorously evaluate a camera-to-database system that reliably converts Indian vehicle number plates, including two-line, commercial, EV, BH-series and non-HSRP plates, into validated, de-duplicated, auditable vehicle event records under realistic capture conditions on commodity hardware. Quantify how much each pipeline component (rectification, Indian-data fine-tuning, grammar-constrained decoding, multi-frame voting and confidence-gated human review) contributes to end-to-end accuracy.*

---

## 4. Objectives and scope: build the loop, then measure every link

[Recommendation] The **engineering objectives** are as follows:

1. Accept still images, video files and one live camera stream (webcam or RTSP).
2. Detect and track plates, rectify and recognise them, including two-row layouts.
3. Validate the result against Indian grammars: standard, BH, and configurable special formats.
4. Write one event per vehicle passage, with de-duplication and a review queue.
5. Provide an authenticated dashboard with search, filters, history, review and audit.
6. Run on a CPU laptop for one camera.

The **research objectives** are as follows:

1. Build a condition-tagged Indian test set with plate-disjoint splits.
2. Benchmark at least three pretrained OCR engines against a fine-tuned recogniser.
3. Run ablations for rectification, grammar decoding and multi-frame voting.
4. Report per-stage and end-to-end accuracy and latency, broken down by condition.

| In scope | Out of scope (and why) |
|---|---|
| Plate detection, tracking, rectification, OCR, Indian grammar validation | Owner lookup through VAHAN, Parivahan or third-party "RC lookup" APIs. Access is restricted to authorised entities, and academia gets only aggregated or anonymised data ([Khaitan & Co summary of the MoRTH NTR policy](https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf)) |
| Vehicle registry built from **voluntary, institution-collected** registrations (staff and student vehicles) | Face recognition, driver identification, cross-site tracking of individuals (privacy creep) |
| One live camera; a multi-camera design | City-scale multi-camera deployment, microservices, Kafka, Kubernetes |
| CPU and optional edge deployment study | FPGA or custom-silicon deployment (research-group scale) |
| Synthetic Indian plates for training | Training transformer OCR or super-resolution GANs from scratch |
| Privacy-by-design (retention, RBAC, audit) aligned to DPDP | Legal certification; this report is not legal advice |

---

## 5. Existing system analysis: nobody publishes Indian accuracy, so that is the gap

### 5.1 Open-source and commercial landscape

| System | Type | Detection | OCR engine | India support | Licence / cost | Reported performance | Key limitations |
|---|---|---|---|---|---|---|---|
| OpenALPR (OSS) | C++ library | Classical CV (not confirmed from source) | Tesseract 3.0.4 | No: country option is `us`/`eu` only | AGPL-3.0 | None published | Built on Tesseract 3, OpenCV 2.4 and Ubuntu 16.04 build instructions; effectively unmaintained ([GitHub](https://github.com/openalpr/openalpr)) |
| fast-alpr (+ open-image-models, fast-plate-ocr) | Python library, ONNX | YOLOv9-tiny plate detector | CCT ("Compact Convolutional Transformer") plate OCR | Not declared; India not among listed regions | MIT | OCR 0.47–0.68 ms per plate on an RTX 3090; detector mAP50 0.86–0.97 on the author's own validation set ([fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr); [open-image-models](https://github.com/ankandrew/open-image-models)) | Global model untested on Indian plates; weights licence and training data not documented |
| Frigate NVR LPR | Feature of a network video recorder (NVR) | YOLOv9 plate detector | PaddleOCR-based | Latin script; format regex supported | Open source, free | None published | Vehicle must be detected first; configured per camera; night accuracy depends on the camera ([Frigate docs](https://docs.frigate.video/configuration/license_plate_recognition/)) |
| CodeProject.AI ALPR | NVR plugin (Blue Iris) | PaddleOCR-based | PP-OCRv4 | Generic | Free | None | Broke when PaddleOCR 3.0 changed its API ([GitHub issue](https://github.com/codeproject/CodeProject.AI-ALPR/issues/19)) |
| Plate Recognizer | Cloud API / SDK | Proprietary | Proprietary | "90+ countries" [VENDOR CLAIM] | 2,500 free lookups per month for evaluation; paid tiers from US$50/month. **PoC and demo use count as production** ([pricing](https://platerecognizer.com/pricing/)) | No numbers | Closed; free tier not allowed for public demos |
| Rekor Scout / CarCheck | Cloud / on-premises | Proprietary | Proprietary | Unclear | Commercial | None found | — ([openalpr.com](https://www.openalpr.com/)) |
| Carmen (Adaptive Recognition) | SDK / cameras | Proprietary | Proprietary | India listed | Commercial | "95–100%" [VENDOR CLAIM] ([blog](https://adaptiverecognition.com/blog/traffic-transportation/carmen-anpr-software-engine/)) | No methodology published |
| Hikvision ANPR cameras | Camera with built-in ANPR | Runs on the camera | Runs on the camera | Sold in India | ≈₹43k–65k per unit, marketplace quotes ([IndiaMART](https://m.indiamart.com/impcat/number-plate-reader-camera.html)) | — | Closed; vendor lock-in |
| Vehant, Videonetics | Indian turnkey systems | Proprietary | Proprietary | Yes | Sold through tenders | "High accuracy across… plate formats found on Indian roads" [VENDOR CLAIM] ([Vehant](https://www.vehant.com/vehiscan/)) | No published metrics |
| Indian GitHub projects (e.g., Tkvmaster/ANPR-System) | Student-style pipelines | YOLOv5 | PaddleOCR, with tracking for best read | Yes | Various | Trained on 928 images; README warns of limits ([GitHub](https://github.com/Tkvmaster/ANPR-System)) | Small data; no evaluation protocol |
| Awiros-ANPR-OCR (Hugging Face) | Recogniser model card | — | PP-OCRv5 fine-tune; card claims 558,767 single- and dual-row Indian samples | Claimed | See card | Self-reported, **unverified** ([HF](https://huggingface.co/surendran0m07/anpr-ocr)) | Unverified provenance; a candidate baseline to test, not to trust |

### 5.2 What to build differently

[Finding] Commercial accuracy claims cannot be compared, because no common Indian benchmark exists and vendors publish no methodology. IPVM notes that accuracy depends on the camera, the conditions, and how many false or missed reads a deployment tolerates ([IPVM](https://ipvm.com/reports/4935)). Most Indian open-source repositories are single-frame "YOLO + OCR" pipelines trained on small datasets, with no evaluation protocol.

[Recommendation] The team should borrow Frigate's production logic: thresholds, format regex, multi-frame best read, fuzzy known-plate matching and confusion-character rules. Then it should do what no vendor does: **apply that logic to Indian grammars and publish a transparent, condition-stratified evaluation**. fast-alpr is the cleanest MIT-licensed starting point for a zero-shot baseline, and fine-tuning its OCR on Indian one-row and two-row plates is a natural extension. OpenALPR is worth citing only as historical context.

---

## 6. Computer vision fundamentals: classical operations now serve the deep models

[Finding] A plate system needs a modest set of classical computer-vision operations. They can be used in two ways: (a) as the **whole detector** in a traditional pipeline, or (b) as **pre- and post-processing around a deep detector**. In a modern build, their most valuable job is **rectifying and enhancing the plate crop** (perspective warp, CLAHE, resizing), not detecting the plate. Function names marked [verified] were checked in the OpenCV 4.x tutorial source files ([OpenCV tutorial sources](https://raw.githubusercontent.com/opencv/opencv/4.x/doc/py_tutorials/py_imgproc/py_thresholding/py_thresholding.markdown)). Names marked [std API] are the standard OpenCV 4.x API but were not re-fetched; check them against docs.opencv.org before printing them in the team's report.

### 6.1 Concept reference

| Concept | What it is | Why it matters for plates | OpenCV (`cv2`) |
|---|---|---|---|
| **Digital image** | An H×W×C array of `uint8` values (0–255). OpenCV loads channels in **BGR** order | Every later step manipulates this array. Mixing up BGR and RGB when passing frames to deep-learning models is a classic bug | `imread`, `imwrite` [std API]; NumPy slicing for crops |
| **Acquisition and frame extraction** | Grab frames from a webcam, an RTSP IP camera or a video file; choose resolution and FPS; skip frames | Plate pixel height drives OCR accuracy; shutter speed drives motion blur; processing every Nth frame saves compute | `VideoCapture(0 / "rtsp://…" / "file.mp4")`, `.read()`, `.get(CAP_PROP_FPS)` [std API] |
| **Resizing and normalisation** | Scale to the network's input size (letterboxing for YOLO); scale pixels to [0,1] or standardise them | Detectors expect a fixed input size; recognisers expect a fixed crop size (e.g., 94×24 for LPRNet ([ar5iv](https://ar5iv.labs.arxiv.org/html/1806.10447))) | `resize(img,(w,h), interpolation=INTER_AREA/LINEAR/CUBIC)` [std API] |
| **Grayscale** | *Y = 0.299R + 0.587G + 0.114B* (ITU-R BT.601 weights) | Classical methods and Tesseract work on intensity. Keep colour for plate-type classification | `cvtColor(img, COLOR_BGR2GRAY)`; `COLOR_BGR2HSV` [std API] |
| **Noise filtering** | Gaussian (weighted average), median (removes salt-and-pepper noise), bilateral (weights by both spatial **and** intensity distance, so it preserves edges) | Removes sensor and compression noise. Bilateral filtering keeps character edges sharp before Canny | `GaussianBlur(img,(5,5),0)` [verified]; `medianBlur`, `bilateralFilter(img,11,17,17)` [std API] |
| **Thresholding / binarisation** | Global, Otsu or adaptive threshold | Separates characters from background for segmentation-based OCR. The adaptive version handles shadows across the plate | `threshold(…, THRESH_BINARY+THRESH_OTSU)`, `adaptiveThreshold(img,255,ADAPTIVE_THRESH_GAUSSIAN_C,THRESH_BINARY,11,2)` [verified] |
| **Edge detection** | Sobel gradients; Canny (smooth → gradient → non-maximum suppression → hysteresis) | Plates have dense vertical edges from character strokes, which is the basis of classical plate localisation | `Sobel(gray, CV_64F,1,0,ksize=3)`, `Canny(gray,30,200)` [std API] |
| **Contours** | Boundaries traced around connected regions | Find candidate plate rectangles (classical detection) and candidate characters (segmentation) | `findContours` (returns 2 values in 4.x), `boundingRect`, `minAreaRect`, `approxPolyDP` [std API] |
| **Segmentation** | Partitioning the image into regions by threshold, colour, connected components or a learned model | Character segmentation; colour segmentation of yellow commercial or green EV plates | `connectedComponentsWithStats`, `inRange(hsv, lo, hi)` [std API] |
| **Morphology** | Erode, dilate, open, close, top-hat and black-hat with a structuring element | **Black-hat** brings out dark characters on a light plate; **closing** with a wide kernel merges characters into one plate-shaped blob; **opening** removes specks | `morphologyEx(…, MORPH_BLACKHAT/CLOSE/OPEN)`, `getStructuringElement(MORPH_RECT,(13,5))` [verified] |
| **Perspective transform** | A 3×3 homography *H* that maps 4 source corners to 4 destination corners | **Rectifies angled plates** before OCR, which is the main remedy for errors on inclined plates | `getPerspectiveTransform`, `warpPerspective` [std API] |
| **Enhancement** | Global histogram equalisation; **CLAHE**; gamma correction; unsharp masking; non-local-means denoising | Night, shadow and glare. CLAHE is the standard low-cost choice for plate crops | `equalizeHist`, `createCLAHE(clipLimit=2.0, tileGridSize=(8,8))` [verified]; `LUT`, `addWeighted`, `fastNlMeansDenoising` [std API] |
| **Object detection** | Predicting class and bounding box (optionally keypoints): classical (Haar, HOG+SVM) or deep learning (YOLO, SSD, Faster R-CNN, DETR) | Localising vehicles and plates. This is the stage where deep learning most outperforms classical methods (Section 7) | `CascadeClassifier.detectMultiScale`, `dnn.readNetFromONNX` [std API]; ONNX Runtime |

### 6.2 The key equations, explained

**Otsu's method** picks the threshold *T* automatically. It chooses the *T* that minimises the weighted within-class variance, which works best when the histogram is bimodal ([OpenCV tutorial](https://raw.githubusercontent.com/opencv/opencv/4.x/doc/py_tutorials/py_imgproc/py_thresholding/py_thresholding.markdown)):

$$\sigma_w^2(T) = w_0(T)\,\sigma_0^2(T) + w_1(T)\,\sigma_1^2(T)$$

Here *w₀* and *w₁* are the fractions of pixels below and above *T*, and *σ₀²*, *σ₁²* are the intensity variances of those two classes. A plate with a shadow across half of it is not bimodal, which is why **adaptive thresholding** computes a local threshold for each block: the neighbourhood mean (or Gaussian-weighted sum) minus a constant *C*.

**Sobel** approximates the image gradient with two 3×3 kernels:

$$G_x=\begin{bmatrix}-1&0&1\\-2&0&2\\-1&0&1\end{bmatrix}, \quad G_y = G_x^{\top}$$

The gradient magnitude at each pixel is $\sqrt{G_x^2+G_y^2}$. Character strokes give plates a high density of vertical edges, which is what classical edge-density detectors exploit.

**Perspective rectification** maps image points with a homography *H* (3×3, eight degrees of freedom):

$$[x', y', w']^{\top} = H\,[x, y, 1]^{\top}, \quad (u, v) = (x'/w',\ y'/w')$$

Four corner correspondences determine *H* exactly. This is why the team should annotate **four plate corners** and not only boxes.

**CLAHE** equalises the histogram of each tile (8×8 by default). It clips bins above `clipLimit` and redistributes them, to avoid amplifying noise, then interpolates across tiles to remove seams. Global `equalizeHist` loses detail when bright and dark regions coexist ([OpenCV tutorial](https://raw.githubusercontent.com/opencv/opencv/4.x/doc/py_tutorials/py_imgproc/py_histograms/py_histogram_equalization/py_histogram_equalization.markdown)). **Gamma correction** is *out = 255·(in/255)^γ*, where γ < 1 brightens dark night crops.

### 6.3 Where classical CV still earns its place

[Recommendation] Implement the classical localisation recipe once, as a **baseline**: gray → bilateral filter → Canny → contours → keep 4-vertex polygons with a plausible aspect ratio → warp. It is explainable and fast, and it fails on clutter, angles, two-line plates and plates without crisp borders. That failure is exactly why a learned detector is justified.

In the final system, use classical operations **after** detection: rectification from predicted corners (or from `minAreaRect`/`approxPolyDP` inside the box), CLAHE and resizing. [Inference] Heavy binarisation probably *hurts* deep recognisers trained on RGB or grayscale crops, so do not apply Tesseract-style thresholding to CRNN or PaddleOCR inputs. This is inferred from how those models are trained and is not directly sourced, so test it as an ablation (Section 16, E3).

[Finding] No benchmark was found that quantifies the gain from CLAHE or deskewing on Indian plates. That makes it an experiment the team can own.

---

## 7. Number plate detection techniques: fine-tuned one-stage detectors win, classical methods serve as baselines

### 7.1 Technique comparison

| Approach | How it works | Pros | Cons | Compute | Suitability |
|---|---|---|---|---|---|
| **Classical edges/contours + heuristics** | Gray → bilateral → Canny or vertical Sobel → morphological close → contours → shape filters | No training data; explainable; fast on CPU | Brittle with clutter, angle, low light, Indian decorated or two-line plates; many hand-tuned thresholds | Very low | **Baseline only** |
| **Colour-based** | HSV `inRange` on plate background colours (white, yellow, green, black…) | Uses India's colour coding; can also output a vehicle category | Fails under colour casts, night IR (grayscale) and faded plates | Very low | Auxiliary **plate-type classifier**, not the main detector |
| **Haar cascade** (Viola–Jones, 2001) | Haar-like features from an integral image; AdaBoost; an attention cascade; multi-scale sliding window | Fast on CPU; built into OpenCV | OpenCV ships **only Russian plate cascades** ([OpenCV data](https://github.com/opencv/opencv/tree/4.x/data/haarcascades)); upright frontal plates only; many false positives | Low | Baseline at most; no official Indian cascade exists |
| **HOG + linear SVM** (Dalal & Triggs, 2005) | Histograms of oriented gradients → SVM → sliding window + non-maximum suppression (NMS) | Trainable on small data; explainable | Rigid template; poor with rotation, scale and occlusion | Low–medium | Optional "classical ML" baseline |
| **YOLO** (one-stage CNN; Ultralytics v8/11/26) | One forward pass predicts boxes over a multi-scale grid; NMS, or NMS-free in YOLO26 | Best speed/accuracy trade-off; easy fine-tuning; exports to ONNX/OpenVINO/TFLite | **AGPL-3.0**; small distant plates need a higher input size; needs labelled Indian data | Low (n/s) | **Recommended primary detector** |
| **SSD / RetinaNet** | Multi-scale anchors; focal loss | Permissive licences in torchvision | Generally behind modern YOLO | Medium | Option if AGPL is a problem |
| **Faster R-CNN** | Region proposals → RoI pooling → refinement | Accurate localisation | Not real time on CPU | High | Comparison experiment only |
| **RT-DETR / DETR** | CNN backbone plus a transformer that predicts a set of boxes (no NMS) | NMS-free; Apache-2.0 implementations ([lyuwenyu/RT-DETR](https://github.com/lyuwenyu/RT-DETR)) | Heavier; needs more data and a GPU | Medium–high | Licence-clean alternative or advanced comparison |
| **WPOD-Net** (Silva & Jung, 2018) | Detects **and unwarps** distorted plates in one network | Rectification built in | Old stack (TensorFlow 1.x, Python 2.7); CPU "pretty slow" ([GitHub](https://github.com/sergiomsilva/alpr-unconstrained)) | Medium | Inspiration; the modern equivalent is a keypoint (YOLO-pose style) model predicting 4 corners |

The Haar and HOG descriptions are standard textbook material. The original papers were not re-fetched in this research.

### 7.2 Vehicle-first or plate-direct?

[Finding] Detecting vehicles first reduces false positives from text blocks such as traffic signs and shop phone numbers. It also narrows the search region for small plates ([Laroca et al. 2021](https://ar5iv.labs.arxiv.org/html/1909.01754)). WPOD-Net's reference code follows the same vehicle → plate → OCR flow ([alpr-unconstrained](https://github.com/sergiomsilva/alpr-unconstrained)).

[Recommendation] Choose by scene:

- **Fixed gate or parking camera:** the vehicle fills the frame, so detect plates directly with one model. This is faster.
- **Road scene:** run a COCO-pretrained detector first. The classes car, motorcycle, bus and truck need **no training** and give vehicle type for free. Then detect plates inside each vehicle crop.

Make the mode configurable and evaluate both.

### 7.3 Pretrained detectors, model generations and licensing

[Fact] As of late 2026, Ultralytics calls **YOLO26** its latest model. YOLO26 adds:

- an optional NMS-free end-to-end head;
- removal of DFL;
- ProgLoss;
- **STAL (Small-Target-Aware Label Assignment)**;
- the MuSGD optimiser.

A P2 small-object head is offered as a YAML config only, with **no pretrained weights** ([Ultralytics YOLO26](https://docs.ultralytics.com/models/yolo26/)).

**Licence warning.** [Fact] Ultralytics code and models are **AGPL-3.0** unless an Enterprise licence is bought. Models trained on your own data from Ultralytics checkpoints default to AGPL-3.0. Serving through "a SaaS platform, API, or other private system" requires releasing the complete source of the derivative work. AGPL is described as suitable for "University coursework" ([Ultralytics licensing](https://www.ultralytics.com/license)). [Gap] Whether exported ONNX weights escape AGPL is legally unsettled.

| Model (COCO, 640 px) | mAP50-95 | CPU ONNX ms | GPU TensorRT FP16 ms | Params (M) |
|---|---|---|---|---|
| YOLO11n | 39.5 | 8.66 | 0.399 | 2.6 |
| YOLO11s | 47.0 | 19.01 | 0.523 | 9.4 |
| YOLO26n | 40.9 | 5.49 | 0.447 | 2.4 |
| YOLO26s | 48.6 | 15.83 | 0.592 | 9.5 |

*Source: [Ultralytics YOLO11](https://docs.ultralytics.com/models/yolo11/) and [YOLO26](https://docs.ultralytics.com/models/yolo26/) docs. CPU = 8 cores of AMD EPYC 9655, ONNX Runtime 1.32, FP32. Latency **excludes pre-processing and NMS**. "Up to 43% faster CPU" for YOLO26n over YOLO11n is a [VENDOR CLAIM] measured on one Intel Xeon. COCO mAP measures general model capacity, not plate accuracy.*

[Fact] Off-the-shelf plate detectors exist. **open-image-models** (MIT code) publishes YOLOv9 plate detectors, for example `yolo-v9-t-384` (P 0.942, R 0.863, mAP50 0.92) and `yolo-v9-s-608` (mAP50 0.966). These numbers come from the author's own undocumented validation set, and the **weights licence and training data are not stated** ([open-image-models](https://github.com/ankandrew/open-image-models)). Many Hugging Face plate detectors show no licence. One YOLOS-based model is listed as Apache-2.0 ([HF nickmuchi](https://huggingface.co/nickmuchi/yolos-small-finetuned-license-plate-detection)). None was found to be clearly trained on Indian plates.

[Recommendation] Run a pretrained generic plate detector **zero-shot** on the Indian test split. Then fine-tune a small detector on Indian data and report the gain. That "pretrained vs Indian fine-tune" comparison is itself a result. Plates are small objects, so try `imgsz` 960 and YOLO26's STAL, and optionally the P2 config trained from scratch.

---

## 8. OCR techniques: segmentation-free recognisers, constrained by Indian grammar

### 8.1 What OCR is and how it works internally

[Fact] OCR turns pixels into a character string. The classical pipeline has six stages: **preprocess → binarise → find and segment characters → extract features → classify each character → post-process**. Tesseract's documentation describes the same chain. It recommends 300 DPI-equivalent resolution, a roughly 10 px border, and dark text on a light background. It also advises disabling dictionaries (`load_system_dawg`, `load_freq_dawg`) for non-dictionary text such as plates ([Tesseract ImproveQuality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)).

Classical character extraction (textbook background, no specific source fetched) works as follows:

1. **Connected-component analysis.** Each blob of foreground pixels, filtered by height, width and aspect ratio, becomes a candidate character. **Vertical projection profiles** are an alternative: column sums whose valleys mark the gaps between characters.
2. **Classification.** Each blob is resized to a fixed grid and classified by template matching, by HOG/zoning features with k-NN or SVM, or by a small CNN.

The weak point is segmentation. Touching characters, screws, borders, the HSRP "IND" strip and dirt all break it. Once a character is mis-segmented, no classifier can recover it.

### 8.2 Segmentation-free recognition: CRNN and CTC

[Fact] Modern OCR reads the whole line at once. **CRNN** works in three steps ([Shi, Bai & Yao, TPAMI 2017](https://doi.org/10.1109/TPAMI.2016.2646371)):

1. A CNN collapses the image height into *T* feature columns.
2. A BiLSTM gives each column context from both directions.
3. A softmax gives, for each column, a probability distribution *y*ᵗ over the alphabet plus a special **blank** symbol.

EasyOCR's recogniser is explicitly CRNN-based ([EasyOCR](https://github.com/JaidedAI/EasyOCR)).

**CTC** ([Graves et al., ICML 2006](https://www.cs.toronto.edu/~graves/icml_2006.pdf); link from prior knowledge, worth spot-checking) solves a labelling problem. The training label is just `MH12AB1234`, with no record of which column holds which character. CTC defines a collapse function *B* that first merges repeated symbols and then deletes blanks. The probability of a label sums over every column-level path that collapses to it:

$$p(l \mid x) = \sum_{\pi \in B^{-1}(l)} \prod_{t=1}^{T} y^{t}_{\pi_t}, \qquad \mathcal{L}_{CTC} = -\log p(l \mid x)$$

A forward–backward dynamic program computes this efficiently. The blank is what allows genuine double letters: "AA" must be emitted as "A-A". Decoding can be greedy (best path), beam search, or **template-constrained beam search**. The last option is the hook for Indian grammar.

**LPRNet** is a CNN-only plate recogniser trained with CTC, with "no RNN" and a 94×24 input. It returns the first top-N beam candidate that matches a country template, which added **0.4–0.6%** accuracy ([LPRNet](https://ar5iv.labs.arxiv.org/html/1806.10447)).

**Attention and transformer recognisers** work differently:

- **PARSeq** learns "an ensemble of internal autoregressive language models" ([arXiv 2207.06966](https://arxiv.org/abs/2207.06966v1)).
- **TrOCR** pairs a ViT encoder with a text decoder.
- **PP-OCRv6** uses an attention (NRTR) head **only during training**, as a teacher, and keeps fast CTC decoding for inference ([PP-OCRv6 paper](https://arxiv.org/html/2606.13108)).

The trade-off is that implicit language models can produce plausible-looking but wrong strings. The Indian TrOCR model card itself warns that "outputs can be wrong even when they look valid" ([HF card](https://huggingface.co/subash1652007/indian-plate-ocr)).

**Character-detection recognisers** such as CR-NET (YOLO layers that detect each character) handle any layout by sorting character boxes by row and then by x. The cost is per-character box labels ([Laroca et al. 2021](https://arxiv.org/abs/1909.01754)).

### 8.3 Engine comparison

| Engine | Recogniser | Licence | Plate-specific? | CPU feasible | Two-row support | Fine-tuning | Indian-plate evidence |
|---|---|---|---|---|---|---|---|
| **Tesseract 5** | LSTM line OCR (+ legacy engine) | Apache-2.0 | No (document OCR) | Yes | Manual row split | Hard (tesstrain) | Weak; depends heavily on preprocessing. The whitelist reportedly had no effect under LSTM-only mode in 4.x ([issue #998](https://github.com/tesseract-ocr/tesseract/issues/998)); test it on v5 |
| **EasyOCR 1.7.2** (Sept 2024) | CRAFT detector + CRNN (ResNet/VGG → BiLSTM → CTC) | Apache-2.0 | No | Yes; slow if CRAFT runs | Separate boxes, or `paragraph=True` | Moderate | **22% raw, 31% with format rules** (190 crops, informal) ([HF card](https://huggingface.co/subash1652007/indian-plate-ocr)); development slow since 2024 |
| **PaddleOCR PP-OCRv6** (11 June 2026, v3.7.0) | LCNetV4 + LightSVTR + CTC (NRTR head in training only) | Repository generally Apache-2.0 (confirm from the LICENSE file) | No | Yes (tiny/small rec) | Detector boxes per row | Good (config-driven) | Most often ranked first in student papers, but **no rigorous Indian benchmark** |
| **LPRNet** | CNN + CTC, no RNN | Various re-implementations | Yes | Yes | Not addressed | Train from scratch | 94–95% on a private Chinese set; about 90% in an independent test (search snippet) ([arXiv 2203.14298](https://arxiv.org/pdf/2203.14298)) |
| **fast-plate-ocr** | CCT transformer, fixed character slots | MIT | Yes | Yes (ONNX) | Not documented | Good (notebook, CLI) | None found; India is not a listed region ([GitHub](https://github.com/ankandrew/fast-plate-ocr)) |
| **TrOCR fine-tune** | ViT encoder + text decoder | Base MIT; community weights non-commercial | Through fine-tuning | Slowish | Listed as a weak spot | Moderate (Hugging Face) | **67% exact match**, best of 15 epochs, called "optimistic" by its author ([HF card](https://huggingface.co/subash1652007/indian-plate-ocr)) |
| **PARSeq** | Permutation language-model transformer | Repository licence not checked | Through fine-tuning | GPU preferred | 2D attention can learn the layout | Moderate | Used for Indian truck plates (YOLOv7 + PARSeq, 95.82% on the authors' own data; metric type unclear) ([arXiv 2211.13194](https://arxiv.org/abs/2211.13194)) |
| **Character detector** (YOLO on characters / CR-NET) | Per-character detection | Depends | Yes | GPU preferred | Natural: cluster boxes by row | Needs character boxes | 96.9% average end-to-end on 8 **non-Indian** datasets ([DOI](https://doi.org/10.1049/itr2.12030)) |

**PP-OCRv6 numbers are Baidu's own in-house benchmarks.** [VENDOR-PUBLISHED] Weighted recognition accuracy is 83.2% (medium), 81.3% (small) and 73.5% (tiny). End-to-end CPU latency on an Intel Xeon 8350C is 0.20–0.32 s per *full document image* for the tiny tier, with model sizes of 1.5M/7.7M/34.5M parameters ([arXiv 2606.13108](https://arxiv.org/html/2606.13108)). The v5 documentation and the v6 paper give different numbers for PP-OCRv5 (0.8401 vs 78.1%), so do not mix the two benchmark versions. No independent plate benchmark of PP-OCRv6 exists. fast-plate-ocr's speed figures (0.47–0.68 ms per plate on an RTX 3090) are the author's own, and no CPU numbers are published.

### 8.4 What published Indian comparisons actually show

[Finding, mostly UNCERTAIN] Indian head-to-head comparisons are small, single-dataset studies whose full texts the researchers could not retrieve:

- A YOLOv8 study reports PaddleOCR at **99%** ([Semantic Scholar](https://www.semanticscholar.org/paper/License-Plate-Detection-using-YOLO-v8-and-of-and-Reddy-Shruthi/a059d87e2454b962995aef2a12f558a1963fb1cd)). UNCERTAIN, search snippet only.
- Another reports EasyOCR >95% against Tesseract 90% ([ResearchGate](https://www.researchgate.net/publication/367196316_Comparative_Analysis_of_EasyOCR_and_TesseractOCR_for_Automatic_License_Plate_Recognition_using_Deep_Learning_Algorithm)). UNCERTAIN.
- A third reports EasyOCR 70% against Tesseract 68% ([ResearchGate](https://www.researchgate.net/publication/386163765_Real-Time_Car_License_Plate_Recognition_System_A_Comparative_Study)). UNCERTAIN.

Community tests using strict exact-match metrics show much lower absolute numbers, such as the 22% for raw EasyOCR above.

[Inference] The spread has identifiable causes: character accuracy versus whole-plate exact match, tiny clean test sets, whether post-processing was included, and one-row-only test sets. The metric gap alone is large. If ten characters were each read correctly with probability 0.95, independently, whole-plate exact match would be about *0.95¹⁰ ≈ 0.60*. This is illustrative arithmetic, not a sourced figure.

### 8.5 Handling two-row Indian plates

[Fact] Rule 50(3) fixes the two-line split: **State code + RTO code on the first line, and the rest on the second** ([CMVR](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)). That gives a structural prior: the top line matches `[A-Z]{2}\d{1,2}`.

| Option | How | Trade-off |
|---|---|---|
| (a) Row split + one-line recogniser | Split at the valley of the horizontal projection profile (or use detector boxes); read top then bottom; concatenate | Simple; reuses any OCR; fails if the split is wrong |
| (b) Stitch rows side by side | Place the bottom row to the right of the top row so a one-line CTC model can read it | A common trick; no source verified in this research |
| (c) Train on whole two-row crops | A fixed-slot or attention recogniser learns the reading order | Needs enough two-row samples |
| (d) Character detection | Run YOLO on characters, cluster them by y-centre, sort by x | Most robust to layout; needs per-character labels (about 10× the annotation effort) |

[Recommendation] Use (a) for the pretrained baseline and (c) or (d) as the custom contribution. **Report accuracy separately for one-row and two-row plates.** No peer-reviewed Indian two-row benchmark was found ([literature notes; ICPR 2018 multi-line paper exists](https://doi.org/10.1109/ICPR.2018.8546200)).

### 8.6 Pretrained or fine-tuned?

[Finding] Pretrained general OCR is fine for a demo on clean one-row car plates. It is **not adequate** for a defensible evaluation on Indian traffic. Fine-tuning a small model on about 1,500 Indian crops raised exact match from 22% (raw EasyOCR) to 44–67% across epochs ([HF card](https://huggingface.co/subash1652007/indian-plate-ocr)). That comes from a small, informal test, but the direction is clear.

[Recommendation] Plan for fine-tuning from day one. Use pretrained Tesseract, EasyOCR, PaddleOCR rec, fast-plate-ocr and the Awiros card model as **baselines**. Then fine-tune one lightweight recogniser (PP-OCRv6 tiny/small rec, or fast-plate-ocr CCT) on 2,000–5,000 real Indian crops plus synthetic plates, oversampling two-row and difficult plates. For plates, skip PaddleOCR's text detector entirely and run only the recogniser on each row crop.

---

## 9. Indian number plate standards: a grammar with legacy codes, two layouts and eleven colour schemes

### 9.1 Legal basis and the standard format

[Fact] The legal skeleton comes from **S.O. 444(E) of 12 June 1989**, issued under s.41(6) of the Motor Vehicles Act. Each State or UT gets a group of letters, "followed by the code number of the Registering Authority to be allotted by the State Government… and not exceeding four figures" ([AP Transport reproduction of S.O. 444(E)](https://www.aptransport.org/html/pdf/the_registration_mark_for_vehicles_at_a_glance.pdf)). Two CMVR rules govern how the mark is displayed ([CMVR 1989 consolidated](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)):

- **Rule 50** covers the plate itself: plate material, "English" letters and "Arabic numerals", black on white for non-transport vehicles and black on yellow for transport vehicles, and two-line or one-line layouts.
- **Rule 51** sets minimum character sizes: 65 mm high, 10 mm thick and 10 mm spacing for most motor vehicles. Motorcycle rear plates use 35–40 mm; motorcycle front plates use 30 mm, or 15 mm under 70 cc.

The commonly described format has four parts ([Wikipedia, secondary](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)):

1. a 2-letter state code;
2. an RTO number, usually 2 digits (Delhi writes single digits without a leading zero, e.g., `DL 1`);
3. 0–3 series letters;
4. a number of 1–4 digits, printed with leading zeros.

[Gap] **No central rule found fixes the series-letter count or excludes I and O from ordinary state series.** Those come from secondary sources and state practice, so treat them as soft priors, not hard rejections. No official typeface specification for the registration characters was found. The only specified font is for the hot-stamped "INDIA" inscription.

### 9.2 State/UT codes and RTO codes

[Fact] The verified changes to the state-code list:

| Change | Instrument | Notes |
|---|---|---|
| CG (Chhattisgarh) and UA (Uttaranchal) added | S.O. 1080(E), 30 Nov 2000 | UA was later replaced by UK; that date is secondary only |
| JH (Jharkhand) added | S.O. 14(E), 5 Jan 2001 | ([AP Transport](https://www.aptransport.org/html/pdf/the_registration_mark_for_vehicles_at_a_glance.pdf)) |
| LA (Ladakh) added | S.O. 4262(E), 25 Nov 2019 | ([MoRTH](https://morth.gov.in/sites/default/files/notifications_document/S.O.%204262(E)%20dated%2025%20th%20November%20Registration%20Mark%20for%20Ladakh%20LA.pdf)) |
| DN + DD merged into DD | S.O. 295(E), 22 Jan 2020, effective 26 Jan 2020 | ([MoRTH](https://morth.gov.in/sites/default/files/notifications_document/SO%20295.pdf)) |
| Telangana TS → TG | S.O. 1306(E), 12 Mar 2024 | New registrations from 15 Mar 2024; **existing TS vehicles keep TS** ([MoRTH](https://morth.gov.in/sites/default/files/notifications_document/8-SO%201306(E)%2012%20March%202024%20TG%20registration%20mark%20Telangana.pdf); [Telangana Today](https://telanganatoday.com/tg-series-for-new-vehicle-registration-from-friday)) |
| OR → OD; UA → UK; PN → PB | Amending notifications not found | Dates are secondary only ([Wikipedia](https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India)) |

[Recommendation] Whitelist the **36 current codes** (AN, AP, AR, AS, BR, CG, CH, DD, DL, GA, GJ, HP, HR, JH, JK, KA, KL, LA, LD, MH, ML, MN, MP, MZ, NL, OD, PB, PY, RJ, SK, TG, TN, TR, UK, UP, WB; list per Wikipedia, secondary) plus the **legacy codes OR, UA, TS and DN**, flagged as legacy. RTO codes are allotted by each state. Several RTOs can share a district, and some numbers are reserved, for example Meghalaya's ML 01 for government vehicles. Build a versioned `state → valid RTO numbers` data file from Parivahan and state transport sites ([AP Transport codes](https://aptransport.org/html/registration-statecodes.html)). The researchers did not retrieve a machine-readable list.

### 9.3 Layouts, colours and categories

[Fact] Rule 50(3): the mark "shall be exhibited in two lines, the State code and registering authority code forming the first line and the rest forming the second line". The front mark may be one line, and one line is allowed where the rear has no room. Motorcycle front marks may sit on the mudguard. Transport vehicles also paint the mark on the body sides ([CMVR](https://cgtransport.gov.in/Notification/CMVR_1989.pdf); [Kolkata Traffic Police](https://kolkatatrafficpolice.gov.in/guidelines_for_registration_marks.html)).

The authoritative colour table is **S.O. 2339(E) of 14 July 2020** ([Gazette copy](https://cgtransport.gov.in/GadgetPDF_File/14072020_mark-compressed14-07-2020.pdf)):

| Class of vehicle | Characters | Background |
|---|---|---|
| Non-transport (private) | Black | White |
| Transport (commercial) | Black | Yellow |
| Transport under rent-a-cab (self-drive rental) | Yellow | Black |
| Rent-a-cab, battery-operated | Black | Green |
| Battery-operated, non-transport (private EV) | White | Green |
| Battery-operated, transport (commercial EV) | Yellow | Green |
| Diplomatic consular / mission | White | Deep blue |
| Consular post (CC/UN/IOC) | Yellow | Deep blue |
| Home-based non-diplomatic official | White | Light green |
| **Temporary registration** | **Red** | **Yellow** |
| Vehicles in possession of dealers | White | Red |

**Temporary plates are red characters on a yellow background under S.O. 2339(E).** Some older secondary sources describe white-on-red temporary plates, which conflicts with the gazette. The temporary *format* (`T MMYY SS NNNN X(X)`) is secondary-only and **unverified**. The trade format (`… TC NNNN`), military plates (broad arrow, year, class letter, 6-digit serial, check letter) and the President's and Governors' plates are also **unverified** from official sources. Diplomatic marks follow CMVR Rules 76, 76-A and 76-B (mission number + CD/CC/UN + vehicle number). Rows 8–9 of S.O. 2339(E) pair the codes differently from Rule 76, which may be a drafting or text-extraction artefact.

### 9.4 BH (Bharat) series

[Fact] **G.S.R. 594(E) of 26 August 2021**, in force from 15 September 2021, created the mark **YY BH #### X(X)**, where:

- YY is the year of first registration;
- #### runs from 0001 to 9999;
- the suffix runs "A, B, C … and then AA, AB … to ZZ excluding 'I' & 'O'" ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=1749764); [Himachal copy of notification](https://himachal.nic.in/WriteReadData/l892s/3_l892s/bh-19454493.pdf)).

PIB's summary says "AA to ZZ", but the notification text includes single letters, so **accept a 1–2 letter suffix**. G.S.R. 879(E) of 14 December 2022 changed eligibility and documentation rules, not the format ([MoRTH](https://morth.gov.in/sites/default/files/notifications_document/MVL-23rd-GSR879(E)-dated-14%20Dec%202022-BH%20series.pdf)). BH marks **put digits first**, so the parser must try the BH grammar before the standard one.

### 9.5 HSRP

[Fact] HSRP began with the **Motor Vehicles (New High Security Registration Plates) Order 2001** (S.O. 814(E)) and CMVR Rule 50(1). The plate is a 1 mm aluminium plate with an embossed border. Its security features are:

- a 20×20 mm chromium **hologram with a blue chakra** at the top left;
- **"IND" in blue** at the left;
- a laser-branded identification number of **at least 7 digits**, preceded by 2 vendor letters, at the bottom left;
- a hot-stamping film carrying "INDIA" at 45°;
- snap locks;
- a third-registration windshield sticker ([CMVR consolidated](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)).

The **2018 HSRP Order** (S.O. 6052(E), 6 December 2018) moved supply to manufacturers for vehicles from 1 April 2019, with colour-coded fuel stickers ([MoRTH](https://morth.gov.in/sites/default/files/circulars_document/Compliance%20of%20Honourable%20supreme%20courts%20order.pdf); [LatestLY, secondary](https://www.latestly.com/india/news/new-colour-coded-fuel-stickers-high-security-registration-plates-mandatory-on-all-cars-sold-from-april-2019-govt-526663.html)). A "10-digit laser PIN" claim is **not verified**; the primary 2001 text says at least 7 digits.

[Inference] For OCR, the "IND" strip, the hologram, the laser PIN and the faint "INDIA" pattern are all non-registration text that the reader must ignore. Mask the left strip, and filter by character height: the PIN digits are 5 mm tall against 65 mm registration characters.

### 9.6 Validation regex and logic

[Recommendation] Treat the patterns below as a configurable design, not an official standard. Apply them to a **normalised** string: uppercase, with spaces, hyphens, dots, a leading "IND" and non-alphanumerics removed, and two-line output joined top then bottom.

```text
STATE  = (AN|AP|AR|AS|BR|CG|CH|DD|DL|GA|GJ|HP|HR|JH|JK|KA|KL|LA|LD|MH|ML|MN|MP|MZ|NL|OD|PB|PY|RJ|SK|TG|TN|TR|UK|UP|WB|OR|UA|TS|DN)
                                                    # last four = legacy, flag but accept
BH         : ^(\d{2})BH(\d{4})([A-HJ-NP-Z]{1,2})$   # verified format; check YY >= 21 and <= current year
Standard   : ^(STATE)(\d{1,2})([A-Z]{0,3})(\d{1,4})$ # strict variant: series [A-HJ-NP-Z]{0,3}, number \d{4}
Temporary  : ^T(\d{2})(\d{2})(STATE)(\d{4})([A-Z]{1,2})$  # FORMAT UNVERIFIED (colour verified: red on yellow)
Trade      : ^(STATE)(\d{1,2})([A-J])(\d{4})TC(\d{4})$    # UNVERIFIED
Diplomatic : ^(\d{1,3})(CD|CC|UN|CDP|CCP)(\d{1,4}[A-Z]?)$ # structure from CMVR r.76; digit counts unverified
```

The parsing logic has six parts:

1. **Try grammars in priority order:** BH → standard → temporary → trade → diplomatic.
2. **Anchor from both ends.** The first 2 characters are the state; the last 1–4 digits are the number. Enumerate splits of the middle into RTO (1–2 digits) and series (0–3 letters), because `DL3CAB1234` could otherwise parse more than one way.
3. **Correct look-alike characters by position.** In digit slots map O/D/Q→0, I/L→1, Z→2, S→5, G→6, B→8. In letter slots apply the reverse mapping.
4. **Score each candidate.** Use the sum of the recogniser's log-probabilities, minus penalties for each substitution and for legacy codes. Check the RTO number against the per-state table.
5. **Never correct silently.** Store `ocr_raw`, `ocr_corrected`, the edit list and a status (VALID / CORRECTED / INVALID_FORMAT).
6. **Know the pitfalls:**
   - Over-aggressive correction can turn a misread into a *different, valid, real* plate. This is the most dangerous failure for a database.
   - The strict I/O exclusion can reject genuine legacy plates.
   - Requiring exactly 4 digits rejects older short numbers unless they are left-padded.

**Better than hard character swapping: constrained decoding.** Keep the recogniser's top-k beams or its per-position probability matrix, and choose the highest-probability string the grammar accepts. LPRNet does this with country templates ([LPRNet](https://ar5iv.labs.arxiv.org/html/1806.10447)), and Laroca's layout-specific rules added 2.1 points ([ar5iv](https://ar5iv.labs.arxiv.org/html/1909.01754)).

### 9.7 India-specific challenges

[Fact] The fleet mixes HSRP and older plates, because manufacturer-fitted HSRP started only in April 2019 ([CMVR](https://cgtransport.gov.in/Notification/CMVR_1989.pdf)). Plates vary in layout (one or two lines, mudguard plates, painted marks on truck bodies), in colour (11 legal schemes) and in grammar (variable-length RTO and series fields, BH order reversal, legacy codes). Two-wheeler characters can be as small as 15–35 mm. Non-English scripts and stickers are illegal under Rule 50 but appear on the road. No official data on how common they are was found.

[Inference] Expect dirt and fading, slogans near the plate, decorative fonts, regional-script plates, dense mixed traffic with occlusion, low-resolution CCTV, glare on reflective sheeting at night, HSRP clutter, and hand-lettered commercial plates. Each argues for detection trained on Indian data, explicit two-line handling, a plate-colour classifier, and grammar post-processing.

---

## 10. Dataset analysis: India has no open, text-labelled benchmark, so the team should build one

### 10.1 Available datasets

| Dataset | Link | Size | Annotation format | Geography | Licence / access | Academic suitability |
|---|---|---|---|---|---|---|
| Indian Licence Plate Dataset in the wild (Tanwar et al. 2021) | [arXiv 2111.06054](https://arxiv.org/abs/2111.06054); [GitHub](https://github.com/sanchit2843/Indian_LPR) | 16,192 images, 21,683 plates | 4-corner plate + character annotations | India | **Not publicly released**; authors are reviewing the legal side | Cite its baselines (FCOS AP 0.831; LPRNet character accuracy 75.6 with 4-point vs 66.3 with 2-point crops) as rough references only |
| Indian Number Plate Dataset (IURS/NPDS), Mendeley | [Mendeley](https://data.mendeley.com/datasets/sxrnr7hwtk/1) | 19,309 images (640×640) | COCO boxes (Roboflow); **no text labels mentioned** | India (Gujarat authors) | CC BY 4.0; v1, 15 Sep 2026 | Good for detector training. **Ships 3 augmented copies per source image, so group before splitting** |
| Indian Number Plate Character Dataset (IURS–ANPRINR) | [Mendeley](https://data.mendeley.com/datasets/znghtgfnnf/1) | Not verified | Character-level | India | See page | Contents unverified |
| VisionPlate_ANPR (Amrita) | [IEEE DataPort](https://ieee-dataport.org/documents/visionplateanpr-indian-vehicle-classification-license-plate-detection-and-ocr-dataset) | 3.85 GB detection + 2.72 GB OCR; image count not stated | YOLOv8 boxes (Vehicle, License Plate) + **OCR crops with text** | India, including hand-painted commercial plates | CC BY 4.0, but **needs an IEEE DataPort subscription** | Valuable if the college has access |
| Kaggle "Indian License Plates with Labels" | [Kaggle](https://www.kaggle.com/datasets/kedarsai/indian-license-plates-with-labels) | Unverified (a reseller page says 181 images) | Unverified | India | Unverified | Small supplement |
| DataCluster Labs Indian Number Plates | [HF sample](https://huggingface.co/datasets/Dataclusterlabspvtltd/indian-number-plates-dataset) | Free sample subset only | Boxes | India | Sample "for evaluation purposes only"; full set commercial | Evaluation only |
| Nadiminti et al. 2022 | [arXiv 2207.06657](https://arxiv.org/abs/2207.06657) | ~1.5k images ("expanding") | — | India | Licence not checked | Small supplement / cross-dataset test |
| Indian commercial truck plates (Agrawal & Joshi 2022) | [arXiv 2211.13194](https://arxiv.org/abs/2211.13194) | 2,237 real train + 239 validation (search excerpt) | — | India (trucks, weighbridges) | Not checked | Shows the synthetic-plate method (8,445 fonts) |
| IDD (India Driving Dataset) | [IIIT-H](https://inai.iiit.ac.in/domains/idd.html) | 10,000 images | Semantic segmentation, **not plates** | Hyderabad, Bengaluru | Request-based | Would need plate annotation |
| CCPD | [GitHub](https://github.com/detectRecog/CCPD) | >250k unique images (paper); current version 366,789 | Box, 4 corners and text **encoded in file names** | China | **MIT** | Pretraining and detector robustness; one-line Chinese layout |
| UFPR-ALPR | [UFPR](https://web.inf.ufpr.br/vri/?p=1562) | 4,500 images, 150 vehicles × 30 frames, moving camera | Video-track structure | Brazil | Academic licence agreement | **Multi-frame voting experiments** |
| RodoSol-ALPR | [Laroca 2022](https://ar5iv.labs.arxiv.org/html/2201.00267) | 20,000 images, half motorcycles | Day/night, rain; faces blurred | Brazil | Research access through an agreement | Two-line motorcycle plates; hard cross-dataset test |
| SSIG-SegPlate, AOLP | [AOLP GitHub](https://github.com/AvLab-CV/AOLP) | 2,000 and 2,049 images | Per-vehicle frames; scenario subsets | Brazil; Taiwan | Academic; AOLP password on request | Cross-dataset tests; use Laroca's fair splits |
| UFPR-SR-Plates | [arXiv 2505.06393](https://arxiv.org/abs/2505.06393) | 10,000 tracks × 10 frames | Low-res/high-res pairs | Brazil | — | Super-resolution and multi-frame work (stretch) |
| keremberke license-plate-object-detection | [HF](https://huggingface.co/datasets/keremberke/license-plate-object-detection) | 8,823 images | COCO boxes, no text | Mixed | CC BY 4.0 | Generic detector pretraining |
| Open Images V7 "Vehicle registration plate" | [Ultralytics](https://docs.ultralytics.com/datasets/detect/open-images-v7) | Per-class count unverified | Boxes | Global | Annotations CC BY 2.0; image licences vary | Generic pretraining |

[Finding] **No large, freely downloadable, text-labelled Indian end-to-end benchmark exists** comparable to CCPD or RodoSol. No Indian video-track plate dataset was found. Licence agreements for UFPR, RodoSol and AOLP usually need a supervisor's signature, so request them in week 1.

### 10.2 Preparing a custom dataset

[Fact] LabelImg's repository is archived; the notice says it "is now part of the Label Studio community" ([ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Fheartexlabs%2FlabelImg)). Each training framework expects its own label format:

- **PaddleOCR recognition:** a `rec_gt_train.txt` file with lines of the form `image_path<TAB>label`, where the separator must be a tab, plus a character dictionary file ([PaddleOCR docs](https://paddlepaddle.github.io/PaddleOCR/main/en/ppocr/model_train/recognition.html)).
- **fast-plate-ocr:** a CSV of annotations plus model and plate configs, with a built-in validation step ([docs](https://ankandrew.github.io/fast-plate-ocr/1.0/training/cli/train)).
- **Ultralytics:** one normalised-box `.txt` file per image plus a `data.yaml` ([Ultralytics](https://docs.ultralytics.com/modes/train/)).

[Recommendation] Use **CVAT or Label Studio** (self-hosted) for corners and attributes, or Roboflow for speed. Check Roboflow's free-tier public-visibility terms before uploading campus images. Write annotation guidelines covering:

- **Box and corners:** a tight box around the plate's outer border, plus **4 corner points**.
- **Text:** uppercase with no spaces, e.g., `MH12AB1234`.
- **Layout:** a `one_line` / `two_line` field.
- **Attributes:** vehicle type; plate type (white, yellow, green EV, black rental, HSRP, non-standard, hand-painted); condition flags (night, blur, angle >30°, occlusion, dirt); plate pixel height.
- **Unreadable characters:** marked with `?` and excluded or reported separately.
- **Label quality:** two members double-label a 5–10% overlap subset to measure agreement.

### 10.3 Splitting without leakage

[Finding] Laroca et al. found many near-duplicates (different images of the same plate) shared between the training and test sets of AOLP and CCPD. On duplicate-free splits, recognition rates **dropped substantially** and on one dataset the **ranking of models changed considerably** ([arXiv 2304.04653](https://arxiv.org/abs/2304.04653); [fair splits](https://raysonlaroca.github.io/supp/lpr-train-on-test)).

[Recommendation] The splitting protocol:

1. Give every image a `plate_text` and a `track_id`.
2. Split with a group-aware splitter (e.g., scikit-learn `GroupShuffleSplit` on `plate_text`), so that **no plate string appears in two splits**.
3. Split self-collected video **by recording session (day)**, never by frame.
4. Keep a **locked test set** (a different gate, day or camera) that is touched once.
5. Run a perceptual-hash near-duplicate check across splits for downloaded data, especially the augmented NPDS copies.
6. Report results on both the original and the fair splits when comparing with the literature.

### 10.4 Augmentation and synthetic data

[Fact] Ultralytics enables `fliplr=0.5` (horizontal flip) and mosaic by default, with `degrees`, `shear` and `perspective` set to 0 ([Ultralytics train docs](https://docs.ultralytics.com/modes/train/)). UFPR work found that flipping symmetric characters "only improved letter recognition, hampering digit recognition" ([arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)).

[Finding] Synthetic plates help a lot:

- Across **16 OCR models and 12 datasets**, large amounts of synthetic data (template rendering, character permutation, GANs) substantially improved both intra- and cross-dataset performance, and the methods combined synergistically ([Laroca et al., arXiv 2601.07671](https://arxiv.org/abs/2601.07671)).
- GAN-refined synthetic plates gave a **+7.5 point** gain on Chinese plates ([arXiv 1707.03124](https://ar5iv.arxiv.org/html/1707.03124)).
- Indian truck-plate work rendered synthetic plates to cover rare state and district codes ([arXiv 2211.13194](https://arxiv.org/pdf/2211.13194)).

[Recommendation] Augmentation settings differ by model:

- **Detector:** set `fliplr=0`, keep mosaic and HSV jitter, and add small `degrees` (5–10), `shear` and `perspective` (≈0.0005).
- **OCR crops:** use brightness, contrast and gamma changes; Gaussian and motion blur; noise; JPEG compression; ±5–10° rotation; small perspective warps; random padding (to simulate loose detector boxes); and simulated night. **No flips.**
- **Synthetic Indian plates:** render grammar-valid strings on white, yellow and green backgrounds, in one-line and two-line layouts. Train on real + synthetic data and **evaluate only on real data**.

### 10.5 Why collecting the team's own data matters

[Finding] Cross-dataset accuracy fell from **82.4% to 74.5%** on average, with AOLP falling from 90.8% to 62.7% ([Laroca 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)). Results on public data do not transfer automatically to a new camera.

[Recommendation] Collect about **1,000–3,000 gate images across several days, times and weather conditions, plus 50–200 short video tracks**, with written institutional permission, signage, and preferably volunteers' vehicles for close-ups (Section 17). Use this mainly as the **held-out test set**, optionally fine-tuning on data from *different* days. It is the only honest measure of deployment performance, and it fills a documented gap.

---

## 11. Literature review: the field's frontier is evaluation rigour, not new architectures

### 11.1 Verified papers

All entries below are **VERIFIED**: title, authors, year and venue were confirmed against Crossref, DataCite (arXiv), CVF Open Access or OpenAlex. Findings use only numbers from the abstract or the official record. Venues marked "(arXiv note)" rely on the authors' "Accepted at…" note.

| ID | Title (short) | Authors | Year | Venue | Objective / techniques | Dataset | Main findings | Limitations | Link |
|---|---|---|---|---|---|---|---|---|---|
| P1 | License Plate Detection and Recognition in Unconstrained Scenarios (WPOD-Net) | Silva, Jung | 2018 | ECCV | Detect **and rectify** distorted plates, then OCR | Multi-region; annotations released | Matches commercial systems on traditional sets; beats them on challenging sets | No numbers in abstract; single-frame | [DOI](https://doi.org/10.1007/978-3-030-01258-8_36) |
| P2 | A Robust Real-Time ALPR Based on the YOLO Detector | Laroca, Severo, Zanlorensi, Oliveira, Gonçalves, Schwartz, Menotti | 2018 | IJCNN | YOLO stages; character segmentation; temporal redundancy | SSIG; introduces **UFPR-ALPR** | 93.53% at 47 FPS on SSIG; commercial trials scored <70% on UFPR-ALPR | Brazilian plates | [DOI](https://doi.org/10.1109/IJCNN.2018.8489629) |
| P3 | An Efficient and Layout-Independent ALPR System Based on the YOLO Detector | Laroca, Zanlorensi, Gonçalves, Todt, Schwartz, Menotti | 2021 | IET ITS | Joint plate detection + **layout classification**; layout rules | 8 datasets, 5 regions | **96.9%** average end-to-end; real time with 4 vehicles | High-end GPU; hand-written rules | [DOI](https://doi.org/10.1049/itr2.12030) |
| P4 | Towards End-to-End License Plate Detection and Recognition (**CCPD**) | Xu, Yang, Meng, Lu, Huang, Ying, Huang | 2018 | ECCV | Joint detection and recognition network | CCPD >250k | >61 fps; 98.5% accuracy | Single-source Chinese data; near-duplicates (P10) | [DOI](https://doi.org/10.1007/978-3-030-01261-8_16) |
| P5 | LPRNet | Zherzdev, Gruzdev | 2018 | arXiv only | CNN + CTC, no RNN | Chinese | Up to 95%; 1.3 ms/plate on an i7 CPU (abstract; the paper's own table shows 11–15 ms) | Preprint; one-line plates | [arXiv](https://arxiv.org/abs/1806.10447) |
| P6 | CRNN | Shi, Bai, Yao | 2017 | IEEE TPAMI | CNN + BiLSTM + CTC; no segmentation | Scene-text benchmarks | End-to-end, lexicon-free, small | One line only | [DOI](https://doi.org/10.1109/TPAMI.2016.2646371) |
| P7 | An End-to-End Neural Network for Multi-line License Plate Recognition | Cao, Fu, Ma | 2018 | ICPR | Multi-line plate recognition | — | Exists; contents not read | — | [DOI](https://doi.org/10.1109/ICPR.2018.8546200) |
| P8 | On the Cross-dataset Generalization in LPR | Laroca, Cardoso, Lucio, Estevam, Menotti | 2022 | VISAPP (arXiv note) | Leave-one-dataset-out testing, 12 OCR models | 9 datasets | **Significant drops** on most datasets | No Indian data | [arXiv](https://arxiv.org/abs/2201.00267) |
| P9 | A First Look at Dataset Bias in LPR | Laroca, Santos, Estevam, Luz, Menotti | 2022 | SIBGRAPI (arXiv note) | Classifier predicts a plate's source dataset | 8 datasets | >95% source prediction, i.e., each dataset has a "signature" | Analysis only | [arXiv](https://arxiv.org/abs/2208.10657) |
| P10 | Do We Train on Test Data? Near-Duplicates in LPR | Laroca, Estevam, Britto Jr., Minetto, Menotti | 2023 | IJCNN | Retrain 6 models on fair splits | AOLP, CCPD | Rates **drop substantially**; model **rankings change** | No exact % in abstract | [arXiv](https://arxiv.org/abs/2304.04653) |
| P11 | Leveraging Model Fusion for Improved LPR | Laroca, Zanlorensi, Estevam, Minetto, Menotti | 2023 | CIARP (arXiv note) | Fuse up to 12 OCR models | Several | Fusing **4–6 models** gives the best speed/accuracy balance | More compute | [arXiv](https://arxiv.org/abs/2309.04331) |
| P15 | UFPR-SR-Plates: LP Super-Resolution Dataset and Benchmark | Nascimento, Lima, Ribeiro, Schwartz, Laroca, Menotti | 2025 | arXiv | SR + multi-frame fusion (MVCP) | 10,000 tracks | Recognition **1.7% → 31.1% (SR) → 44.7%** (5-frame fusion) | Extreme low-res setting | [arXiv](https://arxiv.org/abs/2505.06393) |
| P18 | Layout-Independent LPR via Integrated Vision and Language Models | Shabaninia, Asadi-zeydabadi, Nezamabadi-pour | 2025 | arXiv | Transformer with iterative language modelling **learns plate syntax** | IR-LPR, UFPR-ALPR, AOLP | Beats recent segmentation-free methods (night figure UNCERTAIN) | Preprint | [arXiv](https://arxiv.org/abs/2510.10533) |
| P20 | Video-based Vehicle Surveillance in the Wild … Self-Reflective VLMs | Parsa, Li, Kockelman, Choi | 2025 | arXiv | Sharp-frame selection + VLM | UT Austin smartphone set | **91.67%** ALPR top-1 | Small campus set | [arXiv](https://arxiv.org/abs/2508.01387) |
| P21 | LP-LLM: Degraded LP Recognition via Large Multimodal Models | Gong, Liu | 2026 | arXiv | Qwen3-VL + character-slot queries + LoRA | Synthetic + real | General VLMs **lack explicit structure modelling** for plates | Large model | [arXiv](https://arxiv.org/abs/2601.09116) |
| P22 | BLPR: Confidence-Driven VLM Fallback | Auza Banegas et al. | 2026 | arXiv | Synthetic-pretrained YOLO + YOLO character recogniser; Gemma3-4B **only when confidence is low** | First Bolivian dataset | **89.6%** character accuracy | Character-level metric | [arXiv](https://arxiv.org/abs/2604.09927) |
| P23 | VLMs as Zero-Shot Alternative to YOLO+OCR (Nigeria) | Tijjani et al. | 2026 | arXiv | 5 VLMs scored by CER | **88 images** | Gemini and Qwen best on hard images | Very small test set | [arXiv](https://arxiv.org/abs/2607.02025) |
| P24 | Multi-Stage Vehicle and LP Recognition with Real-Time Edge Inference | Ammar, Koubaa, Boulila, Benjdira, Alhabashi | 2023 | Sensors | Detectors + classifier + **tracker** on edge GPUs | Saudi | Real time on edge GPUs | Saudi-specific redundancy | [DOI](https://doi.org/10.3390/s23042120) |
| P26 | Vehicle and LP Recognition with Novel Dataset for Toll Collection | Usama, Anwar, Anwar, Anwar | 2022 | arXiv | YOLOv2–v4, Faster R-CNN; **Tiny YOLO on Raspberry Pi** | DVLPD, 10k images (South Asia) | mAP@0.5 of 98.5% for plate detection, 98.3% for reading | mAP, not exact string | [arXiv](https://arxiv.org/abs/2202.05631) |
| P27 | SL-LPR: Embedded Real-Time LPR for Complex Traffic | Pasqual et al. | 2026 | arXiv | Quantised CNNs on an FPGA (Kria KV260) | Sri Lanka | 93.6% mAP; 87.88% character recognition; **11.5 FPS** | FPGA toolchain too specialised | [arXiv](https://arxiv.org/abs/2606.27772) |
| P28 | Real-time Bangla LPR for Low-Resource Video | Ashrafee et al. | 2021 | WACV-W (arXiv note) | MobileNet-SSDv2 + Haar filter; cloud OCR | Bangla image/video | Video: **60.8% OCR F1**, 27.2 FPS | Depends on a cloud API | [arXiv](https://arxiv.org/abs/2108.08339) |
| P29 | Indian Licence Plate Dataset in the Wild | Tanwar, Tiwari, Chowdhry | 2021 | arXiv | Detection/segmentation + LPRNet | 16,192 images, 21,683 plates | Foreign-trained models **do not perform well** on Indian plates | Data unreleased | [arXiv](https://arxiv.org/abs/2111.06054) |
| P30 | End-to-End ANPR Network for Indian Datasets | Nadiminti, Gaur, Bhardwaj | 2022 | arXiv | Adapting the CCPD network | 1.5k Indian images | CCPD model **not directly reusable**; aligning data improved detection by **42.86%** | Small data | [arXiv](https://arxiv.org/abs/2207.06657) |
| P31 | A Novel Memory and Time-Efficient ALPR Based on YOLOv5 | Batra et al. | 2022 | Sensors | YOLOv5 + LSTM OCR | Open Images + Indian set | **87.2% mAP**; 14 MB model; ~85 ms end to end | Detection metric only | [DOI](https://doi.org/10.3390/s22145283) |
| P32 | ANPR for Indian Number Plates using ML Techniques | Hajare, Kharche, Mahajan, Shinde | 2022 | ITM Web Conf. | YOLOv5 + Tesseract | Not read | Plates vary by state in language, size, spacing and font (79.84% UNCERTAIN) | Off-the-shelf Tesseract | [DOI](https://doi.org/10.1051/itmconf/20224403044) |
| S1 | ALPR: A Survey on Methods and Techniques | Shashirangana, Padmasiri, Meedeniya, Perera | 2021 | IEEE Access | Survey | — | Many methods "operate mostly in daylight" | Pre-2022 | [DOI](https://doi.org/10.1109/ACCESS.2020.3047929) |
| S2 | ANPR: A Detailed Survey of Relevant Algorithms | Lubna, Mufti, Shah | 2021 | Sensors | Survey | — | Non-standard formats, blur, reflections and compute limits are failure factors | Pre-2022 | [DOI](https://doi.org/10.3390/s21093028) |

Further verified papers: super-resolution work from the same Brazilian group ([P12](https://arxiv.org/abs/2210.16836), [P14 LCDNet](https://arxiv.org/abs/2408.15103)); multi-frame optical-flow restoration ([P16](https://arxiv.org/abs/2508.14797)); a PARSeq+CLIP4STR voting ensemble that can abstain ([P17](https://arxiv.org/abs/2607.08896)); VehiclePaliGemma ([P19](https://arxiv.org/abs/2412.14197)); and edge LPR under 10 W, whose existence is verified but whose numbers are uncertain ([P25](https://doi.org/10.1007/s11554-025-01738-3)).

### 11.2 Uncertain items (search snippets only; do not quote their numbers)

| ID | Item | Claimed (snippet) | Link | Status |
|---|---|---|---|---|
| U1 | A Deep Learning-Based Indian LPR Framework to Enhance ITS (IEEE) | Haar + segmentation + CNN; 97.46% character accuracy | [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11725899/) | UNCERTAIN |
| U2 | Real-Time Indian LPR Using AI-Based Detection-by-Tracking (SSRN) | YOLOv8 + EasyOCR + tracking; 95% / 94% | [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5909042) | UNCERTAIN, not peer-reviewed |
| U3 | IEEE DataPort Indian datasets (VisionPlate, "YOLO & OCR") | — | [DataPort](https://ieee-dataport.org/documents/indian-license-plate-recognition-dataset-yolo-ocr) | UNCERTAIN (contents) |
| — | Reddy, Shruthi et al. YOLOv8 + EasyOCR/PaddleOCR/Tesseract | PaddleOCR 99% | [Semantic Scholar](https://www.semanticscholar.org/paper/License-Plate-Detection-using-YOLO-v8-and-of-and-Reddy-Shruthi/a059d87e2454b962995aef2a12f558a1963fb1cd) | UNCERTAIN |
| — | Vedhaviyassh et al. EasyOCR vs Tesseract | >95% vs 90% | [Semantic Scholar](https://www.semanticscholar.org/paper/Comparative-Analysis-of-EasyOCR-and-TesseractOCR-D.R.Vedhaviyassh-M.Safa/f98e59aa26d6df85926febde9cf81eef5b6edf48) | UNCERTAIN |
| — | Agrawal & Joshi, Indian truck plates (YOLOv7 + PARSeq) | 95.82% (metric type unclear) | [arXiv 2211.13194](https://arxiv.org/abs/2211.13194) | Exists (arXiv); details from abstract and excerpts |
| S3 | Prajapati et al., Indian ANPR review, IEEE CICTN 2023 | — | [DOI](https://doi.org/10.1109/CICTN57981.2023.10141318) | Exists; contents not read |

### 11.3 What the literature implies

[Inference] The standard student pipeline (YOLO detection, then CRNN or LPRNet reading) is fully reproducible from P2–P6, so it **cannot be presented as novel**. The very high accuracies (98.5% on CCPD, 96.9% across datasets) are within-dataset results, and P8–P10 show they overstate real-world performance. Since 2022 the field's centre of gravity has shifted to **evaluation rigour** (fair splits, cross-dataset testing, dataset bias), **temporal fusion** (P15, P16, P11), and **syntax-aware or VLM-assisted recognition** with confidence gating (P18, P21, P22). The Indian literature is thin. No verified peer-reviewed paper focuses on Indian two-line plates, on night-time Indian ANPR, or on privacy-preserving ANPR (the last is a gap in this search, not proof that none exists). [Recommendation] Before claiming novelty, run a final Google Scholar and IEEE Xplore search for "Indian license plate" combined with "two-line" or "double-row".

---

## 12. Technical architecture: a modular monolith with one inference worker

[Recommendation] Use a **modular monolith plus a separate inference-worker process**:

- **Single-image uploads** run synchronously inside the API, because a 50–300 ms inference fits within one HTTP request.
- **Video and RTSP streams** go to a long-running worker. It detects, tracks, reads and votes, then writes **one aggregated event per tracked vehicle** to PostgreSQL.
- Both paths import the **same `anpr_core` Python package**, so the image and video modes cannot drift apart.

This matches FastAPI's own advice. Its `BackgroundTasks` suit small jobs, while heavy computation belongs in separate processes ([FastAPI](https://fastapi.tiangolo.com/tutorial/background-tasks/)). It also matches Ultralytics' advice to use one model instance per independent stream ([Ultralytics Track](https://docs.ultralytics.com/modes/track/)). Microservices, Kafka, Kubernetes and MinIO are not justified at this scale, and the MinIO community repository is archived and source-only ([minio/minio](https://github.com/minio/minio)).

### 12.1 High-level architecture

```mermaid
flowchart TB
    subgraph Sources
      U[Browser image upload]
      W[USB webcam]
      R[IP camera RTSP]
      V[Video file]
    end
    subgraph Worker["Inference worker (one process per camera)"]
      CAP[Latest-frame reader + frame skip/ROI/motion]
      CORE1[anpr_core pipeline]
      TRK[Tracker + per-track buffer + vote]
    end
    subgraph API["FastAPI process"]
      AUTH[Auth + RBAC]
      REST[REST endpoints]
      SYNC[Sync image pipeline<br/>anpr_core]
      SSE[SSE /events/stream]
    end
    DB[(PostgreSQL<br/>vehicles, detections, cameras,<br/>users, audit_log, watchlist)]
    FS[(Media store<br/>crops + low-res context,<br/>retention job)]
    UI[React dashboard<br/>search, review queue, alerts, stats]
    W --> CAP
    R --> CAP
    V --> CAP
    CAP --> CORE1 --> TRK --> DB
    TRK --> FS
    U --> REST --> SYNC --> DB
    SYNC --> FS
    DB -- LISTEN/NOTIFY or polling --> SSE --> UI
    UI --> AUTH --> REST
```

### 12.2 Detailed data flow for one vehicle passage

```mermaid
flowchart LR
    F[Frame t] --> P1[Letterbox + normalise]
    P1 --> D1[Plate detector<br/>box, conf, 4 keypoints]
    D1 --> T1[Tracker assigns track_id]
    T1 --> Q1{Crop quality OK?<br/>plate height px, sharpness}
    Q1 -- no --> X[Skip OCR this frame]
    Q1 -- yes --> R1[Warp to frontal rectangle<br/>CLAHE, resize]
    R1 --> L1[Layout classifier<br/>1-line / 2-line]
    L1 --> O1[Recognizer -> top-k strings<br/>+ per-char probabilities]
    O1 --> G1[Grammar decoder<br/>BH / standard / special]
    G1 --> B1[(Per-track buffer)]
    B1 --> E1{Track ended or K good reads?}
    E1 -- yes --> V1[Char-position confidence-weighted vote]
    V1 --> C1{Valid AND conf >= tau<br/>AND no fuzzy collision?}
    C1 -- yes --> A1[status = auto_accepted]
    C1 -- no --> A2[status = pending_review]
    A1 --> S1[Transaction: upsert vehicle,<br/>insert detection, audit, watchlist check]
    A2 --> S1
    S1 --> N1[NOTIFY -> SSE -> dashboard]
```

The vote for character position *i* across the frames *f* of a track is:

$$\hat{c}_i = \arg\max_{c} \sum_{f} w_f \, p_{f,i}(c)$$

Here *w_f* weights each frame by its crop quality (for example detector confidence × sharpness), and *p_f,i(c)* is the recogniser's probability for character *c* at position *i* in frame *f*. A simpler variant votes over whole grammar-valid strings. Plate confidence is the product, or the minimum, of the per-character maximum probabilities. [Finding] Voting **cannot fix systematic errors**, where a plate is misread the same way in nearly every frame ([arXiv 2607.03131](https://arxiv.org/pdf/2607.03131)).

### 12.3 Component-level responsibilities

| Component | Responsibility | Key design choice |
|---|---|---|
| Input | Webcam, RTSP, file, upload | **Latest-frame reader thread**: `CAP_PROP_BUFFERSIZE` is unreliable for RTSP ([OpenCV forum](https://forum.opencv.org/t/delay-in-videocapture-because-of-buffer/2755)); use the camera's sub-stream for motion detection |
| Preprocessing | Letterbox, ROI crop, motion trigger | Process only the lane or gate region; target 5–10 effective fps |
| Detection | Plate (and optionally vehicle) boxes + 4 corners | Small YOLO or RT-DETR exported to ONNX/OpenVINO |
| Tracking | Persistent `track_id` | Ultralytics `persist=True`. **The default tracker in current Ultralytics docs is the new "Ultralytics Tracker" (`ultralytics-tracker.yaml`), not BoT-SORT**; ByteTrack is the lightweight baseline ([Ultralytics Track](https://docs.ultralytics.com/modes/track/)). Pin the tracker in config and record which one you used |
| Extraction | Perspective warp, CLAHE, resize; row split for two-line plates | Keypoint-driven homography |
| OCR | Recognition-only model; top-k beams + per-character probabilities | ONNX Runtime; OCR runs only on the best 3–5 crops per track |
| Validation | Grammar decoding, RTO table, status flags | Raw, corrected and final strings stored separately |
| Duplicate detection | Track → time window → fuzzy near-miss | Route uncertain cases to review; never auto-merge |
| Backend API | Auth, REST, SSE, sync image pipeline | FastAPI + Pydantic; OpenAPI docs disabled in public demos |
| Database | Registry, events, audit, watchlist, cameras, users | PostgreSQL with `pg_trgm`, `fuzzystrmatch`, partial indexes |
| Frontend | Search, filters, history, review queue, live alerts, stats | React + Vite + TypeScript; TanStack Query; SSE `EventSource` |
| Auth | Login, roles (admin / reviewer / viewer) | Argon2id hashing; server-side role checks on every route |
| Logging / monitoring | JSON logs, `/health`, `/ready`, per-stage latency stored on each event | A `/stats/pipeline` endpoint computed from database rows; Prometheus is optional |

### 12.4 Entity-relationship diagram

```mermaid
erDiagram
    USERS ||--o{ AUDIT_LOG : writes
    USERS ||--o{ DETECTIONS : reviews
    CAMERAS ||--o{ DETECTIONS : captures
    VEHICLES ||--o{ DETECTIONS : "is seen in"
    VEHICLES ||--o{ VISITS : has
    DETECTIONS ||--o| WATCHLIST_ALERTS : triggers
    VEHICLES ||--o{ WATCHLIST_ALERTS : concerns
    USERS {
        bigint id PK
        text email UK
        text password_hash
        text role
    }
    CAMERAS {
        int id PK
        text name
        text location
        text direction
        bool active
    }
    VEHICLES {
        bigint id PK
        text plate_normalized UK
        text plate_format
        text status
        timestamptz first_seen
        timestamptz last_seen
        text notes
    }
    DETECTIONS {
        bigint id PK
        int camera_id FK
        bigint vehicle_id FK "nullable"
        timestamptz captured_at
        text ocr_raw_text
        text ocr_normalized
        text corrected_plate
        real ocr_confidence
        text status
        text track_key UK "partial"
        text crop_path
        text model_version
        int frames_used
    }
    VISITS {
        bigint id PK
        bigint vehicle_id FK
        bigint entry_detection_id FK
        bigint exit_detection_id FK
        timestamptz entered_at
        timestamptz exited_at
    }
    WATCHLIST_ALERTS {
        bigint id PK
        bigint detection_id FK
        bigint vehicle_id FK
        text alert_type
        bigint acknowledged_by FK
    }
    AUDIT_LOG {
        bigint id PK
        bigint user_id FK
        text action
        text entity_type
        bigint entity_id
        jsonb before
        jsonb after
        timestamptz at
    }
```

### 12.5 API communication flow

```mermaid
sequenceDiagram
    participant UI as React dashboard
    participant API as FastAPI
    participant CORE as anpr_core
    participant DB as PostgreSQL
    participant WK as Worker (camera)
    UI->>API: POST /auth/login
    API-->>UI: session cookie / JWT
    UI->>API: POST /detections/upload (image, camera_id)
    API->>API: size/MIME check, role check
    API->>CORE: detect -> rectify -> OCR -> grammar
    CORE-->>API: plate, conf, status, crop
    API->>DB: BEGIN, upsert vehicle, insert detection, audit, COMMIT
    API-->>UI: result JSON
    WK->>DB: insert one event per track (idempotent on track_key)
    DB-->>API: NOTIFY new_detection
    API-->>UI: SSE event (new detection / watchlist alert)
    UI->>API: PATCH /detections/{id}/verify {corrected_plate}
    API->>DB: re-link vehicle, write audit_log (one transaction)
```

[Recommendation] The core endpoints are:

- `POST /auth/login`
- `POST /detections/upload`
- `GET /detections` (filters: plate, camera, time range, status, minimum confidence)
- `GET /detections/{id}`
- `PATCH /detections/{id}/verify`
- `GET /review-queue`
- `GET /vehicles?q=` and `GET /vehicles/{id}/detections`
- `PATCH /vehicles/{id}` (admin: watchlist status)
- `POST /vehicles/merge`
- `GET/POST /cameras`
- `GET /events/stream` (SSE)
- `GET /stats/summary`
- `GET /media/{key}` (authenticated image access)
- `/health` and `/ready`

The OWASP API Top 10 (2023) puts **Broken Object Level Authorization at #1** and Broken Function Level Authorization at #5 ([OWASP API Top 10](https://api-security.owasp.org/editions/2023/en/0x11-t10)), so enforce a role check on every route and an object check on every ID.

SSE suits this traffic because it flows one way, from server to dashboard. The browser reconnects automatically, but HTTP/1.1 limits a browser to **6 SSE connections per domain**; serve over HTTP/2 if operators open many tabs ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)).

---

## 13. Technology stack comparison: Python end to end, with PostgreSQL and one licence trap

### 13.1 Language

[Inference] Python is the right choice for everything that touches the model. YOLO training and export, OpenCV, PaddleOCR, EasyOCR, Tesseract wrappers and ONNX Runtime all treat Python as their primary API. A Node/Express backend would still need a separate Python inference service, which means two runtimes and a network hop for no gain. TypeScript belongs in the frontend.

### 13.2 Computer vision and detection frameworks

| Option | Licence | Maintenance | Export | Verdict |
|---|---|---|---|---|
| **OpenCV 4.x** | Apache-2.0 | Active | — | Required for capture, warping and enhancement |
| **Ultralytics YOLO11/YOLO26** | **AGPL-3.0** or Enterprise licence ([licence](https://www.ultralytics.com/license)) | Very active; YOLO26 is the latest | ONNX, OpenVINO, TensorRT, TFLite, NCNN | Best developer experience. **Open-source the whole project**, including any hosted dashboard, or buy an Enterprise licence |
| **RT-DETR / RT-DETRv2** (lyuwenyu) | Apache-2.0 (weights terms not checked) | Maintained; RT-DETRv4 released Nov 2025 ([GitHub](https://github.com/lyuwenyu/RT-DETR)) | ONNX, TensorRT, OpenVINO | Licence-clean, heavier to train |
| **YOLOX** (Megvii) | Apache-2.0 | Last dated update Feb 2023 ([GitHub](https://github.com/Megvii-BaseDetection/YOLOX)) | ONNX, TensorRT, OpenVINO | Licence-clean but stale |
| **open-image-models / fast-alpr** | MIT code; weights licence unstated | Active | ONNX (CPU, CUDA, OpenVINO, DirectML) | Zero-shot baseline ([fast-alpr](https://github.com/ankandrew/fast-alpr)) |
| torchvision SSD / RetinaNet / Faster R-CNN | BSD | Active | ONNX | Comparison experiments |

### 13.3 OCR

[Recommendation] Use **PaddleOCR PP-OCRv6 rec** (tiny/small) or **fast-plate-ocr** (MIT) as the fine-tuned recogniser. Keep Tesseract and EasyOCR as baselines only.

PaddleOCR is the most capable general engine and has mature config-driven fine-tuning. Two caveats apply. Installing the PaddlePaddle framework on Windows can be awkward, and its API changed between 2.x and 3.x, which broke at least one downstream plugin ([CodeProject issue](https://github.com/codeproject/CodeProject.AI-ALPR/issues/19)). Pin the versions and export to ONNX for deployment.

### 13.4 Backend frameworks

| Criterion | **FastAPI** | Django + DRF | Flask | Node/Express |
|---|---|---|---|---|
| ML model in the same process | Yes | Yes | Yes | No (needs a Python service) |
| Request validation | Built in (Pydantic) | DRF serializers | Manual or extensions | Manual (e.g., zod) |
| Automatic API docs | Built in (Swagger, ReDoc) ([FastAPI](https://fastapi.tiangolo.com/features/)) | Extra package | Extensions | Extensions |
| Async / SSE / WebSocket | Native (Starlette) | ASGI; Channels for WebSocket | Limited | Native |
| Auth and admin out of the box | Build JWT/session + RBAC (~1 day) | **Yes**: admin aimed at "trusted users" for internal tools ([Django docs](https://docs.djangoproject.com/en/stable/ref/contrib/admin/)) | No | No |
| ORM / migrations | SQLAlchemy 2 / SQLModel + Alembic | Built in | Choose | Prisma / TypeORM |

[Recommendation] **FastAPI** gives typed contracts and free OpenAPI docs, which help both the frontend member and the viva. Django is a legitimate alternative if the team would rather use the built-in admin as the review queue and skip React. Flask adds nothing here.

### 13.5 Database: PostgreSQL vs MongoDB

[Fact] PostgreSQL provides several features this workload needs ([pg_trgm](https://www.postgresql.org/docs/current/pgtrgm.html); [fuzzystrmatch](https://www.postgresql.org/docs/current/fuzzystrmatch.html); [constraints](https://www.postgresql.org/docs/current/ddl-constraints.html)):

- `pg_trgm` trigram similarity, with a default `%` threshold of **0.3**, and GIN indexes that accelerate `ILIKE '%…%'`;
- `fuzzystrmatch.levenshtein` and `levenshtein_less_equal`;
- unique constraints (B-tree), **partial unique indexes**, and foreign-key actions.

[Inference] The workload is relational:

- one vehicle has many detections, and one camera has many detections;
- uniqueness on the normalised plate is a hard requirement;
- atomic multi-row writes (event + vehicle counters + audit) are needed;
- reports need joins;
- fuzzy matching of OCR near-misses is needed.

MongoDB supports unique indexes and transactions, but joins and trigram-style fuzzy search are less natural there, and its schema flexibility buys nothing for a stable event schema. MongoDB docs were not fetched in this research. Use **PostgreSQL from day one** via Docker. SQLite lacks `pg_trgm`, so a later migration would mean rewriting the deduplication logic.

### 13.6 Frontend and deployment

[Recommendation] Use **React + Vite + TypeScript** with MUI or Ant Design (both have data tables, date-range pickers and forms), **TanStack Query** for API caching, and Recharts or ECharts for statistics. These are mainstream choices; their docs were not fetched in this research.

Deploy in three steps:

1. **Local:** Docker Compose with `postgres`, `api`, `worker`, `frontend` (nginx) and optionally Caddy for HTTPS and HTTP/2.
2. **Demo:** the same Compose file on a lab PC or a single cloud VM.
3. **Optional:** an edge node (Jetson or Raspberry Pi) that runs only the worker and posts events to the API.

Avoid Kubernetes. For images, use the local filesystem with relative paths behind an authenticated route and a small storage-adapter interface. If the team ever needs object storage, it can be swapped in later.

### 13.7 Recommended stack at a glance

| Layer | Choice | Reason |
|---|---|---|
| Detection | YOLO26n/s (Ultralytics, AGPL; project published openly) **or** RT-DETR (Apache-2.0) | Small-object support (STAL); easy fine-tuning; ONNX/OpenVINO export |
| Tracking | Ultralytics tracker / ByteTrack (pinned in config) | Cheap on CPU; built in |
| OCR | PP-OCRv6 tiny/small rec **or** fast-plate-ocr CCT, fine-tuned | Lightweight; fine-tunable; CTC gives per-character probabilities for grammar decoding |
| Inference runtime | ONNX Runtime / OpenVINO | 1.6–3.2× faster than PyTorch on Intel CPUs ([Ultralytics OpenVINO](https://docs.ultralytics.com/integrations/openvino/)) |
| Backend | FastAPI + SQLAlchemy 2 / SQLModel + Alembic | Typed; OpenAPI; SSE |
| Database | PostgreSQL + `pg_trgm` + `fuzzystrmatch` | Constraints, transactions, fuzzy search |
| Frontend | React + Vite + TS + MUI/AntD + TanStack Query | Ready-made tables and forms |
| Ops | Docker Compose; Caddy; JSON logs | Simple and reproducible |

---

## 14. Database design: a registry of vehicles and an immutable log of sightings

### 14.1 Why separate the vehicle registry from the detection history

[Inference] The user's steps 7–9 ("check if the vehicle exists, register or update, store metadata") merge two different facts: **a vehicle exists** and **a vehicle was seen**. Separating them into a small `vehicles` registry and an append-only `detections` event log has four benefits:

- **Normalisation:** status, notes and watchlist flags live once, not on every sighting.
- **History:** each sighting is immutable evidence, with its image, time, camera and confidence.
- **Corrections:** fixing an OCR error re-points `detections.vehicle_id` and writes an audit row, without rewriting history.
- **Analytics:** first and last seen, dwell time and per-hour counts all come from the event table.

"Register or update" then becomes a **registry upsert plus an event insert inside one transaction**.

### 14.2 Schema sketch

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS fuzzystrmatch;

CREATE TABLE vehicles (
  id               bigserial PRIMARY KEY,
  plate_normalized text NOT NULL UNIQUE CHECK (plate_normalized ~ '^[A-Z0-9]{4,11}$'),
  plate_format     text NOT NULL DEFAULT 'unknown',     -- standard | BH | temporary | unknown
  status           text NOT NULL DEFAULT 'unknown'
                   CHECK (status IN ('unknown','authorised','blacklisted')),
  first_seen timestamptz, last_seen timestamptz, notes text
);
CREATE INDEX vehicles_plate_trgm ON vehicles USING gin (plate_normalized gin_trgm_ops);

CREATE TABLE detections (
  id             bigserial PRIMARY KEY,
  camera_id      int    NOT NULL REFERENCES cameras  ON DELETE RESTRICT,
  vehicle_id     bigint          REFERENCES vehicles ON DELETE SET NULL,
  captured_at    timestamptz NOT NULL,
  ocr_raw_text   text, ocr_normalized text, corrected_plate text,
  ocr_confidence real, char_confidences real[], format_valid bool,
  status         text NOT NULL DEFAULT 'pending_review',
                 -- auto_accepted | pending_review | verified | corrected | rejected
  track_key      text, frames_used int, crop_path text, model_version text,
  latency_ms     jsonb                                  -- per-stage timings for evaluation
);
CREATE INDEX det_vehicle_time ON detections (vehicle_id, captured_at DESC);
CREATE INDEX det_camera_time  ON detections (camera_id,  captured_at DESC);
CREATE INDEX det_review ON detections (captured_at) WHERE status = 'pending_review';
CREATE UNIQUE INDEX det_one_per_track ON detections (track_key) WHERE track_key IS NOT NULL;
```

[Fact] Unique constraints create B-tree indexes, and partial unique indexes enforce uniqueness on a subset of rows ([PostgreSQL constraints](https://www.postgresql.org/docs/current/ddl-constraints.html)). The partial unique index on `track_key` makes worker writes **idempotent**: a crashed and retried worker cannot create two events for one track. BRIN indexes on `captured_at` only pay off at millions of rows ([PostgreSQL BRIN](https://www.postgresql.org/docs/current/brin.html)). Mention them as a scaling note.

### 14.3 Duplicate detection in three layers

[Recommendation] Detect duplicates at three levels, from cheapest to most careful:

1. **Within a stream:** one event per tracker `track_id`. This removes most duplicates.
2. **Re-appearance window:** the same `plate_normalized` at the same camera within *T* seconds counts as the same passage. Make *T* configurable (e.g., 60–300 s at a gate); no authoritative value was found. The `det_camera_time` index serves this check.
3. **Fuzzy near-miss before creating a new vehicle:** if there is no exact match, fetch candidates with `plate_normalized % $plate`. Then compute an **OCR-aware edit distance** in Python, where confusable pairs (O↔0, I↔1, B↔8, S↔5, Z↔2, D↔0, G↔6) cost less. SQL `levenshtein` supports only uniform costs per operation type. If a candidate is within distance 1 and was seen recently, create the detection as `pending_review` with a *suggested* vehicle. **Never auto-merge**: real plates that differ by one character exist.

[Inference] Why trigram similarity alone is not enough (the team's own calculation, not a sourced figure):

- `MH12AB1234` with one middle character changed shares about 8 of 14 distinct trigrams, so similarity ≈ 0.57, which is above 0.3.
- Two unrelated plates from the same RTO (`MH12AB1234` vs `MH12CD5678`) score ≈ 0.22, which is below 0.3.

So the default threshold works as a candidate filter, but it is position-insensitive, which is why a second-stage edit distance is needed. **Tune and report the threshold**; that is a small, measurable result.

### 14.4 Handling incorrect OCR, updates and search

[Recommendation] Never overwrite `ocr_raw_text`. The effective plate is `COALESCE(corrected_plate, ocr_normalized)`.

**Routing.** Low confidence, an invalid format or a fuzzy collision sends the event to `pending_review`. A confident, valid read sends it to `auto_accepted`.

**Reviewer corrections.** A correction (`PATCH /detections/{id}/verify`) runs in one transaction:

1. Upsert the vehicle for the corrected plate.
2. Re-point the detection's `vehicle_id`.
3. Write an `audit_log` row with before and after values.

Derive counts and first/last-seen through a view, so they cannot drift. Orphaned vehicles created by OCR errors are merged with `POST /vehicles/merge`. **Every correction becomes a new labelled training sample**, which closes a human-in-the-loop improvement cycle.

**Search.** Normalise user queries exactly like OCR output. Then support:

- exact match on the unique index;
- partial match with `ILIKE '%q%'` on the trigram GIN index (require at least 3 characters, because shorter patterns degenerate to full-index scans);
- fuzzy match with `% q ORDER BY similarity DESC`;
- camera and time filters, with keyset pagination on `(captured_at, id)`.

**Linking plates to people.** If the team wants owner information, admins can enter it **manually** for voluntarily registered campus vehicles (staff/visitor, department, permit expiry). That keeps the system self-contained and lawful (Section 17).

---

## 15. Model training strategy: fine-tune small models on Indian data, then let synthetic data and human corrections compound

[Recommendation] Train in five stages.

**Stage 1: Zero-shot baselines (weeks 1–4).** Run three things on the team's real Indian test crops:

- the open-image-models plate detector;
- Tesseract (PSM 7, dictionaries off, whitelist tested), EasyOCR with an allowlist, PP-OCRv6 rec, fast-plate-ocr global, and the Awiros card model;
- the classical contour pipeline.

Record exact match, CER and latency. These numbers are the "before" column of every later table.

**Stage 2: Detector fine-tuning.** [Fact] Ultralytics fine-tunes from a pretrained checkpoint (e.g., `yolo26n.pt`). The defaults are `epochs=100`, `imgsz=640`, `batch=16`, `patience=100`, and `freeze` can lock early layers ([Ultralytics train](https://docs.ultralytics.com/modes/train/)). [Recommendation] Fine-tune nano and small models on NPDS + VisionPlate (if accessible) + the team's own labelled data. Use `imgsz` 640 vs 960, **`fliplr=0`**, small rotation/shear/perspective, early stopping with `patience` 20–30, and 50–150 epochs. Add a 4-keypoint head (pose-style) if corners are labelled. Roughly 1–4 T4 GPU-hours for 5–20k images is an estimate to verify, not a benchmark.

**Stage 3: OCR fine-tuning.** Fine-tune one recogniser:

- **PaddleOCR:** pass `Global.pretrained_model`, a 36-character dictionary (0–9, A–Z) and an `image_shape` such as [3, 48, 320], with config paths matched to the installed 3.x version ([PaddleOCR docs](https://paddlepaddle.github.io/PaddleOCR/main/en/ppocr/model_train/recognition.html)).
- **fast-plate-ocr:** use its fine-tuning notebook and CLI ([GitHub](https://github.com/ankandrew/fast-plate-ocr)).

Train on 2,000–5,000 real crops, with two-row plates oversampled, plus synthetic plates. OCR crops are tiny, so this is much cheaper than detector training.

**Stage 4: Synthetic data.** Write a renderer for grammar-valid Indian strings: all state codes, RTO ranges, BH, white/yellow/green/black backgrounds, one-line and two-line layouts, HSRP-like fonts plus a few decorative fonts. Apply the Section 10.4 degradations. Run an ablation that varies the real-data fraction (10/25/50/100%) with and without synthetic data. This replicates a published protocol on Indian data ([arXiv 2601.07671](https://arxiv.org/abs/2601.07671)).

**Stage 5: Human-in-the-loop.** Reviewed corrections from the dashboard feed periodic re-fine-tuning. Measure the gain per round on the locked test set.

**Hygiene throughout.** Fix and record seeds. Run key configurations with **3 seeds and report mean ± std**. Save checkpoints to Kaggle datasets or Drive, because sessions time out. Record `model_version` on every detection row. Free Kaggle GPUs are reported at roughly **30 GPU-hours per week** with 9–12-hour sessions; these figures come from secondary sources, so check the quota on your own account ([NVIDIA blog](https://developer.nvidia.com/blog/how-kaggle-makes-gpus-accessible-to-5-million-data-scientists/)).

**Overengineering to avoid.** Training transformer OCR or super-resolution GANs from scratch, writing custom CTC implementations, and FPGA deployment ([P27](https://arxiv.org/abs/2606.27772)). Use library trainers.

---

## 16. Testing and evaluation methodology: measure each stage, then the whole

### 16.1 Metrics and equations

[Fact] The detection definitions follow Ultralytics and COCO ([Ultralytics metrics](https://docs.ultralytics.com/guides/yolo-performance-metrics/)). CER is the Levenshtein distance normalised by reference length ([TDS](https://towardsdatascience.com/evaluating-ocr-output-quality-with-character-error-rate-cer-and-word-error-rate-wer-853175297510)). ALPR papers usually report **exact match of all characters**, and detection counts as correct at IoU ≥ 0.5 ([arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)).

$$\text{IoU}(B_p,B_{gt}) = \frac{|B_p \cap B_{gt}|}{|B_p \cup B_{gt}|}$$

$$P=\frac{TP}{TP+FP},\quad R=\frac{TP}{TP+FN},\quad F_1=\frac{2PR}{P+R}$$

$$AP=\int_0^1 p_{interp}(r)\,dr \;(\text{101-point}),\qquad \text{mAP}_{50:95}=\frac{1}{10}\sum_{t\in\{0.50,0.55,\dots,0.95\}}AP_t$$

$$\text{CER}=\frac{S+D+I}{N},\qquad \text{Char. accuracy}\approx 1-\text{CER}$$

Here *S*, *D* and *I* are the substitutions, deletions and insertions needed to turn the reference into the prediction, and *N* is the number of reference characters. CER can exceed 100% because of insertions.

$$\text{Plate exact-match}=\frac{\#\{\hat{y}=y\}}{\#\text{plates}},\qquad \text{E2E}=\frac{\#\{\text{GT plates detected (IoU}\ge 0.5)\text{ and read exactly}\}}{\#\text{GT plates}}$$

$$A_{e2e}\approx \text{Recall}_{det}\times A_{OCR\mid detected}\times A_{valid}\quad(\text{e.g., }0.95\times0.90\approx0.855)$$

$$T_{total}=T_{cap}+T_{pre}+T_{det}+T_{rectify}+T_{OCR}+T_{post}+T_{DB},\qquad \text{FPS}=\frac{1000}{T_{total}\,[\text{ms}]}$$

The error-compounding formula assumes independence between stages, so treat it as approximate. Report latency as mean and p95, excluding warm-up runs.

### 16.2 Detection accuracy vs OCR accuracy vs system accuracy

[Recommendation] Report OCR twice:

- on **ground-truth crops**, which isolates the recogniser;
- on **detector crops**, which is the realistic case.

The gap between the two measures how much loose or tight boxes hurt recognition. Report end-to-end results at both **frame level and vehicle (track) level**. Frame-weighted rates over-weight vehicles with many frames ([arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)).

For access control, a **wrong but valid read is worse than a rejection**. Report a three-way outcome (correct read / wrong read / rejected or sent to review) and a **coverage–accuracy curve** as the confidence threshold τ varies.

### 16.3 Failure cases

[Finding] The dominant failure sources in the literature are:

- font and layout shift between datasets;
- low resolution, blur and night;
- viewing angle;
- occlusion and dirt;
- two-line and non-standard plates;
- look-alike characters.

Robustness is measured with attribute-tagged subsets (CCPD's tilt/blur/brightness subsets, AOLP's scenario subsets, RodoSol's day/night and vehicle-type subsets) and with cross-dataset testing ([Laroca 2022](https://ar5iv.labs.arxiv.org/html/2201.00267); [CCPD](https://github.com/detectRecog/CCPD)). Super-resolution helps only partly at very low resolution ([arXiv 2505.06393](https://arxiv.org/abs/2505.06393)).

[Recommendation] Tag the test set by:

- day / night;
- blur;
- angle bucket;
- **plate pixel height** (<20, 20–40, >40 px);
- plate type;
- one-line / two-line;
- occlusion.

Report every metric per tag.

### 16.4 Experiment matrix

| # | Experiment | Independent variable | Metrics | Data |
|---|---|---|---|---|
| E1 | Detector comparison | Classical / Haar baseline vs YOLO n vs s; `imgsz` 640 vs 960; zero-shot vs fine-tuned | P, R, F1, mAP50, mAP50-95, ms/img | Indian sets + own test |
| E2 | OCR engine comparison | Tesseract, EasyOCR, PaddleOCR rec, fast-plate-ocr (pretrained) vs fine-tuned | Exact match, CER, ms/crop | Ground-truth crops |
| E3 | Preprocessing ablation | None / gray / CLAHE / denoise / upscale / binarise | Exact match, CER | Same crops |
| E4 | Rectification ablation | Axis-aligned crop vs 4-corner warp | Exact match, CER | Corner-labelled crops |
| E5 | Grammar decoding | Raw vs regex reject vs position mapping vs constrained top-k decoding (+ RTO table) | Exact match, **false-read rate**, rejection rate | Same |
| E6 | Multi-frame voting | 1 frame vs best frame vs vote over N = 3, 5, 10; plain vs confidence-weighted | Vehicle-level exact match | Own tracks (or UFPR-ALPR) |
| E7 | Synthetic data | Real only vs real + synthetic vs synthetic only; real fraction 10–100% | Exact match, CER | Own real test |
| E8 | Cross-dataset | Train on public Indian data, test on own gate data, and vice versa | All | Multiple |
| E9 | Condition-stratified | Day/night, blur, angle, plate height, plate type, layout | Per-bucket exact match | Own tagged test |
| E10 | Latency | PyTorch vs ONNX vs OpenVINO FP32/INT8; CPU vs GPU; per stage | Mean and p95 ms; FPS | 500+ frames |
| E11 | Split fairness | Random image split vs plate-disjoint split | Exact match gap | Own data + public |
| E12 | Review routing | Threshold τ sweep | Coverage vs accuracy; corrections per 100 vehicles | Own tracks |

[Finding] Each experiment rests on a published precedent:

- E6: multi-frame voting raised accuracy from 64.89% to 78.33% on UFPR-ALPR and from 85.45% to 93.53% on SSIG ([arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)). Temporal redundancy plus a plate-database query added +15.3 and +7.8 points ([Gonçalves et al., ITSC 2016](https://homepages.dcc.ufmg.br/~william/papers/paper_2016_ITSC.pdf)).
- E4: rectification raised Indian character accuracy from 66.3 to 75.6 ([Indian_LPR](https://github.com/sanchit2843/Indian_LPR)).
- E7: synthetic data helps most when real data is limited ([arXiv 2601.07671](https://arxiv.org/abs/2601.07671)).
- E11: fair splits change model rankings ([arXiv 2304.04653](https://arxiv.org/abs/2304.04653)).

No published benchmark of EasyOCR vs PaddleOCR vs fast-plate-ocr on Indian plates was found, and none isolating the effect of Indian grammar correction. **E2 and E5 would be original measurements.**

---

## 17. Security and legal considerations: design to DPDP now, and never touch VAHAN

*This section is informational research, not legal advice. Several statutory quotations come from a secondary mirror (dpdpa.com) because the official MeitY PDFs could not be fetched automatically. Check key clauses against the official PDFs before quoting them.*

### 17.1 DPDP Act 2023 and DPDP Rules 2025: phased commencement

[Fact] Parliament enacted the **Digital Personal Data Protection Act** on 11 August 2023. The **DPDP Rules 2025** were notified on 13 November 2025 and published in the Gazette on 14 November ([PIB backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf); [AZB & Partners, secondary](https://www.azbpartners.com/?p=87811)). Commencement is **phased**:

| Phase | Date | What takes effect |
|---|---|---|
| I | On notification | Definitions, the Data Protection Board, rule-making, and the RTI amendment |
| II | ~13 Nov 2026 | Consent Manager registration (Rule 4) |
| III | **~13 May 2027** | Rules 3 and 5–16: notice, security safeguards, breach intimation, retention, data-principal rights, children's data, and exemptions |

Sources give 12, 13 or 14 May 2027 for Phase III depending on how they count. In January 2026 MeitY floated shortening the 18-month window to 12 months. **No notified amendment was found** as of the latest items checked, around April 2026 ([Takshashila](https://takshashila.org.in/content/blogs/20260126-meity-considers-reducing-dpdpa-compliance-timelines.html)). Check MeitY and PIB before submission.

[Fact] Key provisions for this project:

- **Personal data** is "any data about an individual who is identifiable by or in relation to such data" (s.2(t)) ([dpdpa.com, secondary mirror](https://www.dpdpa.com/dpdpa2023/chapter-1/section2.html)).
- **Lawful grounds.** Processing needs consent or a s.7 "legitimate use". Section 7 has **no general "legitimate interest" or "premises security" ground**. Clause (i) covers employment purposes only ([s.7](https://www.dpdpa.com/dpdpa2023/chapter-2/section7.html)).
- **Rule 6 security minimums:** encryption, masking or tokenisation; access control; access logs with monitoring and review; backups; and **keeping logs for one year** ([Rule 6](https://dpdpa.com/dpdparules/rule6.html)).
- **Rule 7 breach intimation:** affected people and the Board are told without delay, and a detailed Board report follows **within 72 hours**. CERT-In's separate **6-hour** direction also applies ([AZB, secondary](https://www.azbpartners.com/?p=87811)).
- **Penalties:** up to **₹250 crore** for failing to keep security safeguards ([PIB](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)).
- **Research exemption (s.17(2)(b)):** applies only where the data is "not used to take any decision specific to a Data Principal", processing follows the Second Schedule standards, and the processing is "necessary" for research ([s.17](https://dpdpa.com/dpdpa2023/chapter-4/section17.html); [Rule 16](https://dpdpa.com/dpdparules/rule16.html)). Commentators call it narrow ([Taxmann, secondary](https://www.taxmann.com/post/blog/exemptions-under-dpdp-act)).

**Is a plate number personal data? Unsettled in India.** [Inference] No Indian court or Data Protection Board decision was found. Under s.2(t), a plate identifies an individual whenever the registered owner is a natural person, because the plate maps to the owner through VAHAN. The UK ICO has long treated vehicle registration marks captured by ANPR as personal data ([ICO 2015 code copy](https://cyps.northyorks.gov.uk/sites/default/files/Organisation%20and%20Management/Informaion%20Goveranance/3.0%20Fair%20Processing%20Notices/In%20the%20picture%20Data%20Protection%20Code%20of%20Practice.pdf)).

It is arguable that a plate is "publicly available" (s.3(c)(ii)), because the law requires it to be displayed. But an ANPR system creates **new** data that was never made public: the plate linked to a time, a place, an image and a visit history. **Treat that derived record as personal data.** A live gate system that admits, denies or flags a vehicle makes "decisions specific to a Data Principal", so it **falls outside the research exemption as written**. Building and evaluating a model on a curated dataset is more plausibly "research".

### 17.2 IT Act 2000

[Fact] DPDP s.44(2) omits IT Act s.43A, which is the hook for the SPDI Rules 2011. The better-supported reading is that s.44(2) has **not yet commenced**: it was absent from the Phase I list, so s.43A and the SPDI Rules remain in force until about May 2027 ([Chambers, secondary](https://chambers.com/articles/s-r-data-india-s-digital-personal-data-protection-regime-takes-effect)). A contrary view exists ([Bar & Bench, secondary](https://www.barandbench.com/view-point/meity-notifies-final-digital-personal-data-protection-rules-2025)).

IT Act **s.43** (civil compensation) and **s.66** (criminal; up to 3 years' imprisonment when done dishonestly or fraudulently) cover unauthorised access to computer resources ([IT Act text, PRS](https://PRSINDIA.org/files/bills_acts/bills_parliament/2021/IT%20Act,%202000.pdf)). Fine amounts differ across secondary sources. [Inference] Scraping Parivahan or VAHAN, bypassing its OTP or query caps, or calling unofficial "RC lookup" APIs risks s.43/s.66 exposure.

### 17.3 No unauthorised government-database access

[Fact] MoRTH's **August 2025 National Transport Repository (NTR) Data Sharing Policy** covers Vahan, Sarathi, e-Challan, eDAR and FASTag data. It gives **academia and research entities only "aggregated or anonymised" data**. Citizens get limited non-PII details about any vehicle, behind a **mobile OTP and capped at three queries per day**. Releasing PII requires the data principal's Aadhaar-OTP consent, and recipients need annual CERT-In-empanelled audits ([Khaitan & Co summary, secondary](https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf); [MoRTH circular](https://morth.nic.in/sites/default/files/circulars_document/Data-Sharing-policy-20082025-merged.pdf)).

An NIC RTI reply reported by the Internet Freedom Foundation says private-entity sharing **"was discontinued with effect from 01.10.2026"**. No official MoRTH notice was found ([IFF](https://internetfreedom.in/who-reads-your-vehicle-record-nic-gave-us-numbers-morth-gave-us-a-generic-webpage/)). Unofficial apps exposing owner data have been documented, and a PIL against them is before the Delhi High Court ([Business Standard](https://business-standard.com/india-news/centre-assures-reviewal-of-pil-around-apps-sharing-vehicle-owners-details-124101700209_1.html)). **The project must not integrate VAHAN, Parivahan or any third-party lookup.**

### 17.4 Data classification

| Tier | Example | Handling |
|---|---|---|
| **Publicly visible** | Plate characters as displayed on a vehicle at one moment | Low sensitivity in isolation, but not free to collect and aggregate |
| **Personal (generated by the system)** | Plate + timestamp + camera/location + image + visit history | Treat as personal data under s.2(t): RBAC, access logging, retention limits, minimisation |
| **Restricted (government-held)** | Owner name, address, phone, chassis/engine number, insurer | **Out of scope.** No scraping, no third-party APIs |
| **Institution-held with consent** | Owner details supplied when registering a vehicle with the campus | Collect with a DPDP-style notice; the only lawful way to link plates to people in this project |

### 17.5 Controls and retention

[Fact] OWASP Top 10:2025 ranks **Broken Access Control #1** and Security Misconfiguration #2, and adds Software Supply Chain Failures (#3) and Mishandling of Exceptional Conditions (#10) ([OWASP](https://top10.owasp.org/2025/0x00_2025-Introduction)). OWASP's preferred password hash is **Argon2id** (at least 19 MiB memory, 2 iterations, parallelism 1). bcrypt is for legacy systems only ([OWASP cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)).

| Concern | Control |
|---|---|
| Access control (A01 / Rule 6(b)) | Roles: admin, reviewer/operator, viewer. Server-side checks on every endpoint, deny by default, object-level checks on image IDs |
| Authentication (A07) | Argon2id; HttpOnly + Secure + SameSite session cookies (or short-lived JWTs with refresh rotation); login rate limiting; optional TOTP for admins |
| Injection (A05) | ORM or parameterised queries; treat OCR text as untrusted input; validate it against the grammar before insert; limit upload type and size |
| Cryptography (A04 / Rule 6(a)) | TLS even on a LAN; encryption at rest; **HMAC-SHA256 with a secret pepper** for plate keys in analytics tables (a plain hash is brute-forceable because the plate space is small) |
| Misconfiguration (A02) | No default credentials; debug off; least-privilege DB user; secrets in `.env` and never committed; Swagger disabled in public demos |
| Supply chain (A03) | Pin dependencies; `pip-audit` / `npm audit`; download weights only from official sources |
| Logging (A09 / Rule 6(c),(e)) | Append-only audit log of searches, image views, exports, logins and corrections; **keep for 1 year**; alert on bulk searches |
| Exceptional conditions (A10) | **Fail closed**: an OCR or DB failure never opens a gate; handle camera disconnects; no stack traces in the UI |
| Retention / minimisation | Delete raw images after N days (e.g., 7–30), and unmatched visitor reads sooner; store the crop plus a low-resolution context frame; blur faces; random file names stored outside the web root |
| Breach readiness (Rule 7) | A one-page playbook: contain, assess, notify the designated officer, and draft the notice |

[Recommendation] Take two cues from international good practice. The UK ICO applies its ANPR guidance to **pilots and trials** and expects a DPIA and defined retention ([ICO](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/cctv-and-video-surveillance/guidance-on-video-surveillance-including-cctv/what-does-this-guidance-address/)). EDPB Guidelines 3/2019 say footage should generally be erased within days, with storage beyond **72 hours** needing justification, and recommend **layered signage** ([EDPB](https://www.edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-32019-processing-personal-data-through-video_en); retention paragraph via secondary summaries).

For the campus deployment:

- **Signage:** a first-layer sign at the gate reading "ANPR in operation – [Institution] – purpose – retention N days – contact – QR code to the full notice".
- **Risk assessment:** write a short DPIA-style assessment.
- **Data collection:** get written permission from the institution or ethics committee, and prefer volunteers' vehicles. Point the camera at bumper height to limit faces. Strip EXIF/GPS metadata. Blur faces (and plates, if releasing data publicly).
- **Retention:** delete raw footage at the end of the project.

**Puttaswamy (2017)** recognised privacy as a fundamental right under Article 21, with a legality–necessity–proportionality test ([Columbia GFoE](https://globalfreedomofexpression.columbia.edu/cases/puttaswamy-v-india)). It binds the State directly, but it is the right ethical yardstick for the report's privacy chapter.

---

## 18. Hardware requirements: pixels on the plate matter more than processor speed

### 18.1 Cameras

[Fact] Integrator guidance for ANPR cameras:

- **Resolution on the plate:** about **15 px horizontal and 20 px vertical per character** ([Eagle Eye AN033](https://www.een.com/wp-content/uploads/2022/06/EE-AN033-Camera-Installation-Considerations-for-LPR_ANPR-20240618.pdf)), or at least **60 px/ft (≈196 px/m)** across the scene ([Arecont](https://support.arecontvision.com/hc/en-us/articles/360033634674)).
- **Shutter:** start at **1/500 s** and go to 1/1000 s if blur appears ([Eagle Eye](https://www.een.com/wp-content/uploads/2022/06/EE-AN033-Camera-Installation-Considerations-for-LPR_ANPR-20240618.pdf)).
- **Angle:** keep the plate's horizontal tilt at 0–20° ([AxxonSoft](https://docs.axxonsoft.com/confluence/x/OBErD)). Allowable vertical tilt falls with speed, from 30° at 25 mph to 15° at 75 mph ([Digital Watchdog](https://support.digital-watchdog.com/hc/en-us/articles/43283968257940-DW-MEGApix-Best-Practices-and-Setup-Recommendations-for-ANPR-MMCR)).
- **Lanes:** one camera per lane ([OpenText IDOL](https://www.microfocus.com/documentation/idol/IDOL_23_3/MediaServer_23.3_Documentation/Help/Content/Operations/Analyze/Vehicles_ANPR_Requirements.htm)).
- **Frigate's settings for dedicated LPR cameras:** a narrow 1920×1080 view at 5 fps (10 fps for fast vehicles) and a 1000 px minimum plate area ([Frigate](https://docs.frigate.video/configuration/license_plate_recognition/)).

[Inference] At 196 px/m, a 1920-px-wide camera covers **at most about 9.8 m** of scene width, roughly one or two lanes. **A wide junction CCTV view usually fails at ANPR** for this reason, whatever the model.

Choose the camera by use:

- **USB webcam:** fine for slow vehicles at 1–3 m (lab or gate demo). Usually rolling shutter, auto-exposure and no IR, so it is weak at night.
- **2–4 MP IP bullet camera:** varifocal lens, IR, manual shutter and RTSP H.264. This is the realistic gate choice.
- **Dedicated ANPR camera:** about ₹43k–65k per unit (marketplace quotes). Context only.

### 18.2 Compute

| Device | YOLO26n inference (640 px, model only) | Notes |
|---|---|---|
| Intel Core Ultra 7 155H / 258V / X7 358H | PyTorch 27–33 ms; **OpenVINO FP32 13–17 ms; INT8 8.6–11.4 ms** | ([Ultralytics OpenVINO](https://docs.ultralytics.com/integrations/openvino/)) |
| Raspberry Pi 5 | PyTorch 358 ms; ONNX 123 ms; OpenVINO 93 ms; **NCNN FP16 65 ms; LiteRT INT8 56 ms** | Only 7–18 fps for the detector alone ([Ultralytics Pi](https://docs.ultralytics.com/guides/raspberry-pi/)) |
| Pi 5 + AI HAT+ (Hailo-8, 26 TOPS, US$110) | Benchmarks conflict: about 80 fps for YOLOv8s in one test; one independent test measured YOLOv8l at **~10 fps end to end** | Requires Hailo model compilation ([Raspberry Pi](https://www.raspberrypi.com/products/ai-hat/); [Sixfab](https://sixfab.com/blog/raspberry-pi-5-ai-hat-benchmark-deepx-vs-hailo/)) |
| Jetson Orin Nano Super (67 TOPS, US$249 list; ≈₹30–55k in India) | **TensorRT FP16 4.6 ms; INT8 3.8 ms** | ([Ultralytics Jetson](https://docs.ultralytics.com/guides/nvidia-jetson/)) |
| RTX GPU | fast-plate-ocr 0.47–0.68 ms per plate (RTX 3090) | Training and fast inference |

All of these are **inference-only** figures, excluding pre- and post-processing, OCR and database writes. No source gives an end-to-end CPU-laptop ANPR frame rate, so **the team should measure and publish its own**. Older 11th/12th-gen i5 or Ryzen 5 laptops will probably be slower than the Core Ultra figures; 20–50 ms is an unmeasured estimate.

### 18.3 Minimum vs recommended

| Tier | Compute | Camera | Use |
|---|---|---|---|
| **Minimum** | i5 10th-gen+/Ryzen 5 laptop, 8 GB RAM (16 GB preferred), AVX2, SSD; ONNX/OpenVINO | 1080p USB webcam, or a phone via an IP-camera app | Development, image/video evaluation, slow gate demo |
| **Recommended** | The above + an RTX 3050/3060 (6–12 GB), or free Kaggle/Colab GPUs for training | 2–4 MP IP bullet camera, varifocal, IR, manual shutter ≥1/500 s, RTSP, ≤30° off-axis, 15–20+ px character height | Training and a live single-camera gate demo |
| **Edge extension** | Jetson Orin Nano Super, or Pi 5 8 GB (≈₹8.3k) + AI HAT+ | Same IP camera | "Deployable edge node" chapter with latency and accuracy trade-offs |

### 18.4 Real-time feasibility

[Finding + Recommendation] **A CPU-only laptop can run one camera in real time, with engineering.** Combine these techniques:

- a tiny detector exported to ONNX or OpenVINO (INT8 if accuracy holds);
- region-of-interest cropping;
- motion or virtual-line triggering;
- processing every 3rd–5th frame (5–10 effective fps, which matches Frigate's LPR guidance);
- tracking, with OCR on only the best 3–5 crops per track;
- separate threads for capture, detection, and OCR plus database writes;
- an RTSP **latest-frame reader** (a background `grab()` thread, or a GStreamer pipeline with `appsink drop=true`) ([OpenCV forum](https://forum.opencv.org/t/delay-in-videocapture-because-of-buffer/2755); [qengineering](https://github.com/qengineering/rtsp-with-opencv)).

A naive PyTorch pipeline that runs EasyOCR on every frame will lag. **Multi-camera live CCTV on a CPU laptop is not realistic**; it needs a GPU or an edge accelerator. **Live CCTV works only if the camera was installed for ANPR**: narrow field of view, enough pixels per character, fast shutter and IR. Repurposed wide-angle security cameras rarely meet these requirements.

---

## 19. Implementation challenges: most failures happen before the OCR stage

| Challenge | Why it happens | Mitigation |
|---|---|---|
| Too few pixels on the plate | Wide field of view, distance, two-wheeler plates | Capture specification (15–20 px per character); `imgsz` 960; YOLO26 STAL / P2; report results by plate-height bucket |
| Motion blur and night | Slow shutter; no IR; auto-exposure | Shutter ≥1/500 s; IR; CLAHE/gamma ablation; a night subset in the test set |
| Angled plates | Camera geometry | 4-corner keypoints + homography (E4) |
| Two-line plates | Rule 50(3) layout on two-wheelers and commercial vehicles | Layout classifier + row split, or a 2D recogniser; separate metrics (G1) |
| HSRP clutter | "IND" strip, hologram, laser PIN | Mask the left strip; filter characters by height |
| Look-alike characters (0/O, 1/I, 8/B, 5/S, 2/Z) | Fonts, blur | Constrained decoding with per-slot letter/digit rules (E5) |
| Variable-length grammar ambiguity | RTO 1–2 digits; series 0–3 letters; BH order reversed | Anchor both ends; enumerate splits; rank by probability |
| Hand-painted, decorative or regional-script plates | Non-compliance on the road | Font-diverse synthetic data; flag as `INVALID_FORMAT` for review rather than crashing |
| Scarce Indian text labels | No open benchmark | Own labelling + synthetic data + VisionPlate if accessible |
| Leakage inflating results | Same plate in train and test | Plate-disjoint splits; a locked test set (E11) |
| Duplicate events | Many frames per vehicle | Tracker + time window + fuzzy review |
| RTSP lag and stale frames | Unreliable OpenCV buffering | Latest-frame reader thread |
| Dependency breakage | PaddleOCR 2.x → 3.x API change; EasyOCR slow maintenance | Pin versions; Docker; ONNX export |
| Licensing | Ultralytics AGPL-3.0 | Publish the repository under AGPL, or use RT-DETR/YOLOX (Apache-2.0) |
| Privacy and legal risk | Movement records are personal data | Section 17 controls; no VAHAN |

---

## 20. Advanced features: what belongs in the MVP and what is research

| Tier | Feature | Why / dependency |
|---|---|---|
| **Essential MVP** | Image upload → detect → rectify → OCR → validate → store | The core loop |
| | Video file / single webcam with tracking and **one event per vehicle** | Real-time operation and the first deduplication layer |
| | Registry upsert + detection history; exact and partial search; date and camera filters | Core database value |
| | Duplicate handling (track + time window) | Without it the database fills with junk |
| | Login, 2–3 roles, **low-confidence review queue** | Turns OCR errors into a workflow |
| | Health endpoints, structured logs, per-stage latency on each row | Debugging and evaluation data come for free |
| **Good additions** | Watchlist (authorised/blacklisted) with a live SSE alert | A status column plus a check on insert |
| | Entry/exit sessions with dwell time (`visits`) | Real parking and campus use case |
| | Multiple RTSP cameras (one worker each) | Scales without a new architecture |
| | Fuzzy near-match suggestions in review; vehicle merge | Uses `pg_trgm` |
| | Plate-colour / vehicle-type classifier (private, commercial, EV, rental, temporary) | Uses the S.O. 2339(E) colour table; also selects the grammar |
| | CSV/PDF export; analytics charts; audit log viewer | Admin utility and accountability |
| | Retention job; face blurring of stored context frames | Privacy-by-design evidence |
| **Advanced research-level** | Multi-frame confidence-weighted voting, measured (E6) | Quantifiable contribution |
| | Indian grammar-constrained decoding, with ablation (E5) | Quantifiable contribution |
| | Two-row plate recogniser comparison (G1) | India-specific gap |
| | Confidence calibration and auto-accept vs review routing curve (E12) | Links ML metrics to operations |
| | Human-in-the-loop active learning from review corrections | Measured improvement per round |
| | Synthetic Indian plate generator + real-fraction ablation (E7) | Replicates a published protocol on Indian data |
| | CPU/edge INT8 deployment study (E10) | Systems contribution |
| | VLM fallback for low-confidence crops only, measuring accuracy vs latency (P22 pattern) | Optional; watch hallucination and cost |
| **Excluded** | Owner lookup through VAHAN/Parivahan/mParivahan, scraping, or third-party RC APIs | Restricted under the NTR policy; IT Act s.43/66 risk |
| | Face recognition, cross-site tracking of people | Privacy creep |
| | Payments/billing; microservices, Kafka, Kubernetes | Out of scope; overengineering |

---

## 21. Research gaps and potential contributions: rigour on Indian data is the open door

| Gap | Evidence it is a gap | Feasibility (5 students, 6–9 months) | Measurable experiment |
|---|---|---|---|
| **G1. Indian two-line plates** | A multi-line LPR paper exists ([ICPR 2018](https://doi.org/10.1109/ICPR.2018.8546200)), but no verified Indian two-line paper; Indian repositories handle it ad hoc or fail on it | High | Row-split vs layout classifier + per-layout recogniser vs 2D attention (PARSeq); exact match per layout |
| **G2. Heterogeneous fonts and non-standard plates** | P29, P30, P32, S2 | Medium | Error breakdown by plate type; font-diverse synthetic augmentation |
| **G3. No open Indian benchmark with text labels and fair splits** | P29 unreleased; P10 shows leakage effects | High (labelling effort) | A few thousand plates with exact strings, layout flags, track IDs and plate-level de-duplication; publish the split protocol |
| **G4. Near-duplicate leakage** | P10 | High (cheap) | Random vs plate-disjoint split; the size of the gap is itself a finding |
| **G5. Cross-dataset generalisation** | P8, P9 | High | Train on a public Indian set, test on own data, and the reverse |
| **G6. Indian syntax-aware decoding** | P3 uses rules; P18 learns syntax; P21 says VLMs lack structure | High | Greedy CTC vs constrained decoding vs PARSeq's built-in language model |
| **G7. Track-level fusion** | P15 (31.1% → 44.7%), P2, P11 | High | Single vs best vs voted over N frames, plotted against latency |
| **G8. Night / low light in India** | S1 ("mostly in daylight"); no Indian night study found | Medium | Night subset; CLAHE/gamma vs a learned enhancer, scored by OCR accuracy (not PSNR) |
| **G9. CPU/edge deployment** | P5, P24–P28 | Medium–High | ONNX/OpenVINO INT8 on a laptop and a Pi 5: FPS vs accuracy loss |
| **G10. Human-in-the-loop correction** | P22 and P17 show confidence gating works; no paper measured correction effort | High | Coverage–accuracy curve; corrections per 100 vehicles; retraining gain |
| **G11. VLM as fallback or labeller** | P19–P23; latency and hallucination (P21, P22) | Medium | VLM only below threshold τ; accuracy gain vs ms and cost |
| **G12. Privacy-preserving ANPR** | No verified ALPR privacy paper found (a gap in this search) | Medium (engineering) | Retention, HMAC plate keys, RBAC, audit, blurring; DPIA as a deliverable |

[Recommendation] **Core contribution: G1 + G3–G7 + G10.** Optional stretches are G8, G9 and G11.

---

## Ten critical questions, answered directly

**1. Single end-to-end model, or separate detection and OCR?** **Separate stages**, for this team. [Finding] End-to-end designs exist: CCPD's joint network, and VLMs that read plates directly. But a CCPD-trained network "could not be reused directly" on Indian data ([arXiv 2207.06657](https://arxiv.org/abs/2207.06657)). General VLMs "lack explicit structure modelling" for plate sequences ([arXiv 2601.09116](https://arxiv.org/abs/2601.09116)). The zero-shot VLM study used only 88 images ([arXiv 2607.02025](https://arxiv.org/abs/2607.02025)). [Recommendation] A modular pipeline lets you fine-tune each stage on the data you have, report per-stage metrics, insert rectification and grammar decoding, and debug failures. Those are exactly the things the evaluation needs. An end-to-end model or a VLM fallback can be **one comparison row**, not the architecture.

**2. Is YOLO + EasyOCR or PaddleOCR a good combination?** **It is a good baseline and a weak final system.** [Finding] Raw EasyOCR reached 22% exact match on Indian crops in one informal test ([HF card](https://huggingface.co/subash1652007/indian-plate-ocr)), and its development has been slow since its September 2024 release. PaddleOCR ranks first in most student comparisons, but that evidence is unverified. PP-OCRv6's accuracy figures are Baidu's own. [Recommendation] Use YOLO with a **recognition-only** PaddleOCR (or fast-plate-ocr) model, **fine-tuned on Indian crops**, wrapped in grammar decoding and voting. Remember that Ultralytics YOLO is AGPL-3.0.

**3. Can existing pretrained models achieve reliable Indian recognition?** **No, not reliably.** Pretrained detectors probably localise Indian plates reasonably well, but verify this zero-shot on your own test split. Pretrained OCR fails on two-row plates, non-standard fonts and the grammar. [Finding] Foreign-trained models "do not perform well" on Indian plates ([arXiv 2111.06054](https://arxiv.org/abs/2111.06054)), and fine-tuning raised exact match from 22% to as much as 67% in a small community test ([HF card](https://huggingface.co/subash1652007/indian-plate-ocr)).

**4. Should we train our own detection model?** **Fine-tune; do not train from scratch.** Start from a COCO-pretrained YOLO26n/s (or RT-DETR) and fine-tune it on Indian plate boxes, ideally with 4 corner keypoints. Report the zero-shot vs fine-tuned gain as experiment E1. Training from scratch wastes compute and data you do not have. The exception is YOLO26's P2 small-object configuration, which has no pretrained weights.

**5. What is the best approach to duplicate vehicle entries?** Use **layered deduplication with the registry separated from the events** (Section 14). First, the tracker produces one event per track. Second, a same-plate, same-camera time window merges re-appearances. Third, fuzzy candidates (`pg_trgm`) are re-ranked with an OCR-aware edit distance and **routed to human review, never auto-merged**. A unique constraint on `plate_normalized` and a partial unique index on `track_key` enforce correctness at the database level.

**6. How do we reduce incorrect OCR predictions?** Stack these cheap measures, and measure each one:

- capture specification (pixels per character, shutter speed);
- rectification;
- recogniser-appropriate enhancement;
- the A–Z/0–9 alphabet;
- **fine-tuning on Indian data plus synthetic plates**;
- **grammar-constrained top-k decoding** with RTO tables;
- **multi-frame voting**;
- confidence gating to a review queue;
- optionally a two-model ensemble (fusing 4–6 models was optimal in [P11](https://arxiv.org/abs/2309.04331)) or a VLM fallback.

Store raw and corrected strings separately so that silent "corrections" never hide errors.

**7. How do we evaluate the complete system scientifically?**

- **Data:** plate-disjoint splits and a locked test set from different days or cameras.
- **Stage-wise metrics:** detection P/R/mAP; OCR CER and exact match on ground-truth crops.
- **End-to-end metrics:** vehicle-level exact match, false-read rate and rejection rate.
- **Speed:** latency as mean and p95, measured on your own hardware.
- **Breakdowns:** condition-stratified results, one-row vs two-row.
- **Experiments:** ablations E3–E7, three seeds for trained models, and a cross-dataset test.

These follow published protocols ([P8](https://arxiv.org/abs/2201.00267), [P10](https://arxiv.org/abs/2304.04653)).

**8. Can it work with live CCTV footage?** **Yes, for one properly installed camera; no, for arbitrary wide-angle CCTV.** The camera needs about 15–20 px per character, a shutter of at least 1/500 s, a near-perpendicular view and IR for night. A 1080p camera covers only about 10 m of scene width at ANPR pixel density. On a CPU laptop, use ONNX/OpenVINO, region-of-interest cropping, frame skipping and a latest-frame RTSP reader, and expect one camera at 5–10 effective fps. That figure is an estimate the team should measure.

**9. What separates a basic academic ANPR from an industry-level one?** The detector and OCR model matter less than you might expect. [Finding/Inference] Industry systems are defined by four things:

- **capture engineering:** IR, shutter, angle, one camera per lane;
- **temporal logic:** tracking, voting, triggers;
- **domain rules:** format regex, character-confusion rules, fuzzy known-plate lists, as in Frigate ([Frigate](https://docs.frigate.video/configuration/license_plate_recognition/));
- **operations:** edge processing, APIs, audit, uptime and privacy compliance.

A basic project reads single frames and stores whatever the OCR returns. The team can credibly reproduce the temporal and rule layers for Indian plates, and evaluate them more transparently than any vendor does.

**10. What meaningful research contribution can a five-member team make?** **A fairly evaluated Indian ANPR benchmark and pipeline.** That means:

- an Indian test set with exact strings, layout flags and condition tags;
- plate-disjoint splits;
- a reproducible comparison of pretrained OCR engines against a fine-tuned recogniser on the **same** Indian split, which no published source provides;
- measured gains from rectification, Indian grammar decoding, two-row handling, synthetic data and multi-frame voting;
- a coverage–accuracy curve for human review;
- a privacy-by-design system that shows these results in operation.

Each part maps to a documented gap (G1, G3–G7, G10) and runs on free GPUs and a laptop.

---

## 22. Final technical recommendations: build a measured pipeline, then let the ablation table tell the story

Everything in this section is **[Recommendation]**, built on the facts and findings cited above.

### 22.1 Recommended system architecture

Use a modular monolith:

- **API process:** FastAPI, handling authentication, REST, SSE and the synchronous single-image pipeline.
- **Inference workers:** one per camera, handling capture, detection, tracking, rectification, OCR, grammar decoding and voting.
- **Shared package:** a single `anpr_core` Python package imported by both.
- **Storage:** PostgreSQL, holding a `vehicles` registry, an append-only `detections` log, `cameras`, `users`, `audit_log`, and optionally `visits` and `watchlist_alerts`. Images go on the filesystem behind an authenticated route, with a retention job.
- **Frontend:** a React dashboard with search, a review queue, alerts and pipeline statistics.

Every detection row records `model_version`, per-stage latency, raw/normalised/corrected strings, confidence and `frames_used`. That makes the production database double as the evaluation log (Section 12).

### 22.2 Recommended technology stack

| Layer | Choice |
|---|---|
| Language | Python 3.11/3.12 (backend + ML); TypeScript (frontend) |
| Computer vision | OpenCV 4.x |
| Detector | Ultralytics YOLO26n/s, with the **repository published under AGPL-3.0**. If the team or college wants closed source: RT-DETR (Apache-2.0) |
| Tracker | Ultralytics built-in (pin the tracker YAML) or ByteTrack |
| OCR | PaddleOCR PP-OCRv6 tiny/small **rec only**, or fast-plate-ocr CCT (MIT), fine-tuned |
| Runtime | ONNX Runtime; OpenVINO on Intel CPUs |
| Backend | FastAPI + SQLAlchemy 2 / SQLModel + Alembic |
| Database | PostgreSQL 16+ with `pg_trgm`, `fuzzystrmatch` |
| Frontend | React + Vite + TypeScript + MUI or Ant Design + TanStack Query + Recharts |
| Annotation | CVAT or Label Studio |
| Ops | Docker Compose, Caddy (HTTPS/HTTP2), GitHub Actions with `pip-audit` |

### 22.3 Recommended datasets

| Purpose | Dataset |
|---|---|
| Detector training | Mendeley NPDS (CC BY 4.0, grouped by source image before splitting); VisionPlate_ANPR if the college has IEEE DataPort access; keremberke (CC BY 4.0) for generic pretraining; own labelled gate data |
| OCR training | Own labelled Indian crops (2,000–5,000, two-row oversampled) + VisionPlate OCR crops if accessible + synthetic Indian plates |
| Multi-frame experiments | Own video tracks; UFPR-ALPR under its academic licence |
| Cross-dataset and hard tests | RodoSol-ALPR (two-line motorcycle plates); Nadiminti's Indian set; CCPD (MIT) for robustness |
| **Locked test set** | Own campus data from **different days and cameras**, never used for training |

### 22.4 Recommended detection and OCR approach

**Detection** depends on the camera:

- **Gate camera:** direct plate detection with a fine-tuned YOLO26n/s that predicts a box and 4 corner keypoints.
- **Road scene:** a configurable vehicle-first mode using COCO vehicle classes.

**Plate processing**, in order:

1. Homography rectification, CLAHE and resizing.
2. Layout classification (one-line or two-line), followed by a row split, or a recogniser trained on whole two-row crops.
3. CTC recognition that outputs top-k beams and per-character probabilities.
4. Indian grammar-constrained decoding (BH → standard → special formats, RTO table, position-aware letter/digit rules).
5. Character-position confidence-weighted voting across 3–5 good crops per track.
6. Threshold gating: auto-accept or send to review.

### 22.5 Training vs pretrained strategy

**Pretrained models are baselines only.** Run them zero-shot:

- the open-image-models detector;
- Tesseract, EasyOCR, PP-OCRv6 rec, fast-plate-ocr global and the Awiros card model;
- the classical contour pipeline.

**Fine-tune two models:** one detector and one recogniser. Do not train anything from scratch. Add synthetic Indian plates. Close the loop with review-queue corrections that feed a second fine-tuning round. Report every model as mean ± std over 3 seeds.

### 22.6 Hardware

- **Development and demo:** the team's i5/Ryzen 5 laptops (16 GB RAM preferred) running ONNX/OpenVINO.
- **Training:** free Kaggle/Colab GPUs, or a lab RTX 3050/3060.
- **Live demo:** one 2–4 MP IP bullet camera with IR and manual shutter, mounted at the campus gate within 30° of perpendicular, with 15–20+ px character height. A USB webcam is acceptable for the lab.
- **Optional edge chapter:** Jetson Orin Nano Super (≈₹30–55k), or Raspberry Pi 5 + AI HAT+.

### 22.7 Estimated implementation complexity

These estimates are the team's planning judgement, not sourced figures.

| Module | Complexity | Main difficulty | Indicative effort |
|---|---|---|---|
| Data collection, annotation guidelines, labelling, splits | **High** | Labour, consistency, ethics approval | 6–8 person-weeks |
| Synthetic Indian plate generator | Medium | Fonts, layouts, realistic degradations | 2–3 person-weeks |
| Detector fine-tuning + keypoints + rectification | Medium | Corner labels; small plates | 3–4 person-weeks |
| OCR baselines + fine-tuning + two-row handling | **High** | Data, two-row layouts, PaddleOCR tooling | 5–6 person-weeks |
| Grammar decoder + RTO tables | Medium | Ambiguous parses; compiling the tables | 2–3 person-weeks |
| Tracking + voting + worker + RTSP | Medium | Concurrency, latency | 3–4 person-weeks |
| Backend API + database + deduplication + auth + audit | Medium | Transactions, RBAC, fuzzy matching | 4–5 person-weeks |
| Dashboard (search, review, alerts, statistics) | Medium | UX for the review queue | 4–5 person-weeks |
| Evaluation harness + experiments E1–E12 | **High** | Rigour, many runs | 5–6 person-weeks |
| Privacy/security hardening, DPIA, documentation | Low–Medium | Writing and checking | 2–3 person-weeks |

The total is roughly 36–47 person-weeks. That fits five members over about 30 weeks, with slack for coursework.

### 22.8 Major technical risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Not enough labelled Indian OCR data | High | High | Start collecting in week 2; synthetic data; VisionPlate access; active learning from the review queue |
| Two-row plates stay poor | Medium | High | Treat two-row as a separate, reported slice; try two approaches (G1) |
| Licence approvals or ethics delay data collection | Medium | High | Request permissions and dataset agreements in week 1; prefer volunteers' vehicles |
| CPU latency too high for live video | Medium | Medium | ONNX/OpenVINO INT8, frame skipping, ROI, OCR only on the best crops; fall back to recorded video for the demo |
| Camera cannot meet pixel or shutter requirements | Medium | High | Choose the mounting point early; test with a phone; a narrow field of view |
| Dependency breakage (PaddleOCR 3.x, EasyOCR) | Medium | Medium | Pin versions in Docker; export to ONNX |
| Inflated results from leakage | High if ignored | High (credibility) | Plate-disjoint splits; a locked test set; report E11 |
| AGPL non-compliance | Low (if repo public) | Medium | Publish the repo with an AGPL licence, or use RT-DETR |
| Privacy incident (leaked images or plates) | Low | High | RBAC, encryption, retention, audit log, no public media directory |
| Scope creep into dashboard features | High | Medium | Freeze MVP features by week 14; research experiments take priority |

### 22.9 Division of responsibilities across five members

| Member | Primary ownership | Secondary / shared |
|---|---|---|
| **M1: Data and evaluation lead** | Ethics and permissions, capture plan, annotation guidelines, labelling coordination, plate-disjoint splits, locked test set, evaluation harness (metrics, stratification, seeds) | Synthetic generator with M3; owns the results chapter |
| **M2: Detection and tracking** | Detector baselines (classical, Haar, zero-shot), YOLO fine-tuning with keypoints, rectification, tracker integration, latency/export study (ONNX, OpenVINO, INT8, edge) | Camera installation with M1; experiments E1, E4, E10 |
| **M3: OCR and Indian grammar** | OCR baselines, recogniser fine-tuning, two-row handling, synthetic plates, grammar decoder + RTO tables, multi-frame voting | Experiments E2, E3, E5, E6, E7 |
| **M4: Backend, database and worker** | FastAPI, PostgreSQL schema and migrations, deduplication layers, worker process and RTSP reader, SSE, auth/RBAC, audit log, retention job, Docker | Security hardening and the DPIA with M5 |
| **M5: Frontend, review workflow and compliance** | React dashboard (search, history, review queue, alerts, statistics), UX for corrections, active-learning export, privacy notice/signage/DPIA, final report integration | Experiment E12 (coverage–accuracy) with M1 |

Every member labels data in the first labelling sprint, and every member presents one experiment in the viva. This avoids the common failure mode where only one person understands the model.

### 22.10 Realistic development roadmap (~30 weeks over two semesters)

| Phase | Weeks | Deliverables | Exit criterion |
|---|---|---|---|
| 0. Foundations | 1–3 | Permissions and dataset licence requests; literature chapter; capture specification; repository + Docker skeleton; annotation guidelines | Approvals requested; guidelines agreed |
| 1. Data and baselines | 4–8 | First 1,000 labelled images + crops; plate-disjoint splits; zero-shot baselines for detection and OCR (E1/E2 "before" column); classical baseline | Baseline table exists |
| 2. Core pipeline (MVP) | 9–14 | Fine-tuned detector + rectification; first fine-tuned recogniser; grammar decoder; image-mode API; DB schema + dedup layers 1–2; basic dashboard with login and search | End-to-end image → database → dashboard works; **MVP freeze** |
| 3. Video and robustness | 15–20 | Worker + tracker + voting; RTSP latest-frame reader; review queue + audit; synthetic generator; two-row handling; night/test data collection | Live single-camera demo at the gate |
| 4. Experiments | 21–26 | E3–E12 run with 3 seeds; cross-dataset test; latency study on laptop (+ edge, optional); active-learning round | Complete ablation and stratified tables |
| 5. Hardening and write-up | 27–30 | Security checklist, retention job, DPIA, documentation, paper-style report, demo video, open-source release (AGPL if Ultralytics) | Report and viva ready |

### 22.11 What makes this more than YOLO + OCR

The academic value lies in **claims the team can measure and defend**, not in the choice of detector. The final report should be able to say each of the following with numbers attached:

1. "On a plate-disjoint Indian test set of *N* vehicles, pretrained OCR engines achieved *x–y%* exact match. Our fine-tuned recogniser achieved *z%*, and *w%* on two-row plates."
2. "Rectification added *a* points, grammar-constrained decoding added *b* points and reduced false reads by *c%*, and voting over five frames added *d* points at a latency cost of *e* ms."
3. "A random split overstated accuracy by *f* points compared with a plate-disjoint split."
4. "At a review threshold of τ, the system auto-accepted *g%* of vehicles at *h%* precision, and needed *i* human corrections per 100 vehicles."
5. "The system runs one camera at *j* fps on a CPU laptop with OpenVINO INT8."

Each sentence corresponds to an experiment in Section 16. Each rests on a published protocol ([P2](https://arxiv.org/abs/1802.09567), [P3](https://doi.org/10.1049/itr2.12030), [P8](https://arxiv.org/abs/2201.00267), [P10](https://arxiv.org/abs/2304.04653), [P22](https://arxiv.org/abs/2604.09927)). And each targets an Indian gap that no vendor or published Indian paper has filled.

The dashboard, database design and privacy controls make the results *usable*. The review queue does two jobs: it is a product feature and a data engine for further training. That combination of an engineered system with honest, stratified measurement is what separates a strong project from the many single-frame "YOLO + EasyOCR" repositories.

### 22.12 Conclusion: treat ANPR as a measurement problem

The most useful finding from this research is that the hard, unsolved part of Indian ANPR is **trust**, not recognition. Plates can be detected and read with off-the-shelf tools. What nobody publishes is how often those reads are right on Indian roads, for which plate types, and at what cost when they are wrong. The literature since 2022 shows the same pattern globally. Accuracy claims collapse under fair splits and cross-dataset tests. The remaining gains come from temporal fusion, syntax and calibrated abstention rather than bigger networks.

For a five-member team, this is an advantage. A system that **knows when it is unsure**, by voting across frames, decoding under Indian grammar and handing doubtful reads to a person, and that **reports its own error rates honestly**, is both more deployable and more publishable than one that claims 99% on a few hundred clean images.

Two external facts make the work timely, and they should shape the design from day one rather than being added at the end. Indian tolling is moving to ANPR, and the DPDP Rules' substantive duties begin around May 2027.

---

## 23. References and resources

**Indian standards, regulations and government sources**
- CMVR 1989 consolidated (Rules 50, 51, 76; HSRP Order 2001): https://cgtransport.gov.in/Notification/CMVR_1989.pdf
- S.O. 444(E) 1989 reproduction (AP Transport): https://www.aptransport.org/html/pdf/the_registration_mark_for_vehicles_at_a_glance.pdf
- S.O. 2339(E) 14 Jul 2020 (plate colours): https://cgtransport.gov.in/GadgetPDF_File/14072020_mark-compressed14-07-2020.pdf
- S.O. 4262(E) Ladakh LA: https://morth.gov.in/sites/default/files/notifications_document/S.O.%204262(E)%20dated%2025%20th%20November%20Registration%20Mark%20for%20Ladakh%20LA.pdf
- S.O. 295(E) DN/DD merger: https://morth.gov.in/sites/default/files/notifications_document/SO%20295.pdf
- S.O. 1306(E) Telangana TG: https://morth.gov.in/sites/default/files/notifications_document/8-SO%201306(E)%2012%20March%202024%20TG%20registration%20mark%20Telangana.pdf
- BH series (G.S.R. 594(E)), PIB: https://pib.gov.in/PressReleasePage.aspx?PRID=1749764 ; notification copy: https://himachal.nic.in/WriteReadData/l892s/3_l892s/bh-19454493.pdf ; G.S.R. 879(E): https://morth.gov.in/sites/default/files/notifications_document/MVL-23rd-GSR879(E)-dated-14%20Dec%202022-BH%20series.pdf
- HSRP 2018 compliance (MoRTH): https://morth.gov.in/sites/default/files/circulars_document/Compliance%20of%20Honourable%20supreme%20courts%20order.pdf
- Kolkata Traffic Police registration-mark guidelines: https://kolkatatrafficpolice.gov.in/guidelines_for_registration_marks.html
- NHAI MLFF press release: https://nhai.gov.in/nhai/sites/default/files/2025-09/NHAIPressRelease-NHAI-Gujarat.pdf
- Vehicle registration plates of India (secondary): https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India

**Privacy, legal and security**
- PIB DPDP Rules 2025 backgrounder: https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf
- DPDP Rules 2025 (official): https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf ; DPDP Act 2023 (official): https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf
- dpdpa.com mirror (secondary): s.2 https://www.dpdpa.com/dpdpa2023/chapter-1/section2.html ; s.7 https://www.dpdpa.com/dpdpa2023/chapter-2/section7.html ; s.17 https://dpdpa.com/dpdpa2023/chapter-4/section17.html ; Rule 6 https://dpdpa.com/dpdparules/rule6.html ; Rule 16 https://dpdpa.com/dpdparules/rule16.html
- AZB & Partners on DPDP Rules: https://www.azbpartners.com/?p=87811 ; Chambers: https://chambers.com/articles/s-r-data-india-s-digital-personal-data-protection-regime-takes-effect ; Takshashila on timeline proposal: https://takshashila.org.in/content/blogs/20260126-meity-considers-reducing-dpdpa-compliance-timelines.html
- MoRTH NTR Data Sharing Policy: https://morth.nic.in/sites/default/files/circulars_document/Data-Sharing-policy-20082025-merged.pdf ; Khaitan & Co summary: https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf
- Internet Freedom Foundation on VAHAN access: https://internetfreedom.in/who-reads-your-vehicle-record-nic-gave-us-numbers-morth-gave-us-a-generic-webpage/
- IT Act 2000 (PRS): https://PRSINDIA.org/files/bills_acts/bills_parliament/2021/IT%20Act,%202000.pdf
- Puttaswamy (Columbia GFoE): https://globalfreedomofexpression.columbia.edu/cases/puttaswamy-v-india
- UK ICO video surveillance guidance: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/cctv-and-video-surveillance/guidance-on-video-surveillance-including-cctv/what-does-this-guidance-address/
- EDPB Guidelines 3/2019: https://www.edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-32019-processing-personal-data-through-video_en
- OWASP Top 10:2025: https://top10.owasp.org/2025/0x00_2025-Introduction ; OWASP API Top 10 2023: https://api-security.owasp.org/editions/2023/en/0x11-t10 ; Password Storage Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html

**Peer-reviewed papers and preprints**
- Silva & Jung, ECCV 2018 (WPOD-Net): https://doi.org/10.1007/978-3-030-01258-8_36
- Laroca et al., IJCNN 2018: https://doi.org/10.1109/IJCNN.2018.8489629 ; https://arxiv.org/abs/1802.09567
- Laroca et al., IET ITS 2021: https://doi.org/10.1049/itr2.12030 ; https://arxiv.org/abs/1909.01754
- Xu et al., ECCV 2018 (CCPD): https://doi.org/10.1007/978-3-030-01261-8_16
- Zherzdev & Gruzdev, LPRNet: https://arxiv.org/abs/1806.10447
- Shi, Bai & Yao, CRNN, TPAMI 2017: https://doi.org/10.1109/TPAMI.2016.2646371
- Graves et al., CTC, ICML 2006: https://www.cs.toronto.edu/~graves/icml_2006.pdf
- Cao, Fu & Ma, multi-line LPR, ICPR 2018: https://doi.org/10.1109/ICPR.2018.8546200
- Bautista & Atienza, PARSeq: https://arxiv.org/abs/2207.06966 ; Li et al., TrOCR: https://arxiv.org/abs/2109.10282
- PP-OCRv6 paper: https://arxiv.org/html/2606.13108 ; PaddleOCR 3.0 report: https://arxiv.org/abs/2507.05595
- Laroca et al. 2022, cross-dataset: https://arxiv.org/abs/2201.00267 ; dataset bias: https://arxiv.org/abs/2208.10657 ; near-duplicates 2023: https://arxiv.org/abs/2304.04653 ; model fusion: https://arxiv.org/abs/2309.04331 ; synthetic data: https://arxiv.org/abs/2601.07671
- Nascimento et al., UFPR-SR-Plates: https://arxiv.org/abs/2505.06393 ; LCDNet: https://arxiv.org/abs/2408.15103
- Shabaninia et al. 2025: https://arxiv.org/abs/2510.10533 ; LP-LLM: https://arxiv.org/abs/2601.09116 ; BLPR: https://arxiv.org/abs/2604.09927 ; Nigerian VLM study: https://arxiv.org/abs/2607.02025 ; Parsa et al.: https://arxiv.org/abs/2508.01387 ; temporal voting study: https://arxiv.org/pdf/2607.03131
- Ammar et al., Sensors 2023: https://doi.org/10.3390/s23042120 ; Usama et al. 2022: https://arxiv.org/abs/2202.05631 ; SL-LPR 2026: https://arxiv.org/abs/2606.27772 ; Ashrafee et al. 2021: https://arxiv.org/abs/2108.08339
- Tanwar et al. 2021 (Indian dataset): https://arxiv.org/abs/2111.06054 ; Nadiminti et al. 2022: https://arxiv.org/abs/2207.06657 ; Batra et al., Sensors 2022: https://doi.org/10.3390/s22145283 ; Hajare et al. 2022: https://doi.org/10.1051/itmconf/20224403044 ; Agrawal & Joshi 2022: https://arxiv.org/abs/2211.13194
- Gonçalves et al., ITSC 2016: https://homepages.dcc.ufmg.br/~william/papers/paper_2016_ITSC.pdf ; Wang et al. 2017 (GAN plates): https://ar5iv.arxiv.org/html/1707.03124
- Surveys: Shashirangana et al. 2021: https://doi.org/10.1109/ACCESS.2020.3047929 ; Lubna et al. 2021: https://doi.org/10.3390/s21093028

**Datasets**
- Indian_LPR: https://github.com/sanchit2843/Indian_LPR ; Mendeley NPDS: https://data.mendeley.com/datasets/sxrnr7hwtk/1 ; VisionPlate_ANPR: https://ieee-dataport.org/documents/visionplateanpr-indian-vehicle-classification-license-plate-detection-and-ocr-dataset ; Kaggle Indian plates: https://www.kaggle.com/datasets/kedarsai/indian-license-plates-with-labels ; IDD: https://inai.iiit.ac.in/domains/idd.html
- CCPD: https://github.com/detectRecog/CCPD ; UFPR-ALPR: https://web.inf.ufpr.br/vri/?p=1562 ; AOLP: https://github.com/AvLab-CV/AOLP ; keremberke plates: https://huggingface.co/datasets/keremberke/license-plate-object-detection ; fair splits: https://raysonlaroca.github.io/supp/lpr-train-on-test

**Tools, libraries and documentation**
- OpenCV tutorials (source): https://github.com/opencv/opencv/tree/4.x/doc/py_tutorials ; OpenCV docs: https://docs.opencv.org/4.x/
- Ultralytics YOLO26: https://docs.ultralytics.com/models/yolo26/ ; YOLO11: https://docs.ultralytics.com/models/yolo11/ ; Train: https://docs.ultralytics.com/modes/train/ ; Track: https://docs.ultralytics.com/modes/track/ ; Metrics: https://docs.ultralytics.com/guides/yolo-performance-metrics/ ; OpenVINO: https://docs.ultralytics.com/integrations/openvino/ ; Raspberry Pi: https://docs.ultralytics.com/guides/raspberry-pi/ ; Jetson: https://docs.ultralytics.com/guides/nvidia-jetson/ ; Licence: https://www.ultralytics.com/license
- RT-DETR: https://github.com/lyuwenyu/RT-DETR ; YOLOX: https://github.com/Megvii-BaseDetection/YOLOX
- Tesseract: https://github.com/tesseract-ocr/tesseract ; https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html
- EasyOCR: https://github.com/JaidedAI/EasyOCR ; https://www.jaided.ai/easyocr/documentation/
- PaddleOCR recognition training: https://paddlepaddle.github.io/PaddleOCR/main/en/ppocr/model_train/recognition.html ; v3.7.0 docs: https://www.paddleocr.ai/v3.7.0/en/index.html
- fast-plate-ocr: https://github.com/ankandrew/fast-plate-ocr ; fast-alpr: https://github.com/ankandrew/fast-alpr ; open-image-models: https://github.com/ankandrew/open-image-models
- Frigate LPR: https://docs.frigate.video/configuration/license_plate_recognition/
- FastAPI: https://fastapi.tiangolo.com/features/ ; Django admin: https://docs.djangoproject.com/en/stable/ref/contrib/admin/
- PostgreSQL pg_trgm: https://www.postgresql.org/docs/current/pgtrgm.html ; fuzzystrmatch: https://www.postgresql.org/docs/current/fuzzystrmatch.html ; constraints: https://www.postgresql.org/docs/current/ddl-constraints.html ; BRIN: https://www.postgresql.org/docs/current/brin.html
- MDN Server-Sent Events: https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events

**Existing systems and hardware**
- OpenALPR: https://github.com/openalpr/openalpr ; Plate Recognizer pricing: https://platerecognizer.com/pricing/ ; Plate Recognizer on India: https://platerecognizer.com/?p=248 ; Adaptive Recognition Carmen: https://adaptiverecognition.com/blog/traffic-transportation/carmen-anpr-software-engine/ ; Vehant: https://www.vehant.com/vehiscan/ ; IPVM LPR directory: https://ipvm.com/reports/4935 ; Tkvmaster/ANPR-System: https://github.com/Tkvmaster/ANPR-System
- Camera guidance: Eagle Eye AN033: https://www.een.com/wp-content/uploads/2022/06/EE-AN033-Camera-Installation-Considerations-for-LPR_ANPR-20240618.pdf ; Arecont: https://support.arecontvision.com/hc/en-us/articles/360033634674 ; AxxonSoft: https://docs.axxonsoft.com/confluence/x/OBErD
- Raspberry Pi AI HAT+: https://www.raspberrypi.com/products/ai-hat/ ; Sixfab benchmark: https://sixfab.com/blog/raspberry-pi-5-ai-hat-benchmark-deepx-vs-hailo/
- RTSP latest-frame reader: https://forum.opencv.org/t/delay-in-videocapture-because-of-buffer/2755 ; https://github.com/qengineering/rtsp-with-opencv
