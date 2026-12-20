<div align="right">Chapter 4</div>

---

<div align="center">

# IMPLEMENTATION

</div>

## 4.1 Timeline Chart

The project followed an **iterative and incremental** SDLC model over a four-month period (17 weeks). Instead of building every feature before testing any of them, the team first delivered a minimum viable product (MVP) in which the whole gate flow worked for a single photograph using pretrained models, and then extended it in increments: accuracy work, video and live camera, administration and reports, and finally hardening and pilot preparation. Each increment ended with a working, demonstrable system, and every change was checked by automated tests in continuous integration before it was committed. Tasks were tracked in an implementation plan with identifiers (for example `MVP-16` for the decision service), and each commit names the task it completes.

The four team members owned separate areas so that work could proceed in parallel: data and evaluation, detection and video, OCR and Indian grammar, and backend and web application. Figure 2 shows the overlapping phases.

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

**Weeks 1–2.** Requirements were collected from the guards' current procedure and written as a requirements document with identifiers (R-1, G-3, A-4, …). The architecture, database schema and interfaces between components were designed. The pipeline types and the `Detector` and `Recognizer` interfaces were defined, and a request was made to the college for permission to photograph vehicles at the gate. *[VERIFY: permission status.]*

**Weeks 3–4 (MVP).** Pretrained detector and OCR adapters, the plate grammar, the `read_plate` pipeline, the database with migrations, authentication, the decision service, the entries and vehicles APIs and the first guard and admin pages were built. At the end of week 4 a guard could upload a photograph, see Allow or Check, correct the plate or add a visitor purpose, and the entry was saved.

**Weeks 5–8 (accuracy).** The plate-disjoint data split script, the evaluation harness and position-aware look-alike correction (grammar v2) were implemented. Public Indian datasets were surveyed for licences, and the NPDS dataset was downloaded and checked. Labelling and fine-tuning run in this phase.

**Weeks 9–12 (video and live camera).** The worker was built with a latest-frame reader, a ByteTrack-style tracker, a best-crop buffer, character voting and an offline queue. The API gained worker routes, a duplicate window, Server-Sent Events, camera status and the unresolved-Check job. The guard screen became live, with an alert sound, a camera-offline banner and manual entry, and Caddy was added for HTTPS.

**Weeks 13–14 (admin and reports).** Trigram-based fuzzy search, near-match suggestions, the entry detail drawer, reports with charts, CSV export, settings, purposes management, the audit log viewer and the image retention job were added. Features were frozen at the end of week 14.

**Weeks 15–17 (hardening).** The security checklist was completed, deployment scripts for the gate laptop (auto-start, kiosk browser, backup and restore) and the guard guide were written, the processing-speed benchmark was run, and the report was prepared.

## 4.2 System Design

### 4.2.1 System Architecture

The system is a **modular monolith with one separate inference worker**. With one camera and a four-person team, a single API process is easier to run, debug and demonstrate than a set of microservices. Figure 3 shows the components, all of which run on one laptop in the guard cabin.

```mermaid
flowchart LR
    subgraph Laptop[Guard-cabin laptop]
        CAM[Camera<br/>USB / RTSP / video file] --> W
        subgraph W[gate_worker]
            CAP[Latest-frame reader] --> DET[Detect + track]
            DET --> BUF[Best-crop buffer]
            BUF --> REC[OCR + vote + grammar]
        end
        REC -->|POST /api/worker/entries| API
        subgraph API[gate_api - FastAPI]
            R[Routers] --> S[Services: decision, entries,<br/>search, reports, audit, events]
            CORE[anpr_core<br/>single-photo mode] --- R
        end
        S <--> DB[(PostgreSQL)]
        S <--> FS[media/ folder<br/>plate crops]
        PX[Caddy<br/>HTTPS + built frontend] --> API
        GB[Guard browser] <-->|HTTPS + SSE| PX
    end
    AB[Admin browser on LAN] <-->|HTTPS| PX
```

<div align="center"><b>Figure 3: High-Level System Architecture</b></div>

The main components are:

- **`anpr_core`** (Python package): plate detection, OCR, Indian plate grammar, crop quality scoring, voting and model loading. It contains no web or database code, and is shared by the API (single photo), the worker (video) and the evaluation scripts, so the demonstrated system and the reported accuracy run the same code.
- **`gate_api`** (FastAPI): authentication and roles, registered vehicles, entries, the Allow/Check decision, search, reports, the live event stream, the audit log, image serving and background jobs. Routers are kept thin; rules live in service modules so they can be tested without HTTP.
- **`gate_worker`**: reads the camera or a video file, tracks vehicles, reads each vehicle once and posts the result to the API, and sends a heartbeat every 5 seconds.
- **Frontend**: one React application with a guard view and an admin view, selected by the user's role.
- **PostgreSQL** is the system of record, and **Caddy** provides HTTPS on the LAN, serves the built frontend and forwards `/api` requests to the backend.

The **decision lives only in the backend**. Neither the worker nor the user interface decides Allow or Check; a guard's correction re-runs the same backend rule.

### 4.2.2 Recognition Pipeline

Figure 4 shows the stages that turn an image into a plate read.

```mermaid
flowchart LR
    I[Image or frame] --> D[Plate detector<br/>YOLOv9-t, ONNX]
    D --> C[Crop + 6% padding<br/>up to 3 plates]
    C --> O[OCR recogniser<br/>CCT-XS, batched]
    O --> N[Normalise<br/>uppercase, drop spaces,<br/>hyphens, IND]
    N --> G[Indian grammar<br/>validate + position-aware<br/>correction]
    G --> P[PlateRead<br/>raw, normalised, corrected,<br/>confidence, model version,<br/>per-stage latency]
```

<div align="center"><b>Figure 4: Stages of the Recognition Pipeline</b></div>

The detector and recogniser are Python `Protocol` interfaces, so a fine-tuned model is added as a new implementation and selected through `models/manifest.json` without changing the pipeline. For a photograph, `read_plate` reads up to three detected plates and chooses the one with a valid format, then the highest combined detector and OCR confidence. For video, `read_track` takes the best crops of one tracked vehicle, reads them in one batch, combines them by voting and then applies the grammar.

**Plate grammar.** After normalisation, the string is tried first against the BH pattern (`YY BH NNNN X(X)`, letters excluding I and O) and then against the standard pattern (two-letter state code from a data table, 1–2 digit RTO code, 0–3 series letters, 1–4 digit number). If the read does not fit, look-alike characters are corrected according to position: in digit positions `O/D/Q → 0`, `I/L → 1`, `Z → 2`, `S → 5`, `G → 6`, `B → 8`, and the reverse in letter positions. To avoid over-correction, at most two corrections are allowed, a read that fits two different plates equally well is left uncorrected (and so goes to Check), and each correction lowers the confidence by 0.05. Every change is recorded in the form `pos5:O->0`, and the raw read is never overwritten.

**Voting.** For each vehicle, the worker keeps the best K crops (by sharpness, size and angle). Their reads are normalised, the most common length wins, and at each character position the character with the highest summed confidence wins. A character's voted confidence is its summed confidence divided by the number of reads, so any disagreement lowers it: three reads that agree at 0.9 give 0.9, while two of three agreeing give at most 0.6, which is below the default threshold of 0.80 and therefore results in Check.

### 4.2.3 Database Design

The database uses PostgreSQL 16, and its schema is created by three versioned Alembic migrations (core tables, cameras and trigram search). All times are stored in UTC and shown in Indian Standard Time. Figure 5 shows the relationships between the tables.

```mermaid
erDiagram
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

Table 3 describes each table and its main constraints.

<div align="center"><b>Table 3: Database Tables, Columns, and Constraints</b></div>

| Table | Key columns | Constraints and notes |
|---|---|---|
| `users` | id, username, password_hash, display_name, role, is_active, last_login_at | `username` unique; `role` is `guard` or `admin`; password stored as an Argon2id hash |
| `sessions` | id, user_id, created_at, expires_at, last_seen_at, ip, user_agent | `id` is the SHA-256 hash of the cookie token; 12-hour idle and 7-day absolute expiry; deleting a session ends the login immediately |
| `registered_vehicles` | id, plate, owner_name, category, department, valid_until, status, block_reason, notes, created_by | `plate` normalised and unique, checked against `^[A-Z0-9]{4,11}$`; `category` is staff, student or other; `status` is active, inactive or blocked; trigram index on `plate` |
| `entries` | id, captured_at, camera_id, source, track_key, plate_raw, plate_normalized, plate_auto_corrected, plate_guard_corrected, plate, corrections, plate_format, format_valid, confidence, char_confidences, frames_used, vehicle_id, suggested_vehicle_id, entry_type, decision, decision_reason, outcome, purpose_id, purpose_note, resolved_by, resolved_at, crop_path, model_version, latency_ms | One row per vehicle passage. `plate` is a generated column: guard-corrected, else auto-corrected, else normalised plate. Raw read never changed. Unique `track_key` where present (idempotent worker posts). Indexes on time, on (plate, time), a trigram index on plate, and a partial index on pending entries |
| `visit_purposes` | id, label, is_active, sort_order | `label` unique; purposes are hidden, never deleted |
| `cameras` | id, name, source, last_heartbeat_at, fps, queue_size, worker_run_id | Camera is offline when the last heartbeat is older than 15 seconds; `source` never holds credentials |
| `audit_log` | id, at, user_id, action, entity, entity_id, before, after, ip | Append-only; before and after values as JSON |
| `settings` | key, value | Confidence threshold (0.80), duplicate window (120 s), image retention (30 days), unresolved time (10 min) |

### 4.2.4 Workflow and Decision Logic

Figure 6 shows how a vehicle passage moves from the camera to a saved entry, including the Allow/Check decision implemented in `gate_api.services.decision`.

```mermaid
flowchart TD
    A[Vehicle in view] --> B[Detect, track, collect best crops]
    B --> C[OCR on crops, vote, grammar]
    C --> D[Worker posts read + crop]
    D --> E{Same plate within<br/>duplicate window?}
    E -->|yes| E1[Return existing entry]
    E -->|no| F{Plate read?}
    F -->|no| CK1[CHECK: UNREADABLE]
    F -->|yes| G{Format valid?}
    G -->|no| CK2[CHECK: INVALID_FORMAT]
    G -->|yes| H{Confidence at or above<br/>threshold?}
    H -->|no| CK3[CHECK: LOW_CONFIDENCE]
    H -->|yes| I{Exact match in<br/>registered list?}
    I -->|no| CK4[CHECK: NOT_REGISTERED<br/>+ Did you mean...?]
    I -->|yes| J{Status active and<br/>not expired?}
    J -->|blocked / inactive / expired| CK5[CHECK: BLOCKED /<br/>INACTIVE / EXPIRED]
    J -->|yes| AL[ALLOW: REGISTERED<br/>outcome auto_allowed]
    CK1 & CK2 & CK3 & CK4 & CK5 --> K[Entry saved as pending,<br/>SSE alert to guard]
    K --> L{Guard action}
    L -->|correct plate| M[Re-run decision]
    M --> L
    L -->|Allowed / Turned away + purpose| N[Entry resolved, audited]
    L -->|no action in 10 min| O[Marked unresolved]
    AL --> P[(Entry saved, SSE to screens)]
    N --> P
    O --> P
```

<div align="center"><b>Figure 6: Vehicle Passage Workflow and Allow/Check Decision Flowchart</b></div>

A plate typed or corrected by the guard skips the format and confidence checks, because a person entered it, but still needs an exact match with an active vehicle to become Allow. Any exception in recognition or decision is caught and saved as Check with reason `SYSTEM_ERROR`. Table 4 lists the possible reasons.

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

The backend exposes a REST API under `/api`, summarised by route group in Table 5. Every route checks the user's role on the server, and access is denied by default; only the login and health routes are public, and an automated test enumerates all routes to enforce this.

<div align="center"><b>Table 5: API Route Groups</b></div>

| Route group | Main routes | Role | Purpose |
|---|---|---|---|
| Health | `GET /health` | Public | Database, model and disk status |
| Authentication | `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | Public / Guard | Session login and logout |
| Users | `GET, POST /users`, `PATCH /users/{id}` | Admin | Create, deactivate users, reset passwords |
| Vehicles | `GET, POST /vehicles`, `GET, PATCH /vehicles/{id}`, `POST /vehicles/import` | Admin | Registered vehicle CRUD, block, CSV/Excel import with dry-run preview |
| Recognition | `POST /recognitions` | Guard | Upload a photo, recognise, decide, save entry |
| Entries | `GET /entries`, `GET /entries/{id}`, `PATCH /entries/{id}/plate`, `POST /entries/{id}/resolve`, `POST /entries/manual`, `GET /entries/{id}/crop`, `GET /entries/export.csv` | Guard / Admin | List (guard: today only), detail, correct, resolve, manual entry, plate image, CSV export |
| Purposes | `GET /purposes`, `GET /purposes/all`, `POST /purposes`, `PATCH /purposes/{id}` | Guard / Admin | Visitor purpose pick-list and its management |
| Reports | `GET /reports/summary`, `/daily`, `/hourly`, `/purposes` | Admin | Reports for a date range, JSON or CSV |
| Live events | `GET /events/stream`, `GET /cameras` | Guard | SSE stream (`entry.created`, `entry.updated`, `camera.status`, `ping`) and camera status |
| Settings and audit | `GET, PATCH /settings`, `GET /audit` | Admin | Runtime settings, audit log viewer |
| Worker | `POST /worker/entries`, `POST /worker/heartbeat` | Worker token | One read per vehicle; heartbeat |

### 4.2.6 Project Directory Structure

The repository is organised as three Python packages, a frontend application and supporting folders, as shown in Figure 7.

```text
anpr-system/
├── core/                      anpr_core: recognition pipeline
│   └── src/anpr_core/
│       ├── types.py           PlateBox, TextRead, PlateRead
│       ├── models.py          load models/manifest.json, build the pipeline
│       ├── detect/            Detector protocol, yolo_onnx.py
│       ├── ocr/               Recognizer protocol, fast_plate.py
│       ├── grammar/           normalize.py, formats.py, correct.py, data/state_codes.csv
│       ├── quality.py         crop quality score
│       ├── vote.py            character-position voting
│       └── pipeline.py        read_plate(), read_track()
├── backend/                   gate_api: FastAPI application
│   ├── alembic/               database migrations
│   └── src/gate_api/
│       ├── main.py, config.py, db.py, security.py, jobs.py, cli.py
│       ├── models/            SQLAlchemy ORM models
│       ├── schemas/           Pydantic request/response models
│       ├── routers/           auth, users, vehicles, recognitions, entries, purposes,
│       │                      reports, events, settings, audit, worker
│       └── services/          decision, entries, search, reports, events, audit,
│                              images, imports, retention, registry, ratelimit, ...
├── worker/                    gate_worker: capture, tracker, tracks, client, main, bench
├── frontend/                  React + Vite + TypeScript
│   └── src/
│       ├── pages/             LoginPage, GuardPage, admin/ (Entries, Vehicles, Import,
│       │                      Reports, Users, Settings, Audit)
│       └── components/        DecisionCard, CheckActions, EntryDrawer, ...
├── eval/                      split.py, run.py, metrics.py (evaluation harness)
├── ml/                        model notes, download and demo scripts
├── deploy/Caddyfile           HTTPS reverse proxy
├── scripts/                   setup-gate-laptop.ps1, backup.ps1, restore.ps1
├── docs/                      PRD, architecture, plan, deployment and guard guides
├── docker-compose.yml         PostgreSQL + API + Caddy
└── data/, models/, media/     git-ignored: datasets, weights, plate crops
```

<div align="center"><b>Figure 7: Project Directory Structure</b></div>

## 4.3 Use Case Design

Figure 8 shows the system boundary, its three actors and their main interactions. *[Redraw as a standard UML use case diagram (ovals inside a system box) in draw.io or StarUML for the final print.]*

```mermaid
flowchart LR
    G((Guard))
    A((Admin))
    W((Camera<br/>Worker))
    subgraph SYS[Gate Vehicle Entry System]
        UC1([Log in / log out])
        UC2([View live Allow/Check result])
        UC3([Upload vehicle photo])
        UC4([Correct misread plate])
        UC5([Record visitor purpose and outcome])
        UC6([Add manual entry])
        UC7([View today's entries])
        UC8([Manage registered vehicles])
        UC9([Import vehicles from CSV/Excel])
        UC10([Search entries and view details])
        UC11([View and export reports])
        UC12([Manage users, purposes, settings])
        UC13([View audit log])
        UC14([Post vehicle read])
        UC15([Send heartbeat])
    end
    G --- UC1 & UC2 & UC3 & UC4 & UC5 & UC6 & UC7
    A --- UC1 & UC8 & UC9 & UC10 & UC11 & UC12 & UC13
    W --- UC14 & UC15
```

<div align="center"><b>Figure 8: UML Use Case Diagram</b></div>

**Guard.** After logging in, the guard's screen opens at the live view. When the worker posts a read, the guard sees the Allow or Check card. On Check, an alert sounds and the guard either corrects the plate (which re-runs the decision) or records the visitor's purpose and marks the vehicle Allowed or Turned away. If the camera misses a vehicle, the guard adds a manual entry by typing the plate. A photo can also be uploaded directly, which was the first mode built in the MVP. The guard can see only today's entries.

**Admin.** The admin inherits every guard capability and additionally manages the registered vehicle list, either one by one or by importing a CSV or Excel file whose rows are previewed with errors before anything is saved. The admin searches all entries, opens an entry to see its plate image, raw and corrected reads and audit trail, corrects records, views reports and exports them, manages user accounts, visitor purposes and settings, and reviews the audit log.

**Worker.** The camera worker is a system actor. It authenticates with a secret token, posts one read per tracked vehicle, and sends a heartbeat that drives the camera-offline warning. It cannot call any other route.

## 4.4 Recognition Engine, Security and Deployment

### 4.4.1 Models and Inference

The MVP uses two pretrained models, downloaded by `ml/scripts/get_models.py`, which checks pinned SHA-256 hashes and writes the model manifest:

- **Detector:** `yolo-v9-t-384-license-plate-end2end` from the open-image-models project (version tag `det-oim-yolov9t384-v1`), a YOLOv9-tiny model with 384-pixel input and non-maximum suppression inside the ONNX graph.
- **OCR:** `cct-xs-v2-global-model` from fast-plate-ocr (version tag `ocr-fpo-cctxs-v2`), a compact convolutional transformer with 10 character slots and a 64 × 128 input. The v2 model was chosen because the v1 model has only 9 slots, which cannot hold a normal Indian plate such as `MH12AB1234`.

Both run on the CPU through ONNX Runtime, so PyTorch is not needed at the gate. Every entry stores the combined `model_version` (for example `det-oim-yolov9t384-v1+ocr-fpo-cctxs-v2`), so results can always be traced to the models that produced them. Fine-tuned models are added by registering their ONNX files in the manifest.

### 4.4.2 Video Worker

The worker reads frames in a background thread that keeps only the newest frame, so processing never falls behind a buffered RTSP stream. Detection runs on every Nth frame (default 3) inside an optional region of interest covering the lane. A ByteTrack-style two-round IoU tracker follows each plate; a track ends after 10 unmatched processed frames. A track is read once when it has K good crops, when it is lost, or 1.5 seconds after first sighting, whichever comes first, which keeps the time to a result under the 2-second target. Each post carries a `track_key` that is unique in the database, so a retried post cannot create a second entry, and if the API is unreachable the worker keeps reads in an in-memory queue and retries with backoff.

### 4.4.3 Security Architecture

Plate numbers, times and images are personal data, so security and privacy were designed in from the start. Table 6 summarises the controls.

<div align="center"><b>Table 6: Security Controls</b></div>

| Concern | Implementation |
|---|---|
| Password storage | Argon2id hashing (`argon2-cffi`) |
| Login abuse | Rate limit: 5 failures per username from one IP, or 20 per IP, in 15 minutes gives HTTP 429 |
| Sessions | Random 256-bit token in an `HttpOnly; Secure; SameSite=Strict` cookie; only its hash is stored; idle and absolute expiry; deactivating a user ends their sessions |
| Cross-site requests | `SameSite=Strict` cookie and an `Origin` header check on every state-changing request |
| Authorisation (RBAC) | Role checked on the server for every route, deny by default; guards see only today's entries; a test enumerates all routes |
| Worker authentication | Long random token (at least 24 characters) compared in constant time; accepted only on `/worker/*` |
| Transport | HTTPS on the LAN through Caddy with its own certificate authority; HTTP redirects to HTTPS; security headers (`nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, Content-Security-Policy) |
| Input validation | Pydantic validation; ORM queries only; uploads limited to JPEG/PNG with size and pixel caps checked before decoding; CSV export cells made formula-safe |
| Images | Saved under random names outside the web root; served only through an authenticated endpoint; each view audited; deleted after the retention period (default 30 days) |
| Audit | Logins, failed logins, searches, image views, corrections, resolutions, imports, exports and settings changes recorded with before/after values |
| Errors and secrets | Generic error responses without stack traces; API documentation page off by default; secrets only in a git-ignored `.env` file; `pip-audit` and `npm audit` in CI |
| Data minimisation | Visitors give a purpose only; no VAHAN or other external lookups; no data leaves the campus network |

### 4.4.4 Deployment Topology

For the gate, the whole system runs on one Windows laptop in the guard cabin, as shown in Figure 9. PostgreSQL, the API and Caddy run in Docker Compose. The worker runs natively, because Docker Desktop on Windows cannot pass a USB webcam into a container. The guard screen is the browser on the same laptop in full-screen kiosk mode, and the admin connects from another PC over the college LAN.

```mermaid
flowchart TB
    subgraph LT[Guard-cabin laptop, Windows]
        subgraph DK[Docker Compose]
            PG[(PostgreSQL 16)]
            API[gate_api]
            CD[Caddy :443<br/>frontend + /api proxy]
        end
        WK[gate_worker<br/>native Python 3.12]
        BR[Edge kiosk on /guard]
        CAMU[USB camera] -.-> WK
    end
    IPC[IP camera, RTSP] -.->|LAN| WK
    ADM[Admin PC browser] -->|HTTPS over LAN| CD
    WK -->|HTTPS| CD
    BR --> CD
    CD --> API --> PG
```

<div align="center"><b>Figure 9: Deployment Topology on the Guard-Cabin Laptop</b></div>

A setup script (`scripts/setup-gate-laptop.ps1`) registers scheduled tasks that start the worker at logon and restart it if it stops, open the guard screen in Edge kiosk mode, disable sleep on mains power, synchronise the clock and run a nightly `pg_dump` backup at 02:00 that keeps seven days. A restore script restores a backup into a new database by default, so backups can be tested without touching the live data. The database and API containers restart automatically, and the database and API ports are bound to the local machine only, so other machines can reach the application only through Caddy over HTTPS.

### 4.4.5 Source Code Repository

The complete source code, documentation and deployment scripts are maintained in a Git repository on GitHub under the AGPL-3.0-or-later licence:

**https://github.com/rwtchandrpal/anpr-system**

*[VERIFY: the repository is public, or state that access is given on request.]* Datasets, model weights, plate images and secrets are deliberately excluded from the repository.
