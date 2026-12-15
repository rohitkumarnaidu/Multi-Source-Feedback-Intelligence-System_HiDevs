"""SQLAlchemy models. Schema per requirements.md §6.

feedback 1—1 sentiment_result, feedback N—M issue via feedback_issue.
Unique (source, external_id, app_id) gives idempotent ingestion/dedupe.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        UniqueConstraint("source", "external_id", "app_id", name="uq_feedback_source_ext_app"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), index=True)  # play | appstore | csv
    external_id: Mapped[str] = mapped_column(String(128), index=True)
    app_id: Mapped[str] = mapped_column(String(128), default="", index=True)
    author: Mapped[str] = mapped_column(String(128), default="", nullable=True)
    rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    title: Mapped[str] = mapped_column(String(512), default="", nullable=True)
    text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=True)
    url: Mapped[str] = mapped_column(String(1024), default="", nullable=True)
    raw_json: Mapped[str] = mapped_column(Text, default="", nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    sentiment: Mapped["SentimentResult | None"] = relationship(
        back_populates="feedback", uselist=False, cascade="all, delete-orphan"
    )
    issue_links: Mapped[list["FeedbackIssue"]] = relationship(
        back_populates="feedback", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id, "source": self.source, "external_id": self.external_id,
            "app_id": self.app_id, "author": self.author or "", "rating": self.rating,
            "title": self.title or "", "text": self.text,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "language": self.language or "en", "url": self.url or "",
            "sentiment": self.sentiment.label if self.sentiment else None,
            "sentiment_score": self.sentiment.score if self.sentiment else None,
            "confidence": self.sentiment.confidence if self.sentiment else None,
        }


class SentimentResult(Base):
    __tablename__ = "sentiment_result"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feedback_id: Mapped[int] = mapped_column(
        ForeignKey("feedback.id", ondelete="CASCADE"), unique=True, index=True
    )
    label: Mapped[str] = mapped_column(String(16), index=True)  # positive|neutral|negative
    score: Mapped[float] = mapped_column(Float)  # VADER compound, -1..1
    confidence: Mapped[float] = mapped_column(Float)  # 0..1, derived — see analysis/sentiment.py
    model: Mapped[str] = mapped_column(String(64), default="vaderSentiment")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    feedback: Mapped[Feedback] = relationship(back_populates="sentiment")


class Issue(Base):
    __tablename__ = "issue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(32), default="complaint")  # bug|feature_request|complaint|praise
    keywords: Mapped[str] = mapped_column(Text, default="")
    first_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    links: Mapped[list["FeedbackIssue"]] = relationship(back_populates="issue")


class FeedbackIssue(Base):
    __tablename__ = "feedback_issue"
    __table_args__ = (UniqueConstraint("feedback_id", "issue_id", name="uq_feedback_issue"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), index=True)
    issue_id: Mapped[int] = mapped_column(ForeignKey("issue.id", ondelete="CASCADE"), index=True)
    relevance_score: Mapped[float] = mapped_column(Float, default=1.0)

    feedback: Mapped[Feedback] = relationship(back_populates="issue_links")
    issue: Mapped[Issue] = relationship(back_populates="links")


class IngestionRun(Base):
    __tablename__ = "ingestion_run"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched: Mapped[int] = mapped_column(Integer, default=0)
    inserted: Mapped[int] = mapped_column(Integer, default=0)
    skipped: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="running")  # running|success|failed|partial
    message: Mapped[str] = mapped_column(Text, default="", nullable=True)
