"""Central configuration. All settings come from environment variables
(see .env.example); no secrets live in code. No API keys are required
for the MVP sources (Play scraping + App Store RSS are keyless)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _get_bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes"}


@dataclass
class Settings:
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./feedback.db")
    )
    # Public demo app defaults: Spotify. Override via env for any other app.
    play_package_id: str = field(default_factory=lambda: os.getenv("PLAY_PACKAGE_ID", "com.spotify.music"))
    appstore_app_id: str = field(default_factory=lambda: os.getenv("APPSTORE_APP_ID", "324684580"))
    appstore_country: str = field(default_factory=lambda: os.getenv("APPSTORE_COUNTRY", "us"))
    play_lang: str = field(default_factory=lambda: os.getenv("PLAY_LANG", "en"))
    play_country: str = field(default_factory=lambda: os.getenv("PLAY_COUNTRY", "us"))
    play_count: int = field(default_factory=lambda: int(os.getenv("PLAY_COUNT", "200")))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    sample_csv_path: Path = BASE_DIR / "data" / "sample" / "sample_reviews.csv"
    # Sentiment thresholds (VADER convention)
    sentiment_pos_threshold: float = 0.05
    sentiment_neg_threshold: float = -0.05
    _unused_bool: bool = field(default_factory=lambda: _get_bool("UNUSED", False), repr=False)


def get_settings() -> Settings:
    return Settings()
