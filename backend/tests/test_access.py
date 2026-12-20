"""Deny by default: every API route must require a login unless it is explicitly public."""

from fastapi.routing import APIRoute

from gate_api import security
from gate_api.main import app


def _dependency_calls(route: APIRoute) -> set:
    calls = set()
    stack = list(route.dependant.dependencies)
    while stack:
        dep = stack.pop()
        calls.add(dep.call)
        stack.extend(dep.dependencies)
    return calls


def test_every_route_requires_login_unless_public():
    unprotected = []
    for route in app.routes:
        if not isinstance(route, APIRoute) or not route.path.startswith("/api"):
            continue
        for method in route.methods:
            if (method, route.path) in security.PUBLIC_ROUTES:
                continue
            if security.current_user not in _dependency_calls(route):
                unprotected.append(f"{method} {route.path}")
    assert unprotected == []
