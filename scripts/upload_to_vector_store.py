from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from optibot_ai.config import get_settings  # noqa: E402
from optibot_ai.vector_store import upload_articles  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Upload Stage-1 Markdown articles to an OpenAI Vector Store via API."
    )
    parser.add_argument("--articles-dir", type=Path, default=None)
    parser.add_argument("--vector-store-id", default=None)
    parser.add_argument(
        "--new-vector-store",
        action="store_true",
        help="Create a fresh Vector Store instead of reusing the configured/saved ID.",
    )
    parser.add_argument("--min-articles", type=int, default=30)
    parser.add_argument("--log-level", choices=("DEBUG", "INFO", "WARNING", "ERROR"), default="INFO")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger = logging.getLogger("optibot.upload")

    try:
        settings = get_settings()
        if args.articles_dir:
            articles_dir = args.articles_dir
            if not articles_dir.is_absolute():
                articles_dir = PROJECT_ROOT / articles_dir
            from dataclasses import replace
            settings = replace(settings, articles_dir=articles_dir)

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("OpenAI SDK is missing. Run: pip install -r requirements.txt") from exc

        client = OpenAI(api_key=settings.api_key, timeout=settings.api_timeout_seconds)
        upload_articles(
            client=client,
            settings=settings,
            vector_store_id=args.vector_store_id,
            new_vector_store=args.new_vector_store,
            min_articles=args.min_articles,
        )
        logger.info("Stage 2 document ingestion completed successfully.")
        return 0
    except Exception as exc:
        logger.exception("Stage 2 upload failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
