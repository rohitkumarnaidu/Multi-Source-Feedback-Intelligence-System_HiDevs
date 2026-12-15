"""Matplotlib charts for PDF reports. Every function returns PNG bytes
and handles empty data with a labelled placeholder (never crashes)."""
from __future__ import annotations

from io import BytesIO

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def _to_bytes(fig) -> bytes:
    buf = BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _empty(fig, ax, message: str = "No data for this period"):
    ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=11, color="#666666")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return _to_bytes(fig)


def sentiment_trend_chart(daily: list[dict]) -> bytes:
    fig, ax = plt.subplots(figsize=(8, 3.2))
    if not daily:
        return _empty(fig, ax)
    dates = [d["date"] for d in daily]
    ax.plot(dates, [d["avg_score"] for d in daily], marker="o", linewidth=2, color="#2563eb", label="Avg sentiment")
    ax.axhline(0, color="#999999", linewidth=1)
    ax.fill_between(dates, [d["avg_score"] for d in daily], 0, alpha=0.15)
    ax.set_title("Average sentiment by day")
    ax.set_ylabel("Sentiment score (−1 … 1)")
    ax.tick_params(axis="x", rotation=30)
    ax.grid(alpha=0.3)
    ax.legend(loc="best")
    return _to_bytes(fig)


def source_chart(by_source: dict) -> bytes:
    fig, ax = plt.subplots(figsize=(4.2, 3.2))
    if not by_source:
        return _empty(fig, ax)
    labels = list(by_source.keys())
    counts = [by_source[s]["count"] for s in labels]
    ax.bar(labels, counts, color=["#2563eb", "#16a34a", "#f59e0b", "#dc2626"][: len(labels)])
    ax.set_title("Feedback by source")
    ax.set_ylabel("Count")
    ax.grid(axis="y", alpha=0.3)
    return _to_bytes(fig)


def rating_chart(items: list[dict]) -> bytes:
    fig, ax = plt.subplots(figsize=(4.2, 3.2))
    ratings = [float(i["rating"]) for i in items if i.get("rating") is not None]
    if not ratings:
        return _empty(fig, ax)
    ax.hist(ratings, bins=[0.5, 1.5, 2.5, 3.5, 4.5, 5.5], color="#7c3aed", edgecolor="white")
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_title("Rating distribution")
    ax.set_xlabel("Stars")
    ax.set_ylabel("Count")
    ax.grid(axis="y", alpha=0.3)
    return _to_bytes(fig)


def top_issues_chart(issues) -> bytes:
    fig, ax = plt.subplots(figsize=(8, 3.4))
    if not issues:
        return _empty(fig, ax)
    names = [i.name for i in issues][:8]
    neg = [i.negative_count for i in issues][:8]
    colors = ["#dc2626" if i.priority == "Critical" else "#f59e0b" if i.priority == "High" else "#2563eb" for i in issues][:8]
    ax.barh(names[::-1], neg[::-1], color=colors[::-1])
    ax.set_title("Negative feedback count by top issue")
    ax.set_xlabel("Negative reviews")
    ax.grid(axis="x", alpha=0.3)
    return _to_bytes(fig)
