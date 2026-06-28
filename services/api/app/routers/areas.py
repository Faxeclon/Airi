from fastapi import APIRouter

from services.api.app.mock_store import areas
from services.api.app.models import Area, AreaCreate

router = APIRouter(prefix="/areas", tags=["areas"])


@router.get("")
def list_areas() -> list[Area]:
    return areas


@router.post("")
def create_area(payload: AreaCreate) -> Area:
    area = Area(**payload.model_dump())
    areas.append(area)
    return area
