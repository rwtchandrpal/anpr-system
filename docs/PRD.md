# PRD: Automatic number plate recognition system for vehicle identification using optical character recognition.

| | |
|---|---|
| **Status** | Draft v0.1, for team review |
| **Date** | 20 Dec 2026 |
| **Team** | 4 members |
| **Duration** | 4 months|
| **Sources** | [Idea overview](study/Gate%20Vehicle%20Entry%20System%20Idea%20Overview.pdf), [research report](../reports/Indian%20number%20plate%20recognition%20system.md), [research notes](../research_notes/Indian%20number%20plate%20recognition%20system/) |

---

## 1. Summary

We will build a automatic number plate recognition system for the campus entry gate that reads a vehicle's number plate from a camera, checks it against the list of registered vehicles, and tells the guard **Allow** or **Check**. Every entry is saved, so the paper register is replaced by a searchable record with reports. For visitors, the plate and time are filled in automatically; the guard only adds the purpose of the visit.

The system **advises; the guard decides**. It never opens a barrier.

Two things make the project more than a plate-reading demo:

1. **The full gate process**: the decision, the visitor entry, the records and the reports.
2. **Measured accuracy on Indian plates**: we fine-tune the models on Indian plates and report accuracy before and after, on a test set kept separate from training.

## 2. Problem

Today the guard decides by looking for a tag on the windscreen:

- **Tagged vehicles** are registered and pass without stopping. They are not written down.
- **Cars and large vehicles without a tag** are stopped. The guard writes the vehicle number, time and destination in a paper register.
- **Bikes** are not stopped or written down.

| Gap today | Effect | What the system does |
|---|---|---|
| Visitor details are handwritten | Waiting at the gate, writing mistakes | Fills plate and time; guard adds purpose only |
| The register is on paper | Finding one vehicle means turning pages | Admin searches by plate or date |
| Tagged vehicles are not recorded | No record of when they entered | Saves their entry without stopping them |
| A tag only shows that a tag exists | A tag moved to another vehicle goes unnoticed | Checks the plate itself against the registered list |
| Paper gives no summary | Busy hours and visitor numbers are unknown | Entry and visitor reports |

Off-the-shelf plate readers do poorly on Indian plates (varied fonts, two-row layouts, many colour schemes, non-standard plates), so reading the plate reliably is part of the problem, not a solved input.

## 3. Goals and non-goals

### Goals

- **G1.** Read plates of cars and large vehicles entering the gate, in daylight, well enough for the guard to rely on the Allow/Check advice.
- **G2.** Show the guard a clear Allow/Check result, with an alert on Check, within a couple of seconds of the vehicle coming into view.
- **G3.** Record every entry (registered and visitor) automatically, with visitor purpose added by the guard.
- **G4.** Let the admin manage registered vehicles, search entries and see reports.
- **G5.** Fine-tune detection and OCR on Indian plates and report accuracy before and after on a fair, separate test set.
- **G6.** Handle the data responsibly: access control, an audit log, limited retention and minimal personal data.

### Non-goals (this project)

| Area | Not in scope |
|---|---|
| Direction | Vehicles leaving; parking counts; time spent inside |
| Cameras | More than one camera at a time |
| Vehicles | Bikes and two-wheelers (stretch only, see §11); vehicles with no readable plate (guard handles them as today) |
| Light | A promise of night-time accuracy (night is not a target; may be noted informally) |
| Hardware | Opening a physical barrier or boom |
| Apps | A mobile app |
| Data | Any lookup of owner details from government databases (VAHAN etc.) or third-party APIs |
| People | Visitor name, phone or ID collection |

## 4. Users

| User | Who | Needs |
|---|---|---|
| **Guard** | Security staff at the gate, using a screen in the cabin | A glanceable Allow/Check result, an alert for Check, a fast visitor form, the ability to fix a misread plate |
| **Admin** | Security office or college administration | Manage the registered vehicle list, search entries, correct records, see reports, manage users |

## 5. How it works at the gate

Registered vehicles still pass without stopping, and visitor entry needs less writing. The diagram shows cars and large vehicles.

**Every car or large vehicle let in leaves a saved entry**

```mermaid
flowchart LR
    A[Car or truck arrives] --> B[Camera reads plate]
    B --> C{Registered?}
    C -->|yes| D[Screen says Allow]
    C -->|no| E[Screen says Check]
    B -->|plate not readable| E
    E --> F[Guard asks purpose]
    D --> G[Entry saved]
    F --> G
    style G fill:#e3ecfa,stroke:#2f6fd0,stroke-width:2px
```

*What happens at the gate, from arrival to saved entry.*

**Scenarios**

- **Registered vehicle.** A teacher's car arrives. The plate matches an active registered vehicle and the screen shows **Allow**. The plate and time are saved with no guard action.
- **Visitor.** An unknown car arrives. The screen shows **Check** and an alert appears. The plate and time are pre-filled; the guard stops the vehicle, asks the purpose, and saves it. If the guard refuses entry, they mark it **Turned away**.
- **Misread or unreadable plate.** The read is low-confidence or fails the Indian plate format, so the screen shows **Check** (the "plate not readable" path) with the plate image and the system's best guess. The guard corrects the plate; if the corrected plate is registered, the entry is saved as a registered entry.
- **Blocked or expired vehicle (should-have).** The plate is registered but the admin has blocked it, or its registration has expired. The screen shows **Check** with a highlighted warning and the reason.
- **Bike (stretch goal, §11).** The bike passes without stopping, as it does today. The system saves its plate and time if the plate is readable, with no alert.

The guard always makes the final decision. The system only advises.

## 6. Functional requirements

Priority: **M** = must have, **S** = should have, **C** = could have.

### 6.1 Plate recognition pipeline

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| R-1 | Accept a single vehicle photo and return the plate text, confidence and plate box | M | 1 |
| R-2 | Detect the plate with a detector fine-tuned on Indian plates | M | 1 |
| R-3 | Read the plate with an OCR model fine-tuned on Indian plate crops, including two-row plates | M | 1 |
| R-4 | Normalise text (uppercase, remove spaces, hyphens, `IND`) and validate it against Indian plate grammar (standard state/RTO format and BH series) | M | 1 |
| R-5 | Correct look-alike characters by position (e.g. O→0 in digit slots) and keep the raw read, the corrected read and the list of changes; never correct silently | M | 1 |
| R-6 | Mark a read as low-confidence when confidence is below a configurable threshold or the format is invalid | M | 1 |
| R-7 | Process recorded video: track each vehicle across frames and produce **one** entry per vehicle | M | 2 |
| R-8 | Combine reads from the best 3–5 frames per vehicle (character-level voting) | M | 2 |
| R-9 | Process a live camera feed (webcam or IP camera over RTSP) in near real time on a CPU laptop, always using the latest frame | M | 2 |
| R-10 | Ignore the same plate re-appearing within a configurable window (e.g. 2 minutes) so one passage is one entry | M | 2 |
| R-11 | Straighten skewed plate crops (perspective rectification) before OCR | S | 1–2 |
| R-12 | Grammar-constrained decoding using the OCR model's top candidates instead of only post-hoc correction | C | 2 |

### 6.2 Guard screen

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| G-1 | Show each new vehicle with a large **Allow** (green) or **Check** (amber/red) result, the plate text, the plate crop and the time | M | 1 (photo) / 2 (live) |
| G-2 | Play a sound and show a visual alert on **Check** | M | 2 |
| G-3 | Visitor form with plate and time pre-filled; guard enters **purpose** only (pick from a list such as *Admission office, Department visit, Delivery, Event, Other* plus free text) | M | 1 |
| G-4 | Let the guard edit a misread plate; re-check the corrected plate against the registry | M | 1 |
| G-5 | Let the guard record the outcome: **Allowed** or **Turned away**; a Check left unhandled for a set time (default 10 minutes) is marked **Unresolved** | M | 1 |
| G-6 | Show a short list of today's recent entries | S | 2 |
| G-7 | Manual entry for a vehicle with no readable plate (plate typed by the guard) | S | 2 |
| G-8 | Update in real time without refreshing (server push) | M | 2 |
| G-9 | Keep working with a clear "camera offline" warning if the feed drops; never show a stale result as current | M | 2 |

### 6.3 Admin

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| A-1 | Add, edit and deactivate registered vehicles: plate, owner name, category (staff / student / other), department, optional valid-until date, notes | M | 1 |
| A-2 | Import registered vehicles from CSV/Excel, with a preview and per-row error report (invalid plate, duplicate) | M | 1 |
| A-3 | Mark a vehicle as **blocked** with a reason | S | 2 |
| A-4 | Search entries by plate (exact, partial, and fuzzy for misreads), date range, type (registered / visitor) and outcome | M | 2 |
| A-5 | View an entry with its plate crop, raw and corrected read, confidence, and who changed what | M | 2 |
| A-6 | Correct an entry's plate; every correction is kept in the audit log and can be exported as a training sample | S | 2 |
| A-7 | Reports: entries per day, entries per hour (busy hours), registered vs visitor counts, visitor purposes; filter by date range | M | 2 |
| A-8 | Export search results and reports to CSV | S | 2 |
| A-9 | Manage user accounts (guard / admin) | M | 1 |
| A-10 | Settings: confidence threshold, duplicate window, image retention days, unresolved-Check time | S | 2 |

### 6.4 Evaluation (part of the deliverable)

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| E-1 | Build a labelled Indian plate dataset from public datasets plus our own gate photos, with exact plate text and a one-row / two-row flag | M | 1 |
| E-2 | Split data **by plate** so no vehicle appears in both training and test; keep a locked test set of our own gate images from separate days | M | 1 |
| E-3 | Report baseline (pretrained, zero-shot) vs fine-tuned results for detection and OCR | M | 1 |
| E-4 | Report on video: per-frame vs per-vehicle accuracy, and the gain from multi-frame voting | M | 2 |
| E-5 | Report the gain from grammar correction, and the three-way outcome: correct read / wrong read / sent to Check | M | 2 |
| E-6 | Report latency per stage and frames per second on a CPU laptop | M | 2 |
| E-7 | Pilot at the gate with guards; collect their feedback | M | 2 |
| E-8 | Report two-row plates as a separate slice | S | 2 |
| E-9 | Show how much a random split would overstate accuracy compared with a plate-disjoint split | C | 2 |

**Metrics.** Detection: precision, recall, mAP@0.5. OCR: exact plate match and character error rate (CER), measured on ground-truth crops and on detector crops. End to end: exact plate match per vehicle. Decision: rate of **wrong Allow** (a non-registered vehicle shown as Allow), which is the most serious error.

## 7. Non-functional requirements

| Area | Requirement |
|---|---|
| Latency | Single photo: result in ≤ 2 s on a CPU laptop. Live: Allow/Check shown within ~2 s of the plate being readable |
| Throughput | One camera at ≥ 5 processed frames per second on a CPU laptop (ONNX Runtime / OpenVINO) |
| Safety of advice | Wrong Allow should be rare: a low-confidence or invalid read always gives **Check**, never Allow. Failures (camera, model, database) fail to **Check**, not Allow |
| Availability | Runs on the college LAN without internet |
| Usability | Guard screen readable from ~1 m; one result per screen; Allow/Check distinguishable by colour **and** text/icon; visitor entry in ≤ 3 taps/clicks |
| Data integrity | Raw OCR output is never overwritten; corrections are new records in the audit log; one entry per vehicle passage |
| Maintainability | Model version stored with every entry; all dependencies pinned; database, API and web app start with one Docker Compose command |
| Browser | Latest Chrome/Edge on a laptop or desktop at the gate |

## 8. Privacy, security and legal

The plate, time and image together are personal data, so we design for India's DPDP Act from the start.

- **Minimal data**: visitors give purpose only. Owner details exist only for vehicles the college registers itself, entered by the admin.
- **No government data**: no VAHAN or third-party owner lookups.
- **Access control**: two roles (guard, admin), checked on the server for every request. Guards see live and today's entries only; admins see history and reports.
- **Passwords**: hashed with Argon2id; secure session cookies; login rate limiting.
- **Audit log**: logins, searches, image views, corrections and exports, kept for 1 year.
- **Retention**: plate images deleted after a configurable period (default 30 days, to be agreed with the college); entry records kept as text.
- **Images**: stored outside any public folder and served only to logged-in users; camera aimed at bumper height to limit faces.
- **Transparency**: a sign at the gate saying ANPR is in use, why, how long data is kept and whom to contact.
- **Permission**: written permission from the college before recording at the gate; a short data-protection risk note in the final report.
- **Secrets**: kept in `.env`, never committed; repo checked with `pip-audit` / `npm audit` in CI.

## 9. Technical approach

### 9.1 Architecture

A modular monolith with a separate inference worker, all running on one laptop in the guard cabin for the pilot. Details in [architecture.md](architecture.md).

```mermaid
flowchart LR
    CAM[Camera / video file] --> W[Inference worker<br/>detect → track → rectify → OCR<br/>→ grammar → vote]
    W --> API[FastAPI backend]
    PH[Single photo upload] --> API
    API <--> DB[(PostgreSQL)]
    API --> FS[Image store<br/>outside web root]
    API -- server push --> GUI[Guard screen]
    API <--> ADM[Admin dashboard]
```

- **`anpr_core`**: a Python package with the recognition pipeline, used by both the worker and the API (for single-photo mode).
- **Inference worker**: reads the camera or video, runs the pipeline, writes one entry per vehicle through the API.
- **Backend**: authentication (session cookie), REST API, the Allow/Check decision, server push (SSE) to the guard screen. It also runs the pipeline directly for single-photo mode.
- **Frontend**: one React app with a guard view and an admin view.

### 9.2 Stack

| Layer | Choice |
|---|---|
| Language | Python 3.12 (backend, ML); TypeScript (frontend) |
| Vision | OpenCV 4.x |
| Plate detector | Ultralytics YOLO (nano/small), fine-tuned on Indian plates (AGPL-3.0; repo is public under AGPL) |
| Tracking | Ultralytics built-in tracker (ByteTrack), config pinned |
| OCR | fast-plate-ocr or PaddleOCR recognition model behind a common interface, chosen after the Phase 1 baseline; fine-tuned on Indian crops incl. two-row; Tesseract / EasyOCR as baselines only |
| Inference runtime | ONNX Runtime; OpenVINO on Intel CPUs |
| Backend | FastAPI, SQLAlchemy 2, Alembic |
| Database | PostgreSQL 16 with `pg_trgm` for fuzzy plate search |
| Frontend | React + Vite + TypeScript, MUI, React Router, TanStack Query, Recharts |
| Labelling | CVAT or Label Studio |
| Training | Kaggle / Colab free GPUs |
| Ops | Docker Compose; Caddy for HTTPS on the LAN; GitHub Actions (lint, tests, `pip-audit`, `npm audit`) |

### 9.3 Core data

Summary only; full schema, API and deployment design are in [architecture.md](architecture.md).

| Table | Purpose |
|---|---|
| `users`, `sessions` | Guard and admin accounts, roles, login sessions |
| `registered_vehicles` | Plate (normalised, unique), owner name, category, department, valid-until, status (active / inactive / blocked), notes |
| `entries` | One row per vehicle passage: time, plate crop path, raw / auto-corrected / guard-corrected plate, confidence, format valid, frames used, model version, per-stage latency, decision (Allow / Check) and reason, outcome (auto-allowed / pending / allowed / turned away / unresolved), type (registered / visitor / unknown), visitor purpose, link to registered vehicle |
| `visit_purposes` | Pick-list of visitor purposes (the chosen purpose is stored on the entry) |
| `audit_log` | Who did what, when, with before/after values |
| `cameras` | The gate camera and its last heartbeat (for the offline warning) |
| `settings` | Thresholds, duplicate window, retention days |

### 9.4 Hardware

- **Development and demo**: team laptops (i5 / Ryzen 5, 16 GB RAM preferred), CPU-only inference.
- **Camera**: a USB webcam or phone for the lab; for the gate, one 2–4 MP IP camera with a narrow view of the lane, mounted within ~30° of straight-on, so characters are at least ~15–20 px tall.
- **Guard-cabin laptop**: runs the whole system (database, API, worker) and shows the guard screen in a full-screen browser. The admin opens the dashboard from another PC on the college LAN.

## 10. Milestones

### Phase 1: single-photo system (months 1–2, weeks 1–8)

Phase 1 has two steps: first an **MVP** that runs the whole flow on **pretrained** models, then **fine-tuning** on Indian plates with the before/after evaluation. Tasks are listed in the [implementation plan](implementation-plan.md) (its *MVP* and *Accuracy* phases).

**MVP milestone (end of week 4):** upload a photo of a car at the gate → plate is read by pretrained models → screen shows Allow or Check against the registered list → guard can fix the plate or add a visitor's purpose → entry is saved. Admin manages registered vehicles and users.

**Exit criterion (end of week 8):** the same flow runs on fine-tuned Indian-plate models, and the baseline vs fine-tuned accuracy table on the locked test set exists.

| Weeks | Work |
|---|---|
| 1–2 | Pipeline interfaces; pretrained detector and OCR adapters; plate format check; database schema, login, users. In parallel: college permission request, labelling guidelines, labelling tool, public datasets, start photographing vehicles at the gate |
| 3–4 | Single-photo pipeline and API; Allow/Check decision; entries API; guard screen (photo mode) with plate correction and visitor form; registered-vehicle CRUD + CSV import; **MVP demo**. Labelling starts |
| 5–6 | Finish labelling; plate-disjoint splits and locked test set; evaluation scripts; zero-shot baselines for detection and OCR; fine-tune detector and OCR candidates; look-alike character correction |
| 7–8 | Choose the OCR model; set the confidence threshold; rectification if it helps; switch the app to fine-tuned models; before/after accuracy report; bug fixing; **Phase 1 review** |

### Phase 2: video, live camera and full workflow (months 3–4, weeks 9–17)

Covers the implementation plan's *Video and live camera*, *Admin and reports* and *Pilot and hardening* phases.

**Exit criterion:** live camera at the gate drives the guard screen in real time; admin can search entries and see reports; pilot with guards done; full evaluation written up.

| Weeks | Work |
|---|---|
| 9–10 | Inference worker on recorded gate video: tracking, best-frame selection, multi-frame voting, one entry per vehicle; duplicate window |
| 11–12 | Live camera (RTSP / webcam) with latest-frame reading; server push to guard screen; alert sound; camera-offline handling |
| 13–14 | Admin search (exact/partial/fuzzy), entry detail, corrections + audit log, reports; ONNX/OpenVINO speed-up; **feature freeze at end of week 14** |
| 15–16 | Gate pilot with guards; collect feedback; video and voting experiments; latency study |
| 17 | Final report, demo video, documentation, viva preparation |

## 11. Stretch goals (only if ahead of schedule)

- Bikes as records only: save readable two-wheeler plates with no alert.
- Night-time test under gate lights, reported separately.
- Retraining the OCR with guard/admin corrections (active learning round).
- Synthetic Indian plate generator for extra training data.
- Edge device test (e.g. Jetson or Raspberry Pi 5 with accelerator).

## 12. Team roles (proposal)

| Member | Owns | Supports |
|---|---|---|
| **M1: Data and evaluation** | Permissions, data collection and labelling plan, plate-disjoint splits, locked test set, evaluation scripts and results chapter | Admin reports UI |
| **M2: Detection and video** | Plate detector baselines and fine-tuning, rectification, tracking, worker, live camera, latency/ONNX | Camera setup at the gate |
| **M3: OCR and Indian grammar** | OCR baselines and fine-tuning, two-row plates, grammar validation and correction, multi-frame voting | Labelling |
| **M4: Backend and web app** | FastAPI, PostgreSQL schema, auth and roles, decision logic, server push, guard screen and admin dashboard, Docker | Privacy and security checklist |

Everyone labels data in weeks 2–4.

## 13. Success criteria

Targets below are **proposals**; we confirm them after the Phase 1 baseline.

| # | Criterion | Target |
|---|---|---|
| S1 | Fine-tuned end-to-end exact plate match on the locked daytime test set (cars and large vehicles) | ≥ 85%, and clearly above the pretrained baseline |
| S2 | Wrong Allow on the pilot / test video | 0 observed; every low-confidence read goes to Check |
| S3 | Live latency from readable plate to Allow/Check on screen | ≤ 2 s on a CPU laptop |
| S4 | Entries saved per vehicle passage in the pilot | exactly 1 (no duplicates, no misses for readable plates) |
| S5 | Visitor entry time for the guard | ≤ 15 s from alert to saved entry |
| S6 | Guard feedback from the pilot | Guards prefer it to the paper register for visitors |
| S7 | Deliverables | Working demo, before/after accuracy report, public AGPL repo, final report |

## 14. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Not enough labelled Indian plate data | High | High | Start collecting in week 1; combine public datasets; everyone labels |
| College permission for gate recording is late | Medium | High | Request in week 1; use volunteers' vehicles on campus and public datasets meanwhile |
| Camera can't get enough pixels on the plate | Medium | High | Test mounting points with a phone early; narrow view of one lane |
| CPU too slow for live video | Medium | Medium | ONNX/OpenVINO, region of interest, process every few frames, OCR only on best crops; fall back to recorded video for the demo |
| Two-row plates read poorly | Medium | Medium | Oversample in training; report as a separate slice |
| Inflated accuracy from data leakage | High if ignored | High | Plate-disjoint splits; locked test set from separate days |
| 4-month timeline slips | Medium | High | The week-4 MVP and Phase 1 are each complete deliverables on their own; feature freeze at week 14; stretch goals are optional |
| Personal data leak | Low | High | Roles, audit log, retention, no public image folder |

## 15. Open questions

1. How long should plate images and entry records be kept? (Default proposed: images 30 days; entries for the project duration.)
2. Can a laptop stay in the guard cabin, with power and a LAN connection?
3. Will the college fund an IP camera, or do we use a team member's device?
4. Which visitor purposes should be in the pick-list?
5. What happens to a registered vehicle whose valid-until date has passed: Check, or Allow with a warning? (Default until decided: Check.)
6. Do reports need PDF export, or is CSV enough?
7. Who in the college is the contact for permissions and the gate sign?
