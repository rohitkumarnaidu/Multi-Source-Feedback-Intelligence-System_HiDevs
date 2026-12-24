# User Manual — for business users (Product Managers, Support, Stakeholders)

You do **not** need any technical knowledge for this dashboard. Everything
below is done in the browser at `http://localhost:8501` (in GitHub Codespaces:
the forwarded **8501** URL from the **Ports** tab — see Installation Option C).
The page is a
weekly briefing: a headline that states the finding, a strip of key
figures, then the evidence underneath.

![Dashboard — headline, KPI strip and sentiment trend](screenshots/dashboard.png)

## How to read this page (30 seconds)

```mermaid
flowchart LR
    A[Open dashboard] --> B[Read headline + dek:<br/>is sentiment rising or falling?]
    B --> C[Scan the KPI strip<br/>reviews · sentiment · % negative · rating]
    C --> D[Section 01: trend chart<br/>when did it move?]
    D --> E[Section 03: issues table<br/>what do we fix first?]
    E --> F{Need detail?}
    F -->|Yes| G[Section 04 explorer:<br/>read actual reviews]
    F -->|No| H[Section 05:<br/>download the PDF]
    G --> H
```

- **Headline + standfirst** — the finding in one sentence, e.g. *"Customer
  sentiment is declining"*, with the numbers behind it.
- **KPI strip** (four figures, no boxes):
  - **Reviews** — how much feedback is in the selected period.
  - **Average sentiment** — with a small sparkline of the daily trend and
    the change vs the prior period (▼ red = worse).
  - **% negative** — shown in brick red; ▲ means negativity is *rising*.
  - **Average rating** — out of 5.
- Then go to **03 · Issues requiring attention**: the first **■ CRITICAL**
  row is what to fix first.

## Filters (left sidebar)
| Filter | Use it to… |
|---|---|
| `7d` / `30d` / `All` buttons | Jump straight to the last 7 or 30 days, or everything |
| Date range | Compare this week vs last month, or zoom into an incident day |
| Source | See Google Play vs App Store vs survey answers separately |
| Sentiment | Show only unhappy (negative) or delighted (positive) feedback |
| Minimum rating | Ignore 4–5★ praise and focus on low ratings |
| Search | Find every mention of e.g. "ads", "login", "refund" |

Every chart and table updates instantly. If nothing matches, you'll see a
"No feedback matches these filters" message — just widen the filters.

## Reading the charts
- **01 · Sentiment over time** — one navy line: daily average sentiment
  (scale −1 to +1, solid zero line). The number at the right end is the
  latest day. A downward slope = growing dissatisfaction.
- **02 · Composition and sources** — a single stacked bar splitting all
  feedback into Positive (sage) / Neutral (warm grey) / Negative (brick)
  with the percentages labelled; reviews per source as bars, plus a small
  table of average sentiment and % negative per source. Rating
  distribution bars (slate) with the average marked by an ochre dashed line.
- **03 · Issues chart** — negative-review counts per issue. Brick-red bars
  are Critical issues; slate bars are lower priority.

## Top issues (what "Critical" means)
Issues are grouped automatically (crashes, ads, playback, pricing…).
The table is ranked by priority score — **how many** negative reviews an
issue has × **how negative** they are — with a proportional bar, the share
of negative reviews, average rating, and a verbatim customer quote.

Priority is always written as text, never colour alone:
**■ Critical** = at least 5 reviews, at least 60% negative, negative
average sentiment · **■ High** · **■ Medium** · **■ Low**.

## Getting the weekly report for stakeholders
1. Set the date range (defaults to all loaded data; `7d` for this week).
2. Click **Generate weekly PDF report**, then **Download weekly report (PDF)**.
3. The PDF contains an executive summary, KPI comparison vs the previous
   period, charts, and the prioritised top-issues table with examples —
   ready to forward as-is. Its numbers match this page for the same period.

## Refreshing the data
- **Demo:** sidebar button "Refresh sample data" (safe — never duplicates).
- **Live stores:** ask a developer/admin to run
  `python scripts/ingest.py --source all` (see Installation guide), or POST to
  `/ingest/play` / `/ingest/appstore` (see API guide). The dashboard then updates on refresh.

## FAQ
- **Confidence score?** Each review's sentiment shows a confidence (0–1): how sure the analyser is. Low-confidence items are usually short/ambiguous ("top", "ok") — treat them as rough.
- **Can it monitor our app instead of Spotify?** Yes — the app ids live in one config (`.env`); ask a developer to change `PLAY_PACKAGE_ID` / `APPSTORE_APP_ID`.
- **Is my data sent anywhere?** No. Everything runs on your machine/server; Play/App Store fetching reads public reviews only.
