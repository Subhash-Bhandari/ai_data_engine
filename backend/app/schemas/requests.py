from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    news = "news"
    sentiment = "sentiment"
    jobs = "jobs"
    prices = "prices"


class NewsSummarizeRequest(BaseModel):
    # Either `query` (topic keyword) or `seed_urls` should be provided.
    query: Optional[str] = Field(default=None, description="Topic/keyword to search for.")
    seed_urls: Optional[list[str]] = Field(default=None, description="Explicit URLs to summarize.")
    limit: int = Field(default=5, ge=1, le=50)
    language: Optional[str] = Field(default="en", description="Preferred output language (optional).")


class SentimentAnalyzeRequest(BaseModel):
    query: Optional[str] = Field(default=None, description="Topic/keyword to analyze sentiment for.")
    seed_urls: Optional[list[str]] = Field(
        default=None, description="Explicit URLs (reviews/tweets/etc.) to analyze."
    )
    limit: int = Field(default=10, ge=1, le=100)


class JobsAggregateRequest(BaseModel):
    query: str = Field(description="Role/skills keyword to match.")
    location: str = Field(default="remote", description="Location filter hint (implementation-dependent).")
    limit: int = Field(default=10, ge=1, le=50)
    seed_urls: Optional[list[str]] = Field(default=None, description="Optional explicit job URLs.")


class PriceTrackRequest(BaseModel):
    # Allow either `topic` or `asset_symbol` from the UI.
    topic: Optional[str] = Field(default=None, description="Generic topic (e.g., 'iPhone', 'BTC').")
    asset_symbol: Optional[str] = Field(default=None, description="Ticker/symbol (e.g., BTC, AAPL).")
    time_range: Literal["1d", "7d", "30d", "90d"] = Field(default="7d", description="Time range hint.")
    limit: int = Field(default=10, ge=1, le=200)
    seed_urls: Optional[list[str]] = Field(default=None, description="Optional explicit price source URLs.")

    def get_symbol_or_topic(self) -> str:
        return self.asset_symbol or self.topic or ""

