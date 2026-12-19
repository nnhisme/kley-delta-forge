from __future__ import annotations

import json
import logging
import re
import time

from pathlib import Path
from typing import Any

from .chunker import chunk_markdown_file
from .config import Settings


logger = logging.getLogger(__name__)

STATE_FILENAME = "daily_ingestion.json"

SERVER_CHUNK_MAX_TOKENS = 800
SERVER_CHUNK_OVERLAP_TOKENS = 0


def classify_article(
    previous: dict[str, Any] | None,
    current: dict[str, Any],
) -> str:
    """Classify one article against the last indexed state."""

    if not previous or not previous.get("file_ids"):
        return "added"

    if previous.get("sha256") != current.get("sha256"):
        return "updated"

    return "skipped"


def _atomic_write(
    path: Path,
    payload: dict[str, Any],
) -> None:
    """Write JSON state safely using a temporary file."""

    path.parent.mkdir(parents=True, exist_ok=True)

    temporary = path.with_suffix(path.suffix + ".tmp")

    temporary.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    temporary.replace(path)


def _file_id(remote_file: Any) -> str | None:

    value = (
        getattr(remote_file, "id", None)
        or getattr(remote_file, "file_id", None)
    )

    return str(value) if value else None


def _list_vector_store_files(
    client: Any,
    vector_store_id: str,
) -> list[Any]:

    return list(
        client.vector_stores.files.list(
            vector_store_id=vector_store_id
        )
    )


def _bootstrap_state(
    client: Any,
    vector_store_id: str,
    current_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Reconstruct file mappings from the existing Stage-2 Vector Store."""

    current_by_id = {
        str(row["id"]): row
        for row in current_rows
    }

    id_by_filename = {
        str(row["filename"]): str(row["id"])
        for row in current_rows
    }

    remote_files = _list_vector_store_files(
        client,
        vector_store_id,
    )

    state = {
        "version": 1,
        "vector_store_id": vector_store_id,
        "articles": {},
        "pending_deletions": [],
    }

    matched_files = 0

    for remote_file in remote_files:

        attrs = getattr(
            remote_file,
            "attributes",
            None,
        ) or {}

        source_filename = str(
            attrs.get("source_file") or ""
        )

        # Stage-2 filenames contain the Zendesk article ID.
        # This also handles an article whose title has changed.

        filename_match = re.search(
            r"-(\d+)\.md$",
            source_filename,
        )

        article_id = str(
            attrs.get("article_id")
            or id_by_filename.get(source_filename)
            or (
                filename_match.group(1)
                if filename_match
                else ""
            )
        )

        remote_id = _file_id(remote_file)

        if not remote_id or article_id not in current_by_id:
            continue

        row = current_by_id[article_id]

        # New Stage-3 files contain article_sha256.
        # Old Stage-2 files do not, so use their title and URL
        # to determine whether the current snapshot can be assumed
        # to match the previously indexed document.

        metadata_matches = (
            attrs.get("article_title") == row.get("title", "")
            and attrs.get("article_url") == row.get("url", "")
        )

        bootstrap_hash = (
            attrs.get("article_sha256")
            or (
                row["sha256"]
                if metadata_matches
                else "__legacy_content_unknown__"
            )
        )

        entry = state["articles"].setdefault(
            article_id,
            {
                "sha256": bootstrap_hash,
                "filename": row["filename"],
                "title": row.get("title", ""),
                "url": row.get("url", ""),
                "file_ids": [],
            },
        )

        if remote_id not in entry["file_ids"]:

            entry["file_ids"].append(remote_id)

            matched_files += 1

    if remote_files and matched_files == 0:

        raise RuntimeError(
            "Existing Vector Store files could not be mapped "
            "to local articles using Stage-2 source_file attributes. "
            "Check OPENAI_VECTOR_STORE_ID before continuing."
        )

    if remote_files:

        logger.warning(
            "Bootstrapped %d articles from %d existing files. "
            "Legacy Stage-2 files without SHA metadata use the "
            "current local Markdown hash as their initial baseline "
            "when title and URL match.",
            len(state["articles"]),
            matched_files,
        )

    return state


def _load_state(
    client: Any,
    settings: Settings,
    vector_store_id: str,
    current_rows: list[dict[str, Any]],
) -> tuple[dict[str, Any], Path]:

    state_path = settings.state_dir / STATE_FILENAME

    if state_path.exists():

        try:

            state = json.loads(
                state_path.read_text(
                    encoding="utf-8"
                )
            )

        except (OSError, json.JSONDecodeError) as exc:

            raise RuntimeError(
                f"Could not read daily state: {exc}"
            ) from exc

        if state.get("vector_store_id") == vector_store_id:

            state.setdefault("articles", {})
            state.setdefault("pending_deletions", [])

            return state, state_path

        logger.warning(
            "Saved state belongs to another Vector Store. "
            "Rebuilding baseline."
        )

    state = _bootstrap_state(
        client,
        vector_store_id,
        current_rows,
    )

    return state, state_path


def _delete_file_from_store(
    client: Any,
    vector_store_id: str,
    file_id: str,
) -> None:
    """Detach from Vector Store, then delete the uploaded File object."""

    try:

        client.vector_stores.files.delete(
            vector_store_id=vector_store_id,
            file_id=file_id,
        )

    except Exception as exc:

        if getattr(exc, "status_code", None) != 404:
            raise

    try:

        client.files.delete(
            file_id=file_id,
        )

    except Exception as exc:

        if getattr(exc, "status_code", None) != 404:
            raise


def _cleanup_pending_deletions(
    client: Any,
    vector_store_id: str,
    state: dict[str, Any],
    state_path: Path,
) -> None:

    pending = list(
        dict.fromkeys(
            state.get("pending_deletions", [])
        )
    )

    for file_id in pending:

        _delete_file_from_store(
            client,
            vector_store_id,
            str(file_id),
        )

        state["pending_deletions"] = [
            item
            for item in state["pending_deletions"]
            if item != file_id
        ]

        _atomic_write(
            state_path,
            state,
        )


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

        if batch.status in {
            "completed",
            "failed",
            "cancelled",
        }:
            return batch

        if time.monotonic() >= deadline:

            raise TimeoutError(
                f"Vector Store batch {batch_id} "
                "did not finish within the timeout."
            )

        time.sleep(poll_interval)


def _upload_article(
    client: Any,
    settings: Settings,
    vector_store_id: str,
    row: dict[str, Any],
) -> list[str]:

    article_id = str(row["id"])

    markdown_path = (
        settings.articles_dir / str(row["filename"])
    )

    # Reuse the existing Stage-2 chunking implementation.

    chunks = chunk_markdown_file(
        markdown_path,
        max_tokens=settings.max_chunk_tokens,
        overlap_tokens=settings.chunk_overlap_tokens,
    )

    if not chunks:

        raise ValueError(
            f"Article {article_id} produced no chunks."
        )

    uploaded_ids: list[str] = []
    batch_files: list[dict[str, Any]] = []

    try:

        for chunk in chunks:

            remote_file = client.files.create(
                file=(
                    chunk.filename,
                    chunk.text.encode("utf-8"),
                    "text/markdown",
                ),
                purpose="assistants",
            )

            file_id = str(remote_file.id)

            uploaded_ids.append(file_id)

            batch_files.append(
                {
                    "file_id": file_id,

                    "attributes": {
                        "source_file": str(
                            row["filename"]
                        )[:512],

                        "article_url": str(
                            row.get("url") or ""
                        )[:512],

                        "chunk_index": int(
                            chunk.chunk_index
                        ),

                        "article_title": str(
                            row.get("title") or ""
                        )[:512],

                        # Additional metadata for Stage 3.

                        "article_id": article_id[:512],

                        "article_sha256": str(
                            row["sha256"]
                        )[:512],
                    },

                    "chunking_strategy": {
                        "type": "static",
                        "static": {
                            "max_chunk_size_tokens":
                                SERVER_CHUNK_MAX_TOKENS,

                            "chunk_overlap_tokens":
                                SERVER_CHUNK_OVERLAP_TOKENS,
                        },
                    },
                }
            )

        # Attach new chunks to the existing Vector Store.

        batch = client.vector_stores.file_batches.create(
            vector_store_id=vector_store_id,
            files=batch_files,
        )

        batch = _wait_for_batch(
            client,
            vector_store_id,
            batch.id,
        )

        counts = batch.file_counts

        completed = int(
            getattr(counts, "completed", 0) or 0
        )

        failed = int(
            getattr(counts, "failed", 0) or 0
        )

        cancelled = int(
            getattr(counts, "cancelled", 0) or 0
        )

        if (
            batch.status != "completed"
            or failed
            or cancelled
            or completed != len(uploaded_ids)
        ):

            raise RuntimeError(
                f"Indexing failed for article {article_id}: "
                f"status={batch.status}, "
                f"completed={completed}, "
                f"failed={failed}, "
                f"cancelled={cancelled}."
            )

        logger.info(
            "Indexed article %s: %d chunk file(s).",
            article_id,
            len(uploaded_ids),
        )

        return uploaded_ids

    except Exception:

        # Clean up partial uploads before allowing a retry.

        for file_id in uploaded_ids:

            try:

                _delete_file_from_store(
                    client,
                    vector_store_id,
                    file_id,
                )

            except Exception:

                logger.exception(
                    "Could not clean up file %s",
                    file_id,
                )

        raise


def sync_articles(
    client: Any,
    settings: Settings,
    vector_store_id: str,
    current_rows: list[dict[str, Any]],
) -> dict[str, int]:
    """Synchronize only new or changed articles."""

    state, state_path = _load_state(
        client=client,
        settings=settings,
        vector_store_id=vector_store_id,
        current_rows=current_rows,
    )

    state_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    _atomic_write(
        state_path,
        state,
    )

    # Recover cleanup tasks from an interrupted previous execution.

    _cleanup_pending_deletions(
        client,
        vector_store_id,
        state,
        state_path,
    )

    summary = {
        "added": 0,
        "updated": 0,
        "skipped": 0,
        "removed": 0,
    }

    current_by_id = {
        str(row["id"]): row
        for row in current_rows
    }

    for article_id, row in current_by_id.items():

        previous = state["articles"].get(article_id)

        classification = classify_article(
            previous,
            row,
        )

        summary[classification] += 1

        if classification == "skipped":
            continue

        # Upload the new version first and wait for indexing.

        new_file_ids = _upload_article(
            client,
            settings,
            vector_store_id,
            row,
        )

        old_file_ids = list(
            (previous or {}).get("file_ids", [])
        )

        # Persist the new state before removing the old files.
        # Failed deletions can be retried next time.

        state["articles"][article_id] = {
            "sha256": row["sha256"],
            "filename": row["filename"],
            "title": row.get("title", ""),
            "url": row.get("url", ""),
            "file_ids": new_file_ids,
        }

        state["pending_deletions"].extend(
            old_file_ids
        )

        state["pending_deletions"] = list(
            dict.fromkeys(
                state["pending_deletions"]
            )
        )

        _atomic_write(
            state_path,
            state,
        )

        _cleanup_pending_deletions(
            client,
            vector_store_id,
            state,
            state_path,
        )

    # Remove remote documents for articles no longer published.

    retired_ids = (
        set(state["articles"])
        - set(current_by_id)
    )

    for article_id in sorted(retired_ids):

        old_entry = state["articles"].pop(
            article_id
        )

        state["pending_deletions"].extend(
            old_entry.get("file_ids", [])
        )

        state["pending_deletions"] = list(
            dict.fromkeys(
                state["pending_deletions"]
            )
        )

        summary["removed"] += 1

        _atomic_write(
            state_path,
            state,
        )

        _cleanup_pending_deletions(
            client,
            vector_store_id,
            state,
            state_path,
        )

    return summary