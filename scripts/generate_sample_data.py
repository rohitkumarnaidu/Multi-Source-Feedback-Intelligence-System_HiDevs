"""Generate deterministic sample data (seed=42) at data/sample/sample_reviews.csv.

≥300 rows over the last 8 weeks, mixed play/appstore/csv sources.
Deliberate story baked in (used by docs/case_study.md):
- Recent weeks: more 'Crashes & bugs' + 'Ads' negatives -> sentiment trending DOWN.
- Older weeks: more praise for recommendations/audio quality.
Regenerate with: python scripts/generate_sample_data.py
"""
from __future__ import annotations

import csv
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import BASE_DIR

OUT = BASE_DIR / "data" / "sample" / "sample_reviews.csv"

POSITIVE = [
    ("Love the new recommendations, it keeps finding great songs for me!", 5, "Recommendations & discovery"),
    ("Sound quality is great and the bass is perfect on my headphones.", 5, "Audio quality"),
    ("Been using premium for a year, playlists sync offline perfectly.", 5, None),
    ("Discovery is amazing, I found so many new artists this week.", 4, "Recommendations & discovery"),
    ("The app is clean, fast and works flawlessly every day.", 5, None),
    ("Downloads work great offline on flights, never had a problem.", 4, "Download & offline"),
    ("Really happy, the suggested songs feature is spot on.", 4, "Recommendations & discovery"),
    ("Great experience, customer support replied within an hour when I asked.", 4, "Customer support"),
]
NEGATIVE_CRASH = [
    ("The app crashes every time I open a playlist since the update, terrible and frustrating.", 1),
    ("It keeps freezing and the playback stops midway through songs, hate it.", 2),
    ("Crashes constantly on my phone, update broke everything, worst bug ever.", 1),
    ("Song stops and buffering keeps pausing playback all the time, annoying.", 2),
    ("The app freezes when I try to download songs offline, so frustrating.", 1),
    ("It crashed three times today while playing music, awful experience.", 1),
    ("Playback stutters and tracks skip by themselves, very buggy and broken.", 2),
    ("Since the new update it crashes on login almost every time, terrible.", 1),
]
NEGATIVE_ADS_PRICE = [
    ("Too many annoying ads between every song now, it's unusable and I hate it.", 1),
    ("Premium is too expensive for students, ridiculous price went up again.", 2),
    ("Adverts play louder than the music and there are so many ads, worst experience.", 2),
    ("Charged twice for my subscription and support never responded, terrible billing.", 1),
    ("The paywall for offline downloads is ridiculous at this price, awful value.", 2),
    ("Commercials every two songs, I hate all these annoying ads.", 1),
]
NEGATIVE_MISC = [
    ("Shuffle repeats the same songs and ignores my playlists.", 2),
    ("Can't find my downloaded songs, downloads disappear after restart.", 2),
    ("Login fails with a verification error and my password is rejected.", 1),
    ("Battery drains so fast with this app running in the background.", 2),
    ("The new interface is confusing and hard to navigate.", 2),
    ("After the update my playlists changed and features were removed.", 2),
    ("Support never responded to my refund request.", 1),
    ("The app is so slow and sluggish on my older phone.", 2),
]
FEATURE_REQUESTS = [
    ("Would be nice if you could add a sleep timer for podcasts.", 4),
    ("Please add support for lyrics sync on the lock screen.", 3),
    ("I wish there was a way to share playlists with friends easily.", 4),
    ("It would be great if you could add folder organisation for downloads.", 3),
    ("Feature request: please add a dark mode schedule option.", 4),
    ("Can you add an equalizer preset for podcasts? Would love that.", 3),
]
NEUTRAL = [
    ("It's okay, does the job but nothing special.", 3),
    ("Works fine most days, occasionally the shuffle is odd.", 3),
    ("Decent app, battery use could be better but acceptable.", 3),
    ("Pretty good overall, login was slow once this week.", 3),
]

AUTHORS = ["alex_r", "priya.k", "mike92", "sara_m", "john.doe", "emma_w", "rohit_s",
           "lisa_ray", "david_c", "nina_p", "omar_f", "jane_smith", "karan_t", "mia_l"]


def main() -> Path:
    rng = random.Random(42)
    rows = []
    now = datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)
    counters = {"play": 0, "appstore": 0, "csv": 0}

    def add(text, rating, source, when):
        counters[source] += 1
        prefix = {"play": "play", "appstore": "app", "csv": "csv"}[source]
        rows.append({
            "external_id": f"sample-{prefix}-{counters[source]:04d}",
            "source": source, "app_id": "com.spotify.music",
            "author": rng.choice(AUTHORS), "rating": rating,
            "title": text[:60], "text": text,
            "date": when.strftime("%Y-%m-%d %H:%M:%S"),
        })

    for day_offset in range(56):  # 8 weeks, oldest first
        when_base = now - timedelta(days=55 - day_offset)
        week = day_offset // 7
        recent = week >= 6          # last 2 weeks: crash/ad problems spike
        n = rng.randint(5, 8)
        for _ in range(n):
            source = rng.choices(["play", "appstore", "csv"], weights=[5, 3, 2])[0]
            when = when_base + timedelta(hours=rng.randint(0, 20), minutes=rng.randint(0, 59))
            roll = rng.random()
            crash_p = 0.34 if recent else 0.08
            ads_p = 0.20 if recent else 0.06
            if roll < crash_p:
                t, r = rng.choice(NEGATIVE_CRASH); add(t, r, source, when)
            elif roll < crash_p + ads_p:
                t, r = rng.choice(NEGATIVE_ADS_PRICE); add(t, r, source, when)
            elif roll < 0.62:
                t = rng.choice(POSITIVE); add(t[0], t[1], source, when)
            elif roll < 0.72:
                t, r = rng.choice(FEATURE_REQUESTS); add(t, r, source, when)
            elif roll < 0.86:
                t = rng.choice(NEUTRAL); add(t[0], t[1], source, when)
            else:
                t, r = rng.choice(NEGATIVE_MISC); add(t, r, source, when)

    rows.sort(key=lambda r: r["date"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows -> {OUT}  sources={counters}")
    return OUT


if __name__ == "__main__":
    main()
