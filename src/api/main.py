"""FastAPI application. Swagger UI at /docs (OpenAPI deliverable).

Factory pattern `create_app(session_factory=...)` lets tests inject an
in-memory/temp DB session factory.
"""
from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.config import get_settings
from src.db.base import Base
from src.db.session import make_session_factory
from src.logging_setup import get_logger, setup_logging
from src.services.analysis_service import analyse_pending
from src.services.ingestion_service import ingest_records, run_ingestion
from src.services.stats_service import count_feedback, get_feedback, get_summary, get_top_issues, get_trends, list_feedbacks

logger = get_logger("api")


class FeedbackOut(BaseModel):
    id: int
    source: str
    external_id: str
    app_id: str = ""
    author: str = ""
    rating: float | None = None
    title: str = ""
    text: str
    created_at: str | None = None
    sentiment: str | None = None
    sentiment_score: float | None = None
    confidence: float | None = None


class IssueOut(BaseModel):
    name: str
    category: str
    count: int
    negative_count: int
    positive_count: int
    avg_sentiment: float
    avg_rating: float | None = None
    neg_ratio: float
    priority_score: float
    priority: str
    examples: list[str] = Field(default_factory=list)


class IngestRequest(BaseModel):
    package_id: str | None = None
    appstore_id: str | None = None
    country: str | None = None
    count: int | None = None


def _ensure_tables(session_factory) -> None:
    """Create tables if missing so a fresh DB (e.g. new Docker container)
    works without first running the CLI/dashboard. Idempotent."""
    session = session_factory()
    try:
        Base.metadata.create_all(session.get_bind())
    finally:
        session.close()


def create_app(session_factory=None) -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)
    if session_factory is None:
        session_factory, _engine = make_session_factory()
    _ensure_tables(session_factory)

    app = FastAPI(
        title="Multi-Source Feedback Intelligence API",
        description=("Aggregates Google Play + App Store + CSV feedback, analyses sentiment, "
                     "trends and prioritised issues. Demo app: Spotify (configurable via env)."),
        version="1.0.0",
    )
    app.state.session_factory = session_factory
    app.state.settings = settings

    def get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    @app.get("/health", tags=["system"])
    def health(db: Session = Depends(get_db)):
        return {"status": "ok", "feedback_count": count_feedback(db)}

    @app.get("/feedbacks", response_model=list[FeedbackOut], tags=["feedback"])
    def feedbacks(start: datetime | None = None, end: datetime | None = None,
                  source: str | None = None, sentiment: str | None = None,
                  search: str | None = None, limit: int = Query(100, ge=1, le=1000),
                  offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
        return list_feedbacks(db, start=start, end=end, source=source, sentiment=sentiment,
                              search=search, limit=limit, offset=offset)

    @app.get("/feedbacks/{feedback_id}", response_model=FeedbackOut, tags=["feedback"])
    def feedback_detail(feedback_id: int, db: Session = Depends(get_db)):
        fb = get_feedback(db, feedback_id)
        if fb is None:
            raise HTTPException(status_code=404, detail="Feedback not found.")
        return fb

    @app.get("/stats/summary", tags=["stats"])
    def summary(start: datetime | None = None, end: datetime | None = None,
                source: str | None = None, sentiment: str | None = None, db: Session = Depends(get_db)):
        return get_summary(db, start=start, end=end, source=source, sentiment=sentiment)

    @app.get("/trends", tags=["stats"])
    def trends(source: str | None = None, days: int = Query(7, ge=1, le=90),
               end: datetime | None = None, db: Session = Depends(get_db)):
        result = get_trends(db, source=source, days=days, end=end or datetime.now(timezone.utc))
        # JSON-safe daily dates
        result["daily"] = [{**d, "date": d["date"].isoformat()} for d in result["daily"]]
        return result

    @app.get("/issues", response_model=list[IssueOut], tags=["issues"])
    def issues(start: datetime | None = None, end: datetime | None = None,
               source: str | None = None, limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
        return [i.__dict__ for i in get_top_issues(db, start=start, end=end, source=source, limit=limit)]

    @app.get("/issues/top", response_model=IssueOut, tags=["issues"])
    def top_issue(db: Session = Depends(get_db)):
        top = get_top_issues(db, limit=1)
        if not top:
            raise HTTPException(status_code=404, detail="No issues in database yet — run an ingestion first.")
        return top[0].__dict__

    @app.post("/ingest/play", tags=["ingestion"])
    def ingest_play(payload: IngestRequest | None = None, db: Session = Depends(get_db)):
        from src.fetchers.play_store import fetch_play_reviews
        payload = payload or IngestRequest()
        run = run_ingestion(db, "play", lambda: fetch_play_reviews(
            payload.package_id or settings.play_package_id,
            count=payload.count or settings.play_count,
            lang=settings.play_lang, country=settings.play_country))
        analyse_pending(db)
        return {"status": run.status, "fetched": run.fetched, "inserted": run.inserted,
                "skipped": run.skipped, "message": run.message or ""}

    @app.post("/ingest/appstore", tags=["ingestion"])
    def ingest_appstore(payload: IngestRequest | None = None, db: Session = Depends(get_db)):
        from src.fetchers.app_store import fetch_appstore_reviews
        payload = payload or IngestRequest()
        run = run_ingestion(db, "appstore", lambda: fetch_appstore_reviews(
            payload.appstore_id or settings.appstore_app_id,
            country=payload.country or settings.appstore_country))
        analyse_pending(db)
        return {"status": run.status, "fetched": run.fetched, "inserted": run.inserted,
                "skipped": run.skipped, "message": run.message or ""}

    @app.post("/ingest/csv", tags=["ingestion"])
    async def ingest_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
        from src.fetchers.csv_importer import parse_csv_text
        raw = (await file.read()).decode("utf-8-sig")
        try:
            records, errors = parse_csv_text(raw)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        run = ingest_records(db, records, "csv")
        analyse_pending(db)
        return {"status": run.status, "fetched": run.fetched, "inserted": run.inserted,
                "skipped": run.skipped, "row_errors": errors}

    @app.post("/ingest/sample-data", tags=["ingestion"])
    def ingest_sample(db: Session = Depends(get_db)):
        from src.fetchers.csv_importer import import_csv_file
        if not settings.sample_csv_path.exists():
            raise HTTPException(status_code=404, detail="Sample CSV not found; run scripts/generate_sample_data.py first.")
        records, errors = import_csv_file(settings.sample_csv_path)
        run = ingest_records(db, records, "csv")
        analyse_pending(db)
        return {"status": run.status, "fetched": run.fetched, "inserted": run.inserted,
                "skipped": run.skipped, "row_errors": errors}

    @app.get("/reports/weekly", tags=["reports"])
    def weekly_report(days: int = Query(7, ge=1, le=90), source: str | None = None,
                      db: Session = Depends(get_db)):
        from src.reporting.pdf_report import generate_weekly_report_bytes
        try:
            buf: BytesIO = generate_weekly_report_bytes(
                session=db, days=days, source=source,
                app_label=settings.play_package_id, end=datetime.now(timezone.utc))
        except Exception as exc:  # noqa: BLE001
            logger.exception("PDF generation failed")
            raise HTTPException(status_code=500, detail=f"Report generation failed: {exc}") from exc
        filename = f"weekly_report_{settings.play_package_id}_{days}d.pdf"
        return StreamingResponse(buf, media_type="application/pdf",
                                 headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    return app


app = create_app()
