<div align="right">Chapter 3</div>

---

<div align="center">

# PROBLEM SPECIFICATION

</div>

## 3.1 Existing Problem

The study of the present gate procedure (Section 1.2) identified the following concrete problems:

1. **The decision depends on a tag, not on the vehicle.** A tag only proves that a tag exists. A tag moved to another vehicle, or a copied tag, lets an unregistered vehicle pass unnoticed.
2. **Visitor details are written by hand.** Every untagged car is stopped while the guard writes its number, time and destination, which causes waiting at the gate and writing mistakes.
3. **The record is on paper and cannot be searched.** Finding one vehicle means turning pages, and the register can be damaged, lost or read by anyone at the desk.
4. **Registered vehicles leave no record.** Tagged vehicles pass without any entry, so there is no evidence of when a particular vehicle entered.
5. **No summary information is available.** Busy hours, daily visitor numbers and common visit purposes are unknown, so staffing and planning rely on guesswork.
6. **Off-the-shelf plate readers do not suit Indian plates.** Varied fonts, two-row layouts, BH-series plates and non-standard plates make reading the plate reliably part of the problem rather than a solved input, and cloud-based products would send personal data outside the campus.

## 3.2 Objectives of Project

1. To develop a recognition pipeline that detects and reads Indian number plates (standard state/RTO and BH series) from a photograph, a recorded video or a live camera on a CPU laptop.
2. To implement a safe Allow/Check decision that gives Allow only for an exact, confident, format-valid match with an active registered vehicle, and Check for every other case including system failures.
3. To provide a guard screen that shows the result within about two seconds, alerts the guard on Check, and lets the guard record a visitor's purpose or correct a misread plate in at most three clicks.
4. To record every vehicle passage as exactly one database entry that keeps the raw OCR output, all corrections and the model version.
5. To provide an administrator dashboard for managing registered vehicles (including CSV/Excel import), searching entries by exact, partial or misread plates, viewing reports and managing users and settings.
6. To protect personal data through server-side role checks, an audit log of sensitive actions, limited image retention, HTTPS and fully offline operation.
7. To measure recognition accuracy on Indian plates fairly, using plate-disjoint data splits and a locked test set, and to compare pretrained and fine-tuned models.

## 3.3 General Requirements

### 3.3.1 User Roles

| Role | Who | Main tasks |
|---|---|---|
| **Guard** | Security staff in the gate cabin | Watch the live result, handle Check entries (visitor purpose, outcome), correct misread plates, add a manual entry for an unreadable plate, see today's entries |
| **Admin** | Security office or college administration | Everything a guard can do, plus manage registered vehicles and users, search all entries, correct records, view reports and the audit log, change settings |
| **Worker** (system actor) | The inference process attached to the camera | Post one read per vehicle and a heartbeat, using a secret token; it cannot use any other route |

### 3.3.2 Functional Requirements

**Recognition**

- FR-1: Accept a vehicle photograph and return the plate text, confidence and plate box.
- FR-2: Normalise the text (uppercase, remove spaces, hyphens and the `IND` mark) and validate it against the standard and BH formats.
- FR-3: Correct look-alike characters by position, keeping the raw read, the corrected read and the list of changes; never correct silently.
- FR-4: Mark a read as low-confidence when its confidence is below a configurable threshold (default 0.80) or its format is invalid.
- FR-5: Process recorded video or a live camera (webcam or RTSP), track each vehicle, combine the reads of its best frames by voting and produce one entry per vehicle.
- FR-6: Ignore the same plate seen again within a configurable window (default 120 seconds).

**Guard screen**

- FR-7: Show each new vehicle with a large Allow (green) or Check (amber) card with text and icon, the plate, the plate crop, the reason and the time.
- FR-8: Play a sound and flash the card on Check; queue new Checks while one is being handled.
- FR-9: Provide a visitor form with plate and time pre-filled and a purpose pick-list; record the outcome as Allowed or Turned away.
- FR-10: Allow plate correction and re-run the decision; allow manual entry of an unreadable plate.
- FR-11: Update in real time without page refresh, show a camera-offline banner and mark the screen stale when the live connection drops.
- FR-12: Mark Check entries that are not handled within a set time (default 10 minutes) as Unresolved.

**Administration**

- FR-13: Add, edit, deactivate and block registered vehicles; import them from CSV/Excel with a preview and per-row errors.
- FR-14: Search entries by exact, partial and fuzzy plate, with date, type, decision and outcome filters; export results to CSV.
- FR-15: Show entry details with the plate crop, raw and corrected reads, confidence and audit trail.
- FR-16: Show reports of entries per day and per hour, registered vs. visitor counts and visitor purposes for a date range.
- FR-17: Manage users, visitor purposes and runtime settings; view the audit log.

### 3.3.3 Non-Functional Requirements

- **Security:** passwords hashed with Argon2id; server-side sessions in `HttpOnly`, `Secure`, `SameSite=Strict` cookies; login rate limiting; role checked on every route with deny-by-default; HTTPS on the LAN; plate images served only to logged-in users; no stack traces in error responses; secrets only in an environment file.
- **Safety of advice:** a low-confidence or invalid read always gives Check; any failure of camera, model or database gives Check or a visible offline state, never Allow.
- **Usability:** the guard screen is readable from about one metre, shows one result at a time and never uses colour as the only signal; a visitor entry takes at most three clicks.
- **Performance:** a single photo is processed in at most 2 seconds; live video reaches at least 5 processed frames per second on a CPU laptop, with the result on screen within about 2 seconds of the plate becoming readable.
- **Portability:** the database, API and web server start with one Docker Compose command; the application runs in the latest Chrome or Edge browser; the system works on Windows and Linux.
- **Scalability and flexibility:** detector and OCR are pluggable interfaces, so a fine-tuned model can replace a pretrained one through a manifest file without code changes; thresholds and retention periods are settings that the administrator can change without a restart.
- **Data integrity and maintainability:** raw OCR output is never overwritten; every entry stores its model version; database changes go through versioned migrations; all checks run automatically in continuous integration.

### 3.3.4 Software, Hardware, and Technology Stack

Table 2 lists the software, hardware and technology used by the system.

<div align="center"><b>Table 2: Software, Hardware, and Technology Stack Specifications</b></div>

| Category | Technology / Specification |
|---|---|
| Programming languages | Python 3.12 (recognition, backend, worker); TypeScript 5 (frontend) |
| Computer vision | OpenCV 4.10+ (image decoding, cropping, video capture), NumPy |
| Plate detector | YOLOv9-t, 384 px input, NMS included in the graph (open-image-models, MIT licence), ONNX format |
| OCR model | fast-plate-ocr CCT-XS v2 global model, 10 character slots, 64 × 128 input (MIT licence), ONNX format |
| Inference runtime | ONNX Runtime 1.19+ (CPU) |
| Training tools (fine-tuning) | Ultralytics YOLO 8.3+, fast-plate-ocr, Kaggle / Google Colab GPUs |
| Backend | FastAPI 0.115+, Uvicorn, Pydantic Settings, SQLAlchemy 2.0, Alembic 1.14, psycopg 3, openpyxl |
| Database | PostgreSQL 16 with the `pg_trgm` extension (fuzzy search) |
| Live updates | Server-Sent Events (browser `EventSource`) |
| Frontend | React 19, Vite 6, MUI 9, React Router 8, TanStack Query 5, Recharts 3 |
| Security | Argon2id (`argon2-cffi`), server-side sessions, Caddy 2 HTTPS (`tls internal`), security headers |
| Worker | Python process with a latest-frame reader, ByteTrack-style tracker, `httpx` client with offline queue |
| Deployment | Docker Compose (PostgreSQL, API, Caddy); Windows Task Scheduler scripts for auto-start, kiosk browser and nightly `pg_dump` backup |
| Quality and CI | pytest, ruff, GitHub Actions, `pip-audit`, `npm audit` |
| Version control | Git and GitHub (AGPL-3.0-or-later licence) |
| Development / gate hardware | Laptop with Intel Core i5 or AMD Ryzen 5, 16 GB RAM preferred, no GPU needed (benchmark laptop: Intel Core i5-10300H) |
| Camera | USB webcam or mobile phone for development; one 2–4 MP IP camera (RTSP) for the gate, aimed within about 30° of straight-on |
| Client | Latest Google Chrome or Microsoft Edge on the guard laptop and admin PC, on the college LAN |
