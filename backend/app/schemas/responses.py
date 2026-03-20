from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Citation(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None
    timestamp: Optional[str] = None


class InsightItem(BaseModel):
    # Scraper-normalized fields (best-effort).
    title: Optional[str] = None
    text: Optional[str] = None
    url: Optional[str] = None
    timestamp: Optional[str] = None

    # Task-specific highlights/classifications.
    tags: Optional[List[str]] = None
    score: Optional[float] = None

    # If AI produced statements that should be attributed.
    citations: Optional[List[Citation]] = Field(default=None)


class UnifiedResponse(BaseModel):
    task: str
    query: Optional[str] = None
    items: List[InsightItem] = Field(default_factory=list)
    insights: Dict[str, Any] = Field(default_factory=dict)
    debug: Dict[str, Any] = Field(default_factory=dict)

