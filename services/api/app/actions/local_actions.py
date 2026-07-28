import os
import re
import shutil
import subprocess
import webbrowser
from dataclasses import dataclass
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
        "abre youtube music",
        "abre yutub music",
        "abre musica de youtube",
        "abre youtube musica",
    ),
    "open_vscode": (
        "abre vscode",
        "abre visual studio code",
        "abre vs code",
        "abre visual estudio code",
        "abre mi ide",
        "abre mi editor",
        "quiero programar",
        "vamos a programar",
        "vamos a codear",
        "abre el editor de codigo",
    ),
    "open_spotify": (
        "abre spotify",
        "pon spotify",
        "abre musica en spotify",
        "quiero escuchar musica en spotify",
    ),
    "open_youtube": (
        "abre youtube",
        "abre yutub",
        "abre el youtube",
        "pon youtube",
    ),
    "open_chrome": (
        "abre chrome",
        "abre google chrome",
        "abre navegador",
        "abre el navegador",
    ),
    "open_airi_folder": (
        "abre el proyecto airi",
        "abre la carpeta de airi",
        "abre mi proyecto airi",
        "abre el repo de airi",
        "abre la carpeta del asistente",
    ),
}

NEGATION_MARKERS = (
    "no abras",
    "no abrir",
    "no quiero abrir",
    "evita abrir",
    "no ejecutes",
    "no ejecutar",
    "no abras nada",
    "no quiero que abras",
)
UNSAFE_MARKERS = (
    "borra",
    "borres",
    "elimina",
    "eliminar",
    "ejecuta este comando",
    "ejecutar este comando",
    "abre una url",
    "abre url",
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
    import unicodedata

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
        (len(alias), action_id)
        for action_id, aliases in ACTION_ALIASES.items()
        for alias in aliases
        if alias in normalized
    ]
    if not matches:
        return None
    longest_match = max(length for length, _ in matches)
    strongest = {action_id for length, action_id in matches if length == longest_match}
    if len(strongest) != 1:
        return None
    return ActionDecision(
        action_id=next(iter(strongest)),
        confidence=1.0,
        needs_confirmation=False,
        source="deterministic",
    )


def execute_action(decision: ActionDecision) -> ActionResult:
    action_id = decision.action_id
    label = ACTION_LABELS[action_id]
    try:
        executed = _execute_target(action_id)
    except OSError:
        executed = False
    except Exception:
        return ActionResult(
            action_id=action_id,
            reply=f"No pude abrir {label}. Ocurrió un error inesperado.",
            provider_used="local_action",
            avatar_state="error",
        )

    if executed:
        return ActionResult(
            action_id=action_id,
            reply=f"Listo, abrí {label}.",
            provider_used="local_action",
            avatar_state="success",
        )
    return ActionResult(
        action_id=action_id,
        reply=f"No pude abrir {label}. Revisa si está instalado.",
        provider_used="local_action",
        avatar_state="warning",
    )


def confirmation_result(decision: ActionDecision) -> ActionResult:
    label = ACTION_LABELS[decision.action_id]
    return ActionResult(
        action_id=decision.action_id,
        reply=f"¿Quieres que abra {label}?",
        provider_used="local_action_pending",
        avatar_state="warning",
    )


def _execute_target(action_id: str) -> bool:
    if action_id == "open_youtube":
        return _open_fixed_url("https://www.youtube.com")
    if action_id == "open_youtube_music":
        return _open_fixed_url("https://music.youtube.com")
    if action_id == "open_airi_folder":
        repo_root = Path(__file__).resolve().parents[4]
        return _open_path(repo_root) if repo_root.is_dir() else False
    if action_id == "open_vscode":
        return _launch_from_path_or_command(
            command="code",
            paths=(
                Path(os.getenv("LOCALAPPDATA", "")) / "Programs/Microsoft VS Code/Code.exe",
                Path(os.getenv("PROGRAMFILES", "")) / "Microsoft VS Code/Code.exe",
                Path(os.getenv("PROGRAMFILES(X86)", "")) / "Microsoft VS Code/Code.exe",
            ),
        )
    if action_id == "open_spotify":
        try:
            if hasattr(os, "startfile"):
                os.startfile("spotify:")
                return True
        except OSError:
            pass
        return _launch_from_paths(
            (
                Path(os.getenv("APPDATA", "")) / "Spotify/Spotify.exe",
                Path(os.getenv("PROGRAMFILES", "")) / "Spotify/Spotify.exe",
                Path(os.getenv("PROGRAMFILES(X86)", "")) / "Spotify/Spotify.exe",
            )
        )
    if action_id == "open_chrome":
        return _launch_from_path_or_command(
            command="chrome",
            paths=(
                Path(os.getenv("PROGRAMFILES", "")) / "Google/Chrome/Application/chrome.exe",
                Path(os.getenv("PROGRAMFILES(X86)", "")) / "Google/Chrome/Application/chrome.exe",
                Path(os.getenv("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
            ),
        ) or _open_fixed_url("https://www.google.com")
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