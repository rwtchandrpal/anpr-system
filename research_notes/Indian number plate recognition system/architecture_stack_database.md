# Software Architecture, Technology Stack, Database Design and Feature Scoping for a Student ANPR System

Scope: the "everything around the model" part of the project. This covers how components talk to each other, which stack to use and why, how to model plates and detections in a database, and which features belong in an MVP versus later. Detection/OCR model accuracy, datasets and Indian plate formats are covered by other researchers.

Labelling convention used throughout: **[Fact]** = backed by the cited source; **[Inference]** = my reasoning from the cited facts; **[Recommendation]** = my engineering advice for a 5-person B.Tech team. Research date: 20 Dec 2026.

---

## 1. Architecture: components, how they communicate, and where tracking / multi-frame voting belong

### Takeaway
Use a **modular monolith plus one separate inference worker process**. The API handles image uploads synchronously, short enough for a single HTTP request. Video and RTSP streams go to a long-running worker process that does detection, tracking, OCR and multi-frame voting, then writes **one aggregated event per tracked vehicle** to PostgreSQL. The dashboard gets live updates over Server-Sent Events (SSE). Store images on the filesystem with relative paths in the DB. Microservices, Kafka, Kubernetes and MinIO are not justified at this scale.

### Cited Findings
- **[Fact]** FastAPI's own docs say `BackgroundTasks` suits small jobs such as sending an email notification. For "heavy background computation" that doesn't need to share memory with the app, they suggest "bigger tools like Celery", which "require more complex configurations, a message/job queue manager, like RabbitMQ or Redis, but they allow you to run background tasks in multiple processes, and especially, in multiple servers." — [FastAPI: Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- **[Fact]** Ultralytics tracking mode assigns persistent IDs (`result.boxes.id`) across frames. The docs say "Track IDs depend on tracker state across consecutive frames": a standalone image cannot produce meaningful persistent IDs, and `boxes.id` is `None` when no IDs are assigned. — [Ultralytics Track mode docs](https://docs.ultralytics.com/modes/track/)
- **[Fact]** When frames are read one at a time with OpenCV, `persist=True` lets the tracker "carry IDs from one frame to the next". The docs advise **a separate model instance per independent stream**, for example one model per video inside a `ThreadPoolExecutor`. `stream=True` iterates results "to avoid holding every frame in memory", which suits long videos and live cameras. — [Ultralytics Track mode docs](https://docs.ultralytics.com/modes/track/)
- **[Fact]** As of late 2026 the Ultralytics docs list seven trackers: the default "Ultralytics Tracker" (`ultralytics-tracker.yaml`), BoT-SORT, ByteTrack, OC-SORT, Deep OC-SORT, FastTracker and TrackTrack. ByteTrack "is the lightweight baseline" with no appearance model and no camera-motion compensation. BoT-SORT "extends ByteTrack with camera-motion compensation and optional ReID." — [Ultralytics Track mode docs](https://docs.ultralytics.com/modes/track/)
  - Note for the report writer: the brief mentions only ByteTrack/BoT-SORT. The current docs have a newer default tracker, so the report should not say BoT-SORT is the default without checking the installed version.
- **[Fact]** SSE is one-way: "you can't send events from a client to a server". The browser `EventSource` reconnects automatically by default, and the server can set the retry delay. Without HTTP/2, SSE is limited to **6 open connections per browser per domain**, which "can be especially painful when opening multiple tabs". Over HTTP/2 the default is 100 streams. — [MDN: Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
- **[Fact]** FastAPI is a subclass of Starlette and inherits WebSocket support. — [FastAPI Features](https://fastapi.tiangolo.com/features/)
- **[Fact]** The MinIO community repository is archived. The README says "THIS REPOSITORY IS NO LONGER MAINTAINED", that the community edition "is now distributed as source code only", and that "We will no longer provide pre-compiled binary releases". The source is AGPLv3. — [minio/minio on GitHub](https://github.com/minio/minio). Secondary reporting: maintenance mode was announced on 3 Dec 2025, and the community web console was removed earlier in 2025 — [InfoQ, Dec 2025](https://www.infoq.com/news/2025/12/minio-s3-api-alternatives); [Blocks & Files, Jun 2025](https://blocksandfiles.com/2025/06/19/minio-removes-management-features-from-basic-community-edition-object-storage-code/)

### Inferences
**Component diagram ([Recommendation]):**

```
 [Image upload (browser)]──HTTP multipart──┐
                                            ▼
 [Webcam / RTSP / video file] ──► [Inference Worker process]        [FastAPI API process]
                                   │ OpenCV capture (frame skip)     │ auth (JWT), RBAC
                                   │ YOLO plate detector             │ REST endpoints
                                   │ tracker (persist=True)          │ /events SSE stream
                                   │ crop + preprocess               │ sync pipeline for single images
                                   │ OCR (per track, best K frames)  │   (shares the same pipeline module)
                                   │ format validation + correction  │
                                   │ multi-frame vote → 1 event      │
                                   ▼                                 ▼
                         [Shared Python package: anpr_core]  ◄── imported by both
                                   │
                                   ▼
                    PostgreSQL (vehicles, detections, cameras, users, audit_log, watchlist)
                    Filesystem /media/{yyyy}/{mm}/{dd}/{uuid}_full.jpg, _crop.jpg
                                   │
                    LISTEN/NOTIFY or Redis pub/sub ──► API ──SSE──► React dashboard
```

- **[Inference]** Why the worker is a separate process. Video inference is CPU/GPU bound and long-running. Running it inside the web server's event loop or in `BackgroundTasks` would block or starve the request handlers. FastAPI's docs explicitly steer heavy computation to separate processes. A dedicated `python worker.py --camera cam01` process per stream follows Ultralytics' "one model per stream" advice. It is also easier to debug than Celery, because each camera is a plain loop with plain logs.
- **[Recommendation]** Use a queue in two stages:
  1. **MVP:** no broker. Single-image uploads run synchronously in the API process, with the model loaded once at startup. A ~50–300 ms inference is fine inside one request. Videos/RTSP run in the worker process, which writes directly to PostgreSQL.
  2. **If needed later**, for example for batch uploads of many images or videos: add **Redis + RQ** (simpler than Celery) or a PostgreSQL-backed job table (`SELECT … FOR UPDATE SKIP LOCKED`). Celery/RabbitMQ is over-engineering for this scale. (RQ and SKIP LOCKED were not verified against their docs in this pass; see Gaps.)
- **[Inference]** Tracking and multi-frame voting belong in the worker, before the database, not in the DB layer or the frontend:
  - The tracker gives every vehicle/plate a `track_id`. The worker keeps an in-memory dict `{track_id: [ (ocr_text, per-char confidences, crop quality, frame_ts), … ]}`.
  - When a track ends (not seen for N frames) or reaches K good readings, the worker runs **character-position-wise confidence-weighted voting** over the readings. It validates the result against the Indian format regex/grammar and emits **exactly one detection event**, together with the best crop (highest confidence × sharpness).
  - This turns a 30-fps stream into one row per vehicle passage rather than hundreds. It also cuts OCR errors, because one bad frame gets outvoted. This is a defensible academic contribution: the team can measure single-frame versus voted accuracy.
- **[Inference]** For live dashboard updates, SSE is preferable to WebSockets here, because the traffic is one-way (server → dashboard "new detection" / "watchlist alert"). It reconnects automatically and needs no extra protocol handling. For a handful of operator tabs the 6-connection HTTP/1.1 limit is not a problem; serve behind HTTP/2 (e.g. Caddy/nginx) if it becomes one. Use WebSockets only if you later need bidirectional control, such as starting or stopping a camera from the UI. The worker → API notification can use PostgreSQL `LISTEN/NOTIFY`, which avoids adding Redis (not verified in this pass), or simply have the dashboard poll every 3–5 s for the MVP.
- **[Recommendation]** Image storage: use the local filesystem (a Docker volume) with **relative paths** in the DB, organised by date. Serve images through an authenticated API route, not a public static directory, because vehicle images are personal data. Don't adopt MinIO in late 2026: the community edition is archived and source-only. If object storage is wanted for a cloud demo, use a managed S3-compatible bucket behind a small storage-adapter interface (`save(bytes) → key`, `open(key)`), so the switch is one class.
- **[Inference]** Authentication/authorisation sits in the API only. The worker trusts the DB, not the network: it is not exposed to the internet.
- **[Inference]** Logging/monitoring is cross-cutting (see §6).

### Gaps
- I didn't verify current docs for PostgreSQL `LISTEN/NOTIFY`, `SKIP LOCKED` or Python RQ in this pass. The recommendation relies on well-known behaviour and should be checked against [PostgreSQL NOTIFY docs](https://www.postgresql.org/docs/current/sql-notify.html) and the RQ docs before citing.
- I found no published benchmark comparing single-frame versus multi-frame-voted OCR accuracy specifically for Indian plates. The team would have to measure it, which makes it a research opportunity.

---

## 2. API design and request flow

### Takeaway
About 15 REST endpoints cover the whole system. Design them around the two core resources, **vehicles** (registry) and **detections** (events), plus a review/verification sub-resource. Enforce object- and function-level authorisation on every endpoint, because the OWASP API Top 10 ranks broken authorisation as the #1 and #5 API risks.

### Cited Findings
- **[Fact]** OWASP API Security Top 10 (2023):
  - API1 Broken Object Level Authorization: "endpoints that accept object IDs need access checks on every data lookup".
  - API2 Broken Authentication.
  - API3 Broken Object Property Level Authorization.
  - API4 Unrestricted Resource Consumption.
  - API5 Broken Function Level Authorization: admin versus regular functions.
  - API6 Unrestricted Access to Sensitive Business Flows.
  - API7 SSRF.
  - API8 Security Misconfiguration.
  - API9 Improper Inventory Management: exposed debug/deprecated endpoints.
  - API10 Unsafe Consumption of APIs.
  - Source: [OWASP API Security Top 10 2023](https://api-security.owasp.org/editions/2023/en/0x11-t10)
- **[Fact]** FastAPI generates interactive OpenAPI docs (Swagger UI and ReDoc) automatically, validates requests with Pydantic, has a dependency-injection system, and integrates security schemes including "OAuth2 (also with JWT tokens)", HTTP Basic and API keys. — [FastAPI Features](https://fastapi.tiangolo.com/features/)

### Inferences
**[Recommendation]** Endpoint sketch (illustrative, not final code):

| Method & path | Purpose | Role |
|---|---|---|
| `POST /auth/login` → JWT access (+ refresh) | Login | all |
| `GET /auth/me` | Current user | all |
| `POST /detections/upload` (multipart image, `camera_id`) | Run pipeline synchronously; return plate text, confidence, bbox, crop URL, matched vehicle | operator |
| `GET /detections?plate=&camera_id=&from=&to=&status=&min_conf=&page=` | Event search/filter | viewer+ |
| `GET /detections/{id}` | Event detail (raw OCR, normalised text, per-char conf, images) | viewer+ |
| `PATCH /detections/{id}/verify` body `{corrected_plate, action: confirm/correct/reject}` | Human review; may relink to another vehicle; writes audit log | reviewer |
| `GET /review-queue` | Detections with `status='pending_review'` (low conf / invalid format / fuzzy collision) | reviewer |
| `GET /vehicles?q=&status=` | Registry search (exact, prefix, partial, fuzzy) | viewer+ |
| `GET /vehicles/{id}` and `/vehicles/{id}/detections` | Vehicle + history | viewer+ |
| `PATCH /vehicles/{id}` (status authorised/blacklisted, notes) | Watchlist management | admin |
| `POST /vehicles/merge` `{source_id, target_id}` | Merge duplicates created by OCR errors | admin |
| `GET/POST /cameras` | Camera/location registry | admin |
| `GET /events/stream` (SSE) | Live detections and alerts | viewer+ |
| `GET /reports/detections.csv?from=&to=` | Export | admin |
| `GET /stats/summary?from=&to=` | Dashboard counts per hour/camera | viewer+ |
| `GET /health`, `GET /ready` | Liveness / DB+model readiness | unauthenticated, no data |
| `GET /media/{key}` | Authenticated image serving | viewer+ |

- **[Inference]** Flow for a single uploaded image:
  1. Validate the upload: size limit and MIME check (OWASP API4/API8).
  2. Save the original image.
  3. Detect the plate, crop it and preprocess.
  4. Run OCR, then normalise (uppercase, strip spaces/hyphens) and validate the format.
  5. In one DB transaction: upsert the vehicle, insert the detection, update the vehicle's `last_seen` and `detection_count`, and check the watchlist.
  6. Notify SSE subscribers and return the response.
- **[Inference]** The worker path is the same from step 4, but writes one aggregated event per track.
- **[Recommendation]** Protect against OWASP API1/API5 with a FastAPI dependency such as `require_role("reviewer")` on mutation endpoints. Rate-limit `/auth/login`. Disable Swagger UI (`docs_url=None`) or put it behind auth in any public demo deployment (API9).

### Gaps
- No primary source compares JWT versus server-side session cookies specifically for small dashboards. Either works. Cookie sessions with HttpOnly+SameSite avoid storing JWTs in `localStorage` (an XSS exposure). I haven't cited this here, so check it against the OWASP Session Management Cheat Sheet before stating it.

---

## 3. Technology stack trade-offs

### Takeaway
**[Recommendation]** Python end to end on the server: **OpenCV + Ultralytics YOLO (for an open-source academic project) exported to ONNX Runtime**, **FastAPI + SQLAlchemy 2/SQLModel + Alembic**, **PostgreSQL**, **React + Vite + a component library (e.g. MUI/Ant Design/shadcn)**, all run with **Docker Compose**. The deciding factors are: the ML ecosystem is Python-only in practice; FastAPI gives typed validation and free OpenAPI docs; PostgreSQL gives unique constraints, transactions and trigram fuzzy search that this workload needs. Licensing is the one real trap: Ultralytics is AGPL-3.0.

### Cited Findings
**Detection framework licensing**
- **[Fact]** Ultralytics offers two licences. AGPL-3.0 is free and "the right one for you if you are comfortable open-sourcing your entire project under AGPL-3.0". An Enterprise Licence is "required if you want to use Ultralytics YOLO without open-sourcing your entire project". Deployment "through a SaaS platform, API, or other private system" still requires AGPL compliance or an Enterprise Licence, and compliance means "publicly releasing the complete corresponding source code for the entire derivative work". AGPL is described as suitable for "University coursework" and "Personal projects, learning, and experimentation". — [Ultralytics Licensing](https://www.ultralytics.com/license)
- **[Fact]** YOLOX (Megvii) is Apache-2.0 licensed. It provides an ONNX export plus ONNX Runtime demo, TensorRT (C++/Python) and OpenVINO (C++/Python) deployment demos. The most recent dated update in the README is 2023-02-28, and there are no GitHub releases, so it is effectively unmaintained. — [Megvii-BaseDetection/YOLOX](https://github.com/Megvii-BaseDetection/YOLOX)
- **[Fact]** RT-DETR (lyuwenyu) is Apache-2.0 licensed and has RT-DETR (CVPR 2024, "DETRs Beat YOLOs on Real-time Object Detection") and RT-DETRv2 implementations in PyTorch and Paddle. RT-DETRv4 was released on 2025-11-18 in a separate repo. A 2023 update mentions deployment support for ONNX Runtime, TensorRT and OpenVINO. — [lyuwenyu/RT-DETR](https://github.com/lyuwenyu/RT-DETR). Secondary confirmation of the Apache-2.0 status of both: [Roboflow blog](https://roboflow.com/blog/best-commercially-usable-object-detection-models). Model weights may carry separate terms; this was not checked.

**Backend framework**
- **[Fact]** FastAPI provides: automatic OpenAPI docs with Swagger UI and ReDoc, enabling "automatic client code generation in many languages"; validation via Pydantic; a dependency-injection system; integrated security (OAuth2/JWT, API keys); WebSocket support via Starlette. — [FastAPI Features](https://fastapi.tiangolo.com/features/)
- **[Fact]** Django's admin (docs version 6.1) "reads metadata from your models to provide a quick, model-centric interface where trusted users can manage content". Its "recommended use is limited to an organization's internal management tool. It's not intended for building your entire front end around." For process-centric interfaces, "it's probably time to write your own views." — [Django admin docs](https://docs.djangoproject.com/en/stable/ref/contrib/admin/)

**Database**
- **[Fact]** PostgreSQL `pg_trgm` provides `similarity()` (0 to 1), the `%` operator (threshold `pg_trgm.similarity_threshold`, **default 0.3**), and `word_similarity`. Its GIN/GiST trigram indexes support `LIKE`/`ILIKE` with non-left-anchored patterns (e.g. `'%foo%bar'`), regex and similarity searches. Distance ordering `<->` is efficient with GiST but not GIN. Comparisons are case-insensitive by default. — [PostgreSQL pg_trgm docs](https://www.postgresql.org/docs/current/pgtrgm.html)
- **[Fact]** PostgreSQL `fuzzystrmatch` provides `levenshtein(a,b)` with optional insert/delete/substitute costs (default 1) and a 255-character limit, plus `levenshtein_less_equal(a,b,max_d)` as "an accelerated version … for use when only small distances are of interest". — [PostgreSQL fuzzystrmatch docs](https://www.postgresql.org/docs/current/fuzzystrmatch.html)
- **[Fact]** PostgreSQL unique constraints automatically create a B-tree index. A uniqueness rule that applies only to some rows can be enforced with a **unique partial index**. Exclusion constraints (`EXCLUDE USING gist`) generalise uniqueness to other operators, such as overlap. — [PostgreSQL Constraints docs](https://www.postgresql.org/docs/current/ddl-constraints.html)
- **[Fact]** BRIN indexes are "designed for handling very large tables in which certain columns have some natural correlation with their physical location within the table". The docs' example is an order-date column, where earlier orders appear earlier in the table. — [PostgreSQL BRIN docs](https://www.postgresql.org/docs/current/brin.html)

**Object storage**
- **[Fact]** The MinIO community edition is archived, unmaintained and source-only. — [minio/minio](https://github.com/minio/minio)

### Inferences
**[Inference] Python vs JS/TS for the CV side.** YOLO training and export, OpenCV, PaddleOCR/EasyOCR/Tesseract wrappers and ONNX Runtime all have Python as their first-class API. A Node/Express backend would push inference into a separate Python service anyway, which means two languages, two runtimes and an extra network hop for no benefit at this scale. TypeScript belongs on the frontend only.

**[Inference] Backend comparison:**

| Criterion | FastAPI | Django + DRF | Flask | Node/Express |
|---|---|---|---|---|
| ML model in same process | Yes (Python) | Yes (Python) | Yes (Python) | No (needs separate Python service) |
| Request validation | Built-in via Pydantic type hints | DRF serializers | Manual / extensions | Manual / zod etc. |
| Auto API docs | Built-in Swagger/ReDoc | Via extra package (drf-spectacular) | Extensions | Extensions |
| Async / SSE / WebSocket | Native (Starlette) | Supported (ASGI, Channels for WS) but less idiomatic | Limited | Native |
| Auth & admin out of the box | No: build JWT/RBAC (~1 day) | **Yes:** users, groups, permissions, admin UI | No | No |
| ORM / migrations | Choose: SQLAlchemy + Alembic | Built-in ORM + migrations | Choose | Prisma/TypeORM |
| Learning curve for students | Low–medium | Medium (conventions) | Low | Low (but split stack) |

- **[Recommendation]** Choose FastAPI for a React SPA dashboard plus ML in the same language. It has typed contracts, free OpenAPI docs (handy for the viva and for the frontend team) and simple SSE.
- **[Inference]** Django is a legitimate alternative if the team wants the built-in admin for the review queue and user management. The admin is explicitly intended for trusted internal users, which matches ANPR operators. If the team picks Django, they could skip React and use Django templates + admin, which cuts frontend work but also cuts what the frontend member learns.
- **[Inference]** Flask has no advantage over FastAPI here.

**[Inference] Database comparison.** The workload is relational:
- vehicles 1—N detections, cameras 1—N detections, users 1—N reviews/audit entries;
- hard uniqueness on the normalised plate number;
- multi-row transactions (insert detection + update vehicle counters + audit log atomically);
- joins for reports;
- fuzzy text search for OCR near-misses.

PostgreSQL covers all of these natively: unique constraints, FK actions, transactions, `pg_trgm` and `fuzzystrmatch`. MongoDB can do unique indexes and multi-document transactions, but joins (`$lookup`) and trigram-style fuzzy matching are less natural, and the schema-flexibility advantage doesn't matter because the event schema is stable. (MongoDB docs were not fetched in this pass; see Gaps.)
- **[Recommendation]** Use PostgreSQL from day one, even for the prototype, via Docker. SQLite looks easier but lacks `pg_trgm`/`fuzzystrmatch` and concurrent-writer behaviour, so a later migration would rewrite the fuzzy-search and dedup logic, which is the most interesting part.

**[Inference] ORM.** Use SQLAlchemy 2.x, or SQLModel (which shares Pydantic models with FastAPI), plus Alembic for versioned migrations. Raw SQL is acceptable for the fuzzy-match queries. Versioned migrations also give a clean record of schema evolution for the project report.

**[Inference] Inference runtime.** Train with Ultralytics (or YOLOX/RT-DETR), then **export to ONNX and run it with ONNX Runtime** in the worker. This decouples serving from the training framework and usually runs faster on CPU. Under AGPL, though, exporting to ONNX does not by itself obviously remove the licence obligations on weights trained with Ultralytics code; that is a legal question (see Gaps).

**[Recommendation] Licensing decision.**
- The team should publish the repo openly (e.g. GitHub, AGPL-3.0 licence file) if they use Ultralytics. This is compatible with "University coursework".
- If any member plans to commercialise or keep code closed, use an Apache-2.0 detector (RT-DETR/RT-DETRv2, YOLOX, or others) from the start, or budget for the Enterprise licence.
- YOLOX is Apache-2.0 but stale since 2023. RT-DETR is maintained and Apache-2.0 but heavier to train.
- This is engineering guidance, not legal advice.

**[Recommendation] Frontend.** React + Vite + TypeScript, a component library (MUI or Ant Design have ready-made data tables, date-range pickers and forms), TanStack Query for API caching, and a chart library (Recharts/ECharts) for stats. Vite/React docs were not fetched; these are mainstream, low-risk choices.

**[Recommendation] Deployment progression:**
1. Local dev with a Docker Compose stack of `postgres`, `api`, `worker`, `frontend` (nginx serving the built SPA) and optionally `caddy` for HTTPS/HTTP2.
2. Demo on a single cloud VM, or on a lab PC with a GPU, using the same Compose file.
3. Optional research extension: an edge device (Jetson / Raspberry Pi + accelerator) running only the worker and posting events to the central API. Avoid Kubernetes.

### Gaps
- MongoDB, SQLModel, Alembic, Vite/React, ONNX Runtime and Flask docs were not fetched in this pass. The comparisons above for those tools reflect established, widely-documented behaviour, but no citation was captured.
- Whether weights trained with AGPL Ultralytics code and exported to ONNX are "derivative works" is unresolved and contested. I found no authoritative legal source. Ultralytics' own page treats deployments as needing compliance or an enterprise licence.
- Apache-2.0 status of YOLOX and RT-DETR was read from the GitHub sidebars; licence terms for pretrained weights were not separately checked.

---

## 4. Database design: entities, constraints, deduplication and OCR-error handling

### Takeaway
Separate a small **`vehicles` registry** (one row per unique normalised plate) from an append-only **`detections` event log** (one row per sighting). Keep raw OCR, normalised text and human-corrected text side by side, so errors can be corrected and re-linked without losing history. Deduplicate at three layers:
1. tracker ID in the worker;
2. a same-plate + same-camera + time-window rule;
3. fuzzy matching (`pg_trgm` candidates → Levenshtein / OCR-confusion distance) that sends likely near-misses to a review queue instead of auto-merging them.

### Cited Findings
- **[Fact]** Unique constraints create B-tree indexes. Partial unique indexes enforce uniqueness on a subset of rows. `NULLS NOT DISTINCT` changes NULL handling in unique constraints. — [PostgreSQL Constraints](https://www.postgresql.org/docs/current/ddl-constraints.html)
- **[Fact]** FK `ON DELETE` options are NO ACTION (default), RESTRICT, CASCADE, SET NULL and SET DEFAULT. The docs advise CASCADE when the referencing row "cannot exist independently", and RESTRICT/NO ACTION for independent objects. — [PostgreSQL Constraints](https://www.postgresql.org/docs/current/ddl-constraints.html)
- **[Fact]** `pg_trgm` GIN/GiST indexes accelerate `LIKE '%…%'` and similarity queries. The default `%` threshold is 0.3. "A pattern with no extractable trigrams will degenerate to a full-index scan." — [pg_trgm](https://www.postgresql.org/docs/current/pgtrgm.html)
- **[Fact]** `levenshtein()` supports custom insert/delete/substitute costs. `levenshtein_less_equal()` is faster when only small distances matter. — [fuzzystrmatch](https://www.postgresql.org/docs/current/fuzzystrmatch.html)
- **[Fact]** BRIN suits very large append-only tables where a column such as a timestamp correlates with physical row order. — [PostgreSQL BRIN](https://www.postgresql.org/docs/current/brin.html)

### Inferences
**[Inference] Why separate the registry from the events:**
- **Normalisation:** vehicle attributes (status, notes, watchlist flag) live once, not repeated in thousands of detection rows.
- **History:** each sighting is immutable evidence, with its image, camera, time and confidence.
- **Corrections:** fixing an OCR error means re-pointing `detections.vehicle_id` and recording an audit entry, without rewriting history.
- **Analytics:** counts per camera/hour, first/last seen and dwell time all come from the event table.

This is also exactly the user's "register new vehicle or update existing" step: a registry upsert plus an event insert.

**[Recommendation] ER description:**
- `users` (PK id) 1—N `detections.reviewed_by`; 1—N `audit_log.user_id`.
- `roles`: simple enum column on users (`admin`, `reviewer`, `viewer`). A separate table is not needed.
- `cameras` (PK id; name, location text, lat/lon optional, direction `entry|exit|both`, rtsp_url (secret, not exposed via API), active) 1—N `detections`.
- `vehicles` (PK id; **UNIQUE plate_normalized**; plate_format `standard|BH|temporary|unknown`; status `unknown|authorised|blacklisted`; first_seen, last_seen, detection_count, notes, created_at, updated_at) 1—N `detections`.
- `detections` (PK id; FK camera_id; FK vehicle_id NULLABLE, because rejected/unreadable detections have no vehicle; captured_at; image_path, crop_path; bbox (4 ints or JSONB); det_confidence; ocr_raw_text; ocr_normalized; ocr_confidence; char_confidences JSONB/real[]; format_valid bool; track_id + source_session; frames_used int; status `auto_accepted|pending_review|verified|corrected|rejected`; corrected_plate; reviewed_by FK users; reviewed_at; model_version; created_at).
- `watchlist_alerts` (optional): (PK id; FK detection_id; FK vehicle_id; alert_type; acknowledged_by; acknowledged_at).
- `visits` / entry-exit sessions (optional, "good addition"): (PK id; FK vehicle_id; entry_detection_id; exit_detection_id NULL; entered_at; exited_at; dwell = generated column or view).
- `audit_log`: (PK id; FK user_id; action; entity_type; entity_id; before JSONB; after JSONB; at; ip).

**[Recommendation] DDL concepts (sketch only):**

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS fuzzystrmatch;

CREATE TABLE vehicles (
  id              bigserial PRIMARY KEY,
  plate_normalized text NOT NULL UNIQUE           -- e.g. 'MH12AB1234' (no spaces/hyphens, upper-case)
                  CHECK (plate_normalized ~ '^[A-Z0-9]{4,11}$'),
  status          text NOT NULL DEFAULT 'unknown'
                  CHECK (status IN ('unknown','authorised','blacklisted')),
  first_seen      timestamptz, last_seen timestamptz,
  detection_count int NOT NULL DEFAULT 0,
  notes           text
);
CREATE INDEX vehicles_plate_trgm ON vehicles USING gin (plate_normalized gin_trgm_ops);

CREATE TABLE detections (
  id            bigserial PRIMARY KEY,
  camera_id     int  NOT NULL REFERENCES cameras  ON DELETE RESTRICT,
  vehicle_id    bigint     REFERENCES vehicles ON DELETE SET NULL,
  captured_at   timestamptz NOT NULL,
  ocr_raw_text  text, ocr_normalized text, corrected_plate text,
  ocr_confidence real, char_confidences real[],
  status        text NOT NULL DEFAULT 'pending_review',
  track_key     text,               -- e.g. '<camera>:<session>:<track_id>'
  ...
);
CREATE INDEX det_vehicle_time ON detections (vehicle_id, captured_at DESC);
CREATE INDEX det_camera_time  ON detections (camera_id,  captured_at DESC);
CREATE INDEX det_review       ON detections (captured_at) WHERE status = 'pending_review';  -- partial index for the review queue
CREATE UNIQUE INDEX det_one_per_track ON detections (track_key) WHERE track_key IS NOT NULL; -- idempotent worker writes
-- Optional at large scale: CREATE INDEX det_time_brin ON detections USING brin (captured_at);
```

- **[Inference] Index choices.** B-tree composite `(vehicle_id, captured_at)` and `(camera_id, captured_at)` serve the two dominant queries: a vehicle's history, and a camera's feed in a date range. BRIN on `captured_at` only pays off at millions of rows. A student demo will have thousands to tens of thousands, so B-tree is enough. Mention BRIN as a scaling note.
- **[Inference] Partial unique index on `track_key`.** This makes the worker's write idempotent: if the worker crashes and retries, the same track cannot create two events.

**[Recommendation] Duplicate-detection logic, in order:**
1. **Within a stream (worker):** one event per tracker `track_id` (§1). This removes the bulk of duplicates.
2. **Re-appearance rule (DB/service):** if the same `plate_normalized` was recorded at the same camera within *T* seconds (configurable, e.g. 60–300 s for a gate), treat it as the same passage. Either skip the insert, or update the existing event's `frames_used` and best crop. Query: `SELECT … FROM detections WHERE camera_id=$1 AND vehicle_id=$2 AND captured_at > now() - interval '…'`, served by `det_camera_time`.
3. **Fuzzy near-miss check before creating a new vehicle:** if the plate is *not* found exactly, fetch candidates with `plate_normalized % $plate` (trigram GIN index). Then compute an OCR-aware edit distance in Python, where substitutions between confusable pairs (O↔0, I↔1, B↔8, S↔5, Z↔2, D↔0, G↔6) cost less than other substitutions. `levenshtein(a,b,ins,del,sub)` in SQL only supports uniform costs.
   - If a candidate is within distance ≤ 1 and was seen recently or at the same camera, **do not auto-merge**. Create the detection with `status='pending_review'` and a suggested `vehicle_id`, so a human decides.
   - Auto-merging risks silently conflating two genuinely different vehicles: real plates differing by one character exist.
4. **Why trigram alone is not enough for plates ([Inference], my calculation, not from a source):**
   - A normalised Indian plate like `MH12AB1234` is one "word" of 10 characters, which pg_trgm pads into ~11 trigrams.
   - One substituted middle character changes ~3 trigrams. Similarity ≈ 8 shared / 14 total ≈ 0.57, above the default 0.3 threshold, so near-misses are found.
   - Two unrelated plates from the same RTO (`MH12AB1234` vs `MH12CD5678`) share only the 4 prefix trigrams: ≈ 4/18 ≈ 0.22, below 0.3.
   - So the default threshold is a reasonable *candidate filter*. But similarity is position-insensitive and coarse on 10-char strings, which is why a second-stage edit distance is needed.
   - The team should tune the threshold empirically and report it: this is a small, measurable contribution.

**[Recommendation] Handling incorrect OCR:**
- Never overwrite `ocr_raw_text`. Store `ocr_normalized` (after the format-aware correction step) and `corrected_plate` (human) separately. The effective plate is `COALESCE(corrected_plate, ocr_normalized)`.
- Routing rules: low confidence, failed format regex, or a fuzzy collision → `pending_review`. High confidence + valid format + exact match or new plate → `auto_accepted`.
- A reviewer correction `PATCH /detections/{id}/verify` runs in one transaction:
  1. Upsert the vehicle for the corrected plate.
  2. Re-point `vehicle_id`.
  3. Recompute `detection_count`/`first_seen`/`last_seen` for both old and new vehicles. Better: derive these with a view or materialised view so they can't drift.
  4. Write an `audit_log` row with before/after values.
- An orphaned vehicle (zero detections) created by an OCR error can be deleted or merged (`POST /vehicles/merge`).
- Corrected samples become **new labelled training data**, which forms a human-in-the-loop improvement cycle. This is worth describing as a research contribution.

**[Recommendation] Search/filter:**
- Exact: `plate_normalized = $q`, using the unique index.
- Partial: `ILIKE '%' || $q || '%'`, using the trigram GIN, which supports non-anchored patterns. Patterns shorter than 3 characters fall back to a full-index scan, so require ≥ 3 characters in the UI.
- Fuzzy: `% $q ORDER BY similarity DESC`.
- Combine with `camera_id` and `captured_at BETWEEN` filters on detections, and use keyset pagination on `(captured_at, id)`.
- Normalise the user's query exactly like OCR output (strip spaces/hyphens, uppercase) before searching.

### Gaps
- No primary source found for OCR-confusion-weighted edit distance specifically for Indian plates. The confusable-pair list above is common practice, not a cited standard. The team could derive the pairs empirically from their own confusion matrix.
- Real-world duplicate-window values (T) for gates and toll points were not found in authoritative sources. This needs to be a configurable parameter.

---

## 5. Feature scoping: MVP vs good additions vs research-level, and legal exclusions

### Takeaway
The MVP should be a complete, reliable loop: image/video in → one validated plate event in the DB → searchable dashboard with a review queue. The "good additions" (watchlist alerts, entry/exit dwell time, multi-camera, CSV export) are cheap once the event model is right. Research value comes from measurable pipeline improvements (multi-frame voting, format-aware correction, confidence calibration, human-in-the-loop retraining), not from more dashboard widgets. Do not integrate VAHAN/Parivahan owner lookup: access is restricted to authorised entities under MoRTH policy.

### Cited Findings
- **[Fact, secondary]** MoRTH's "Policy for Data Sharing from National Transport Repository" was announced in August 2025. It covers datasets including VAHAN, SARATHI, e-Challan, eDAR and FASTag, and defines sharing methods and a "request and approval procedure". — [Indian Infrastructure, 21 Aug 2025](https://indianinfrastructure.com/2025/08/21/morth-announces-policy-on-data-sharing-from-national-transport-repository/)
  - Search-result summaries of legal commentary state that machine-to-machine access goes via the NIC API Exchange Gateway with PII masking, access controls such as secret keys and IP whitelisting, and access limited to authorised entities for approved uses — [Khaitan & Co summary PDF](https://www.khaitanco.com/sites/default/files/2025-09/Ergo%20-%20Data%20Sharing%20policy%20-%20MoRTH%20-%2016%20Septemeber%202025.pdf); [Mondaq](https://webiis08.mondaq.com/india/data-protection/1679838/policy-for-data-sharing-ministry-of-road-transport-and-highways). I couldn't retrieve the primary MoRTH PDF (the fetch returned only a header), so clause-level details are unverified.
  - Internet Freedom Foundation reports an RTI reply stating that sharing with private entities was discontinued — [IFF](https://internetfreedom.in/who-reads-your-vehicle-record-nic-gave-us-numbers-morth-gave-us-a-generic-webpage/). The date given in the search snippet (01.10.2026) was not verified on the page.
- **[Fact]** OWASP API4 (Unrestricted Resource Consumption) and API9 (Improper Inventory Management) apply to upload endpoints and leftover debug endpoints. — [OWASP API Top 10 2023](https://api-security.owasp.org/editions/2023/en/0x11-t10)

### Inferences
**[Recommendation] Feature classification:**

| Tier | Feature | Why / dependency |
|---|---|---|
| **MVP** | Image upload → detect → OCR → validate → store | Core loop |
| MVP | Video file / single webcam processing with tracking + one event per vehicle | Demonstrates real-time and dedup layer 1 |
| MVP | Vehicle registry upsert + detection history, exact/partial search, date/camera filters | Core DB value |
| MVP | Duplicate detection (track + time-window rule) | Without it the DB fills with junk |
| MVP | Login + 2–3 roles; low-confidence **review queue** with correct/confirm/reject | Turns OCR errors into a workflow; cheap and high-value |
| MVP | Health endpoint, structured logs | Debuggability |
| **Good additions** | Blacklist/whitelist (watchlist) with live SSE alert | Just a `status` column plus a check on insert |
| Good | Entry/exit sessions with dwell time (two cameras or a direction-tagged camera) | `visits` table; real use case (parking, campus gate) |
| Good | Multiple cameras/RTSP streams (one worker per camera) | Shows scalability without new architecture |
| Good | CSV export; simple PDF report | Admin utility |
| Good | Dashboard analytics: detections/hour, per camera, unique vehicles/day, review-queue size, avg confidence | SQL aggregates + chart lib |
| Good | Fuzzy near-match suggestions in review | Uses pg_trgm (§4) |
| Good | Audit log of every manual correction | Accountability; supports privacy story |
| **Research-level** | Multi-frame OCR voting vs single-frame, measured | Quantifiable contribution |
| Research | Indian-format-aware post-correction (position-dependent letter/digit constraints, BH-series grammar) with ablation study | Quantifiable contribution |
| Research | Confidence calibration and threshold tuning for the auto-accept vs review routing (precision/recall trade-off curve) | Ties ML metrics to operations |
| Research | Human-in-the-loop: reviewed corrections → periodic fine-tuning → measure improvement | Active-learning loop |
| Research | Edge deployment (Jetson/RPi) with latency/accuracy trade-off (FP16/INT8 ONNX) | Systems contribution |
| Research | Two-wheeler/two-row plates, night/IR, multi-plate frames | Harder data subsets |
| Avoid / out of scope | Owner lookup via VAHAN/Parivahan/mParivahan scraping or unofficial APIs | Restricted to authorised entities; scraping/third-party resale raises legal and privacy issues |
| Avoid | Microservices, Kafka, Kubernetes, MinIO cluster, face recognition | Over-engineering or privacy creep |
| Avoid (unless required) | Parking billing/payments | Out of scope and adds payment handling |

- **[Inference]** If the team wants "vehicle information", they can let admins **manually** enter metadata (owner type: staff/visitor, flat number, permit expiry) for a closed setting such as a college campus or housing society. This keeps the system self-contained and legal.

### Gaps
- I couldn't verify the primary text of the August 2025 MoRTH data-sharing policy, including whether any academic-research access route exists. The report writer should cite it only via the secondary sources above, or note that it is unverified.
- India's DPDP Act 2023 obligations for storing vehicle images and plate numbers are not covered here. They are assumed to be handled by the legal/security researcher.

---

## 6. Security, logging and monitoring, kept lightweight

### Takeaway
**[Recommendation]** Use the OWASP API Top 10 as a checklist (authorisation on every object/function, upload limits, no exposed debug endpoints, secrets out of code). Add JSON structured logs with a request/detection ID, `/health` and `/ready` endpoints, and an append-only audit log for human corrections. Prometheus/Grafana is optional and only worth adding if a member owns "observability" as their research angle.

### Cited Findings
- **[Fact]** OWASP API Top 10 2023 risks most relevant here:
  - API1 (object-level auth on endpoints taking IDs, e.g. `/detections/{id}`);
  - API2 (authentication);
  - API4 (resource consumption: unbounded uploads/video processing);
  - API5 (function-level auth: admin-only endpoints like merge/blacklist);
  - API8 (misconfiguration);
  - API9 (inventory: exposed docs/debug endpoints).
  - Source: [OWASP API Security Top 10 2023](https://api-security.owasp.org/editions/2023/en/0x11-t10)
- **[Fact]** FastAPI's security tooling supports OAuth2 with JWT, API keys and HTTP Basic, and its dependency injection can attach checks per route. — [FastAPI Features](https://fastapi.tiangolo.com/features/)
- **[Fact]** The Django admin is intended for trusted internal users only, which is relevant if Django is chosen for operator tooling. — [Django admin docs](https://docs.djangoproject.com/en/stable/ref/contrib/admin/)

### Inferences
- **[Recommendation]** Minimum security set:
  - bcrypt/argon2 password hashing;
  - role checks via a dependency on every mutating route;
  - image access only through an authenticated route;
  - upload size/type limits;
  - CORS locked to the dashboard origin;
  - `.env` for secrets (DB password, JWT secret, RTSP credentials), never committed;
  - HTTPS via Caddy in the demo;
  - Swagger disabled or protected in deployment;
  - a data-retention job (e.g. delete images older than N days, keep text events), which shows privacy-by-design.
- **[Recommendation]** Metrics worth logging per detection: `model_version`, per-stage latency (detect/OCR/DB ms), confidences and frames used. These are stored in the DB row itself, so analytics and the evaluation chapter come "for free" with no Prometheus. Add a `/stats/pipeline` endpoint that reports average latency and FPS per camera from recent rows.
- **[Inference]** Prometheus + Grafana adds two containers and configuration. A plain dashboard page built on SQL aggregates gives the same demo value for a student project.

### Gaps
- I didn't fetch OWASP cheat sheets (Authentication, Session Management, File Upload) or Prometheus/FastAPI instrumentation docs in this pass. The specific hardening recommendations above are standard practice but uncited here.
