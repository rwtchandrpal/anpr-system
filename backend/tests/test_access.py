"""Deny by default: every API route must require a login unless it is explicitly public.
Worker routes (/api/worker/*) require the worker token instead."""

from helpers import api_routes

from gate_api import security
from gate_api.main import app


def _dependency_calls(dependant) -> set:
    calls = set()
    stack = list(dependant.dependencies)
    while stack:
        dep = stack.pop()
        calls.add(dep.call)
        stack.extend(dep.dependencies)
    return calls


def test_route_walk_finds_routes():
    paths = {path for _, path, _ in api_routes(app)}
    assert len(paths) > 20  # guards against the check below passing on an empty list
    assert {"/api/entries/manual", "/api/worker/entries", "/api/events/stream"} <= paths


def test_every_route_requires_login_unless_public():
    unprotected = []
    for methods, path, dependant in api_routes(app):
        if not path.startswith("/api"):
            continue
        calls = _dependency_calls(dependant)
        for method in methods:
            if (method, path) in security.PUBLIC_ROUTES:
                continue
            if path.startswith("/api/worker/"):
                if security.require_worker not in calls or security.current_user in calls:
                    unprotected.append(f"{method} {path} (worker token)")
            elif security.current_user not in calls:
                unprotected.append(f"{method} {path}")
    assert unprotected == []


# Routes a guard may call. Every other logged-in route must need the admin role, so a new
# route is admin-only unless it is added here on purpose (deny by default, ADM-15).
GUARD_ROUTES = {
    ("POST", "/api/auth/logout"),
    ("GET", "/api/auth/me"),
    ("POST", "/api/recognitions"),
    ("GET", "/api/entries"),
    ("POST", "/api/entries/manual"),
    ("GET", "/api/entries/{entry_id}"),
    ("PATCH", "/api/entries/{entry_id}/plate"),
    ("POST", "/api/entries/{entry_id}/resolve"),
    ("GET", "/api/entries/{entry_id}/crop"),
    ("GET", "/api/purposes"),
    ("GET", "/api/events/stream"),
    ("GET", "/api/cameras"),
}


def _admin_routes() -> list[tuple[str, str]]:
    out = []
    for methods, path, _ in api_routes(app):
        if not path.startswith("/api") or path.startswith("/api/worker/"):
            continue
        for method in methods:
            if (method, path) in security.PUBLIC_ROUTES or (method, path) in GUARD_ROUTES:
                continue
            out.append((method, path))
    return out


def test_every_other_route_requires_admin():
    lacking = []
    for methods, path, dependant in api_routes(app):
        for method in methods:
            if (method, path) in _admin_routes() and (
                security.require_admin not in _dependency_calls(dependant)
            ):
                lacking.append(f"{method} {path}")
    assert lacking == []


def test_guard_route_list_is_current():
    paths = {(m, p) for methods, p, _ in api_routes(app) for m in methods}
    assert paths >= GUARD_ROUTES, GUARD_ROUTES - paths


def test_guard_gets_403_on_every_admin_route(guard_client):
    assert len(_admin_routes()) >= 15
    for method, path in _admin_routes():
        url = "/".join("1" if seg.startswith("{") else seg for seg in path.split("/"))
        res = guard_client.request(method, url, json={})
        assert res.status_code == 403, f"{method} {path} -> {res.status_code}"
