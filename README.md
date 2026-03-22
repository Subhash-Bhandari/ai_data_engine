## On-demand AI Data Engine

Pipeline:
`Frontend (chat) -> FastAPI API -> QueryRouter -> Scraper layer -> HF AI layer -> Unified formatter -> Response`

### What it does
- **News Summarizer**: fetch recent news articles, summarize with a Hugging Face summarization model.
- **Sentiment Analyzer**: fetch likely review/news pages, classify sentiment per document.
- **Job Aggregator**: match scraped job text against your query using sentence embeddings.
- **Price Tracker**: fetch price time-series (Yahoo Finance) and detect trends + summarize them.

## Setup
1. Create and activate a venv (Python 3.12+):
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -U pip
   pip install -e .
   ```
3. Install Playwright browsers (required for headless scraping):
   ```bash
   python -m playwright install --with-deps
   ```
4. Environment variables:
   ```bash
   cp .env.example .env
   ```
   Set `HF_TOKEN` if you use gated HF models (otherwise it can be left as-is).

## Run
1. Start the backend:
   ```bash
   uvicorn backend.app.main:app --reload --port 8000
   ```
2. Serve the frontend:
   ```bash
   python -m http.server 5173 --directory frontend
   ```
3. Open `http://localhost:5173`.

## API quick examples
### News summarization
```bash
curl -s -X POST http://localhost:8000/api/news/summarize \
  -H "Content-Type: application/json" \
  -d '{"query":"AI news","limit":5,"language":"en"}'
```

### Sentiment analysis
```bash
curl -s -X POST http://localhost:8000/api/sentiment/analyze \
  -H "Content-Type: application/json" \
  -d '{"query":"iPhone reviews","limit":10}'
```

### Job aggregation
```bash
curl -s -X POST http://localhost:8000/api/jobs/aggregate \
  -H "Content-Type: application/json" \
  -d '{"query":"Python FastAPI engineer","location":"remote","limit":10}'
```

### Price tracking
```bash
curl -s -X POST http://localhost:8000/api/prices/track \
  -H "Content-Type: application/json" \
  -d '{"topic":"BTC-USD","time_range":"7d","limit":10}'
```

## Notes
- First backend start may take time because Hugging Face model files are downloaded and cached.
- Job and review discovery is best-effort; for stronger control you can extend the `seed_urls` fields in the request models.


## To run the application

- Backend
  uvicorn backend.app.main:app --reload --port 8000
- Frontend
  python -m http.server 5173 --directory frontend

