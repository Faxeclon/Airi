"""Inspect Ollama semantic routing without executing any local action."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from services.api.app.services.semantic_action_router import SemanticRouterError, SemanticActionRouter
from services.api.app.services.semantic_action_router import is_compound_action_request
from services.api.app.actions.local_actions import is_explanatory_request, is_media_negation, normalize_action_command


async def _classify(text: str) -> dict[str, object]:
    normalized = normalize_action_command(text)
    if is_compound_action_request(normalized):
        return {"route": "plan", "intent": None, "target": None, "parameters": {}, "confidence": 1.0, "requires_confirmation": False, "reason": "compound_request"}
    if is_media_negation(normalized) or is_explanatory_request(normalized):
        return {"route": "chat", "intent": None, "target": None, "parameters": {}, "confidence": 1.0, "requires_confirmation": False, "reason": "safety_gate"}
    router = SemanticActionRouter()
    try:
        result = await router.classify(text)
        return result.model_dump()
    except SemanticRouterError as error:
        return {"status": "error", "error_code": error.code, "message": error.user_message}


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnose Airi semantic routing without executing actions")
    parser.add_argument("text", nargs="+", help="Text to classify")
    args = parser.parse_args()
    load_dotenv(REPO_ROOT / ".env")
    result = asyncio.run(_classify(" ".join(args.text)))
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if result.get("status", "ok") == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
