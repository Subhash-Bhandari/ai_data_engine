from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from backend.app.layers.scraping.base import RawDocument
from backend.app.schemas.responses import Citation, InsightItem, UnifiedResponse


class ResponseFormatter:
    async def format(
        self,
        task: str,
        request: BaseModel,
        raw_documents: List[RawDocument],
        ai_result: Dict[str, Any],
    ) -> UnifiedResponse:
        query: Optional[str] = None
        if hasattr(request, "query") and getattr(request, "query"):
            query = getattr(request, "query")
        elif hasattr(request, "topic") and getattr(request, "topic"):
            query = getattr(request, "topic")
        elif hasattr(request, "asset_symbol") and getattr(request, "asset_symbol"):
            query = getattr(request, "asset_symbol")

        items: List[InsightItem] = []
        insights: Dict[str, Any] = {}
        debug: Dict[str, Any] = {"task": task}

        if task == "news":
            summary = ai_result.get("summary") or ""
            insights = {"summary": summary, "source_count": ai_result.get("source_count")}

            for d in raw_documents[: getattr(request, "limit", 5)]:
                citations = []
                if d.url:
                    citations.append(Citation(title=d.title, url=d.url, timestamp=d.timestamp))
                items.append(
                    InsightItem(
                        title=d.title,
                        text=d.text[:2000] if d.text else "",
                        url=d.url,
                        timestamp=d.timestamp,
                        citations=citations or None,
                    )
                )

        elif task == "sentiment":
            insights = {
                "sentiment": ai_result.get("sentiment"),
                "counts": ai_result.get("counts") or {},
            }

            per_document = ai_result.get("per_document") or []
            for entry in per_document[: getattr(request, "limit", 10)]:
                citations = []
                if entry.get("url"):
                    citations.append(Citation(title=entry.get("title"), url=entry.get("url")))
                items.append(
                    InsightItem(
                        title=entry.get("title"),
                        url=entry.get("url"),
                        score=entry.get("score"),
                        tags=[entry.get("label")] if entry.get("label") else None,
                        citations=citations or None,
                    )
                )

        elif task == "jobs":
            insights = {"match_summary": ai_result.get("match_summary") or ""}
            for m in ai_result.get("matches") or []:
                citations = []
                if m.get("url"):
                    citations.append(Citation(title=m.get("title"), url=m.get("url")))
                items.append(
                    InsightItem(
                        title=m.get("title"),
                        url=m.get("url"),
                        score=m.get("score"),
                        citations=citations or None,
                    )
                )

        elif task == "prices":
            trend = ai_result.get("trend") or {}
            insights = {"trend": trend, "trend_summary": ai_result.get("trend_summary") or ""}

            # Present the raw time-series points as items.
            limit = getattr(request, "limit", 10)
            for d in raw_documents[:limit]:
                price = (d.metadata or {}).get("price")
                items.append(
                    InsightItem(
                        title=f"{getattr(request, 'asset_symbol', None) or getattr(request, 'topic', None) or 'price'}",
                        text=str(price) if price is not None else (d.text[:2000] if d.text else ""),
                        url=d.url,
                        timestamp=d.timestamp,
                        citations=[Citation(url=d.url)] if d.url else None,
                        score=price if isinstance(price, (int, float)) else None,
                    )
                )
        else:
            insights = {"message": f"Unsupported task: {task}"}

        return UnifiedResponse(task=task, query=query, items=items, insights=insights, debug=debug)

