import csv
import ctypes
import os
import re
import shutil
import subprocess
import unicodedata
import webbrowser
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import quote, quote_plus

from services.api.app.actions.windows_media_controls import send_media_command
from services.api.app.models import ActionExecutionResult

ALLOWED_ACTIONS = {
    "open_vscode", "open_spotify", "open_youtube", "open_youtube_music", "open_chrome",
    "open_airi_folder", "open_discord", "open_whatsapp", "open_steam",
    "close_vscode", "close_spotify", "close_discord", "close_whatsapp", "close_steam", "close_chrome",
    "search_web", "search_youtube", "search_youtube_music", "search_spotify",
    "media_play", "media_pause", "media_play_pause", "media_next", "media_previous", "media_stop",
    "volume_up", "volume_down", "volume_mute",
}

ACTION_LABELS = {
    "open_vscode": "Visual Studio Code", "open_spotify": "Spotify", "open_youtube": "YouTube",
    "open_youtube_music": "YouTube Music", "open_chrome": "Google Chrome",
    "open_airi_folder": "la carpeta de Airi", "open_discord": "Discord",
    "open_whatsapp": "WhatsApp", "open_steam": "Steam", "close_vscode": "Visual Studio Code",
    "close_spotify": "Spotify", "close_discord": "Discord", "close_whatsapp": "WhatsApp",
    "close_steam": "Steam", "close_chrome": "Google Chrome",
    "search_web": "Google", "search_youtube": "YouTube", "search_youtube_music": "YouTube Music", "search_spotify": "Spotify",
    "media_play": "la reproduccion", "media_pause": "la reproduccion", "media_play_pause": "la reproduccion",
    "media_next": "la siguiente cancion", "media_previous": "la cancion anterior", "media_stop": "la reproduccion",
    "volume_up": "el volumen", "volume_down": "el volumen", "volume_mute": "el silencio",
}

ACTION_ALIASES = {
    "open_youtube_music": ("abre youtube music", "abre yutub music", "abre musica de youtube", "abre youtube musica", "pon youtube music"),
    "open_vscode": ("abre vscode", "abre visual studio code", "abre vs code", "abre visual estudio code", "abre visual estudio", "abre mi ide", "abre mi editor", "abre el editor", "abre el ide", "quiero programar", "vamos a programar", "vamos a codear", "vamos a codiar", "abre el aire de programacion", "abre el editor de codigo"),
    "open_spotify": ("abre spotify", "abre espotifai", "abre spoti", "pon spotify", "abre musica en spotify", "quiero escuchar musica en spotify", "pon musica", "abre musica", "quiero escuchar musica", "abre la musica"),
    "open_youtube": ("abre youtube", "abre yutub", "abre yu tub", "abre videos", "abre el youtube", "pon youtube"),
    "open_chrome": ("abre chrome", "abre google chrome", "abre crom", "abre google", "abre navegador", "abre el navegador", "abre internet"),
    "open_airi_folder": ("abre el proyecto airi", "abre la carpeta de airi", "abre la carpeta del proyecto airi", "muestra la carpeta de airi", "ve a la carpeta de airi", "abre mi proyecto airi", "abre el repo de airi"),
    "open_discord": ("abre discord", "abrir discord", "inicia discord", "pon discord", "abre discor", "abre discort"),
    "open_whatsapp": ("abre whatsapp", "abrir whatsapp", "abre whats", "abre wasap", "abre guasap", "abre whatsapp desktop", "abre el whatsapp"),
    "open_steam": ("abre steam", "abrir steam", "inicia steam", "abre stim", "abre stin", "abre mis juegos", "abre la tienda de juegos"),
    "close_vscode": ("cierra vscode", "cierra visual studio code", "cierra vs code", "cierra mi editor", "cierra el ide"),
    "close_spotify": ("cierra spotify", "cierra la musica", "apaga spotify"),
    "close_discord": ("cierra discord", "apaga discord"),
    "close_whatsapp": ("cierra whatsapp", "cierra wasap", "cierra guasap"),
    "close_steam": ("cierra steam", "cierra mis juegos"),
    "close_chrome": ("cierra chrome", "cierra navegador", "cierra google chrome"),
    "media_pause": ("pausa la musica", "pausa la cancion", "pause la musica", "pause la cancion", "dale pausa a la musica", "pon pausa", "pon en pausa la musica", "pon en pausa la cancion", "pon un pausa la musica", "pon un pausa la cancion", "pausa spotify", "deten momentaneamente la musica"),
    "media_play": ("reanuda la musica", "reanude la musica", "ranude la musica", "reanude spotify", "ranude spotify", "continua la cancion", "continua con la musica", "sigue con la cancion", "sigue reproduciendo", "dale play a la musica", "dale play", "pon play", "vuelve a poner la musica", "vuelve a reproducir la musica", "reanuda spotify"),
    "media_play_pause": ("reproduce la musica", "reproducir la musica", "reproduce spotify"),
    "media_next": ("siguiente cancion", "pasa a la siguiente cancion", "cambia de cancion", "pon la siguiente"),
    "media_previous": ("cancion anterior", "vuelve a la cancion anterior", "pon la anterior"),
    "media_stop": ("deten la reproduccion", "para la musica", "deten la musica"),
    "volume_up": ("sube el volumen", "sube el volumen de windows", "sube el volumen del sistema", "sube el volumen de la pc", "sube el sonido", "mas volumen", "sube un poco el volumen", "sube bastante el volumen"),
    "volume_down": ("baja el volumen", "baja el volumen de windows", "baja el volumen del sistema", "baja el volumen de la pc", "baja el sonido", "menos volumen", "baja un poco el volumen", "baja bastante el volumen"),
    "volume_mute": ("silencia el audio", "mutea el audio", "silencia el sonido", "mutea el sonido", "silencia windows", "mutea el sistema"),
}

AMBIGUOUS_ALIASES = {
    "abre visual estudio", "abre mi editor", "abre el editor", "abre el ide", "vamos a codiar", "abre el aire de programacion",
    "abre espotifai", "abre spoti", "pon musica", "abre musica", "quiero escuchar musica", "abre la musica", "abre yu tub", "abre videos",
    "abre crom", "abre google", "abre internet", "abre el proyecto del asistente", "abre discor", "abre discort", "abre whats", "abre wasap",
    "abre guasap", "abre stim", "abre stin", "abre mis juegos", "abre la tienda de juegos",
}
FUZZY_ALIASES = AMBIGUOUS_ALIASES | {"abre visul studio", "abre mi editor raro", "abre la carpeta del asistente"}

PROCESS_NAMES = {
    "open_vscode": "Code.exe", "close_vscode": "Code.exe", "open_spotify": "Spotify.exe", "close_spotify": "Spotify.exe",
    "open_chrome": "chrome.exe", "close_chrome": "chrome.exe", "open_discord": "Discord.exe", "close_discord": "Discord.exe",
    "open_whatsapp": "WhatsApp.exe", "close_whatsapp": "WhatsApp.exe", "open_steam": "steam.exe", "close_steam": "steam.exe",
}

NEGATION_MARKERS = ("no abras", "no abrir", "no quiero abrir", "evita abrir", "no ejecutes", "no ejecutar", "no abras nada", "no quiero que abras", "no cierres", "no cerrar", "no quiero cerrar")
UNSAFE_MARKERS = ("borra", "borres", "elimina", "eliminar", "ejecuta este comando", "ejecutar este comando", "abre una url", "abre url", "mata procesos", "cierra procesos", "taskkill", "cierra calculadora", "cierra explorer", "cierra windows")
EXPLANATION_MARKERS = ("explica", "explicame", "dime", "ayudame", "ayuda", "analiza", "resumen", "resume", "como", "por que", "que hago", "tutorial", "configurar", "instalar", "error", "errores", "problema", "falla", "no abre", "no funciona")
QUESTION_PREFIXES = ("cual ", "que ", "como ", "por que ", "dime ", "explicame ", "quiero saber ", "puedes decirme ")
MEDIA_ACTIONS = {"media_play", "media_pause", "media_play_pause", "media_next", "media_previous", "media_stop", "volume_up", "volume_down", "volume_mute"}
MEDIA_NEGATION_MARKERS = ("no pauses", "no cambies de cancion", "no le des play", "no pongas play", "no reanudes", "no ranudes", "no subas el volumen", "no bajes el volumen", "no silencies el audio", "no mutees el audio")
DIRECT_MEDIA_COMMANDS = {
    "pon play": "media_play",
    "dale play": "media_play",
    "dale al play": "media_play",
    "pon pausa": "media_pause",
    "dale pausa": "media_pause",
    "dale a pausa": "media_pause",
    "ponlo en pausa": "media_pause",
    "vuelve a poner play": "media_play",
}


@dataclass(frozen=True)
class ActionDecision:
    action_id: str
    confidence: float
    needs_confirmation: bool
    source: str
    query: str | None = None
    target: str | None = None


@dataclass(frozen=True)
class ActionResult:
    action_id: str
    reply: str
    provider_used: str
    avatar_state: str
    requires_confirmation: bool = False
    action_type: str = "open"
    reason: str | None = None
    execution: ActionExecutionResult | None = None
    metadata: dict[str, object] = field(default_factory=dict)


def normalize_text(text: str) -> str:
    without_accents = "".join(character for character in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(character) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", without_accents)).strip()


def is_blocked_request(text: str) -> bool:
    raw = text.lower()
    normalized = normalize_text(text)
    if any(marker in normalized for marker in NEGATION_MARKERS + UNSAFE_MARKERS):
        return True
    if re.search(r"(?:[a-z]:\\|\\\\|https?://|file:)", raw):
        return True
    return "url" in normalized or "ruta arbitraria" in normalized


def is_explanatory_request(text: str) -> bool:
    normalized = normalize_text(text)
    if normalized.startswith(("busca ", "buscame ", "buscar ", "busqueme ")):
        return False
    return any(marker in normalized for marker in EXPLANATION_MARKERS)


COURTESY_PREFIXES = ("por favor ", "porfa ")
INVOCATION_PREFIXES = ("hola airi ", "oye airi ", "airi por favor ", "airi ")


def strip_invocation_prefix(text: str) -> str:
    normalized = normalize_text(text)
    changed = True
    while changed and normalized:
        changed = False
        for prefix in INVOCATION_PREFIXES + COURTESY_PREFIXES:
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix):].strip()
                changed = True
                break
    for suffix in (" por favor", " porfa"):
        if normalized.endswith(suffix):
            normalized = normalized[:-len(suffix)].strip()
            break
    return normalized


def normalize_action_command(text: str) -> str:
    """Normalize direct imperative variants without rewriting conversation."""
    normalized = strip_invocation_prefix(text)
    if not normalized or normalized.startswith(("no ", "nunca ", "que ", "como ", "por que ", "explicame ", "dime ", "puedes decirme ")):
        return normalized
    replacements = (
        ("abrame ", "abre "), ("abreme ", "abre "), ("abra ", "abre "),
        ("cierre ", "cierra "), ("ponga ", "pon "), ("suba ", "sube "),
        ("baje ", "baja "), ("pause ", "pausa "), ("reanude ", "reanuda "), ("ranude ", "reanuda "),
    )
    for source, target in replacements:
        if normalized.startswith(source):
            if source == "ranude " and not any(marker in normalized for marker in ("musica", "cancion", "pista", "reproduccion", "spotify", "youtube music", "audio")):
                return normalized
            return target + normalized[len(source):]
    if normalized.startswith("abrir "):
        return "abre " + normalized[len("abrir "):]
    if normalized.startswith("cerrar "):
        return "cierra " + normalized[len("cerrar "):]
    return normalized


def has_explicit_action_intent(text: str) -> bool:
    normalized = normalize_action_command(text)
    if not normalized:
        return False
    if is_media_negation(normalized) or is_blocked_request(normalized):
        return False
    if normalized.startswith(QUESTION_PREFIXES) or is_explanatory_request(normalized):
        return False
    if has_direct_media_command(normalized):
        return True
    if normalized.startswith(("busca ", "buscame ", "buscar ", "busqueme ")):
        return bool(normalized.split(" ", 1)[1].strip())
    if normalized.startswith(("abre ", "abrir ", "inicia ", "iniciar ", "lanza ", "muestra ", "enfoca ", "ve a ", "cierra ", "cerrar ")):
        return any(alias in normalized for action_id, aliases in ACTION_ALIASES.items() if action_id.startswith(("open_", "close_")) for alias in aliases)
    if normalized.startswith("pon ") and re.search(r"\d+\s*(?:%|por ciento)", normalized) and ("volumen" in normalized or "spotify" in normalized):
        return True
    if normalized.startswith("pon "):
        return any(alias in normalized for action_id, aliases in ACTION_ALIASES.items() if action_id.startswith("open_") for alias in aliases)
    if is_player_volume_request(normalized):
        return True
    if has_media_verb(normalized):
        return has_media_target(normalized)
    if normalized.startswith(("sube ", "baja ", "silencia ", "mutea ")):
        return any(target in normalized for target in ("volumen", "sonido", "audio", "musica", "cancion", "reproduccion", "spotify", "youtube music", "windows", "sistema", "pc"))
    if normalized.startswith(("mas volumen", "menos volumen")):
        return True
    return False


def has_direct_media_command(normalized_text: str) -> bool:
    return resolve_direct_media_command(normalized_text) is not None


def resolve_direct_media_command(normalized_text: str) -> str | None:
    return DIRECT_MEDIA_COMMANDS.get(normalized_text)


def has_media_verb(normalized_text: str) -> bool:
    return normalized_text.startswith((
        "pausa", "pon pausa", "pon en pausa", "pon un pausa", "reanuda", "ranude", "continua ", "sigue ", "dale play", "pon play", "dale pausa", "vuelve a reproducir",
        "siguiente ", "pasa a la siguiente", "pon la siguiente", "cancion anterior",
        "pon la anterior", "deten ", "para ",
    ))


def has_media_target(normalized_text: str) -> bool:
    if normalized_text in {"pon pausa", "dale play", "pon play"}:
        return True
    playback_targets = ("musica", "cancion", "reproduccion", "spotify", "audio", "pista", "reproduciendo", "la siguiente", "la anterior")
    return any(target in normalized_text for target in playback_targets)


def extract_media_target(text: str) -> str | None:
    normalized = normalize_text(text)
    if "youtube music" in normalized:
        return "youtube music"
    if "spotify" in normalized:
        return "spotify"
    return None


def is_player_volume_request(text: str) -> bool:
    normalized = normalize_text(text)
    player_targets = ("spotify", "youtube music", "la cancion", "la musica", "el reproductor", "la reproduccion", "suene mas fuerte", "suene menos fuerte", "suene mas alto", "suene mas bajo", "mas fuerte", "menos fuerte", "mas alto", "mas bajo")
    return any(target in normalized for target in player_targets) and any(marker in normalized for marker in ("volumen", "sube", "baja", "mas fuerte", "menos fuerte", "suene"))


def is_ambiguous_volume_request(text: str) -> bool:
    normalized = normalize_text(text)
    if is_player_volume_request(normalized) and any(target in normalized for target in ("spotify", "youtube music", "el reproductor", "la reproduccion")):
        return False
    return normalized in {"baja la musica", "sube la musica", "pon la musica mas fuerte", "haz que suene mas bajo", "haz que suene mas alto"}


def is_player_volume_percentage_request(text: str) -> bool:
    normalized = normalize_text(text)
    return bool(re.search(r"\d+\s*(?:%|por ciento)", normalized)) and any(target in normalized for target in ("spotify", "youtube music", "el reproductor", "la cancion", "la musica"))


def has_action_target(text: str, action_id: str) -> bool:
    normalized = normalize_text(text)
    return any(alias in normalized for alias in ACTION_ALIASES.get(action_id, ()))


def is_media_negation(text: str) -> bool:
    normalized = normalize_text(text)
    return normalized.startswith(MEDIA_NEGATION_MARKERS)


def blocked_action_request(text: str) -> ActionResult | None:
    raw = text.lower().strip()
    normalized = normalize_text(text)
    has_arbitrary_target = bool(re.search(r"(?:https?://|www\.|[a-z]:\\|\\\\)", raw)) or "sitio random" in normalized
    if has_arbitrary_target and any(verb in normalized for verb in ("abre", "abrir", "inicia", "pon")):
        return ActionResult("none", "No puedo abrir URLs arbitrarias todavia. Puedo buscarlo en la web si quieres.", "web_search_action_blocked", "warning", reason="arbitrary_url")
    if any(marker in normalized for marker in ("ejecuta este comando", "ejecutar este comando", "busca y borra", "busca y elimina")):
        return ActionResult("none", "No puedo ejecutar comandos ni borrar archivos desde aqui.", "local_action_blocked", "warning", reason="unsafe_request")
    return None


def requests_other_instance(text: str) -> bool:
    normalized = normalize_text(text)
    return any(marker in normalized for marker in (
        "otra ventana", "otra instancia", "otro vscode", "otro discord", "otro chrome", "otro spotify", "otro steam", "otro whatsapp",
    ))


def unsupported_tab_request(text: str) -> ActionResult | None:
    normalized = normalize_text(text)
    if normalized in {"cierra youtube", "cierra el youtube", "cierra youtube music", "cierra yutub"}:
        return ActionResult("none", "No puedo cerrar solo esa pestana todavia. Puedo ayudarte a cerrar el navegador si lo confirmas.", "local_action", "warning", reason="browser_tab")
    return None


SEARCH_PATTERNS = (
    ("search_youtube_music", ("youtube music", "musica de youtube")),
    ("search_youtube", ("youtube", "yutub")),
    ("search_spotify", ("spotify", "espotifai", "spoti")),
)
_SEARCH_TRIGGERS = ("busca", "buscame", "buscar", "pon", "busqueme")
EXPLICIT_ACTION_VERBS = (
    "abre ", "abrir ", "inicia ", "iniciar ", "lanza ", "muestra ", "enfoca ", "ve a ",
    "cierra ", "cerrar ", "termina ", "busca ", "buscame ", "buscar ", "pon ", "reproduce ",
    "pausa", "reanuda", "siguiente", "cancion anterior", "deten ", "para ", "reproduce ", "sube ", "baja ",
)


def _clean_search_query(value: str) -> str | None:
    query = normalize_text(value)
    if not query or len(query) > 200 or is_blocked_request(query):
        return None
    if re.search(r"(?:https?://|www\.|[a-z]:\\|\\\\)", query):
        return None
    return query


def extract_search_decision(text: str) -> ActionDecision | None:
    if is_blocked_request(text):
        return None
    normalized = normalize_text(text)
    search_prefixes = _SEARCH_TRIGGERS + ("abre youtube y busca", "abre youtube y pon", "abre youtube music y busca", "abre youtube music y pon", "abre spotify y busca", "abre spotify y pon")
    if not normalized or not normalized.startswith(search_prefixes):
        return None

    web_match = re.match(r"^(?:busca|buscame|buscar|busqueme) (?:en )?(?:google|internet|web) (.+)$", normalized)
    if web_match:
        query = _clean_search_query(web_match.group(1))
        if query:
            return ActionDecision("search_web", 1.0, False, "deterministic_search", query=query)
        return None

    for action_id, platforms in SEARCH_PATTERNS:
        for platform in platforms:
            patterns = (
                rf"^busca (?:en )?{re.escape(platform)} (.+)$",
                rf"^buscame (?:en )?{re.escape(platform)} (.+)$",
                rf"^buscar (?:en )?{re.escape(platform)} (.+)$",
                rf"^pon (.+) en {re.escape(platform)}$",
                rf"^busca (.+) en {re.escape(platform)}$",
                rf"^buscame (.+) en {re.escape(platform)}$",
                rf"^abre {re.escape(platform)} y (?:busca|pon|reproduce) (.+)$",
            )
            for pattern in patterns:
                match = re.match(pattern, normalized)
                if match:
                    query = _clean_search_query(match.group(1))
                    if query:
                        return ActionDecision(action_id, 1.0, False, "deterministic_search", query=query)
                    return None

    query_match = re.match(r"^(?:busca|buscame|buscar|busqueme) (.+)$", normalized)
    if query_match:
        query = _clean_search_query(query_match.group(1))
        if query:
            return ActionDecision("search_web", 1.0, False, "deterministic_search", query=query)
    return None


def search_without_query(text: str) -> bool:
    normalized = normalize_text(text)
    return normalized in {"busca", "buscame", "buscar", "pon musica", "pon musica en spotify", "pon musica en youtube music", "busca en youtube", "busca en spotify", "busca en youtube music"}


def _search_url(action_id: str, query: str) -> str:
    encoded = quote_plus(query)
    return {
        "search_web": f"https://www.google.com/search?q={encoded}",
        "search_youtube": f"https://www.youtube.com/results?search_query={encoded}",
        "search_youtube_music": f"https://music.youtube.com/search?q={encoded}",
        "search_spotify": f"https://open.spotify.com/search/{encoded}",
    }[action_id]


def match_deterministic(text: str) -> ActionDecision | None:
    normalized = normalize_action_command(text)
    if is_blocked_request(normalized) or is_media_negation(normalized) or normalized.startswith(QUESTION_PREFIXES) or not has_explicit_action_intent(normalized):
        return None
    if is_player_volume_percentage_request(normalized) or is_player_volume_request(normalized) or is_ambiguous_volume_request(normalized):
        return None
    direct_action_id = resolve_direct_media_command(normalized)
    if direct_action_id is not None:
        return ActionDecision(direct_action_id, 1.0, False, "deterministic", target=extract_media_target(normalized))
    match_text = normalized
    for prefix in ("abre otra ventana de ", "abre otra instancia de ", "abre otro "):
        if match_text.startswith(prefix):
            match_text = "abre " + match_text[len(prefix):]
            break
    matches = [(len(alias), action_id, alias) for action_id, aliases in ACTION_ALIASES.items() for alias in aliases if alias in match_text]
    if matches:
        longest = max(length for length, _, _ in matches)
        strongest = [(action_id, alias) for length, action_id, alias in matches if length == longest]
        action_ids = {action_id for action_id, _ in strongest}
        if len(action_ids) == 1:
            action_id, alias = strongest[0]
            close = action_id.startswith("close_")
            ambiguous = alias in AMBIGUOUS_ALIASES
            repeat = "5" if action_id in {"volume_up", "volume_down"} and "bastante" in normalized else "1" if action_id in {"volume_up", "volume_down"} and "poco" in normalized else None
            return ActionDecision(action_id, 0.60 if ambiguous else 1.0, close or ambiguous, "deterministic", query=repeat, target=extract_media_target(normalized))
    fuzzy_matches = []
    for action_id, aliases in ACTION_ALIASES.items():
        for alias in aliases:
            if alias in FUZZY_ALIASES:
                fuzzy_matches.append((SequenceMatcher(None, normalized, alias).ratio(), action_id))
    fuzzy_matches.sort(reverse=True)
    if not fuzzy_matches or fuzzy_matches[0][0] < 0.85:
        return None
    best_score, best_action = fuzzy_matches[0]
    if len(fuzzy_matches) > 1 and best_score - fuzzy_matches[1][0] < 0.06:
        return None
    return ActionDecision(best_action, min(best_score, 0.89), True, "fuzzy")


def execute_action(decision: ActionDecision, *, force: bool = False, request_other_instance: bool = False) -> ActionResult:
    action_id = decision.action_id
    label = ACTION_LABELS[action_id]
    if action_id in MEDIA_ACTIONS:
        repeat = int(decision.query) if decision.query and decision.query.isdigit() else 1
        result = send_media_command(action_id, repeat=repeat)  # type: ignore[arg-type]
        if not result.success:
            return ActionResult(action_id, result.message, "media_control_action", "warning", action_type="media_control", reason=result.error)
        messages = {
            "media_play": "Listo, reanude la musica.",
            "media_pause": "Listo, pause la musica.",
            "media_play_pause": "Listo.",
            "media_next": "Listo, pase a la siguiente.",
            "media_previous": "Listo, volvi a la anterior.",
            "media_stop": "Listo, detuve la reproduccion.",
            "volume_up": "Listo, subi el volumen.",
            "volume_down": "Listo, baje el volumen.",
            "volume_mute": "Listo, cambie el estado de silencio.",
        }
        return ActionResult(action_id, messages[action_id], "media_control_action", "success", action_type="media_control")
    if action_id.startswith("search_"):
        query = decision.query
        if not query:
            return ActionResult(action_id, "Que quieres que busque?", "local_action", "warning")
        try:
            used_desktop = False
            if action_id == "search_spotify":
                opened, used_desktop = _open_spotify_search(query)
            else:
                opened = _open_fixed_url(_search_url(action_id, query))
        except Exception:
            opened = False
        if opened:
            destination = ACTION_LABELS[action_id]
            provider = "local_action" if used_desktop else "web_search_action"
            return ActionResult(action_id, f"Listo, busque {query} en {destination}.", provider, "success")
        return ActionResult(action_id, "No pude abrir la busqueda.", "web_search_action", "warning")
    process_name = PROCESS_NAMES.get(action_id)
    if action_id.startswith("open_") and process_name and not force and _is_process_running(process_name):
        if not request_other_instance and _focus_existing_app(action_id):
            return ActionResult(action_id, f"{label} ya estaba abierto, lo traje al frente.", "local_action", "success")
        if request_other_instance:
            return ActionResult(action_id, f"{label} ya esta abierto. Quieres que abra otra instancia?", "local_action_pending", "warning", True, "open_again", "explicit_other_instance")
        return ActionResult(action_id, f"{label} ya esta abierto, pero no pude traerlo al frente. Quieres que intente abrirlo otra vez?", "local_action_pending", "warning", True, "open_again", "focus_failed")
    if action_id.startswith("close_") and not force:
        warning = " Podrias tener cambios sin guardar." if action_id in {"close_vscode", "close_chrome"} else ""
        return ActionResult(action_id, f"Quieres que cierre {label}?{warning}", "local_action_pending", "warning", True, "close", "close_confirmation")
    try:
        executed = _execute_target(action_id)
    except OSError:
        executed = False
    except Exception:
        return ActionResult(action_id, f"No pude {'cerrar' if action_id.startswith('close_') else 'abrir'} {label}. Ocurrio un error inesperado.", "local_action", "error", action_type="close" if action_id.startswith("close_") else "open")
    if executed:
        if action_id.startswith("close_"):
            return ActionResult(action_id, f"Listo, cerre {label}.", "local_action", "success", action_type="close")
        return ActionResult(action_id, f"Listo, abri {label}.", "local_action", "success")
    if action_id.startswith("close_"):
        if process_name and not _is_process_running(process_name):
            return ActionResult(action_id, f"No parece que {label} este abierto.", "local_action", "warning", action_type="close", reason="not_running")
        return ActionResult(action_id, f"No pude cerrar {label}. Puede que necesite cerrarse manualmente.", "local_action", "warning", action_type="close")
    if action_id == "open_discord":
        return ActionResult(action_id, "No pude abrir Discord. Parece que no esta instalado o no lo encontre.", "local_action", "warning")
    if action_id == "open_whatsapp":
        return ActionResult(action_id, "No pude abrir WhatsApp. Parece que no esta instalado o no lo encontre.", "local_action", "warning")
    if action_id == "open_steam":
        return ActionResult(action_id, "No pude abrir Steam. Revisa si esta instalado.", "local_action", "warning")
    return ActionResult(action_id, f"No pude abrir {label}. Revisa si esta instalado.", "local_action", "warning")


def confirmation_result(decision: ActionDecision) -> ActionResult:
    label = ACTION_LABELS[decision.action_id]
    if decision.action_id.startswith("close_"):
        warning = " Podrias tener cambios sin guardar." if decision.action_id in {"close_vscode", "close_chrome"} else ""
        return ActionResult(decision.action_id, f"Quieres que cierre {label}?{warning}", "local_action_pending", "warning", True, "close", "close_confirmation")
    return ActionResult(decision.action_id, f"Quieres que abra {label}?", "local_action_pending", "warning", True, "open_again", "ambiguous_open")


def _execute_target(action_id: str) -> bool:
    if action_id.startswith("search_"):
        return False
    if action_id == "open_youtube": return _open_fixed_url("https://www.youtube.com")
    if action_id == "open_youtube_music": return _open_fixed_url("https://music.youtube.com")
    if action_id == "open_airi_folder":
        repo_root = Path(__file__).resolve().parents[4]
        return _open_path(repo_root) if repo_root.is_dir() else False
    if action_id == "open_vscode":
        return _launch_from_path_or_command("code", (Path(os.getenv("LOCALAPPDATA", "")) / "Programs/Microsoft VS Code/Code.exe", Path(os.getenv("PROGRAMFILES", "")) / "Microsoft VS Code/Code.exe", Path(os.getenv("PROGRAMFILES(X86)", "")) / "Microsoft VS Code/Code.exe"))
    if action_id == "open_spotify":
        if hasattr(os, "startfile"):
            try: os.startfile("spotify:"); return True
            except OSError: pass
        return _launch_from_paths((Path(os.getenv("APPDATA", "")) / "Spotify/Spotify.exe", Path(os.getenv("PROGRAMFILES", "")) / "Spotify/Spotify.exe", Path(os.getenv("PROGRAMFILES(X86)", "")) / "Spotify/Spotify.exe"))
    if action_id == "open_chrome":
        return _launch_from_path_or_command("chrome", (Path(os.getenv("PROGRAMFILES", "")) / "Google/Chrome/Application/chrome.exe", Path(os.getenv("PROGRAMFILES(X86)", "")) / "Google/Chrome/Application/chrome.exe", Path(os.getenv("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe")) or _open_fixed_url("https://www.google.com")
    if action_id in {"open_discord", "open_whatsapp"}:
        paths = {
            "open_discord": (Path(os.getenv("LOCALAPPDATA", "")) / "Discord/Update.exe", Path(os.getenv("APPDATA", "")) / "Discord/Update.exe", Path(os.getenv("LOCALAPPDATA", "")) / "Discord/Discord.exe"),
            "open_whatsapp": (Path(os.getenv("LOCALAPPDATA", "")) / "WhatsApp/WhatsApp.exe", Path(os.getenv("LOCALAPPDATA", "")) / "Programs/WhatsApp/WhatsApp.exe", Path(os.getenv("APPDATA", "")) / "WhatsApp/WhatsApp.exe", Path(os.getenv("LOCALAPPDATA", "")) / "WhatsApp/WhatsApp.WA.exe", Path(os.getenv("PROGRAMFILES", "")) / "WhatsApp/WhatsApp.exe"),
        }[action_id]
        if action_id == "open_discord":
            for path in paths:
                if path.is_file():
                    args = [str(path), "--processStart", "Discord.exe"] if path.name.lower() == "update.exe" else [str(path)]
                    subprocess.Popen(args, shell=False); return True
            return False
        if action_id == "open_whatsapp" and hasattr(os, "startfile"):
            try:
                os.startfile("whatsapp://")
                return True
            except OSError:
                pass
        if _launch_from_paths(paths): return True
        return _open_fixed_url("https://web.whatsapp.com")
    if action_id == "open_steam":
        if hasattr(os, "startfile"):
            try: os.startfile("steam:"); return True
            except OSError: pass
        return _launch_from_paths((Path(os.getenv("PROGRAMFILES(X86)", "")) / "Steam/steam.exe", Path(os.getenv("PROGRAMFILES", "")) / "Steam/steam.exe"))
    if action_id.startswith("close_"):
        process_name = PROCESS_NAMES[action_id]
        if not _is_process_running(process_name): return False
        result = subprocess.run(["taskkill", "/IM", process_name, "/T", "/F"], shell=False, capture_output=True, text=True, timeout=10, check=False)
        return result.returncode == 0
    return False


def _focus_existing_app(action_id: str) -> bool:
    if os.name != "nt":
        return False
    process_name = PROCESS_NAMES.get(action_id)
    if not process_name:
        return False
    pids = _running_process_ids(process_name)
    if not pids:
        return False
    try:
        user32 = ctypes.windll.user32
        callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        focused = {"value": False}

        def callback(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value not in pids:
                return True
            user32.ShowWindow(hwnd, 9)
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            focused["value"] = user32.GetForegroundWindow() == hwnd
            return not focused["value"]

        user32.EnumWindows(callback_type(callback), 0)
        return focused["value"]
    except (AttributeError, OSError, TypeError):
        return False


def _running_process_ids(process_name: str) -> set[int]:
    if os.name != "nt":
        return set()
    try:
        result = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {process_name}", "/FO", "CSV", "/NH"], shell=False, capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return set()
    pids = set()
    for row in csv.reader(result.stdout.splitlines()):
        if len(row) > 1 and row[0].lower() == process_name.lower():
            try:
                pids.add(int(row[1]))
            except ValueError:
                continue
    return pids


def _is_process_running(process_name: str) -> bool:
    if os.name != "nt": return False
    try:
        result = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {process_name}", "/NH"], shell=False, capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0 and any(line.lower().startswith(process_name.lower()) for line in result.stdout.splitlines())


def _open_fixed_url(url: str) -> bool:
    if hasattr(os, "startfile"):
        try: os.startfile(url); return True
        except OSError: pass
    return bool(webbrowser.open(url))


def _spotify_uri_supported() -> bool:
    return os.name == "nt" and hasattr(os, "startfile")


def _open_spotify_search(query: str) -> tuple[bool, bool]:
    if _spotify_uri_supported():
        try:
            os.startfile(f"spotify:search:{quote(query, safe='')}")
            return True, True
        except OSError:
            pass
    return _open_fixed_url(_search_url("search_spotify", query)), False


def _open_path(path: Path) -> bool:
    if not path.is_dir() or not hasattr(os, "startfile"): return False
    os.startfile(str(path)); return True


def _launch_from_path_or_command(command: str, paths: tuple[Path, ...]) -> bool:
    executable = shutil.which(command)
    if executable:
        subprocess.Popen([executable], shell=False); return True
    return _launch_from_paths(paths)


def _launch_from_paths(paths: tuple[Path, ...]) -> bool:
    for path in paths:
        if path.is_file():
            subprocess.Popen([str(path)], shell=False); return True
    return False
