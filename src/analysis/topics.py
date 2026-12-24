"""Rule-based topic/issue extraction + feature-request detection.

Transparent keyword rules (MVP): each topic has display name, category and
trigger phrases. A feedback can belong to several topics. This is deliberate:
product managers can read/edit the rules, unlike a black-box clusterer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Topic:
    name: str
    category: str  # bug | feature_request | complaint | praise
    keywords: tuple[str, ...]


TOPICS: tuple[Topic, ...] = (
    Topic("Crashes & bugs", "bug", (
        "crash", "crashes", "crashed", "bug", "freeze", "freezes", "frozen", "glitch",
        "error", "broken", "not working", "stopped working", "hangs", "lag")),
    Topic("Playback problems", "bug", (
        "playback", "buffering", "keeps pausing", "pauses by itself", "song stops",
        "tracks skip", "skipping songs", "won't play", "will not play", "stutter")),
    Topic("Ads", "complaint", ("ads", "adverts", "advertisements", "too many ads", "commercials")),
    Topic("Premium & pricing", "complaint", (
        "premium", "price", "pricing", "subscription", "too expensive", "paywall",
        "charged", "billing", "costs too much")),
    Topic("Login & account", "bug", (
        "login", "log in", "sign in", "password", "account locked", "logged out",
        "otp", "verification code")),
    Topic("Download & offline", "complaint", (
        "download", "offline", "downloads disappear", "can't download", "cannot download")),
    Topic("Recommendations & discovery", "praise", (
        "recommendations", "discover", "discovery", "suggested songs", "playlists you",
        "new music finds me", "algorithm")),
    Topic("Audio quality", "praise", (
        "sound quality", "audio quality", "bass", "clarity", "quality is great", "great quality")),
    Topic("UI & design", "complaint", (
        "ui", "interface", "design", "layout", "confusing", "hard to find", "cluttered", "ux")),
    Topic("Battery & performance", "bug", (
        "battery", "drains", "performance", "slow", "sluggish", "heavy", "storage", "overheating")),
    Topic("Shuffle & playlists", "complaint", ("shuffle", "repeats the same", "same songs over")),
    Topic("Updates & changes", "complaint", (
        "after the update", "since the update", "new update", "update ruined",
        "changed", "removed feature", "update broke")),
    Topic("Customer support", "complaint", (
        "support", "customer service", "no response", "help desk", "refund")),
)

FEATURE_REQUEST_PHRASES = (
    "please add", "would be nice", "wish there was", "feature request",
    "add a feature", "would love if", "can you add", "suggestion:",
    "it would be great if", "please include", "missing feature",
    "add support for", "i wish",
)


def _matches(text_lower: str, phrases: tuple[str, ...]) -> list[str]:
    hits = []
    for phrase in phrases:
        # word-boundary-ish match for short phrases; substring for multi-word
        if " " in phrase:
            if phrase in text_lower:
                hits.append(phrase)
        elif re.search(rf"\b{re.escape(phrase)}\b", text_lower):
            hits.append(phrase)
    return hits


def is_feature_request(text: str) -> bool:
    return bool(_matches((text or "").lower(), FEATURE_REQUEST_PHRASES))


def extract_topics(text: str) -> list[Topic]:
    """Topics whose keywords appear in the text (order = TOPICS order)."""
    lower = (text or "").lower()
    if not lower:
        return []
    return [t for t in TOPICS if _matches(lower, t.keywords)]


def classify_feedback(text: str) -> list[tuple[Topic, float]]:
    """(topic, relevance) pairs. Relevance = min(1, hits/3) — simple, documented."""
    lower = (text or "").lower()
    out: list[tuple[Topic, float]] = []
    for topic in extract_topics(text):
        hits = len(_matches(lower, topic.keywords))
        out.append((topic, round(min(1.0, hits / 3), 3)))
    if is_feature_request(text):
        out.append((Topic("Feature requests", "feature_request", FEATURE_REQUEST_PHRASES), 1.0))
    return out
