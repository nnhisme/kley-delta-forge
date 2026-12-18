# OptiBot Take-Home — Stage 1: Scrape to Markdown

Fetches published articles from the OptiSigns Zendesk Help Center API and exports each article as clean Markdown. It preserves headings, code blocks, image/link URLs (including relative links), and writes an `Article URL:` line for later RAG citation.

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python scrape.py
```

Default source: `https://support.optisigns.com/hc/fr` (locale `fr`). Default output: `data/articles/`. The script targets 30 non-empty published articles and writes a `manifest.json` with article IDs, URLs, update timestamps and SHA-256 hashes.

Options:

```bash
python scrape.py --locale fr --limit 50 --output-dir data/articles
python scrape.py --help
```

If the public endpoint requires authentication, copy `.env.sample` to `.env` and set `ZENDESK_EMAIL` and `ZENDESK_API_TOKEN`. The script loads `.env` automatically. Never commit `.env` or API tokens.

## Tests

```bash
python -m unittest discover -s tests -v
```

The script uses Zendesk's public Help Center Articles API (`/api/v2/help_center/{locale}/articles.json`) with pagination. If fewer than 30 published articles are available for the selected locale, it reports failure rather than silently mixing languages.
