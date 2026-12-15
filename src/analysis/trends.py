"""Trend detection: period aggregates + week-over-week direction.

Pure functions over plain dicts ({created_at, label, score, rating}) so they
are testable without a database.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta


def _day(value) -> datetime:
    if isinstance(value, datetime):
        return value.replace(hour=0, minute=0, second=0, microsecond=0)
    return datetime.fromisoformat(str(value)).replace(hour=0, minute=0, second=0, microsecond=0)


def daily_series(items: list[dict]) -> list[dict]:
    """One row per day present in data: date, count, avg_score, pos/neg %, avg_rating."""
    by_day: dict[datetime, list[dict]] = defaultdict(list)
    for it in items:
        if it.get("created_at"):
            by_day[_day(it["created_at"])].append(it)
    rows = []
    for day in sorted(by_day):
        group = by_day[day]
        n = len(group)
        ratings = [float(i["rating"]) for i in group if i.get("rating") is not None]
        rows.append({
            "date": day,
            "count": n,
            "avg_score": round(sum(float(i.get("score") or 0.0) for i in group) / n, 4) if n else 0.0,
            "pct_positive": round(100 * sum(1 for i in group if i.get("label") == "positive") / n, 1) if n else 0.0,
            "pct_negative": round(100 * sum(1 for i in group if i.get("label") == "negative") / n, 1) if n else 0.0,
            "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
        })
    return rows


def period_stats(items: list[dict]) -> dict:
    n = len(items)
    if n == 0:
        return {"count": 0, "avg_score": 0.0, "pct_positive": 0.0, "pct_negative": 0.0, "avg_rating": None}
    ratings = [float(i["rating"]) for i in items if i.get("rating") is not None]
    return {
        "count": n,
        "avg_score": round(sum(float(i.get("score") or 0.0) for i in items) / n, 4),
        "pct_positive": round(100 * sum(1 for i in items if i.get("label") == "positive") / n, 1),
        "pct_negative": round(100 * sum(1 for i in items if i.get("label") == "negative") / n, 1),
        "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
    }


def compare_periods(current: list[dict], previous: list[dict]) -> dict:
    """WoW-style comparison. direction: up|down|flat based on avg_score delta
    (>|0.02|), so tiny wiggles are reported as flat, not noise-tr trends."""
    cur, prev = period_stats(current), period_stats(previous)
    delta = round(cur["avg_score"] - prev["avg_score"], 4)
    if delta > 0.02:
        direction = "up"
    elif delta < -0.02:
        direction = "down"
    else:
        direction = "flat"
    return {
        "current": cur, "previous": prev, "avg_score_delta": delta,
        "pct_negative_delta": round(cur["pct_negative"] - prev["pct_negative"], 1),
        "count_delta": cur["count"] - prev["count"],
        "direction": direction,
    }


def split_periods(items: list[dict], end: datetime, days: int = 7) -> tuple[list[dict], list[dict]]:
    """Split items into [end-days, end) and the equal-length window before it."""
    end = _ensure_dt(end)
    cur_start = end - timedelta(days=days)
    prev_start = cur_start - timedelta(days=days)
    current = [i for i in items if i.get("created_at") and cur_start <= _ensure_dt(i["created_at"]) < end]
    previous = [i for i in items if i.get("created_at") and prev_start <= _ensure_dt(i["created_at"]) < cur_start]
    return current, previous


def _ensure_dt(value) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.replace(tzinfo=None)
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
