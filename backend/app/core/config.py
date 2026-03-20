from __future__ import annotations

import os
from pathlib import Path


class Settings:
    """
    Minimal config loader for early scaffolding.

    Later we will add `python-dotenv` and stricter validation once dependencies are in place.
    """

    HF_TOKEN: str | None = os.getenv("HF_TOKEN")


def _load_dotenv() -> None:
    # `backend/app/core/config.py` -> project root is 3 levels up.
    project_root = Path(__file__).resolve().parents[3]
    env_path = project_root / ".env"
    try:
        from dotenv import load_dotenv  # type: ignore

        if env_path.exists():
            load_dotenv(str(env_path), override=False)
    except Exception:
        # If python-dotenv isn't installed yet, allow the app to start using raw env vars.
        pass


_load_dotenv()
settings = Settings()


