"""Sentiment analysis with VADER (vaderSentiment) — decided engine.

Label rule (VADER convention): compound >= +0.05 -> positive,
compound <= -0.05 -> negative, otherwise neutral.

Confidence (derived, documented, 0..1):
- positive: 0.5 + compound/2          (compound 0.05 -> ~0.53, 1.0 -> 1.0 clipped 0.99)
- negative: 0.5 + |compound|/2
- neutral:  max(0.34, 1 - |compound|*4)  (near-zero compound -> high neutral confidence)
- empty text: neutral, score 0.0, confidence 0.34 (explicitly "unknown")
"""
from __future__ import annotations

from dataclasses import dataclass

from src.logging_setup import get_logger

logger = get_logger("analysis.sentiment")

MODEL_NAME = "vaderSentiment"


@dataclass
class Sentiment:
    label: str  # positive | neutral | negative
    score: float  # VADER compound, -1..1
    confidence: float  # 0..1
    model: str = MODEL_NAME


class VaderSentimentAnalyzer:
    def __init__(self, pos_threshold: float = 0.05, neg_threshold: float = -0.05):
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

        self._analyzer = SentimentIntensityAnalyzer()
        self.pos_threshold = pos_threshold
        self.neg_threshold = neg_threshold

    def analyze(self, text: str) -> Sentiment:
        text = (text or "").strip()
        if not text:
            return Sentiment(label="neutral", score=0.0, confidence=0.34)
        scores = self._analyzer.polarity_scores(text)
        compound = float(scores.get("compound", 0.0))
        if compound >= self.pos_threshold:
            label, confidence = "positive", min(0.99, 0.5 + compound / 2)
        elif compound <= self.neg_threshold:
            label, confidence = "negative", min(0.99, 0.5 + abs(compound) / 2)
        else:
            label, confidence = "neutral", min(0.99, max(0.34, 1.0 - abs(compound) * 4))
        return Sentiment(label=label, score=round(compound, 4), confidence=round(confidence, 4))


def get_analyzer() -> VaderSentimentAnalyzer:
    return VaderSentimentAnalyzer()
