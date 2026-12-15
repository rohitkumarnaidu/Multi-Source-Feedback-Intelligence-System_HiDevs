from io import BytesIO

from src.dashboard.charts import issues_fig, rating_fig, sentiment_mix_fig, sentiment_trend_fig, source_fig
from src.reporting import charts as pdf_charts
from src.reporting.pdf_report import build_exec_summary, generate_weekly_report, generate_weekly_report_bytes
from src.services.stats_service import get_summary, get_top_issues, get_trends


def test_pdf_charts_empty_data_do_not_crash():
    for data in (pdf_charts.sentiment_trend_chart([]), pdf_charts.source_chart({}),
                 pdf_charts.rating_chart([]), pdf_charts.top_issues_chart([])):
        assert data[:4] == b"\x89PNG"


def test_pdf_charts_with_data(seeded_session):
    daily = get_trends(seeded_session)["daily"]
    assert pdf_charts.sentiment_trend_chart(daily)[:4] == b"\x89PNG"
    assert pdf_charts.source_chart(get_summary(seeded_session)["by_source"])[:4] == b"\x89PNG"


def test_exec_summary_mentions_top_issue(seeded_session):
    summary = get_summary(seeded_session)
    cmp = get_trends(seeded_session)["comparison"]
    bullets = build_exec_summary(summary, cmp, get_top_issues(seeded_session))
    assert bullets and any("issue" in b.lower() or "critical" in b.lower() for b in bullets)


def test_pdf_generation_to_path_and_bytes(seeded_session, tmp_path):
    out = tmp_path / "report.pdf"
    generate_weekly_report(str(out), session=seeded_session, days=30)
    assert out.read_bytes()[:5] == b"%PDF-"
    buf = generate_weekly_report_bytes(session=seeded_session, days=30)
    assert isinstance(buf, BytesIO) and buf.getvalue()[:5] == b"%PDF-"


def test_dashboard_figures_build(seeded_session):
    daily = [{"date": "2026-11-01", "avg_score": 0.5, "pct_negative": 10.0}]
    assert sentiment_trend_fig(daily) is not None
    assert sentiment_trend_fig([]) is not None
    assert source_fig({"play": {"count": 3}}).data
    assert sentiment_mix_fig({"pct_positive": 50, "pct_neutral": 20, "pct_negative": 30}).data
    assert rating_fig([{"rating": 5}, {"rating": None}]).data
    assert issues_fig([]) is not None
    real_fig = issues_fig(get_top_issues(seeded_session))  # non-empty path (regression: px.barh)
    assert real_fig.data


def test_config_defaults():
    from src.config import Settings
    s = Settings()
    assert s.play_package_id  # public demo app configured
    assert s.database_url.startswith("sqlite")
    assert s.appstore_app_id.isdigit()
