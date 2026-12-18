# Stage 2 — OpenAI Vector Store and RAG

This stage adds API-based ingestion and a command-line OptiBot assistant to the Stage-1 scraper project.

## 1. Local setup (Windows PowerShell)

Run these commands from the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.sample .env
```

Open `.env` and set your OpenAI API key:

```dotenv
OPENAI_API_KEY=your_project_api_key
OPENAI_MODEL=gpt-6.2-sol
ARTICLES_DIR=data/articles
CHUNK_MAX_TOKENS=600
CHUNK_OVERLAP_TOKENS=80
```

Do not paste your key into source code, README, screenshots, GitHub Issues, or chat. `.env` is ignored by Git. An OpenAI API key and API billing are separate from a ChatGPT subscription.

Check that Stage 1's Markdown files exist:

```powershell
(Get-ChildItem .\data\articles\*.md).Count
```

The default minimum is 30 non-empty Markdown articles.

## 2. Upload Markdown documents through the API

```powershell
python scripts/upload_to_vector_store.py
```

The script:

1. Reads Markdown files from `data/articles/` (it ignores `manifest.json`).
2. Splits each article into heading-aware chunks, retaining the article title and `Article URL:` in every chunk.
3. Keeps each local chunk at or below 600 tokens.
4. Uploads generated Markdown chunk files using the OpenAI Files API (`purpose="assistants"`).
5. Attaches those uploaded files to a Vector Store using the Vector Store File Batches API.
6. Uses a server-side static chunk size of 800 tokens with zero overlap. Since each uploaded chunk file is kept below 600 tokens, the intended result is one indexed File Search chunk per uploaded chunk file.
7. Waits for indexing and logs articles, chunks generated, files uploaded, chunks indexed, and failures.

The Vector Store ID is saved locally in `.state/vector_store.json`. Copy the ID into `.env` as `OPENAI_VECTOR_STORE_ID=vs_...` if you want an explicit setting or want to use it in the Playground. `.state/` is ignored by Git.

The API does not return a dedicated count of internal embedding vectors. This project therefore reports `chunks_indexed` as the count of successfully indexed, pre-chunked Markdown files. The 600-token local limit and 800-token server limit are intentionally used to make each uploaded chunk file map to one File Search chunk.

If a Vector Store already contains files, the script stops rather than duplicate documents. Use `--new-vector-store` to create a clean store:

```powershell
python scripts/upload_to_vector_store.py --new-vector-store
```

If `OPENAI_VECTOR_STORE_ID` is already set in `.env`, update it to the newly printed ID (or clear it so the saved `.state/vector_store.json` is used) before running `ask.py`.

## 3. Ask OptiBot from the terminal

```powershell
python ask.py --question "How do I add a YouTube video?"
```

Or use interactive mode:

```powershell
python ask.py
```

Type `exit` to stop. The assistant uses the Responses API with the hosted File Search tool. The exact assignment system prompt is stored in `src/optibot_ai/prompts.py` and sent with every response request.

## 4. Validate in the OpenAI Playground and take the required screenshot

The Assistants API was shut down on August 26, 2026. For a current OpenAI implementation, use the Responses API / Responses Playground rather than creating a legacy Assistants API resource.

1. Open the OpenAI Platform Playground and choose the Responses experience.
2. Select the same model as `OPENAI_MODEL` (default: `gpt-6.2-sol`).
3. Paste the exact system prompt from `src/optibot_ai/prompts.py` into Instructions.
4. Add the **File Search** tool and select the Vector Store created by the upload script (`OPENAI_VECTOR_STORE_ID`).
5. Ask: `How do I add a YouTube video?`
6. Confirm the answer is grounded in the uploaded articles and includes no more than three `Article URL:` citations.
7. Also ask a question unrelated to the uploaded content and confirm OptiBot says the supplied documents do not contain enough information.
8. Save a screenshot that shows the question, answer, and citations for the take-home submission.

## 5. Tests

```powershell
python -m unittest discover -s tests -v
```

The unit tests do not call OpenAI and do not spend API credits. The real upload and RAG test require a working API key, an accessible model, and API billing.

## Troubleshooting

- `OPENAI_API_KEY is missing`: check the `.env` file is at the repository root and the variable is populated.
- `No .md files found`: run `python scrape.py` first and confirm `data/articles/` contains the Markdown files.
- `at least 30 are required`: Stage 1 must export at least 30 non-empty articles.
- `Vector Store already contains files`: create a new one with `--new-vector-store`; this prevents duplicate ingestion.
- Model access error: choose a model available to your OpenAI Project and update `OPENAI_MODEL` in `.env`.
- File Search returns no useful sources: check the Vector Store file counts in the OpenAI Platform and confirm the correct `OPENAI_VECTOR_STORE_ID` is configured.
