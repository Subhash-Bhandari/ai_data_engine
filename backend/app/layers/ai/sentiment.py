from __future__ import annotations

from typing import Any, Dict, List

from backend.app.layers.ai.base import AIBase
from backend.app.layers.ai.registry import get_sentiment_pipeline
from backend.app.layers.scraping.base import RawDocument
from backend.app.schemas.requests import SentimentAnalyzeRequest


class SentimentAnalyzerAI(AIBase):
    async def run(
        self, raw_documents: List[RawDocument], request: SentimentAnalyzeRequest
    ) -> Dict[str, Any]:
        docs = [d for d in raw_documents if getattr(d, "text", "").strip()]
        if not docs:
            return {"sentiment": None, "per_document": [], "counts": {}}

        classifier = get_sentiment_pipeline()

        per_document: List[Dict[str, Any]] = []
        counts: Dict[str, int] = {}

        for doc in docs[: max(1, min(len(docs), request.limit))]:
            text = doc.text[:800]  # keep within typical model limits
            out = classifier(text, truncation=True)[0]
            label = out.get("label")
            score = out.get("score")
            if label:
                counts[label] = counts.get(label, 0) + 1
            per_document.append(
                {
                    "title": doc.title,
                    "url": doc.url,
                    "label": label,
                    "score": score,
                }
            )

        # Choose the most frequent label as the overall signal.
        overall_label = None
        if counts:
            overall_label = max(counts.items(), key=lambda kv: kv[1])[0]

        return {"sentiment": overall_label, "per_document": per_document, "counts": counts}

