"""
Application settings — loaded from .env file.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Locate .env at project root
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # ── Groq LLM ──────────────────────────────────────────────
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # ── NER Models ────────────────────────────────────────────
    DEBERTA_MODEL: str = "Isotonic/deberta-v3-base_finetuned_ai4privacy_v2"
    SPACY_MODEL: str = "en_core_web_sm"

    # ── Server ────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = str(_ENV_PATH)
        env_file_encoding = "utf-8"


# Singleton — import this everywhere
settings = Settings()
