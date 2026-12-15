"""Issue prioritisation.

Priority score (documented formula, requirements FR-4) — negative-driven,
so a praised topic (50 positives) can never outrank a bug spike:

    neg_ratio    = negative_count / total_count
    severity     = (1 + neg_ratio) * (1 + max(0, -avg_sentiment_score))
    priority     = round(negative_count * severity, 2)

An issue rises with *negative* frequency, share of negatives, and how
negative those reviews are. Priority buckets:
    Critical : count >= 5  and neg_ratio >= 0.6 and avg_sentiment < 0
    High     : neg_ratio >= 0.5 and avg_sentiment < 0
    Medium   : neg_ratio >= 0.34
    Low      : otherwise
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class IssueStats:
    name: str
    category: str
    count: int
    negative_count: int
    positive_count: int
    avg_sentiment: float
    avg_rating: float | None
    neg_ratio: float
    priority_score: float
    priority: str  # Critical | High | Medium | Low
    examples: list[str] = field(default_factory=list)


def priority_bucket(count: int, neg_ratio: float, avg_sentiment: float) -> str:
    if count >= 5 and neg_ratio >= 0.6 and avg_sentiment < 0:
        return "Critical"
    if neg_ratio >= 0.5 and avg_sentiment < 0:
        return "High"
    if neg_ratio >= 0.34:
        return "Medium"
    return "Low"


def make_issue_stats(name: str, category: str, items: list[dict]) -> IssueStats:
    """items: dicts with keys label, score, rating, text (sentiment of each feedback)."""
    count = len(items)
    neg = sum(1 for i in items if i.get("label") == "negative")
    pos = sum(1 for i in items if i.get("label") == "positive")
    avg_sent = (sum(float(i.get("score") or 0.0) for i in items) / count) if count else 0.0
    ratings = [float(i["rating"]) for i in items if i.get("rating") is not None]
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
    neg_ratio = (neg / count) if count else 0.0
    severity = (1 + neg_ratio) * (1 + max(0.0, -avg_sent))
    examples = []
    # Prefer negative examples (most actionable), then any
    for want in ("negative", None):
        for i in items:
            if want is None or i.get("label") == want:
                txt = (i.get("text") or "").strip()
                if txt and txt not in examples:
                    examples.append(txt[:240])
            if len(examples) >= 3:
                break
        if len(examples) >= 3:
            break
    return IssueStats(
        name=name, category=category, count=count, negative_count=neg, positive_count=pos,
        avg_sentiment=round(avg_sent, 4), avg_rating=avg_rating,
        neg_ratio=round(neg_ratio, 4),
        priority_score=round(neg * severity, 2),
        priority=priority_bucket(count, neg_ratio, avg_sent),
        examples=examples,
    )


def rank_issues(stats: list[IssueStats]) -> list[IssueStats]:
    """Highest priority_score first; Critical naturally floats up."""
    return sorted(stats, key=lambda s: s.priority_score, reverse=True)
