from __future__ import annotations

import statistics
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from backend.app.layers.ai.base import AIBase
from backend.app.layers.ai.registry import get_news_summarizer
from backend.app.layers.scraping.base import RawDocument
from backend.app.schemas.requests import PriceTrackRequest


def _safe_float(x: Any) -> Optional[float]:
    try:
        if x is None:
            return None
        return float(x)
    except Exception:
        return None


class PriceTrendAI(AIBase):
    async def run(self, raw_documents: List[RawDocument], request: PriceTrackRequest) -> Dict[str, Any]:
        docs = [d for d in raw_documents]
        if not docs:
            return {"trend": {}, "trend_summary": "", "points_used": 0}

        # Sort if timestamps exist.
        def sort_key(d: RawDocument) -> float:
            ts = d.timestamp
            if not ts:
                return 0.0
            # ISO -> epoch-ish order; if parse fails, fallback 0.
            try:
                return np.datetime64(ts).astype("datetime64[s]").astype(int)
            except Exception:
                return 0.0

        docs_sorted = sorted(docs, key=sort_key)

        prices: List[float] = []
        points: List[Tuple[str, float]] = []
        for d in docs_sorted:
            price = _safe_float((d.metadata or {}).get("price")) or _safe_float(d.text)
            if price is None:
                continue
            prices.append(price)
            if d.timestamp:
                points.append((d.timestamp, price))

        if len(prices) < 2:
            return {"trend": {"percent_change": 0.0}, "trend_summary": "", "points_used": len(prices)}

        first = prices[0]
        last = prices[-1]
        percent_change = (last - first) / first * 100.0 if first != 0 else 0.0

        returns = [((prices[i] - prices[i - 1]) / prices[i - 1]) for i in range(1, len(prices)) if prices[i - 1] != 0]
        volatility = float(statistics.pstdev(returns)) if returns else 0.0

        # Linear trend slope on prices vs time index.
        x = np.arange(len(prices), dtype=float)
        y = np.array(prices, dtype=float)
        slope = float(np.polyfit(x, y, 1)[0])

        direction = "up" if percent_change >= 0 else "down"
        symbol = request.get_symbol_or_topic()

        narrative = (
            f"{symbol} showed an overall {direction} move over the {request.time_range} window. "
            f"Price changed by {percent_change:.2f}%. "
            f"Estimated trend slope is {slope:.6f}. "
            f"Volatility (std of returns) is {volatility:.6f}. "
            f"Use this as directional guidance, not as financial advice."
        )

        trend_summary = ""
        try:
            summarizer = get_news_summarizer()
            out = summarizer(narrative, max_length=90, min_length=25, do_sample=False)[0]
            trend_summary = out.get("summary_text") or out.get("generated_text") or ""
        except Exception:
            trend_summary = narrative

        return {
            "trend": {
                "symbol": symbol,
                "range": request.time_range,
                "direction": direction,
                "percent_change": percent_change,
                "slope": slope,
                "volatility": volatility,
                "points": points[- request.limit :],
            },
            "trend_summary": trend_summary,
            "points_used": len(prices),
        }

