"""Shared fixtures: temp-file SQLite DB (real SQLAlchemy, isolated per test)."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db.base import Base  # noqa: E402
from src.db.session import make_session_factory  # noqa: E402
from src.fetchers.base import FeedbackRecord  # noqa: E402
from src.services.analysis_service import analyse_pending  # noqa: E402
from src.services.ingestion_service import ingest_records  # noqa: E402


@pytest.fixture()
def db_url(tmp_path):
    return f"sqlite:///{tmp_path}/test.db"


@pytest.fixture()
def session(db_url):
    factory, engine = make_session_factory(db_url)
    Base.metadata.create_all(engine)
    s = factory()
    yield s
    s.close()


@pytest.fixture()
def session_factory(db_url):
    factory, engine = make_session_factory(db_url)
    Base.metadata.create_all(engine)
    return factory


BASE_TIME = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)


def make_record(text, days_ago=0, source="play", rating=5, ext=None, app_id="com.spotify.music"):
    return FeedbackRecord(
        source=source, external_id=ext or f"ext-{abs(hash((text, days_ago))) % 10**9}",
        text=text, created_at=BASE_TIME - timedelta(days=days_ago),
        app_id=app_id, author="tester", rating=rating,
    )


@pytest.fixture()
def seeded_session(session):
    records = [
        make_record("I love this app, fantastic recommendations and great sound quality!", days_ago=1, rating=5),
        make_record("It crashes constantly and freezes, terrible buggy update, hate it.", days_ago=1, rating=1),
        make_record("Too many annoying ads everywhere, I hate the ads now.", days_ago=2, rating=1),
        make_record("Would be nice if you could add a sleep timer please add", days_ago=3, rating=4),
        make_record("Great app overall, premium works perfectly offline.", days_ago=8, rating=4),
        make_record("Terrible crash after the update, the app froze and broke.", days_ago=8, rating=1),
        make_record("Okay experience, nothing special but works.", days_ago=9, rating=3),
    ]
    ingest_records(session, records, "play")
    analyse_pending(session)
    return session
