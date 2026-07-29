import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass(frozen=True)
class VoiceCommandCorrection:
    original_text: str
    suggested_text: str | None
    correction_applied: bool
    correction_confidence: float
    correction_reason: str | None


OPEN_VERBS = {"abre", "abrir", "inicia", "iniciar", "pon", "havre", "habre"}
CLOSE_VERBS = {"cierra", "cerrar", "apaga", "apagar", "sierra", "cera"}
APP_ALIASES = {
    "open_youtube_music": ("youtube music", "yutub music", "musica de youtube", "youtube musica"),
    "open_vscode": ("visual studio code", "visual estudio code", "visual estudio", "vs code", "vscode", "el ide", "mi editor"),
    "open_spotify": ("spotify", "espotifai", "spoti"),
    "open_youtube": ("youtube", "yutub", "yu tub", "videos"),
    "open_chrome": ("google chrome", "chrome", "crom", "google", "navegador", "internet"),
    "open_airi_folder": ("el proyecto airi", "la carpeta de airi", "la carpeta del proyecto airi", "mi proyecto airi", "el repo de airi"),
    "open_discord": ("discord", "discor", "discort"),
    "open_whatsapp": ("whatsapp", "whats", "wasap", "guasap", "whatsapp desktop"),
    "open_steam": ("steam", "stim", "stin", "mis juegos", "la tienda de juegos"),
}
CLOSE_ALIASES = {
    "close_vscode": APP_ALIASES["open_vscode"],
    "close_spotify": APP_ALIASES["open_spotify"],
    "close_discord": APP_ALIASES["open_discord"],
    "close_whatsapp": APP_ALIASES["open_whatsapp"],
    "close_steam": APP_ALIASES["open_steam"],
    "close_chrome": APP_ALIASES["open_chrome"],
}
CANONICAL_LABELS = {
    "open_vscode": "Visual Studio Code", "open_spotify": "Spotify", "open_youtube": "YouTube",
    "open_youtube_music": "YouTube Music", "open_chrome": "Google Chrome", "open_airi_folder": "el proyecto Airi",
    "open_discord": "Discord", "open_whatsapp": "WhatsApp", "open_steam": "Steam",
    "close_vscode": "Visual Studio Code", "close_spotify": "Spotify", "close_discord": "Discord",
    "close_whatsapp": "WhatsApp", "close_steam": "Steam", "close_chrome": "Google Chrome",
}


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_accents = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", without_accents)).strip()


def _best_app(value: str, aliases: dict[str, tuple[str, ...]]) -> tuple[str, float] | None:
    candidates: list[tuple[float, int, str]] = []
    for action_id, app_aliases in aliases.items():
        for alias in app_aliases:
            if value == alias:
                return action_id, 1.0
            if alias in value:
                candidates.append((1.0, len(alias), action_id))
            else:
                candidates.append((SequenceMatcher(None, value, alias).ratio(), len(alias), action_id))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    score, _, action_id = candidates[0]
    if score < 0.78:
        return None
    if len(candidates) > 1 and score - candidates[1][0] < 0.06:
        return None
    return action_id, score


def normalize_voice_command(text: str) -> VoiceCommandCorrection:
    original = text.strip()
    normalized = _normalize(original)
    if not normalized:
        return VoiceCommandCorrection(original, None, False, 0.0, None)

    if normalized in {"vamos a codiar", "vamos a codear"}:
        return VoiceCommandCorrection(original, "vamos a programar", True, 0.92, "correccion de frase de programacion")

    negative = normalized.startswith("no ") or normalized.startswith("nunca ")
    verb = None
    verb_score = 0.0
    remainder = ""
    for candidate in sorted(OPEN_VERBS | CLOSE_VERBS, key=len, reverse=True):
        if normalized == candidate or normalized.startswith(candidate + " "):
            verb = candidate
            verb_score = 1.0
            remainder = normalized[len(candidate):].strip()
            break
    if verb is None:
        if normalized.startswith("no habras ") or normalized.startswith("no habres "):
            verb = "no abras"
            verb_score = 0.95
            remainder = normalized.split(" ", 2)[-1]
            negative = True
        elif normalized.startswith("no cierres "):
            verb = "no cierres"
            verb_score = 1.0
            remainder = normalized[len("no cierres "):].strip()
            negative = True
        else:
            return VoiceCommandCorrection(original, None, False, 0.0, None)

    if verb in OPEN_VERBS:
        action_match = _best_app(remainder, APP_ALIASES)
        corrected_verb = "abre"
    elif verb in CLOSE_VERBS:
        action_match = _best_app(remainder, CLOSE_ALIASES)
        corrected_verb = "cierra"
    else:
        action_match = _best_app(remainder, APP_ALIASES if verb == "no abras" else CLOSE_ALIASES)
        corrected_verb = verb

    if action_match is None:
        return VoiceCommandCorrection(original, None, False, 0.0, None)
    action_id, app_score = action_match
    if negative:
        corrected_verb = "no abras" if verb in OPEN_VERBS or verb == "no abras" else "no cierres"
        label = CANONICAL_LABELS.get(action_id, remainder)
        suggested = f"{corrected_verb} {label}"
    else:
        label = CANONICAL_LABELS.get(action_id, remainder)
        suggested = f"{corrected_verb} {label}"
    confidence = round(min(0.99, (verb_score + app_score) / 2), 2)
    if suggested == original:
        return VoiceCommandCorrection(original, None, False, 0.0, None)
    return VoiceCommandCorrection(original, suggested, True, confidence, "normalizacion de comando local")
