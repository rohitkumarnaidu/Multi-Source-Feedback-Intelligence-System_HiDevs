"""Parser tests on saved-shape fixtures — no network."""
import sys
import types
from datetime import datetime, timezone

import pytest

from src.fetchers.app_store import fetch_appstore_reviews, parse_appstore_feed
from src.fetchers.csv_importer import import_csv_file, parse_csv_text
from src.fetchers.play_store import fetch_play_reviews, parse_play_reviews

PLAY_RAW = [
    {"reviewId": "r1", "content": "Love it!", "score": 5, "userName": "amy",
     "at": datetime(2026, 11, 1, tzinfo=timezone.utc)},
    {"reviewId": "r2", "content": "   ", "score": 1, "userName": "bob",
     "at": datetime(2026, 11, 1, tzinfo=timezone.utc)},  # empty -> skipped
    {"reviewId": "r3", "content": "Crashes all the time", "score": 1, "userName": "cy",
     "at": datetime(2026, 11, 2, tzinfo=timezone.utc)},
]

APPSTORE_FEED = {
    "feed": {"entry": [
        {"im:name": {"label": "Spotify"}},  # app metadata, no content -> skipped
        {
            "id": {"label": "12345"},
            "title": {"label": "Great"},
            "content": {"label": "Fantastic app, love the music!"},
            "im:rating": {"label": "5"},
            "author": {"name": {"label": "sam"}},
            "updated": {"label": "2026-11-01T10:00:00-07:00"},
            "link": {"attributes": {"href": "https://example.com/r/1"}},
        },
        {
            "id": {"label": "12346"},
            "title": {"label": "Bad"},
            "content": {"label": "Too many ads, hate it"},
            "im:rating": {"label": "1"},
            "author": {"name": {"label": "kim"}},
            "updated": {"label": "2026-11-02T10:00:00-07:00"},
        },
    ]}
}


def test_parse_play_reviews():
    recs = parse_play_reviews(PLAY_RAW, "com.spotify.music")
    assert len(recs) == 2
    assert recs[0].source == "play" and recs[0].rating == 5.0 and recs[0].external_id == "r1"
    assert recs[1].text.startswith("Crashes")


def test_fetch_play_reviews_with_fake_module(monkeypatch):
    fake = types.ModuleType("google_play_scraper")
    fake.reviews = lambda *a, **k: (PLAY_RAW, None)
    monkeypatch.setitem(sys.modules, "google_play_scraper", fake)
    recs = fetch_play_reviews("com.spotify.music", count=5)
    assert len(recs) == 2


def test_parse_appstore_feed():
    recs = parse_appstore_feed(APPSTORE_FEED, "324684580")
    assert len(recs) == 2
    assert recs[0].source == "appstore" and recs[0].rating == 5.0
    assert recs[0].title == "Great" and recs[1].author == "kim"


def test_parse_appstore_single_entry_dict():
    feed = {"feed": {"entry": APPSTORE_FEED["feed"]["entry"][1]}}
    assert len(parse_appstore_feed(feed, "324684580")) == 1


def test_fetch_appstore_with_fake_requests(monkeypatch):
    import src.fetchers.app_store as mod

    class FakeResp:
        def raise_for_status(self): pass
        def json(self): return APPSTORE_FEED

    monkeypatch.setattr(mod.requests, "get", lambda *a, **k: FakeResp())
    recs = fetch_appstore_reviews("324684580", country="us")
    assert len(recs) == 2


CSV_OK = """Review ID,Date,Stars,Comment,User Name
a1,2026-11-01 10:00:00,5,Great app!,amy
a2,2026-11-02,1,Terrible crashes,bob
,2026-11-03,3,,nobody
a4,not-a-date,4,Some text,kim
a5,2026-11-04,9,Rating too high,text author
"""


def test_csv_import_aliases_and_row_errors():
    recs, errors = parse_csv_text(CSV_OK, default_app_id="app-x")
    # a1, a2, a5 imported; empty-text + bad-date rows skipped; a5 rating flagged
    texts = [r.text for r in recs]
    assert "Great app!" in texts and "Some text" not in texts
    assert len(recs) == 3
    assert any("empty text" in e for e in errors)
    assert any("unparsable date" in e for e in errors)
    assert any("outside 0-5" in e for e in errors)


def test_csv_missing_text_column_raises():
    with pytest.raises(ValueError):
        parse_csv_text("date,rating\n2026-01-01,5\n")


def test_csv_file_roundtrip(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text(CSV_OK, encoding="utf-8")
    recs, _ = import_csv_file(p)
    assert len(recs) == 3


def test_with_retries_recovers():
    from src.fetchers.base import with_retries
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("boom")
        return "ok"

    assert with_retries(flaky, attempts=3, base_delay=0.01) == "ok"


def test_with_retries_raises_after_attempts():
    from src.fetchers.base import with_retries

    def always_fail():
        raise RuntimeError("down")

    with pytest.raises(RuntimeError):
        with_retries(always_fail, attempts=2, base_delay=0.01)
