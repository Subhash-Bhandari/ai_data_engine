from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from bs4 import BeautifulSoup
from pydantic import BaseModel, Field


class RawDocument(BaseModel):
    """
    Scraper-normalized representation.

    AI layers should treat `text` as the primary input and use `metadata`
    for task-specific signals (timestamps, numeric series, etc.).
    """

    title: Optional[str] = None
    text: str
    url: Optional[str] = None
    timestamp: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BaseScraper(ABC):
    @abstractmethod
    async def fetch(self, request: Any) -> List[RawDocument]:
        raise NotImplementedError


def _clean_whitespace(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


async def fetch_page_text(url: str, *, timeout_ms: int = 30000, max_chars: int = 12000) -> Tuple[str, str, Optional[str]]:
    """
    Headless fetch + best-effort main-text extraction.

    Returns: (title, text, published_timestamp)
    """
    # Import here so the app can still import even if Playwright isn't installed yet.
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        # Allow late-loading content to appear.
        try:
            await page.wait_for_load_state("networkidle", timeout=timeout_ms)
        except Exception:
            pass

        # Prefer main-ish regions for extraction.
        title = await page.title()
        text = ""
        published = None

        locator = page.locator("article, [role='main'], main").first
        if await locator.count() > 0:
            try:
                text = await locator.inner_text()
            except Exception:
                text = ""

        if not text:
            html = await page.content()
            soup = BeautifulSoup(html, "lxml")
            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()
            text = soup.get_text(" ", strip=True)

        # Best-effort published timestamp.
        try:
            meta = page.locator('meta[property="article:published_time"]').first
            if await meta.count() > 0:
                published = await meta.get_attribute("content")
        except Exception:
            published = None

        await browser.close()

    text = _clean_whitespace(text)
    if len(text) > max_chars:
        text = text[:max_chars] + "..."
    return title, text, published

