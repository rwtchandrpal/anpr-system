from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from gate_api.config import settings
from gate_api.routers import auth, entries, users, vehicles

_WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def create_app() -> FastAPI:
    app = FastAPI(title="Gate Vehicle Entry System API", version="0.1.0")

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

    api = APIRouter(prefix="/api")

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    api.include_router(auth.router)
    api.include_router(users.router)
    api.include_router(vehicles.router)
    api.include_router(entries.router)
    app.include_router(api)
    return app


def _origin_allowed(origin: str, request: Request) -> bool:
    if origin in settings.cors_origin_list:
        return True
    # Same origin: the Origin host matches the Host the request was sent to.
    return urlsplit(origin).netloc == request.headers.get("host")


app = create_app()
