# Video Walkthrough — Recording Script (actual recording)

Team decision: **record a real video** (not just screenshots). This script
keeps it to ~4–5 minutes. Record with OBS/Loom/etc. at 1080p, zoom 125%.

## Before you hit record (checklist)
- [ ] Fresh DB: `rm -f feedback.db && python scripts/ingest.py --use-sample-data`
- [ ] Terminal ready: `streamlit run app.py` already running, browser at `localhost:8501`
- [ ] Second terminal/tab: API Swagger at `localhost:8000/docs` (`uvicorn src.api.main:app`)
- [ ] A generated `weekly_report.pdf` open in a PDF viewer as the finale
- [ ] *Easiest setup:* record inside a fresh GitHub Codespace (`.devcontainer/` auto-installs deps; use the forwarded 8501/8000 URLs from the Ports tab instead of `localhost`)
- [ ] Close notifications; test microphone (or record silent + voice-over later)

## Shot list (say ≈ this script)

```mermaid
timeline
    title Walkthrough chapters (about 5 minutes)
    section Demo
        Intro at 0-00 : repo and plan docs
        Ingest at 0-30 : run pipeline twice, dedupe proof
        Dashboard at 1-15 : headline, KPI strip, trend
        Filters at 1-45 : 7d preset, source, sentiment
        Issues at 2-15 : ranked table, verbatim quote
        Explorer at 2-50 : search and confidence bars
    section Deliverables
        PDF at 3-20 : generate, download, flip pages
        API at 3-55 : Swagger issues-top live
        Code and tests at 4-20 : modules, pytest 41 passed
        Closing at 4-50 : docs and case study links
```

| Time | Screen | Narration / actions |
|---|---|---|
| 0:00 | Title slide or README | “Multi-Source Feedback Intelligence: Play Store, App Store and survey CSVs in one weekly briefing — no API keys needed.” Show repo layout briefly (`requirements.md`, `TODO.md`). |
| 0:30 | Terminal: ingest command | Run `python scripts/ingest.py --use-sample-data`. Point out: 344 rows, 3 sources, dedupe — “run it again, watch inserted=0.” Run it twice. |
| 1:15 | Dashboard headline + KPI strip | Click the `7d` preset. “The headline states the finding: sentiment declining, and this week 63% of reviews are negative.” Point at the sparkline + brick-red % negative. |
| 1:45 | Filters (sidebar) | Set Source=App Store, Sentiment=Negative. “Every chart follows the filters.” Clear filters / press All. |
| 2:15 | Section 03 issues table | Point at row 1: **■ CRITICAL — Crashes & bugs**; read its quote aloud. Explain priority = negative frequency × negativity, and that priority is written as text, not just colour. |
| 2:50 | Feedback explorer (04) | Search “ads”. Show per-review sentiment + confidence progress bars. |
| 3:20 | PDF button (05) → download → open PDF | “Same numbers, stakeholder-ready: exec summary, charts, top issues.” Flip through pages. |
| 3:55 | Swagger `/docs` | Show `/issues/top` and `/trends` responding live. Mention OpenAPI deliverable. |
| 4:20 | Code tour (60 s) | `src/fetchers`, `src/analysis`, `src/reporting` — “fetching, analysis and reporting are separate modules.” Mention tests: run `pytest -q` (41 passed, ~95% coverage) and show the passing `tests` badge / Actions run on the repo page. |
| 4:50 | Closing | “Live demo needs no keys: Play + App Store fetched for Spotify in testing.” Link docs (`docs/user_manual.md`, `docs/case_study.md`). |

## After recording
- [ ] Export MP4 (720p+), name `feedback_intelligence_walkthrough.mp4`
- [ ] Add the file/link to the submission (and this folder if size permits; otherwise link in README)
- [ ] Thumbnail = [`docs/screenshots/dashboard.png`](screenshots/dashboard.png) (headline + KPI strip visible)
- [ ] Timestamps/chapters from the table above in the video description
