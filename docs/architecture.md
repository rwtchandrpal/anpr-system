# Architecture: ANPR-SYSTEM

| | |
|---|---|
| **Status** | Draft v0.1, for team review |
| **Date** | 20 Dec 2026 |
| **Related** | [PRD](PRD.md) (what and why), [research report](../reports/Indian%20number%20plate%20recognition%20system.md) (evidence) |

This document describes **how** the system is built: components, data flow, database, API, recognition pipeline, deployment and the decisions behind them. Requirement IDs (R-1, G-3, A-4, …) refer to the PRD.

---

## 1. Key decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Modular monolith + one inference worker**, not microservices | One camera and four people. One API process is easy to run, debug and demo |
| D2 | **Everything on one laptop in the guard cabin** for the pilot | No dependence on college servers or internet; the guard screen is a browser on the same machine. Admin connects over the LAN |
| D3 | **Shared `anpr_core` package** used by the API (single photo), the worker (video/live) and the evaluation scripts | The demo, production path and reported accuracy all run the same code |
| D4 | **The backend makes the Allow/Check decision**, not the worker or the UI | One place for the rule; corrections by the guard re-run the same rule |
| D5 | **Allow only on an exact, confident, valid match** with an active registered vehicle. Everything else is Check | A wrong Allow is the worst error (PRD §6.4). Fuzzy matches can suggest, never allow |
| D6 | **Fail to Check**: any failure (model, camera, DB) results in Check or a visible offline state, never Allow | PRD §7 safety requirement |
| D7 | **Pluggable detector and OCR behind interfaces**; the MVP uses pretrained models, and the OCR model is chosen after the baseline + fine-tuning comparison | Lets us compare fast-plate-ocr, PaddleOCR rec, EasyOCR and Tesseract on equal terms |
| D8 | **ONNX Runtime (OpenVINO on Intel) for inference**; PyTorch only for training | Real-time on a CPU laptop |
| D9 | **Server-Sent Events** for live guard updates; **HttpOnly session cookie** for login | Updates are one-way (server → screen); SSE reconnects by itself and works with cookies |
| D10 | **PostgreSQL** with `pg_trgm` | Relational data, constraints for one-entry-per-passage, fuzzy plate search |
| D11 | **Raw OCR output is never overwritten**; corrections are separate fields and audit rows | Traceability, and every correction is a future training sample |
| D12 | **Images on the filesystem**, outside any public folder, served only through an authenticated endpoint | Personal data; retention job can delete files cleanly |

## 2. System context

```mermaid
flowchart LR
    V((Vehicle)) -->|plate in view| CAM[Gate camera]
    CAM --> SYS[Gate Vehicle Entry System<br/>on guard-cabin laptop]
    G((Guard)) <-->|Allow / Check, visitor form| SYS
    A((Admin)) <-->|registry, search, reports<br/>over college LAN| SYS
```

External systems: **none**. No VAHAN, no cloud APIs, no internet needed at runtime (D2, PRD §8).

## 3. Components

```mermaid
flowchart LR
    subgraph Laptop[Guard-cabin laptop]
        CAM[Camera<br/>USB / RTSP / video file] --> W
        subgraph W[gate_worker]
            CAP[Latest-frame reader] --> DET[Detect + track]
            DET --> BUF[Best-crop buffer]
            BUF --> REC[OCR + grammar + vote]
        end
        REC -->|POST /api/worker/entries| API
        subgraph API[gate_api - FastAPI]
            R[Routers] --> S[Services<br/>decision, entries, search,<br/>reports, audit, events]
            CORE1[anpr_core<br/>single-photo mode] --- R
        end
        S <--> DB[(PostgreSQL)]
        S <--> FS[media/ folder<br/>plate crops]
        PX[Caddy<br/>HTTPS + static frontend] --> API
        GB[Guard browser] <-->|HTTPS + SSE| PX
    end
    AB[Admin browser on LAN] <-->|HTTPS| PX
```

| Component | Repo path | Responsibility | Phase |
|---|---|---|---|
| `anpr_core` | `core/` | Detection, rectification, OCR, Indian grammar, voting, model loading. No web or DB code | 1 (pretrained in MVP, fine-tuned by week 8), 2 (voting) |
| `gate_api` | `backend/` | Auth, roles, registry, entries, decision logic, search, reports, SSE, audit log, image serving, retention job | 1 (basic), 2 (full) |
| `gate_worker` | `worker/` | Camera/video capture, tracking, best-crop selection, one read per vehicle, posting to the API, heartbeat | 2 |
| Frontend | `frontend/` | Guard view and admin view in one React app, role-based routes | 1 (basic), 2 (full) |
| PostgreSQL | Docker | System of record | 1 |
| Caddy | Docker | HTTPS on the LAN (`tls internal`), serves the built frontend, proxies `/api` | 2 |
| Training / eval | `ml/`, `eval/` | Fine-tuning notebooks, dataset scripts, ONNX export, evaluation harness | 1 (weeks 5–8), 2 |

## 4. Recognition pipeline (`anpr_core`)

### 4.1 Stages

```mermaid
flowchart LR
    I[Image / frame] --> D[Plate detector<br/>YOLO, ONNX]
    D --> C[Crop + pad]
    C --> RF[Rectify<br/>4-corner warp, optional]
    RF --> E[Enhance<br/>resize, CLAHE]
    E --> O[OCR recogniser<br/>pluggable]
    O --> N[Normalise]
    N --> GR[Indian grammar<br/>validate + position-aware correction]
    GR --> RES[PlateRead]
```

For video, the worker runs detect + track on frames, keeps the best crops per vehicle, runs OCR on each, then **votes** (§5.2) before grammar.

### 4.2 Interfaces

The detector and recogniser are Python `Protocol`s so implementations can be swapped by config (D7).

```python
class Detector(Protocol):
    version: str
    def detect(self, image: np.ndarray) -> list[PlateBox]: ...

class Recognizer(Protocol):
    version: str
    def recognize(self, crops: list[np.ndarray]) -> list[TextRead]: ...  # batched

@dataclass
class PlateBox:
    xyxy: tuple[int, int, int, int]
    score: float
    corners: np.ndarray | None        # 4x2, if the detector predicts keypoints

@dataclass
class TextRead:
    text: str
    confidence: float                 # whole-string confidence, 0..1
    char_confidences: list[float]
    candidates: list[tuple[str, float]] | None   # top-k, if the model provides it

@dataclass
class PlateRead:
    raw_text: str
    normalized: str
    corrected: str | None             # after grammar correction, if changed
    corrections: list[str]            # e.g. ["pos5:O->0"]
    plate_format: str                 # standard | bh | unknown
    format_valid: bool
    confidence: float
    char_confidences: list[float]
    box: PlateBox
    crop: np.ndarray
    frames_used: int
    model_version: str                # "<detector>+<ocr>", e.g. "det-yolo11n-v3+ocr-fpo-v2"
    latency_ms: dict[str, float]      # per stage
```

Planned recogniser implementations (`anpr_core.ocr`):

| Name | Role |
|---|---|
| `fast_plate` | fast-plate-ocr, fine-tuned (candidate) |
| `paddle_rec` | PaddleOCR recognition-only, fine-tuned (candidate) |
| `easyocr`, `tesseract` | Zero-shot baselines for the evaluation only |

The MVP runs on a **pretrained** plate OCR model (e.g. the fast-plate-ocr global model) behind this interface. The winner of the baseline + fine-tuning comparison (weeks 5–7) becomes the default. Two-row plates are handled by training the recogniser on whole two-row crops; a layout classifier + row split is the fallback if that slice stays poor.

### 4.3 Indian grammar (`anpr_core.grammar`)

Applied to the normalised string (uppercase, alphanumerics only, leading `IND` removed, two rows joined top then bottom).

1. Try formats in order: **BH** (`^\d{2}BH\d{4}[A-HJ-NP-Z]{1,2}$`) → **standard** (`^STATE\d{1,2}[A-Z]{0,3}\d{1,4}$`).
2. Anchor from both ends: first 2 characters = state code (from a table incl. legacy codes), last 1–4 digits = number; try the RTO/series splits in between.
3. Correct look-alikes **by position**: digit slots O/D/Q→0, I/L→1, Z→2, S→5, G→6, B→8; letter slots the reverse.
4. Score candidates by OCR confidence minus a penalty per correction; if top-k candidates are available, pick the best one the grammar accepts (PRD R-12, could-have).
5. Output `normalized`, `corrected`, `corrections`, `plate_format`, `format_valid`. **Never correct silently** (R-5).

Safety limits (implemented in `grammar/correct.py`, ACC-09): at most 2 corrections per plate; if two different plates fit with the same number of corrections the read is left uncorrected (and so invalid → Check); each correction lowers the read confidence by 0.05 before the threshold check. Corrections are written as `pos<1-based index>:<from>-><to>`. Because the standard pattern allows a 0–3 letter series and a 1–4 digit number, some misreads already fit a valid format and are not corrected; only an exact registry match can make them Allow.

State codes, and later RTO tables, live in data files under `core/src/anpr_core/grammar/data/` so they can be updated without code changes.

### 4.4 Model files

```
models/                      # git-ignored; path set by MODEL_DIR
  manifest.json              # active detector/recogniser: type, version, file, sha256, input sizes, thresholds
  detector/yolo-v9-t-384-license-plates-end2end.onnx
  ocr/cct_xs_v2_global.onnx
```

`ml/scripts/get_models.py` downloads the files (checking pinned SHA-256 hashes) and writes the manifest; `anpr_core.models.load_pipeline(MODEL_DIR)` builds the pipeline from it. The manifest `type` picks the adapter (`yolo_v9_end2end` → `detect/yolo_onnx.py`, `fast_plate_ocr` → `ocr/fast_plate.py`). The MVP models and their licences are listed in `ml/README.md`.

Every entry stores `model_version`, so results in the database can be traced to the exact models (and used as an evaluation log).

### 4.5 Module layout

```
core/src/anpr_core/
  types.py          # PlateBox, TextRead, PlateRead
  models.py         # load manifest.json and build the Pipeline
  detect/           # Detector protocol, yolo_onnx.py
  rectify.py
  enhance.py
  ocr/              # Recognizer protocol, fast_plate.py, paddle_rec.py, baselines/
  grammar/          # normalize.py, formats.py, correct.py, data/state_codes.csv
  quality.py        # crop quality score (sharpness, size, angle) for best-crop selection
  vote.py           # character-position confidence-weighted voting
  pipeline.py       # read_plate(image) for single photos; read_track(crops) for video
```

```
worker/src/gate_worker/
  config.py         # settings from env / .env
  capture.py        # latest-frame reader (webcam, RTSP, video file)
  tracker.py        # ByteTrack-style IoU tracker
  tracks.py         # best-K crop buffer per track and the emit rule
  client.py         # API client with in-memory offline queue
  main.py           # Worker loop: ROI, detect every N, track, read, post; heartbeat
```

## 5. Data flows

### 5.1 Single photo (Phase 1, PRD R-1)

```mermaid
sequenceDiagram
    participant GB as Guard browser
    participant API as gate_api
    participant CORE as anpr_core (in API process)
    participant DB as PostgreSQL
    GB->>API: POST /api/recognitions (photo)
    API->>CORE: read_plate(image)
    CORE-->>API: PlateRead or None
    API->>API: decide(read) → Allow / Check + reason
    API->>DB: INSERT entry (+ crop saved to media/)
    API-->>GB: entry JSON (decision, plate, crop URL)
    API-->>GB: SSE entry.created (to other open screens)
```

Models are loaded **once at API start-up** and reused. Inference runs in a thread pool (`run_in_threadpool`) so the event loop stays free for SSE.

### 5.2 Video / live camera (Phase 2, PRD R-7 to R-10)

```mermaid
sequenceDiagram
    participant CAM as Camera
    participant W as gate_worker
    participant API as gate_api
    participant DB as PostgreSQL
    participant GB as Guard browser
    loop every frame
        CAM->>W: frame (latest only)
    end
    loop every Nth frame
        W->>W: detect + track plates
        W->>W: score crop quality, keep best K per track
    end
    W->>W: track ready (K good crops, track lost, or 1.5 s timeout)
    W->>W: OCR on best K → vote → grammar
    W->>API: POST /api/worker/entries (read + best crop, track_key)
    API->>API: duplicate check, decide()
    API->>DB: INSERT entry
    API-->>GB: SSE entry.created
    W->>API: POST /api/worker/heartbeat (every 5 s)
```

Worker details:

- **Latest-frame reader**: a background thread calls `grab()` continuously and keeps only the newest frame, so processing never falls behind a buffered RTSP stream.
- **Frame skipping**: run detection on every Nth frame (configurable, target 5–10 processed fps) inside a region of interest covering the lane.
- **Tracking**: ByteTrack-style two-round IoU matching in `gate_worker/tracker.py` (confident detections first, then weak ones; new tracks only from confident ones; constant-velocity prediction; a track ends after 10 unmatched processed frames). Each track is one vehicle. Written in the worker instead of using the Ultralytics tracker because the detector is a plain ONNX model and the worker should not need torch.
- **Best-crop buffer**: per track, keep the top K (default 3–5) crops by `quality.py` score.
- **Emit rule**: a track is read once when it has K good crops, when it is lost, or 1.5 s after first sighting, whichever comes first. This keeps the time to Allow/Check under the 2 s target (PRD §7).
- **Voting**: align reads of equal length and pick each character by summed confidence; reads of other lengths are outvoted by majority length. A character's voted confidence is its summed confidence divided by the number of voting reads, so any disagreement lowers it (2 of 3 agreeing gives at most 0.67 × confidence, below the 0.80 threshold). Grammar correction runs after voting. `raw_text` keeps every read, `|`-separated.
- **Idempotency**: `track_key = <camera_id>:<worker_run_id>:<track_id>`; the API has a unique index on it, so a retried POST cannot create a second entry.
- **Unreadable vehicles**: a track whose plate gives no text, or whose OCR fails, is still posted with an empty read, so the guard gets a Check.
- **Offline queue**: if the API is unreachable, the worker keeps up to N pending reads in memory and retries with backoff; it logs and drops the oldest beyond that.

### 5.3 Guard handles a Check

```mermaid
sequenceDiagram
    participant GB as Guard browser
    participant API as gate_api
    participant DB as PostgreSQL
    GB-->>GB: alert sound + Check card (plate, crop, reason)
    opt plate misread
        GB->>API: PATCH /api/entries/{id}/plate {plate}
        API->>API: re-run decide() on corrected plate
        API->>DB: UPDATE entry, INSERT audit_log
        API-->>GB: updated entry (may now be Allow)
    end
    GB->>API: POST /api/entries/{id}/resolve {outcome, purpose}
    API->>DB: UPDATE entry, INSERT audit_log
    API-->>GB: SSE entry.updated
```

A Check entry that the guard does not resolve within a configurable time (default 10 minutes) is marked `unresolved`, so the record stays honest when a vehicle drives through without stopping.

## 6. Decision logic (`gate_api.services.decision`)

```python
def decide(read: PlateRead | None, plate: str | None, registry, settings, today) -> Decision:
    if read is None or not plate:
        return CHECK("UNREADABLE")
    if not read.format_valid:
        return CHECK("INVALID_FORMAT")
    if read.confidence < settings.confidence_threshold:
        return CHECK("LOW_CONFIDENCE")
    vehicle = registry.get_exact(plate)          # exact match on normalised plate only (D5)
    if vehicle is None:
        return CHECK("NOT_REGISTERED")           # visitor
    if vehicle.status == "blocked":
        return CHECK("BLOCKED")
    if vehicle.status == "inactive":
        return CHECK("INACTIVE")
    if vehicle.valid_until and vehicle.valid_until < today:
        return CHECK("EXPIRED")                  # PRD open question 5; default Check
    return ALLOW("REGISTERED")
```

- A **guard-corrected plate** skips the confidence/format checks (a human typed it) but still needs an exact registry match to become Allow.
- If no exact match but a registered plate is within OCR-aware edit distance 1, the entry carries `suggested_vehicle_id` and the Check card shows "Did you mean MH12AB1234?". The guard decides (D5).
- Any exception inside recognition or decision → entry saved with `CHECK("SYSTEM_ERROR")` where possible, and the error is logged (D6).

## 7. Database

PostgreSQL 16, migrations with Alembic (`backend/alembic/`). All timestamps are `timestamptz` in UTC; the UI shows IST.

### 7.1 Entity relationships

```mermaid
erDiagram
    users ||--o{ sessions : has
    users ||--o{ audit_log : performs
    users ||--o{ entries : resolves
    registered_vehicles ||--o{ entries : "matched by"
    visit_purposes ||--o{ entries : "chosen for"
    cameras ||--o{ entries : captures
```

### 7.2 Tables

**`users`**

| Column | Type | Notes |
|---|---|---|
| id | bigserial PK | |
| username | text unique not null | |
| password_hash | text not null | Argon2id |
| display_name | text | |
| role | text not null | `guard` \| `admin` |
| is_active | bool not null default true | |
| created_at, last_login_at | timestamptz | |

**`sessions`**: server-side sessions so logout and deactivation take effect immediately.

| Column | Type | Notes |
|---|---|---|
| id | text PK | SHA-256 of the random token in the cookie |
| user_id | bigint FK users | |
| created_at, expires_at, last_seen_at | timestamptz | idle timeout + absolute timeout |
| ip, user_agent | text | |

**`registered_vehicles`**

| Column | Type | Notes |
|---|---|---|
| id | bigserial PK | |
| plate | text unique not null | normalised; `CHECK (plate ~ '^[A-Z0-9]{4,11}$')` |
| owner_name | text not null | |
| category | text not null | `staff` \| `student` \| `other` |
| department | text | |
| valid_until | date | null = no expiry |
| status | text not null default `active` | `active` \| `inactive` \| `blocked` |
| block_reason, notes | text | |
| created_at, updated_at | timestamptz | |
| created_by | bigint FK users | |

Index: GIN `pg_trgm` on `plate` (fuzzy suggestions).

**`cameras`**: one row for the pilot; the table keeps entries traceable to a source. Columns: `id` (set by the worker's `CAMERA_ID`), `name`, `source` (display only, never credentials), `last_heartbeat_at`, `fps`, `queue_size`, `worker_run_id`. A heartbeat (or the first worker post) creates the row; a camera is offline when its last heartbeat is older than `CAMERA_OFFLINE_SECONDS` (default 15).

| Column | Type | Notes |
|---|---|---|
| id | serial PK | |
| name | text | e.g. `main-gate-in` |
| source | text | for display only; credentials stay in `.env` |
| last_heartbeat_at | timestamptz | drives the camera-offline warning |

**`visit_purposes`**: the guard's pick-list (PRD G-3).

| Column | Type | Notes |
|---|---|---|
| id | serial PK | |
| label | text unique | Admission office, Department visit, Delivery, Event, Other |
| is_active | bool | |
| sort_order | int | |

**`entries`**: one row per vehicle passage.

| Column | Type | Notes |
|---|---|---|
| id | bigserial PK | |
| captured_at | timestamptz not null | |
| camera_id | int FK cameras | null for uploaded photos |
| source | text not null | `photo` \| `video` \| `live` \| `manual` |
| track_key | text | unique where not null (idempotency) |
| plate_raw | text | OCR output, never changed |
| plate_normalized | text | |
| plate_auto_corrected | text | grammar correction, if any |
| plate_guard_corrected | text | human correction, if any |
| plate | text **generated** | `COALESCE(plate_guard_corrected, plate_auto_corrected, plate_normalized)` |
| corrections | text[] | grammar edit list |
| plate_format | text | `standard` \| `bh` \| `unknown` |
| format_valid | bool | |
| confidence | real | |
| char_confidences | real[] | |
| frames_used | int | 1 for photos |
| vehicle_id | bigint FK registered_vehicles | exact match, if any |
| suggested_vehicle_id | bigint FK registered_vehicles | fuzzy near-match, never used for Allow |
| entry_type | text not null | `registered` \| `visitor` \| `unknown` |
| decision | text not null | `allow` \| `check` |
| decision_reason | text not null | see §6 |
| outcome | text not null | `auto_allowed` \| `pending` \| `allowed` \| `turned_away` \| `unresolved` |
| purpose_id | int FK visit_purposes | visitors |
| purpose_note | text | free text, short |
| resolved_by | bigint FK users | |
| resolved_at | timestamptz | |
| crop_path | text | relative to `MEDIA_DIR`; null after retention |
| context_path | text | low-res frame; null after retention |
| model_version | text | |
| latency_ms | jsonb | per stage |
| created_at | timestamptz default now() | |

Indexes: `(captured_at DESC)`; `(plate, captured_at DESC)`; GIN `pg_trgm` on `plate`; partial index on `(captured_at) WHERE outcome = 'pending'`; partial unique on `track_key`.

**`audit_log`**: append-only (the app's DB role has `INSERT`/`SELECT` only on this table).

| Column | Type | Notes |
|---|---|---|
| id | bigserial PK | |
| at | timestamptz default now() | |
| user_id | bigint FK users | null for worker/system |
| action | text | `login`, `login_failed`, `entry.correct_plate`, `entry.resolve`, `vehicle.create`, `vehicle.import`, `search`, `image.view`, `export`, `settings.update`, … |
| entity, entity_id | text | |
| before, after | jsonb | |
| ip | text | |

**`settings`**: runtime values the admin can change (PRD A-10).

| key | default |
|---|---|
| `confidence_threshold` | 0.80 |
| `duplicate_window_seconds` | 120 |
| `image_retention_days` | 30 |
| `unresolved_after_minutes` | 10 |

`.env` gives start-up defaults; the `settings` table overrides them once written.

### 7.3 Duplicates

1. **Same track**: unique `track_key` (worker retries are safe).
2. **Same plate re-seen**: if an entry with the same `plate` exists within ± `duplicate_window_seconds` of `captured_at`, the API does not create a new entry; it returns the existing one and logs the skip (PRD R-10).
3. **Near-miss plates** are never merged automatically; they only produce `suggested_vehicle_id`.

A duplicate POST returns `200` with `{created: false, entry}`; a new entry returns `201` with `{created: true, entry}` and is published as `entry.created`. The API re-checks the plate format itself and does not trust the worker's `format_valid`.

### 7.4 Search (PRD A-4)

Queries are normalised exactly like OCR output, then:

- **exact**: `plate = :q`
- **partial** (≥ 3 characters): `plate ILIKE '%' || :q || '%'` (uses the trigram index)
- **fuzzy**: `plate % :q ORDER BY similarity(plate, :q) DESC`, then re-ranked in Python with an OCR-aware edit distance (look-alike pairs cost less)

The first kind that finds anything is used, and the response says which (`match`: `exact`, `partial`, `fuzzy`, `none`, or `all` with no query). Look-alike swaps (O/0, B/8, …) cost 0.5 in the re-ranking distance, so `MH12A81234` finds `MH12AB1234` first. Searches with a query are audited (`entry.search`).

Filters: date range, entry type, decision, outcome. Pagination is `limit`/`offset` with a `total` (the admin table shows page numbers; fine at pilot volume), newest first; fuzzy results are capped at 50.

**Near-match suggestion** (`services/search.suggest_vehicle`): for a Check with no linked vehicle, trigram candidates from `registered_vehicles` are re-ranked by the same distance; the single closest one within distance 1 becomes `suggested_vehicle_id`. Two equally close vehicles give no suggestion. It runs in a savepoint after the decision, so it can neither change the decision nor break the entry.

## 8. API

Base path `/api`. JSON unless noted. **Roles**: G = guard, A = admin, W = worker token. Admin can do everything a guard can.

| Method | Path | Role | Purpose | PRD |
|---|---|---|---|---|
| GET | `/health` | — | Liveness, DB, model and disk status (`degraded` when free space is low: < 2 GB or < 5 %) | |
| POST | `/auth/login` | — | Username + password → session cookie | A-9 |
| POST | `/auth/logout` | G | End session | |
| GET | `/auth/me` | G | Current user and role | |
| GET, POST | `/users` | A | List, create users | A-9 |
| PATCH | `/users/{id}` | A | Edit, deactivate, reset password | A-9 |
| GET, POST | `/vehicles` | A | List/search, create registered vehicles | A-1 |
| GET, PATCH | `/vehicles/{id}` | A | View, edit, deactivate, block | A-1, A-3 |
| POST | `/vehicles/import?dry_run=true` | A | CSV/Excel upload → preview with per-row errors; `dry_run=false` commits | A-2 |
| POST | `/recognitions` | G | Upload one photo → recognise → entry (multipart) | R-1, G-1 |
| POST | `/entries/manual` | G | Guard-typed plate for an unreadable vehicle | G-7 |
| GET | `/entries` | G | Guard: today only. Admin: search + filters | G-6, A-4 |
| GET | `/entries/{id}` | G | Entry detail incl. reads; admins also get its audit trail | A-5 |
| PATCH | `/entries/{id}/plate` | G | Correct plate, re-decide | G-4, A-6 |
| POST | `/entries/{id}/resolve` | G | Outcome (`allowed`/`turned_away`) + purpose | G-3, G-5 |
| GET | `/entries/{id}/crop` | G | Plate crop image (authenticated, audited) | A-5 |
| GET | `/entries/export.csv` | A | Export search results (same filters and `q`; up to 10,000 rows; `include_reads=true` adds OCR fields for training samples; audited; formula-safe cells) | A-8, A-6 |
| GET | `/purposes` | G | Pick-list | G-3 |
| GET | `/purposes/all` | A | Pick-list including hidden purposes | |
| POST, PATCH | `/purposes`, `/purposes/{id}` | A | Add, rename, hide (`is_active`), reorder (`sort_order`); never deleted | |
| GET | `/reports/summary` | A | Totals: registered vs visitor, outcomes | A-7 |
| GET | `/reports/daily` | A | Entries per day | A-7 |
| GET | `/reports/hourly` | A | Entries per hour of day (busy hours) | A-7 |
| GET | `/reports/purposes` | A | Visitor purposes | A-7 |
| GET | `/events/stream` | G | SSE stream (see below) | G-8 |
| GET | `/cameras` | G | Camera status: online, fps, queue size, last heartbeat | G-9 |
| GET, PATCH | `/settings` | A | Runtime settings | A-10 |
| GET | `/audit` | A | Audit log viewer: filter by `user_id`, `action` (prefix), `entity`, `entity_id`, dates | |
| POST | `/worker/entries` | W | Worker posts a read + crop (multipart) | R-7 |
| POST | `/worker/heartbeat` | W | Camera/worker alive, fps, queue size | G-9 |

Vehicle import accepts `.csv` (UTF-8) and `.xlsx` with at least `plate` and `owner_name` columns (also `category`, `department`, `valid_until`, `notes`); rows with any error are listed and never imported. Blocking a vehicle needs a `block_reason`. Guards' "today" is the local calendar day (`LOCAL_TIMEZONE`, default `Asia/Kolkata`).

Reports accept `from`, `to` (default: the last 30 days; at most a year) and `format=csv`; days and hours are local time. A CSV download is audited. Validation errors return `422` with field details; nothing leaks a stack trace.

**SSE events** (`text/event-stream`, one stream per logged-in browser):

| Event | Data | Used by |
|---|---|---|
| `entry.created` | entry summary | guard screen shows new Allow/Check card |
| `entry.updated` | entry summary | correction or resolution from another screen |
| `camera.status` | `{camera_id, online, fps}` | camera-offline banner (sent when the heartbeat is missing for > 15 s) |
| `ping` | — | every 20 s, keeps proxies from closing the stream |

The browser (`frontend/src/live.ts`) refetches today's entries and the camera list on every (re)connect, since missed events are not replayed. It replaces the stream itself when it is closed or silent for 45 s (the browser's own retry stops after an error response, and a stream can hang open through a proxy), and shows the screen as stale until events flow again. Checks still waiting in the refetched list go back on screen or into the queue.

The in-process event bus is a set of `asyncio.Queue`s, one per connected client; this is enough for a single API process (D1). Moving to Redis pub/sub is only needed with several API processes.

### 8.1 Backend module layout

```
backend/src/gate_api/
  main.py            # app factory, start-up (load models, start background jobs)
  config.py          # env settings
  db.py              # engine, session dependency
  security.py        # password hashing, sessions, role dependencies, worker token
  cli.py             # admin commands, e.g. `python -m gate_api.cli create-admin`
  jobs.py            # background jobs: camera status (5 s), unresolved Checks (60 s), image retention (6 h)
  models/            # SQLAlchemy ORM models (one file per table group)
  schemas/           # Pydantic request/response models
  routers/           # auth, users, vehicles, recognitions, entries, purposes,
                     # reports, events, settings, audit, worker
  services/          # decision, entries (create/dedup/correct/resolve), search,
                     # reports, events (SSE bus), cameras, audit, images, retention, imports
backend/alembic/     # migrations
```

Routers stay thin; rules live in `services/` so they can be unit-tested without HTTP.

## 9. Frontend

One React app (Vite + TypeScript), **MUI** components, **Lucide** icons (`lucide-react`, ISC), **React Router**, **TanStack Query** for API data, **Recharts** for reports, the browser `EventSource` for SSE. The **Inter** font (`@fontsource-variable/inter`, OFL) and **JetBrains Mono** for plates, times and scores (`@fontsource-variable/jetbrains-mono`, OFL) are bundled with the app, so no font is fetched from an outside service.

Look and layout: one light, institutional MUI theme (`frontend/src/theme.ts`) holds the colours, type and component styles: an off-white page with white cards and 1px slate borders, small (4-6px) corners and no gradients or heavy shadows, one deep navy accent kept for primary actions, active navigation and focus, and green (Allow), amber (Check) and red (blocked, offline, errors) used only for status. Every text colour meets WCAG AA (4.5:1) on its background. Admin tables are dense with sticky headers. Chart series use muted navy, steel blue and slate, chosen to stay clear of the status colours. Admins get a white left sidebar (a slide-out menu on narrow screens) grouped as Gate, Records and Administration; a toggle button beside the logo collapses it to an icon rail (labels as tooltips) and opens it again, remembered in the browser (on narrow screens the top-bar menu button opens it and the same toggle closes it); guards get a top bar only. Every admin page starts with a shared `PageHeader` (title, one-line help, actions). The guard screen puts the decision card on the left and the photo/typed-plate panel and today's list on the right (stacked on small screens); the plate is drawn like an Indian number plate and is never cut off.

| Route | Role | Content |
|---|---|---|
| `/login` | — | Login |
| `/guard` | G | Live card (big Allow green / Check amber, plate, crop, reason, time), alert sound on Check, visitor form (purpose pick-list + note), correct-plate field, Allowed / Turned away buttons, today's recent entries, camera status in the top bar (icon plus short label such as "Camera offline"; the full message shows on hover, focus or tap), photo upload (Phase 1) |
| `/admin/entries` | A | Search with filters, entry detail drawer with crop and audit trail, CSV export |
| `/admin/vehicles` | A | Registered vehicles table, add/edit/block, CSV/Excel import with preview |
| `/admin/reports` | A | Per day, per hour, registered vs visitor, purposes; date range; each chart has a table view and CSV download. Admin pages load on demand so the guard screen stays small |
| `/admin/users` | A | Users |
| `/admin/settings` | A | Thresholds, windows, retention, purposes |
| `/admin/audit` | A | Audit log with filters by action, user and date |

Guard screen rules (PRD §7): readable from ~1 m, colour **plus** text/icon, one current vehicle at a time, newer Check cards queue rather than replace an unresolved one, and the screen marks itself stale if SSE disconnects. A new Check plays a two-tone alert once (Web Audio; the screen asks the guard to turn sound on if the browser blocks it) and its card flashes (off with reduced motion). An Allow arriving during a Check shows as a small "Also passed" line. After a Check is handled the next queued one shows after 1.5 s. A guard can type a plate the camera missed (manual entry).

## 10. Security and privacy

| Concern | Design |
|---|---|
| Passwords | Argon2id (`argon2-cffi`); login rate-limited in memory: 5 failures per username from one IP, or 20 per IP, in 15 min give 429 with `Retry-After` (keyed by IP so nobody can lock a guard out from another machine) |
| Sessions | Random 256-bit token in an `HttpOnly; Secure; SameSite=Strict` cookie; only its hash is stored; 12 h idle / 7 day absolute expiry |
| CSRF | SameSite=Strict + `Origin` header check on state-changing requests |
| Authorisation | Role checked server-side on every route (deny by default: only `security.PUBLIC_ROUTES` skip the login check, and a test enforces it); guards can only list today's entries |
| Worker auth | Long random `WORKER_TOKEN` in `.env`, sent as a bearer header (at least 24 characters, compared in constant time; unset or placeholder rejects every worker call); only `/worker/*` routes accept it, and they accept nothing else |
| Transport | HTTPS via Caddy `tls internal` on the LAN, including the guard laptop (`deploy/Caddyfile`); HTTP redirects to HTTPS. Caddy adds `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and a same-origin Content-Security-Policy. Each browser machine trusts Caddy's root certificate once |
| Client IP | The API believes `X-Forwarded-For` only from `TRUSTED_PROXIES` (Caddy's fixed address `172.30.0.10` on the Compose network) and takes the right-most untrusted hop. Docker Desktop on Windows hides LAN clients behind its gateway address, so on the pilot laptop all remote browsers share one IP for the login limit and audit rows; the per-username limit still applies |
| Input | Pydantic validation; ORM queries only; uploads limited to JPEG/PNG, a size cap and a pixel cap (read from the header before decoding, `MAX_IMAGE_MEGAPIXELS`); OCR text validated before storage |
| Images | `media/crops/YYYY/MM/DD/<uuid>.jpg`, outside the frontend's static folder; served only via `/entries/{id}/crop`, each view audited |
| Retention | A job every 6 h deletes crop and context images older than `image_retention_days` and clears their paths; entry text stays |
| Audit | Logins, failed logins, searches, image views, corrections, resolutions, imports, exports, settings changes |
| Secrets | `.env` only (git-ignored); `.env.example` documents names |
| Errors | Unexpected errors return `{"detail": "Internal error"}` and are logged; no stack traces in responses. Swagger (`/api/docs`) is off unless `API_DOCS=true` |
| Data minimisation | Visitors: purpose only. Owner details only for college-registered vehicles. No external lookups |

## 11. Deployment (pilot)

```mermaid
flowchart TB
    subgraph LT[Guard-cabin laptop, Windows]
        subgraph DK[Docker Desktop]
            PG[(postgres:16)]
            API[gate_api]
            CD[Caddy :443<br/>frontend + /api proxy]
        end
        WK[gate_worker<br/>native Python 3.12, OpenVINO]
        BR[Browser, full screen /guard]
        CAMU[USB camera] -.-> WK
    end
    IPC[IP camera, RTSP] -.->|LAN| WK
    ADM[Admin PC browser] -->|https://laptop-ip| CD
    WK -->|https://localhost/api| CD
    BR --> CD
    CD --> API --> PG
```

- **Database, API and Caddy run in Docker Compose.** Caddy (`caddy:2`, `deploy/Caddyfile`) serves the built frontend (`frontend/dist`, mounted read-only), proxies `/api` with no read timeout so the SSE stream stays open, and keeps its local CA in the `caddy_data` volume. `GATE_HOSTS` lists the names and IPs it answers for. The **worker runs natively**, because Docker Desktop on Windows cannot pass a USB webcam into a container and native OpenVINO is simpler. With an RTSP IP camera the worker could also run in Docker.
- The API container also loads `anpr_core` for single-photo mode; models are mounted read-only from `models/`.
- Ports: Postgres and the API bind to `127.0.0.1` only; other machines reach the app through Caddy over HTTPS. The db and api containers have `restart: unless-stopped`.
- `scripts/setup-gate-laptop.ps1` (run once as Administrator; `-WhatIf` to preview, `-Uninstall` to remove) registers scheduled tasks: the worker at logon (restarted every minute if it stops), the guard screen in Edge kiosk mode at logon, and the nightly backup; it also turns off sleep on mains power and syncs the clock.
- Clock: Windows time sync on; all stored times are UTC.
- Backups: `scripts/backup.ps1` runs `pg_dump -Fc` inside the db container at 02:00 and keeps 7 days in a folder outside the repository (default `~\gate-backups`; point it at a second disk or USB). `scripts/restore.ps1` restores into a new database by default, so a backup can be tested without touching the live one. Plate images are not backed up (retention deletes them anyway).

Step-by-step: [deployment.md](deployment.md). Checks before the pilot: [security-checklist.md](security-checklist.md).

**Development**: Postgres via Compose; API with `uvicorn --reload`; frontend with `npm run dev` (Vite proxies `/api`); worker against a recorded video file.

### 11.1 Configuration (`.env`)

| Variable | Used by | Purpose |
|---|---|---|
| `POSTGRES_*`, `DATABASE_URL` | db, api | Database |
| `SECRET_KEY` | api | Reserved (sessions are random tokens and do not use it) |
| `CORS_ORIGINS` | api | Dev only (Vite origin) |
| `MEDIA_DIR` | api | Image store |
| `MODEL_DIR` | api, worker | Model files + manifest |
| `WORKER_TOKEN` | api, worker | Worker authentication |
| `CONFIDENCE_THRESHOLD`, `DUPLICATE_WINDOW_SECONDS`, `IMAGE_RETENTION_DAYS`, `UNRESOLVED_AFTER_MINUTES` | api | Defaults for `settings` (the Settings page overrides them) |
| `MAX_UPLOAD_MB`, `MAX_IMAGE_MEGAPIXELS` | api | Upload limits |
| `LOGIN_MAX_FAILURES`, `LOGIN_MAX_FAILURES_PER_IP`, `LOGIN_WINDOW_MINUTES` | api | Login rate limit |
| `API_DOCS` | api | Swagger at `/api/docs` (off by default) |
| `COOKIE_SECURE`, `SESSION_IDLE_HOURS`, `SESSION_MAX_DAYS` | api | Sessions |
| `API_URL`, `CAMERA_SOURCE`, `CAMERA_ID`, `CAMERA_NAME`, `DETECT_EVERY_N`, `ROI`, `BEST_K`, `MIN_CROP_QUALITY`, `EMIT_AFTER_SECONDS`, `WORKER_QUEUE_MAX`, `ORT_THREADS` | worker | Capture and processing |

## 12. Performance budget

Target: Allow/Check on screen ≤ 2 s after the plate is readable; ≥ 5 processed fps on a CPU laptop (PRD §7).

| Stage | Budget (CPU, ONNX/OpenVINO) |
|---|---|
| Capture + resize to ROI | ≤ 10 ms |
| Plate detection (nano/small, 640 px) | ≤ 60 ms |
| Tracking + crop scoring | ≤ 10 ms |
| Collect K best crops | ≤ 1.5 s (bounded by emit rule) |
| OCR on K crops (batched) | ≤ 100 ms |
| Grammar + vote | ≤ 5 ms |
| API: decide + DB insert + SSE | ≤ 50 ms |

If detection is too slow: smaller input size, INT8 quantisation, larger `DETECT_EVERY_N`, tighter ROI. Each entry records `latency_ms` per stage, so the latency study (PRD E-6) comes from real data.

**Measuring.** `gate-bench --source video.mp4 [--every N] [--threads T] [--repeat R] [--json]` runs the real worker loop (detect, track, crop buffer, OCR, vote, grammar, JPEG) on a file as fast as possible with no API, and prints processed frames/s and p50/p95/max per stage. Decoding is timed apart because the live worker decodes in its own thread. The live worker logs the median of each stage with every heartbeat (`processed 8.3 fps ... (median detect 24 ms, track 0 ms, read 9 ms)`). ONNX Runtime threads per model come from `ORT_THREADS`; sessions use full graph optimisation.

**Results (VID-18, 2026-12-20)**: Intel Core i5-10300H (4 cores, 8 threads), ONNX Runtime 1.32 CPU, `det-oim-yolov9t384-v1` + `ocr-fpo-cctxs-v2`, synthetic 1280×720 25 fps video with 10 cars, detection on every frame, FP32:

| `ORT_THREADS` | Processed fps | Detect p50 / p95 (ms) | Read one vehicle p50 (ms) |
|---|---|---|---|
| 1 | 24.8 | 38 / 51 | 12 |
| 2 | 34.0 | 25 / 46 | 8 |
| 4 | 36.9 | 26 / 35 | 9 |
| default | 29.2 | 21 / 79 | 10 |

Decode p50 3 ms; tracking under 1 ms. Detection is the bottleneck. The 5 fps target is met about 5–7 times over even on one thread, so with the default `DETECT_EVERY_N=3` a 25 fps camera needs about 8 detections/s, roughly a fifth of one core. Recommended: `ORT_THREADS=2` (near-best speed, leaves cores for the camera reader, Docker and the browser; the default thread count had the worst tail latency). **INT8 and OpenVINO were not adopted**: not needed for speed on this class of laptop, and INT8 must first show it holds accuracy on the locked test set (needs ACC-01/02 data and the `onnx` package). Revisit for weaker hardware (STR-05). Re-run `gate-bench` on the real gate video once recorded (VID-19), since real frames have more clutter than the synthetic scene.

## 13. Failure handling

| Failure | Behaviour |
|---|---|
| Camera disconnects | Worker retries with backoff; heartbeat reports offline; guard screen shows a red "Camera offline: check vehicles manually" banner |
| Worker crashes | Heartbeat stops → same banner; scheduled task restarts it |
| API unreachable from worker | Worker queues reads in memory and retries; the guard screen shows "disconnected" |
| SSE drops | `EventSource` reconnects; on reconnect the screen refetches today's entries so nothing is missed |
| Model fails to load at start-up | `/health` reports it; recognition endpoints return 503; guard screen shows the error. Never Allow |
| OCR returns nothing / garbage | Entry saved as Check `UNREADABLE` or `INVALID_FORMAT` |
| Database down | API returns 503; worker queues; screen shows disconnected |
| Disk nearly full | Retention job also checks free space and warns admins in `/health` |

## 14. Evaluation hooks

- `eval/` scripts import `anpr_core` directly and run it on the locked test set, so reported accuracy uses the same code as the system (D3).
- Every entry stores raw, auto-corrected and guard-corrected plates, confidence, `frames_used`, `model_version` and `latency_ms`. Pilot data therefore gives real-world accuracy (guard corrections = errors) and latency without extra logging.
- `GET /entries/export.csv` with an admin-only `include_reads=true` flag exports corrections as labelled samples for a later fine-tuning round (stretch goal).

## 15. Testing

| Level | What | Where |
|---|---|---|
| Unit | Grammar parsing and correction, voting, decision rules, duplicate window, search normalisation | `core/tests`, `backend/tests` |
| Service | Entry creation, correction and resolution against a test Postgres (Docker) | `backend/tests` |
| API | Auth, role checks (guard cannot reach admin routes), upload limits | `backend/tests` with `TestClient` |
| Pipeline | Fixed sample images and a short video with known plates; checks reads and that one video produces exactly one entry per vehicle | `core/tests`, `worker/tests` (small fixtures; large data stays out of git) |
| Model | Accuracy and latency on the locked test set | `eval/` (not in CI) |
| Manual | Guard screen walkthrough and pilot checklist | `docs/` |

CI (GitHub Actions) runs lint, unit/API tests, `pip-audit`, frontend build and `npm audit`.

## 16. Build order

Phases follow PRD §10. Task-level detail (owners, dependencies, done-when checks) is in the [implementation plan](implementation-plan.md); its phase names are shown in brackets.

| Phase | Weeks | Architecture pieces |
|---|---|---|
| 1 *(MVP)* | 1–2 | Alembic + core tables (`users`, `sessions`, `registered_vehicles`, `entries`, `visit_purposes`, `audit_log`, `settings`); auth and users; `anpr_core` types and interfaces; adapters for a **pretrained** detector and OCR; model manifest and loader; grammar v1 (normalise + validate) |
| 1 *(MVP)* | 3–4 | `read_plate`; decision service; image store; `/recognitions`; entries API (list, correct plate, resolve); vehicle CRUD + import; guard screen in photo mode with correction and visitor form; admin vehicles, users and entries list. **MVP milestone** |
| 1 *(Accuracy)* | 5–8 | Evaluation harness in `eval/`; fine-tuned detector + OCR exported to ONNX and registered in the manifest; grammar v2 (position-aware correction); rectification if it helps; calibrated confidence threshold; app switched to fine-tuned `model_version` |
| 2 *(Video and live camera)* | 9–12 | `gate_worker` (latest-frame reader, tracking, best crops, voting, posting, heartbeat); `/worker/*`; `cameras` table; SSE; duplicate window; camera status; unresolved job; manual entry; Caddy HTTPS |
| 2 *(Admin and reports)* | 13–14 | `pg_trgm` search (exact/partial/fuzzy), near-match suggestions, entry detail, reports, CSV export, settings, purposes admin, audit viewer, retention job; OpenVINO/INT8 tuning. **Feature freeze** |
| 2 *(Pilot and hardening)* | 15–17 | Kiosk mode, auto-start, backups, security checklist, pilot, evaluation runs, docs |

## 17. Open decisions

| # | Question | Default until decided |
|---|---|---|
| O1 | OCR model: fast-plate-ocr vs PaddleOCR rec | Pretrained model in the MVP; decide after the baseline + fine-tuning comparison (weeks 5–7) |
| O2 | Detector predicts 4 corners (keypoints) for rectification, or plain boxes | Plain boxes first; add keypoints if skewed plates hurt accuracy |
| O3 | Expired registration (`valid_until` passed): Check or Allow with warning | Check (`EXPIRED`) |
| O4 | Image retention period | 30 days |
| O5 | Laptop OS for the pilot (Windows assumed) | Windows + Docker Desktop |
| O6 | Whether reports need PDF export | CSV only |
