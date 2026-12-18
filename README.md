# OptiBot Take-Home

A Python implementation of the OptiSigns support knowledge pipeline: Stage 1 scrapes Help Center articles into Markdown; Stage 2 uploads those Markdown documents to an OpenAI Vector Store and answers questions with hosted File Search.

## Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.sample .env
```

Add `OPENAI_API_KEY` to `.env`. Never commit the real key. The default model is `gpt-6.2-sol`; change `OPENAI_MODEL` if your Project uses a different supported model.

## Stage 1 — Scrape to Markdown

```powershell
python scrape.py
```

Default source: `https://support.optisigns.com/hc/fr`; output: `data/articles/`. The scraper targets at least 30 published non-empty articles and writes a `manifest.json` with source URLs and SHA-256 hashes.

## Stage 2 — Vector Store and RAG

```powershell
python scripts/upload_to_vector_store.py
python ask.py --question "How do I add a YouTube video?"
```

The uploader creates a Vector Store through the OpenAI API, uploads heading-aware Markdown chunks, waits for indexing, and logs article/chunk/file counts. The Vector Store ID is saved under `.state/`; set `OPENAI_VECTOR_STORE_ID` in `.env` when configuring File Search in the OpenAI Responses Playground.

The exact required OptiBot system prompt is in `src/optibot_ai/prompts.py`. The assistant uses Responses API + File Search; the legacy Assistants API was shut down on 2026-08-26.

## Tests

```powershell
python -m unittest discover -s tests -v
```

See [`docs/STAGE2_SETUP.md`](docs/STAGE2_SETUP.md) for upload details, Playground validation, screenshot instructions, chunking strategy, and troubleshooting.
