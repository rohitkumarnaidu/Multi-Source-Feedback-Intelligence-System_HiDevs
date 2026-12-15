"""Common normalised record + retry helper shared by all fetchers."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Callable, TypeVar

from src.logging_setup import get_logger

logger = get_logger("fetchers.base")

T = TypeVar("T")


@dataclass
class FeedbackRecord:
    """One normalised feedback item, identical shape for every source."""
    source: str  # play | appstore | csv
    external_id: str
    text: str
    created_at: datetime
    app_id: str = ""
    author: str = ""
    rating: float | None = None
    title: str = ""
    language: str = "en"
    url: str = ""
    raw: dict = field(default_factory=dict, repr=False)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["created_at"] = self.created_at
        d["raw_json"] = json.dumps(self.raw, default=str) if self.raw else ""
        d.pop("raw", None)
        return d


def with_retries(fn: Callable[[], T], *, attempts: int = 3, base_delay: float = 1.0,
                 what: str = "operation") -> T:
    """Retry with exponential backoff. Re-raises after the last attempt so
    callers (ingestion service) can log a failed run instead of crashing."""
    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - logged, then retried/raised
            last_exc = exc
            logger.warning("%s failed (attempt %d/%d): %s", what, attempt, attempts, exc)
            if attempt < attempts:
                time.sleep(base_delay * (2 ** (attempt - 1)))
    assert last_exc is not None
    raise last_exc
