from services.api.app.storage.base import StoreData


class SupabaseStorage:
    def load(self) -> StoreData:
        raise NotImplementedError("Supabase storage is planned for a future phase.")

    def save(self, data: StoreData) -> None:
        raise NotImplementedError("Supabase storage is planned for a future phase.")

    def list_collection(self, name: str) -> list[dict[str, object]]:
        raise NotImplementedError("Supabase storage is planned for a future phase.")

    def replace_collection(self, name: str, items: list[dict[str, object]]) -> None:
        raise NotImplementedError("Supabase storage is planned for a future phase.")