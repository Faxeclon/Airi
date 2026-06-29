from __future__ import annotations

from services.api.app.models import Area, AreaCreate
from services.api.app.storage.base import StorageService


class AreaRepository:
    def __init__(self, storage: StorageService) -> None:
        self._storage = storage

    def list(self) -> list[Area]:
        return [Area.model_validate(item) for item in self._storage.list_collection("areas")]

    def get(self, area_id: str | None) -> Area | None:
        if area_id is None:
            return None
        return next((area for area in self.list() if area.id == area_id), None)

    def create(self, payload: AreaCreate) -> Area:
        area = Area(**payload.model_dump())
        areas = self.list()
        areas.append(area)
        self._storage.replace_collection("areas", [item.model_dump(mode="json") for item in areas])
        return area