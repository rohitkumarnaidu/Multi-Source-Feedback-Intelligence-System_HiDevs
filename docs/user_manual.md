# User Manual — for business users (Product Managers, Support, Stakeholders)

You do **not** need any technical knowledge for this dashboard. Everything
below is done in the browser at `http://localhost:8501`.

## The 30-second answer
Open the dashboard (sample data loaded) and read the top row:
- **Feedback in range** — how many reviews you have.
- **Avg sentiment + “vs prev period”** — are customers happier or unhappier than the previous equal-length period? ⬆️ improving / ⬇️ declining.
- **% negative** — share of unhappy feedback.
- **Trend (WoW)** — the one-word summary.

Then scroll to **🚨 Top issues**: the first 🔴 Critical item is what to fix first.

## Filters (left sidebar)
| Filter | Use it to… |
|---|---|
| Date range | Compare this week vs last month, or zoom into an incident day |
| Source | See Play Store vs App Store vs survey answers separately |
| Sentiment | Show only unhappy (negative) or delighted (positive) feedback |
| Minimum rating | Ignore 4–5★ praise and focus on low ratings |
| Search | Find every mention of e.g. “ads”, “login”, “refund” |

Every chart and table updates instantly; if nothing matches you’ll see a
friendly “no feedback matches” message — just widen the filters.

## Reading the charts
- **Sentiment trend** — average sentiment per day (blue) and % negative (red dotted). A downward slope = growing dissatisfaction.
- **Sentiment mix** — overall positive / neutral / negative split.
- **Feedback by source** — where the feedback is coming from.
- **Rating distribution** — how star ratings spread out.
- **Top issues chart** — negative-review count per recurring issue; red = Critical.

## Top issues (what “Critical” means)
Issues are grouped automatically (crashes, ads, playback, pricing…).
Priority combines **how many** negative reviews an issue has and **how
negative** they are. 🔴 **Critical** = at least 5 reviews, at least 60%
negative, negative average sentiment. Click an issue to expand example
reviews in customers’ own words.

## Getting the weekly report for stakeholders
1. Set the date range (defaults to all loaded data).
2. Click **📄 Generate weekly PDF report**, then **⬇️ Download**.
3. The PDF contains an executive summary, KPI comparison vs previous
   period, charts, and the prioritised top-issues table with examples —
   ready to forward as-is.

## Refreshing the data
- **Demo:** sidebar button “Refresh: load sample data” (safe — never duplicates).
- **Live stores:** ask a developer/admin to run
  `python scripts/ingest.py --source all` (see Installation guide), or POST to
  `/ingest/play` / `/ingest/appstore` (see API guide). The dashboard then updates on refresh.

## FAQ
- **Confidence score?** Each review’s sentiment shows a confidence (0–1): how sure the analyser is. Low-confidence items are usually short/ambiguous (“top”, “ok”) — treat them as rough.
- **Can it monitor our app instead of Spotify?** Yes — the app ids live in one config (`.env`); ask a developer to change `PLAY_PACKAGE_ID` / `APPSTORE_APP_ID`.
- **Is my data sent anywhere?** No. Everything runs on your machine/server; Play/App Store fetching reads public reviews only.
