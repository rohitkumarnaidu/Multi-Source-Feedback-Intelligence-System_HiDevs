from datetime import datetime, timedelta, timezone

from src.analysis.prioritisation import make_issue_stats, rank_issues
from src.analysis.topics import classify_feedback, extract_topics, is_feature_request
from src.analysis.trends import compare_periods, daily_series, period_stats, split_periods


def test_extract_topics_crash():
    names = [t.name for t in extract_topics("The app crashed and froze, so buggy")]
    assert "Crashes & bugs" in names


def test_feature_request_detection():
    assert is_feature_request("Please add a sleep timer, would be nice")
    assert not is_feature_request("Great app, love it!")


def test_classify_includes_feature_requests_topic():
    topics = classify_feedback("I wish there was dark mode, please add it would be nice")
    assert any(t.name == "Feature requests" for t, _ in topics)


def test_issue_stats_and_ranking():
    crash_items = [{"label": "negative", "score": -0.8, "rating": 1, "text": "crashes"}] * 6
    praise_items = [{"label": "positive", "score": 0.9, "rating": 5, "text": "great"}] * 20
    crash = make_issue_stats("Crashes & bugs", "bug", crash_items)
    praise = make_issue_stats("Recommendations", "praise", praise_items)
    ranked = rank_issues([praise, crash])
    assert ranked[0].name == "Crashes & bugs"  # negative-driven: praise never outranks bugs
    assert crash.priority == "Critical"
    assert crash.priority_score > praise.priority_score
    assert crash.examples and "crashes" in crash.examples[0]


def test_priority_formula():
    items = [{"label": "negative", "score": -0.5, "rating": 1, "text": "x"},
             {"label": "positive", "score": 0.5, "rating": 5, "text": "y"}]
    s = make_issue_stats("T", "bug", items)
    # neg=1, neg_ratio=0.5, avg=0 -> severity=(1.5)(1.0)=1.5 -> score=1.5
    assert s.priority_score == 1.5
    assert s.avg_rating == 3.0


def _items():
    base = datetime(2026, 11, 1, tzinfo=timezone.utc)
    return [
        {"created_at": base + timedelta(days=0), "label": "positive", "score": 0.8, "rating": 5},
        {"created_at": base + timedelta(days=1), "label": "negative", "score": -0.6, "rating": 1},
        {"created_at": base + timedelta(days=1), "label": "negative", "score": -0.4, "rating": 2},
    ]


def test_daily_series():
    rows = daily_series(_items())
    assert len(rows) == 2
    assert rows[1]["pct_negative"] == 100.0


def test_period_stats_empty():
    assert period_stats([])["count"] == 0


def test_compare_periods_direction_down():
    cur = [{"label": "negative", "score": -0.8, "rating": 1, "created_at": None}]
    prev = [{"label": "positive", "score": 0.8, "rating": 5, "created_at": None}]
    cmp = compare_periods(cur, prev)
    assert cmp["direction"] == "down"
    assert cmp["avg_score_delta"] < 0


def test_split_periods():
    base = datetime(2026, 11, 15, tzinfo=timezone.utc)
    items = [
        {"created_at": base - timedelta(days=2), "label": "positive", "score": 0.5, "rating": 5},
        {"created_at": base - timedelta(days=10), "label": "negative", "score": -0.5, "rating": 1},
        {"created_at": base - timedelta(days=30), "label": "positive", "score": 0.5, "rating": 5},
    ]
    cur, prev = split_periods(items, base, days=7)
    assert len(cur) == 1 and len(prev) == 1
