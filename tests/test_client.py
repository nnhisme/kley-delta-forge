import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from optibot_scraper.client import ZendeskAPIError, ZendeskHelpCenterClient


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload
        self.status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class ZendeskClientTests(unittest.TestCase):
    def test_follows_next_page_and_respects_limit(self):
        client = ZendeskHelpCenterClient("https://support.optisigns.com/hc/fr", locale="fr")
        responses = [
            _FakeResponse(
                {
                    "articles": [
                        {"id": 1, "locale": "fr", "title": "Un"},
                        {"id": 2, "locale": "fr", "title": "Deux"},
                    ],
                    "next_page": "https://support.optisigns.com/api/v2/help_center/fr/articles.json?page=2",
                }
            ),
            _FakeResponse(
                {
                    "articles": [
                        {"id": 3, "locale": "fr", "title": "Trois"},
                        {"id": 4, "locale": "fr", "title": "Quatre"},
                    ],
                    "next_page": None,
                }
            ),
        ]
        requested_urls = []

        def fake_get(url, timeout):
            requested_urls.append(url)
            return responses.pop(0)

        client.session.get = fake_get
        articles = list(client.iter_articles(limit=3))

        self.assertEqual([article["id"] for article in articles], [1, 2, 3])
        self.assertEqual(len(requested_urls), 2)

    def test_rejects_external_pagination_url(self):
        client = ZendeskHelpCenterClient("https://support.optisigns.com/hc/fr")
        with self.assertRaises(ZendeskAPIError):
            client._validate_next_url("https://example.com/articles?page=2")


if __name__ == "__main__":
    unittest.main()
