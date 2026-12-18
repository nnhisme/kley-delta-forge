from __future__ import annotations

import re
import unicodedata
from typing import Optional

from bs4 import BeautifulSoup, Tag
from markdownify import MarkdownConverter


REMOVE_TAGS = {
    "script",
    "style",
    "noscript",
    "nav",
    "header",
    "footer",
    "form",
}

REMOVE_CLASS_OR_ID_HINTS = (
    "advert",
    "cookie-banner",
    "cookie-consent",
    "promo-banner",
    "promotional-banner",
    "breadcrumb",
    "article-vote",
    "article-votes",
    "related-article",
    "related_articles",
    "social-share",
    "share-buttons",
    "feedback-widget",
    "support-widget",
    "contact-widget",
    "zd-footer",
    "navbar",
    "navigation",
)


class _OptiMarkdownConverter(MarkdownConverter):
    """Markdown converter configured to preserve fenced code blocks."""

    def convert_pre(self, el: Tag, text: str, parent_tags: set[str]) -> str:
        if not text.strip():
            return ""
        language = ""
        code = el.find("code")
        if isinstance(code, Tag):
            classes = code.get("class", [])
            for css_class in classes:
                match = re.search(r"(?:language|lang)-([\w+#.-]+)", str(css_class), re.I)
                if match:
                    language = match.group(1)
                    break
        text = text.strip("\n")
        return f"\n\n```{language}\n{text}\n```\n\n"


def slugify(value: str, max_length: int = 90) -> str:
    """Create a readable, filesystem-safe slug without an extra dependency."""
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_text.lower()).strip("-")
    slug = re.sub(r"-+", "-", slug)
    return (slug[:max_length].rstrip("-") or "article")


def _is_navigation_or_ad(element: Tag) -> bool:
    # A parent may already have been decomposed while iterating over a snapshot.
    if element.attrs is None:
        return False
    if element.name and element.name.lower() in REMOVE_TAGS:
        return True
    if str(element.get("role", "")).lower() == "navigation":
        return True

    candidates = [str(element.get("id", ""))]
    classes = element.get("class", [])
    if isinstance(classes, str):
        candidates.append(classes)
    else:
        candidates.extend(str(item) for item in classes)

    text = " ".join(candidates).lower()
    return any(hint in text for hint in REMOVE_CLASS_OR_ID_HINTS)


def html_to_markdown(html: str) -> str:
    """Convert article HTML to clean Markdown while keeping original link URLs."""
    if not html or not html.strip():
        return ""

    soup = BeautifulSoup(html, "html.parser")
    for element in list(soup.find_all(True)):
        if _is_navigation_or_ad(element):
            element.decompose()

    # Remove empty decorative elements left after navigation/ad removal.
    for element in list(soup.find_all(["div", "span"])):
        if not element.get_text(" ", strip=True) and not element.find(["img", "video"]):
            element.decompose()

    converter = _OptiMarkdownConverter(
        heading_style="ATX",
        bullets="-",
        strong_em_symbol="*",
        strip=["script", "style", "noscript", "nav", "header", "footer", "form"],
        newline_style="\n",
    )
    markdown = converter.convert(str(soup))
    markdown = markdown.replace("\r\n", "\n").replace("\r", "\n")
    markdown = re.sub(r"[ \t]+\n", "\n", markdown)
    markdown = re.sub(r"\n{3,}", "\n\n", markdown)
    return markdown.strip()


def build_article_markdown(article: dict) -> str:
    """Build the final Markdown document, including the required source URL line."""
    title = str(article.get("title") or "Untitled article").strip()
    article_url = str(article.get("html_url") or article.get("url") or "").strip()
    body = html_to_markdown(str(article.get("body") or ""))

    parts = [f"# {title}"]
    if article_url:
        parts.extend(["", f"Article URL: {article_url}"])
    if body:
        parts.extend(["", body])
    return "\n".join(parts).strip() + "\n"
