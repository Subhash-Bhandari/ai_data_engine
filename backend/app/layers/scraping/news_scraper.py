from __future__ import annotations

import asyncio
from typing import List, Optional
from urllib.parse import quote_plus

import feedparser

from backend.app.layers.scraping.base import BaseScraper, RawDocument, fetch_page_text
from backend.app.schemas.requests import NewsSummarizeRequest


class NewsScraper(BaseScraper):
    async def fetch(self, request: NewsSummarizeRequest) -> List[RawDocument]:
        seed_urls = request.seed_urls or []
        rss_url: Optional[str] = None

        entries: List[dict] = []
        if not seed_urls and request.query:
            rss_url = (
                "https://news.google.com/rss/search?"
                f"q={quote_plus(request.query)}&hl=en-US&gl=US&ceid=US:en"
            )
            feed = feedparser.parse(rss_url)
            entries = list(getattr(feed, "entries", []))[: request.limit]
            seed_urls = [e.get("link") for e in entries if e.get("link")]

        if not seed_urls:
            return []

        sem = asyncio.Semaphore(3)
        docs: List[RawDocument] = []

        async def _one(i: int, url: str) -> None:
            async with sem:
                title, text, published = await fetch_page_text(url)
                fallback_title = entries[i].get("title") if i < len(entries) else None
                docs.append(
                    RawDocument(
                        title=title or fallback_title,
                        text=text,
                        url=url,
                        timestamp=published,
                        metadata={"source": "news", "rss_url": rss_url},
                    )
                )

        tasks = []
        for idx, url in enumerate(seed_urls[: request.limit]):
            tasks.append(asyncio.create_task(_one(idx, url)))
        await asyncio.gather(*tasks)
        return docs

