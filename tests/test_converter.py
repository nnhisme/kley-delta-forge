import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from optibot_scraper.converter import build_article_markdown, html_to_markdown, slugify


class MarkdownConversionTests(unittest.TestCase):
    def test_preserves_headings_links_and_code_blocks(self):
        html = """
        <div class='article-body'>
          <h2>Installation</h2>
          <p>Read the <a href='../guide/setup'>setup guide</a>.</p>
          <pre><code class='language-python'>print('hello')</code></pre>
        </div>
        """
        markdown = html_to_markdown(html)
        self.assertIn("## Installation", markdown)
        self.assertIn("[setup guide](../guide/setup)", markdown)
        self.assertIn("```python", markdown)
        self.assertIn("print('hello')", markdown)

    def test_removes_navigation_and_advertisements(self):
        html = """
        <nav><a href='/home'>Home</a></nav>
        <div class='advertisement'>Buy now</div>
        <h2>Actual content</h2>
        <p>Useful instructions.</p>
        """
        markdown = html_to_markdown(html)
        self.assertNotIn("Home", markdown)
        self.assertNotIn("Buy now", markdown)
        self.assertIn("## Actual content", markdown)
        self.assertIn("Useful instructions.", markdown)

    def test_adds_article_url_line(self):
        article = {
            "id": 123,
            "title": "Ajouter une vidéo YouTube",
            "html_url": "https://support.optisigns.com/hc/fr/articles/123",
            "body": "<p>Étapes de configuration.</p>",
        }
        markdown = build_article_markdown(article)
        self.assertIn("# Ajouter une vidéo YouTube", markdown)
        self.assertIn("Article URL: https://support.optisigns.com/hc/fr/articles/123", markdown)

    def test_slugify_handles_accents_and_symbols(self):
        self.assertEqual(slugify("Écrans & sécurité!"), "ecrans-securite")


if __name__ == "__main__":
    unittest.main()
