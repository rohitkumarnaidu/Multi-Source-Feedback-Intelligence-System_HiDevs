"""CSV survey-export importer.

Survey tools name columns differently, so headers are matched against alias
lists (case/space-insensitive). Bad rows never abort the import: they are
collected into the returned error list with the row number and reason.
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

from src.fetchers.base import FeedbackRecord
from src.logging_setup import get_logger

logger = get_logger("fetchers.csv_importer")

ALIASES = {
    "external_id": ["external_id", "review_id", "id", "response_id"],
    "text": ["text", "content", "review", "feedback", "comment", "answer", "response", "message"],
    "title": ["title", "summary", "subject"],
    "rating": ["rating", "stars", "score", "star_rating"],
    "author": ["author", "user", "user_name", "username", "name", "email"],
    "date": ["date", "created_at", "review_date", "timestamp", "submitted_at", "updated"],
    "app_id": ["app_id", "app", "package", "product"],
    "source": ["source", "channel", "platform"],
}


def _norm(header: str) -> str:
    return header.strip().lower().replace(" ", "_").replace("-", "_")


def _column_map(fieldnames: list[str]) -> dict[str, str]:
    by_norm = {_norm(f): f for f in fieldnames if f}
    mapping: dict[str, str] = {}
    for field, aliases in ALIASES.items():
        for alias in aliases:
            if alias in by_norm:
                mapping[field] = by_norm[alias]
                break
    return mapping


def _parse_date(value: str) -> datetime:
    value = (value or "").strip()
    if not value:
        return datetime.now(timezone.utc)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def parse_csv_text(text: str, *, default_source: str = "csv", default_app_id: str = "csv-import") -> tuple[list[FeedbackRecord], list[str]]:
    """Parse CSV content. Returns (records, row_errors). Raises ValueError
    only if a required column (text or date) cannot be found at all."""
    reader = csv.DictReader(StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")
    col = _column_map(reader.fieldnames)
    if "text" not in col:
        raise ValueError(f"CSV must contain a text/content/feedback column; found: {reader.fieldnames}")

    records: list[FeedbackRecord] = []
    errors: list[str] = []
    for row_no, row in enumerate(reader, start=2):
        def get(field_name: str, default: str = "") -> str:
            key = col.get(field_name)
            return str(row.get(key) or "").strip() if key else default

        body = get("text")
        if not body:
            errors.append(f"row {row_no}: empty text, skipped")
            continue
        try:
            created = _parse_date(get("date"))
        except Exception:
            errors.append(f"row {row_no}: unparsable date {get('date')!r}, skipped")
            continue
        rating_raw = get("rating")
        try:
            rating = float(rating_raw) if rating_raw else None
        except ValueError:
            errors.append(f"row {row_no}: non-numeric rating {rating_raw!r}, imported with rating=None")
            rating = None
        if rating is not None and not (0 <= rating <= 5):
            errors.append(f"row {row_no}: rating {rating} outside 0-5, imported as-is")
        records.append(FeedbackRecord(
            source=(get("source") or default_source).lower(),
            external_id=get("external_id") or f"csv-row-{row_no}-{abs(hash(body)) % 10**8}",
            text=body,
            created_at=created,
            app_id=get("app_id") or default_app_id,
            author=get("author"),
            rating=rating,
            title=get("title"),
            raw={k: str(v) for k, v in row.items() if k},
        ))
    logger.info("CSV import (%s): %d ok, %d row errors", default_source, len(records), len(errors))
    return records, errors


def import_csv_file(path: str | Path, **kwargs) -> tuple[list[FeedbackRecord], list[str]]:
    return parse_csv_text(Path(path).read_text(encoding="utf-8-sig"), **kwargs)
