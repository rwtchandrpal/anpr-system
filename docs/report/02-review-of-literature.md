<div align="right">Chapter 2</div>

---

<div align="center">

# REVIEW OF LITERATURE

</div>

## 2.1 Literature Review

ANPR has moved from hand-crafted image processing to deep learning over two decades [18], [19]. This section summarises the findings that shaped the proposed system.

### 2.1.1 One-stage deep detectors for plate localisation

Classical localisation by edges and morphology fails with clutter, shadows and varied plate designs, and many such methods "operate mostly in daylight" [18]. Modern systems use one-stage YOLO detectors. Laroca et al. reported 93.53% recognition at 47 frames per second on the SSIG dataset, while commercial systems scored below 70% on UFPR-ALPR [2]; a layout-independent version reached 96.9% across eight datasets [3]. For South Asian traffic, YOLO variants reached a detection mAP@0.5 of 98.5% [27], and a YOLOv5-based Indian system achieved 87.2% mAP with a 14 MB model [16]. Rectifying distorted plates before OCR helps on oblique views [1]. YOLOv9 [26] keeps this design with smaller models, making CPU-only inference practical, so the proposed system uses a small YOLOv9-based plate detector in ONNX format.

### 2.1.2 Segmentation-free character recognition

Older pipelines segmented each character, so one segmentation error spoiled the plate. CRNN reads a whole text line with a CNN, a recurrent layer and CTC, without segmentation [6]; LPRNet removed the recurrent layer for real-time CPU speed [5]; compact transformers offer similar accuracy with few parameters [31]. Two-row plates, common on Indian commercial vehicles and two-wheelers, need multi-line networks [7], a layout classifier [3] or training on whole two-row crops. The proposed system uses a compact transformer plate OCR model (fast-plate-ocr, CCT-XS) [29] that predicts a fixed number of character slots for the whole plate.

### 2.1.3 Indian plates and format grammar

An Indian registration mark consists of a two-letter state or union-territory code, the RTO code, an optional letter series and a number of up to four digits [22]; the Central Motor Vehicles Rules allow one-row and two-row layouts [23], and since 2021 the Bharat (BH) series uses the order year, `BH`, four digits and one or two letters [24]. Models trained on foreign data "do not perform well" on Indian plates [14], the network trained on the Chinese CCPD dataset [4] could not be reused directly [15], and state-wise font differences hurt off-the-shelf OCR [17]. A format grammar rejects reads that cannot be valid plates and can correct look-alike characters (such as `O` and `0`) by whether a position must hold a letter or a digit; recognisers that model plate syntax outperform those that do not [32]. The proposed system implements the grammar as explicit rules with a state-code table, keeps the raw read and records every correction.

### 2.1.4 Evaluation rigour and data leakage

Published accuracies are often within-dataset results. OCR accuracy drops significantly on unseen datasets [8], each dataset carries a "signature" a classifier can recognise with more than 95% accuracy [9], and near-duplicates shared between training and test sets inflate results [10]. The public Indian dataset used for detector training (NPDS [30]) was found to contain augmented copies of the same photos in both its training and test splits. The proposed system therefore splits data **by plate** and evaluates on a locked test set of the team's own gate images, never used for training or tuning.

### 2.1.5 Multi-frame fusion and tracking for video

A video shows the same plate many times. Combining reads across frames improves recognition [2], [11]; on very low-resolution plates, fusing five frames raised recognition from 31.1% to 44.7% [12]. Edge systems track each vehicle across frames [13], and ByteTrack keeps tracks alive through short occlusions by matching confident and then weaker detections [21]. The proposed worker uses a ByteTrack-style tracker and character-position voting over the best crops, producing one entry per vehicle.

### 2.1.6 Confidence gating and safe decisions

A wrong rejection costs the guard a few seconds; a wrong acceptance admits an unregistered vehicle. Recent systems act only on confident reads and fall back otherwise; BLPR, for example, calls a vision-language model only when its fast recogniser is unsure [20]. This principle and the privacy-by-design requirements of the DPDP Act [25] give the central rule of this project: Allow only on an exact, confident, format-valid match with an active registered vehicle, send everything else to the guard as Check, never allow on a fuzzy match, and keep all processing on the local network.

## 2.2 Proposed System

The proposed **Gate Vehicle Entry System** brings these principles together. Its main capabilities are:

1. **Plate-based decision.** The plate is compared exactly with the registered list, so a moved or copied tag no longer works.
2. **Safe advice.** Allow only for an exact, confident, format-valid match with an active vehicle; every other case, including internal errors, gives Check with a stated reason.
3. **Fast visitor entry and misread handling.** Plate and time are pre-filled, and the guard records a purpose and outcome in at most three clicks, or corrects a misread plate and the same rule runs again. A near-match is shown as "Did you mean …?" but never produces Allow.
4. **One entry per vehicle from live video**, using tracking, voting and a duplicate window.
5. **Searchable records and reports** by exact, partial or misread plate, with daily, hourly, visitor and purpose reports and CSV export.
6. **Responsible, offline operation.** Server-side role checks, an audit log, automatic deletion of plate images, HTTPS on the LAN, and no external services; the whole system runs on one CPU laptop.

Table 1 compares the existing workflow with the proposed system.

<div align="center"><b>Table 1: Comparative Analysis — Existing Workflow vs. Proposed System</b></div>

| Aspect | Existing manual workflow | Proposed system |
|---|---|---|
| Basis of decision | Windscreen tag seen by the guard | Plate read and matched exactly against the registered list |
| Moved or copied tag | Goes unnoticed | Plate does not match: Check |
| Registered vehicles | Pass with no record | Pass with an automatic saved entry |
| Visitor details | Number, time and destination handwritten | Plate and time automatic; guard adds purpose only |
| Record and search | Paper register; turning pages | Database with audit log; exact, partial and fuzzy search |
| Reports | None | Per day and hour, registered vs. visitor, purposes, CSV |
| Blocked or expired vehicles | Depends on the guard's memory | Check with a highlighted reason |
| Final decision | Guard | Guard (the system only advises) |

### 2.2.1 Feasibility Study

**Technical feasibility.** All components are mature open-source software. The detector and OCR model run on a CPU through ONNX Runtime, so no GPU is needed at the gate; a team laptop processed 24.8 to 36.9 frames per second (Chapter 5), well above the target of 5. Fine-tuning can use free GPU notebooks (Kaggle or Google Colab).

**Economic feasibility.** The stack (Python, FastAPI, PostgreSQL, React, ONNX Runtime, Docker, Caddy) is free, and the AGPL-3.0 licence is compatible with all components. The only possible hardware cost is one IP camera for the gate; there are no recurring costs.

**Operational feasibility.** Registered vehicles still pass without stopping, a visitor entry needs only a purpose and one click, and the guard keeps the final decision, so the change in procedure is small. The system starts automatically when the laptop boots, and a one-page guide is provided for guards.

**Schedule feasibility.** The project was planned for 17 weeks, with a working single-photo version (MVP) at week 4 and a feature freeze at week 14. Each phase ends with a working system, so a delay in one area, such as data labelling, does not stop delivery.
