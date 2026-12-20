"""Reports (PRD A-7, A-8). Admin only. ``format=csv`` downloads the same numbers."""

from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response, status

from gate_api import security
from gate_api.security import DB, AdminUser
from gate_api.services import audit, reports
from gate_api.services.csvout import to_csv
from gate_api.timeutil import local_today

router = APIRouter(prefix="/reports", tags=["reports"])

MAX_DAYS = 366
Format = Annotated[Literal["json", "csv"], Query(alias="format")]


def _range(date_from: date | None, date_to: date | None) -> tuple[date, date]:
    date_to = date_to or local_today()
    date_from = date_from or date_to - timedelta(days=29)
    if date_from > date_to:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "'from' is after 'to'")
    if (date_to - date_from).days >= MAX_DAYS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Range is longer than a year")
    return date_from, date_to


From = Annotated[date | None, Query(alias="from")]
To = Annotated[date | None, Query(alias="to")]


def _csv(name: str, header: list[str], rows, request: Request, db, admin) -> Response:
    audit.record(
        db,
        "report.export",
        user_id=admin.id,
        entity="report",
        entity_id=name,
        ip=security.client_ip(request),
    )
    db.commit()
    return Response(
        to_csv(header, rows),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}.csv"'},
    )


@router.get("/summary")
def summary(
    db: DB,
    admin: AdminUser,
    request: Request,
    date_from: From = None,
    date_to: To = None,
    fmt: Format = "json",
):
    data = reports.summary(db, *_range(date_from, date_to))
    if fmt == "csv":
        rows = [("total", "all", data["total"])]
        for group in ("by_type", "by_decision", "by_outcome", "by_source"):
            rows += [(group.removeprefix("by_"), k, v) for k, v in data[group].items()]
        return _csv("summary", ["group", "value", "count"], rows, request, db, admin)
    return data


@router.get("/daily")
def daily(
    db: DB,
    admin: AdminUser,
    request: Request,
    date_from: From = None,
    date_to: To = None,
    fmt: Format = "json",
):
    data = reports.daily(db, *_range(date_from, date_to))
    if fmt == "csv":
        cols = ["day", "registered", "visitor", "unknown", "total"]
        return _csv("daily", cols, ([r[c] for c in cols] for r in data), request, db, admin)
    return data


@router.get("/hourly")
def hourly(
    db: DB,
    admin: AdminUser,
    request: Request,
    date_from: From = None,
    date_to: To = None,
    fmt: Format = "json",
):
    data = reports.hourly(db, *_range(date_from, date_to))
    if fmt == "csv":
        return _csv(
            "hourly", ["hour", "count"], ((r["hour"], r["count"]) for r in data), request, db, admin
        )
    return data


@router.get("/purposes")
def purposes(
    db: DB,
    admin: AdminUser,
    request: Request,
    date_from: From = None,
    date_to: To = None,
    fmt: Format = "json",
):
    data = reports.purposes(db, *_range(date_from, date_to))
    if fmt == "csv":
        return _csv(
            "purposes",
            ["purpose", "count"],
            ((r["purpose"], r["count"]) for r in data),
            request,
            db,
            admin,
        )
    return data
