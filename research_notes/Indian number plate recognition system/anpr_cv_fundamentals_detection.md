# ANPR Fundamentals, Computer-Vision Foundations, and Number-Plate Detection Techniques

> Scope: (A) what ANPR/ALPR is and how its pipeline works, (B) the CV fundamentals and OpenCV functions needed, (C) plate-detection approaches, pretrained detectors and their licences, and reported CPU speeds. OCR/recognition models are covered by another researcher.
>
> Verification note: docs.opencv.org returned HTTP 403 to the fetch tool. The OpenCV **Python tutorial source files** on GitHub (raw.githubusercontent.com/opencv/opencv/4.x/doc/py_tutorials/...) were fetched instead; these are the source of the official tutorials. Function names marked **[verified]** were seen in those files. Names marked **[std API, not re-fetched]** come from the standard OpenCV API. They should be correct, but they were not re-checked this session. The ECCV open-access page and the Cardiff copy of the IEEE Access survey also returned 403. Claims about those papers are marked.

---

## 1. What is ANPR/ALPR? How does it differ from a generic OCR app? What are the pipeline stages, applications, and limitations?

### Takeaway
ANPR (Automatic Number Plate Recognition, also called ALPR, "License") is a multi-stage computer-vision system. It finds a small, often distorted text object (the plate) in a cluttered outdoor scene, reads it, and checks the result against a known plate grammar. It usually works on video, where it tracks vehicles and combines readings across frames. A generic OCR app assumes the text is already the main, well-framed content of the image. In ANPR, **localisation, robustness to imaging conditions, and validation/aggregation** are the hard parts, and OCR is only one stage.

### Cited Findings
- The IEEE Access survey by Shashirangana et al. ("Automated License Plate Recognition: A Survey on Methods and Techniques", IEEE Access vol. 9, pp. 11203–11225, 2021) states that earlier ALPR surveys "mostly covered traditional computer vision". This survey focuses on **single-stage recognition, ALPR datasets, and performance in adverse conditions**. It notes that ALPR systems are mostly deployed outdoors and that many approaches "are sensitive to the changes in illumination and operate mostly in daylight." — [Cardiff ORCA open-access copy](https://orca.cardiff.ac.uk/147059) (search snippet only; the full PDF returned 403)
- Further surveys: Khan et al., IEEE Access vol. 11, pp. 73613–73646 (2023), review neural-network-based detection and recognition (CNN, residual, RNN/LSTM) and the effects of fog, motion, and synthetic data. Ismail et al. (2025), "Automatic License Plate Recognition in In-the-Wild Scenarios: A Comprehensive Review, Open Issues, and Future Directions", review **detection, rectification, and recognition** and benchmark datasets. — [DOAJ listing (Khan et al.)](https://www.doaj.org/article/462ebfc1c852495ba7c59067b4b28465); [Library record (Ismail et al.)](https://library.kab.ac.ug/Record/doaj-art-a76b387e23464cf5a18c94aa3099fa2a/Description) (bibliographic details only, full text not read)
- **A canonical modern pipeline (Laroca et al., IET Intelligent Transport Systems, 2021, DOI 10.1049/itr2.12030):**
  - (1) **Vehicle detection** (cars and motorcycles) with a modified YOLOv2 at 448×288 input.
  - (2) **Plate detection and layout classification** in one step, with a modified Fast-YOLOv2. Layouts are American, Brazilian, Chinese, European, and Taiwanese. Detections below 0.75 confidence are labelled "undefined layout".
  - (3) **Plate recognition without character segmentation**, using CR-NET at 352×128 input over 35 classes (0–9, A–Z). Plate patches are resized to aspect ratios of 2.5–3.0.
  - Heuristic post-processing rules based on the layout raised mean recognition by **2.1 percentage points**.
  - — [ar5iv HTML of arXiv:1909.01754](https://ar5iv.labs.arxiv.org/html/1909.01754); [arXiv abstract](https://arxiv.org/abs/1909.01754)
- Laroca et al. report a **96.9% average end-to-end recognition rate across eight public datasets from five regions** (mean of five runs). They report **>70 FPS** on an NVIDIA Titan Xp, with real time (≥30 FPS) kept even with four vehicles in the scene. The system beat the commercial Sighthound by **9.1 points** and OpenALPR by **6.2 points**. The authors also released 38,351 manually labelled bounding boxes on 6,239 images. — [ar5iv](https://ar5iv.labs.arxiv.org/html/1909.01754); [arXiv abstract](https://arxiv.org/abs/1909.01754). Note: one search summary quoted "96.8%". The arXiv abstract and full text say **96.9%**.
- An earlier version (Laroca et al., IJCNN 2018, arXiv:1802.09567) reported **35 FPS** and a **78.33%** recognition rate on the authors' own UFPR-ALPR dataset. — [arXiv:1802.09567](https://arxiv.org/abs/1802.09567v2)
- **Rectification stage (WPOD-Net):** Silva & Jung, "License Plate Detection and Recognition in Unconstrained Scenarios", ECCV 2018. Their reference code (`alpr-unconstrained`) has separate scripts for **vehicle detection → license-plate detection → OCR**. It is built on Keras/TensorFlow 1.5 and Darknet with Python 2.7. Its README warns that detection and OCR are "pretty slow" on CPU unless Darknet is compiled for GPU. The full annotated training set is not included. — [GitHub: sergiomsilva/alpr-unconstrained](https://github.com/sergiomsilva/alpr-unconstrained); [ECCV 2018 open-access page](https://openaccess.thecvf.com/content_ECCV_2018/html/Sergio_Silva_License_Plate_Detection_ECCV_2018_paper.html) (returned 403; not read)
- **Limitations and failure modes in a strong research system (Laroca et al. 2021):**
  - Plate detection fails when a text block resembles a plate, or when one vehicle heavily occludes another.
  - Layout misclassification occurs, e.g. a European plate classified as Chinese.
  - There are recognition errors under **inclination, shadows, and blur**.
  - Accuracy was lowest (**90.0%**) on UFPR-ALPR, which uses a moving camera and has small plates.
  - Commercial OpenALPR needs the plate region specified in advance and does not support Taiwanese plates.
  - — [ar5iv](https://ar5iv.labs.arxiv.org/html/1909.01754)
- **Indian real-world application: tolling.** NHAI's Multi-Lane Free Flow (MLFF) barrier-less tolling pairs **ANPR cameras with AI analytics and FASTag (RFID) payment**:
  - Chorayasi Toll Plaza on NH-48 in Gujarat was reported as India's first MLFF site (around April/May 2026). Some reports still describe it as a trial.
  - Other reported live or early sites include Manoharpur (Rajasthan), Hyderabad, the Delhi–Jaipur section, and Nemili (Tamil Nadu).
  - Reported targets: barrier-free tolling on 10,000 km over two years, and transition of 1,100+ plazas.
  - The Delhi–Meerut Expressway was an early pilot, where HD cameras read the plate and deduct from FASTag.
  - These are news reports with varying dates and claims. No official NHAI document was fetched.
  - — [Autocar India](https://www.autocarindia.com/car-news/india-gets-its-first-barrier-free-tolling-system-in-gujarat-439614); [Deccan Herald](https://www.deccanherald.com/india/gujarat/first-barrier-less-multi-lane-free-flow-tolling-system-launched-in-gujarat-3987982); [NBM&CW: NHAI to pilot ANPR+FASTag](https://www.nbmcw.com/news/nhai-to-pilot-barrier-free-tolling-system-using-anpr-and-fastag.html); [Business Today (Jul 2026)](https://www.businesstoday.in/amp/india/story/centre-picks-fastag-based-barrier-free-tolling-over-gps-technology-544494-2026-07-22); [Angel One](https://www.angelone.in/news/economy/nhai-launches-india-s-first-barrier-less-tolling-system-on-nh-48-using-mlff-technology)

### Inferences
- **ANPR vs generic OCR (synthesis):**

  | Aspect | Generic OCR app (e.g., scanning a document) | ANPR |
  |---|---|---|
  | Input | Text is the main content, roughly frontal, good light | Plate is a small region in a cluttered scene, possibly angled, blurred, at night, dirty, or occluded |
  | Key problem | Character recognition | **Finding** the plate, **rectifying** it, then recognising it, at video rates |
  | Text structure | Free-form language | Short, constrained grammar (e.g. Indian format `SS NN XX NNNN`, plus the BH series) usable for validation |
  | Temporal | Single image | Video: one vehicle appears in many frames, so the system tracks and votes across frames |
  | Output | Text | Structured event: plate string, confidence, time, camera, crop image, vehicle type, plus database lookup |
  | Failure cost | Low | Wrong plate means a wrong fine or toll charge, so legal and privacy concerns follow |

- **Reference pipeline** (the report writer can turn this into a diagram):
  ```
  Camera / video file
     │  (frame grab, e.g. cv2.VideoCapture; frame skipping)
     ▼
  [1] Pre-check: motion / trigger (optional)
     ▼
  [2] Vehicle detection (YOLO, COCO classes car/motorcycle/bus/truck)  ← optional but recommended in busy scenes
     ▼
  [3] Plate detection/localisation inside the vehicle ROI (fine-tuned YOLO)  → bbox (or 4 corners)
     ▼
  [4] Rectification: perspective warp to a frontal rectangle (4-corner keypoints / WPOD-Net style / contour corners)
     ▼
  [5] Plate image enhancement (grayscale, CLAHE, denoise, resize to recognizer input)
     ▼
  [6] Recognition: segmentation-based (threshold → contours → per-char classifier)
         OR segmentation-free (CRNN-CTC / CR-NET / fast-plate-ocr / PaddleOCR / TrOCR …)   ← other researcher
     ▼
  [7] Post-processing: character confusion fixes (0/O, 1/I, 8/B) by position, regex validation of the Indian format, 2-line plate handling
     ▼
  [8] Tracking + temporal aggregation (track ID via IoU/SORT/ByteTrack; majority vote / confidence-weighted vote across frames)
     ▼
  [9] Storage + business logic (DB upsert, entry/exit events, watch-lists, dashboard)
  ```
- Laroca et al. show that a **layout/format-aware post-processing step** gives measurable gains (+2.1 pp). For India, an equivalent is a **state-code and format grammar check**: the first two letters must be a valid state/UT code, plus a BH-series pattern. This is a cheap, academically defensible contribution.
- **Applications relevant to an Indian student project:** gated campus/society entry-exit logging, parking (entry/exit time, fee), toll/MLFF (the FASTag cross-check above), law enforcement and e-challan (red-light or speed cameras, though the official e-challan pipeline was not researched here), stolen or blacklisted vehicle alerts, and fleet/logistics yards.

### Gaps
- No official MoRTH/NHAI document on MLFF ANPR accuracy requirements was fetched. All tolling facts come from news reports.
- No source was fetched on how Indian e-challan systems (traffic police ITMS) use ANPR. Treat it as an application example only, without specifics.
- The full text of the Shashirangana et al. survey could not be read (403). Its taxonomy of traditional methods (edge/colour/texture/character-based) is commonly cited, but was **not verified** this session.
- The WPOD-Net paper's internal details (it regresses an affine transform per cell to unwarp a plate to a rectangle, and uses YOLOv2 for vehicles first) are from prior knowledge. The ECCV page returned 403, so they are **not verified** this session.

---

## 2. CV fundamentals needed, and the OpenCV functions for each

### Takeaway
A plate-recognition system needs only a modest, well-defined set of classical CV operations: colour conversion, filtering, thresholding, edges and contours, morphology, perspective warp, and contrast enhancement. These are used (a) as the **whole detector** in a traditional pipeline, or (b) as **pre- and post-processing around a deep detector** (cropping, rectifying, and enhancing the plate before OCR). In a modern system, their most valuable roles are **plate-crop rectification and enhancement** (perspective warp + CLAHE), not detection.

### Cited Findings
- **Otsu thresholding [verified]:** `cv.threshold(blur, 0, 255, cv.THRESH_BINARY + cv.THRESH_OTSU)`. The passed threshold (0) is ignored. Otsu picks the threshold that **minimises the weighted within-class variance** and works best on **bimodal histograms**. The tutorial applies `cv.GaussianBlur(img, (5,5), 0)` first and shows that the result is cleaner. — [OpenCV thresholding tutorial source](https://raw.githubusercontent.com/opencv/opencv/4.x/doc/py_tutorials/py_imgproc/py_thresholding/py_thresholding.markdown)
- **Adaptive thresholding [verified]:** `cv.adaptiveThreshold(img, 255, method, cv.THRESH_BINARY, blockSize=11, C=2)`. `method` is either `cv.ADAPTIVE_THRESH_MEAN_C` (neighbourhood mean − C) or `cv.ADAPTIVE_THRESH_GAUSSIAN_C` (Gaussian-weighted sum − C). — [same source](https://raw.githubusercontent.com/opencv/opencv/4.x/doc/py_tutorials/py_imgproc/py_thresholding/py_thresholding.markdown)
- **Morphology [verified]:**
  - `cv.erode` and `cv.dilate`.
  - `cv.morphologyEx(img, op, kernel)` with `op` set to:
    - `MORPH_OPEN`: erode then dilate; removes small noise.
    - `MORPH_CLOSE`: dilate then erode; fills small holes.
    - `MORPH_GRADIENT`: dilate − erode; outline.
    - `MORPH_TOPHAT`: input − opening; small **bright** details.
    - `MORPH_BLACKHAT`: closing − input; small **dark** details.
  - Kernels come from `cv.getStructuringElement(shape, ksize)`, with shape `MORPH_RECT`, `MORPH_ELLIPSE`, or `MORPH_CROSS`. The source also lists `MORPH_DIAMOND`.
  - — [OpenCV morphology tutorial source](https://raw.githubusercontent.com/opencv/opencv/4.x/doc/py_tutorials/py_imgproc/py_morphological_ops/py_morphological_ops.markdown)
- **Histogram equalisation and CLAHE [verified]:**
  - `cv.equalizeHist()` uses the global histogram. It performs poorly when an image has both very bright and very dark regions: bright detail is lost.
  - CLAHE splits the image into tiles (default **8×8**) and equalises each one. It **clips histogram bins above clipLimit** (OpenCV default **40**) and redistributes them to avoid amplifying noise. Bilinear interpolation removes tile seams.
  - API: `clahe = cv.createCLAHE(clipLimit=2.0, tileGridSize=(8,8)); out = clahe.apply(gray)`. The input is grayscale.
  - — [OpenCV histogram-equalisation tutorial source](https://raw.githubusercontent.com/opencv/opencv/4.x/doc/py_tutorials/py_imgproc/py_histograms/py_histogram_equalization/py_histogram_equalization.markdown)
- Laroca et al. note that **plates often occupy very few pixels** and that detectors struggle with small objects. Resolution and resizing choices therefore matter directly. — [ar5iv](https://ar5iv.labs.arxiv.org/html/1909.01754)

### Inferences
Concept-by-concept reference table. OpenCV names are tagged [verified] or [std API, not re-fetched]. Math is standard textbook material.

| Concept | What it is | Why it matters for plates | OpenCV (Python `cv2`) |
|---|---|---|---|
| Digital image representation | H×W×C array of uint8 (0–255). OpenCV loads **BGR** order, not RGB | Every later step manipulates this array; the BGR/RGB mix-up is a classic bug when passing frames to DL models | `cv2.imread`, `cv2.imwrite` [std API]; NumPy slicing for crops |
| Acquisition & frame extraction | Grab frames from a webcam, RTSP IP camera, or video file; choose resolution and FPS; skip frames | Plate pixel height drives OCR accuracy, and shutter speed drives motion blur; processing every Nth frame saves compute | `cv2.VideoCapture(0 / "rtsp://…" / "file.mp4")`, `.read()`, `.get(cv2.CAP_PROP_FPS)`, `.set(...)` [std API] |
| Resizing & normalisation | Scale to the network input size (letterbox for YOLO); scale pixels to [0,1] or standardise | Detectors expect fixed input; recognisers need a fixed plate-crop size (e.g. CR-NET 352×128 in Laroca) | `cv2.resize(img, (w,h), interpolation=cv2.INTER_LINEAR/INTER_CUBIC/INTER_AREA)` [std API] |
| Grayscale conversion | Y = 0.299R + 0.587G + 0.114B (ITU-R BT.601 weights, standard) | Most classical plate methods and many OCR engines work on intensity | `cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)`; `COLOR_BGR2HSV` for colour segmentation [std API] |
| Noise reduction | Gaussian (weighted average), median (non-linear, good for salt-and-pepper), bilateral (edge-preserving: weights by spatial **and** intensity distance) | Removes sensor and compression noise before threshold or edge steps; **bilateral keeps character edges sharp**, which is why many plate tutorials use it before Canny | `cv2.GaussianBlur(img,(5,5),0)` [verified]; `cv2.medianBlur(img,5)`, `cv2.bilateralFilter(img, d=11, sigmaColor=17, sigmaSpace=17)` [std API] |
| Thresholding / binarisation | Global fixed T; Otsu (automatic T, minimises within-class variance σ²_w(T)=w₀σ₀²+w₁σ₁²); adaptive (local T per block) | Separates characters from the plate background for segmentation-based OCR; **adaptive** handles uneven light and shadows across the plate | `cv2.threshold(..., cv2.THRESH_BINARY + cv2.THRESH_OTSU)`, `cv2.adaptiveThreshold(...)` [verified]; `THRESH_BINARY_INV` for dark text [std API] |
| Edge detection | Sobel: gradient via 3×3 kernels Gx=[[-1,0,1],[-2,0,2],[-1,0,1]], Gy=Gxᵀ; magnitude √(Gx²+Gy²). Canny: Gaussian smoothing → gradient → non-maximum suppression → hysteresis with two thresholds | Plates have **dense vertical edges** (character strokes), the basis of classical edge-density detectors | `cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)`, `cv2.Canny(gray, 30, 200)` [std API] |
| Contour detection | Trace boundaries of connected regions in a binary or edge map | Candidate plate rectangles (classical detection) and candidate characters (segmentation) | `cv2.findContours(binary, cv2.RETR_TREE/RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)` (returns 2 values in OpenCV 4.x), `cv2.contourArea`, `cv2.boundingRect`, `cv2.minAreaRect`, `cv2.arcLength`, `cv2.approxPolyDP(c, 0.018*peri, True)` (keep 4-vertex polygons) [std API] |
| Image segmentation | Partition the image into meaningful regions: thresholding, colour, connected components, or learned (semantic/instance) | Character segmentation (classical OCR); plate vs background; colour segmentation (e.g., yellow commercial plates) | `cv2.connectedComponentsWithStats`, `cv2.inRange(hsv, lo, hi)` [std API] |
| Morphological ops | Erode/dilate/open/close/top-hat/black-hat with a structuring element | **Black-hat** emphasises dark characters on light plates; **closing** with a wide rectangular kernel merges characters into one plate-shaped blob; **opening** removes specks | `cv2.morphologyEx(..., cv2.MORPH_BLACKHAT/CLOSE/OPEN/TOPHAT)`, `cv2.getStructuringElement(cv2.MORPH_RECT,(13,5))` [verified] |
| Perspective transformation | A 3×3 homography H maps 4 source corners to 4 destination corners: [x',y',w']ᵀ = H[x,y,1]ᵀ, giving (x'/w', y'/w') | **Rectifies angled plates** into frontal rectangles before OCR, the main remedy for the "inclination" errors noted by Laroca | `M = cv2.getPerspectiveTransform(src4, dst4)`; `cv2.warpPerspective(img, M, (W,H))`; affine alternatives `cv2.getAffineTransform` / `cv2.warpAffine` [std API] |
| Enhancement | Histogram equalisation; CLAHE; gamma correction (out = 255·(in/255)^γ, γ<1 brightens dark images); sharpening (unsharp mask: img + k·(img − blur)); deblurring (Wiener or deconvolution, or DL deblur) | Night, shadow, and glare plates; CLAHE is the standard low-cost choice for plate crops | `cv2.equalizeHist`, `cv2.createCLAHE` [verified]; `cv2.LUT` for gamma, `cv2.addWeighted` for unsharp mask, `cv2.filter2D` for kernels [std API]; `cv2.fastNlMeansDenoising` [std API] |
| Object detection | Predict class and bounding box (and optionally keypoints) for objects; classical (Haar, HOG+SVM) or DL (YOLO, SSD, Faster R-CNN, DETR) | Vehicle and plate localisation, the step where DL most outperforms classical methods (see Section 3) | `cv2.CascadeClassifier(...).detectMultiScale` [std API]; `cv2.dnn.readNetFromONNX` [std API]; or Ultralytics / ONNX Runtime |

- **A typical classical plate-localisation recipe:** gray → bilateralFilter → Canny → findContours → sort by area → approxPolyDP → keep 4-corner polygons with aspect ratio in a plausible band → crop/warp. Its weakness is that it depends on clear plate borders and a frontal view. It breaks with clutter, angle, and Indian two-line, non-standard, or decorated plates (see Section 3).
- **Recommended role in a modern build:** use classical ops for **post-detection** work: perspective rectification (using 4 corners from a keypoint model, or from `minAreaRect`/`approxPolyDP` inside the YOLO crop), CLAHE, and resizing. This is where they still add measurable value. They also make a good **ablation study**: OCR accuracy with and without CLAHE, deskew, or super-resolution.

### Gaps
- docs.opencv.org pages for `Canny`, `findContours`, `approxPolyDP`, `bilateralFilter`, `getPerspectiveTransform`, `warpPerspective`, and `VideoCapture` could not be fetched (403). The names and signatures listed are the standard OpenCV 4.x API, but were not re-verified this session. A quick check against https://docs.opencv.org/4.x/ is advisable before printing them in a report.
- No benchmark was found that quantifies the gain from CLAHE or deskewing on Indian plates. This is an experiment the team could run itself.

---

## 3. Plate-detection approaches: traditional, Haar, HOG+SVM, YOLO, other DL, WPOD-Net. Vehicle-first or plate-direct?

### Takeaway
For a 2026 student project, a **fine-tuned small YOLO (or another single-stage DL detector) on Indian plate data** is the practical default. Classical and Haar methods are worth implementing only as **baselines for comparison**. Detecting **vehicles first and then plates inside each vehicle crop** is supported by the literature for busy scenes: it reduces false positives from signboards and makes small plates larger relative to the detector input. For a fixed gate camera, where the vehicle fills the frame, direct plate detection is sufficient.

### Cited Findings
- **Haar cascades:** OpenCV ships only **Russian** plate cascades: `haarcascade_russian_plate_number.xml` and `haarcascade_license_plate_rus_16stages.xml`. The fetched listing showed no Indian cascade (listing truncated). — [OpenCV GitHub data/haarcascades](https://github.com/opencv/opencv/tree/4.x/data/haarcascades)
- **Indian Haar cascades:** Only community repositories exist. Examples are `shubhambhalala/indian_licenseplate_recognition` (pipeline: "Image → HaarCascade indian_license_plate → Extracted Plate → Character Segmentation" → CNN) and `maheshmb13/Traffic-Management`, which states that its Haar approach does not work in all conditions and that "only a few set of angles work fine". These were not opened or validated. — [GitHub: shubhambhalala/indian_licenseplate_recognition](https://github.com/shubhambhalala/indian_licenseplate_recognition); [GitHub: maheshmb13/Traffic-Management](https://github.com/maheshmb13/Traffic-Management)
- An Indian in-the-wild plate dataset paper exists (arXiv:2111.06054, "Indian Licence Plate Dataset in the wild"), with code and data in `sanchit2843/Indian_LPR`. — [arXiv PDF](https://arxiv.org/pdf/2111.06054.pdf) (search result only; details belong to the dataset researcher)
- **Vehicle-first rationale (Laroca et al. 2021):**
  - Traffic scenes contain **text blocks (traffic signs, shop phone numbers) mistaken for plates**.
  - Plates "often occupy very few pixels" and detectors struggle with small objects.
  - Detecting vehicles first **reduces false positives and narrows the search region**.
  - The system still runs at >70 FPS on a Titan Xp.
  - — [ar5iv](https://ar5iv.labs.arxiv.org/html/1909.01754)
- The WPOD-Net reference implementation (Silva & Jung, ECCV 2018) also uses a three-step **vehicle detection → plate detection → OCR** flow. — [GitHub: alpr-unconstrained](https://github.com/sergiomsilva/alpr-unconstrained)
- **YOLO family status (Ultralytics, late 2026):**
  - The YOLO11 docs page calls **YOLO26** "the latest Ultralytics model". YOLO26 adds an optional **NMS-free end-to-end head**, **removes DFL**, and introduces **ProgLoss**, **STAL (Small-Target-Aware Label Assignment)**, and the **MuSGD** optimiser.
  - A **P2 small-object head variant** is offered only as a YAML config, with no pretrained weights.
  - The docs cite arXiv 2606.03748. A separate third-party benchmarking paper is arXiv 2509.25164.
  - — [Ultralytics YOLO26 docs](https://docs.ultralytics.com/models/yolo26/); [Ultralytics YOLO11 docs](https://docs.ultralytics.com/models/yolo11/); [arXiv 2509.25164](https://arxiv.org/html/2509.25164v5)
- **Ultralytics licensing:** YOLO11 and YOLO26 code and models are under **AGPL-3.0** or an Ultralytics Enterprise licence. Models **trained on your own data, including from pretrained checkpoints, default to AGPL-3.0**. Closed-source or private internal use, including exported models, requires an Enterprise licence. — [Ultralytics YOLO26 docs](https://docs.ultralytics.com/models/yolo26/); [Ultralytics YOLO11 docs](https://docs.ultralytics.com/models/yolo11/)
- **WPOD-Net (rectification-aware detection)** and Laroca's layout-classifying detector are the two well-known research designs that go beyond plain bounding boxes. Laroca still reports errors on inclined plates, which motivates rectification. — [ar5iv](https://ar5iv.labs.arxiv.org/html/1909.01754); [alpr-unconstrained](https://github.com/sergiomsilva/alpr-unconstrained)

### Inferences
Comparison table (synthesis; the "how it works" descriptions are standard textbook knowledge):

| Approach | How it works | Pros | Cons | Compute | Student-project suitability |
|---|---|---|---|---|---|
| **Classical edges/contours + heuristics** | Gray → bilateral → Canny or vertical Sobel → (close) → contours → 4-corner / aspect-ratio / area filters | No training data; explainable; fast on CPU; good teaching value | Brittle: clutter, angle, low light, Indian non-standard fonts or decorations, two-line plates, plates without crisp borders; many hand-tuned thresholds | Very low | **Baseline only.** Implement in a week to show why DL is needed |
| **Colour-based** | HSV `inRange` for plate background colour (India: white private, yellow commercial, green EV, black self-drive rental, etc.), then morphology and contours | Exploits Indian colour coding; can also yield a "vehicle category" | Fails under colour casts, night IR (grayscale), faded or dirty plates, and similarly coloured backgrounds | Very low | Useful as **auxiliary classification** (plate colour → vehicle type), not as the main detector |
| **Haar cascade (Viola–Jones 2001)** | Haar-like rectangle features computed via an integral image; AdaBoost picks features; an attention cascade rejects background early; multi-scale sliding window | Fast on CPU; built into OpenCV | Only Russian cascades ship with OpenCV; frontal and upright only; many false positives; training your own (`opencv_traincascade`) is slow and dated | Low | Baseline at most. No official Indian cascade exists |
| **HOG + linear SVM (Dalal & Triggs 2005)** | Histograms of oriented gradients in cells/blocks → linear SVM → sliding window + NMS | Classic, explainable, trainable on a small dataset (e.g., with dlib or scikit-image) | Rigid template; poor with rotation, scale, and occlusion; slow sliding window; far behind CNNs on hard scenes | Low–medium | Optional second baseline if the team wants a "classical ML" comparison |
| **YOLO (one-stage CNN; v5/v8/11/26 from Ultralytics)** | Single forward pass predicts boxes, classes, and objectness on a grid at multiple scales; NMS (or NMS-free in YOLO26 e2e) | State of the art speed/accuracy; easy fine-tuning (`yolo train data=plates.yaml model=yolo26n.pt`); exports to ONNX, OpenVINO, TFLite; huge ecosystem | AGPL-3.0 licence; small plates at distance need higher input resolution or a P2 head; needs a labelled Indian dataset | Low (n/s) to high (l/x) | **Recommended primary detector** (n or s size) |
| **Other one-stage: SSD, RetinaNet** | Multi-scale anchor boxes; RetinaNet uses focal loss for class imbalance | Permissive licences in torchvision (BSD) | Older; generally behind modern YOLO on speed/accuracy; more setup | Medium | Option if AGPL is a concern |
| **Two-stage: Faster R-CNN** | Region Proposal Network → RoI pooling → classification/box refinement | High localisation accuracy; good on small objects with FPN | Slower (not real time on CPU); heavier training | High | Comparison experiment only |
| **Transformer: RT-DETR / DETR family** | CNN backbone + transformer encoder-decoder with set prediction (no NMS) | NMS-free; strong accuracy; available in Ultralytics and HF | Heavier; needs more data and GPU; slower on CPU | Medium–high | Optional "advanced comparison" |
| **WPOD-Net (Silva & Jung 2018)** | Fully convolutional net that, per cell, predicts plate presence and **affine transform parameters**, used to **unwarp** the plate to a frontal rectangle (paper details not re-verified this session) | Detection and rectification in one; handles oblique views | Old stack (TF 1.x, Py2.7); applied on vehicle crops; needs corner annotations to retrain | Medium | Inspiration for a **rectification module**. Modern equivalent: YOLO-pose/keypoint model predicting the 4 plate corners → `cv2.getPerspectiveTransform` |

- **Vehicle-first vs plate-direct (recommendation):**
  - **Gate/parking camera** (vehicle large, slow, controlled angle): detect plates directly with one model. This is simpler and faster.
  - **Road or traffic camera** (multiple vehicles, wide view, signage): run vehicle detection with a COCO-pretrained YOLO (classes car, motorcycle, bus, truck need **no training**), then plate detection on each vehicle crop. This also provides **vehicle type for free** and a natural unit for **tracking and multi-frame voting**.
  - Making this choice **configurable** and evaluating both is itself a good experiment.
- **Indian specifics that affect detection:** two-line plates (common on motorcycles and auto-rickshaws), many non-HSRP or hand-painted plates, decorative fonts, stickers and text near the plate, and multiple plate colours. Each argues for **DL detection trained on Indian data** rather than generic or Russian cascades.
- **Going beyond bounding boxes (academic value):** predict **4 corner keypoints** (YOLO-pose style) to enable perspective rectification. Then measure OCR accuracy with box crop only vs rectified crop. This replicates the idea behind WPOD-Net with a modern toolchain.

### Gaps
- Original Viola–Jones (CVPR 2001) and Dalal–Triggs (CVPR 2005) papers were **not fetched**. Descriptions are standard textbook knowledge. Commonly used links: [Viola & Jones 2001 (CMU mirror)](https://www.cs.cmu.edu/~efros/courses/LBMV07/Papers/viola-cvpr-01.pdf), [Dalal & Triggs 2005 (INRIA)](https://lear.inrialpes.fr/people/triggs/pubs/Dalal-cvpr05.pdf). Both are unverified this session.
- No peer-reviewed head-to-head comparison of Haar vs HOG vs YOLO **on Indian plates** was found in this session.
- The WPOD-Net architecture details were not re-verified (ECCV page 403).
- The YOLO26 release date was not stated on the docs page. Search results list Business Wire press releases dated 2026-01-14 and 2026-07-14 ([BusinessWire Jan 2026](https://www.businesswire.com/news/home/20260114168538/en)), but these were not opened. This suggests YOLO26 launched around January 2026 (**unverified**).

---

## 4. Publicly available pretrained plate-detection models and their licences

### Takeaway
There are ready-to-use plate detectors. The cleanest option for a student project is **open-image-models / fast-alpr** (MIT-licensed code, ONNX YOLOv9 plate detectors with published mAP). Many Hugging Face and Roboflow plate models exist but often **lack a stated licence or training-data provenance**. None found is clearly trained on Indian plates, so **fine-tuning on Indian data is still needed**.

### Cited Findings
- **open-image-models** (MIT code licence) provides YOLOv9-based "end2end" plate detectors, all with published validation metrics. The **weights licence and training dataset are not stated**, and no latency numbers are reported. — [GitHub: ankandrew/open-image-models](https://github.com/ankandrew/open-image-models)

  | Model | Input | Precision | Recall | mAP50 | mAP50-95 |
  |---|---|---|---|---|---|
  | yolo-v9-s-608-license-plate-end2end | 608 | 0.957 | 0.917 | 0.966 | 0.772 |
  | yolo-v9-t-640-license-plate-end2end | 640 | 0.966 | 0.896 | 0.958 | 0.758 |
  | yolo-v9-t-512-license-plate-end2end | 512 | 0.955 | 0.901 | 0.948 | 0.724 |
  | yolo-v9-t-416-license-plate-end2end | 416 | 0.94 | 0.894 | 0.94 | 0.702 |
  | yolo-v9-t-384-license-plate-end2end | 384 | 0.942 | 0.863 | 0.92 | 0.687 |
  | yolo-v9-t-256-license-plate-end2end | 256 | 0.937 | 0.797 | 0.858 | 0.606 |

  These metrics are on the author's own (undocumented) validation set, **not** on Indian data. They are not comparable to other papers.
- **fast-alpr** (MIT) combines an open-image-models detector (example `yolo-v9-t-384-license-plate-end2end`) with **fast-plate-ocr** (example `cct-xs-v2-global-model`). It can plug in Tesseract or a custom OCR, runs on ONNX Runtime with CPU, CUDA, OpenVINO, DirectML, and QNN extras, and publishes no benchmark numbers in its README. — [GitHub: ankandrew/fast-alpr](https://github.com/ankandrew/fast-alpr)
- **Hugging Face:** many community plate detectors exist (YOLOv8/YOLO11 fine-tunes, e.g. `Babblu2821/alpr-plate-detector`, `Nuurrr66/license-plate-detector`, `yasirfaizahmed/license-plate-object-detection`). Most search-retrieved cards **showed no licence**. Several list `keremberke/license-plate-object-detection` as training data. A YOLOS-based (transformer) model by `nickmuchi` lists **apache-2.0**. — [HF: nickmuchi/yolos-small-finetuned-license-plate-detection](https://huggingface.co/nickmuchi/yolos-small-finetuned-license-plate-detection); [HF: Babblu2821/alpr-plate-detector](https://huggingface.co/Babblu2821/alpr-plate-detector); [HF: Nuurrr66/license-plate-detector](https://huggingface.co/Nuurrr66/license-plate-detector) (cards not individually opened)
- Any model **fine-tuned from Ultralytics YOLO weights inherits AGPL-3.0 by default**. — [Ultralytics YOLO26 docs](https://docs.ultralytics.com/models/yolo26/)
- An Indian-specific option exists: the **INPR** PyPI library ("a deep learning based library to detect indian number plates"). Licence and quality were not checked. — [PyPI: inpr](https://pypi.org/project/inpr)

### Inferences
- **Recommended strategy:**
  1. Use a pretrained generic plate detector (open-image-models, or an Ultralytics YOLO fine-tuned by the team) as a **zero-shot baseline on Indian test images**.
  2. **Fine-tune** a small YOLO on an Indian plate dataset.
  3. Report the improvement. This "pretrained baseline vs Indian fine-tune" comparison is a meaningful academic result.
- **Licensing for an academic project:** AGPL-3.0 is fine if the team **publishes its source code**. AGPL applies even to network/server use, so a hosted dashboard must also offer its source. If the college or a sponsor wants a closed-source product, prefer MIT/Apache options: open-image-models (code MIT, weights licence unclear), torchvision detectors (BSD), or RT-DETR from non-Ultralytics repos (check each).
- Check each Hugging Face or Roboflow model's **licence field and dataset licence** before use, and document this in the report's ethics/legal section.

### Gaps
- The open-image-models **weights licence** and training dataset are undocumented in the README.
- The licence of `keremberke/license-plate-object-detection` (reportedly from Roboflow Universe) was not verified.
- Roboflow Universe licence-plate models were not examined individually this session.

---

## 5. Reported CPU speeds (FPS/latency) for small YOLO models

### Takeaway
On Ultralytics' current benchmark (8 AMD EPYC 9655 server cores, ONNX Runtime FP32, 640 px, **model inference only**), YOLO26n takes about **5.5 ms** and YOLO11n about **8.7 ms** per image. That is a **theoretical** ~115–180 FPS of pure inference. A student laptop CPU with full pre/post-processing, a second-stage OCR, and Python overhead will be markedly slower. A realistic plan is to process a subset of frames (e.g., 5–15 per second) on CPU, or to use a GPU, OpenVINO, or a smaller input size.

### Cited Findings
- **YOLO11 (COCO, 640 px)** — [Ultralytics YOLO11 docs](https://docs.ultralytics.com/models/yolo11/)

  | Model | mAP50-95 | CPU ONNX (ms) | GPU TensorRT FP16 (ms) | Params (M) | FLOPs (B) |
  |---|---|---|---|---|---|
  | YOLO11n | 39.5 | 8.66 ± 0.33 | 0.399 | 2.6 | 6.5 |
  | YOLO11s | 47.0 | 19.01 ± 0.10 | 0.523 | 9.4 | 21.6 |
  | YOLO11m | 51.5 | 48.47 ± 1.59 | 0.898 | 20.1 | 68.1 |
  | YOLO11l | 53.4 | 60.03 ± 1.83 | 1.269 | 25.3 | 87.2 |
  | YOLO11x | 54.7 | 127.95 ± 1.28 | 1.854 | 56.9 | 195.3 |

- **YOLO26 (COCO, 640 px)** — [Ultralytics YOLO26 docs](https://docs.ultralytics.com/models/yolo26/)

  | Model | mAP50-95 | mAP50-95 (e2e, NMS-free) | CPU ONNX (ms) | GPU TensorRT FP16 (ms) | Params (M) | FLOPs (B) |
  |---|---|---|---|---|---|---|
  | YOLO26n | 40.9 | 40.1 | 5.49 ± 0.03 | 0.447 | 2.4 | 5.5 |
  | YOLO26s | 48.6 | 47.8 | 15.83 ± 0.06 | 0.592 | 9.5 | 20.9 |
  | YOLO26m | 53.1 | 52.5 | 47.82 ± 0.11 | 0.924 | 20.4 | 68.4 |
  | YOLO26l | 55.0 | 54.4 | 59.54 ± 0.17 | 1.251 | 24.8 | 86.8 |
  | YOLO26x | 57.5 | 56.9 | 125.82 ± 0.19 | 1.859 | 55.7 | 194.4 |

- **Benchmark conditions for both tables:**
  - CPU: **8 cores of AMD EPYC 9655, ONNX Runtime 1.32, FP32**.
  - GPU: **NVIDIA RTX PRO 6000, TensorRT FP16**.
  - Latency is averaged after warm-up and **excludes preprocessing and external postprocessing such as NMS**.
  - — [Ultralytics YOLO11 docs](https://docs.ultralytics.com/models/yolo11/); [YOLO26 docs](https://docs.ultralytics.com/models/yolo26/)
- Ultralytics' headline claim: **up to 43% faster CPU ONNX inference for YOLO26n vs YOLO11n**, measured on an **Intel Xeon @ 2.00 GHz**. This is a vendor figure for the nano model on one CPU. — [Ultralytics YOLO26 docs / search summary](https://docs.ultralytics.com/models/yolo26/); [Ultralytics blog](https://www.ultralytics.com/blog/ultralytics-yolo26-the-new-standard-for-edge-first-vision-ai)
- The YOLO26 vs YOLOv8 comparison page states that YOLO26 is faster on CPU at most scales, but **YOLOv8x is faster than YOLO26x on CPU (479.1 ms vs 525.8 ms)** in that comparison. These are different absolute numbers from the EPYC tables above, which implies different benchmark hardware. — [Ultralytics: YOLO26 vs YOLOv8](https://docs.ultralytics.com/compare/yolo26-vs-yolov8)
- An Intel press release claims **sub-5 ms** YOLO26 inference with OpenVINO "in supported CPU and GPU scenarios" (vendor claim). — [Ultralytics/Intel news](https://www.ultralytics.com/zh/news/ultralytics-yolo26-to-bring-real-time-computer-vision-to-intel-processors)
- Laroca et al.'s 3-stage YOLOv2-family ALPR ran at **>70 FPS on a Titan Xp GPU** (2021). — [ar5iv](https://ar5iv.labs.arxiv.org/html/1909.01754)

### Inferences
- **Inference-only FPS ≈ 1000 / latency_ms.** YOLO26n gives about 182 FPS and YOLO11n about 115 FPS on the EPYC benchmark. These are **upper bounds**. A consumer laptop CPU has fewer and slower cores, and the real pipeline adds video decode, letterboxing, NMS, a plate-stage second pass (in vehicle-first mode), OCR, and DB writes. Expect substantially lower end-to-end throughput. The team should **measure its own end-to-end FPS on its hardware** and report it as a result.
- Plates are small objects. Choosing **YOLO26n/s with STAL**, or trying the **P2 head config**, is a reasonable small-object experiment. Note that the P2 variant has **no pretrained weights**.
- COCO mAP is **not** plate-detection accuracy. It only indicates relative model capacity. Plate mAP must be measured on the team's Indian test split.

### Gaps
- No independent (non-Ultralytics) benchmark of YOLO11n/YOLO26n on **consumer laptop CPUs** was found in this session.
- Earlier versions of the Ultralytics docs (pre-2026) reportedly listed **different, larger CPU ONNX ms values** measured on other hardware. They were not fetched, so they are not reported here. Use the hardware-qualified numbers above, and cite the page as accessed in Dec 2026.
- The arXiv ID cited on the YOLO26 docs page (2606.03748) was not opened.
