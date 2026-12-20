# Implementation Plan: Gate Vehicle Entry System

| | |
|---|---|
| **Status** | Draft v0.1, for team review |
| **Related** | [PRD](PRD.md) (requirements), [architecture](architecture.md) (design) |

This plan lists **what to build, in order**. It has no dates; the PRD (§10) holds the timeline.

## How to read this

**Phases**

| Phase | Goal |
|---|---|
| **1. MVP** | The whole gate flow works for a **single photo** using **pretrained** models |
| **2. Accuracy** | Fine-tuned Indian-plate models, grammar correction and the before/after evaluation |
| **3. Video and live camera** | One entry per vehicle from recorded video and a live camera, with real-time guard screen |
| **4. Admin and reports** | Search, entry detail, corrections, reports, settings, retention |
| **5. Pilot and hardening** | Gate deployment, security checklist, pilot with guards, final evaluation and report |
| **6. Stretch** | Only if ahead: bikes, night, active learning, synthetic data, edge device |

Phases 2 and 3 can overlap: the accuracy work (M1, M3) runs alongside the worker and app work (M2, M4).

**Owners** (PRD §12): **M1** data and evaluation · **M2** detection and video · **M3** OCR and Indian grammar · **M4** backend and web app. `M4 + M1` means M4 leads and M1 helps.

**Columns:** *PRD* = requirement IDs from the PRD. *Needs* = tasks that must be done first. *Done when* = the check that closes the task.

---

## Already done

- Repo, folder layout, Python package skeletons (`core/`, `backend/`, `worker/`), React shell, Docker Compose (Postgres + API), GitHub Actions CI, `.env.example`.
- PRD and architecture documents.

---

## Phase 1: MVP (single photo, pretrained models)

**Goal.** A guard logs in, uploads a photo of a vehicle, sees **Allow** or **Check**, fixes the plate if needed, adds a visitor's purpose, and the entry is saved. The admin manages the registered vehicle list and users.

**Exit criteria**
- The single-photo flow works end to end in the browser via `docker compose up` + `npm run dev`.
- Allow appears only for an exact, valid, confident match with an active registered vehicle; everything else is Check.
- Backend and core tests pass in CI, including against Postgres.
- Data collection for Phase 2 has started (permission requested, guidelines written, first photos taken).

### 1.1 Recognition core (pretrained)

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| MVP-01 | Add `types.py` (`PlateBox`, `TextRead`, `PlateRead`) and the `Detector` / `Recognizer` protocols (architecture §4.2) | M2 + M3 | R-1 | — | Types and protocols merged with docstrings; ruff and tests pass |
| MVP-02 | Pick a pretrained plate detector and a pretrained plate OCR model with ONNX weights (e.g. open-image-models detector, fast-plate-ocr global model); check their licences are AGPL-compatible | M2 + M3 | R-2, R-3 | — | Choice and licences recorded in `ml/README.md` |
| MVP-03 | Model manifest and loader: `models/manifest.json`, `MODEL_DIR`, a script that downloads the chosen weights | M2 | — | MVP-02 | `python ml/scripts/get_models.py` fills `models/`; loader reads versions from the manifest |
| MVP-04 | Detector adapter for the pretrained detector (ONNX Runtime) | M2 | R-2 | MVP-01, MVP-03 | Returns plate boxes for sample images; unit test on 3 fixture images |
| MVP-05 | Recogniser adapter for the pretrained OCR (batched, returns per-character confidences) | M3 | R-3 | MVP-01, MVP-03 | Returns text + confidences for sample crops; unit test on fixture crops |
| MVP-06 | Grammar v1: normalise, validate standard and BH formats, state-code table in `grammar/data/` | M3 | R-4 | — | Unit tests cover valid, invalid, BH, two-row-joined and `IND`-prefixed inputs |
| MVP-07 | `read_plate(image)`: detect → crop → OCR → normalise → validate; picks the highest-scoring plate; records per-stage latency and `model_version` | M2 + M3 | R-1, R-6 | MVP-04, MVP-05, MVP-06 | Returns a `PlateRead` or `None`; smoke test passes on fixture images |
| MVP-08 | Quick sanity check of the pretrained pipeline on ~50 gate/phone photos (not the formal evaluation) | M1 | — | MVP-07 | Short note in `eval/` with exact-match count and obvious failure types |

### 1.2 Backend

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| MVP-10 | Database setup: SQLAlchemy engine/session, Alembic, first migration with `users`, `sessions`, `registered_vehicles`, `entries`, `visit_purposes`, `audit_log`, `settings` (architecture §7.2); seed default purposes | M4 | — | — | `alembic upgrade head` builds the schema on a fresh Postgres; seed runs once |
| MVP-11 | Auth: Argon2id hashing, server-side sessions, HttpOnly cookie, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, role dependencies (guard/admin), Origin check on writes | M4 | A-9 | MVP-10 | Tests: login works, wrong password fails, guard gets 403 on admin routes |
| MVP-12 | CLI to create the first admin user | M4 | A-9 | MVP-11 | `python -m gate_api.cli create-admin` creates a working admin |
| MVP-13 | Users API: list, create, deactivate, reset password | M4 | A-9 | MVP-11 | Admin-only; deactivated user's session stops working |
| MVP-14 | Registered vehicles API: list/search, create, edit, deactivate; plate normalised and unique | M4 | A-1 | MVP-11, MVP-06 | Tests: duplicate plate rejected; invalid plate rejected |
| MVP-15 | Vehicle import: CSV/Excel upload with `dry_run` preview and per-row errors, then commit | M4 | A-2 | MVP-14 | Test file with good, duplicate and invalid rows gives the right preview and imports only good rows |
| MVP-16 | Decision service `decide()` exactly as architecture §6 (incl. guard-corrected plate rule, fail-to-Check) | M4 | §7 safety | MVP-10 | Unit tests for every reason: UNREADABLE, INVALID_FORMAT, LOW_CONFIDENCE, NOT_REGISTERED, BLOCKED, INACTIVE, EXPIRED, REGISTERED |
| MVP-17 | Image store: save plate crop to `media/crops/YYYY/MM/DD/<uuid>.jpg`; `GET /entries/{id}/crop` for logged-in users only | M4 | §8 | MVP-11 | Crop not reachable without login; file names are random |
| MVP-18 | `POST /recognitions`: upload photo → `read_plate` in a thread pool → `decide` → save entry and crop → return entry. Models load once at start-up; `/health` reports model status | M4 + M2 | R-1, G-1 | MVP-07, MVP-16, MVP-17 | Uploading a fixture photo returns an entry with decision and reason; recognition failure gives Check `SYSTEM_ERROR`, not a 500 |
| MVP-19 | Entries API: `GET /entries` (guard: today only), `GET /entries/{id}`, `PATCH /entries/{id}/plate` (re-decides), `POST /entries/{id}/resolve` (outcome + purpose) | M4 | G-3, G-4, G-5 | MVP-18 | Tests: correcting to a registered plate turns Check into Allow; resolve stores purpose and outcome |
| MVP-20 | `GET /purposes` | M4 | G-3 | MVP-10 | Returns active purposes in order |
| MVP-21 | Audit log writes for login, failed login, vehicle changes, imports, plate corrections, resolutions, user changes | M4 | §8 | MVP-11 | Each action leaves one `audit_log` row with before/after |
| MVP-22 | CI: run backend tests against a Postgres service container | M4 | — | MVP-10 | CI job green on a PR |

### 1.3 Frontend

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| MVP-30 | App shell: MUI, React Router, TanStack Query, API client sending cookies, route guard by role, logout | M4 | — | MVP-11 | Unauthenticated users land on `/login`; guard and admin see their own menus |
| MVP-31 | Login page | M4 | A-9 | MVP-30 | Wrong password shows an error; success routes by role |
| MVP-32 | Guard page (photo mode): upload photo → large Allow (green) / Check (amber) card with text + icon, plate, crop, reason, time | M4 | G-1 | MVP-18, MVP-30 | Readable from ~1 m; colour is never the only signal |
| MVP-33 | Guard Check actions: correct-plate field, visitor purpose pick-list + note, **Allowed** / **Turned away** buttons | M4 | G-3, G-4, G-5 | MVP-19, MVP-20, MVP-32 | Visitor entry saved in ≤ 3 clicks after the result appears |
| MVP-34 | Guard: today's recent entries list | M4 | G-6 | MVP-19 | List updates after each new or resolved entry |
| MVP-35 | Admin: registered vehicles table with add / edit / deactivate | M1 + M4 | A-1 | MVP-14, MVP-30 | Changes appear immediately; validation errors shown per field |
| MVP-36 | Admin: CSV/Excel import screen with preview and per-row errors | M1 + M4 | A-2 | MVP-15, MVP-35 | Admin can review errors before committing |
| MVP-37 | Admin: simple entries list (latest first, plate, decision, outcome, purpose) | M1 + M4 | — | MVP-19 | Shows entries from all days |
| MVP-38 | Admin: users page (list, create, deactivate, reset password) | M4 | A-9 | MVP-13 | Admin can create a guard who can then log in |

### 1.4 Integration and demo

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| MVP-40 | Compose: mount `models/` and `media/` into the API, run migrations on start | M4 | — | MVP-03, MVP-10 | `docker compose up` gives a working API with models loaded |
| MVP-41 | End-to-end test: upload fixture photos for a registered and an unregistered plate, check decisions and saved entries | M4 + M3 | — | MVP-18, MVP-19 | Test runs in CI |
| MVP-42 | README: how to run the MVP locally (models, env, admin user, demo data) | M4 | — | MVP-40 | A teammate sets it up from scratch using only the README |
| MVP-43 | MVP demo and review with the team; list issues for Phase 2+ | All | — | All MVP tasks | Demo done; issues filed |

### 1.5 Data collection (parallel track, feeds Phase 2)

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| MVP-50 | Request written permission from the college to photograph/record at the gate and to run a pilot | M1 | §8 | — | Request sent; contact person known (PRD open question 7) |
| MVP-51 | Labelling guidelines: plate box, exact text, one-row/two-row flag, condition tags (blur, angle, dirt, night) | M1 | E-1 | — | Guidelines doc in `ml/` agreed by M2 and M3 |
| MVP-52 | Set up CVAT or Label Studio with the label schema | M1 | E-1 | MVP-51 | All four members can log in and label |
| MVP-53 | Collect public Indian plate datasets; record source and licence for each | M1 | E-1 | — | Datasets in `data/public/` with a licence table in `data/README.md` |
| MVP-54 | Start capturing gate photos (volunteers' vehicles until permission arrives); strip EXIF/GPS | M1 + all | E-1 | MVP-50 | First batch in `data/raw/`, metadata stripped |

---

## Phase 2: Accuracy (fine-tuning, grammar, evaluation)

**Goal.** Replace pretrained models with fine-tuned Indian-plate models and report accuracy before and after on a fair test set.

**Exit criteria**
- Locked, plate-disjoint test set exists and has never been used for training.
- Before/after table for detection and OCR (E-3), including the three-way outcome (E-5).
- The app runs on the chosen fine-tuned models, and the MVP end-to-end test still passes.

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| ACC-01 | Label the collected images (box + exact text + layout flag); everyone takes a share | M1 + all | E-1 | MVP-52, MVP-54 | Target count agreed and reached; second-person spot check on 10% |
| ACC-02 | Convert public datasets to our label format | M1 | E-1 | MVP-53 | One combined dataset with a source column |
| ACC-03 | Plate-disjoint split script; build the locked test set from our own gate images on separate days | M1 | E-2 | ACC-01, ACC-02 | Script checks no plate is in both train and test; test set frozen and hashed |
| ACC-04 | Evaluation harness in `eval/`: detection P/R/mAP@0.5; OCR exact match and CER on ground-truth crops and on detector crops; end-to-end exact match; three-way outcome; per-stage latency; results as tables | M1 | E-3, E-5 | ACC-03 | `python eval/run.py --models <manifest>` prints and saves all tables |
| ACC-05 | Zero-shot baselines: pretrained detector; OCR baselines fast-plate-ocr global, PaddleOCR rec, EasyOCR, Tesseract | M2 + M3 | E-3 | ACC-04 | "Before" columns filled |
| ACC-06 | Fine-tune the plate detector (Kaggle/Colab), export ONNX, add to manifest | M2 | R-2 | ACC-03 | Beats the baseline on the validation set; ONNX loads in `anpr_core` |
| ACC-07 | Fine-tune OCR candidates (fast-plate-ocr and PaddleOCR rec) on Indian crops incl. two-row, export ONNX | M3 | R-3 | ACC-03 | Both candidates evaluated on the same split |
| ACC-08 | Choose the OCR model (architecture open decision O1) and make it the default | M3 + M1 | R-3 | ACC-07 | Decision and numbers recorded in `ml/README.md` and architecture §17 |
| ACC-09 | Grammar v2: position-aware look-alike correction, candidate scoring, keep raw/corrected/edit list (never silent) | M3 | R-5 | MVP-06 | Unit tests for each confusable pair and for "don't over-correct" cases |
| ACC-10 | Perspective rectification of plate crops; measure its gain | M2 | R-11 | ACC-06 | On/off result in the eval table; kept only if it helps |
| ACC-11 | Calibrate the confidence threshold: coverage-vs-accuracy curve; pick τ that keeps wrong Allows near zero | M1 + M3 | R-6, E-5 | ACC-04, ACC-08 | τ written to settings default with the curve in `eval/` |
| ACC-12 | Swap the app to the fine-tuned models; re-run the MVP end-to-end test | M4 + M2 | — | ACC-06, ACC-08 | App uses new `model_version`; tests green |
| ACC-13 | Before/after report: baseline vs fine-tuned vs + grammar (vs + rectification) | M1 | E-3, E-5 | ACC-05 to ACC-11 | Report section with tables in `eval/` |
| ACC-14 | *(Could)* Grammar-constrained decoding from OCR top-k candidates | M3 | R-12 | ACC-09 | Gain measured; kept only if it helps |

---

## Phase 3: Video and live camera

**Goal.** A recorded video and then a live camera produce exactly one entry per vehicle, and the guard screen updates in real time.

**Exit criteria**
- A recorded gate video produces one entry per vehicle with no duplicates.
- A live camera at the gate drives the guard screen within ~2 s of the plate being readable.
- Camera loss shows an offline warning; no stale result is shown as current.

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| VID-01 | Record test gate videos and label each vehicle's plate and passage time | M1 + M2 | E-4 | MVP-50 | At least a few labelled clips in `data/` |
| VID-02 | Worker capture: latest-frame reader (background `grab()`), sources: video file, webcam index, RTSP URL | M2 | R-9 | — | Reader never falls behind on a 30 fps stream |
| VID-03 | ROI and detect-every-N frames, configurable from `.env` | M2 | R-9 | VID-02, MVP-04 | Processed fps logged |
| VID-04 | Tracking with ByteTrack (pinned config); one track per vehicle | M2 | R-7 | VID-03 | On test videos, each vehicle gets one track ID |
| VID-05 | Crop quality score and best-K buffer per track; emit rule (K crops, track lost, or 1.5 s) | M2 | R-7, R-8 | VID-04 | Emits exactly once per track |
| VID-06 | Character-position voting across the best K reads (`vote.py`) | M3 | R-8 | MVP-05 | Unit tests incl. mixed-length reads |
| VID-07 | `read_track(crops)` in `anpr_core` (OCR on K crops → vote → grammar) | M3 | R-8 | VID-06, ACC-09 | Returns one `PlateRead` with `frames_used` |
| VID-08 | API worker routes: `WORKER_TOKEN` auth, `POST /worker/entries` (read + crop + `track_key`), `POST /worker/heartbeat`; `cameras` table migration | M4 | R-7, G-9 | MVP-18 | Retried POST with the same `track_key` does not create a second entry |
| VID-09 | Duplicate window: same plate within the window returns the existing entry | M4 | R-10 | VID-08 | Test with two posts 30 s apart → one entry |
| VID-10 | Worker → API client with retry, in-memory offline queue, heartbeat every 5 s | M2 | G-9 | VID-05, VID-08 | Killing the API for 30 s loses no reads |
| VID-11 | SSE: in-process event bus, `GET /events/stream`, events `entry.created`, `entry.updated`, `camera.status`, `ping` | M4 | G-8 | VID-08 | Two open browsers both receive a new entry |
| VID-12 | Camera status: mark offline when no heartbeat for 15 s and push `camera.status` | M4 | G-9 | VID-10, VID-11 | Stopping the worker shows offline within 20 s |
| VID-13 | Guard live view: `EventSource`, live card, queue for new Checks while one is unresolved, refetch on reconnect, stale marker when disconnected | M4 | G-1, G-8, G-9 | VID-11, MVP-32 | Unplugging the network marks the screen stale; reconnect catches up |
| VID-14 | Alert sound and visual alert on Check | M4 | G-2 | VID-13 | Sound plays once per new Check |
| VID-15 | Camera-offline banner on the guard screen | M4 | G-9 | VID-12, VID-13 | Banner shows and clears with camera state |
| VID-16 | Unresolved job: Check entries not handled within the set time become `unresolved` | M4 | G-5 | MVP-19 | Test with a short timeout |
| VID-17 | Manual entry for an unreadable plate (`POST /entries/manual` + guard UI) | M4 | G-7 | MVP-19, MVP-33 | Guard can type a plate and save an entry with `source = manual` |
| VID-18 | Speed: ONNX Runtime / OpenVINO, INT8 if accuracy holds; per-stage latency logging | M2 | E-6, §7 | VID-05 | ≥ 5 processed fps on a team laptop, or the bottleneck documented |
| VID-19 | Live camera test with a webcam, then the gate IP camera | M2 + M1 | R-9 | VID-10, VID-13 | Allow/Check on screen within ~2 s of a readable plate |
| VID-20 | Evaluation: per-frame vs per-vehicle accuracy and voting gain; latency table | M1 + M3 | E-4, E-6 | VID-01, VID-07, ACC-04 | Tables added to the report |
| VID-21 | Caddy in Compose: HTTPS (`tls internal`), serve built frontend, proxy `/api` (SSE-friendly) | M4 | §8 | VID-11 | Guard and admin browsers use `https://`; SSE works through Caddy |

---

## Phase 4: Admin and reports

**Goal.** The admin can find any entry, see and correct details, and get reports; data retention and settings work.

**Exit criteria**
- Admin finds a plate by exact, partial or misread (fuzzy) search with filters.
- Reports for any date range; CSV export.
- Image retention job runs; every sensitive action is audited.

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| ADM-01 | Migration: `pg_trgm`, trigram indexes on entry and vehicle plates; generated `plate` column if not already in place | M4 | A-4 | MVP-10 | Indexes used (checked with `EXPLAIN`) |
| ADM-02 | Search API: exact, partial (≥ 3 chars), fuzzy with OCR-aware edit-distance re-ranking; filters for dates, type, decision, outcome; keyset pagination; search is audited | M4 | A-4 | ADM-01 | Tests: misread `MH12A81234` finds `MH12AB1234` |
| ADM-03 | Fuzzy near-match suggestion on Check (`suggested_vehicle_id`, "Did you mean …?"), never used for Allow | M4 | D5 | ADM-02 | Test: near-match gives Check with a suggestion |
| ADM-04 | Admin entries page: search bar, filters, results table | M1 + M4 | A-4 | ADM-02 | Replaces the MVP entries list |
| ADM-05 | Entry detail drawer: crop, raw/auto/guard plates, confidence, decision reason, audit trail; image views audited | M1 + M4 | A-5 | ADM-04 | All fields visible; viewing writes an audit row |
| ADM-06 | Admin plate correction with audit | M4 | A-6 | MVP-19 | Correction visible in the detail audit trail |
| ADM-07 | Block vehicle with reason; expired registrations give Check `EXPIRED` | M4 | A-3 | MVP-14, MVP-16 | Guard card shows the reason |
| ADM-08 | Reports API: summary, per day, per hour, visitor purposes; date range; `format=csv` | M4 | A-7, A-8 | MVP-19 | Numbers match a hand count on seed data |
| ADM-09 | Reports page with charts (Recharts) and date range | M1 | A-7 | ADM-08 | Busy hours and registered-vs-visitor visible at a glance |
| ADM-10 | CSV export of search results; admin-only option to include reads for training samples | M4 | A-6, A-8 | ADM-02 | Exported file opens in Excel; export is audited |
| ADM-11 | Settings API + page: confidence threshold, duplicate window, retention days, unresolved time | M4 | A-10 | MVP-10 | Changing a value takes effect without restart |
| ADM-12 | Purposes admin: add, rename, hide, reorder | M4 | G-3 | MVP-20 | Guard pick-list reflects changes |
| ADM-13 | Audit log viewer with filters | M4 | §8 | MVP-21 | Admin can filter by user and action |
| ADM-14 | Retention job: delete images older than the retention period, clear their paths; warn on low disk in `/health` | M4 | §8 | MVP-17 | Test with a 0-day setting deletes files and keeps entry text |
| ADM-15 | Role and access tests across all routes (deny by default) | M4 | §8 | All ADM API tasks | A test enumerates routes and checks guard vs admin access |

---

## Phase 5: Pilot and hardening

**Goal.** Run the system at the gate with guards, fix what they find, and finish the evaluation and report.

**Exit criteria**
- Pilot completed with guard feedback recorded.
- Success criteria S1–S7 (PRD §13) checked and reported.
- Final report, demo video and public AGPL repo ready.

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| PIL-01 | Written college permission received; gate sign put up; short data-protection risk note | M1 | §8 | MVP-50 | Permission on file; sign installed |
| PIL-02 | Mount and aim the gate camera; check character height and angle on real vehicles | M2 + M1 | §9.4 | VID-19 | Characters ≥ ~15–20 px in captured frames |
| PIL-03 | Guard laptop setup: Docker auto-start, worker as a scheduled task, browser kiosk on `/guard`, no sleep, time sync | M4 + M2 | §7 | VID-21 | Laptop reboot brings the whole system back without help |
| PIL-04 | Nightly `pg_dump` backup kept 7 days; restore tested once | M4 | — | PIL-03 | Restore into a fresh DB works |
| PIL-05 | Security checklist: login rate limit, Origin check, upload type/size limits, no stack traces, debug off, secrets only in `.env`, `pip-audit` / `npm audit` clean, Swagger off in pilot | M4 | §8 | Phase 4 | Checklist in `docs/` with every item ticked |
| PIL-06 | Guard quick guide (one page, simple language) and a short training session | M1 + M4 | — | VID-13 | Guards can handle a visitor and a misread unaided |
| PIL-07 | Run the pilot; log issues daily | All | E-7 | PIL-01 to PIL-06 | Pilot days completed; issue log kept |
| PIL-08 | Collect guard feedback (short form/interview) | M1 | E-7, S6 | PIL-07 | Feedback summarised |
| PIL-09 | Real-world accuracy from pilot data: guard corrections as errors, wrong Allows, entries per passage | M1 | S1–S5 | PIL-07 | Pilot results table |
| PIL-10 | Fix pilot issues (priority: wrong Allow, missed entries, guard usability) | All | — | PIL-07 | All high-priority issues closed |
| PIL-11 | Final evaluation extras: two-row slice; *(could)* random vs plate-disjoint split comparison | M1 + M3 | E-8, E-9 | ACC-13 | Tables in the report |
| PIL-12 | Documentation: README, deployment guide, API overview, model cards (data, metrics, version) | M4 + M2 + M3 | — | — | A new person can deploy from the docs |
| PIL-13 | Final report, demo video, viva slides | All | S7 | PIL-09, PIL-11 | Submitted |
| PIL-14 | Publish the repo under AGPL-3.0 with LICENSE; no data, weights or secrets in git | M4 | S7 | — | Public repo checked for secrets and personal data |

---

## Phase 6: Stretch (only if ahead)

| ID | Task | Owner | PRD | Needs | Done when |
|---|---|---|---|---|---|
| STR-01 | Bikes as records only: save readable two-wheeler plates, no alert | M2 + M3 | §11 | Phase 3 | Bike entries saved with type `bike`; not shown as Check |
| STR-02 | Night test under gate lights, reported separately | M1 + M2 | §11 | PIL-02 | Night results table |
| STR-03 | Active-learning round: retrain OCR with exported guard/admin corrections | M3 + M1 | §11 | ADM-10 | Before/after on the locked test set |
| STR-04 | Synthetic Indian plate generator (fonts, layouts, degradations) for extra OCR data | M3 | §11 | ACC-07 | Gain from synthetic data measured |
| STR-05 | Edge device test (Jetson or Raspberry Pi 5 + accelerator) | M2 | §11 | VID-18 | fps and latency table vs laptop |
