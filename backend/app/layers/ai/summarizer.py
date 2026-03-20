from __future__ import annotations

from typing import Any, Dict, List

from backend.app.layers.ai.base import AIBase
from backend.app.layers.ai.registry import get_news_summarizer
from backend.app.layers.scraping.base import RawDocument
from backend.app.schemas.requests import NewsSummarizeRequest


class NewsSummarizerAI(AIBase):
    async def run(self, raw_documents: List[RawDocument], request: NewsSummarizeRequest) -> Dict[str, Any]:
        docs = [d for d in raw_documents if getattr(d, "text", "").strip()]
        if not docs:
            return {"summary": "", "source_count": 0, "used": []}

        # Summarization pipelines have input-size limits; keep it compact.
        joined = "\n\n".join([d.text for d in docs[:3]])
        joined = joined[:6000]

        summarizer = get_news_summarizer()
        out = summarizer(
            joined,
            max_length=140,
            min_length=35,
            do_sample=False,
        )[0]

        summary = out.get("summary_text") or out.get("generated_text") or ""
        used = [{"title": d.title, "url": d.url} for d in docs[:3]]
        return {"summary": summary, "source_count": len(docs), "used": used}

