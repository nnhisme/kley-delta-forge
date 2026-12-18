from __future__ import annotations

import logging
import re
from typing import Any

from .config import Settings
from .prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class OptiBotAssistant:
    """Responses API client wrapper using hosted File Search over a Vector Store."""

    def __init__(self, client: Any, settings: Settings, vector_store_id: str) -> None:
        self.client = client
        self.settings = settings
        self.vector_store_id = vector_store_id

    def ask(self, question: str) -> str:
        question = question.strip()
        if not question:
            raise ValueError("Question cannot be empty.")

        response = self.client.responses.create(
            model=self.settings.model,
            instructions=SYSTEM_PROMPT,
            input=question,
            tools=[
                {
                    "type": "file_search",
                    "vector_store_ids": [self.vector_store_id],
                    "max_num_results": self.settings.file_search_max_results,
                }
            ],
            tool_choice="required",
            include=["file_search_call.results"],
        )
        answer = getattr(response, "output_text", "") or self._extract_output_text(response)
        answer = answer.strip()
        if not answer:
            raise RuntimeError("OpenAI returned an empty answer. Inspect the API response/logs.")

        # If the API explicitly returns an empty File Search result set, do not allow
        # the model to fill the gap from its general knowledge.
        has_explicit_empty_results = False
        for item in getattr(response, "output", []) or []:
            if getattr(item, "type", None) == "file_search_call":
                results = getattr(item, "results", None)
                if results is not None and len(results) == 0:
                    has_explicit_empty_results = True
                    break
        if has_explicit_empty_results:
            return (
                "I could not find this information in the uploaded OptiSigns support articles. "
                "Please consult the OptiSigns Support Center for further assistance."
            )

        # Preserve the assistant's exact prompt behavior, but cap explicit Article URL
        # lines at three as a final output guard. If the model omitted them, append up
        # to three URLs found in File Search results.
        answer = self._limit_article_url_lines(answer)
        if not self._has_article_url(answer):
            citations = self._extract_article_urls(response)
            if citations:
                answer += "\n\nSources:\n" + "\n".join(
                    f"Article URL: {url}" for url in citations[:3]
                )
        return answer

    @staticmethod
    def _extract_output_text(response: Any) -> str:
        pieces: list[str] = []
        for item in getattr(response, "output", []) or []:
            if getattr(item, "type", None) != "message":
                continue
            for content in getattr(item, "content", []) or []:
                if getattr(content, "type", None) == "output_text":
                    pieces.append(getattr(content, "text", ""))
        return "\n".join(piece for piece in pieces if piece)

    @staticmethod
    def _has_article_url(answer: str) -> bool:
        return bool(re.search(r"^\s*Article URL:\s*https?://", answer, re.IGNORECASE | re.MULTILINE))

    @staticmethod
    def _limit_article_url_lines(answer: str) -> str:
        count = 0
        output: list[str] = []
        for line in answer.splitlines():
            if re.match(r"^\s*Article URL:\s*https?://", line, re.IGNORECASE):
                count += 1
                if count > 3:
                    continue
            output.append(line)
        return "\n".join(output).strip()

    @staticmethod
    def _extract_article_urls(response: Any) -> list[str]:
        found: list[str] = []
        for item in getattr(response, "output", []) or []:
            if getattr(item, "type", None) != "file_search_call":
                continue
            for result in getattr(item, "results", []) or []:
                for content in getattr(result, "content", []) or []:
                    text = getattr(content, "text", "")
                    match = re.search(
                        r"Article URL:\s*(https?://\S+)", text, re.IGNORECASE
                    )
                    if match:
                        url = match.group(1).rstrip(".,);]")
                        if url not in found:
                            found.append(url)
        return found
