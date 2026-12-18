import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from types import SimpleNamespace

from optibot_ai.assistant import OptiBotAssistant
from optibot_ai.prompts import SYSTEM_PROMPT


class FakeResponseClient:
    def __init__(self, response):
        self.response = response
        self.responses = self
        self.last_kwargs = None

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        return self.response


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.settings = SimpleNamespace(
            model="gpt-6.2-sol",
            file_search_max_results=5,
        )

    def test_sends_exact_system_prompt_and_file_search(self):
        fake_response = SimpleNamespace(output_text="Use the Screens menu.\n\nArticle URL: https://example.com/article")
        client = FakeResponseClient(fake_response)
        assistant = OptiBotAssistant(client, self.settings, "vs_test")

        answer = assistant.ask("How do I add a YouTube video?")

        self.assertIn("Article URL: https://example.com/article", answer)
        self.assertEqual(client.last_kwargs["instructions"], SYSTEM_PROMPT)
        self.assertEqual(client.last_kwargs["tools"][0]["vector_store_ids"], ["vs_test"])
        self.assertEqual(client.last_kwargs["tools"][0]["type"], "file_search")

    def test_limits_article_url_lines_to_three(self):
        answer = "\n".join(f"Article URL: https://example.com/{index}" for index in range(5))
        fake_response = SimpleNamespace(output_text=answer)
        assistant = OptiBotAssistant(FakeResponseClient(fake_response), self.settings, "vs_test")

        result = assistant.ask("question")
        self.assertEqual(result.count("Article URL:"), 3)


    def test_refuses_to_answer_when_file_search_returns_no_results(self):
        search_call = SimpleNamespace(type="file_search_call", results=[])
        fake_response = SimpleNamespace(output_text="A guessed answer", output=[search_call])
        assistant = OptiBotAssistant(FakeResponseClient(fake_response), self.settings, "vs_test")

        result = assistant.ask("Question outside the knowledge base")
        self.assertIn("could not find this information", result.lower())
        self.assertNotIn("A guessed answer", result)

    def test_rejects_empty_question(self):
        assistant = OptiBotAssistant(FakeResponseClient(SimpleNamespace(output_text="ok")), self.settings, "vs_test")
        with self.assertRaises(ValueError):
            assistant.ask("  ")


if __name__ == "__main__":
    unittest.main()
