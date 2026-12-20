# Existing ANPR Systems (Competitor Analysis) and Hardware / Deployment Requirements

Scope: open-source and commercial ANPR/ALPR systems relevant to an Indian final-year B.Tech project, plus hardware options, benchmark numbers, real-time feasibility on CPU-only laptops, and live CCTV/RTSP considerations. Research date: Dec 2026. Vendor numbers are labelled **[VENDOR CLAIM]**. INR prices are **approximate** retailer/marketplace listings and change often.

---

## Q1. Which open-source ANPR systems exist, how do they work, and what is their status?

### Takeaway
The main open-source options split into (a) **OpenALPR**, which is legacy: AGPL, Tesseract 3-based, US/EU only, India not supported; (b) **modern lightweight stacks**: ankandrew's MIT-licensed `fast-alpr` = `open-image-models` (YOLOv9-tiny plate detector) + `fast-plate-ocr` (CCT OCR), all ONNX; and (c) **NVR integrations**: Frigate's built-in LPR (YOLOv9 detector + PaddleOCR-based recogniser, multi-frame refinement) and CodeProject.AI's ALPR module (PaddleOCR, with fragile versioning). None of them ships a validated India-specific model. Indian GitHub repos are mostly small student-style YOLO + OCR pipelines.

### Cited Findings

**OpenALPR (openalpr/openalpr)**
- License AGPL-3.0, with "commercial-friendly licensing available". About 11.5k stars, 2.5k forks, 493 open issues and 29 open PRs. — [GitHub openalpr/openalpr](https://github.com/openalpr/openalpr)
- Requires Tesseract OCR v3.0.4 and OpenCV 2.4.8+. The install example targets Ubuntu 16.04 and the build badge points to the defunct travis-ci.org. Both point to an old, effectively unmaintained codebase. — [GitHub openalpr/openalpr](https://github.com/openalpr/openalpr)
- The CLI country option accepts only "us" and "eu". India is not mentioned. — [GitHub openalpr/openalpr](https://github.com/openalpr/openalpr)
- Released as a free download in late 2015. Rekor acquired the OpenALPR technology in March 2019, and the founder/CTO Matt Hill's company was acquired by Rekor in 2019. — [Engadget tag page](https://www.engadget.com/tag/openalpr), [Traffic Technology Today](https://www.traffictechnologytoday.com/news/acquisitions-mergers/waycare-acquired-by-alpr-and-traffic-ai-company-rekor-systems-for-us61m.html), [CB Insights](https://www.cbinsights.com/company/openalpr)
- Plate Recognizer, a competitor, says the open-source project became "productized" (it became Rekor Scout / CarCheck). Treat this as a competitor's opinion. I found no official end-of-life notice. — [Plate Recognizer blog, OpenALPR tag](https://platerecognizer.com/tag/openalpr/)
- Rekor CarCheck is a web API that returns plate, state, make, model, colour and orientation. — [OpenALPR / Rekor site](https://www.openalpr.com/)

**fast-alpr / open-image-models / fast-plate-ocr (ankandrew)**
- `fast-alpr`: MIT license, about 892 stars and 145 forks. It uses ONNX models by default and lets you swap in custom models. The default detector is `yolo-v9-t-384-license-plate-end2end` (from open-image-models). The default OCR is `cct-xs-v2-global-model` (from fast-plate-ocr), and the README also shows Tesseract plugged in as a custom OCR. — [GitHub fast-alpr](https://github.com/ankandrew/fast-alpr)
- Runtime extras: ONNX Runtime CPU, CUDA GPU, **OpenVINO** (Intel CPUs), DirectML (Windows) and Qualcomm QNN. The README gives no accuracy or speed numbers. — [GitHub fast-alpr](https://github.com/ankandrew/fast-alpr)
- `fast-plate-ocr`: MIT license, about 828 stars. It ships four "global" models (cct-s/xs v1/v2) built on the Compact Convolutional Transformer architecture. The v2 models add optional region/country prediction. **India is not listed** among regions. — [GitHub fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr)
- fast-plate-ocr latency on an RTX 3090 at batch size 1: cct-xs-v2 0.47 ms (about 2,144 plates/s) and cct-s-v2 0.68 ms (about 1,480 plates/s). No CPU numbers are given on the README page. — [GitHub fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr)
- fast-plate-ocr supports training or fine-tuning on a custom dataset (Keras 3 with a TF, JAX or PyTorch backend), has a CLI and a fine-tuning notebook, and exports to ONNX, TFLite and CoreML. — [GitHub fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr)

**Frigate NVR – License Plate Recognition**
- LPR reads plates on car, motorcycle, bus and truck objects. If the main model has no `license_plate` class, Frigate uses a lightweight **YOLOv9 plate detector**. Recognition uses **PaddleOCR-based** models. The docs viewed are for v0.18 and do not state which version introduced LPR. — [Frigate docs: LPR](https://docs.frigate.video/configuration/license_plate_recognition/)
- Hardware: at least 4 GB RAM and a CPU with AVX/AVX2. Runs on CPU, or on GPU for the detector. Models download once and then work offline. — [Frigate docs: LPR](https://docs.frigate.video/configuration/license_plate_recognition/)
- Camera advice: a plate legible to a human, a high-resolution detect stream, and a default plate `min_area` of 1000 px (about 32×32). For dedicated LPR cameras, a narrow zoomed view at 1920×1080 and 5 fps (10 fps for fast vehicles). — [Frigate docs: LPR](https://docs.frigate.video/configuration/license_plate_recognition/)
- Engineering features worth copying:
  - Detection threshold 0.7 and recognition threshold 0.9.
  - Minimum plate length and a **format regex**.
  - **Multi-frame refinement** that keeps the most confident read and keeps reading briefly after the vehicle stops.
  - **Known-plates list** with `match_distance` for fuzzy matching.
  - **Character replacement rules** (e.g., O→0).
  - Source: [Frigate docs: LPR](https://docs.frigate.video/configuration/license_plate_recognition/)
- Limitations: a vehicle must be detected first; LPR is per camera, not per zone; night performance depends on camera and lighting. The "small" model reads Latin and Chinese characters. The "large" model reads Latin only but handles multi-line plates. — [Frigate docs: LPR](https://docs.frigate.video/configuration/license_plate_recognition/)

**CodeProject.AI ALPR module (used with Blue Iris)**
- The installer downloads an English **PP-OCRv4** PaddleOCR model package. — [CodeProject forum](https://www.codeproject.com/Messages/5990574/Ubuntu-22-04-ALPR-GPU-TODO)
- Users report that PaddleOCR 3.0 changed the API and broke the ALPR module, which expects 2.x. They also report a "No predictions returned" plate-detection failure. — [CodeProject forum reply](https://static.codeproject.com/Messages/6016250/Re-ALPR-and-OCR-not-longer-working-or-downloading), [GitHub issue #19](https://github.com/codeproject/CodeProject.AI-ALPR/issues/19)

**Indian-focused GitHub / HF projects (stars not retrieved)**
- **Tkvmaster/ANPR-System**: YOLOv5 detector + PaddleOCR, with object tracking to keep the best OCR per plate. Trained on only 928 images, and the README warns it may not work in all situations. — [GitHub Tkvmaster/ANPR-System](https://github.com/Tkvmaster/ANPR-System)
- **radioactive11/ALPR-India** — [GitHub](https://github.com/radioactive11/alpr-india)
- **patrickn699/INPR**: a PyPI library for Indian plates. — [GitHub](https://github.com/patrickn699/INPR)
- **chandan5362**: YOLOv3 + Pytesseract. — [GitHub](https://github.com/chandan5362/Automatic-Number-plate-Detection---ANPR)
- **Awiros-ANPR-OCR** (Hugging Face): a PaddleOCR PP-OCRv5-based recogniser reported as fine-tuned on 558,767 samples covering single-row and dual-row Indian plates. This is a self-reported model card that I have not verified. — [Hugging Face model card](https://huggingface.co/surendran0m07/anpr-ocr)
- The Indian License Plate dataset paper (arXiv 2111.06054) links a semantic-segmentation detector + LPRNet OCR baseline. — [arXiv 2111.06054](https://arxiv.org/pdf/2111.06054)
- One academic paper reports that training on China's CCPD dataset alone was insufficient for satisfactory accuracy on Indian plates. — [arXiv 2211.13194](https://arxiv.org/pdf/2211.13194v2.pdf)

### Inferences
- **OpenALPR should only be cited as historical context.** It is US/EU-only, built on Tesseract 3 and old OpenCV, and AGPL. It is a poor base for an Indian project.
- **fast-alpr is the cleanest modern baseline** for a student team. It is MIT-licensed, ONNX/OpenVINO-ready, and its OCR is fine-tunable. Its "global" OCR has no declared India coverage, so fine-tuning it on Indian plates (including two-row plates) is a natural contribution.
- **Frigate's LPR design is a good reference architecture** for "industry-like" logic: multi-frame best-read selection, format regex, fuzzy known-plate matching and character-confusion rules. A student team could replicate and evaluate these ideas for Indian formats.
- Most Indian GitHub repos are simple, single-frame "YOLO + OCR" pipelines with small datasets and no evaluation protocol. That is the gap to rise above.

### Gaps
- Star counts and last-commit dates for the Indian repos were not retrieved, and neither were release dates for fast-alpr or OpenALPR. GitHub pages fetched without dates.
- I did not verify the Frigate version that first shipped LPR (believed to be 0.16, 2025, but not confirmed from a source here).
- No CPU latency numbers for fast-plate-ocr or open-image-models were found on the README pages.
- Not researched for lack of tool budget: the Home Assistant LPR integrations (e.g., Plate Recognizer / Frigate integrations), the Ultralytics ANPR tutorials, EasyOCR-based repos, and Plate Recognizer's open-source SDK pieces.

---

## Q2. Which commercial ANPR systems exist (global and Indian), and what do they claim?

### Takeaway
Commercial systems (Plate Recognizer, Rekor, Genetec AutoVu, Adaptive Recognition Carmen, Hikvision/Dahua ANPR cameras, and Indian vendors Vehant and Videonetics) publish almost **no independently verified accuracy figures**. India is acknowledged as a hard market because plates are non-standard. A competitor claims Indian ANPR accuracy "seldom exceeds 70%". India's government is now deploying ANPR + FASTag **Multi-Lane Free Flow (MLFF)** barrier-less tolling, which shows real national demand.

### Cited Findings

**Plate Recognizer (Snapshot / Stream)**
- Snapshot is priced by monthly lookups, at the same price for Cloud and the on-premise SDK:
  - Free: 2,500 lookups/month.
  - Small: US$50/month for 50K lookups.
  - Medium: US$150/month for 250K lookups.
  - Large: US$250/month for 500K lookups.
  - Make/Model/Colour (MMC) adds 50%.
  - Source: [Plate Recognizer pricing](https://platerecognizer.com/pricing/)
- Stream costs US$35 per camera per month, or US$45 with MMC. The free trial covers 3 cameras for 1 month. — [Plate Recognizer pricing](https://platerecognizer.com/pricing/)
- The free trial is "for evaluation only". The page says PoC, beta and demo projects count as production and need a paid plan. This matters if a student team wants to use it as a baseline in a public demo. — [Plate Recognizer pricing](https://platerecognizer.com/pricing/)
- [VENDOR CLAIM] Trained in "over 90 countries"; "Highly Accurate & Fast"; works on blurry, night, glare and sideways images. No numbers are given. — [Plate Recognizer pricing](https://platerecognizer.com/pricing/)
- [COMPETITOR CLAIM] From its internal analysis, Plate Recognizer says ANPR accuracy rates in India "seldom exceed 70%" and that India has "over 50 different types of number plates". — [Plate Recognizer India article](https://platerecognizer.com/?p=248)

**Rekor (formerly OpenALPR commercial)**
- Owns OpenALPR since 2019. Its products include Rekor Scout and CarCheck (plate + make/model/colour/orientation API). — [Traffic Technology Today](https://www.traffictechnologytoday.com/news/acquisitions-mergers/waycare-acquired-by-alpr-and-traffic-ai-company-rekor-systems-for-us61m.html), [openalpr.com](https://www.openalpr.com/)
- I found no published accuracy figures.

**Genetec AutoVu, Adaptive Recognition Carmen**
- [VENDOR CLAIM] Adaptive Recognition says Carmen achieves "95–100%" recognition accuracy across plate types and lighting, and claims more than 100,000 installations. Its catalogue lists India among countries served. — [Adaptive Recognition blog](https://adaptiverecognition.com/blog/traffic-transportation/carmen-anpr-software-engine/), [AR catalogue](https://adaptiverecognition.com/static/downloadable_materials/product_catalogue/Adaptive_Recognition_Product_Catalog.pdf)
- IPVM's directory lists 61 LPR/ANPR providers. It notes that accuracy depends on camera, conditions and tolerance for false or missed reads, and that some vendors optimise for cost over accuracy. — [IPVM LPR provider directory](https://ipvm.com/reports/4935)
- I found no accuracy figures for Genetec AutoVu.

**Hikvision ANPR cameras (camera-embedded ANPR)**
- Hikvision sells dedicated ANPR cameras, for example the iDS-TCM403 and the DS-TCG204-E1 for parking/access control. — [Hikvision ANPR products](https://www.hikvision.com/au-en/products/IP-Products/Network-Cameras/anpr), [Hikvision DS-TCG204-E1](https://www.hikvision.com/vn/products/parking-management/vehicle-access-control-management/anpr-cameras/DS-TCG204-E1)
- Approximate Indian listings (IndiaMART, quote-based):
  - Hikvision ANPR camera: about ₹42,900.
  - iDS-TCM403-A: about ₹65,000.
  - iDS-TCM203-A (2 MP): about ₹55,700.
  - Another vendor's ANPR camera: about ₹92,610 + 18% GST.
  - Sources: [IndiaMART ANPR camera](https://m.indiamart.com/proddetail/anpr-automatic-number-plate-recognizer-camera-20915103897.html), [IndiaMART category](https://m.indiamart.com/impcat/number-plate-reader-camera.html), [KT India ANPR](https://ktindia.net/category/anpr)

**Indian vendors**
- **Vehant (VehiScan / TrafficMon):** [VENDOR CLAIM] "adaptive computer vision models that maintain high accuracy across all lighting conditions, weather variations, and plate formats found on Indian roads". Vehant offers a CPU-based ANPR variant. — [Vehant VehiScan](https://www.vehant.com/vehiscan/), [Vehant CPU-based ANPR](https://www.vehant.com/products-solutions/traffic-management-solutions/automated-number-plate-recognition-system/cpu-based-anpr-automatic-number-plate-recognition-system)
- [VENDOR CLAIM] Vehant says it is deployed in 50 Smart Cities and handles close to 1 billion transactions per year. — [Vehant blog](https://www.vehant.com/blog/harnessing-ai-for-traffic-regulation/)
- **Videonetics:** offers ANPR, Red Light Violation Detection (RLVD) and automated e-challan generation, and partners with VIVOTEK. No accuracy numbers are published. — [VIVOTEK–Videonetics partnership](https://www.vivotek.com/news-center/news-room/partners-videonetics)
- **Calsoft on NVIDIA (toll plazas):** reported about 95% plate-reading accuracy in one deployment. This is a single-deployment report, not a benchmark. — [NVIDIA blog](https://blogs.nvidia.com/blog/calsoft-metropolis-tollbooths)
- **IIIT Hyderabad "Vahan Eye":** an AI-on-trucks approach to sand-mining enforcement, an example of an Indian research deployment. — [IIIT Hyderabad blog](https://blogs.iiit.ac.in/vahan-eye/)

**India government: ANPR + FASTag Multi-Lane Free Flow (MLFF)**
- NHAI signed an agreement (Aug 2025, with IHMCL and ICICI Bank) for India's first MLFF tolling at the **Choryasi Fee Plaza, NH-48, Gujarat**. MLFF reads FASTag via RFID readers and the vehicle registration number via **ANPR cameras**. — [NHAI press release (PDF)](https://nhai.gov.in/nhai/sites/default/files/2025-09/NHAIPressRelease-NHAI-Gujarat.pdf), [Elets eGov](https://egov.eletsonline.com/2025/08/nhai-signs-agreement-to-launch-indias-first-barrier-free-mlff-tolling-system-in-gujarat/)
- Launch coverage is dated around May 2026, with Nitin Gadkari inaugurating it as a pilot. — [News On AIR](https://newsonair.gov.in/nhai-launches-mlff-barrier-less-tolling-at-chorayasi-plaza-on-nh-48-gujrat/), [Autocar India](https://www.autocarindia.com/car-news/india-gets-its-first-barrier-free-tolling-system-in-gujarat-439614), [Tribune India](https://www.tribuneindia.com/news/business/no-congestion-no-waiting-india-launches-first-barrier-less-tolling-system-on-nh-48-in-gujarat/)
- Reported plans (not outcomes):
  - MLFF at about 25 plazas this financial year.
  - Bids invited for 104 more plazas.
  - The minister stated a target of barrier-free tolling by December.
  - Sources: [Deccan Herald](https://www.deccanherald.com/india/barrier-free-tolling-on-national-highways-by-december-says-minister-nitin-gadkari-3979777), [Angel One news](https://www.angelone.in/news/economy/nhai-launches-india-s-first-barrier-less-tolling-system-on-nh-48-using-mlff-technology)
- One report says 6 plazas processed 1.1 crore vehicles in the first 3 months. — [Autocar Pro](https://www.autocarpro.in/news/barrier-free-tolling-gathers-pace-6-plazas-process-11-cr-vehicles-in-first-3-months-134152)
- There is also a reported Delhi-NCR barrier-less plaza launch, and earlier ANPR-based tolling pilots on the Delhi–Meerut Expressway. — [Devdiscourse](https://www.devdiscourse.com/article/law-order/3904523-india-unveils-first-barrier-less-toll-plaza-in-delhi-ncr-as-nitin-gadkari-launches-high-tech-mlff-highway-system)

### Comparison table (for the report writer)

| System | Type | Detection | OCR | India support | Licence / cost | Reported performance | Key limitations |
|---|---|---|---|---|---|---|---|
| OpenALPR (OSS) | Library | Classical CV (not confirmed from source) | Tesseract 3.0.4 | No (us/eu only) | AGPL-3.0 | None published | Legacy deps; effectively unmaintained |
| fast-alpr | Python lib | YOLOv9-tiny (open-image-models), ONNX | fast-plate-ocr CCT | Not declared | MIT, free | OCR 0.3–0.7 ms on RTX 3090 (README) | Global model untested on Indian plates; no accuracy published |
| Frigate LPR | NVR feature | YOLOv9 plate detector | PaddleOCR-based | Latin-script; regex filter | Free (open source) | None published | Needs a decent camera; per-camera only |
| CodeProject.AI ALPR | NVR plugin | PaddleOCR-based | PP-OCRv4 | Generic | Free | None | PaddleOCR 2.x/3.x breakage |
| Plate Recognizer | Cloud/SDK | Proprietary DL | Proprietary | "90+ countries" [VENDOR] | Free 2.5K/mo eval; from US$50/mo | No numbers | Free tier not for demos/PoC |
| Rekor Scout / CarCheck | Cloud/on-prem | Proprietary | Proprietary | Unclear | Commercial | None found | — |
| Carmen (Adaptive Recognition) | SDK/cameras | Proprietary | Proprietary | India listed | Commercial | 95–100% [VENDOR] | No methodology |
| Hikvision ANPR cams | Edge camera | On-camera | On-camera | Sold in India | ≈₹43k–65k per camera (marketplace) | — | Closed; vendor lock-in |
| Vehant / Videonetics | Indian turnkey | Proprietary | Proprietary | Yes (Indian roads) | Commercial (tender) | "High accuracy" [VENDOR] | No published metrics |

### Inferences
- Commercial accuracy claims cannot be compared because no common Indian benchmark exists. A **transparent, reproducible Indian evaluation** (an open test set plus per-condition metrics) would be a real academic contribution.
- Using Plate Recognizer's free tier as a **comparison baseline in a private evaluation** seems compatible with "evaluation only", but a public demo may not be. The team should check the ToS.
- MLFF/FASTag deployments give a strong, citable motivation: ANPR is becoming national tolling infrastructure in India, where misreads mean wrong toll charges or e-challans.

### Gaps
- Not found: an official PIB press release for the MLFF launch (only NHAI's PDF and news coverage), and no independent accuracy figures for AutoVu, Rekor, Vehant, Videonetics, Dahua or Sighthound.
- Not covered for lack of time: Bosch India, Tecsidel, Sighthound and Dahua specifics.
- IPVM's tested-camera results are paywalled.

---

## Q3. What separates a basic academic ANPR from an industry-grade system, and what could a student team build differently?

### Takeaway
Industry systems are defined less by the detector/OCR model and more by **capture engineering** (IR illumination, fast/global shutter, angle and pixels-per-character), **temporal logic** (tracking, multi-frame voting, triggers), **domain rules** (regional format validation, confusion-character correction), and **operations** (edge processing, APIs, audit, uptime). Students can credibly reproduce and evaluate the temporal and rule layers for Indian plates.

### Cited Findings
- Frigate's production-grade logic includes:
  - Detection and recognition confidence thresholds (0.7 / 0.9).
  - A format regex.
  - Minimum plate length.
  - Multi-frame best-read retention.
  - Fuzzy known-plate matching (`match_distance`).
  - Character replacement rules.
  - Source: [Frigate docs: LPR](https://docs.frigate.video/configuration/license_plate_recognition/)
- Commercial systems add make/model/colour/orientation (Plate Recognizer MMC; Rekor CarCheck), region recognition, gate control and dashboards (ParkPow). — [Plate Recognizer pricing](https://platerecognizer.com/pricing/), [openalpr.com](https://www.openalpr.com/)
- Tkvmaster's Indian repo already uses tracking to keep the best OCR per plate, which shows that multi-frame logic is becoming baseline. — [GitHub Tkvmaster/ANPR-System](https://github.com/Tkvmaster/ANPR-System)
- Indian plates are heterogeneous ("over 50 different types" [COMPETITOR CLAIM]), and models trained on foreign datasets (CCPD) transfer poorly. — [Plate Recognizer India](https://platerecognizer.com/?p=248), [arXiv 2211.13194](https://arxiv.org/pdf/2211.13194v2.pdf)
- Industry deployments use one camera per lane and dedicated ANPR cameras with a narrow field of view. — [OpenText/Micro Focus IDOL ANPR requirements](https://www.microfocus.com/documentation/idol/IDOL_23_3/MediaServer_23.3_Documentation/Help/Content/Operations/Analyze/Vehicles_ANPR_Requirements.htm), [Frigate docs](https://docs.frigate.video/configuration/license_plate_recognition/)

### Inferences (recommendations, not established facts)
Differentiators a 5-member student team could realistically build:
1. **India-specific OCR fine-tuning**, e.g., fast-plate-ocr CCT or PaddleOCR PP-OCRv5, on Indian single-row and **two-row** plates. Report results against a "global" off-the-shelf baseline.
2. **Indian format validation and correction layer.** Use a regex/grammar for state code + RTO number + series + number, plus BH-series plates. Add position-aware confusion correction (0/O, 1/I, 8/B, 5/S, 2/Z) and measure its accuracy gain. This is an ablation study.
3. **Multi-frame temporal fusion.** Track each vehicle (e.g., ByteTrack), then combine per-character confidences across frames. Compare against single-frame reads.
4. **Condition-stratified evaluation** on an Indian test set: day/night, HSRP vs non-standard/hand-painted, two-wheeler two-row plates, motion blur. Report precision/recall and end-to-end exact-match plate accuracy per stratum. No vendor publishes this.
5. **CPU-edge efficiency study** comparing PyTorch, ONNX, OpenVINO and INT8 on a student laptop and/or Raspberry Pi, with latency/accuracy trade-off curves.
6. Optional: vehicle type/colour classification, a watch-list alert, and an audit log in the dashboard.

### Gaps
- No academic source was found that formally defines "industry-grade ANPR" criteria such as uptime SLAs or audit requirements. The list above is synthesised from vendor feature sets.

---

## Q4. What camera hardware and installation does ANPR need (webcam vs CCTV/IP vs dedicated ANPR camera)?

### Takeaway
Reliability depends mostly on **pixels on the plate, shutter speed and angle**:
- At least 15–20 px per character height, or 60 px/ft (about 196 px/m) across the scene, according to integrator guidance.
- Shutter at 1/500–1/1000 s for moving vehicles.
- A near-perpendicular view (roughly ≤20–30° off-axis).
- IR illumination for night.

USB webcams suit a lab or gate demo only. Live roads need IP/CCTV or dedicated ANPR cameras with manual shutter control and IR, delivered over RTSP H.264/H.265.

### Cited Findings
- Character size:
  - About 15 px horizontal and 20 px vertical per character. — [Eagle Eye AN033 (PDF)](https://www.een.com/wp-content/uploads/2022/06/EE-AN033-Camera-Installation-Considerations-for-LPR_ANPR-20240618.pdf)
  - Character height at least 10 px, preferably 20 px or more. — [AxxonSoft docs](https://docs.axxonsoft.com/confluence/x/OBErD)
  - Plan for at least 60 pixels per foot (196 px/m), where pixel density = horizontal resolution ÷ scene width at the aim point. — [Arecont Vision FAE tips](https://support.arecontvision.com/hc/en-us/articles/360033634674)
- Plate area: Frigate's default minimum plate area is 1000 px (about 32×32). — [Frigate docs](https://docs.frigate.video/configuration/license_plate_recognition/)
- Shutter:
  - Start at 1/500 s and increase to 1/1000 s if blur appears. — [Eagle Eye AN033](https://www.een.com/wp-content/uploads/2022/06/EE-AN033-Camera-Installation-Considerations-for-LPR_ANPR-20240618.pdf)
  - Limit maximum shutter time to avoid motion blur. — [Axis license plate capture white paper](https://www.axis.com/dam/public/f4/76/27/license-plate-capture-en-US-335780.pdf)
  - Use global shutter for high-speed roads. — [AxxonSoft docs](https://docs.axxonsoft.com/confluence/x/OBErD)
- Angle:
  - The angle between the plate's lower edge and the horizon should be 0–20°. — [AxxonSoft docs](https://docs.axxonsoft.com/confluence/x/OBErD)
  - Maximum vertical tilt depends on speed: 30° at 25 mph, 25° at 45 mph, 15° at 75 mph. — [Digital Watchdog best practices](https://support.digital-watchdog.com/hc/en-us/articles/43283968257940-DW-MEGApix-Best-Practices-and-Setup-Recommendations-for-ANPR-MMCR)
  - Keep the view as perpendicular as possible. — [Verkada blog](https://www.verkada.com/au/blog/lpr-anpr-camera/)
- Mounting height: guidance varies, from 0.6–2.4 m in one AxxonSoft page to ≥3 m in another, where the higher figure relates to determining driving direction. Sources disagree. — [AxxonSoft docs](https://docs.axxonsoft.com/confluence/x/OBErD), [AxxonSoft additional](https://docs.axxonsoft.com/confluence/x/gYwUD)
- Use a separate camera per lane. — [OpenText IDOL ANPR requirements](https://www.microfocus.com/documentation/idol/IDOL_23_3/MediaServer_23.3_Documentation/Help/Content/Operations/Analyze/Vehicles_ANPR_Requirements.htm)
- Image-sensor selection matters for ANPR (global vs rolling shutter, NIR sensitivity). — [e-con Systems blog](https://e-consystems.com/blog/camera/applications/how-to-choose-the-right-image-sensor-for-automatic-number-plate-recognition-anpr)
- Plate Recognizer publishes a camera resolution guide (fetching it is recommended). — [Plate Recognizer LPR camera resolution guide](https://platerecognizer.com/lpr-camera-resolution-guide/)
- A dedicated LPR stream needs a narrow, zoomed view at 1920×1080 and 5–10 fps. — [Frigate docs](https://docs.frigate.video/configuration/license_plate_recognition/)

### Inferences
- A worked example of the pixel-density rule: with a 1920-px-wide camera and 196 px/m, the scene can be at most about 9.8 m wide. That is roughly one or two lanes, which explains why a single wide CCTV view of a junction usually fails at ANPR.
- **USB webcams** (typically 720p/1080p, rolling shutter, auto-exposure, often fixed or auto focus, no IR) work for static or slow vehicles at 1–3 m, such as a gate or a parked-car demo. They fail on moving vehicles at night because of motion blur. This is general engineering knowledge, not sourced here.
- **IP/CCTV bullet cameras** with a varifocal lens, IR, and manual shutter/exposure control via the web UI, streaming RTSP H.264/H.265, are the right "realistic" choice for a college gate deployment.

### Gaps
- No datasheet-level comparison of specific webcam models (e.g., Logitech C270/C920) was gathered.
- INR prices for generic 2–4 MP varifocal IP cameras (e.g., CP Plus or Hikvision non-ANPR) were not retrieved.
- India-specific installation standards (e.g., MoRTH/NHAI ANPR camera specifications in tender documents) were not found in this pass.

---

## Q5. What compute hardware options exist, with benchmarks (CPU laptop, GPU, Raspberry Pi, Hailo, Jetson, Coral, OpenVINO)?

### Takeaway
Ultralytics' official benchmarks show that a tiny YOLO detector runs at **about 10–17 ms per image on a modern Intel laptop CPU with OpenVINO** (2–3× faster than PyTorch). A **Raspberry Pi 5** manages about 55–145 ms (roughly 7–18 fps for detector inference alone). A **Jetson Orin Nano Super** reaches about 3–8 ms with TensorRT. A Pi 5 with the **AI HAT+ (Hailo-8, 26 TOPS, US$110)** lands in between. All figures are model inference only, at 640 px, excluding pre/post-processing and OCR.

### Cited Findings

**Intel CPU + OpenVINO (Ultralytics, YOLO26n, COCO128, inference only, ms/image)**

| CPU | PyTorch | OpenVINO FP32 | OpenVINO INT8 |
|---|---|---|---|
| Core Ultra 7 155H | 33.19 | 13.43 | 11.40 |
| Core Ultra 7 258V | 27.33 | 16.84 | 8.62 |
| Core Ultra X7 358H | 29.28 | 14.35 | 9.99 |

- Implied speedup: about 1.6–2.5× (FP32) and about 2.9–3.2× (INT8) over PyTorch. The software versions used were not recorded. — [Ultralytics OpenVINO integration](https://docs.ultralytics.com/integrations/openvino/)

**Raspberry Pi 5 (Ultralytics, YOLO26, imgsz 640, inference only)**

| Model | PyTorch | ONNX | OpenVINO | NCNN FP16 | LiteRT INT8 |
|---|---|---|---|---|---|
| YOLO26n | 357.8 ms | 123.2 ms | 93.3 ms | 65.0 ms | 55.7 ms |
| YOLO26s | 1042 ms | 341.8 ms | 266.4 ms | 163.4 ms | 128.0 ms |

- YOLO26n mAP50-95 is 0.4805, falling to 0.4615 at INT8. Source: [Ultralytics Raspberry Pi guide](https://docs.ultralytics.com/guides/raspberry-pi/)
- ONNX comparison on Pi 5: YOLO11n 147.2 ms vs YOLO26n 128.4 ms. — [Ultralytics Raspberry Pi guide](https://docs.ultralytics.com/guides/raspberry-pi/)
- Recommendation on Pi 5: ExecuTorch FP16 (about 2× faster than FP32), with NCNN similar. On Pi 4, start with NCNN FP32. The guide gives **no Pi 4 numbers** and no Hailo coverage. — [Ultralytics Raspberry Pi guide](https://docs.ultralytics.com/guides/raspberry-pi/)

**Raspberry Pi AI HAT+ (Hailo)**
- 26 TOPS Hailo-8 version at US$110 and 13 TOPS Hailo-8L at US$70 (official launch pricing). Retail examples: SparkFun about US$132. — [Raspberry Pi AI HAT+ product page](https://www.raspberrypi.com/products/ai-hat/), [Neowin](https://www.neowin.net/news/the-new-raspberry-pi-ai-hat-delivers-26-tops-of-performance-for-110/), [Tom's Hardware](https://tomshardware.com/raspberry-pi/raspberry-pi-release-higher-performance-ai-hat-13-and-26-tops-variants), [SparkFun](https://www.sparkfun.com/raspberry-pi-ai-hat-26-tops.html)
- Reported FPS varies with the test setup, and the sources conflict:
  - About 80 fps on YOLOv8s with the 26 TOPS HAT. Some higher figures use batch = 8. — [raspberry.tips](https://raspberry.tips/?p=9409)
  - An independent Sixfab benchmark measured YOLOv8l at 20 fps (NPU-only async) and about 10 fps end-to-end, so full-pipeline throughput is much lower than NPU-only. — [Sixfab benchmark](https://sixfab.com/blog/raspberry-pi-5-ai-hat-benchmark-deepx-vs-hailo/)

**NVIDIA Jetson Orin Nano Super (Ultralytics, YOLO26, imgsz 640, inference only, ms/image)**

| Model | PyTorch | ONNX | TRT FP32 | TRT FP16 | TRT INT8 |
|---|---|---|---|---|---|
| YOLO26n | 15.60 | 15.76 | 7.53 | 4.57 | 3.80 |
| YOLO26s | 22.83 | 26.29 | 13.60 | 7.17 | 5.25 |

- Source: [Ultralytics Jetson guide](https://docs.ultralytics.com/guides/nvidia-jetson/)
- With JetPack 7.2 in MAXN_SUPER mode, YOLO26n runs at 3.80 ms with TensorRT FP16. — [Ultralytics Jetson guide](https://docs.ultralytics.com/guides/nvidia-jetson/)
- 67 TOPS kit at a US$249 list price (since Dec 2024). — [JetsonHacks](https://jetsonhacks.com/2024/12/17/jetson-orin-nano-super-developer-kit/amp/), [DFRobot](https://www.dfrobot.com/product-2900.html)

**GPU laptops/desktops (RTX)**
- fast-plate-ocr runs at about 0.3–0.7 ms per plate on an RTX 3090 (TensorRT/CUDA). — [GitHub fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr)

**Approximate INR prices (marketplace/retailer listings, Dec 2026; volatile)**

| Item | Approx. INR | Source |
|---|---|---|
| Raspberry Pi 5 8GB (board only) | ≈ ₹8,250 (incl. GST, Robu); ₹8,525 (Robocraze); IndiaMART ₹6,800–8,200 | [Robu](https://st.robu.in/?p=1749034), [Robocraze](https://robocraze.com/products/raspberry-pi-5-8gb), [IndiaMART](https://m.indiamart.com/proddetail/raspberry-pi-5-model-with-8gb-ram-2853408491955.html) |
| Jetson Orin Nano Super Dev Kit | ≈ ₹30,000–33,000 (IndiaMART, likely pre-GST) up to ₹54,999 incl. GST (Variety Infotech); often out of stock | [IndiaMART](https://m.indiamart.com/proddetail/nvidia-jetson-orin-nano-super-ipc-2200-on-computers-2855704346562.html), [Variety Infotech](https://varietyinfotech.com/product/nvidia-jetson-orin-nano-super-developer-kit/), [Robu](https://robu.in/product/nvidia-jetson-orin-nano-super-developer-kit) |
| Raspberry Pi AI HAT+ 26 TOPS | US$110 list (INR price not retrieved) | [Raspberry Pi](https://www.raspberrypi.com/products/ai-hat/) |
| Hikvision dedicated ANPR camera | ≈ ₹42,900–65,000 per unit (quote-based) | [IndiaMART](https://m.indiamart.com/impcat/number-plate-reader-camera.html) |

### Inferences
- With OpenVINO, a **mid-range Intel laptop CPU is roughly 5–7× faster than a Raspberry Pi 5** for the same tiny detector. Core Ultra numbers may be optimistic for older 11th/12th-gen i5 or Ryzen 5 CPUs. Expect perhaps 20–50 ms with ONNX/OpenVINO; this is an inference, not measured.
- A plate detector at 384 px (fast-alpr's default) costs about (384/640)² ≈ 36% of the 640-px compute, so CPU latency should be correspondingly lower. This is an estimate.
- **Jetson Orin Nano Super is the best "edge" option** if the budget allows (about ₹30–55k). **Pi 5 + AI HAT+** is a cheaper edge demo but requires Hailo model compilation. **A plain Pi 5** is only suitable for low-fps or triggered operation.
- No Google Coral benchmark was gathered. Coral (Edge TPU, INT8 TFLite only) is generally considered dated next to Hailo and Jetson, but that is not sourced here.

### Gaps
- No Ultralytics numbers for Intel i5 (12th/13th gen) or AMD Ryzen 5 laptop CPUs, or for RTX 3050/3060 laptop GPUs.
- No Google Coral benchmarks retrieved, and no Pi 4 numbers.
- No INR price for the AI HAT+, RTX laptops or webcams.
- No end-to-end (detector + OCR + tracking + DB) benchmark from any source.

---

## Q6. Is real-time ANPR feasible on a CPU-only laptop, and with live CCTV (RTSP)?

### Takeaway
**Yes, for one camera, with engineering.** Use a tiny detector exported to ONNX/OpenVINO (about 10–30 ms per frame on a modern CPU), run OCR only on plate crops and only a few times per tracked vehicle, process 5–10 fps rather than 25–30, and read RTSP through a "latest-frame" reader thread. Naïve PyTorch + EasyOCR-on-every-frame pipelines will feel laggy. Multi-camera live CCTV on a CPU laptop is not realistic; it needs a GPU or edge accelerator.

### Cited Findings
- Exporting YOLO to OpenVINO on Intel CPUs gives about 1.6–2.5× (FP32) and about 2.9–3.2× (INT8) speedups over PyTorch. — [Ultralytics OpenVINO](https://docs.ultralytics.com/integrations/openvino/)
- On Pi 5, PyTorch → ONNX alone is about 2.9× faster (357.8 → 123.2 ms). — [Ultralytics Raspberry Pi guide](https://docs.ultralytics.com/guides/raspberry-pi/)
- fast-alpr supports OpenVINO and CPU ONNX Runtime backends out of the box. — [GitHub fast-alpr](https://github.com/ankandrew/fast-alpr)
- For dedicated LPR, Frigate needs only 5 fps (10 fps for fast vehicles), and it runs LPR on CPU with at least 4 GB RAM and AVX2. — [Frigate docs](https://docs.frigate.video/configuration/license_plate_recognition/)
- Multi-frame tracking lets the system keep the most confident read (Frigate) or the best OCR per plate (Tkvmaster). — [Frigate docs](https://docs.frigate.video/configuration/license_plate_recognition/), [Tkvmaster/ANPR-System](https://github.com/Tkvmaster/ANPR-System)

**RTSP and latency**
- `CAP_PROP_BUFFERSIZE` is unreliable for RTSP. Users report that setting it to 1 changes nothing, or that `set()` returns false. Reportedly only some backends (V4L, aravis, DC1394) honour it. — [OpenCV forum: delay because of buffer](https://forum.opencv.org/t/delay-in-videocapture-because-of-buffer/2755), [OpenCV forum: old frame after long periods](https://forum.opencv.org/t/videocapture-get-returns-old-frame-after-long-periods-of-time-using-3-cameras/4896)
- The standard fix is a background thread that keeps calling `grab()` and holds only the newest frame. An alternative is a GStreamer pipeline with `appsink drop=true sync=false` and `rtspsrc latency=0`. — [OpenCV forum](https://forum.opencv.org/t/delay-in-videocapture-because-of-buffer/2755), [qengineering/multithread-camera-opencv](https://github.com/qengineering/multithread-camera-opencv), [qengineering/rtsp-with-opencv](https://github.com/qengineering/rtsp-with-opencv), [NVIDIA forum](https://forums.developer.nvidia.com/t/delay-with-gstreamer-in-opencv-3-4-2/67784)
- The TrueFrame PyPI package implements the background buffer-flushing thread. — [PyPI trueframe](https://pypi.org/project/trueframe/)

### Inferences (recommended CPU strategy; engineering judgement)
1. **Detector**: a tiny model (YOLO nano or YOLOv9-tiny) at 384–640 px, exported to ONNX or OpenVINO (INT8 if accuracy holds).
2. **Two-stage vs direct plate detection**: detecting plates directly saves one model pass compared with vehicle → plate. Keep vehicle detection only if vehicle type or tracking is needed.
3. **ROI cropping**: process only the gate/lane region of the frame.
4. **Motion or virtual-line triggering**: run the detector only when frame differencing shows motion.
5. **Frame skipping**: process every 3rd–5th frame (about 5–10 fps effective).
6. **Tracking** (ByteTrack/SORT, cheap on CPU): run OCR on the best 3–5 crops per track, then fuse.
7. **Async pipeline**: separate threads or processes for capture, detection, and OCR + DB writes, connected by queues. Use the latest-frame RTSP reader.
8. **Use the camera's sub-stream** at lower resolution for motion detection, and the main stream only for plate crops (Frigate uses a similar detect-stream concept).
9. **Estimated feasible throughput**: 1 camera at 5–10 fps processed on an i5/Ryzen 5 laptop. This is an estimate to be validated by the team's own benchmark, which itself becomes a report deliverable.

### Gaps
- No published end-to-end CPU-laptop ANPR fps figure from a reliable source was found. The team should measure and report its own.
- RTSP latency figures in milliseconds for typical Indian CCTV brands (CP Plus, Hikvision, Dahua) were not found.
- No sourced comparison of H.264 vs H.265 decode cost on CPU. H.265 decode is heavier, but this was not verified here.

---

## Q7. Recommended minimum and recommended hardware specs (synthesis)

### Takeaway
A CPU laptop is enough for development, image-mode evaluation and a single-camera live demo. A GPU (any RTX, or Colab/Kaggle) is strongly recommended for **training and fine-tuning**. An edge device (Jetson Orin Nano Super, or Pi 5 + AI HAT+) is optional and makes a good "deployment" extension.

### Cited Findings
- Frigate's floor for CPU LPR is at least 4 GB RAM and AVX/AVX2. — [Frigate docs](https://docs.frigate.video/configuration/license_plate_recognition/)
- Benchmarks supporting the tiers below are in Q5. — [Ultralytics OpenVINO](https://docs.ultralytics.com/integrations/openvino/), [Ultralytics Pi](https://docs.ultralytics.com/guides/raspberry-pi/), [Ultralytics Jetson](https://docs.ultralytics.com/guides/nvidia-jetson/)

### Inferences (recommendation table; my synthesis, not sourced specs)

| Tier | Compute | Camera | Use |
|---|---|---|---|
| Minimum | Laptop with an Intel i5 (10th gen+) or Ryzen 5, 8 GB RAM (16 GB preferred), AVX2, SSD; ONNX/OpenVINO | 1080p USB webcam (lab), or phone via IP-Webcam app as RTSP/HTTP source | Development, image/video-file testing, slow-vehicle gate demo |
| Recommended | Above, plus an RTX 3050/3060 (6–12 GB VRAM) desktop/laptop, or free Colab/Kaggle GPUs for training | 2–4 MP IP bullet camera with varifocal lens, IR, manual shutter (≥1/500 s), RTSP H.264, mounted ≤30° off-axis, 15–20+ px character height | Training, live single-camera demo at the college gate |
| Edge extension | Jetson Orin Nano Super (≈₹30–55k) or Pi 5 8GB + AI HAT+ 26 TOPS (≈₹8.3k + ~US$110) | Same IP camera | "Deployable edge node" chapter: latency/power comparison |
| Industry reference | Dedicated ANPR camera (≈₹43–65k, Hikvision) + server/NVR | — | Context only; out of student budget |

### Gaps
- No verified INR prices for RTX 3050/3060 laptops, generic IP cameras or USB webcams.
- No sourced power-consumption comparison across devices.
