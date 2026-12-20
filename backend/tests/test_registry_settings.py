from datetime import date

from sqlalchemy.orm import Session

from gate_api.models import RegisteredVehicle, SettingRow
from gate_api.services import decision
from gate_api.services.registry import DbRegistry
from gate_api.services.settings import confidence_threshold


def test_db_registry_exact_match_only(db: Session):
    db.add(RegisteredVehicle(plate="MH12AB1234", owner_name="A", category="staff"))
    db.flush()
    registry = DbRegistry(db)
    assert registry.get_exact("MH12AB1234").owner_name == "A"
    assert registry.get_exact("MH12AB123") is None
    assert registry.get_exact("mh12ab1234") is None


def test_decide_with_db_registry(db: Session):
    db.add(RegisteredVehicle(plate="MH12AB1234", owner_name="A", category="staff"))
    db.flush()

    class Read:
        format_valid = True
        confidence = 0.99

    result = decision.decide(Read(), "MH12AB1234", DbRegistry(db), 0.8, date.today())
    assert result.decision == "allow"


def test_settings_table_overrides_env_default(db: Session):
    assert confidence_threshold(db) == 0.80
    db.add(SettingRow(key="confidence_threshold", value=0.9))
    db.flush()
    assert confidence_threshold(db) == 0.9
