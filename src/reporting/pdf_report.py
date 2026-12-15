"""Weekly PDF report (ReportLab). Numbers come from stats_service — the
same source as the dashboard/API, so the three can never disagree.

If the requested window is empty (e.g. demo DB seeded weeks ago), the
window falls back to the most recent `days` present in the data and the
actual period used is printed in the header.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.db.models import Feedback
from src.logging_setup import get_logger
from src.reporting import charts as chart_mod
from src.services.stats_service import get_summary, get_top_issues, get_trends, list_feedbacks

logger = get_logger("reporting.pdf")


def _resolve_window(session: Session, days: int, end: datetime | None, source: str | None):
    end = end or datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    count = session.scalar(
        select(func.count(Feedback.id)).where(Feedback.created_at >= start, Feedback.created_at < end)
        .where(Feedback.source == source) if source else
        select(func.count(Feedback.id)).where(Feedback.created_at >= start, Feedback.created_at < end)
    ) or 0
    if count == 0:
        latest = session.scalar(select(func.max(Feedback.created_at)))
        if latest is not None:
            end = latest + timedelta(days=1) if latest.tzinfo else latest + timedelta(days=1)
            start = end - timedelta(days=days)
    return start, end


def build_exec_summary(summary: dict, comparison: dict, top_issues: list) -> list[str]:
    bullets: list[str] = []
    direction = comparison.get("direction", "flat")
    delta = comparison.get("avg_score_delta", 0.0)
    word = {"up": "improved", "down": "declined", "flat": "was broadly flat"}[direction]
    bullets.append(
        f"Average sentiment {word} week-over-week (Δ {delta:+.2f}); "
        f"negative share {summary['pct_negative']}% vs {comparison.get('previous', {}).get('pct_negative', 0)}% previously."
    )
    bullets.append(
        f"{summary['total']} feedback items analysed this period; average rating "
        f"{summary['avg_rating'] if summary['avg_rating'] is not None else 'n/a'} / 5."
    )
    critical = [i for i in top_issues if i.priority == "Critical"]
    if critical:
        top = critical[0]
        bullets.append(
            f"{len(critical)} critical issue(s) flagged. Top: “{top.name}” — "
            f"{top.negative_count} negative reviews (priority score {top.priority_score})."
        )
    elif top_issues:
        top = top_issues[0]
        bullets.append(f"Top issue to watch: “{top.name}” ({top.negative_count} negative reviews, {top.priority} priority).")
    else:
        bullets.append("No recurring issues detected this period.")
    by_source = summary.get("by_source") or {}
    if by_source:
        worst = min(by_source.items(), key=lambda kv: kv[1]["avg_score"])
        bullets.append(f"Lowest average sentiment came from source “{worst[0]}” ({worst[1]['avg_score']}).")
    return bullets


def generate_weekly_report(output, *, session: Session, days: int = 7, source: str | None = None,
                           app_label: str = "com.spotify.music", end: datetime | None = None):
    """Write PDF to a path or file-like. Returns the output (path str or BytesIO)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Image as RLImage
    from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

    start, end = _resolve_window(session, days, end, source)
    summary = get_summary(session, start=start, end=end, source=source)
    trends = get_trends(session, source=source, days=days, end=end)
    comparison = trends["comparison"]
    top_issues = get_top_issues(session, start=start, end=end, source=source, limit=10)
    items = list_feedbacks(session, start=start, end=end, source=source, limit=100_000)
    bullets = build_exec_summary(summary, comparison, top_issues)

    is_path = isinstance(output, (str, Path))
    target = str(output) if is_path else output
    doc = SimpleDocTemplate(target, pagesize=A4, topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            title=f"Weekly Feedback Report — {app_label}")
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1x", parent=styles["Title"], fontSize=20, spaceAfter=4)
    h2 = ParagraphStyle("h2x", parent=styles["Heading2"], fontSize=13, spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle("bodyx", parent=styles["BodyText"], fontSize=10, leading=14)
    small = ParagraphStyle("smallx", parent=body, fontSize=8, textColor=colors.grey)

    story = [
        Paragraph("Weekly Feedback Intelligence Report", h1),
        Paragraph(f"App: {app_label} &nbsp;|&nbsp; Period: {start.date()} → {end.date()} &nbsp;|&nbsp; "
                  f"Source filter: {source or 'all sources'} &nbsp;|&nbsp; Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", small),
        Spacer(1, 10),
        Paragraph("Executive summary", h2),
    ]
    for b in bullets:
        story.append(Paragraph(f"• {b}", body))

    story.append(Paragraph("Key metrics", h2))
    kpi = [
        ["Metric", "This period", "Previous period", "Change"],
        ["Feedback items", str(summary["total"]), str(comparison["previous"]["count"]), f"{comparison['count_delta']:+d}"],
        ["Avg sentiment (-1…1)", str(summary["avg_score"]), str(comparison["previous"]["avg_score"]), f"{comparison['avg_score_delta']:+.2f}"],
        ["% positive", f"{summary['pct_positive']}%", f"{comparison['previous']['pct_positive']}%", ""],
        ["% negative", f"{summary['pct_negative']}%", f"{comparison['previous']['pct_negative']}%", f"{comparison['pct_negative_delta']:+.1f} pts"],
        ["Avg rating (/5)", str(summary["avg_rating"]), str(comparison["previous"]["avg_rating"]), ""],
    ]
    t = Table(kpi, colWidths=[5 * cm, 3.5 * cm, 3.5 * cm, 3.5 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t)

    def img(data: bytes, w: float = 16 * cm):
        h = w * 0.4
        return RLImage(BytesIO(data), width=w, height=h)

    story.append(Paragraph("Sentiment trend", h2))
    story.append(img(chart_mod.sentiment_trend_chart(trends["daily"])))
    story.append(Paragraph("Feedback by source & rating distribution", h2))
    pair = Table([
        [RLImage(BytesIO(chart_mod.source_chart(summary["by_source"])), width=7.8 * cm, height=6.2 * cm),
         RLImage(BytesIO(chart_mod.rating_chart(items)), width=7.8 * cm, height=6.2 * cm)]
    ])
    pair.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(pair)

    story.append(Paragraph("Top issues (prioritised by negative frequency × negativity)", h2))
    story.append(img(chart_mod.top_issues_chart(top_issues)))
    rows = [["Priority", "Issue", "Category", "Reviews", "Negative", "Avg sentiment", "Example"]]
    for i in top_issues:
        ex = (i.examples[0][:110] + "…") if i.examples and len(i.examples[0]) > 110 else (i.examples[0] if i.examples else "")
        rows.append([i.priority, i.name, i.category, str(i.count), str(i.negative_count), str(i.avg_sentiment), ex])
    if len(rows) == 1:
        rows.append(["-", "No issues detected", "-", "-", "-", "-", "-"])
    it = Table(rows, colWidths=[2 * cm, 3.4 * cm, 2.4 * cm, 1.6 * cm, 1.8 * cm, 2.2 * cm, 4.6 * cm], repeatRows=1)
    it.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(it)
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "Method: sentiment via VADER (vaderSentiment) with derived confidence; issues grouped by keyword topics; "
        "priority = negative_count × (1+neg_ratio) × (1+max(0,−avg_sentiment)). "
        "Critical = ≥5 reviews, ≥60% negative, negative average sentiment. Generated by the Multi-Source Feedback Intelligence System.",
        small))
    doc.build(story)
    if not is_path:
        output.seek(0)
    logger.info("PDF report written: %s (period %s → %s)", output if is_path else "<stream>", start.date(), end.date())
    return output


def generate_weekly_report_bytes(**kwargs) -> BytesIO:
    buf = BytesIO()
    generate_weekly_report(buf, **kwargs)
    buf.seek(0)
    return buf
