# Context for coding agents

Read this file before you change anything in this repo. It tells a coding agent (Claude Code,
Codex, Cursor, Copilot, Gemini or any other) what the project is, where it stands, the rules it
must not break, and how the team works. It is a summary: the full detail is in
[PRD.md](PRD.md), [architecture.md](architecture.md) and
[implementation-plan.md](implementation-plan.md).

> **Why this file exists.** The team's agent instruction files (`AGENTS.md`, `CLAUDE.md`) are
> git-ignored, so a fresh clone does not have them. This file carries the same rules. If your
> agent reads a fixed file name (`AGENTS.md`, `CLAUDE.md`, `.cursor/rules`, `GEMINI.md`, ...),
> point it here, for example with a one-line `AGENTS.md` that says
> "Read docs/agent-context.md first." Keep that file local (it is git-ignored).

Last updated: 2026-12-20, at commit `38c871d`.

---

## 1. The project in short

**Gate Vehicle Entry System**: a B.Tech (IT) final-year project by a four-person team
(GBPUAT Pantnagar). A camera at the college gate reads Indian number plates, checks them
against the list of registered vehicles and shows the guard **Allow** or **Check**.
The system advises; the guard decides. Every entry is saved for search and reports.

- **Guard screen**: big Allow/Check card, plate crop, reason, visitor purpose, manual entry,
  live updates, camera-offline banner.
- **Admin dashboard**: registered vehicles (add, edit, import CSV/Excel, block), users,
  search (exact, partial, fuzzy), entry detail, reports, settings, audit log.
- **Evaluation**: accuracy before and after fine-tuning on Indian plates is part of the
  deliverable (the project report needs these numbers).

Everything runs on **one Windows laptop in the guard cabin** (no cloud, no internet needed).

## 2. Where the project stands

The code is much further along than the phase names suggest. Phases 1, 3 and 4 are built and
tested; the big open work is **accuracy (Phase 2)** and the **pilot (Phase 5)**.

| Phase | State |
|---|---|
| 1. MVP (single photo, pretrained models) | **Done** in code: MVP-01 to 07, 10 to 22, 30 to 38, 40 to 42. Not done: MVP-08 (sanity check on ~50 real photos), MVP-43 (team demo), data collection MVP-50 to 52 and 54 (permission, labelling guide, labelling tool, own gate photos). MVP-53 (public datasets) done |
| 2. Accuracy | **Partly done.** Done: ACC-02 (public data converted), ACC-03 (split script), ACC-04 (eval harness), ACC-05 (baseline with the pretrained models), ACC-09 (grammar v2). **Not done:** ACC-01 (label own photos), ACC-06 (fine-tune detector), ACC-07 (fine-tune OCR), ACC-08 (choose OCR), ACC-10 (rectification), ACC-11 (calibrate threshold), ACC-12 (switch app to fine-tuned models), ACC-13 (before/after report), ACC-14 |
| 3. Video and live camera | **Done** in code: VID-02 to 18, 21. Not done: VID-01 (record and label gate videos), VID-19 (live camera test at the gate), VID-20 (video evaluation) |
| 4. Admin and reports | **Done**: ADM-01 to 15 |
| 5. Pilot and hardening | Done: PIL-03, 04, 05, 06, 12 (setup/backup scripts, security checklist, guard guide, docs). PIL-13 in progress (report and slides drafted). **Not done:** PIL-01 (college permission), PIL-02 (camera mount), PIL-07 to 11 (pilot, feedback, real-world accuracy, fixes), PIL-14 (publish repo) |
| 6. Stretch | Not started |

Check `git log --oneline` for the latest; commit subjects start with the task IDs.

**Work in progress on the original machine (may not be in your clone):** an extension of
ACC-05 with other OCR engines (EasyOCR, PaddleOCR rec, Tesseract) in `eval/ocr_baselines.py`,
plus edits to `eval/run.py` and `eval/tests/test_eval.py`, using a separate local venv
`.venv-baselines/`. If those files are missing or differ, ask the team before redoing it.

### Key numbers so far (ACC-05, pretrained models, public val split)

From [eval/results/README.md](../eval/results/README.md):

- Detector (NPDS val): precision 0.877, recall 0.807, AP@0.5 0.785. **Usable as-is.**
- End-to-end exact match (Bapatla val, 215 images): 0.316 raw, 0.367 with grammar.
  **OCR is the weak stage.**
- At threshold τ = 0.80, about **22% of accepted reads are wrong** (15 of 66). Most of them
  drop the last character of a 10-character plate with high confidence, and grammar accepts
  the shorter plate because old plates with fewer digits are valid. So **τ = 0.80 is not safe
  for this OCR**; ACC-07 (fine-tune) and ACC-11 (calibrate τ) must fix it.
- Latency on a team laptop (CPU): detect ~40 ms, OCR ~7 ms, grammar < 1 ms per image.

Fine-tuning must train on `data/splits/public/train.csv` only and compare against these val
numbers. If you re-split, re-run the baselines.

## 3. Hard rules

These come from the PRD and architecture. Breaking one is a bug even if tests pass.

### Gate safety
- **Allow only on an exact, confident, format-valid match with an active registered vehicle.**
  Everything else is Check. A wrong Allow is the worst possible error.
- The Allow/Check decision lives **only** in the backend (`gate_api.services.decision`), never
  in the worker or the UI. It must follow architecture §6 exactly (summary in section 4 below).
- **Fail to Check**: any error in recognition, decision, camera or database gives Check
  (`SYSTEM_ERROR`) or a visible offline/stale state. Never Allow, never a silent 500 on the
  guard path.
- Fuzzy or near matches may *suggest* a vehicle ("Did you mean ...?"). They never give Allow.
- Raw OCR output is never overwritten. Grammar corrections and guard/admin corrections go in
  separate fields plus audit rows. Grammar never corrects silently.

### Privacy and security (plates, times and images are personal data)
- **Never commit** images, videos, datasets, model weights, `.env` or secrets. `.gitignore`
  covers the usual paths, but run `git status` before every commit anyway. Test fixtures must
  be tiny and must not show real people's plates (use `core/tests/synthetic.py` to draw fake
  plates; demo data in `docs/demo/` is made up).
- No external lookups (VAHAN or any third-party API), and no sending plate data or images to
  outside services. This includes cloud OCR APIs.
- Every API route checks the role on the server, deny by default (`security.PUBLIC_ROUTES`,
  `security.GUARD_ROUTES`; `backend/tests/test_access.py` checks every route). Guards see only
  today's entries.
- Images are stored under `MEDIA_DIR` with random names and served only through an
  authenticated endpoint. Sensitive actions are audited (architecture §10).
- Config and secrets come from environment variables via `gate_api.config.Settings` (worker:
  `gate_worker.config`). Add every new setting to `.env.example`.

### Data and evaluation
- The locked test set (`data/test_locked/`) is **never** used for training or tuning. It will
  hold the team's own gate photos from separate days only; public data never goes into it.
- Splits are **plate-disjoint** (and group-disjoint). Use `eval/split.py`; do not split by image.
- Every saved entry records `model_version`.
- Do not invent result numbers in the report or docs. Use numbers from `eval/results/` only.

### Licence
The project is **AGPL-3.0-or-later** (required by Ultralytics). Add only dependencies, models
and datasets whose licences allow that. Record model licences in [ml/README.md](../ml/README.md)
and dataset licences in [data/README.md](../data/README.md). Non-commercial (NC) datasets need
a team decision first.

### Decisions that belong to the team
Ask the user before you change [PRD.md](PRD.md), or the scope, owners or order of tasks in the
implementation plan. If a requirement is unclear or conflicts with these rules, stop and ask
rather than guess. Open questions have stated defaults (section 9); use those until decided.

## 4. How the system works

```
Camera / video ──> worker (gate_worker) ──HTTP + WORKER_TOKEN──> API (gate_api) ──> PostgreSQL
                    detect, track, best-K crops,                  decide Allow/Check,     media/ (crops)
                    read_track (vote + grammar)                   save entry, audit
                                                                      │ SSE
Guard photo upload ──────────────────────────────────────────────────>│──> Browser (React): guard screen,
                                                                           admin dashboard
```

- `anpr_core` (in `core/`) is the **shared recognition library** used by the API (single
  photo), the worker (video) and `eval/`, so the demo and the reported accuracy run the same code.
  - `pipeline.py`: `read_plate(image)` for a photo, `read_track(crops)` for a video track.
  - Stages: detect (`detect/yolo_onnx.py`) → crop → OCR (`ocr/fast_plate.py`) →
    normalise/validate/correct (`grammar/`) → for video, character-position voting (`vote.py`).
  - `Detector` and `Recognizer` are `Protocol`s (architecture §4.2). Add a new model as a new
    implementation; do not special-case it in the pipeline.
  - `models.py` loads `models/manifest.json` (written by `ml/scripts/get_models.py`).
  - Planned but not yet written: `rectify.py`, `enhance.py`, `ocr/paddle_rec.py`.
- Decision logic (`backend/src/gate_api/services/decision.py`), in order:
  no read → `UNREADABLE`; invalid format → `INVALID_FORMAT`; confidence < τ →
  `LOW_CONFIDENCE`; no exact registry match → `NOT_REGISTERED`; vehicle blocked → `BLOCKED`;
  inactive → `INACTIVE`; `valid_until` passed → `EXPIRED`; otherwise **Allow** `REGISTERED`.
  A guard-typed plate skips the format and confidence checks but still needs an exact match.
  Any exception → Check `SYSTEM_ERROR`.
- Worker: latest-frame capture (`capture.py`), detect every N frames in an ROI, IoU tracker
  (`tracker.py`), best-K crops and emit rule (`tracks.py`), API client with offline queue and
  heartbeat (`client.py`). Duplicate window and `track_key` stop double entries.
- Live updates use Server-Sent Events (`GET /api/events/stream`). A camera is offline after
  `CAMERA_OFFLINE_SECONDS` (15 s) without a heartbeat.
- Background jobs (`gate_api/jobs.py`): camera status, unresolved Checks, image retention.

## 5. Repository map

| Path | Package | What |
|---|---|---|
| `core/` | `anpr_core` | Recognition pipeline, grammar (state codes in `grammar/data/state_codes.csv`), voting |
| `backend/` | `gate_api` | FastAPI app. `routers/` thin, rules in `services/`, ORM in `models/`, Alembic migrations in `backend/alembic/versions/` |
| `worker/` | `gate_worker` | Camera/video worker; also `gate-bench` speed benchmark |
| `frontend/` | — | React 19 + Vite + TypeScript (strict), MUI, React Router, TanStack Query, Recharts, `EventSource` |
| `eval/` | — | `convert_public.py`, `split.py`, `run.py`, `metrics.py`, tests; results in `eval/results/` (numbers only) |
| `ml/` | — | `scripts/get_models.py` (downloads pinned pretrained models), `make_demo_photos.py`; model notes in `ml/README.md`. No training code yet |
| `scripts/` | — | Gate laptop PowerShell scripts: setup, nightly backup, restore |
| `deploy/Caddyfile` | — | HTTPS reverse proxy (Caddy, `tls internal`) |
| `docs/` | — | PRD, architecture, plan, deployment guide, guard guide, security checklist, this file |
| `docs/report/` | — | Project report (Markdown parts → Word/PDF via `build/`). Max 50 pages |
| `docs/presentation/` | — | 40-slide deck; edit `build/build_deck.js`, not the `.pptx` |
| `data/`, `models/`, `media/` | — | **Git-ignored**: datasets, weights, saved crops. Only `data/README.md` is tracked |
| `research_notes/`, `reports/`, `docs/study/` | — | Background reading. **Do not edit** |

Python packages use the `src/` layout, each with its own `pyproject.toml`. Shared ruff and
pytest config is in the root `pyproject.toml`.

## 6. Setup and commands

Development is on **Windows with PowerShell**; CI runs on Ubuntu. Run from the repo root.
Full steps are in [README.md](../README.md).

```powershell
py -3.12 -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt     # core, backend, worker (editable) + ruff, pytest
pip install -e "./core[onnx]"           # ONNX Runtime (needed for real-model tests and the app)
python ml/scripts/get_models.py         # pretrained models (~11 MB) into models/
Copy-Item .env.example .env             # then set SECRET_KEY, WORKER_TOKEN, POSTGRES_PASSWORD
docker compose up --build -d            # Postgres + API on :8000 + Caddy on https://localhost
docker compose exec api python -m gate_api.cli create-admin --username admin
```

Frontend (from `frontend/`): `npm install`, `npm run dev` (http://localhost:5173, proxies
`/api` to :8000), `npm run build` (type-check + build). No frontend linter or test runner yet.

API without Docker (auto-reload): `docker compose up -d db`, then
`alembic -c backend/alembic.ini upgrade head` and
`uvicorn gate_api.main:app --reload --port 8000`. `.claude/launch.json` defines `api` and `web`
dev servers for agents with a preview tool.

`core[ml]` adds Ultralytics for training/export; it is optional and not installed in CI.

### Windows pitfalls
- Use `127.0.0.1`, not `localhost`, in `API_URL` for the worker: `localhost` costs ~2 s per
  connection on Windows (IPv6 tried first).
- If you change `POSTGRES_PASSWORD`, change it in `DATABASE_URL` too.
- Files use LF line endings (`.editorconfig`, `.gitattributes`); keep them that way.

## 7. Tests and checks

**Before every commit**, all of these must pass (same as CI,
[.github/workflows/ci.yml](../.github/workflows/ci.yml)):

```powershell
ruff check .
pytest
```

and `npm run build` in `frontend/` if you touched the frontend. CI also runs `pip-audit` and
`npm audit --audit-level=high`.

- About 300 Python tests across `core/tests`, `backend/tests`, `worker/tests`, `eval/tests`.
- Backend tests need PostgreSQL. Once: `docker compose up -d db` then
  `docker compose exec db psql -U gate -c "create database gate_test"`.
  Without the database those tests are **skipped locally** but **fail in CI**
  (`REQUIRE_DB=1`). The same goes for real-model tests without ONNX Runtime or `models/`
  (`REQUIRE_MODELS=1`). A green local run with skips is not enough; make sure nothing you
  touched was skipped.
- New behaviour needs tests, in the package's `tests/` folder, named `test_<module>.py`.
  **Decision and grammar changes need a test for every branch they touch.**
- Heavy ML libraries (`ultralytics`, `onnxruntime`, PaddleOCR, EasyOCR) are imported lazily
  inside the adapter; tests that need them use `pytest.importorskip`.

## 8. Conventions and workflow

**Python**: 3.12, type hints on public functions, ruff (line length 100; rules E F I B UP SIM).
Follow the module layouts in architecture §4.5 (`anpr_core`) and §8.1 (`gate_api`). Lookup
data goes in data files under `anpr_core/grammar/data/`, not in code. Database schema changes
go through **Alembic migrations** (`alembic -c backend/alembic.ini revision --autogenerate -m
"..."`), never `create_all` in app code.

**Frontend**: stick to the planned stack (MUI, React Router, TanStack Query, Recharts,
`EventSource`); do not add alternatives without updating architecture §9. API calls go to
relative `/api/...` with cookies; **no tokens in `localStorage`**. Guard screen: readable from
~1 m, and colour is never the only signal (always text plus icon). Labels for decision
reasons and outcomes live in `frontend/src/text.ts`.

**General**: UTF-8, LF, 4-space indent (2 for TS/JSON/YAML/MD/HTML/CSS). Write docs and UI
text in plain, simple English.

**Git workflow**
- Work on `main` and commit directly once the checks pass. Keep commits small and focused.
  **Never force-push or rewrite pushed history.** Pull before you start; teammates also push
  to `main`.
- Start the commit subject with the plan task ID, e.g.
  `ACC-07: Fine-tune fast-plate-ocr on Indian crops`. Check the task's *Needs* are done and
  meet its *Done when* check.
- Keep docs in sync in the same commit: `docs/architecture.md` when you change a design
  decision, interface, table or route; `README.md` when setup or commands change;
  `ml/README.md` / `data/README.md` for models and datasets; this file when the project state
  changes a lot.

## 9. Open decisions (use the default until the team decides)

| # | Question | Default |
|---|---|---|
| O1 | OCR model: fast-plate-ocr or PaddleOCR rec | Pretrained fast-plate-ocr; decide after ACC-07 |
| O2 | Detector with 4 corner points (for rectification) or plain boxes | Plain boxes |
| O3 | Expired registration: Check or Allow with warning | Check (`EXPIRED`) |
| O4 | Image retention | 30 days |
| O5 | Pilot laptop OS | Windows + Docker Desktop |
| O6 | PDF reports | CSV only |

Also open (PRD §15): college permission and contact person, whether the college funds an IP
camera, the visitor purpose list. The pretrained models' **weight licences are not stated**;
ask the author before the public release (PIL-14).

## 10. Known issues and traps

- **Pretrained OCR drops the last character** of 10-character plates with high confidence
  (section 2). Do not lower τ or loosen grammar to raise coverage without re-checking the
  accepted-wrong count.
- **NPDS dataset**: its own train/valid/test split leaks (augmented copies across splits), it
  contains flipped and rotated copies, and it has no plate text. Ignore its split; use the
  `group` column and `--exclude-conditions augmented`. Details in `data/README.md`.
- **Bapatla dataset**: no boxes; 187 non-Indian plates in the `C (N).png` group (left out);
  some labels do not match file names or the plate format. Details in `data/README.md`.
- Neither public dataset has both boxes and text, so OCR on ground-truth crops and the two-row
  slice need the team's own labelled photos (ACC-01).
- No college permission yet, so there are no real gate photos or videos. Do not use real
  people's plates anywhere in the repo.
- The report (`docs/report/`) has placeholders (`[PLACEHOLDER`, `[VERIFY`, `<`) waiting for
  real results and personal details. Do not fill them with guesses.

## 11. Good next tasks

In plan order, roughly:

1. **ACC-06**: fine-tune the detector (Ultralytics, Kaggle/Colab GPU) on the public train
   split, export ONNX, add it to the manifest with a new `version` tag; compare on NPDS val.
2. **ACC-07 / ACC-08**: fine-tune OCR candidates on Indian crops (incl. two-row), evaluate
   both on the same split, choose one, record it in `ml/README.md` and architecture §17.
3. **ACC-11**: calibrate τ from the coverage-vs-accuracy curve so accepted-wrong is near zero.
4. **ACC-12 / ACC-13**: switch the app to the new models, re-run the end-to-end test, write the
   before/after tables in `eval/results/`.
5. Training code and configs go in `ml/` (`ml/configs/`, `ml/notebooks/`, `ml/scripts/`).
   Weights stay out of git; record where each version is stored.

Data collection (MVP-50 to 54, ACC-01, VID-01) and the pilot (PIL-01, 02, 07 to 11) need people
at the gate, not code.

## 12. Where to look for more

| Need | Read |
|---|---|
| Requirements and IDs (R-, G-, A-, E-) | [PRD.md](PRD.md) |
| Design, tables, routes, security | [architecture.md](architecture.md) |
| Task list with *Needs* / *Done when* | [implementation-plan.md](implementation-plan.md) |
| Running the app | [README.md](../README.md), [deployment.md](deployment.md) |
| Security items | [security-checklist.md](security-checklist.md) |
| Models | [ml/README.md](../ml/README.md) |
| Datasets and label format | [data/README.md](../data/README.md) |
| Evaluation commands and results | [eval/README.md](../eval/README.md), [eval/results/README.md](../eval/results/README.md) |
