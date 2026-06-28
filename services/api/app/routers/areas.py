from fastapi import APIRouter, Depends

from services.api.app.dependencies import get_area_repository
from services.api.app.models import AreaCreate, AreaResponse
from services.api.app.repositories.area_repository import AreaRepository

router = APIRouter(prefix="/areas", tags=["areas"])


@router.get("", response_model=list[AreaResponse])
def list_areas(repository: AreaRepository = Depends(get_area_repository)) -> list[AreaResponse]:
    return repository.list()


@router.post("", response_model=AreaResponse)
def create_area(
    payload: AreaCreate,
    repository: AreaRepository = Depends(get_area_repository),
) -> AreaResponse:
    return repository.create(payload)