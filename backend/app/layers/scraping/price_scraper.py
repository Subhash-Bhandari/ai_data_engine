from __future__ import annotations

import asyncio
import datetime as dt
import re
from typing import List, Optional

import httpx

from backend.app.layers.scraping.base import BaseScraper, RawDocument, fetch_page_text
from backend.app.schemas.requests import PriceTrackRequest


def _unix_to_iso(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).isoformat()


class PriceScraper(BaseScraper):
    async def fetch(self, request: PriceTrackRequest) -> List[RawDocument]:
        symbol_or_topic = request.get_symbol_or_topic().strip()
        if not symbol_or_topic:
            return []

        # Prefer a stable, unauthenticated market data endpoint.
        # This is "scraper-like" in that it normalizes external data into a shared series model.
        symbol = re.sub(r"[^A-Za-z0-9\.\-]", "", symbol_or_topic).upper()
        yahoo_range = {"1d": "1d", "7d": "5d", "30d": "1mo", "90d": "3mo"}.get(request.time_range, "5d")

        url = (
            "https://query1.finance.yahoo.com/v8/finance/chart/"
            f"{symbol}?range={yahoo_range}&interval=1d&includePrePost=false&events=div|split|dividend&lang=en-US&region=US"
        )

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
                data = resp.json()

            result = data.get("chart", {}).get("result", [])
            if not result:
                return []

            chart = result[0]
            timestamps = chart.get("timestamp") or []
            closes = (chart.get("indicators") or {}).get("quote", [{}])[0].get("close") or []

            docs: List[RawDocument] = []
            # Pair timestamps and close values (skip nulls).
            points = list(zip(timestamps, closes))
            for ts, close in points[- request.limit :]:
                if close is None:
                    continue
                docs.append(
                    RawDocument(
                        title=f"{symbol} close",
                        text=str(close),
                        url=url,
                        timestamp=_unix_to_iso(int(ts)),
                        metadata={
                            "source": "yahoo_finance",
                            "symbol": symbol,
                            "range": request.time_range,
                            "price": close,
                        },
                    )
                )
            return docs
        except Exception:
            # Fallback to scraping seed URLs if Yahoo fails.
            if not request.seed_urls:
                return []

            sem = asyncio.Semaphore(3)
            docs: List[RawDocument] = []

            async def _one(seed_url: str) -> None:
                async with sem:
                    title, text, published = await fetch_page_text(seed_url)
                    # Best-effort currency/number extraction.
                    numbers = re.findall(r"([0-9]+(?:\\.[0-9]+)?)", text)
                    price = numbers[0] if numbers else None
                    docs.append(
                        RawDocument(
                            title=title,
                            text=text[:4000],
                            url=seed_url,
                            timestamp=published,
                            metadata={"source": "seed_url_fallback", "symbol_or_topic": symbol_or_topic, "price_guess": price},
                        )
                    )

            await asyncio.gather(*[asyncio.create_task(_one(u)) for u in request.seed_urls[: request.limit]])
            return docs

