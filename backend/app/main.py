from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router as api_router


def create_app() -> FastAPI:
    app = FastAPI(title="AI Data Engine", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    return app


app = create_app()


@app.on_event("startup")
async def _startup() -> None:
    # Preload model artifacts to reduce first-request latency.
    # This will block startup until models are cached.
    try:
        from backend.app.layers.ai.registry import preload_all

        preload_all()
    except Exception:
        # Keep service up even if model download fails.
        # Formatter endpoints will surface errors in `debug` fields.
        pass

