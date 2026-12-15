# Case Study — Sample-Data Week (Spotify demo dataset)

> Generated from the bundled sample dataset (344 reviews: 163 Play, 109 App Store,
> 72 CSV; last 8 weeks). Numbers below were produced by the actual system
> (`scripts/ingest.py --use-sample-data`, then the weekly window ending at the
> latest review date). Re-running the generator reproduces the same story.

## The week in one paragraph
In the most recent 7 days of sample data (38 reviews), average sentiment fell
**0.01 → −0.09 week-over-week (▼ declining)**, negative share rose **55.3% → 63.2%**
(+7.9 pts), and average rating slipped to **2.37/5**. The App Store was the
unhappiest source (avg sentiment −0.38, 81.8% negative).

Weekly average sentiment across the full sample (computed from the DB):

```mermaid
xychart-beta
    title "Average sentiment by week — sample dataset (344 reviews)"
    x-axis ["Oct 21", "Oct 28", "Nov 04", "Nov 11", "Nov 18", "Nov 25", "Dec 02", "Dec 09"]
    y-axis "Avg sentiment" -0.2 --> 0.5
    line [0.25, 0.36, 0.41, 0.19, 0.28, 0.30, 0.01, -0.09]
```

The break is in the final two weeks: negative share jumps 29% → 55% → 63%
while the crash/ad templates dominate new reviews — exactly the pattern the
dashboard headline and PDF executive summary surface automatically.

## Top issues that week (auto-prioritised)
| Priority | Issue | Negative reviews | Signal |
|---|---|---|---|
| ■ Critical | Crashes & bugs | 12 of 12 | Spike coincides with “since the update…” language |
| ■ Critical | Downloads & offline | 5 of 7 | Downloads disappearing after restart |
| ■ High | Playback problems | 4 of 4 | Buffering/pausing mid-song |
| ■ High | Updates & changes | 3 of 3 | Users blame the recent release |
| ■ High | Ads | 3 of 3 | “Too many annoying ads” |

## What a product manager should do (decision-ready output)
1. **Roll back / hotfix the release** — three separate Critical/High issues
   (crashes, playback, updates) all reference the same update window.
2. **Check the offline-download pipeline** — a distinct Critical cluster, not update-linked.
3. **Watch ads density** — only 3 reviews this week but 100% negative and rising vs earlier weeks.

## Why this output is trustworthy for a demo
- Same numbers in dashboard, API and PDF (one `stats_service`).
- Every issue links to verbatim example reviews.
- Performance: 344 reviews ingested + sentiment-analysed locally in ~1–2 s
  (short sample texts), comfortably above the 1,000/hour target.
- Sentiment sanity check: 9/10 on a small hand-labelled set of obvious
  sentences (VADER limits: sarcasm/non-English may misclassify — confidence
  scores flag uncertainty).

## Live-source proof (2026-12-14, this machine)
`python scripts/ingest.py --source all --count 20` against the public Spotify
app returned **Play: 20 fetched/inserted, App Store: 50 fetched/inserted**,
70/70 analysed — no API keys used. (App Store RSS returns the ~50 most recent
reviews for the `us` storefront.) The same result was reproduced inside a
fresh Docker container: `POST /ingest/sample-data` seeded 344 reviews and
`/issues/top` returned Crashes & bugs as Critical with score 108.99.
