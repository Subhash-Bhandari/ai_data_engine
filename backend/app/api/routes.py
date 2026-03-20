from typing import Any, Dict

from fastapi import APIRouter
from fastapi import Body

from backend.app.schemas.requests import (
    JobsAggregateRequest,
    NewsSummarizeRequest,
    PriceTrackRequest,
    SentimentAnalyzeRequest,
)
from backend.app.schemas.responses import UnifiedResponse

from backend.app.router.query_router import QueryRouter


router = APIRouter(prefix="/api", tags=["api"])
query_router = QueryRouter()


@router.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


async def _handle(task: str, payload: Any) -> UnifiedResponse:
    return await query_router.handle(task=task, payload=payload)


@router.post("/news/summarize", response_model=UnifiedResponse)
async def news_summarize(payload: NewsSummarizeRequest = Body(...)) -> UnifiedResponse:
    return await _handle("news", payload)


@router.post("/sentiment/analyze", response_model=UnifiedResponse)
async def sentiment_analyze(
    payload: SentimentAnalyzeRequest = Body(...),
) -> UnifiedResponse:
    return await _handle("sentiment", payload)


@router.post("/jobs/aggregate", response_model=UnifiedResponse)
async def jobs_aggregate(payload: JobsAggregateRequest = Body(...)) -> UnifiedResponse:
    return await _handle("jobs", payload)


@router.post("/prices/track", response_model=UnifiedResponse)
async def prices_track(payload: PriceTrackRequest = Body(...)) -> UnifiedResponse:
    return await _handle("prices", payload)

