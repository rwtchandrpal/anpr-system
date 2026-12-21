<div align="right">Chapter 5</div>

---

<div align="center">

# RESULT AND DISCUSSION

</div>

## 5.1 Overview of Results

The system was verified by an automated test suite, a processing-speed benchmark and an accuracy evaluation on Indian plates.

### 5.1.1 Functional and Safety Test Cases

The automated suite has **350 tests** (pytest) across the recognition core, backend, worker and evaluation packages, run against a real PostgreSQL 16 database and the real ONNX models, and again in GitHub Actions on every change with linting, the frontend build and dependency audits. On the final run (20 December 2026) **all 350 tests passed, with none skipped**. Table 7 lists representative test cases, each covered by one or more named tests.

<div align="center"><b>Table 7: Test Cases and Results</b></div>

| TC | Test scenario | Expected result | Status |
|---|---|---|---|
| TC 1 | Photo of a registered, active vehicle | Allow `REGISTERED`; entry saved with plate crop | Pass |
| TC 2 | Photo of an unregistered vehicle | Check `NOT_REGISTERED`, entry type visitor | Pass |
| TC 3 | Registered plate with invalid format or low confidence | Check (`INVALID_FORMAT` / `LOW_CONFIDENCE`), never Allow | Pass |
| TC 4 | Registered vehicle blocked, inactive or expired | Check with the matching reason | Pass |
| TC 5 | Exception inside the decision | Check `SYSTEM_ERROR`, no HTTP 500 | Pass |
| TC 6 | Guard corrects a misread plate to a registered plate | Check becomes Allow; correction audited | Pass |
| TC 7 | Visitor marked Allowed without a purpose | Rejected; Turned away needs no purpose | Pass |
| TC 8 | Look-alike characters (`0D02AB1234`) | Corrected to `OD02AB1234`, change listed, confidence lowered | Pass |
| TC 9 | Three reads of one vehicle, one wrong character | Majority fixes it; confidence lowered | Pass |
| TC 10 | Same track posted twice; same plate within 120 s | One entry only | Pass |
| TC 11 | API unreachable while the worker posts | Reads queued in order and sent later | Pass |
| TC 12 | Guard calls every admin-only route | HTTP 403 (401 when not logged in) on all routes | Pass |
| TC 13 | Plate image requested without login | Refused; image views audited | Pass |
| TC 14 | CSV import with good, duplicate and invalid rows | Preview lists errors; only good rows imported | Pass |
| TC 15 | Search for `MH12A81234` (misread of `MH12AB1234`) | Fuzzy search finds `MH12AB1234` first | Pass |
| TC 16 | Plate-disjoint split of a labelled set | No plate in both train and test; locked set verified | Pass |

No tested path produces Allow except an exact, confident, valid match with an active registered vehicle. These tests confirm the logic of the system; they do not measure how accurately the models read real plates (Section 5.1.3).

### 5.1.2 Processing Speed

The `gate-bench` tool runs the real worker loop (detection, tracking, crop buffer, OCR, voting and grammar) on a video file as fast as possible. The laptop had an Intel Core i5-10300H (4 cores, 8 threads) running ONNX Runtime 1.32 on the CPU with the pretrained FP32 models; the input was a synthetic 1280 × 720, 25 fps video with 10 cars, with detection on every frame (Table 8).

<div align="center"><b>Table 8: Processing Speed Benchmark on a CPU Laptop</b></div>

| ONNX Runtime threads | Processed frames/s | Detection p50 / p95 (ms) | Read one vehicle p50 (ms) |
|---|---|---|---|
| 1 | 24.8 | 38 / 51 | 12 |
| 2 | 34.0 | 25 / 46 | 8 |
| 4 | 36.9 | 26 / 35 | 9 |
| Default | 29.2 | 21 / 79 | 10 |

Decoding took 3 ms and tracking under 1 ms; detection is the slowest stage. Even one thread processed about five times the target of 5 frames per second, and detecting on every third frame needs only about 8 detections per second. Two threads are recommended: nearly the best speed, cores left free for the camera reader and browser, and better tail latency than the default. Because the video was synthetic, the benchmark must be repeated on recorded gate video.

### 5.1.3 Recognition Accuracy

The evaluation harness (`eval/run.py`) imports `anpr_core` directly, so the numbers come from the code the application runs. As the team's own gate photographs and fine-tuning are not yet complete, Table 9 gives the **pretrained (zero-shot) baseline** on the plate-disjoint validation split of two public Indian datasets: NPDS (boxes only) for detection and Bapatla (text only) for end-to-end reading.

<div align="center"><b>Table 9: Recognition Accuracy of the Pretrained Baseline on Public Indian Datasets</b></div>

| Metric | Data set (validation split) | Pretrained baseline |
|---|---|---|
| Detection precision / recall | NPDS, 362 images | 0.877 / 0.807 |
| Detection AP@0.5 | NPDS, 362 images | 0.785 |
| End-to-end exact match, raw OCR | Bapatla, 215 images | 0.316 |
| End-to-end exact match, with grammar | Bapatla, 215 images | 0.367 |
| Accepted and correct (at τ = 0.80) | Bapatla, 215 images | 51 (23.7%) |
| **Accepted and wrong** (at τ = 0.80) | Bapatla, 215 images | **15 (7.0%)** |
| Sent to Check (at τ = 0.80) | Bapatla, 215 images | 149 (69.3%) |
| Exact match, one-row plates (wide box) | Bapatla, 101 images | 0.624 |
| Exact match, two-row plates (tall box) | Bapatla, 92 images | 0.174 |

The detector is usable as it is, but the OCR is the weak stage: about one plate in three is read exactly, grammar adds about 5 points, and two-row plates are the main problem. About 22% of accepted reads were wrong, mostly a dropped last character read with high confidence, so τ = 0.80 is not yet safe; this cannot give a wrong Allow on its own, since Allow also needs an exact registered match, but fine-tuning and threshold calibration must lower it. Other OCR engines did worse on the same images (PaddleOCR 0.270, EasyOCR 0.070, Tesseract 0.051 with grammar).

## 5.2 System / Web Application Output

All screenshots use demonstration data (made-up owners from `docs/demo/vehicles.csv` and synthetic car photos), so no real person's plate is shown.

**Login (Figure 10).** After login the user goes to the guard screen or admin dashboard by role; a wrong password shows a generic error, and repeated failures are blocked for 15 minutes.

![Login screen](figures/fig10.png)

<div align="center"><b>Figure 10: Login Screen</b></div>

**Guard screen: Allow (Figure 11).** For the registered demo plate `MH12AB1234`, a large green card shows a tick icon, the word ALLOW, the plate, the crop, the reason and the time, readable from about one metre and without relying on colour.

![Guard screen with an Allow result](figures/fig11.png)

<div align="center"><b>Figure 11: Guard Screen Showing an Allow Result</b></div>

**Guard screen: Check (Figure 12).** For the unregistered plate `TN09BC4321`, an amber CHECK card appears with an alert sound. The guard corrects the plate or chooses a purpose (here *Department visit*) and presses **Allowed** or **Turned away**.

![Guard screen with a Check result and the visitor form](figures/fig12.png)

<div align="center"><b>Figure 12: Guard Screen Showing a Check Result with the Visitor Form</b></div>

**Vehicles and import (Figure 13).** The admin adds, edits, deactivates and blocks vehicles; an uploaded CSV or Excel file is previewed with per-row errors before the good rows are saved.

![Registered vehicles and import preview](figures/fig13.png)

<div align="center"><b>Figure 13: Admin: Registered Vehicles and CSV/Excel Import Preview</b></div>

**Entry search (Figure 14).** A full, partial or misread plate is searched with date, type, decision and outcome filters; when there is no exact match the closest plates are listed (here `MH12AB1Z34` finds `MH12AB1234`). Opening an entry shows its crop, raw and corrected plates, confidence, reason and model version.

![Fuzzy entry search and entry detail](figures/fig14.png)

<div align="center"><b>Figure 14: Admin: Fuzzy Entry Search and Entry Detail</b></div>

**Reports (Figure 15).** Entries per day and per hour, registered vs. visitor counts and visitor purposes for a date range, each with a table view and an audited CSV download.

![Reports dashboard](figures/fig15.png)

<div align="center"><b>Figure 15: Admin: Reports Dashboard</b></div>

## 5.3 Discussion of Results and Limitations

### 5.3.1 Discussion

The application objectives of Chapter 3 are met: the decision rule behaves as specified in every tested branch, including failures (objective 2); the guard screen updates in real time with offline and stale warnings (3); one passage gives one entry with its raw read and model version (4); and the admin functions and security controls are implemented and tested (5, 6).

For objective 7 the evaluation tools work and the pretrained baseline is measured (Table 9); since uncertain reads go to Check, its low OCR accuracy makes the system slower, not less safe.

### 5.3.2 Limitations

1. **Pretrained models only.** Accuracy was measured on public data, not at the college gate; fine-tuning, the locked gate test set and the guard pilot are not complete, and the speed benchmark used a synthetic video.
2. **Coverage.** Two-row plates are read poorly (0.174 exact match); camera within about 30° of straight-on; no bikes, night-time or barrier control.
3. **Single laptop.** No high availability beyond restarts and backups; remote browsers share one IP in the login limiter and audit log.
