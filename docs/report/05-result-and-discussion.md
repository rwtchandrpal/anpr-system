<div align="right">Chapter 5</div>

---

<div align="center">

# RESULT AND DISCUSSION

</div>

## 5.1 Overview of Results

The system was verified at three levels: an automated test suite for correctness and safety, a processing-speed benchmark on a CPU laptop, and an accuracy evaluation of the recognition models on Indian plates.

### 5.1.1 Functional and Safety Test Cases

The repository contains an automated test suite of **350 tests** (pytest) across the recognition core, backend, worker and evaluation packages. The tests run against a real PostgreSQL 16 database and the real ONNX models, and the same suite runs in GitHub Actions on every change together with linting (`ruff`), the frontend type-check and build, and dependency audits. On the final run (20 December 2026) **all 350 tests passed, with none skipped**. Table 7 lists representative test cases; each corresponds to one or more named tests in the repository.

<div align="center"><b>Table 7: Test Cases and Results</b></div>

| TC | Test scenario | Expected result | Verified result | Status |
|---|---|---|---|---|
| TC 1 | Photo of a vehicle whose plate is registered and active | Allow, reason `REGISTERED`, entry saved with plate crop | Allow returned and entry saved with crop (`test_registered_and_unregistered_photos`) | Pass |
| TC 2 | Photo of a vehicle whose plate is not registered | Check, reason `NOT_REGISTERED`, entry type visitor | Check / visitor returned | Pass |
| TC 3 | Registered plate read with invalid format or confidence below the threshold | Check (`INVALID_FORMAT` / `LOW_CONFIDENCE`), never Allow | Check returned even though the plate is registered | Pass |
| TC 4 | Registered vehicle that is blocked, inactive or expired | Check with the matching reason; blocked wins over expired | Check with `BLOCKED`, `INACTIVE` or `EXPIRED` | Pass |
| TC 5 | Exception raised inside the decision | Check `SYSTEM_ERROR`, no HTTP 500 on the guard path | `safe_decide` returned Check `SYSTEM_ERROR` | Pass |
| TC 6 | Guard corrects a misread plate to a registered plate | Check becomes Allow; correction audited | Entry re-decided as Allow; audit row written | Pass |
| TC 7 | Guard resolves a visitor as Allowed without a purpose | Rejected; purpose required for Allowed, not for Turned away | Validation error for missing purpose; Turned away accepted | Pass |
| TC 8 | Check entry left unhandled beyond the set time | Outcome becomes `unresolved` | Background job marked the entry unresolved | Pass |
| TC 9 | Look-alike characters in letter and digit positions (e.g. `0D02AB1234`, a zero read in place of the O of Odisha) | Corrected by position (`OD02AB1234`), change listed as `pos1:0->O`, confidence reduced by 0.05 per change | Each look-alike pair corrected and listed; already-valid reads left unchanged | Pass |
| TC 10 | BH-series plate and invalid strings | BH plate valid; series never becomes I or O; invalid strings rejected | As expected | Pass |
| TC 11 | Three reads of one vehicle, one with a wrong character | Majority fixes the character; disagreement lowers confidence | Correct plate voted with lowered confidence | Pass |
| TC 12 | Worker posts the same track twice, and the same plate again within 120 s | One entry only; a near-miss plate is not merged | Second post returned the existing entry | Pass |
| TC 13 | Worker sends an invalid plate marked as valid | API re-checks the format and gives Check | Check `INVALID_FORMAT` | Pass |
| TC 14 | API unreachable while the worker is posting | Reads kept in order in the offline queue and sent later; oldest dropped when full | Queue survived the outage in order | Pass |
| TC 15 | Two vehicles moving through the frame | Two track IDs; each track emits exactly once | Two IDs; one emission per track | Pass |
| TC 16 | Worker stops sending heartbeats | Camera reported offline; `camera.status` event published | Camera marked offline | Pass |
| TC 17 | Guard calls every admin-only route | HTTP 403 on every admin route; 401 when not logged in | 403 / 401 on all enumerated routes | Pass |
| TC 18 | Wrong password repeated; login from a foreign origin | Failures audited without the password; HTTP 429 after the limit; foreign-origin write rejected | As expected | Pass |
| TC 19 | Plate image requested without login, or an old image by a guard | Refused; images served only to logged-in users and each view audited | 401 / 403; view audited | Pass |
| TC 20 | Upload of a very large image | Refused before decoding with HTTP 400, not 500 | HTTP 400 | Pass |
| TC 21 | CSV import containing good, duplicate and invalid rows | Dry-run preview lists errors per row; commit imports only good rows | Only good rows imported | Pass |
| TC 22 | Admin searches `MH12A81234` (misread of `MH12AB1234`) | Fuzzy search finds `MH12AB1234` first; trigram index used | Found; index used | Pass |
| TC 23 | Reports for seeded data | Counts equal a hand count; 24 local hours; quiet days included | Matched | Pass |
| TC 24 | Plate-disjoint split of a labelled set | No plate in both train and test; locked set verified by hashes | Overlap detected when forced; lock verified | Pass |

These results show that the safety rules hold in every tested branch: no test path produces Allow except an exact, confident, valid match with an active registered vehicle. Passing tests confirm the logic of the system; they do not measure how accurately the models read real Indian plates, which is the subject of Section 5.1.3.

### 5.1.2 Processing Speed

Processing speed was measured with the `gate-bench` tool, which runs the real worker loop (detection, tracking, crop buffer, OCR, voting and grammar) on a video file as fast as possible without the API. The test machine was a laptop with an Intel Core i5-10300H processor (4 cores, 8 threads) running ONNX Runtime 1.32 on the CPU with the pretrained models in FP32. The input was a synthetic 1280 × 720, 25 fps video with 10 cars, with detection on every frame. Table 8 shows the results.

<div align="center"><b>Table 8: Processing Speed Benchmark on a CPU Laptop</b></div>

| ONNX Runtime threads | Processed frames/s | Detection p50 / p95 (ms) | Read one vehicle p50 (ms) |
|---|---|---|---|
| 1 | 24.8 | 38 / 51 | 12 |
| 2 | 34.0 | 25 / 46 | 8 |
| 4 | 36.9 | 26 / 35 | 9 |
| Default | 29.2 | 21 / 79 | 10 |

Frame decoding took 3 ms (median) and tracking less than 1 ms. Detection is the slowest stage. Even with one thread the system processed about five times the target of 5 frames per second, and with the default setting of detecting on every third frame a 25 fps camera needs only about 8 detections per second. Two threads were chosen as the recommended setting because they give nearly the best speed while leaving processor cores free for the camera reader, Docker and the browser, and because the default thread count showed the worst tail latency. INT8 quantisation and OpenVINO were therefore not needed on this class of laptop. Because the video was synthetic, the benchmark must be repeated on recorded gate video, where real frames contain more clutter.

### 5.1.3 Recognition Accuracy

Accuracy is measured with the evaluation harness (`eval/run.py`), which imports `anpr_core` directly so that the reported numbers come from the same code the application runs. It reports detection precision, recall and AP@0.5; OCR exact-match rate and character error rate on ground-truth crops; end-to-end exact match with and without grammar correction; and the three-way outcome at the confidence threshold (accepted and correct, **accepted and wrong**, sent to Check). The test data is a locked set of the team's own gate images from separate days, split so that no plate appears in training data, and never used for training or tuning.

<div align="center"><b>Table 9: Recognition Accuracy: Pretrained Baseline vs. Fine-Tuned Models</b></div>

| Metric (locked test set, n = [PLACEHOLDER]) | Pretrained baseline | Fine-tuned | Fine-tuned + grammar |
|---|---|---|---|
| Detection precision / recall | [PLACEHOLDER] | [PLACEHOLDER] | — |
| Detection AP@0.5 | [PLACEHOLDER] | [PLACEHOLDER] | — |
| OCR exact match (ground-truth crops) | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |
| OCR character error rate | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |
| End-to-end exact match | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |
| Accepted and correct (at τ = 0.80) | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |
| **Accepted and wrong** | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |
| Sent to Check | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |
| Two-row plates, end-to-end exact match | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |

*[PLACEHOLDER: fill from `eval/results/<name>.md` after the locked test set is built and the models are fine-tuned. Add a paragraph explaining the change from baseline to fine-tuned, and, if measured, the per-vehicle gain from multi-frame voting on recorded video and the pilot results (wrong Allows observed, entries per passage, guard feedback).]*

## 5.2 System / Web Application Output

This section presents the working application. All screenshots use demonstration data: made-up vehicle owners imported from `docs/demo/vehicles.csv` and synthetic car photographs generated by `ml/scripts/make_demo_photos.py`, so no real person's plate is shown.

**Login.** Figure 10 shows the login screen. After a successful login, the user is taken to the guard screen or the admin dashboard according to their role. A wrong password shows a generic error, and repeated failures are blocked for 15 minutes.

*[PLACEHOLDER: Figure 10 — screenshot of the login page at https://localhost/login.]*

<div align="center"><b>Figure 10: Login Screen</b></div>

**Guard screen: Allow.** Figure 11 shows the result for the registered demo plate `MH12AB1234`. A large green card displays a tick icon and the word ALLOW, the plate text, the plate crop, the reason and the time. Because the result is shown with text and an icon as well as colour, it can be read by guards with colour-vision deficiency and from about one metre away. Today's recent entries are listed below the card, and a banner shows the camera status.

*[PLACEHOLDER: Figure 11 — guard screen with the Allow card for MH12AB1234.]*

<div align="center"><b>Figure 11: Guard Screen Showing an Allow Result</b></div>

**Guard screen: Check and visitor form.** Figure 12 shows the result for the unregistered demo plate `TN09BC4321`. An amber CHECK card with a warning icon appears, a two-tone alert sounds once and the card flashes. The guard can correct the plate if it was misread, or choose a purpose from the pick-list (for example *Admission office* or *Delivery*), add a short note and press **Allowed** or **Turned away**. The demo plate `DL3CAB1234` produces a Check with the reason *registration expired*.

*[PLACEHOLDER: Figure 12 — guard screen with the Check card for TN09BC4321 and the visitor form open.]*

<div align="center"><b>Figure 12: Guard Screen Showing a Check Result with the Visitor Form</b></div>

**Registered vehicles and import.** Figure 13 shows the admin's registered-vehicle table with add, edit, deactivate and block actions, and the import screen. When a CSV or Excel file is uploaded, every row is checked first and shown in a preview with its errors (invalid plate, duplicate, missing owner); only after the admin confirms are the good rows saved.

*[PLACEHOLDER: Figure 13 — admin vehicles page and the import preview with per-row errors.]*

<div align="center"><b>Figure 13: Admin: Registered Vehicles and CSV/Excel Import Preview</b></div>

**Entry search and detail.** Figure 14 shows the entry search page. The admin types a full, partial or misread plate and filters by date range, entry type, decision and outcome; the page reports whether the match was exact, partial or fuzzy. Opening an entry shows its plate crop, the raw, auto-corrected and guard-corrected plates, the confidence, the decision reason and the audit trail of who changed what.

*[PLACEHOLDER: Figure 14 — admin entries page with a fuzzy search and the entry detail drawer open.]*

<div align="center"><b>Figure 14: Admin: Entry Search and Entry Detail with Audit Trail</b></div>

**Reports.** Figure 15 shows the reports dashboard with entries per day, entries per hour of the day (busy hours), registered vs. visitor counts and visitor purposes for a chosen date range. Each chart has a table view and a CSV download, and every download is recorded in the audit log.

*[PLACEHOLDER: Figure 15 — admin reports page with charts.]*

<div align="center"><b>Figure 15: Admin: Reports Dashboard</b></div>

## 5.3 Discussion of Results and Limitations

### 5.3.1 Discussion

The results show that the objectives of Chapter 3 that concern the application are met. The decision rule (objective 2) behaves as specified in every tested branch, including failures, which fall back to Check. The guard screen and visitor workflow (objective 3) work in real time through Server-Sent Events, with a camera-offline warning and a stale-screen marker so that an old result is never presented as current. One passage produces one entry (objective 4), protected by the unique track key and the duplicate window, and every entry keeps the raw read and model version. The administrator functions (objective 5) and the security and privacy controls (objective 6) are implemented and covered by tests, including a test that checks the role on every route. The speed benchmark shows that a CPU laptop is more than sufficient, which keeps the hardware cost low.

In practical terms, the system replaces the paper register with a searchable, audited record and reduces a visitor entry to choosing a purpose and one click, while leaving the final decision with the guard. Because doubtful reads go to Check rather than Allow, weak recognition makes the system slower to use but not less safe.

Objective 7, the fair measurement of recognition accuracy, is supported by working tools (plate-disjoint splitting, the locked test set mechanism and the evaluation harness), but its results depend on the labelled gate data and fine-tuning described in Section 5.1.3. *[PLACEHOLDER: update this paragraph with the measured accuracy.]*

### 5.3.2 Limitations

1. **Pretrained models only.** The application currently runs on pretrained models. India is not in the OCR model's list of training regions, so more reads go to Check as low-confidence or invalid. Fine-tuning on Indian plates is needed before the accuracy target can be claimed.
2. **Accuracy not yet measured on real gate data.** The locked test set of gate images and the pilot with guards were not complete at the time of writing, and the speed benchmark used a synthetic video. *[PLACEHOLDER: revise once results exist.]*
3. **Two-row plates.** The OCR model reads a two-row plate as a single image; its accuracy on two-row plates is unknown until it is measured as a separate slice.
4. **No perspective rectification.** Plate crops are not straightened before OCR, so strongly angled views may be read poorly; the camera must be mounted within about 30° of straight-on.
5. **Scope limits.** The system handles one camera, vehicles entering (not leaving), cars and large vehicles in daylight. Bikes, night-time accuracy and barrier control are out of scope.
6. **Single-laptop deployment.** All components run on one laptop. Under Docker Desktop on Windows, remote browsers share one IP address in the login limiter and audit log, and the system has no high-availability setup beyond automatic restarts and nightly backups.
