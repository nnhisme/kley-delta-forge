from __future__ import annotations

import os
from typing import Any, Iterator
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


load_dotenv()


class ZendeskAPIError(RuntimeError):
    """Raised when the Zendesk Help Center API returns an unusable response."""


def get_origin(help_center_url: str) -> str:
    """Return the scheme + host from a Help Center URL or a bare site URL."""
    parsed = urlparse(help_center_url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(
            "Invalid Help Center URL. Expected something like "
            "https://support.optisigns.com/hc/fr"
        )
    return f"{parsed.scheme}://{parsed.netloc}"


class ZendeskHelpCenterClient:
    """Small anonymous/public Zendesk Help Center API client with pagination."""

    def __init__(
        self,
        help_center_url: str,
        locale: str = "fr",
        timeout: int = 30,
        per_page: int = 100,
    ) -> None:
        self.origin = get_origin(help_center_url)
        self.locale = locale.strip().lower()
        self.timeout = timeout
        self.per_page = min(max(per_page, 1), 100)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "User-Agent": "OptiBotTakeHomeScraper/1.0 (+https://support.optisigns.com)",
            }
        )

        retry = Retry(
            total=4,
            connect=4,
            read=4,
            backoff_factor=0.8,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            respect_retry_after_header=True,
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

        # Optional authentication for Zendesk instances that require it.
        # Public Help Centers usually allow anonymous reads.
        email = os.getenv("ZENDESK_EMAIL")
        api_token = os.getenv("ZENDESK_API_TOKEN")
        if email and api_token:
            self.session.auth = (f"{email}/token", api_token)

    
    def iter_articles(
        self,
        limit: int | None = 30,
    ) -> Iterator[dict[str, Any]]:
        """Yield published articles for the selected locale.

        Set limit=None to fetch all published articles.
        """
        if limit is not None and limit < 1:
            raise ValueError("limit must be greater than zero")

        next_url = (
            f"{self.origin}/api/v2/help_center/{self.locale}/articles.json"
            f"?per_page={self.per_page}&sort_by=updated_at&sort_order=desc"
        )

        seen_ids: set[int] = set()
        yielded = 0

        while next_url and (limit is None or yielded < limit):
            self._validate_next_url(next_url)

            try:
                response = self.session.get(
                    next_url,
                    timeout=self.timeout,
                )
                response.raise_for_status()

            except requests.RequestException as exc:
                raise ZendeskAPIError(
                    f"Could not fetch Zendesk articles: {exc}"
                ) from exc

            try:
                payload = response.json()

            except ValueError as exc:
                raise ZendeskAPIError(
                    f"Zendesk API did not return JSON "
                    f"(HTTP {response.status_code})."
                ) from exc

            articles = payload.get("articles", [])

            if not isinstance(articles, list):
                raise ZendeskAPIError(
                    "Unexpected API response: 'articles' is not a list."
                )

            for article in articles:
                if not isinstance(article, dict):
                    continue

                article_id = article.get("id")

                if not article_id:
                    continue

                try:
                    normalized_id = int(article_id)

                except (TypeError, ValueError):
                    continue

                if normalized_id in seen_ids:
                    continue

                article_locale = str(
                    article.get("locale") or self.locale
                ).lower()

                if article_locale != self.locale:
                    continue

                if article.get("draft") is True:
                    continue

                seen_ids.add(normalized_id)

                yield article
                yielded += 1

                if limit is not None and yielded >= limit:
                    break

            next_url = payload.get("next_page")

            if not next_url:
                next_url = (payload.get("links") or {}).get("next")


    def _validate_next_url(self, url: str) -> None:
        """Do not follow pagination URLs that unexpectedly leave the Help Center host."""
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or parsed.netloc != urlparse(self.origin).netloc:
            raise ZendeskAPIError(f"Refusing unexpected pagination URL: {url}")
