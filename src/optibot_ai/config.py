from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    api_key: str
    model: str
    articles_dir: Path
    vector_store_name: str
    vector_store_id: str | None
    state_dir: Path
    max_chunk_tokens: int
    chunk_overlap_tokens: int
    file_search_max_results: int
    api_timeout_seconds: float


def get_settings() -> Settings:
    """Load application settings from environment variables / .env."""
    api_key = (
    os.getenv("OPENAI_API_KEY", "").strip()
    or os.getenv("API_KEY", "").strip()
    )
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is missing. Copy .env.sample to .env and add your API key."
        )

    articles_dir = Path(os.getenv("ARTICLES_DIR", "data/articles"))
    if not articles_dir.is_absolute():
        articles_dir = PROJECT_ROOT / articles_dir

    state_dir = Path(os.getenv("OPTIBOT_STATE_DIR", ".state"))
    if not state_dir.is_absolute():
        state_dir = PROJECT_ROOT / state_dir

    max_chunk_tokens = int(os.getenv("CHUNK_MAX_TOKENS", "600"))
    overlap_tokens = int(os.getenv("CHUNK_OVERLAP_TOKENS", "80"))
    if max_chunk_tokens < 100 or max_chunk_tokens > 700:
        raise ValueError("CHUNK_MAX_TOKENS must be between 100 and 700.")
    if overlap_tokens < 0 or overlap_tokens >= max_chunk_tokens // 2:
        raise ValueError("CHUNK_OVERLAP_TOKENS must be >= 0 and less than half CHUNK_MAX_TOKENS.")

    return Settings(
        api_key=api_key,
        model=os.getenv("OPENAI_MODEL", "gpt-6.2-sol").strip(),
        articles_dir=articles_dir,
        vector_store_name=os.getenv("OPENAI_VECTOR_STORE_NAME", "OptiBot Knowledge Base").strip(),
        vector_store_id=os.getenv("OPENAI_VECTOR_STORE_ID", "").strip() or None,
        state_dir=state_dir,
        max_chunk_tokens=max_chunk_tokens,
        chunk_overlap_tokens=overlap_tokens,
        file_search_max_results=int(os.getenv("FILE_SEARCH_MAX_RESULTS", "5")),
        api_timeout_seconds=float(os.getenv("OPENAI_TIMEOUT_SECONDS", "120")),
    )
