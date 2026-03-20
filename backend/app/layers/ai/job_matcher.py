from __future__ import annotations

from typing import Any, Dict, List

from sentence_transformers import util

from backend.app.layers.ai.base import AIBase
from backend.app.layers.ai.registry import get_embedding_model, get_news_summarizer
from backend.app.layers.scraping.base import RawDocument
from backend.app.schemas.requests import JobsAggregateRequest


class JobAggregatorAI(AIBase):
    async def run(self, raw_documents: List[RawDocument], request: JobsAggregateRequest) -> Dict[str, Any]:
        docs = [d for d in raw_documents if getattr(d, "text", "").strip()]
        if not docs:
            return {"matches": [], "match_summary": ""}

        model = get_embedding_model()

        query_emb = model.encode(
            request.query,
            convert_to_tensor=True,
            normalize_embeddings=True,
        )

        doc_texts = [d.text[:2000] for d in docs]
        doc_embs = model.encode(doc_texts, convert_to_tensor=True, normalize_embeddings=True)

        cos_scores = util.cos_sim(query_emb, doc_embs)[0].tolist()

        ranked = sorted(
            [
                {"doc": docs[i], "score": float(cos_scores[i])}
                for i in range(len(docs))
            ],
            key=lambda x: x["score"],
            reverse=True,
        )

        top_k = ranked[: max(1, min(request.limit, 10))]
        matches = [
            {
                "title": x["doc"].title,
                "url": x["doc"].url,
                "score": x["score"],
            }
            for x in top_k
        ]

        # Lightweight "matching overview" via summarization of top docs.
        joined = "\n\n".join([x["doc"].text for x in top_k[:3]])[:6000]
        match_summary = ""
        if joined.strip():
            summarizer = get_news_summarizer()
            out = summarizer(joined, max_length=110, min_length=30, do_sample=False)[0]
            match_summary = out.get("summary_text") or out.get("generated_text") or ""

        return {"matches": matches, "match_summary": match_summary, "total_docs": len(docs)}

