from fastapi import APIRouter

from gate_api.schemas.entries import PurposeOut
from gate_api.security import DB, CurrentUser
from gate_api.services.entries import active_purposes

router = APIRouter(prefix="/purposes", tags=["purposes"])


@router.get("")
def list_purposes(db: DB, _: CurrentUser) -> list[PurposeOut]:
    return [PurposeOut.model_validate(p) for p in active_purposes(db)]
