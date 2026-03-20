from __future__ import annotations

import asyncio
from typing import List

from backend.app.layers.scraping.base import BaseScraper, RawDocument, fetch_page_text
from backend.app.schemas.requests import JobsAggregateRequest


class JobsScraper(BaseScraper):
    async def fetch(self, request: JobsAggregateRequest) -> List[RawDocument]:
        # Job-site discovery is highly site-specific and often blocked.
        # For now, rely on explicit `seed_urls` when provided.
        seed_urls = request.seed_urls or []
        if not seed_urls:
            return []

        sem = asyncio.Semaphore(3)
        docs: List[RawDocument] = []

        async def _one(url: str) -> None:
            async with sem:
                title, text, published = await fetch_page_text(url)
                docs.append(
                    RawDocument(
                        title=title,
                        text=text,
                        url=url,
                        timestamp=published,
                        metadata={
                            "source": "jobs",
                            "location": request.location,
                            "query": request.query,
                        },
                    )
                )

        tasks = [asyncio.create_task(_one(url)) for url in seed_urls[: request.limit]]
        await asyncio.gather(*tasks)
        return docs

