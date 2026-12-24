"""Streamlit dashboard — presentation layer only. All logic lives in
src/services/, src/dashboard/charts.py and src/reporting/ (modular design).

Design (evidence-led, see docs): editorial/report style in the FT tradition.
Quantity is encoded by length (bars/lines), colour is used sparingly and
only for meaning, the headline states the finding, KPIs sit in a ruled
strip with sparklines, and issues are a ranked table — no gradient heroes,
no card soup, no donut charts, no emoji decoration.
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta, timezone

import streamlit as st
from sqlalchemy import func, select

from src.config import get_settings
from src.dashboard.charts import issues_fig, rating_fig, sentiment_mix_fig, sentiment_trend_fig, source_fig
from src.db.models import Feedback
from src.db.session import init_db, make_session_factory
from src.logging_setup import setup_logging
from src.services.analysis_service import analyse_pending
from src.services.ingestion_service import ingest_records
from src.services.stats_service import get_summary, get_top_issues, get_trends, list_feedbacks

setup_logging(get_settings().log_level)
st.set_page_config(page_title="Feedback Intelligence — Weekly Briefing", layout="wide",
                   page_icon="📊", initial_sidebar_state="expanded")

SOURCE_LABELS = {"all": "All sources", "play": "Google Play", "appstore": "App Store", "csv": "CSV survey"}
SOURCE_VALUES = {v: k for k, v in SOURCE_LABELS.items()}
PRETTY_SOURCE = {"play": "Google Play", "appstore": "App Store", "csv": "CSV survey"}
SENTIMENT_LABELS = {"all": "All sentiments", "positive": "Positive", "neutral": "Neutral", "negative": "Negative"}
SENTIMENT_VALUES = {v: k for k, v in SENTIMENT_LABELS.items()}
MOOD = {"positive": "Positive", "neutral": "Neutral", "negative": "Negative", None: "—"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,wght@0,600;0,700;1,400&display=swap');
.stApp { background: #FBFBF8; font-family: 'Inter', system-ui, sans-serif; }
.block-container { padding-top: 3rem; max-width: 1240px; }
.masthead { border-bottom: 4px double #1C1917; padding-bottom: 16px; margin-bottom: 4px; }
.kicker { font-size: 11px; letter-spacing: 2.2px; text-transform: uppercase; color: #78716C; font-weight: 700; }
.kicker .right { float: right; letter-spacing: 1px; font-variant-numeric: tabular-nums; }
.headline { font-family: 'Source Serif 4', Georgia, serif; font-size: 38px; font-weight: 700;
  color: #1C1917; line-height: 1.12; margin: 12px 0 8px 0; letter-spacing: -.3px; }
.dek { font-family: 'Source Serif 4', Georgia, serif; font-style: italic; font-size: 17px;
  color: #57534E; line-height: 1.45; max-width: 840px; margin: 0; }
.stat-row { border-top: 2px solid #1C1917; border-bottom: 1px solid #1C1917; padding: 16px 0 14px 0; margin: 18px 0 4px 0; }
.stat-label { font-size: 11px; letter-spacing: 1.4px; text-transform: uppercase; color: #78716C; font-weight: 700; }
.stat-value { font-size: 30px; font-weight: 700; color: #1C1917; margin: 3px 0 2px 0;
  font-variant-numeric: tabular-nums; letter-spacing: -.5px; }
.stat-sub { font-size: 12.5px; color: #78716C; font-variant-numeric: tabular-nums; }
.delta-good { color: #2F6B45; font-weight: 600; } .delta-bad { color: #A63A2E; font-weight: 600; }
.delta-flat { color: #78716C; font-weight: 600; }
.spark { color: #2C4A73; font-size: 15px; letter-spacing: 1.5px; line-height: 1; }
.notice { border-left: 3px solid #A63A2E; padding: 2px 0 2px 12px; margin: 16px 0 2px 0;
  color: #7F1D1D; font-size: 14px; line-height: 1.5; }
.notice.ok { border-color: #2F6B45; color: #14532D; }
.sec-h { font-size: 12px; letter-spacing: 2px; text-transform: uppercase; font-weight: 700; color: #1C1917;
  border-bottom: 1px solid #1C1917; padding-bottom: 7px; margin: 34px 0 8px 0; }
.sec-note { font-size: 13px; color: #78716C; margin: 0 0 12px 0; line-height: 1.5; }
.sub-h { font-size: 14px; font-weight: 700; color: #1C1917; margin: 18px 0 6px 0; }
.tbl { width: 100%; border-collapse: collapse; font-size: 13.5px; color: #1F2937; }
.tbl th { text-align: left; font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: #78716C;
  padding: 8px; border-bottom: 2px solid #1C1917; font-weight: 700; }
.tbl td { padding: 10px 8px; border-bottom: 1px solid #E7E2D6; vertical-align: top; }
.tbl .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.tbl .issue-name { font-weight: 600; color: #1C1917; }
.tbl .quote { font-family: 'Source Serif 4', Georgia, serif; font-style: italic; color: #78716C; font-size: 12.5px; display: block; margin-top: 2px; }
.bar-track { background: #EFEDE5; height: 8px; width: 120px; border-radius: 2px; display: inline-block; vertical-align: middle; margin-right: 8px; }
.bar-fill { background: #4A5A6E; height: 8px; border-radius: 2px; }
.bar-fill.crit { background: #A63A2E; }
.pri { font-size: 11px; font-weight: 700; letter-spacing: .8px; text-transform: uppercase; white-space: nowrap; }
.pri-Critical { color: #A63A2E; } .pri-High { color: #B45309; } .pri-Medium { color: #44403C; } .pri-Low { color: #78716C; }
[data-testid="stSidebar"] { background: #F0EDE4; border-right: 1px solid #E3DED0; }
[data-testid="stExpander"] { background: #FFFFFF; border: 1px solid #E3DED0; border-radius: 6px; margin-bottom: 6px; }
.stButton > button { border-radius: 6px; font-weight: 600; }
.side-h { font-size: 11px; letter-spacing: 2px; text-transform: uppercase; font-weight: 700; color: #78716C; margin-bottom: 8px; }
[data-testid="stAppDeployButton"] { display: none !important; }
.kicker { overflow: hidden; }
.neg-val { color: #8C2B1F !important; }
.star { color: #B45309; }
.footer { border-top: 1px solid #E3DED0; color: #78716C; font-size: 12px; line-height: 1.6; margin-top: 36px; padding-top: 12px; }
</style>
"""


def _load_sample(session) -> None:
    from src.fetchers.csv_importer import import_csv_file
    settings = get_settings()
    records, _errors = import_csv_file(settings.sample_csv_path)
    ingest_records(session, records, "csv")
    analyse_pending(session)


def _sparkline_svg(scores: list[float], width: int = 136, height: int = 30) -> str:
    """Inline SVG sparkline on a fixed −1…+1 scale (honest vs zero line).
    Replaces unicode-block sparklines, which render as a barcode at small sizes."""
    scores = scores[-14:]
    if len(scores) < 2:
        return ""
    pad = 4
    pts = []
    for i, s in enumerate(scores):
        x = pad + i * (width - 2 * pad) / (len(scores) - 1)
        y = (height - pad) - (max(-1.0, min(1.0, s)) + 1) / 2 * (height - 2 * pad)
        pts.append(f"{x:.1f},{y:.1f}")
    zero_y = height / 2
    last_x, last_y = pts[-1].split(",")
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" aria-hidden="true">'
        f'<line x1="0" y1="{zero_y}" x2="{width}" y2="{zero_y}" stroke="#D6D0C0" stroke-width="1" stroke-dasharray="3 3"/>'
        f'<polyline points="{" ".join(pts)}" fill="none" stroke="#2C4A73" stroke-width="1.8" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
        f'<circle cx="{last_x}" cy="{last_y}" r="2.6" fill="#2C4A73"/></svg>'
    )


def _delta_arrow(value: float, invert: bool = False) -> tuple[str, str]:
    """(▲/▼ text, css class). invert=True when a rise is bad (e.g. % negative)."""
    if abs(value) < 1e-9:
        return "—", "delta-flat"
    arrow = "▲" if value > 0 else "▼"
    good = (value < 0) if invert else (value > 0)
    return arrow, ("delta-good" if good else "delta-bad")


def _masthead(kicker_right: str, headline: str, dek: str) -> None:
    st.markdown(
        f"""<div class="masthead"><div class="kicker">Feedback Intelligence · Weekly Briefing
        <span class="right">{html.escape(kicker_right)}</span></div>
        <div class="headline">{html.escape(headline)}</div>
        <p class="dek">{html.escape(dek)}</p></div>""",
        unsafe_allow_html=True,
    )


def _stat(col, label, value, sub_html, spark="", value_class=""):
    spark_html = f'<div style="margin:2px 0 4px 0">{spark}</div>' if spark else ""
    col.markdown(
        f"""<div class="stat-label">{label}</div><div class="stat-value {value_class}">{value}</div>
        {spark_html}<div class="stat-sub">{sub_html}</div>""",
        unsafe_allow_html=True,
    )


def _source_table(by_source: dict) -> None:
    if not by_source:
        return
    rows = ""
    for src, s in sorted(by_source.items(), key=lambda kv: kv[1]["count"], reverse=True):
        rows += (f"<tr><td>{html.escape(PRETTY_SOURCE.get(src, src))}</td>"
                 f"<td class='num'>{s['count']:,}</td>"
                 f"<td class='num'>{s['avg_score']:+.2f}</td>"
                 f"<td class='num'>{s['pct_negative']:.0f}%</td></tr>")
    st.markdown(
        f"""<table class="tbl"><tr><th>Source</th><th class="num">Reviews</th>
        <th class="num">Avg sentiment</th><th class="num">% negative</th></tr>{rows}</table>""",
        unsafe_allow_html=True,
    )


def _issues_table(issues) -> None:
    max_neg = max((i.negative_count for i in issues), default=1) or 1
    rows = ""
    for rank, issue in enumerate(issues, start=1):
        width = round(100 * issue.negative_count / max_neg)
        fill_cls = "bar-fill crit" if issue.priority == "Critical" else "bar-fill"
        quote = f"<span class='quote'>“{html.escape(issue.examples[0][:110])}”</span>" if issue.examples else ""
        rows += (
            f"<tr><td class='num'>{rank}</td>"
            f"<td><span class='issue-name'>{html.escape(issue.name)}</span>{quote}</td>"
            f"<td><span class='pri pri-{issue.priority}'>■ {issue.priority}</span></td>"
            f"<td class='num'><span class='bar-track'><div class='{fill_cls}' style='width:{width}%'></div></span>{issue.negative_count}</td>"
            f"<td class='num'>{issue.neg_ratio:.0%}</td>"
            f"<td class='num'>{issue.avg_rating if issue.avg_rating is not None else '—'}</td></tr>"
        )
    st.markdown(
        f"""<table class="tbl"><tr><th class="num">#</th><th>Issue</th><th>Priority</th>
        <th class="num">Negative reviews</th><th class="num">% negative</th><th class="num">Avg rating</th></tr>{rows}</table>""",
        unsafe_allow_html=True,
    )


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    settings = get_settings()
    init_db()
    session_factory, _ = make_session_factory()
    session = session_factory()
    try:
        total_in_db = session.scalar(select(func.count(Feedback.id))) or 0
        if total_in_db == 0:
            _masthead(settings.play_package_id, "No feedback has been collected yet.",
                      "Load the bundled sample dataset — 344 reviews that work fully offline — to explore the briefing.")
            if st.button("Load sample data (344 reviews)", type="primary"):
                with st.spinner("Loading sample data and analysing sentiment…"):
                    _load_sample(session)
                st.rerun()
            return

        min_dt = session.scalar(select(func.min(Feedback.created_at)))
        max_dt = session.scalar(select(func.max(Feedback.created_at)))

        def _date(v):
            return (v.replace(tzinfo=None) if v and v.tzinfo else v).date() if v else datetime.now().date()

        min_date, max_date = _date(min_dt), _date(max_dt)
        if "date_range" not in st.session_state:
            st.session_state["date_range"] = (min_date, max_date)

        with st.sidebar:
            st.markdown('<div class="side-h">Filters</div>', unsafe_allow_html=True)
            c7, c30, call = st.columns(3)
            if c7.button("7d", use_container_width=True):
                st.session_state["date_range"] = (max_date - timedelta(days=6), max_date)
                st.rerun()
            if c30.button("30d", use_container_width=True):
                st.session_state["date_range"] = (max(max_date - timedelta(days=29), min_date), max_date)
                st.rerun()
            if call.button("All", use_container_width=True):
                st.session_state["date_range"] = (min_date, max_date)
                st.rerun()
            date_range = st.date_input("Date range", key="date_range", min_value=min_date, max_value=max_date)
            source_label = st.selectbox("Source", list(SOURCE_LABELS.values()))
            sentiment_label = st.selectbox("Sentiment", list(SENTIMENT_LABELS.values()))
            min_rating = st.slider("Minimum rating", 0, 5, 0)
            search = st.text_input("Search feedback text", placeholder="e.g. ads, login, refund")
            st.divider()
            if st.button("Refresh sample data", use_container_width=True,
                         help="Re-run ingestion (dedupe-safe) + analysis"):
                with st.spinner("Ingesting + analysing…"):
                    _load_sample(session)
                st.success("Done — re-running ingest never duplicates reviews.")
                st.rerun()
            st.caption(f"App monitored: {settings.play_package_id}\n\nSentiment: VADER · Database: SQLite")

        if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
            start_d, end_d = date_range
        else:
            start_d, end_d = min_date, max_date
        start_dt = datetime(start_d.year, start_d.month, start_d.day, tzinfo=timezone.utc)
        end_dt = datetime(end_d.year, end_d.month, end_d.day, tzinfo=timezone.utc) + timedelta(days=1)
        src_filter = SOURCE_VALUES[source_label] if SOURCE_VALUES[source_label] != "all" else None
        sent_filter = SENTIMENT_VALUES[sentiment_label] if SENTIMENT_VALUES[sentiment_label] != "all" else None

        summary = get_summary(session, start=start_dt, end=end_dt, source=src_filter, sentiment=sent_filter)
        trends = get_trends(session, source=src_filter, days=7, end=end_dt)
        comparison = trends["comparison"]
        items = list_feedbacks(session, start=start_dt, end=end_dt, source=src_filter,
                               sentiment=sent_filter, search=search or None, limit=100_000)
        if min_rating:
            items = [i for i in items if (i.get("rating") or 0) >= min_rating]
        top_issues = get_top_issues(session, start=start_dt, end=end_dt, source=src_filter, limit=10)
        critical = [i for i in top_issues if i.priority == "Critical"]
        direction = comparison["direction"]

        # ---- Masthead: headline states the finding ----
        if direction == "down":
            headline = "Customer sentiment is declining"
        elif direction == "up":
            headline = "Customer sentiment is improving"
        else:
            headline = "Customer sentiment is holding steady"
        dek_bits = [f"Negative reviews are {summary['pct_negative']:.0f}% of feedback in this period "
                    f"({comparison['pct_negative_delta']:+.1f} points vs the prior {trends['period_days']} days)."]
        if critical:
            dek_bits.append(f"{len(critical)} issue{'s' if len(critical) != 1 else ''} flagged critical — "
                            f"led by “{critical[0].name}” with {critical[0].negative_count} negative reviews.")
        elif top_issues:
            dek_bits.append(f"The leading issue is “{top_issues[0].name}” ({top_issues[0].priority.lower()} priority).")
        _masthead(f"{PRETTY_SOURCE.get(settings.play_package_id, settings.play_package_id)} · "
                  f"{start_d} – {end_d} · n = {summary['total']:,}",
                  headline, " ".join(dek_bits))

        # ---- KPI strip (ruled table, not cards) + sparkline ----
        d_score, d_neg = comparison["avg_score_delta"], comparison["pct_negative_delta"]
        a1, c1 = _delta_arrow(d_score)
        a2, c2 = _delta_arrow(d_neg, invert=True)
        spark = _sparkline_svg([d["avg_score"] for d in trends["daily"]])
        st.markdown('<div style="border-top:2px solid #1C1917;margin-top:18px"></div>', unsafe_allow_html=True)
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            _stat(k1, "Reviews", f"{summary['total']:,}",
                  f"{comparison['count_delta']:+d} vs prior period")
        with k2:
            _stat(k2, "Average sentiment", f"{summary['avg_score']:+.2f}",
                  f'<span class="{c1}">{a1} {d_score:+.2f}</span> vs prior period', spark=spark)
        with k3:
            _stat(k3, "% negative", f"{summary['pct_negative']:.0f}%",
                  f'<span class="{c2}">{a2} {d_neg:+.1f} pts</span> vs prior period', value_class="neg-val")
        with k4:
            _stat(k4, "Average rating",
                  f"{summary['avg_rating']:.1f} <span class='star'>★</span>"
                  if summary["avg_rating"] is not None else "—",
                  "out of 5")
        st.markdown('<div style="border-bottom:1px solid #1C1917;margin-bottom:4px"></div>', unsafe_allow_html=True)

        # ---- Sections ----
        st.markdown('<div class="sec-h">01 · Sentiment over time</div>', unsafe_allow_html=True)
        st.markdown('<div class="sec-note">Daily average sentiment, VADER scale from −1 (very negative) to +1 (very positive). The solid line is zero.</div>',
                    unsafe_allow_html=True)
        st.plotly_chart(sentiment_trend_fig(trends["daily"]))

        st.markdown('<div class="sec-h">02 · Composition and sources</div>', unsafe_allow_html=True)
        left, right = st.columns(2)
        with left:
            st.markdown('<div class="sub-h">Share of feedback by sentiment</div>', unsafe_allow_html=True)
            st.plotly_chart(sentiment_mix_fig(summary))
            st.markdown('<div class="sub-h">Rating distribution</div>', unsafe_allow_html=True)
            st.plotly_chart(rating_fig(items))
        with right:
            st.markdown('<div class="sub-h">Reviews by source</div>', unsafe_allow_html=True)
            st.plotly_chart(source_fig(summary["by_source"]))
            st.markdown('<div class="sub-h">Sentiment by source</div>', unsafe_allow_html=True)
            _source_table(summary["by_source"])

        st.markdown('<div class="sec-h">03 · Issues requiring attention</div>', unsafe_allow_html=True)
        st.markdown('<div class="sec-note">Ranked by priority score = negative reviews × (1 + share negative) '
                    '× (1 + negativity). Priority is also written as text — colour is never the only signal.</div>',
                    unsafe_allow_html=True)
        if top_issues:
            st.plotly_chart(issues_fig(top_issues))
            _issues_table(top_issues)
        else:
            st.info("No issues detected for the current filters.")

        st.markdown('<div class="sec-h">04 · Feedback explorer</div>', unsafe_allow_html=True)
        if items:
            rows = [{"Date": (i["created_at"] or "")[:10], "Source": PRETTY_SOURCE.get(i["source"], i["source"]),
                     "Rating": i["rating"], "Sentiment": MOOD.get(i["sentiment"]),
                     "Confidence": i["confidence"], "Author": i["author"], "Feedback": i["text"]}
                    for i in items[:200]]
            st.dataframe(
                rows, hide_index=True, height=420,
                column_config={
                    "Confidence": st.column_config.ProgressColumn("Confidence", min_value=0.0, max_value=1.0, format="%.0f%%"),
                    "Rating": st.column_config.NumberColumn("Rating", format="%d ★"),
                    "Feedback": st.column_config.TextColumn("Feedback", width="large"),
                },
            )
            st.caption(f"Showing {min(len(rows), 200)} of {len(items):,} matching reviews, newest first.")
        else:
            st.info("No feedback matches these filters — widen the date range or clear the search.")

        st.markdown('<div class="sec-h">05 · Weekly report</div>', unsafe_allow_html=True)
        st.markdown('<div class="sec-note">A stakeholder-ready PDF of this period — executive summary, KPI comparison, '
                    'charts and the table above. Figures match this page.</div>',
                    unsafe_allow_html=True)
        if st.button("Generate weekly PDF report", type="primary"):
            from src.reporting.pdf_report import generate_weekly_report_bytes
            with st.spinner("Building PDF…"):
                buf = generate_weekly_report_bytes(session=session, days=7, source=src_filter,
                                                   app_label=settings.play_package_id, end=end_dt)
            st.download_button("Download weekly report (PDF)", data=buf.getvalue(),
                               file_name="weekly_feedback_report.pdf", mime="application/pdf")
            st.success("Report ready — numbers match this dashboard for the same period.")

        st.markdown(
            '<div class="footer">Methodology: sentiment via VADER (vaderSentiment) with derived confidence · '
            'issues grouped by keyword topics · priority = negative count × (1 + neg_ratio) × (1 + max(0, −avg sentiment)); '
            'critical = ≥5 reviews, ≥60% negative, negative average. &nbsp;|&nbsp; '
            'Sources: Google Play (public reviews), App Store RSS, survey CSV. Demo app: Spotify.</div>',
            unsafe_allow_html=True)
    finally:
        session.close()


if __name__ == "__main__":
    main()
