import io

from fastapi.testclient import TestClient
from helpers import actions
from openpyxl import Workbook
from sqlalchemy.orm import Session

from gate_api.models import RegisteredVehicle

CSV = (
    "Plate,Owner Name,Category,Department,Valid Until\n"
    "MH12AB1234,Asha,staff,CSE,2027-06-30\n"  # good
    "mh 12 ab 1234,Asha again,staff,,\n"  # duplicate in file
    "XX99ZZ0000,Bad Plate,student,,\n"  # invalid plate
    "KA01MJ2022,Ravi,student,ECE,30/06/2027\n"  # good, DD/MM/YYYY date
    "DL3CAB1234,,staff,,\n"  # missing owner
    "TN09A1,Meena,teacher,,\n"  # bad category
    "GJ01AA0001,Old,staff,,\n"  # already registered
    "UP32BB1111,Dates,staff,,someday\n"  # bad date
    ",,,,\n"  # blank row ignored
)


def _upload(client: TestClient, content: bytes, name: str = "vehicles.csv", dry_run=True):
    return client.post(
        f"/api/vehicles/import?dry_run={str(dry_run).lower()}",
        files={"file": (name, content, "application/octet-stream")},
    )


def _seed(db: Session):
    db.add(RegisteredVehicle(plate="GJ01AA0001", owner_name="X", category="staff"))
    db.flush()


def test_dry_run_preview(admin_client: TestClient, db: Session):
    _seed(db)
    result = _upload(admin_client, CSV.encode()).json()
    assert result["dry_run"] is True
    assert (result["total_rows"], result["ok_rows"], result["imported"]) == (8, 2, 0)
    by_row = {r["row"]: r for r in result["rows"]}
    assert by_row[2]["ok"] and by_row[5]["ok"]
    assert "Duplicate of row 2" in by_row[3]["errors"][0]
    assert "not a valid Indian plate" in by_row[4]["errors"][0]
    assert any("owner_name" in e for e in by_row[6]["errors"])
    assert any("category" in e for e in by_row[7]["errors"])
    assert "already registered" in by_row[8]["errors"][0]
    assert "not a date" in by_row[9]["errors"][0]
    assert db.query(RegisteredVehicle).count() == 1  # nothing written


def test_commit_imports_only_good_rows(admin_client: TestClient, db: Session):
    _seed(db)
    result = _upload(admin_client, CSV.encode(), dry_run=False).json()
    assert result["imported"] == 2
    plates = {v.plate for v in db.query(RegisteredVehicle).all()}
    assert plates == {"GJ01AA0001", "MH12AB1234", "KA01MJ2022"}
    ravi = db.query(RegisteredVehicle).filter_by(plate="KA01MJ2022").one()
    assert ravi.valid_until.isoformat() == "2027-06-30"
    assert actions(db, "vehicle.") == ["vehicle.import"]


def test_excel_upload(admin_client: TestClient):
    book = Workbook()
    sheet = book.active
    sheet.append(["plate", "owner", "category"])
    sheet.append(["MH12AB1234", "Asha", "staff"])
    buffer = io.BytesIO()
    book.save(buffer)
    result = _upload(admin_client, buffer.getvalue(), "list.xlsx").json()
    assert result["ok_rows"] == 1


def test_bad_files_rejected(admin_client: TestClient):
    assert _upload(admin_client, b"x", "list.txt").status_code == 422
    assert _upload(admin_client, b"name,dept\nA,B\n").status_code == 422
    assert _upload(admin_client, b"\xff\xfe\x00bad").status_code == 422


def test_guard_cannot_import(guard_client: TestClient):
    assert _upload(guard_client, CSV.encode()).status_code == 403
