from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from optibot_ai.assistant import OptiBotAssistant  # noqa: E402
from optibot_ai.config import get_settings  # noqa: E402


def resolve_vector_store_id(settings, explicit_id: str | None) -> str:
    if explicit_id:
        return explicit_id
    if settings.vector_store_id:
        return settings.vector_store_id
    state_path = settings.state_dir / "vector_store.json"
    if state_path.exists():
        payload = json.loads(state_path.read_text(encoding="utf-8"))
        value = payload.get("vector_store_id")
        if value:
            return str(value)
    raise ValueError(
        "Vector Store ID not found. Set OPENAI_VECTOR_STORE_ID in .env or run upload_to_vector_store.py first."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Ask the OptiBot RAG assistant.")
    parser.add_argument("--question", "-q", help="Question to ask. If omitted, start interactive mode.")
    parser.add_argument("--vector-store-id", default=None)
    parser.add_argument("--log-level", choices=("DEBUG", "INFO", "WARNING", "ERROR"), default="WARNING")
    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level), format="%(asctime)s | %(levelname)s | %(message)s")

    try:
        settings = get_settings()
        vector_store_id = resolve_vector_store_id(settings, args.vector_store_id)
        from openai import OpenAI
        client = OpenAI(api_key=settings.api_key, timeout=settings.api_timeout_seconds)
        assistant = OptiBotAssistant(client, settings, vector_store_id)

        if args.question:
            print(assistant.ask(args.question))
            return 0

        print("OptiBot is ready. Type 'exit' or 'quit' to stop.")
        while True:
            try:
                question = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye.")
                break
            if question.lower() in {"exit", "quit"}:
                break
            if not question:
                continue
            try:
                print(f"\nOptiBot: {assistant.ask(question)}\n")
            except Exception as exc:
                print(f"Error: {exc}")
        return 0
    except Exception as exc:
        logging.getLogger("optibot.ask").exception("Assistant request failed: %s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
