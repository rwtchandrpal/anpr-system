<div align="right">Chapter 2</div>

---

<div align="center">

# REVIEW OF LITERATURE

</div>

## 2.1 Literature Review

ANPR has been studied for more than two decades, and surveys of the field describe a clear move from hand-crafted image processing towards deep learning [18], [19]. This section summarises the principles from the literature and from engineering practice that shaped the design of the proposed system.

### 2.1.1 One-stage deep detectors for plate localisation

Classical plate localisation relied on edge density, morphology and connected components. These methods work on clean, frontal images but fail with clutter, shadows and varied plate designs, and surveys report that many classical methods "operate mostly in daylight" [18]. Modern systems use one-stage convolutional detectors of the YOLO family. Laroca et al. built a real-time ALPR system from YOLO stages and reported 93.53% recognition at 47 frames per second on the SSIG dataset, while commercial systems scored below 70% on their new UFPR-ALPR dataset [2]. A later layout-independent version reached 96.9% average end-to-end accuracy across eight datasets from five regions [3]. For South Asian traffic, YOLO variants reached a plate detection mAP@0.5 of 98.5% [27], and a YOLOv5-based Indian system achieved 87.2% mAP with a 14 MB model and about 85 ms end-to-end latency [16]. Silva and Jung showed that detecting and **rectifying** distorted plates before OCR helps on oblique views [1]. Recent detectors such as YOLOv9 [26] keep the one-stage design while reducing model size, which makes CPU-only inference practical. The proposed system therefore uses a small YOLOv9-based plate detector exported to the ONNX format.

### 2.1.2 Segmentation-free character recognition

Older OCR pipelines segmented each character before classifying it, so a single segmentation error spoiled the plate. Shi et al. introduced the Convolutional Recurrent Neural Network (CRNN), which reads a whole text line with a CNN, a recurrent layer and Connectionist Temporal Classification (CTC), without segmentation [6]. LPRNet removed the recurrent layer to reach real-time speed on a CPU [5]. Compact transformer models now offer similar accuracy with few parameters [50]. Plates written on two rows, common on Indian commercial vehicles and two-wheelers, break single-line recognisers; they need either multi-line networks [7], a layout classifier [3] or training on whole two-row crops. The proposed system follows the segmentation-free approach with a compact transformer-based plate OCR model (fast-plate-ocr, CCT-XS) [36] that predicts a fixed number of character slots for the whole plate image.

### 2.1.3 Indian plates and format grammar

Indian plates have a legal format but varied appearance. The registration mark consists of a two-letter state or union-territory code, the code of the registering authority (RTO), an optional series of letters and a number of up to four digits [22]. The Central Motor Vehicles Rules prescribe English letters and Arabic numerals, colour schemes and minimum character sizes, and allow one-row and two-row layouts [23]. Since 2021, the Bharat (BH) series uses a different order: year, `BH`, four digits and one or two letters [24]. Tanwar et al. found that models trained on foreign data "do not perform well" on Indian plates [14], and Nadiminti et al. found that the network trained on the Chinese CCPD dataset [4] could not be reused directly on Indian images [15]. Studies using Tesseract on Indian plates note that state-wise differences in font, size and spacing hurt off-the-shelf OCR [17]. A format grammar is therefore useful in two ways: it rejects reads that cannot be valid plates, and it can correct look-alike characters (such as `O` and `0`, or `B` and `8`) according to whether a position must hold a letter or a digit. Recent work shows that recognisers which model plate syntax outperform recent segmentation-free methods that do not [51]. The proposed system implements the grammar as explicit rules with a state-code table, keeps the raw read, and records every correction.

### 2.1.4 Evaluation rigour and data leakage

Very high published accuracies are often within-dataset results. Laroca et al. showed significant accuracy drops when OCR models are tested on datasets they were not trained on [8], that each dataset carries a "signature" a classifier can recognise with more than 95% accuracy [9], and that near-duplicate images shared between training and test sets inflate results and even change the ranking of models [10]. These findings directly affect this project: the public Indian dataset used for detector training (NPDS [47]) was found to contain augmented copies of the same photos in both its training and test splits. The proposed system therefore splits data **by plate**, so no vehicle appears in both training and test data, and evaluates on a locked test set of the team's own gate images captured on separate days, which is never used for training or tuning.

### 2.1.5 Multi-frame fusion and tracking for video

A single frame of a moving vehicle may be blurred or partly hidden, but a video shows the same plate many times. Using this temporal redundancy improves recognition: Laroca et al. combined reads across frames [2], fusing several OCR outputs improves accuracy [11], and on very low-resolution plates fusing five frames raised recognition from 31.1% to 44.7% [12]. Multi-stage edge systems use a tracker to follow each vehicle across frames [13]. ByteTrack associates detections across frames in two rounds, first with confident detections and then with weaker ones, which keeps tracks alive through short occlusions [21]. The proposed worker uses a ByteTrack-style tracker, keeps the best few crops of each vehicle and combines their reads by character-position voting, producing one entry per vehicle.

### 2.1.6 Confidence gating and safe decisions

An access-control system makes two kinds of error. A wrong rejection only costs the guard a few seconds, while a wrong acceptance admits an unregistered vehicle. Recent systems therefore act only on confident reads and fall back to a slower path otherwise; for example, BLPR calls a large vision-language model only when the confidence of its fast recogniser is low [20]. The same principle, together with privacy-by-design requirements of the DPDP Act [25], leads to the central rule of this project: Allow only on an exact, confident, format-valid match with an active registered vehicle, send everything else to the guard as Check, never use fuzzy matches to allow, and keep all processing on the local network without external lookups.

## 2.2 Proposed System

The proposed **Gate Vehicle Entry System** brings these principles together in a working gate application. Its decisive capabilities are:

1. **Plate-based decision.** The plate itself is read and compared exactly with the registered vehicle list, so a moved or copied tag no longer works.
2. **Safe advice.** Allow is given only for an exact, confident, format-valid match with an active registered vehicle. Low confidence, invalid format, blocked, inactive or expired registrations and any internal error all give Check with a stated reason.
3. **Fast visitor entry.** On Check, the plate and time are pre-filled; the guard chooses a purpose from a pick-list and records the outcome (Allowed or Turned away) in at most three clicks.
4. **Misread handling.** The guard can correct a misread plate and the same decision rule runs again. A near-match to a registered plate is shown as a "Did you mean …?" suggestion, but never produces Allow.
5. **One entry per vehicle from live video.** The worker tracks each vehicle, votes across its best crops and posts exactly one entry; a duplicate window prevents repeat entries for the same passage.
6. **Searchable records and reports.** The administrator searches by exact, partial or misread plate, filters by date, type and outcome, views each entry with its plate crop and audit trail, and sees daily, hourly, visitor and purpose reports with CSV export.
7. **Responsible data handling.** Server-side role checks, an audit log, automatic deletion of plate images after a set period, HTTPS on the LAN, and no external services.
8. **Offline operation.** The whole system runs on one CPU laptop in the guard cabin with no internet connection.

Table 1 compares the existing workflow with the proposed system.

<div align="center"><b>Table 1: Comparative Analysis — Existing Workflow vs. Proposed System</b></div>

| Aspect | Existing manual workflow | Proposed system |
|---|---|---|
| Basis of decision | Windscreen tag seen by the guard | Plate read and matched exactly against the registered list |
| Moved or copied tag | Goes unnoticed | Plate does not match: Check |
| Registered vehicles | Pass with no record | Pass with an automatic saved entry |
| Visitor details | Number, time and destination handwritten | Plate and time automatic; guard adds purpose only |
| Misread or unreadable plate | Not applicable | Check with the plate image; guard corrects or types the plate |
| Record format | Paper register | PostgreSQL database with audit log |
| Search | Turning pages | Exact, partial and fuzzy (misread-tolerant) search with filters |
| Reports | None | Entries per day and per hour, registered vs. visitor, visitor purposes, CSV export |
| Blocked or expired vehicles | Depends on the guard's memory | Check with a highlighted reason |
| Data protection | Open register on a desk | Role-based access, audited image views, image retention limit |
| Final decision | Guard | Guard (the system only advises) |

### 2.2.1 Feasibility Study

**Technical feasibility.** All components use mature open-source technology. The plate detector and the OCR model are available with ONNX weights and run on a CPU through ONNX Runtime, so no GPU is needed at the gate. A benchmark on a team laptop with an Intel Core i5-10300H processor processed 24.8 to 36.9 frames per second (Chapter 5), well above the target of 5 frames per second. Fine-tuning can be done on free GPU notebooks (Kaggle or Google Colab). The team has the required skills in Python, web development and databases, and the modular design lets four members work in parallel.

**Economic feasibility.** The software stack is entirely free and open-source: Python, FastAPI, PostgreSQL, React, ONNX Runtime, Docker and Caddy. The project is published under the AGPL-3.0 licence, which is compatible with all chosen components. Development uses the team's own laptops. The only possible hardware cost is one IP camera for the gate; during development a USB webcam or a mobile phone is enough. No paid cloud service or licence is needed, and there are no recurring costs.

**Operational feasibility.** The guard's work becomes simpler: registered vehicles still pass without stopping, and a visitor entry needs only a purpose and one click. The guard screen is readable from about one metre and uses colour together with text and an icon, so it does not depend on colour vision. The guard always makes the final decision, so the change in procedure is small and the system can be stopped at any time without blocking the gate. Setup scripts start the whole system automatically when the laptop boots, and a one-page guide in simple language is provided for guards.

**Schedule feasibility.** The project was planned for four months (17 weeks) in two phases with a working single-photo version (MVP) at week 4 and a feature freeze at week 14. Each phase produces a complete, demonstrable system on its own, and stretch goals are optional, so a delay in one area (for example, data labelling for fine-tuning) does not stop delivery of the working application.
