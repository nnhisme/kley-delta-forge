# Kley Delta Forge

A mini AI-powered customer support assistant built using OptiSigns Help Center articles.

## Features

- Scrapes Zendesk Help Center articles.
- Converts articles into clean Markdown.
- Uploads documents to OpenAI Vector Store.
- Uses heading-aware chunking for RAG.
- Detects new and updated articles using SHA-256.
- Incrementally synchronizes changed articles.
- Automatically runs daily ingestion using GitHub Actions.

## Tech Stack

Python, OpenAI API, Vector Store, Responses API, File Search, Zendesk API, Docker, GitHub Actions.

## Setup

```bash
python -m venv .venv
pip install -r requirements.txt
```

Create `.env` from `.env.sample` and configure your OpenAI API key and Vector Store ID.

## Run Locally

Initial ingestion:

```bash
python scrape.py
python scripts/upload_to_vector_store.py
```

Daily synchronization:

```bash
python main.py
```

Ask Kley Delta Forge:

```bash
python ask.py --question "How do I add a YouTube video?"
```

## Chunking Strategy

Articles are split using heading-aware chunking.

Each local chunk is limited to 600 tokens with 80-token overlap. OpenAI File Search uses an 800-token server-side chunking limit with no overlap.

## Daily Job

**Platform:** GitHub Actions

**Workflow:** Kley Delta Forge Daily Ingestion

**Schedule:** Daily at 02:17 (Asia/Ho_Chi_Minh).

The daily job:

- Scrapes the Help Center for new and updated articles.
- Detects content changes using SHA-256 hashes.
- Uploads only new or modified articles.
- Persists ingestion state between executions.
- Generates execution logs and downloadable artifacts.

[View GitHub Actions Workflow](https://github.com/nnhisme/kley-delta-forge/blob/main/.github/workflows/daily-ingestion.yml)

[View Workflow Runs](https://github.com/nnhisme/kley-delta-forge/actions/workflows/daily-ingestion.yml)

## Assistant Screenshot

![Kley Delta Forge Assistant](docs/images/assistant-answer.png)