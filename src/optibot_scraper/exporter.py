from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .converter import build_article_markdown, html_to_markdown, slugify


def export_articles(
    articles: list[dict[str, Any]],
    output_dir: Path,
    locale: str,
) -> tuple[int, list[dict[str, Any]]]:
    """Write article Markdown files and a manifest; returns count and manifest rows."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_rows: list[dict[str, Any]] = []
    exported = 0

    for article in articles:
        article_id = str(article.get("id", "")).strip()
        title = str(article.get("title") or "Untitled article").strip()
        markdown = build_article_markdown(article)
        # Do not count empty/boilerplate-only responses as usable knowledge articles.
        clean_body = html_to_markdown(str(article.get("body") or ""))
        if not article_id or not clean_body:
            continue

        filename = f"{slugify(title)}-{article_id}.md"
        file_path = output_dir / filename
        file_path.write_text(markdown, encoding="utf-8")
        content_hash = hashlib.sha256(markdown.encode("utf-8")).hexdigest()

        manifest_rows.append(
            {
                "id": article_id,
                "locale": locale,
                "title": title,
                "url": article.get("html_url") or article.get("url"),
                "updated_at": article.get("edited_at") or article.get("updated_at"),
                "filename": filename,
                "sha256": content_hash,
            }
        )
        exported += 1

    manifest = {
        "source": "OptiSigns Help Center",
        "locale": locale,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "article_count": exported,
        "articles": manifest_rows,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return exported, manifest_rows
