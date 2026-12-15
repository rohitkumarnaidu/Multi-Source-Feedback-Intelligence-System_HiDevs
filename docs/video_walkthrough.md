# Video Walkthrough — Recording Script (actual recording)

Team decision: **record a real video** (not just screenshots). This script
keeps it to ~4–5 minutes. Record with OBS/Loom/etc. at 1080p, zoom 125%.

## Before you hit record (checklist)
- [ ] Fresh DB: `rm -f feedback.db && python scripts/ingest.py --use-sample-data`
- [ ] Terminal ready: `streamlit run app.py` already running, browser at `localhost:8501`
- [ ] Second terminal/tab: API Swagger at `localhost:8000/docs` (`uvicorn src.api.main:app`)
- [ ] A generated `weekly_report.pdf` open in a PDF viewer as the finale
- [ ] Close notifications; test microphone (or record silent + voice-over later)

## Shot list (say ≈ this script)
| Time | Screen | Narration / actions |
|---|---|---|
| 0:00 | Title slide or README | “Multi-Source Feedback Intelligence: Play Store, App Store and survey CSVs in one dashboard — no API keys needed.” Show repo layout briefly (`requirements.md`, `TODO.md`). |
| 0:30 | Terminal: ingest command | Run `python scripts/ingest.py --use-sample-data`. Point out: 344 rows, 3 sources, dedupe — “run it again, watch inserted=0.” Run it twice. |
| 1:15 | Dashboard KPIs + trend chart | “Within 30 seconds: sentiment declining, 63% negative this week.” |
| 1:45 | Filters (sidebar) | Set Source=appstore, Sentiment=negative. “Every chart follows the filters.” Clear filters. |
| 2:15 | Top issues | Expand **Crashes & bugs** 🔴 Critical; read one example aloud. Explain priority = negative frequency × negativity. |
| 2:50 | Feedback explorer | Scroll/search “ads”. Show per-review sentiment + confidence. |
| 3:20 | PDF button → download → open PDF | “Same numbers, stakeholder-ready: exec summary, charts, top issues.” Flip through pages. |
| 3:55 | Swagger `/docs` | Show `/issues/top` and `/trends` responding live. Mention OpenAPI deliverable. |
| 4:20 | Code tour (60 s) | `src/fetchers`, `src/analysis`, `src/reporting` — “fetching, analysis and reporting are separate modules.” Mention tests: run `pytest -q` (40 passed, ~95% coverage). |
| 4:50 | Closing | “Live demo needs no keys: Play + App Store fetched for Spotify in testing.” Link docs (`docs/user_manual.md`, `docs/case_study.md`). |

## After recording
- [ ] Export MP4 (720p+), name `feedback_intelligence_walkthrough.mp4`
- [ ] Add the file/link to the submission (and this folder if size permits; otherwise link in README)
- [ ] Thumbnail = dashboard screenshot with the Critical issue visible
- [ ] Timestamps/chapters from the table above in the video description
