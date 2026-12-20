# Gate Vehicle Entry System

Reads number plates at the college entry gate, checks them against the registered vehicle list,
and shows the guard **Allow** or **Check**. Every entry is saved for search and reports.
The system advises; the guard decides.

See the [PRD](docs/PRD.md) for scope, requirements and milestones, and [architecture.md](docs/architecture.md) for the system design.
Coding agents: read [docs/agent-context.md](docs/agent-context.md) first (project state, hard rules, workflow).

## Repository layout

| Path | What |
|---|---|
| `core/` | `anpr_core`: recognition pipeline (detection, OCR, Indian plate grammar, voting) |
| `backend/` | `gate_api`: FastAPI backend (auth, registry, entries, reports) |
| `worker/` | `gate_worker`: reads camera/video, runs the pipeline, posts entries |
| `frontend/` | React + Vite + TypeScript app (guard screen, admin dashboard) |
| `ml/` | Training configs, notebooks and scripts |
| `eval/` | Evaluation scripts and results |
| `data/` | Local datasets (git-ignored) |
| `docs/` | PRD, architecture, plan, [deployment guide](docs/deployment.md), [guard guide](docs/guard-guide.md), [security checklist](docs/security-checklist.md) |
| `scripts/` | Gate laptop scripts: setup, nightly backup, restore (PowerShell) |
| `research_notes/`, `reports/` | Background research |

## Run the MVP locally

Requirements: Windows with PowerShell (or any OS), Python 3.12, Node 22+, Docker Desktop.

**1. Python environment and settings**

```powershell
Copy-Item .env.example .env        # then set SECRET_KEY, WORKER_TOKEN and POSTGRES_PASSWORD
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pip install -e "./core[onnx]"     # ONNX Runtime for the recognition models
```

If you change `POSTGRES_PASSWORD`, change it in `DATABASE_URL` too.

**2. Download the pretrained models** (about 11 MB into `models/`, git-ignored; model choice
and licences are in [ml/README.md](ml/README.md)):

```powershell
python ml/scripts/get_models.py
```

**3. Start the database and API** (the API applies database migrations when it starts):

```powershell
docker compose up --build -d
```

Check `http://localhost:8000/api/health`: it should say `"status": "ok"` with the models
loaded. Without the models the API still runs, but photo recognition answers 503.

This also starts **Caddy** on `https://localhost` (ports 80 and 443), serving the built
frontend from `frontend/dist` (run `npm run build` in `frontend/` first) and proxying `/api`.
Its certificate comes from Caddy's own authority, so browsers warn until you trust it (see
[docs/deployment.md](docs/deployment.md)). For development the Vite server below is simpler.

**4. Create the first admin** (asks for a password):

```powershell
docker compose exec api python -m gate_api.cli create-admin --username admin
```

**5. Start the web app** (proxies `/api` to `localhost:8000`):

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` and log in.

**6. Demo data (optional).** As admin, open *Vehicles → Import CSV / Excel* and import
[docs/demo/vehicles.csv](docs/demo/vehicles.csv) (made-up owners). Then make synthetic car
photos and upload them on the *Guard screen*:

```powershell
python ml/scripts/make_demo_photos.py   # writes data/demo/*.jpg (git-ignored)
```

`MH12AB1234` gives **Allow**; `TN09BC4321` is not registered and gives **Check** (visitor);
`DL3CAB1234` gives **Check** (registration expired). Create a guard user on the *Users* page to
try the guard role.

**7. Video or live camera (optional).** The worker reads a webcam, an RTSP camera or a video
file, reads each vehicle once and posts it to the API. It uses `WORKER_TOKEN`, `API_URL` and
`CAMERA_SOURCE` from `.env` (same `WORKER_TOKEN` as the API; use `127.0.0.1`, not `localhost`,
in `API_URL`):

```powershell
gate-worker --source 0                               # webcam 0
gate-worker --source data/videos/gate.mp4            # a video file, played in real time
gate-worker --source data/videos/gate.mp4 --no-realtime   # every frame, as fast as possible
```

To measure speed on a video without the API (per-stage times, processed frames/s):

```powershell
gate-bench --source data/videos/gate.mp4 --threads 2
```

New entries appear on open guard screens at once (Server-Sent Events). The camera shows as
offline when the worker stops sending heartbeats for 15 s.

## Development

Run the API outside Docker (reload on code change) after `docker compose up -d db`:

```powershell
alembic -c backend/alembic.ini upgrade head
uvicorn gate_api.main:app --reload --port 8000
```

Tests need PostgreSQL. Create the test database once, then run everything:

```powershell
docker compose up -d db
docker compose exec db psql -U gate -c "create database gate_test"
ruff check .
pytest
```

- Database tests are skipped if the test database is not reachable; set `TEST_DATABASE_URL` to
  use another one (default `postgresql+psycopg://gate:change-me@localhost:5432/gate_test`).
- Real-model tests are skipped if ONNX Runtime or `models/` is missing. CI sets `REQUIRE_DB=1`
  and `REQUIRE_MODELS=1` so nothing is skipped there.
- Frontend: `npm run build` in `frontend/` type-checks and builds.

New migration after changing the ORM models in `backend/src/gate_api/models/`:

```powershell
alembic -c backend/alembic.ini revision --autogenerate -m "what changed"
```

## Licence

AGPL-3.0-or-later (required by Ultralytics YOLO).
