import os
import re
import shutil
import subprocess
import unicodedata
import webbrowser
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

ALLOWED_ACTIONS = {
    "open_vscode",
    "open_spotify",
    "open_youtube",
    "open_youtube_music",
    "open_chrome",
    "open_airi_folder",
}

ACTION_LABELS = {
    "open_vscode": "Visual Studio Code",
    "open_spotify": "Spotify",
    "open_youtube": "YouTube",
    "open_youtube_music": "YouTube Music",
    "open_chrome": "Google Chrome",
    "open_airi_folder": "la carpeta de Airi",
}

ACTION_ALIASES = {
    "open_youtube_music": (
        "abre youtube music", "abre yutub music", "abre musica de youtube",
        "abre youtube musica", "pon youtube music",
    ),
    "open_vscode": (
        "abre vscode", "abre visual studio code", "abre vs code",
        "abre visual estudio code", "abre visual estudio", "abre mi ide",
        "abre mi editor", "abre el editor", "abre el ide", "quiero programar",
        "vamos a programar", "vamos a codear", "vamos a codiar",
        "abre el aire de programacion", "abre el editor de codigo",
    ),
    "open_spotify": (
        "abre spotify", "abre espotifai", "abre spoti", "pon spotify",
        "abre musica en spotify", "quiero escuchar musica en spotify",
        "pon musica", "abre musica", "quiero escuchar musica", "abre la musica",
    ),
    "open_youtube": (
        "abre youtube", "abre yutub", "abre yu tub", "abre videos",
        "abre el youtube", "pon youtube",
    ),
    "open_chrome": (
        "abre chrome", "abre google chrome", "abre crom", "abre google",
        "abre navegador", "abre el navegador", "abre internet",
    ),
    "open_airi_folder": (
        "abre el proyecto airi", "abre la carpeta de airi", "abre mi proyecto airi",
        "abre el repo de airi", "abre la carpeta del asistente",
        "abre el proyecto del asistente",
    ),
}

AMBIGUOUS_ALIASES = {
    "abre visual estudio", "abre mi editor", "abre el editor", "abre el ide",
    "vamos a codiar", "abre el aire de programacion", "abre espotifai", "abre spoti",
    "pon musica", "abre musica", "quiero escuchar musica", "abre la musica",
    "abre yu tub", "abre videos", "abre crom", "abre google", "abre internet",
    "abre el proyecto del asistente",
}

FUZZY_ALIASES = {
    "abre visul studio", "abre visual estudio", "abre mi editor raro", "vamos a codiar",
    "abre espotifai", "abre spoti", "pon musica", "abre musica", "quiero escuchar musica",
    "abre la musica", "abre yu tub", "abre videos", "abre crom", "abre google", "abre internet",
    "abre el proyecto del asistente", "abre la carpeta del asistente",
}

NEGATION_MARKERS = (
    "no abras", "no abrir", "no quiero abrir", "evita abrir", "no ejecutes",
    "no ejecutar", "no abras nada", "no quiero que abras",
)
UNSAFE_MARKERS = (
    "borra", "borres", "elimina", "eliminar", "ejecuta este comando",
    "ejecutar este comando", "abre una url", "abre url",
)


@dataclass(frozen=True)
class ActionDecision:
    action_id: str
    confidence: float
    needs_confirmation: bool
    source: str


@dataclass(frozen=True)
class ActionResult:
    action_id: str
    reply: str
    provider_used: str
    avatar_state: str


def normalize_text(text: str) -> str:
    without_accents = "".join(
        character
        for character in unicodedata.normalize("NFD", text.lower())
        if unicodedata.category(character) != "Mn"
    )
    cleaned = re.sub(r"[^a-z0-9\s]", " ", without_accents)
    return re.sub(r"\s+", " ", cleaned).strip()


def is_blocked_request(text: str) -> bool:
    raw = text.lower()
    normalized = normalize_text(text)
    if any(marker in normalized for marker in NEGATION_MARKERS + UNSAFE_MARKERS):
        return True
    if re.search(r"(?:[a-z]:\\|\\\\|https?://|file:)", raw):
        return True
    return "url" in normalized or "ruta arbitraria" in normalized


def match_deterministic(text: str) -> ActionDecision | None:
    if is_blocked_request(text):
        return None
    normalized = normalize_text(text)
    matches = [
        (len(alias), action_id, alias)
        for action_id, aliases in ACTION_ALIASES.items()
        for alias in aliases
        if alias in normalized
    ]
    if matches:
        longest = max(length for length, _, _ in matches)
        strongest = [(action_id, alias) for length, action_id, alias in matches if length == longest]
        action_ids = {action_id for action_id, _ in strongest}
        if len(action_ids) == 1:
            action_id, alias = strongest[0]
            ambiguous = alias in AMBIGUOUS_ALIASES
            return ActionDecision(action_id, 0.60 if ambiguous else 1.0, ambiguous, "deterministic")

    fuzzy_matches = []
    for action_id, aliases in ACTION_ALIASES.items():
        for alias in aliases:
            if alias not in FUZZY_ALIASES:
                continue
            fuzzy_matches.append((SequenceMatcher(None, normalized, alias).ratio(), action_id))
    fuzzy_matches.sort(reverse=True)
    if not fuzzy_matches or fuzzy_matches[0][0] < 0.72:
        return None
    best_score, best_action = fuzzy_matches[0]
    if len(fuzzy_matches) > 1 and best_score - fuzzy_matches[1][0] < 0.06:
        return None
    return ActionDecision(best_action, min(best_score, 0.79), True, "fuzzy")


def execute_action(decision: ActionDecision) -> ActionResult:
    action_id = decision.action_id
    label = ACTION_LABELS[action_id]
    try:
        executed = _execute_target(action_id)
    except OSError:
        executed = False
    except Exception:
        return ActionResult(action_id, f"No pude abrir {label}. Ocurrio un error inesperado.", "local_action", "error")
    if executed:
        return ActionResult(action_id, f"Listo, abri {label}.", "local_action", "success")
    return ActionResult(action_id, f"No pude abrir {label}. Revisa si esta instalado.", "local_action", "warning")


def confirmation_result(decision: ActionDecision) -> ActionResult:
    label = ACTION_LABELS[decision.action_id]
    return ActionResult(decision.action_id, f"Quieres que abra {label}?", "local_action_pending", "warning")


def _execute_target(action_id: str) -> bool:
    if action_id == "open_youtube":
        return _open_fixed_url("https://www.youtube.com")
    if action_id == "open_youtube_music":
        return _open_fixed_url("https://music.youtube.com")
    if action_id == "open_airi_folder":
        repo_root = Path(__file__).resolve().parents[4]
        return _open_path(repo_root) if repo_root.is_dir() else False
    if action_id == "open_vscode":
        return _launch_from_path_or_command("code", (
            Path(os.getenv("LOCALAPPDATA", "")) / "Programs/Microsoft VS Code/Code.exe",
            Path(os.getenv("PROGRAMFILES", "")) / "Microsoft VS Code/Code.exe",
            Path(os.getenv("PROGRAMFILES(X86)", "")) / "Microsoft VS Code/Code.exe",
        ))
    if action_id == "open_spotify":
        try:
            if hasattr(os, "startfile"):
                os.startfile("spotify:")
                return True
        except OSError:
            pass
        return _launch_from_paths((
            Path(os.getenv("APPDATA", "")) / "Spotify/Spotify.exe",
            Path(os.getenv("PROGRAMFILES", "")) / "Spotify/Spotify.exe",
            Path(os.getenv("PROGRAMFILES(X86)", "")) / "Spotify/Spotify.exe",
        ))
    if action_id == "open_chrome":
        return _launch_from_path_or_command("chrome", (
            Path(os.getenv("PROGRAMFILES", "")) / "Google/Chrome/Application/chrome.exe",
            Path(os.getenv("PROGRAMFILES(X86)", "")) / "Google/Chrome/Application/chrome.exe",
            Path(os.getenv("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
        )) or _open_fixed_url("https://www.google.com")
    return False


def _open_fixed_url(url: str) -> bool:
    if hasattr(os, "startfile"):
        try:
            os.startfile(url)
            return True
        except OSError:
            pass
    return bool(webbrowser.open(url))


def _open_path(path: Path) -> bool:
    if not path.is_dir() or not hasattr(os, "startfile"):
        return False
    os.startfile(str(path))
    return True


def _launch_from_path_or_command(command: str, paths: tuple[Path, ...]) -> bool:
    executable = shutil.which(command)
    if executable:
        subprocess.Popen([executable], shell=False)
        return True
    return _launch_from_paths(paths)


def _launch_from_paths(paths: tuple[Path, ...]) -> bool:
    for path in paths:
        if path.is_file():
            subprocess.Popen([str(path)], shell=False)
            return True
    return False
