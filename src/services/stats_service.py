"""Read-side statistics shared by API, dashboard and PDF (single source of truth)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from src.analysis.prioritisation import IssueStats, make_issue_stats, rank_issues
from src.analysis.trends import compare_periods, daily_series, period_stats, split_periods
from src.db.models import Feedback, FeedbackIssue, Issue, SentimentResult


def _filtered_query(start=None, end=None, source=None, sentiment=None):
    stmt = select(Feedback).options(joinedload(Feedback.sentiment))
    if start:
        stmt = stmt.where(Feedback.created_at >= start)
    if end:
        stmt = stmt.where(Feedback.created_at < end)
    if source:
        stmt = stmt.where(Feedback.source == source)
    if sentiment:
        stmt = stmt.join(SentimentResult, SentimentResult.feedback_id == Feedback.id).where(
            SentimentResult.label == sentiment)
    return stmt


def list_feedbacks(session: Session, *, start=None, end=None, source=None, sentiment=None,
                   search=None, limit: int = 100, offset: int = 0) -> list[dict]:
    stmt = _filtered_query(start, end, source, sentiment)
    if search:
        stmt = stmt.where(Feedback.text.ilike(f"%{search}%"))
    stmt = stmt.order_by(Feedback.created_at.desc()).limit(limit).offset(offset)
    return [fb.to_dict() for fb in session.scalars(stmt).unique().all()]


def get_feedback(session: Session, feedback_id: int) -> dict | None:
    """Single feedback by id (with sentiment/confidence), or None if missing."""
    fb = session.get(Feedback, feedback_id)
    return fb.to_dict() if fb is not None else None


def _item_dicts(session: Session, **filters) -> list[dict]:
    rows = list_feedbacks(session, limit=100_000, **filters)
    return [{"created_at": r["created_at"], "label": r["sentiment"], "score": r["sentiment_score"],
             "rating": r["rating"], "text": r["text"], "source": r["source"]} for r in rows]


def get_summary(session: Session, *, start=None, end=None, source=None, sentiment=None) -> dict:
    items = _item_dicts(session, start=start, end=end, source=source, sentiment=sentiment)
    base = period_stats(items)
    by_source: dict[str, dict] = {}
    for src in {i["source"] for i in items}:
        by_source[src] = period_stats([i for i in items if i["source"] == src])
    return {
        "total": base["count"], "avg_score": base["avg_score"],
        "pct_positive": base["pct_positive"], "pct_neutral": round(100 - base["pct_positive"] - base["pct_negative"], 1),
        "pct_negative": base["pct_negative"], "avg_rating": base["avg_rating"],
        "by_source": by_source,
        "start": start.isoformat() if start else None, "end": end.isoformat() if end else None,
    }


def get_trends(session: Session, *, source=None, days: int = 7, end: datetime | None = None) -> dict:
    end = end or datetime.now(timezone.utc)
    items = _item_dicts(session, source=source)
    current, previous = split_periods(items, end, days=days)
    comparison = compare_periods(current, previous)
    return {
        "daily": daily_series(items),
        "comparison": comparison,
        "period_days": days,
        "end": end.isoformat(),
    }


def get_top_issues(session: Session, *, start=None, end=None, source=None, limit: int = 10) -> list[IssueStats]:
    stmt = (
        select(Issue, Feedback, SentimentResult)
        .join(FeedbackIssue, FeedbackIssue.issue_id == Issue.id)
        .join(Feedback, Feedback.id == FeedbackIssue.feedback_id)
        .join(SentimentResult, SentimentResult.feedback_id == Feedback.id, isouter=True)
    )
    if start:
        stmt = stmt.where(Feedback.created_at >= start)
    if end:
        stmt = stmt.where(Feedback.created_at < end)
    if source:
        stmt = stmt.where(Feedback.source == source)

    grouped: dict[str, dict] = {}
    for issue, fb, sent in session.execute(stmt).all():
        g = grouped.setdefault(issue.name, {"category": issue.category, "items": []})
        g["items"].append({
            "label": sent.label if sent else None,
            "score": sent.score if sent else 0.0,
            "rating": fb.rating, "text": fb.text,
        })
    stats = [make_issue_stats(name, g["category"], g["items"]) for name, g in grouped.items()]
    return rank_issues(stats)[:limit]


def count_feedback(session: Session) -> int:
    return session.scalar(select(func.count(Feedback.id))) or 0
