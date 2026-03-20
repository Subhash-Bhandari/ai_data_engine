from __future__ import annotations

from typing import Any, Optional


_news_summarizer_pipeline: Any = None
_sentiment_pipeline: Any = None
_embedding_model: Any = None


def get_news_summarizer():
    global _news_summarizer_pipeline
    if _news_summarizer_pipeline is None:
        from transformers import pipeline

        # Smaller distil model for faster local iteration.
        _news_summarizer_pipeline = pipeline(
            "summarization", model="sshleifer/distilbart-cnn-12-6", device=-1
        )
    return _news_summarizer_pipeline


def get_sentiment_pipeline():
    global _sentiment_pipeline
    if _sentiment_pipeline is None:
        from transformers import pipeline

        _sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model="cardiffnlp/twitter-roberta-base-sentiment-latest",
            device=-1,
        )
    return _sentiment_pipeline


def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer

        _embedding_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _embedding_model


def preload_all() -> None:
    """
    Synchronous preload of model artifacts.
    Called from FastAPI startup so first request latency stays low.
    """
    get_news_summarizer()
    get_sentiment_pipeline()
    get_embedding_model()

