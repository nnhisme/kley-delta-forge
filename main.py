from __future__ import annotations

import logging
import os
import sys

from pathlib import Path
from time import perf_counter


PROJECT_ROOT = Path(__file__).resolve().parent

sys.path.insert(
    0,
    str(PROJECT_ROOT / "src"),
)


from openai import OpenAI  # noqa: E402

from optibot_ai.config import get_settings  # noqa: E402

from optibot_ai.daily_ingestion import (  # noqa: E402
    sync_articles,
)

from optibot_ai.vector_store import (  # noqa: E402
    get_or_create_vector_store,
)

from optibot_scraper.client import (  # noqa: E402
    ZendeskHelpCenterClient,
)

from optibot_scraper.exporter import (  # noqa: E402
    export_articles,
)


def configure_logging() -> None:

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),

        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),

        datefmt="%Y-%m-%d %H:%M:%S",

        stream=sys.stdout,

        force=True,
    )


def main() -> int:

    configure_logging()

    logger = logging.getLogger(
        "optibot.daily_job"
    )

    started = perf_counter()

    openai_client = None
    scraper = None

    try:

        # =========================================
        # 1. LOAD CONFIGURATION
        # =========================================

        settings = get_settings()

        help_center_url = os.getenv(
            "HELP_CENTER_URL",
            "https://support.optisigns.com/hc/fr",
        )

        locale = os.getenv(
            "ZENDESK_LOCALE",
            "fr",
        ).strip().lower()

        per_page = int(
            os.getenv("ZENDESK_PER_PAGE", "100")
        )

        minimum_articles = int(
            os.getenv("SCRAPE_MIN_ARTICLES", "30")
        )

        if minimum_articles < 30:
            raise ValueError(
                "SCRAPE_MIN_ARTICLES must be at least 30."
            )

        logger.info(
            "========== OPTIBOT DAILY JOB =========="
        )

        logger.info(
            "Help Center: %s",
            help_center_url,
        )

        logger.info(
            "Locale: %s",
            locale,
        )

        # =========================================
        # 2. INITIALIZE SCRAPER
        # =========================================

        scraper = ZendeskHelpCenterClient(
            help_center_url=help_center_url,
            locale=locale,
            per_page=per_page,
        )

        # None means crawl all published articles.

        scraped_articles = list(
            scraper.iter_articles(limit=None)
        )

        logger.info(
            "Articles fetched from Zendesk: %d",
            len(scraped_articles),
        )

        # =========================================
        # 3. EXPORT MARKDOWN
        # =========================================

        exported_count, manifest_rows = export_articles(
            articles=scraped_articles,

            output_dir=settings.articles_dir,

            locale=locale,
        )

        logger.info(
            "Usable Markdown articles discovered: %d",
            exported_count,
        )

        if exported_count < minimum_articles:

            raise RuntimeError(
                f"Only {exported_count} non-empty articles "
                f"were exported. Minimum required: "
                f"{minimum_articles}."
            )

        # =========================================
        # 4. INITIALIZE OPENAI CLIENT
        # =========================================

        openai_client = OpenAI(
            api_key=settings.api_key,

            timeout=settings.api_timeout_seconds,
        )

        # =========================================
        # 5. GET EXISTING VECTOR STORE
        # =========================================

        vector_store_id = get_or_create_vector_store(
            client=openai_client,
            settings=settings,
        )

        logger.info(
            "Using Vector Store: %s",
            vector_store_id,
        )

        # =========================================
        # 6. INCREMENTAL INGESTION
        # =========================================

        summary = sync_articles(
            client=openai_client,

            settings=settings,

            vector_store_id=vector_store_id,

            current_rows=manifest_rows,
        )

        # =========================================
        # 7. VALIDATE COUNTS
        # =========================================

        total = exported_count

        processed = (
            summary["added"]
            + summary["updated"]
            + summary["skipped"]
        )

        if total != processed:

            raise RuntimeError(
                "Article accounting mismatch: "
                f"discovered={total}, "
                f"processed={processed}."
            )

        # =========================================
        # 8. LOG SUMMARY
        # =========================================

        logger.info(
            "---------- DAILY JOB SUMMARY ----------"
        )

        logger.info(
            "Total articles discovered: %d",
            total,
        )

        logger.info(
            "Added:   %d",
            summary["added"],
        )

        logger.info(
            "Updated: %d",
            summary["updated"],
        )

        logger.info(
            "Skipped: %d",
            summary["skipped"],
        )

        logger.info(
            "Removed: %d",
            summary["removed"],
        )

        logger.info(
            "Total processed: %d",
            processed,
        )

        logger.info(
            "Vector Store ID: %s",
            vector_store_id,
        )

        logger.info(
            "Status: SUCCESS"
        )

        logger.info(
            "Duration: %.2f seconds",
            perf_counter() - started,
        )

        logger.info(
            "======================================="
        )

        return 0

    except Exception:

        logger.exception(
            "OptiBot Daily Job failed."
        )

        logger.error(
            "Status: FAILED"
        )

        return 1

    finally:

        if scraper is not None:
            scraper.session.close()

        if openai_client is not None:
            openai_client.close()


if __name__ == "__main__":

    raise SystemExit(main())