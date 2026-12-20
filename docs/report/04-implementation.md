<div align="right">Chapter 4</div>

---

<div align="center">

# IMPLEMENTATION

</div>

## 4.1 Timeline Chart

The project followed an **iterative and incremental** SDLC model over 17 weeks. The team first delivered a minimum viable product (MVP) in which the whole gate flow worked for a single photograph with pretrained models, then extended it in increments: accuracy, video and live camera, administration and reports, and hardening. Each increment ended with a working system checked by automated tests in continuous integration, and each commit names its task in the implementation plan (for example `MVP-16`). The four members owned separate areas (data and evaluation, detection and video, OCR and grammar, backend and web application), as shown in Figure 2.

<div align="center"><b>Figure 2: Gantt Chart of Project Phases</b></div>

| Phase / Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Requirement analysis and planning | ■ | ■ | | | | | | | | | | | | | | | |
| System and database design | ■ | ■ | ■ | | | | | | | | | | | | | | |
| Recognition core (pretrained models, grammar v1) | ■ | ■ | ■ | ■ | | | | | | | | | | | | | |
| Backend core (auth, registry, decision, entries) | | ■ | ■ | ■ | | | | | | | | | | | | | |
| Frontend: guard screen and admin (MVP) | | | ■ | ■ | | | | | | | | | | | | | |
| Data collection and labelling | | ■ | ■ | ■ | ■ | ■ | | | | | | | | | | | |
| Evaluation harness, grammar v2, fine-tuning | | | | | ■ | ■ | ■ | ■ | | | | | | | | | |
| Video worker, tracking, voting | | | | | | | | | ■ | ■ | | | | | | | |
| Live camera, SSE, alerts, HTTPS | | | | | | | | | | | ■ | ■ | | | | | |
| Admin search, reports, settings, audit | | | | | | | | | | | | | ■ | ■ | | | |
| Hardening, deployment scripts, pilot | | | | | | | | | | | | | | | ■ | ■ | |
| Testing (continuous, in CI) | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ |
| Documentation and report | | | | | | | | | | | | | | | | ■ | ■ |

*[VERIFY: adjust the bars to the dates on which each phase actually took place.]*

**Weeks 1–2:** requirements with identifiers, architecture, database schema and the `Detector` and `Recognizer` interfaces; permission requested to photograph vehicles at the gate. *[VERIFY: permission status.]* **Weeks 3–4 (MVP):** model adapters, grammar, the `read_plate` pipeline, database, authentication, decision service, APIs and first guard and admin pages; a guard could upload a photo, see Allow or Check, correct the plate or add a purpose. **Weeks 5–8 (accuracy):** plate-disjoint split, evaluation harness, grammar v2, dataset survey, labelling and fine-tuning. **Weeks 9–12 (video):** worker with tracker, best-crop buffer, voting and offline queue; Server-Sent Events, alerts, camera status and HTTPS. **Weeks 13–14 (admin):** fuzzy search, suggestions, entry detail, reports, CSV export, settings, audit viewer and image retention; feature freeze. **Weeks 15–17 (hardening):** security checklist, deployment scripts, guard guide, speed benchmark and report.

## 4.2 System Design

### 4.2.1 System Architecture

The system is a **modular monolith with one separate inference worker**: with one camera and a four-person team, a single API process is easier to run and debug than microservices. Figure 3 shows the components, all running on one laptop in the guard cabin.

![High-level system architecture](figures/fig3.png)

<div align="center"><b>Figure 3: High-Level System Architecture</b></div>

`anpr_core` holds detection, OCR, grammar, crop scoring and voting, with no web or database code; the API, the worker and the evaluation scripts share it, so the demonstrated system and the reported accuracy run the same code. `gate_api` keeps routers thin and puts rules in service modules that are tested without HTTP. The **decision lives only in the backend**: neither the worker nor the user interface decides, and a guard's correction re-runs the same rule.

### 4.2.2 Recognition Pipeline

Figure 4 shows the stages that turn an image into a plate read.

![Stages of the recognition pipeline](figures/fig4.png)

<div align="center"><b>Figure 4: Stages of the Recognition Pipeline</b></div>

The detector and recogniser are Python `Protocol` interfaces, so a fine-tuned model is added through `models/manifest.json` without changing the pipeline. For a photograph, `read_plate` reads up to three plates and prefers a valid format, then the highest confidence; for video, `read_track` reads the best crops of one vehicle in a batch, votes and applies the grammar.

**Plate grammar.** The normalised string is tried against the BH pattern (`YY BH NNNN X(X)`, no I or O) and then the standard pattern (state code from a data table, 1–2 digit RTO, 0–3 letters, 1–4 digits). If it does not fit, look-alikes are corrected by position (in digit positions `O/D/Q → 0`, `I/L → 1`, `Z → 2`, `S → 5`, `G → 6`, `B → 8`, and the reverse in letter positions). At most two corrections are made, an ambiguous read is left uncorrected (and goes to Check), each correction lowers the confidence by 0.05, and every change is recorded (for example `pos5:O->0`) without overwriting the raw read.

**Voting.** The worker keeps the best K crops of each vehicle; the most common length wins and each position takes the character with the highest summed confidence, divided by the number of reads. Three reads agreeing at 0.9 give 0.9, but two of three agreeing give at most 0.6, below the 0.80 threshold, so the result is Check.

### 4.2.3 Database Design

The PostgreSQL 16 schema is created by three versioned Alembic migrations; times are stored in UTC and shown in Indian Standard Time. Figure 5 shows the relationships and Table 3 the main constraints.

```mermaid
erDiagram
    direction LR
    users ||--o{ sessions : has
    users ||--o{ audit_log : performs
    users ||--o{ entries : resolves
    registered_vehicles ||--o{ entries : "matched by"
    registered_vehicles ||--o{ entries : "suggested for"
    visit_purposes ||--o{ entries : "chosen for"
    cameras ||--o{ entries : captures
    users {
        bigint id PK
        text username UK
        text password_hash
        text role
        bool is_active
    }
    registered_vehicles {
        bigint id PK
        text plate UK
        text owner_name
        text category
        date valid_until
        text status
    }
    entries {
        bigint id PK
        timestamptz captured_at
        text plate_raw
        text plate_guard_corrected
        text plate
        text decision
        text outcome
        text model_version
    }
    visit_purposes {
        int id PK
        text label UK
    }
    cameras {
        int id PK
        timestamptz last_heartbeat_at
    }
```

<div align="center"><b>Figure 5: Entity-Relationship Diagram</b></div>

<div align="center"><b>Table 3: Database Tables, Columns, and Constraints</b></div>

| Table | Main constraints and notes |
|---|---|
| `users` | Unique `username`; `role` is `guard` or `admin`; Argon2id password hash |
| `sessions` | `id` is the SHA-256 hash of the cookie token; 12-hour idle and 7-day absolute expiry |
| `registered_vehicles` | Normalised, unique `plate`; category staff, student or other; status active, inactive or blocked; trigram index |
| `entries` | One row per passage; raw, auto-corrected and guard-corrected plates kept separately, with the generated `plate` taking the latest; unique `track_key` for idempotent worker posts; decision, reason, outcome, purpose, crop path and `model_version` |
| `visit_purposes`, `cameras` | Purposes are hidden, never deleted; a camera is offline after 15 seconds without a heartbeat |
| `audit_log`, `settings` | Append-only log with before and after values; threshold 0.80, duplicate window 120 s, retention 30 days |

### 4.2.4 Workflow and Decision Logic

Figure 6 shows how a vehicle passage moves from the camera to a saved entry, including the decision implemented in `gate_api.services.decision`.

![Vehicle passage workflow and decision flowchart](figures/fig6.png)

<div align="center"><b>Figure 6: Vehicle Passage Workflow and Allow/Check Decision Flowchart</b></div>

A plate typed or corrected by the guard skips the format and confidence checks but still needs an exact match with an active vehicle to become Allow. Any exception is saved as Check `SYSTEM_ERROR`. Table 4 lists the reasons.

<div align="center"><b>Table 4: Decision Reasons and Their Meaning</b></div>

| Reason | Result | Meaning |
|---|---|---|
| `REGISTERED` | Allow | Exact, confident, valid match with an active, unexpired registered vehicle |
| `UNREADABLE` | Check | No plate found or no text read |
| `INVALID_FORMAT` | Check | Text does not fit the standard or BH format |
| `LOW_CONFIDENCE` | Check | Confidence below the threshold (default 0.80) |
| `NOT_REGISTERED` | Check | Valid plate not in the registered list (visitor) |
| `BLOCKED` | Check | Vehicle blocked by the admin, with a reason |
| `INACTIVE` | Check | Registration deactivated |
| `EXPIRED` | Check | `valid_until` date has passed |
| `SYSTEM_ERROR` | Check | Any internal failure (fail to Check) |

### 4.2.5 API Design

The REST API under `/api` is summarised in Table 5. Every route checks the role on the server and denies by default; only login and health are public, and a test enumerates all routes to enforce this.

<div align="center"><b>Table 5: API Route Groups</b></div>

| Route group | Path | Role | Purpose |
|---|---|---|---|
| Health, authentication | `/health`, `/auth` | Public | Status; session login and logout |
| Users, settings, audit | `/users`, `/settings`, `/audit` | Admin | Accounts, runtime settings, audit log |
| Vehicles | `/vehicles` | Admin | CRUD, block, CSV/Excel import with preview |
| Recognition | `/recognitions` | Guard | Upload a photo, recognise, decide, save |
| Entries | `/entries` | Guard / Admin | List (guard: today only), correct, resolve, manual entry, crop image, CSV |
| Purposes, reports | `/purposes`, `/reports` | Guard / Admin | Purpose pick-list; reports for a date range |
| Live events | `/events/stream`, `/cameras` | Guard | SSE stream and camera status |
| Worker | `/worker` | Worker token | One read per vehicle; heartbeat |

### 4.2.6 Project Directory Structure

The repository holds three Python packages, the frontend and supporting folders (Figure 7).

```text
anpr-system/
├── core/        anpr_core: types, models, detect/, ocr/, grammar/, quality, vote, pipeline
├── backend/     gate_api: alembic/ migrations; routers/, services/, models/, schemas/
├── worker/      gate_worker: capture, tracker, client, bench
├── frontend/    React + Vite + TypeScript: guard page, admin pages, components
├── eval/        split.py, run.py, metrics.py (evaluation harness)
├── ml/          model notes, download and demo scripts
├── deploy/, scripts/    Caddyfile; laptop setup, backup and restore scripts
├── docs/        PRD, architecture, plan, deployment and guard guides
└── data/, models/, media/    git-ignored: datasets, weights, plate crops
```

<div align="center"><b>Figure 7: Project Directory Structure</b></div>

## 4.3 Use Case Design

Figure 8 shows the three actors and their main use cases. The Admin also performs every Guard use case; those links are left out for clarity.

![UML use case diagram](figures/fig8.png)

<div align="center"><b>Figure 8: UML Use Case Diagram</b></div>

The **guard** sees each Allow or Check card on the live view; on Check an alert sounds and the guard corrects the plate or records the visitor's purpose and outcome, adds a manual entry if the camera missed a vehicle, or uploads a photo, and sees only today's entries. The **admin** also manages vehicles (one by one or by previewed import), searches and corrects entries, views reports, manages users, purposes and settings, and reviews the audit log. The **worker** authenticates with a secret token and can only post reads and heartbeats.

## 4.4 Recognition Engine, Security and Deployment

### 4.4.1 Models and Inference

The MVP uses two pretrained models, downloaded by `ml/scripts/get_models.py`, which checks pinned SHA-256 hashes: the detector `yolo-v9-t-384-license-plate-end2end` from open-image-models [28] (`det-oim-yolov9t384-v1`, YOLOv9-tiny, 384-pixel input, NMS inside the ONNX graph), and the OCR `cct-xs-v2-global-model` from fast-plate-ocr [29] (`ocr-fpo-cctxs-v2`, 10 character slots, 64 × 128 input; the v1 model has only 9 slots, too few for a plate such as `MH12AB1234`). Both run on the CPU through ONNX Runtime, and every entry stores the combined `model_version`, so results can always be traced to their models.

### 4.4.2 Video Worker

A background thread keeps only the newest frame, so processing never falls behind an RTSP stream. Detection runs on every third frame (configurable) in an optional region of interest; a ByteTrack-style IoU tracker ends a track after 10 unmatched frames. A track is read when it has K good crops, when it is lost, or 1.5 seconds after first sighting, keeping results under the 2-second target. Each post carries a unique `track_key`, so a retry cannot create a second entry, and reads are queued in memory while the API is unreachable.

### 4.4.3 Security Architecture

Plate numbers, times and images are personal data, so security was designed in from the start (Table 6).

<div align="center"><b>Table 6: Security Controls</b></div>

| Concern | Implementation |
|---|---|
| Passwords and logins | Argon2id hashes; 5 failures per username or 20 per IP in 15 minutes gives HTTP 429 |
| Sessions and cross-site requests | Random 256-bit token in an `HttpOnly; Secure; SameSite=Strict` cookie, only its hash stored; `Origin` check on every write |
| Authorisation | Role checked on the server for every route, deny by default; guards see only today's entries |
| Worker | Long random token compared in constant time, accepted only on `/worker/*` |
| Transport and input | HTTPS through Caddy with security headers; Pydantic validation, ORM queries, upload size and type limits, formula-safe CSV export |
| Images and audit | Random names outside the web root, served only to logged-in users, deleted after 30 days; logins, searches, image views, corrections, imports, exports and settings changes audited |
| Secrets and privacy | Secrets only in a git-ignored `.env`; dependency audits in CI; no VAHAN or other external lookups |

### 4.4.4 Deployment Topology

The whole system runs on one Windows laptop in the guard cabin (Figure 9). PostgreSQL, the API and Caddy run in Docker Compose; the worker runs natively because Docker Desktop on Windows cannot pass a USB webcam into a container. The guard screen is a full-screen Edge kiosk on the same laptop, and the admin connects over the college LAN.

![Deployment topology on the guard-cabin laptop](figures/fig9.png)

<div align="center"><b>Figure 9: Deployment Topology on the Guard-Cabin Laptop</b></div>

A setup script registers tasks that start and restart the worker, open the kiosk, disable sleep, synchronise the clock and run a nightly `pg_dump` backup kept for seven days; a restore script restores into a new database by default, so backups can be tested safely.

### 4.4.5 Source Code Repository

The source code, documentation and deployment scripts are in a GitHub repository under the AGPL-3.0-or-later licence:

**https://github.com/rwtchandrpal/anpr-system**

*[VERIFY: the repository is public, or state that access is given on request.]* Datasets, model weights, plate images and secrets are deliberately excluded from the repository.
