# Gate Vehicle Entry System

Reads number plates at the college entry gate, checks them against the registered vehicle list,
and shows the guard **Allow** or **Check**. Every entry is saved for search and reports.
The system advises; the guard decides.

See the [PRD](docs/PRD.md) for scope, requirements and milestones, and [architecture.md](docs/architecture.md) for the system design.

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
| `docs/` | PRD and study material |
| `research_notes/`, `reports/` | Background research |

## Getting started

Requirements: Python 3.12, Node 22+, Docker.

```powershell
Copy-Item .env.example .env
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Backend tests need PostgreSQL. Start it and create the test database once:

```powershell
docker compose up -d db
docker compose exec db psql -U gate -c "create database gate_test"
pytest
```

Database tests are skipped if the test database is not reachable. Set `TEST_DATABASE_URL`
to use another one (default `postgresql+psycopg://gate:change-me@localhost:5432/gate_test`).

Create or update the app database schema (migrations live in `backend/alembic/`):

```powershell
alembic -c backend/alembic.ini upgrade head
```

New migration after changing the ORM models in `backend/src/gate_api/models/`:

```powershell
alembic -c backend/alembic.ini revision --autogenerate -m "what changed"
```

Create the first admin user (asks for a password):

```powershell
python -m gate_api.cli create-admin --username admin
```

Run the database and API:

```powershell
docker compose up --build
```

Run the frontend (proxies `/api` to `localhost:8000`):

```powershell
cd frontend
npm install
npm run dev
```

Recognition models: install the optional model dependencies and download the pretrained
weights (about 11 MB, into `models/`, git-ignored; see `ml/README.md` for licences):

```powershell
pip install -e "./core[ml]"
python ml/scripts/get_models.py
```

Without them the API still runs, but `/api/recognitions` answers 503 and `/api/health` says the
models are not loaded.

## Licence

AGPL-3.0-or-later (required by Ultralytics YOLO).
