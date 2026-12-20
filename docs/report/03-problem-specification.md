<div align="right">Chapter 3</div>

---

<div align="center">

# PROBLEM SPECIFICATION

</div>

## 3.1 Existing Problem

The study of the present gate procedure (Section 1.2) identified these problems:

1. **The decision depends on a tag, not on the vehicle.** A moved or copied tag lets an unregistered vehicle pass unnoticed.
2. **Visitor details are written by hand,** causing waiting at the gate and writing mistakes.
3. **The paper record cannot be searched** and can be damaged, lost or read by anyone at the desk.
4. **Registered vehicles leave no record** of when they entered.
5. **No summary information** on busy hours, visitor numbers or visit purposes is available.
6. **Off-the-shelf plate readers do not suit Indian plates,** and cloud products would send personal data outside the campus.

## 3.2 Objectives of Project

1. To develop a recognition pipeline that reads Indian number plates (standard state/RTO and BH series) from a photograph, a recorded video or a live camera on a CPU laptop.
2. To implement a safe Allow/Check decision that gives Allow only for an exact, confident, format-valid match with an active registered vehicle, and Check for every other case including system failures.
3. To provide a guard screen that shows the result within about two seconds, alerts the guard on Check, and lets the guard record a visitor's purpose or correct a misread plate in at most three clicks.
4. To record every vehicle passage as exactly one entry that keeps the raw OCR output, all corrections and the model version.
5. To provide an administrator dashboard for registered vehicles (including CSV/Excel import), entry search by exact, partial or misread plate, reports, users and settings.
6. To protect personal data through server-side role checks, an audit log, limited image retention, HTTPS and fully offline operation.
7. To measure recognition accuracy on Indian plates fairly, using plate-disjoint splits and a locked test set, and to compare pretrained and fine-tuned models.

## 3.3 General Requirements

### 3.3.1 User Roles

| Role | Who | Main tasks |
|---|---|---|
| **Guard** | Security staff in the gate cabin | Watch the live result, handle Check entries, correct misread plates, add manual entries, see today's entries |
| **Admin** | Security office or college administration | Everything a guard can do, plus vehicles, users, search, corrections, reports, audit log and settings |
| **Worker** (system actor) | The inference process attached to the camera | Post one read per vehicle and a heartbeat using a secret token; no other route |

### 3.3.2 Functional Requirements

- **Recognition.** FR-1: read a photograph and return plate text, confidence and box. FR-2: normalise the text (uppercase; remove spaces, hyphens and `IND`) and validate it against the standard and BH formats. FR-3: correct look-alike characters by position, keeping the raw read and the list of changes. FR-4: mark a read low-confidence below a configurable threshold (default 0.80). FR-5: process recorded or live video, track each vehicle and produce one voted entry per vehicle. FR-6: ignore the same plate within a configurable window (default 120 seconds).
- **Guard screen.** FR-7: show a large Allow (green) or Check (amber) card with text, icon, plate, crop, reason and time. FR-8: sound and flash on Check, queueing further Checks. FR-9: a visitor form with plate and time pre-filled, a purpose pick-list and an Allowed or Turned away outcome. FR-10: plate correction that re-runs the decision, and manual entry. FR-11: live updates, a camera-offline banner and a stale marker. FR-12: mark Check entries not handled within 10 minutes as Unresolved.
- **Administration.** FR-13: add, edit, deactivate and block vehicles; import CSV/Excel with a preview and per-row errors. FR-14: exact, partial and fuzzy plate search with filters and CSV export. FR-15: entry details with crop, raw and corrected reads, confidence and audit trail. FR-16: reports per day and hour, registered vs. visitor, and visitor purposes. FR-17: manage users, purposes and settings; view the audit log.

### 3.3.3 Non-Functional Requirements

- **Security:** Argon2id password hashes; server-side sessions in `HttpOnly`, `Secure`, `SameSite=Strict` cookies; login rate limiting; deny-by-default role checks on every route; HTTPS on the LAN; secrets only in an environment file.
- **Safety of advice:** a low-confidence or invalid read, or any failure of camera, model or database, gives Check or a visible offline state, never Allow.
- **Usability:** readable from about one metre; colour is never the only signal; a visitor entry takes at most three clicks.
- **Performance:** a photo in at most 2 seconds; live video at 5 or more processed frames per second on a CPU laptop.
- **Portability and flexibility:** one Docker Compose command starts the database, API and web server; models are swapped through a manifest file and thresholds are runtime settings.
- **Data integrity:** raw OCR output is never overwritten; every entry stores its model version; schema changes use versioned migrations; all checks run in continuous integration.

### 3.3.4 Software, Hardware, and Technology Stack

Table 2 lists the software, hardware and technology used by the system.

<div align="center"><b>Table 2: Software, Hardware, and Technology Stack Specifications</b></div>

| Category | Technology / Specification |
|---|---|
| Programming languages | Python 3.12 (recognition, backend, worker); TypeScript 5 (frontend) |
| Computer vision and models | OpenCV 4.10+, NumPy; YOLOv9-t plate detector, 384 px (open-image-models, MIT); fast-plate-ocr CCT-XS v2, 10 slots, 64 × 128 (MIT); both in ONNX format |
| Inference and training | ONNX Runtime 1.19+ (CPU); Ultralytics YOLO 8.3+ and fast-plate-ocr on Kaggle / Colab GPUs for fine-tuning |
| Backend and database | FastAPI 0.115+, SQLAlchemy 2.0, Alembic 1.14, psycopg 3; PostgreSQL 16 with `pg_trgm` |
| Frontend | React 19, Vite 6, MUI 9, React Router 8, TanStack Query 5, Recharts 3; Server-Sent Events |
| Security and deployment | Argon2id, server-side sessions, Caddy 2 HTTPS; Docker Compose; Windows Task Scheduler scripts for auto-start, kiosk and nightly backup |
| Quality and version control | pytest, ruff, GitHub Actions, `pip-audit`, `npm audit`; Git and GitHub (AGPL-3.0-or-later) |
| Hardware | Laptop with Intel Core i5 or AMD Ryzen 5, 16 GB RAM, no GPU (benchmark: Intel Core i5-10300H); USB webcam for development, one 2–4 MP RTSP IP camera for the gate |
| Client | Latest Chrome or Edge on the guard laptop and admin PC, on the college LAN |
