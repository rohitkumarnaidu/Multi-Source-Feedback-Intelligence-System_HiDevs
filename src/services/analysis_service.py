"""Batch analysis: sentiment for every unanalysed feedback + topic/issue links."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.analysis.sentiment import VaderSentimentAnalyzer
from src.analysis.topics import classify_feedback
from src.db.models import Feedback, FeedbackIssue, Issue, SentimentResult
from src.logging_setup import get_logger

logger = get_logger("services.analysis")


def _get_or_create_issue(session: Session, name: str, category: str, keywords: str) -> Issue:
    issue = session.scalar(select(Issue).where(Issue.name == name))
    if issue is None:
        issue = Issue(name=name, category=category, keywords=keywords)
        session.add(issue)
        session.flush()
    return issue


def analyse_pending(session: Session, analyzer: VaderSentimentAnalyzer | None = None) -> dict:
    analyzer = analyzer or VaderSentimentAnalyzer()
    pending = session.scalars(
        select(Feedback).where(~Feedback.id.in_(select(SentimentResult.feedback_id)))
    ).all()
    analysed = 0
    for fb in pending:
        result = analyzer.analyze(fb.text)
        session.add(SentimentResult(
            feedback_id=fb.id, label=result.label, score=result.score,
            confidence=result.confidence, model=result.model,
        ))
        for topic, relevance in classify_feedback(fb.text):
            issue = _get_or_create_issue(session, topic.name, topic.category, ", ".join(topic.keywords))
            session.add(FeedbackIssue(feedback_id=fb.id, issue_id=issue.id, relevance_score=relevance))
            if issue.first_seen is None or (fb.created_at and fb.created_at < issue.first_seen):
                issue.first_seen = fb.created_at
            if issue.last_seen is None or (fb.created_at and fb.created_at > issue.last_seen):
                issue.last_seen = fb.created_at
        analysed += 1
    session.commit()
    logger.info("analysis: %d feedback(s) analysed", analysed)
    return {"analysed": analysed}
