from __future__ import annotations

from typing import Any, Dict, List, Optional, Type, Union

from pydantic import BaseModel

from backend.app.schemas.requests import (
    JobsAggregateRequest,
    NewsSummarizeRequest,
    PriceTrackRequest,
    SentimentAnalyzeRequest,
    TaskType,
)
from backend.app.schemas.responses import InsightItem, UnifiedResponse


class QueryRouter:
    """
    Orchestrates scraper -> AI -> formatter.

    This is a scaffold; concrete scrapers/AI pipelines/formatters are added
    as separate to-do items.
    """

    def _request_model_for(self, task: TaskType) -> Type[BaseModel]:
        if task == TaskType.news:
            return NewsSummarizeRequest
        if task == TaskType.sentiment:
            return SentimentAnalyzeRequest
        if task == TaskType.jobs:
            return JobsAggregateRequest
        if task == TaskType.prices:
            return PriceTrackRequest
        raise ValueError(f"Unsupported task: {task}")

    async def handle(
        self, task: Union[str, TaskType], payload: Union[BaseModel, Dict[str, Any]]
    ) -> UnifiedResponse:
        task_type = TaskType(task)
        request_model = self._request_model_for(task_type)

        if isinstance(payload, request_model):
            request = payload
        else:
            request = request_model.model_validate(payload)

        # Best-effort orchestration: if a layer isn't implemented yet,
        # we still return a consistent response shape.
        raw_documents: List[Any] = []
        ai_result: Dict[str, Any] = {}
        debug: Dict[str, Any] = {"stage": "start"}

        try:
            debug["stage"] = "scraper"
            if task_type == TaskType.news:
                from backend.app.layers.scraping.news_scraper import NewsScraper

                raw_documents = await NewsScraper().fetch(request)  # type: ignore[arg-type]
            elif task_type == TaskType.sentiment:
                from backend.app.layers.scraping.reviews_scraper import ReviewsScraper

                raw_documents = await ReviewsScraper().fetch(request)  # type: ignore[arg-type]
            elif task_type == TaskType.jobs:
                from backend.app.layers.scraping.jobs_scraper import JobsScraper

                raw_documents = await JobsScraper().fetch(request)  # type: ignore[arg-type]
            elif task_type == TaskType.prices:
                from backend.app.layers.scraping.price_scraper import PriceScraper

                raw_documents = await PriceScraper().fetch(request)  # type: ignore[arg-type]
        except Exception as e:
            debug["scraper_error"] = repr(e)

        try:
            debug["stage"] = "ai"
            if task_type == TaskType.news:
                from backend.app.layers.ai.summarizer import NewsSummarizerAI

                ai_result = await NewsSummarizerAI().run(raw_documents, request)  # type: ignore[arg-type]
            elif task_type == TaskType.sentiment:
                from backend.app.layers.ai.sentiment import SentimentAnalyzerAI

                ai_result = await SentimentAnalyzerAI().run(raw_documents, request)  # type: ignore[arg-type]
            elif task_type == TaskType.jobs:
                from backend.app.layers.ai.job_matcher import JobAggregatorAI

                ai_result = await JobAggregatorAI().run(raw_documents, request)  # type: ignore[arg-type]
            elif task_type == TaskType.prices:
                from backend.app.layers.ai.price_trend import PriceTrendAI

                ai_result = await PriceTrendAI().run(raw_documents, request)  # type: ignore[arg-type]
        except Exception as e:
            debug["ai_error"] = repr(e)

        try:
            debug["stage"] = "format"
            from backend.app.layers.formatters.response_formatter import ResponseFormatter

            response = await ResponseFormatter().format(
                # Pass plain task key ("news"/"jobs"/...) to the formatter.
                task=task_type.value,
                request=request,
                raw_documents=raw_documents,
                ai_result=ai_result,
            )
            return response
        except Exception as e:
            debug["formatter_error"] = repr(e)

        # Fallback formatting for when layers are not implemented yet.
        query: Optional[str] = None
        if hasattr(request, "query") and getattr(request, "query"):
            query = getattr(request, "query")
        elif hasattr(request, "topic") and getattr(request, "topic"):
            query = getattr(request, "topic")
        elif hasattr(request, "asset_symbol") and getattr(request, "asset_symbol"):
            query = getattr(request, "asset_symbol")
        else:
            query = str(request)

        fallback_items: List[InsightItem] = []
        return UnifiedResponse(
            task=task_type.value,
            query=query,
            items=fallback_items,
            insights={
                "message": "Pipeline scaffold is in place. Next: implement scrapers/AI/formatter layers."
            },
            debug=debug,
        )

