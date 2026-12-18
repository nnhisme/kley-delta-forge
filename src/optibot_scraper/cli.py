from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .client import ZendeskAPIError, ZendeskHelpCenterClient
from .exporter import export_articles


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Scrape OptiSigns Help Center articles and export clean Markdown."
    )
    parser.add_argument(
        "--help-center-url",
        default="https://support.optisigns.com/hc/fr",
        help="Help Center URL (default: https://support.optisigns.com/hc/fr)",
    )
    parser.add_argument(
        "--locale", default="fr", help="Zendesk locale code (default: fr)."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/articles"),
        help="Directory for Markdown files (default: data/articles).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=30,
        help="Minimum target / maximum number of articles to export (default: 30).",
    )
    parser.add_argument(
        "--per-page",
        type=int,
        default=100,
        help="Zendesk API page size, up to 100 (default: 100).",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger = logging.getLogger("optibot_scraper")

    if args.limit < 30:
        logger.warning(
            "The assignment requires at least 30 articles; current --limit is %s.",
            args.limit,
        )

    try:
        client = ZendeskHelpCenterClient(
            help_center_url=args.help_center_url,
            locale=args.locale,
            per_page=args.per_page,
        )
        articles = list(client.iter_articles(limit=args.limit))
        exported, manifest_rows = export_articles(
            articles=articles,
            output_dir=args.output_dir,
            locale=args.locale,
        )
    except (ZendeskAPIError, ValueError) as exc:
        logger.error("Stage 1 failed: %s", exc)
        return 1

    logger.info("Articles fetched: %d", len(articles))
    logger.info("Markdown files exported: %d", exported)
    logger.info("Output directory: %s", args.output_dir.resolve())
    logger.info("Manifest: %s", (args.output_dir / "manifest.json").resolve())

    if exported < 30:
        logger.error(
            "Only %d articles were exported for locale '%s'; the assignment requires at least 30. "
            "Check whether this locale has 30 published articles, or rerun with another locale "
            "such as --locale en-us if permitted.",
            exported,
            args.locale,
        )
        return 2

    logger.info("Stage 1 completed successfully.")
    return 0
