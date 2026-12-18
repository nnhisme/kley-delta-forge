import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from optibot_ai.vector_store import upload_articles


class FakeFiles:
    def __init__(self):
        self.created = []

    def create(self, **kwargs):
        self.created.append(kwargs)
        return SimpleNamespace(id=f"file_{len(self.created)}")


class FakeFileBatches:
    def __init__(self):
        self.created_files = []
        self.batch_id = "batch_test"

    def create(self, **kwargs):
        self.created_files = kwargs["files"]
        return SimpleNamespace(id=self.batch_id, status="in_progress")

    def retrieve(self, vector_store_id, batch_id):
        return SimpleNamespace(
            id=batch_id,
            status="completed",
            file_counts=SimpleNamespace(
                completed=len(self.created_files),
                failed=0,
                cancelled=0,
                total=len(self.created_files),
            ),
        )


class FakeVectorStores:
    def __init__(self):
        self.file_batches = FakeFileBatches()
        self.created = False

    def create(self, **kwargs):
        self.created = True
        return SimpleNamespace(id="vs_test")

    def retrieve(self, vector_store_id):
        return SimpleNamespace(id=vector_store_id, file_counts=SimpleNamespace(total=0))


class FakeClient:
    def __init__(self):
        self.files = FakeFiles()
        self.vector_stores = FakeVectorStores()


class VectorStoreUploadTests(unittest.TestCase):
    def test_uploads_30_articles_as_chunk_files_and_waits_for_indexing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            articles_dir = root / "articles"
            articles_dir.mkdir()
            for index in range(30):
                (articles_dir / f"article-{index}.md").write_text(
                    f"# Article {index}\n\nArticle URL: https://example.com/{index}\n\n## Guide\n\n"
                    "Follow these steps to configure the display.\n",
                    encoding="utf-8",
                )

            settings = SimpleNamespace(
                articles_dir=articles_dir,
                max_chunk_tokens=600,
                chunk_overlap_tokens=80,
                state_dir=root / ".state",
                vector_store_id=None,
                vector_store_name="OptiBot Test",
            )
            client = FakeClient()
            summary = upload_articles(client, settings, min_articles=30)

        self.assertEqual(summary["source_articles"], 30)
        self.assertEqual(summary["chunks_generated"], 30)
        self.assertEqual(summary["chunks_indexed"], 30)
        self.assertEqual(summary["batch_status"], "completed")
        self.assertEqual(len(client.files.created), 30)
        self.assertEqual(len(client.vector_stores.file_batches.created_files), 30)


if __name__ == "__main__":
    unittest.main()
