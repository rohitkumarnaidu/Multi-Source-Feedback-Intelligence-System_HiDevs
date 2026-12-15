import pytest

from src.analysis.sentiment import VaderSentimentAnalyzer


@pytest.fixture(scope="module")
def analyzer():
    return VaderSentimentAnalyzer()


def test_strong_positive(analyzer):
    r = analyzer.analyze("I absolutely love this! Fantastic, wonderful, amazing experience!")
    assert r.label == "positive"
    assert r.score > 0.5
    assert r.confidence > 0.7
    assert r.model == "vaderSentiment"


def test_strong_negative(analyzer):
    r = analyzer.analyze("Terrible, I hate it. Worst buggy crash ever, awful!")
    assert r.label == "negative"
    assert r.score < -0.5
    assert 0 <= r.confidence <= 0.99


def test_neutral_sentence(analyzer):
    r = analyzer.analyze("The app was released on Tuesday for phones.")
    assert r.label == "neutral"
    assert -0.05 < r.score < 0.05


def test_empty_text_is_explicit_unknown(analyzer):
    r = analyzer.analyze("   ")
    assert r.label == "neutral" and r.score == 0.0 and r.confidence == 0.34


def test_confidence_bounds(analyzer):
    for text in ["good", "bad", "the", "love love love", "hate hate hate"]:
        c = analyzer.analyze(text).confidence
        assert 0.3 <= c <= 0.99
