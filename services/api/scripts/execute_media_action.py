"""Safe diagnostic CLI that reuses the real GSMTC executor."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from services.api.app.actions.windows_media_sessions import TRANSPORT_ACTIONS, execute_media_session_action

TARGETS = {"spotify", "youtube_music", "active_media"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute one whitelisted media action through GSMTC")
    parser.add_argument("--action", required=True, choices=sorted(TRANSPORT_ACTIONS))
    parser.add_argument("--target", required=True, choices=sorted(TARGETS))
    args = parser.parse_args()
    load_dotenv(REPO_ROOT / ".env")
    result = asyncio.run(execute_media_session_action(args.action, None if args.target == "active_media" else args.target))
    print(json.dumps(result.model_dump(), ensure_ascii=False, separators=(",", ":")))
    return 0 if result.status == "confirmed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
