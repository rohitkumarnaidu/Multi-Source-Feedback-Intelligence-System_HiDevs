from datetime import datetime, timezone

from fastapi.testclient import TestClient

from src.api.main import create_app
from src.db.models import Feedback
from src.services.ingestion_service import ingest_records, run_ingestion
from src.services.stats_service import get_summary, get_top_issues, get_trends
from tests.conftest import make_record


def test_dedupe_on_reingest(session):
    rec = make_record("Wonderful app, love it!", ext="dup-1")
    ingest_records(session, [rec], "play")
    ingest_records(session, [rec], "play")
    assert session.query(Feedback).count() == 1


def test_failed_ingestion_recorded_not_raised(session):
    def boom():
        raise RuntimeError("network down")

    run = run_ingestion(session, "play", boom)
    assert run.status == "failed" and run.errors == 1 and "network down" in (run.message or "")


def test_summary_and_top_issues(seeded_session):
    summary = get_summary(seeded_session)
    assert summary["total"] == 7
    assert summary["by_source"]["play"]["count"] == 7
    issues = get_top_issues(seeded_session)
    assert issues, "expected at least one issue"
    assert issues[0].negative_count >= 1
    assert issues[0].priority in {"Critical", "High", "Medium", "Low"}


def test_trends_structure(seeded_session):
    tr = get_trends(seeded_session, end=datetime(2026, 11, 2, tzinfo=timezone.utc), days=7)
    assert "comparison" in tr and "daily" in tr
    assert tr["comparison"]["direction"] in {"up", "down", "flat"}


def test_sentiment_confidence_stored(seeded_session):
    fb = seeded_session.query(Feedback).first()
    assert fb.sentiment is not None
    assert 0 <= fb.sentiment.confidence <= 1
    assert fb.sentiment.model == "vaderSentiment"


def test_api_endpoints(session_factory, seeded_session):
    client = TestClient(create_app(session_factory=session_factory))
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/health").json()["feedback_count"] == 7

    rows = client.get("/feedbacks", params={"sentiment": "negative"}).json()
    assert rows and all(r["sentiment"] == "negative" for r in rows)
    assert rows[0]["confidence"] is not None

    summary = client.get("/stats/summary").json()
    assert summary["total"] == 7

    issues = client.get("/issues").json()
    assert issues and issues[0]["priority_score"] >= 0

    top = client.get("/issues/top").json()
    assert top["name"]

    trends = client.get("/trends", params={"days": 7}).json()
    assert trends["comparison"]["direction"] in {"up", "down", "flat"}

    # OpenAPI schema present (Swagger deliverable)
    spec = client.get("/openapi.json").json()
    assert "/feedbacks" in spec["paths"] and "/reports/weekly" in spec["paths"]


def test_api_csv_upload_and_sample_ingest(session_factory):
    client = TestClient(create_app(session_factory=session_factory))
    csv_bytes = b"external_id,date,text,rating,source,app_id\nx1,2026-11-01,Love it fantastic,5,play,com.spotify.music\nx2,2026-11-02,Terrible hateful awful,1,play,com.spotify.music\n"
    resp = client.post("/ingest/csv", files={"file": ("reviews.csv", csv_bytes, "text/csv")})
    assert resp.status_code == 200
    assert resp.json()["inserted"] == 2
    # bad CSV (no text column) -> 422, not 500
    bad = client.post("/ingest/csv", files={"file": ("bad.csv", b"a,b\n1,2\n", "text/csv")})
    assert bad.status_code == 422


def test_api_pdf_report(session_factory, seeded_session):
    client = TestClient(create_app(session_factory=session_factory))
    resp = client.get("/reports/weekly", params={"days": 30})
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content[:5] == b"%PDF-"
    assert len(resp.content) > 5000


def test_api_fresh_db_without_premade_tables(tmp_path):
    """Regression (found via Docker smoke test): API on a brand-new DB file
    must create tables itself, not 500."""
    from src.db.session import make_session_factory as msf

    fresh_factory, _engine = msf(f"sqlite:///{tmp_path}/fresh.db")  # no create_all!
    client = TestClient(create_app(session_factory=fresh_factory))
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["feedback_count"] == 0


def test_api_feedback_detail_and_404(session_factory, seeded_session):
    client = TestClient(create_app(session_factory=session_factory))
    rows = client.get("/feedbacks", params={"limit": 1}).json()
    assert rows, "seeded_session should have feedback rows"
    detail = client.get(f"/feedbacks/{rows[0]['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == rows[0]["id"]
    assert detail.json()["confidence"] is not None
    assert client.get("/feedbacks/999999").status_code == 404


def test_api_top_issue_404_when_empty(session_factory):
    client = TestClient(create_app(session_factory=session_factory))
    assert client.get("/issues/top").status_code == 404
