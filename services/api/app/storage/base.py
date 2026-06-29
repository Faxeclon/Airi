from typing import Protocol

StoreData = dict[str, list[dict[str, object]]]


class StorageService(Protocol):
    def load(self) -> StoreData:
        ...

    def save(self, data: StoreData) -> None:
        ...

    def list_collection(self, name: str) -> list[dict[str, object]]:
        ...

    def replace_collection(self, name: str, items: list[dict[str, object]]) -> None:
        ...