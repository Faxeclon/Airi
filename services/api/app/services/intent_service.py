from services.api.app.models import IntentName


class IntentService:
    def classify(self, text: str) -> IntentName:
        normalized = text.lower()

        if any(keyword in normalized for keyword in ["tarea", "pendiente", "recordar"]):
            return "task"
        if any(keyword in normalized for keyword in ["codigo", "código", "archivo", "repo", "bug"]):
            return "coding"
        if any(keyword in normalized for keyword in ["idea", "concepto", "nombre"]):
            return "idea"
        if any(keyword in normalized for keyword in ["resumen", "explica", "ordena"]):
            return "organize"
        return "chat"