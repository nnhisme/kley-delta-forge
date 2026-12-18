from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

from .chunker import DocumentChunk, chunk_articles
from .config import Settings

logger = logging.getLogger(__name__)
SERVER_CHUNK_MAX_TOKENS = 800
SERVER_CHUNK_OVERLAP_TOKENS = 0


class VectorStoreIngestionError(RuntimeError):
    """Raised when Vector Store ingestion does not complete successfully."""


def _read_state(state_path: Path) -> dict[str, Any]:
    if not state_path.exists():
        return {}
    try:
        return json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        logger.warning("Could not read state file %s; starting without saved state.", state_path)
        return {}


def _write_state(state_path: Path, payload: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = state_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(state_path)


def get_or_create_vector_store(
    client: Any,
    settings: Settings,
    vector_store_id: str | None = None,
    new_vector_store: bool = False,
) -> str:
    """Get a configured Vector Store or create one and persist its ID locally."""
    state_path = settings.state_dir / "vector_store.json"
    state = _read_state(state_path)
    selected_id = vector_store_id or settings.vector_store_id
    if not selected_id and not new_vector_store:
        selected_id = state.get("vector_store_id")

    if selected_id and not new_vector_store:
        store = client.vector_stores.retrieve(selected_id)
        logger.info("Using existing Vector Store: %s", store.id)
        return store.id

    store = client.vector_stores.create(
        name=settings.vector_store_name,
        metadata={"application": "OptiBot", "stage": "take-home-stage-2"},
    )
    _write_state(
        state_path,
        {
            "vector_store_id": store.id,
            "name": settings.vector_store_name,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
    )
    logger.info("Created Vector Store: %s", store.id)
    logger.warning(
        "Save this ID as OPENAI_VECTOR_STORE_ID in .env for future runs: %s", store.id
    )
    return store.id



def _upload_chunk_files(client: Any, chunks: list[DocumentChunk]) -> list[dict[str, Any]]:
    """Upload each pre-chunked Markdown document with the Files API."""
    uploaded: list[dict[str, Any]] = []

    for index, chunk in enumerate(chunks, start=1):
        file_tuple = (
            chunk.filename,
            chunk.text.encode("utf-8"),
            "text/markdown",
        )

        remote_file = client.files.create(
            file=file_tuple,
            purpose="assistants",
        )

        uploaded.append(
            {
                "file_id": remote_file.id,
                "attributes": {
                    "source_file": chunk.source_filename[:512],
                    "article_url": chunk.article_url[:512],
                    "chunk_index": chunk.chunk_index,
                    "article_title": chunk.article_title[:512],
                },
                "chunking_strategy": {
                    "type": "static",
                    "static": {
                        "max_chunk_size_tokens": SERVER_CHUNK_MAX_TOKENS,
                        "chunk_overlap_tokens": SERVER_CHUNK_OVERLAP_TOKENS,
                    },
                },
            }
        )

        if index == 1 or index % 10 == 0 or index == len(chunks):
            logger.info("Uploaded chunk files: %d/%d", index, len(chunks))

    return uploaded



def _wait_for_batch(
    client: Any,
    vector_store_id: str,
    batch_id: str,
    poll_interval: float = 2.0,
    timeout_seconds: int = 900,
) -> Any:
    deadline = time.monotonic() + timeout_seconds
    while True:
        batch = client.vector_stores.file_batches.retrieve(
            vector_store_id=vector_store_id,
            batch_id=batch_id,
        )
        if batch.status in {"completed", "failed", "cancelled"}:
            return batch
        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"Vector Store batch {batch_id} did not finish within {timeout_seconds} seconds."
            )
        time.sleep(poll_interval)


def upload_articles(
    client: Any,
    settings: Settings,
    vector_store_id: str | None = None,
    new_vector_store: bool = False,
    min_articles: int = 30,
) -> dict[str, Any]:
    """Chunk Stage-1 Markdown files, upload through API and wait for indexing."""
    chunks, source_paths = chunk_articles(
        settings.articles_dir,
        max_tokens=settings.max_chunk_tokens,
        overlap_tokens=settings.chunk_overlap_tokens,
    )
    if len(source_paths) < min_articles:
        raise ValueError(
            f"Found {len(source_paths)} non-empty Markdown articles; at least {min_articles} are required."
        )

    selected_store_id = get_or_create_vector_store(
        client,
        settings,
        vector_store_id=vector_store_id,
        new_vector_store=new_vector_store,
    )
    store = client.vector_stores.retrieve(selected_store_id)
    existing_total = int(getattr(getattr(store, "file_counts", None), "total", 0) or 0)
    if existing_total > 0:
        raise ValueError(
            f"Vector Store {selected_store_id} already contains {existing_total} file(s). "
            "To avoid duplicate documents, use --new-vector-store for a fresh Stage-2 upload "
            "or choose an empty Vector Store ID."
        )

    logger.info("Source Markdown articles: %d", len(source_paths))
    logger.info("Logical chunks generated: %d", len(chunks))
    logger.info(
        "Chunking: local <=%d tokens; OpenAI File Search <=%d tokens, overlap=%d.",
        settings.max_chunk_tokens,
        SERVER_CHUNK_MAX_TOKENS,
        SERVER_CHUNK_OVERLAP_TOKENS,
    )

    uploaded_files = _upload_chunk_files(client, chunks)
    batch = client.vector_stores.file_batches.create(
        vector_store_id=selected_store_id,
        files=uploaded_files,
    )
    logger.info("Vector Store file batch created: %s", batch.id)
    batch = _wait_for_batch(client, selected_store_id, batch.id)

    counts = batch.file_counts
    completed = int(getattr(counts, "completed", 0) or 0)
    failed = int(getattr(counts, "failed", 0) or 0)
    cancelled = int(getattr(counts, "cancelled", 0) or 0)
    total = int(getattr(counts, "total", len(uploaded_files)) or len(uploaded_files))

    summary = {
        "vector_store_id": selected_store_id,
        "source_articles": len(source_paths),
        "chunks_generated": len(chunks),
        "chunk_files_uploaded": len(uploaded_files),
        "chunks_indexed": completed,
        "files_failed": failed,
        "files_cancelled": cancelled,
        "batch_total": total,
        "batch_status": batch.status,
    }
    logger.info("========== VECTOR STORE INGESTION ==========")
    logger.info("Source articles:       %d", summary["source_articles"])
    logger.info("Chunks generated:      %d", summary["chunks_generated"])
    logger.info("Chunk files uploaded:  %d", summary["chunk_files_uploaded"])
    logger.info("Chunks indexed:        %d", summary["chunks_indexed"])
    logger.info("Files failed:          %d", summary["files_failed"])
    logger.info("Files cancelled:       %d", summary["files_cancelled"])
    logger.info("Vector Store ID:       %s", summary["vector_store_id"])
    logger.info("Batch status:          %s", summary["batch_status"])
    logger.info("=============================================")

    _write_state(
        settings.state_dir / "ingestion_summary.json",
        {
            **summary,
            "source_files": [path.name for path in source_paths],
            "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
    )

    if batch.status != "completed" or failed or cancelled or completed != len(uploaded_files):
        raise VectorStoreIngestionError(
            "Vector Store ingestion did not complete cleanly. "
            f"status={batch.status}, completed={completed}, failed={failed}, "
            f"cancelled={cancelled}, uploaded={len(uploaded_files)}. "
            "Check the OpenAI Platform Vector Store files and logs before retrying."
        )
    return summary
