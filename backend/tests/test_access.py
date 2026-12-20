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
