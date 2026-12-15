"""Ingestion: fetcher -> normalise -> dedupe -> save, with an ingestion_run log.

One source failing must never block the others: ingest_records() is the
testable core; run_ingestion() wraps a live fetcher call and records failures.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import Feedback, IngestionRun
from src.fetchers.base import FeedbackRecord
from src.logging_setup import get_logger

logger = get_logger("services.ingestion")


def _save_run(session: Session, run: IngestionRun) -> IngestionRun:
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def ingest_records(session: Session, records: list[FeedbackRecord], source_label: str) -> IngestionRun:
    run = IngestionRun(source=source_label, started_at=datetime.now(timezone.utc),
                       fetched=len(records), status="success")
    session.add(run)
    session.flush()
    inserted = skipped = 0
    for rec in records:
        exists = session.scalar(
            select(Feedback.id).where(
                Feedback.source == rec.source,
                Feedback.external_id == rec.external_id,
                Feedback.app_id == rec.app_id,
            )
        )
        if exists is not None:
            skipped += 1
            continue
        session.add(Feedback(
            source=rec.source, external_id=rec.external_id, app_id=rec.app_id,
            author=rec.author, rating=rec.rating, title=rec.title, text=rec.text,
            created_at=rec.created_at, language=rec.language, url=rec.url,
            raw_json=rec.to_dict().get("raw_json", ""),
        ))
        inserted += 1
    run.inserted, run.skipped = inserted, skipped
    run.finished_at = datetime.now(timezone.utc)
    session.commit()
    logger.info("ingest[%s]: fetched=%d inserted=%d skipped(dup)=%d", source_label, len(records), inserted, skipped)
    return run


def run_ingestion(session: Session, source_label: str, fetch_fn) -> IngestionRun:
    """Run a fetcher callable; on exception record a failed/partial run and re-raise
    as (run, None) style is avoided — instead returns the failed run so callers/API
    can report it without crashing the whole app."""
    try:
        records = fetch_fn()
    except Exception as exc:  # noqa: BLE001 - recorded, surfaced to caller as a failed run
        logger.exception("ingestion[%s] failed: %s", source_label, exc)
        run = IngestionRun(source=source_label, started_at=datetime.now(timezone.utc),
                           status="failed", errors=1, message=str(exc),
                           finished_at=datetime.now(timezone.utc))
        return _save_run(session, run)
    run = ingest_records(session, records, source_label)
    return run
