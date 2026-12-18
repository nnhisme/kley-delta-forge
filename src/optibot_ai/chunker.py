from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

try:
    import tiktoken
except ImportError:  # A conservative fallback keeps local unit tests usable.
    tiktoken = None


ARTICLE_URL_RE = re.compile(r"^Article URL:\s*(https?://\S+)\s*$", re.IGNORECASE | re.MULTILINE)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


@dataclass(frozen=True)
class DocumentChunk:
    filename: str
    source_filename: str
    article_title: str
    article_url: str
    chunk_index: int
    text: str
    token_count: int


class TokenCounter:
    """Count tokens with cl100k_base; fall back conservatively if tiktoken is absent."""

    def __init__(self) -> None:
        self.encoding = tiktoken.get_encoding("cl100k_base") if tiktoken else None

    def encode(self, text: str) -> list[int] | list[str]:
        if self.encoding:
            return self.encoding.encode(text)
        # Approximation only for the fallback path. tiktoken is installed in normal setup.
        return list(" " * max(1, (len(text) + 2) // 3))

    def count(self, text: str) -> int:
        return len(self.encode(text))

    def decode(self, tokens: list[int] | list[str]) -> str:
        if self.encoding:
            return self.encoding.decode(tokens)
        return ""  # fallback chunking splits by paragraphs instead of decoding tokens


def _slug(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value[:70] or "article"


def _split_markdown_blocks(markdown: str) -> list[tuple[str, str]]:
    """Return (heading breadcrumb, paragraph/code block) pairs."""
    lines = markdown.splitlines()
    heading_stack: list[tuple[int, str]] = []
    current_lines: list[str] = []
    current_path = "General"
    blocks: list[tuple[str, str]] = []
    in_fence = False

    def flush() -> None:
        nonlocal current_lines
        content = "\n".join(current_lines).strip()
        if content:
            blocks.append((current_path, content))
        current_lines = []

    for line in lines:
        fence_match = re.match(r"^\s*(```|~~~)", line)
        if fence_match:
            in_fence = not in_fence
            current_lines.append(line)
            continue

        heading_match = HEADING_RE.match(line) if not in_fence else None
        if heading_match:
            flush()
            level = len(heading_match.group(1))
            heading_text = heading_match.group(2).strip()
            heading_stack = [(depth, title) for depth, title in heading_stack if depth < level]
            heading_stack.append((level, heading_text))
            current_path = " > ".join(title for _, title in heading_stack)
            continue

        if not line.strip() and not in_fence:
            flush()
        else:
            current_lines.append(line)

    flush()
    return blocks


def _split_oversized_block(
    block: str,
    budget: int,
    overlap_tokens: int,
    counter: TokenCounter,
) -> list[str]:
    """Split a long paragraph/code block at token boundaries with overlap."""
    tokens = counter.encode(block)
    if len(tokens) <= budget:
        return [block]
    if not counter.encoding:
        # Character-based fallback. Normal installations use the exact tiktoken path.
        char_budget = max(100, budget * 3)
        overlap_chars = max(0, overlap_tokens * 3)
        parts: list[str] = []
        start = 0
        while start < len(block):
            end = min(len(block), start + char_budget)
            parts.append(block[start:end].strip())
            if end >= len(block):
                break
            start = max(start + 1, end - overlap_chars)
        return [part for part in parts if part]

    parts = []
    step = max(1, budget - overlap_tokens)
    for start in range(0, len(tokens), step):
        text = counter.decode(tokens[start : start + budget]).strip()
        if text:
            parts.append(text)
        if start + budget >= len(tokens):
            break
    return parts


def chunk_markdown_file(
    path: Path,
    max_tokens: int = 600,
    overlap_tokens: int = 80,
    counter: TokenCounter | None = None,
) -> list[DocumentChunk]:
    """Chunk one Stage-1 Markdown article while repeating title and Article URL.

    Each generated chunk is intentionally kept below 700 tokens. During upload,
    File Search receives a static 800-token / 0-overlap strategy, so each generated
    chunk file should map to one indexed File Search chunk.
    """
    if max_tokens < 100 or max_tokens > 700:
        raise ValueError("max_tokens must be between 100 and 700")
    if overlap_tokens < 0 or overlap_tokens >= max_tokens // 2:
        raise ValueError("overlap_tokens must be >= 0 and less than half max_tokens")

    tokenizer = counter or TokenCounter()
    markdown = path.read_text(encoding="utf-8-sig")
    title_match = re.search(r"^#\s+(.+?)\s*$", markdown, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else path.stem
    url_match = ARTICLE_URL_RE.search(markdown)
    article_url = url_match.group(1).strip() if url_match else ""

    # Remove the first H1 and the Article URL line: both are repeated in each chunk header.
    body = re.sub(r"^#\s+.+?\n", "", markdown, count=1, flags=re.MULTILINE)
    body = ARTICLE_URL_RE.sub("", body, count=1)
    body = body.strip()
    if not body:
        return []

    blocks = _split_markdown_blocks(body)
    if not blocks:
        blocks = [("General", body)]

    chunks: list[DocumentChunk] = []
    current_path: str | None = None
    current_blocks: list[str] = []

    def header(section: str) -> str:
        url_line = f"\n\nArticle URL: {article_url}" if article_url else ""
        section_line = f"\n\nSection: {section}" if section else ""
        return f"# {title}{url_line}{section_line}\n\n"

    def flush() -> None:
        nonlocal current_blocks, current_path
        if not current_blocks or current_path is None:
            return
        prefix = header(current_path)
        content = prefix + "\n\n".join(current_blocks).strip() + "\n"
        chunks.append(
            DocumentChunk(
                filename=f"{_slug(path.stem)}-chunk-{len(chunks) + 1:03d}.md",
                source_filename=path.name,
                article_title=title,
                article_url=article_url,
                chunk_index=len(chunks) + 1,
                text=content,
                token_count=tokenizer.count(content),
            )
        )
        current_blocks = []
        current_path = None

    for section, block in blocks:
        prefix_tokens = tokenizer.count(header(section))
        # Reserve a little room for separators and tokenizer boundary effects.
        budget = max_tokens - prefix_tokens - 16
        if budget < 20:
            raise ValueError(
                f"Article title/URL/heading metadata is too long to fit in {max_tokens} tokens: {path.name}."
            )
        block_parts = _split_oversized_block(block, budget, overlap_tokens, tokenizer)
        for part in block_parts:
            if current_path != section:
                flush()
                current_path = section
            proposed = header(section) + "\n\n".join(current_blocks + [part]) + "\n"
            if current_blocks and tokenizer.count(proposed) > max_tokens:
                flush()
                current_path = section
            current_blocks.append(part)
            # If a pathological long block was split but still exceeds the requested
            # budget because of its heading prefix, fail rather than upload an oversized file.
            current_text = header(section) + "\n\n".join(current_blocks) + "\n"
            if tokenizer.count(current_text) > max_tokens:
                flush()
                if tokenizer.count(header(section) + part + "\n") > max_tokens:
                    raise ValueError(
                        f"Could not fit a section from {path.name} within {max_tokens} tokens."
                    )
                current_path = section
                current_blocks = [part]
    flush()

    # Final safety check: files are uploaded with a server chunk size of 800 tokens.
    oversized = [chunk for chunk in chunks if chunk.token_count > max_tokens]
    if oversized:
        raise ValueError(f"Chunk token limit exceeded for {path.name}.")
    return chunks


def chunk_articles(
    articles_dir: Path,
    max_tokens: int = 600,
    overlap_tokens: int = 80,
) -> tuple[list[DocumentChunk], list[Path]]:
    """Chunk every Markdown article in the directory; ignore manifest.json."""
    paths = sorted(path for path in articles_dir.glob("*.md") if path.is_file())
    if not paths:
        raise FileNotFoundError(
            f"No .md files found in {articles_dir}. Run Stage 1 first (python scrape.py)."
        )

    counter = TokenCounter()
    chunks: list[DocumentChunk] = []
    used_paths: list[Path] = []
    for path in paths:
        article_chunks = chunk_markdown_file(
            path,
            max_tokens=max_tokens,
            overlap_tokens=overlap_tokens,
            counter=counter,
        )
        if article_chunks:
            chunks.extend(article_chunks)
            used_paths.append(path)
    return chunks, used_paths
