from services.api.app.models import Area, AreaCreate


class AreaRepository:
    def __init__(self, initial_areas: list[Area] | None = None) -> None:
        self._areas: dict[str, Area] = {area.id: area for area in initial_areas or []}

    def list(self) -> list[Area]:
        return list(self._areas.values())

    def get(self, area_id: str | None) -> Area | None:
        if area_id is None:
            return None
        return self._areas.get(area_id)

    def create(self, payload: AreaCreate) -> Area:
        area = Area(**payload.model_dump())
        self._areas[area.id] = area
        return area