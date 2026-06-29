import json
from pathlib import Path
from threading import Lock

from services.api.app.storage.base import StoreData


class JsonFileStorage:
    def __init__(self, path: Path, seed_data: StoreData) -> None:
        self._path = path
        self._seed_data = seed_data
        self._lock = Lock()
        self._ensure_file()

    def load(self) -> StoreData:
        with self._lock:
            return self._read_unlocked()

    def save(self, data: StoreData) -> None:
        with self._lock:
            self._write_unlocked(data)

    def list_collection(self, name: str) -> list[dict[str, object]]:
        data = self.load()
        return list(data.get(name, []))

    def replace_collection(self, name: str, items: list[dict[str, object]]) -> None:
        with self._lock:
            data = self._read_unlocked()
            data[name] = items
            self._write_unlocked(data)

    def _ensure_file(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._write_unlocked(self._seed_data)
            return

        data = self._read_unlocked()
        changed = False
        for collection in ["areas", "projects", "conversations", "messages", "memories", "tasks", "avatar_states"]:
            if collection not in data:
                data[collection] = []
                changed = True
        if changed:
            self._write_unlocked(data)

    def _read_unlocked(self) -> StoreData:
        if not self._path.exists():
            return dict(self._seed_data)

        raw = self._path.read_text(encoding="utf-8").strip()
        if not raw:
            return dict(self._seed_data)
        return json.loads(raw)

    def _write_unlocked(self, data: StoreData) -> None:
        self._path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )


# TODO: Add SupabaseStorage with the same StorageService contract when Supabase is enabled.