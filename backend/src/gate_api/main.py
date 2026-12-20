import asyncio
import logging
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from gate_api import db as database
from gate_api import jobs
from gate_api.config import settings
from gate_api.routers import (
    auth,
    entries,
    events,
    purposes,
    recognitions,
    users,
    vehicles,
    worker,
)
from gate_api.services import recognition
from gate_api.services.events import bus

log = logging.getLogger(__name__)
_WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load models once. Tests may set app.state.engine before start-up to skip this.
    if getattr(app.state, "engine", None) is None:
        app.state.engine = recognition.load_engine(settings.model_dir)
    bus.bind(asyncio.get_running_loop())
    tasks = jobs.start() if settings.background_jobs else []
    yield
    for task in tasks:
        task.cancel()


def create_app() -> FastAPI:
    app = FastAPI(title="Gate Vehicle Entry System API", version="0.1.0", lifespan=lifespan)
    app.state.engine = None

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def check_origin(request: Request, call_next):
        """CSRF defence with SameSite=Strict: a browser write must come from our own origin."""
        origin = request.headers.get("origin")
        if request.method in _WRITE_METHODS and origin and not _origin_allowed(origin, request):
            return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
        return await call_next(request)

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse({"detail": "Internal error"}, status_code=500)

    api = APIRouter(prefix="/api")

    @api.get("/health")
    def health(request: Request) -> dict:
        engine: recognition.Engine | None = request.app.state.engine
        db_ok = True
        try:
            with database.get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            db_ok = False
        models = {
            "loaded": bool(engine and engine.loaded),
            "version": engine.reader.model_version if engine and engine.reader else None,
            "error": engine.error if engine else "not started",
        }
        ok = db_ok and models["loaded"]
        return {"status": "ok" if ok else "degraded", "db": db_ok, "models": models}

    for module in (auth, users, vehicles, recognitions, entries, purposes, events, worker):
        api.include_router(module.router)
    app.include_router(api)
    return app


def _origin_allowed(origin: str, request: Request) -> bool:
    if origin in settings.cors_origin_list:
        return True
    # Same origin: the Origin host matches the Host the request was sent to.
    return urlsplit(origin).netloc == request.headers.get("host")


app = create_app()
