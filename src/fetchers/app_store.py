"""Apple App Store fetcher via the public customer-reviews RSS/JSON feed.

Feed (keyless, region-specific, ~50 most recent per page):
  https://itunes.apple.com/<country>/rss/customerreviews/id=<app_id>/sortby=mostrecent/json
`parse_appstore_feed` is pure and unit-tested on a saved fixture dict.
"""
from __future__ import annotations

from datetime import datetime, timezone

import requests

from src.fetchers.base import FeedbackRecord, with_retries
from src.logging_setup import get_logger

logger = get_logger("fetchers.app_store")

FEED_URL = "https://itunes.apple.com/{country}/rss/customerreviews/id={app_id}/sortby=mostrecent/json"


def _label(node) -> str:
    if isinstance(node, dict):
        return str(node.get("label", "") or "")
    return str(node or "")


def _parse_dt(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return datetime.now(timezone.utc)


def parse_appstore_feed(data: dict, app_id: str) -> list[FeedbackRecord]:
    entries = ((data or {}).get("feed") or {}).get("entry") or []
    if isinstance(entries, dict):  # single-review feed returns a dict, not a list
        entries = [entries]
    records: list[FeedbackRecord] = []
    for i, e in enumerate(entries):
        text = _label(e.get("content")).strip()
        if not text:
            continue  # first entry is usually app metadata, no content -> skipped
        ext_id = _label((e.get("id") or {}))
        rating_raw = _label(e.get("im:rating"))
        records.append(FeedbackRecord(
            source="appstore",
            external_id=ext_id or f"{app_id}-{i}",
            text=text,
            created_at=_parse_dt(_label(e.get("updated")) or _label(e.get("im:releaseDate"))),
            app_id=app_id,
            author=_label((e.get("author") or {}).get("name")),
            rating=float(rating_raw) if rating_raw else None,
            title=_label(e.get("title")),
            url=_label(((e.get("link") or {}).get("attributes") or {}).get("href") if isinstance(e.get("link"), dict) else ""),
            raw=e,
        ))
    return records


def fetch_appstore_reviews(app_id: str, *, country: str = "us", timeout: int = 20) -> list[FeedbackRecord]:
    url = FEED_URL.format(country=country, app_id=app_id)

    def _call():
        resp = requests.get(url, timeout=timeout, headers={"User-Agent": "FeedbackIntelligence/1.0"})
        resp.raise_for_status()
        return resp.json()

    data = with_retries(_call, attempts=3, base_delay=2.0, what=f"App Store RSS for {app_id}")
    records = parse_appstore_feed(data, app_id)
    logger.info("App Store: parsed %d reviews for app %s (%s)", len(records), app_id, country)
    return records
