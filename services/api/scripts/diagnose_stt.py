"""Standalone diagnostic for the faster-whisper native runtime.

Run this in a separate process from FastAPI. A native crash here must not bring
down the API. The script prints configuration and error metadata only.
"""

from __future__ import annotations

import argparse
import faulthandler
import importlib.metadata
import os
import platform
import sys
import time
from pathlib import Path


def _version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


def main() -> int:
    faulthandler.enable()
    parser = argparse.ArgumentParser(description="Diagnose faster-whisper in an isolated process")
    parser.add_argument("--model", default=os.getenv("AIRI_STT_MODEL", "small"))
    parser.add_argument("--device", default=os.getenv("AIRI_STT_DEVICE", "auto"))
    parser.add_argument("--compute-type", default=os.getenv("AIRI_STT_COMPUTE_TYPE", "auto"))
    parser.add_argument("--audio", help="Optional controlled local audio path to transcribe")
    args = parser.parse_args()
    compute_type = "default" if args.compute_type == "auto" else args.compute_type
    print(f"Python: {sys.version.split()[0]}")
    print(f"Platform: {platform.platform()}")
    print(f"faster-whisper: {_version('faster-whisper')}")
    print(f"ctranslate2: {_version('ctranslate2')}")
    print(f"Model: {args.model}")
    print(f"Device: {args.device}")
    print(f"Compute type: {compute_type}")
    print("Loading WhisperModel...")
    try:
        from faster_whisper import WhisperModel

        model = WhisperModel(args.model, device=args.device, compute_type=compute_type)
    except Exception as error:
        print(f"WhisperModel load failed: {type(error).__name__}: {str(error)[:240]}")
        return 1
    print("WhisperModel loaded successfully.")
    if not args.audio:
        return 0
    audio_path = Path(args.audio)
    if not audio_path.is_file():
        print("Audio diagnostic failed: file not found.")
        return 1
    started_at = time.perf_counter()
    try:
        segments, info = model.transcribe(str(audio_path), language=os.getenv("AIRI_STT_LANGUAGE", "es"), condition_on_previous_text=False)
        text = " ".join(getattr(segment, "text", "").strip() for segment in segments).strip()
        print(f"Transcription completed duration_ms={round((time.perf_counter() - started_at) * 1000)} language={getattr(info, 'language', 'unknown')} output_chars={len(text)}")
        return 0 if text else 2
    except Exception as error:
        print(f"Audio transcription failed: {type(error).__name__}: {str(error)[:240]}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
