"""Google Play Store fetcher via google-play-scraper (keyless, unofficial).

`parse_play_reviews` is pure (raw scraper dicts -> FeedbackRecord) so it is
unit-tested on saved fixtures without any network.
"""
from __future__ import annotations

from datetime import datetime, timezone

from src.fetchers.base import FeedbackRecord, with_retries
from src.logging_setup import get_logger

logger = get_logger("fetchers.play_store")


def _to_dt(value) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    # scraper returns datetime normally; tolerate ISO strings too
    return datetime.fromisoformat(str(value)).replace(tzinfo=timezone.utc)


def parse_play_reviews(raw_reviews: list[dict], app_id: str) -> list[FeedbackRecord]:
    records: list[FeedbackRecord] = []
    for r in raw_reviews or []:
        text = (r.get("content") or "").strip()
        if not text:
            continue
        records.append(FeedbackRecord(
            source="play",
            external_id=str(r.get("reviewId") or f"{app_id}-{len(records)}"),
            text=text,
            created_at=_to_dt(r.get("at") or datetime.now(timezone.utc)),
            app_id=app_id,
            author=r.get("userName") or "",
            rating=float(r["score"]) if r.get("score") is not None else None,
            title="",
            url="",
            raw=r,
        ))
    return records


def fetch_play_reviews(package_id: str, *, count: int = 200, lang: str = "en",
                       country: str = "us") -> list[FeedbackRecord]:
    """Live fetch. Raises on failure (after retries) — caller logs the run."""
    from google_play_scraper import reviews as _gp_reviews  # deferred import

    def _call():
        # Newer google-play-scraper wants the Sort enum (int breaks: 'int' object
        # has no attribute 'value'); fall back to int 2 on older versions.
        try:
            from google_play_scraper import Sort

            sort = Sort.NEWEST
        except Exception:
            sort = 2  # type: ignore[assignment]
        result, _continuation = _gp_reviews(
            package_id, lang=lang, country=country, count=count, sort=sort,
        )
        return result

    result = with_retries(_call, attempts=3, base_delay=2.0, what=f"Play fetch for {package_id}")
    logger.info("Play: fetched %d raw reviews for %s", len(result), package_id)
    return parse_play_reviews(result, package_id)
