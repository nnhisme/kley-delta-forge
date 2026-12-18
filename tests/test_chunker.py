import tempfile
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from optibot_ai.chunker import chunk_markdown_file


class ChunkerTests(unittest.TestCase):
    def test_keeps_title_url_and_heading_in_chunks(self):
        content = "# YouTube Guide\n\nArticle URL: https://support.optisigns.com/hc/fr/articles/123\n\n## Setup\n\n" + ("This is a setup instruction with useful details. " * 80)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "youtube-guide-123.md"
            path.write_text(content, encoding="utf-8")
            chunks = chunk_markdown_file(path, max_tokens=160, overlap_tokens=20)

        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertIn("# YouTube Guide", chunk.text)
            self.assertIn("Article URL: https://support.optisigns.com/hc/fr/articles/123", chunk.text)
            self.assertIn("Section: Setup", chunk.text)
            self.assertLessEqual(chunk.token_count, 160)

    def test_ignores_empty_article_body(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "empty.md"
            path.write_text("# Empty\n\nArticle URL: https://example.com/article\n", encoding="utf-8")
            self.assertEqual(chunk_markdown_file(path), [])


if __name__ == "__main__":
    unittest.main()
