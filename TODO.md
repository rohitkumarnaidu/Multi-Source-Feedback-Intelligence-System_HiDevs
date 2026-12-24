# TODO — Multi-Source Feedback Intelligence System

> Tick boxes as you go. **P0 = blocks evaluation criteria · P1 = deliverable · P2 = polish · ★ = Bonus.**
> Rule: finish a phase's "✅ Check" line before moving on. Assign an owner per phase in kickoff.

**Status (2026-12-14): Phases 0–9 ✅ done & verified** (40 tests at the time, 95% coverage, live Play+App Store fetch verified, Alembic migration verified, Streamlit serves HTTP 200, Docker build + container smoke/E2E verified). Phase 10 remaining: **actual video recording** by the team using `docs/video_walkthrough.md`. Decisions: public app = Spotify, sentiment = VADER, DB = SQLite, sequential single-dev phases, actual recording.
**Update (2026-12-15):** dashboard redesigned twice from user feedback — editorial weekly-briefing UI, then a full colour-token pass on components/charts/metrics (screenshot-verified via headless Chromium); `.gitignore` hardened after repo scan; documentation updated with Mermaid diagrams (architecture, sequence, ER, deployment, setup, API flow, weekly routine, case-study chart, video timeline) and stale UI descriptions fixed. All changes committed and pushed (12 logical commits on `main`).
**Update (2026-12-22):** docs refresh + Codespaces support — added `.devcontainer/devcontainer.json` (Python 3.11, auto `pip install -r requirements.txt`, ports 8501/8000 forwarded; before this the repo had **no** Codespaces config and fell back to GitHub's generic multi-language image); implemented the documented-but-missing `GET /feedbacks/{id}` (404 when absent, +test → **41 tests**); fixed stale `requirements.md` header, `docs/api.md`→`api_guide.md` rename, missing `PLAY_LANG`/`PLAY_COUNTRY` in the env table; added Codespaces sections to README/installation/architecture/maintenance/user-manual. **Still open below.**

**Update (2026-12-24):** submission polish — GitHub Actions CI (`.github/workflows/pytest.yml`, Python 3.11, tests+coverage on push/PR); MIT `LICENSE`; `requirements.txt` pinned to exact verified versions (all support Python ≥3.11); Docker volume bug fixed (`DATABASE_URL=sqlite:////app/data-db/feedback.db` so the DB really lives in the `feedback-data` volume); FR-8 scheduling entry added (`scripts/weekly.sh` + cron/systemd example in `docs/maintenance.md`); flake8 clean on `src/`+`app.py` (unused import, long lines, one-liner statements); Dec-22 docs/Codespaces commit pushed (`3a015df`) and the stale shutdown Codespace deleted (verified — one Codespace remains).

## ⏳ Remaining / next actions (2026-12-24)
- [ ] **P1 — Record the Phase 10 video walkthrough** (`docs/video_walkthrough.md`); link the file in README at submission. *Only required deliverable left — needs a human on camera/mic.* (Interim: dashboard screenshot captured 2026-12-24 in `docs/screenshots/dashboard.png`, linked from README.)
- [ ] **P1 — Verify Codespaces end-to-end on a fresh Codespace** from updated `main` (or Rebuild Container on an old one): deps auto-install, open forwarded 8501/8000, ingest sample data. Pre-existing Codespaces do **not** auto-adopt `.devcontainer/`. (Fresh-venv install of the pinned requirements is the in-repo proxy; the real click-through is a 2-minute owner step.)
- [ ] Optional (repo owner, GitHub Settings → Codespaces): enable **Prebuilds** for faster Codespace starts — settings-only, not code.
- [x] ~~CI (`.github/workflows/pytest.yml`)~~ — added 2026-12-24.
- [x] ~~`LICENSE` file~~ — MIT, added 2026-12-24.
- [x] ~~Pin exact dependency versions~~ — `requirements.txt` pinned 2026-12-24.
- [x] ~~FR-8 scheduling entry~~ — `scripts/weekly.sh` + cron/systemd example, 2026-12-24. Bonus backlog below still untouched (by design — bonus only).
- [x] ~~Commit + push docs/Codespaces update; delete stale Codespaces~~ — done 2026-12-22/24.

---

## Phase 0 — Setup & scaffolding (P0)
- [x] Decide open questions in `requirements.md` §12 (demo app ids, sentiment engine, DB)
- [x] Create folder layout from `requirements.md` §5 (`src/fetchers`, `src/analysis`, `src/db`, `src/api`, `src/dashboard`, `src/reporting`, `tests/`, `data/sample/`, `docs/`)
- [x] Pin dependencies in `requirements.txt` (streamlit, fastapi, uvicorn, pandas, plotly, sqlalchemy, alembic, google-play-scraper, vaderSentiment/textblob, reportlab/fpdf2, matplotlib, pytest, pytest-cov)
- [x] Add `.env.example` (DATABASE_URL, PLAY_PACKAGE_ID, APPSTORE_APP_ID, APPSTORE_COUNTRY) + ensure `.env` is git-ignored
- [x] Add `src/config.py` (settings from env, sane defaults) + structured logging setup
- [x] ✅ Check: `pip install -r requirements.txt` clean on fresh venv; `python -c "import src.config"` works

## Phase 1 — Database layer (P0)
- [x] `src/db/models.py`: feedback, sentiment_result, issue, feedback_issue, ingestion_run (see requirements §6)
- [x] `src/db/session.py`: engine/session factory from `DATABASE_URL` (SQLite default)
- [x] Alembic init + first migration; `alembic upgrade head` from empty DB works
- [x] Repository/service helpers: insert_feedback (dedupe on source+external_id), query with filters
- [x] Seed/sample loader stub (`scripts/seed_sample.py`)
- [x] ✅ Check: create tables, insert 5 rows, re-insert same rows → count unchanged (dedupe proof)

## Phase 2 — Fetchers: multi-source ingestion (P0)
- [x] `fetchers/base.py`: common `Feedback` dataclass + fetcher interface + retry/backoff helper
- [x] `fetchers/play_store.py`: google-play-scraper fetch (package, count, lang, country); unit-test parser on saved JSON fixture
- [x] `fetchers/app_store.py`: RSS/JSON fetch + parse; test on saved fixture (no live network in tests)
- [x] `fetchers/csv_importer.py`: column mapping config, row validation, bad-row report; test with messy CSV fixture
- [x] `services/ingestion_service.py`: run fetcher → normalise → dedupe → save → write ingestion_run log; one source failing ≠ others failing
- [x] `scripts/ingest.py` CLI: `--source play|appstore|csv|all`, `--use-sample-data`
- [x] Sample data: generate/commit ≥300 realistic rows (mixed ratings/sentiments/dates/topics) in `data/sample/`
- [x] ✅ Check: ingest all 3 sources (live or sample) → DB has rows from ≥2 sources, clean re-run adds 0 duplicates, failures logged not crashed

## Phase 3 — Analysis (P0)
- [x] `analysis/sentiment.py`: label + score + confidence per feedback, store model/version; handle empty/emoji/short text
- [x] Hand-label ~30-row sanity set; report agreement in docs/README (don't overclaim accuracy)
- [x] `analysis/topics.py`: top keywords/phrases per sentiment class; bug vs feature-request flagging rules
- [x] `analysis/prioritisation.py`: issue aggregation (count, % neg, avg sentiment, trend, examples) + priority score formula + Critical flag — **write formula in docstring**
- [x] `analysis/trends.py`: daily/weekly aggregates, WoW delta & direction (up/down/flat), spike detection
- [x] Batch runner: analyse all unprocessed feedback (`scripts/run_analysis.py`)
- [x] ✅ Check: on sample data, output shows ranked issues with a sensible #1 critical issue + WoW trend; spot-check 10 sentiments by eye

## Phase 4 — API + OpenAPI (P0/P1)
- [x] `src/api/main.py`: FastAPI app, `/health`, Pydantic schemas
- [x] Routes (requirements FR-7): feedbacks list/detail (filters+paging), stats summary, trends, issues, top issues, ingest endpoints, weekly PDF endpoint
- [x] `services/stats_service.py` shared by API + dashboard + PDF (single source of truth)
- [x] ✅ Check: `uvicorn` up → `/docs` Swagger loads, every endpoint returns 200 on sample data, bad params → 422 with detail

## Phase 5 — Streamlit dashboard (P0)
- [x] `app.py` thin entrypoint → `src/dashboard/` pages/components (no business logic in app.py)
- [x] KPI cards row (total, avg rating, % pos/neu/neg, vs-last-period)
- [x] Charts: sentiment trend over time, source breakdown, rating distribution (Plotly)
- [x] Top issues table: priority badge (Critical), count, sentiment, trend arrow, expandable example reviews
- [x] Filters sidebar: date range, source, sentiment, rating, search — all wired to stats service
- [x] Feedback explorer (table + detail), Refresh-data button, Download-PDF button
- [x] Empty/error states friendly for business users (no tracebacks)
- [x] ✅ Check: filters change every chart/table; user can answer "sentiment this week + top issue" in <30 s; PDF button downloads a file

## Phase 6 — PDF weekly report (P0)
- [x] `reporting/charts.py`: matplotlib chart images (trend line, source bars, rating dist)
- [x] `reporting/pdf_report.py`: reportlab/fpdf2 doc — header (app+period), exec summary bullets, KPI table, charts, top-issues table w/ examples, WoW changes, footer/method note
- [x] Auto exec-summary text generated from stats (no hard-coded numbers)
- [x] Period + source selection; filename `weekly_report_<app>_<dates>.pdf`
- [x] ✅ Check: generate from sample data → open PDF, numbers match dashboard for same filters, zero missing charts

## Phase 7 — Docker, config & hardening (P1)
- [x] `Dockerfile` (python slim, install deps, run dashboard or API) + `docker-compose.yml` (app + optional Postgres)
- [x] Rate-limit/network error paths exercised: bad app id, offline, malformed CSV, empty DB
- [x] Logging audit: no stray `print` in `src/`, ingestion errors in `ingestion_run`
- [x] README quickstart: sample-data demo in <10 min, then live-data instructions, env table
- [x] ✅ Check: `docker compose up` → dashboard reachable; kill-network test → app survives with friendly errors

## Phase 8 — Tests >80% coverage (P1)
- [x] Unit: fetcher parsers (saved fixtures), CSV validation, sentiment edge cases, priority scoring, trend math
- [x] Integration: ingest(sample) → analyse → stats → PDF generated; API TestClient smoke tests
- [x] Error-path tests: bad CSV rows skipped, duplicate ingest, empty text sentiment
- [x] Run `pytest --cov=src` — core modules ≥80%; paste/commit coverage note in docs
- [x] ✅ Check: full suite green in CI-style clean run (`pytest -q`)

## Phase 9 — Documentation deliverables (P1)
- [x] `docs/architecture.md` + diagram (Mermaid ok): sources → ingestion → DB → analysis → dashboard/API/PDF
- [x] `docs/installation.md`: local + Docker setup, env vars, sample-data mode (or fold into README + link)
- [x] `docs/user_manual.md`: business-user guide — KPIs, each filter, top issues, downloading PDF (screenshots or step lists)
- [x] `docs/api_guide.md`: endpoints + curl/request examples (mirror Swagger)
- [x] `docs/maintenance.md`: weekly routine (<2 h), log locations, DB reset/re-run, rate-limit & RSS-cap troubleshooting, FAQ
- [x] Case-study 1-pager from sample data + demo script for video walkthrough
- [x] ✅ Check: a teammate who didn't build it runs demo + generates PDF from docs alone

## Phase 10 — Demo & final polish (P1)
- [x] Pre-loaded demo run: sample data seeded by default in demo environment
- [ ] Record video walkthrough *or* finalise scripted demo + screenshots (per §12 decision)
- [x] Performance sanity: time ingest+analysis on 1,000 rows, note result in README
- [x] Final `requirements.txt` freeze, remove dead code/deps, lint pass
- [x] ✅ Check: fresh clone → README steps → dashboard + PDF working, end to end

---

## ★ Bonus backlog (only after Phases 0–10 ✅)
- [ ] ★ Sentiment-threshold alerts (email/Slack/webhook when negativity spikes)
- [ ] ★ Predictive forecast of sentiment (simple time-series extrapolation)
- [ ] ★ Competitor comparison (fetch a rival app id, side-by-side stats)
- [ ] ★ Multi-language sentiment (language detect + model switch)
- [ ] ★ Suggested/auto-drafted responses to reviews
- [ ] ★ Voice/image feedback processing · integration marketplace · mobile app (scope separately if chosen)

---

## Final submission checklist — "what things to check" (broh, verify every line)
- [x] ≥2 live sources ingested (Play + App Store and/or CSV) — prove with ingestion_run + dashboard source breakdown
- [x] Sentiment shows label **and** confidence everywhere (dashboard detail, API, DB)
- [x] Trend direction (WoW up/down) visible in dashboard **and** PDF, numbers agree
- [x] Critical issues flagged with documented priority formula
- [x] Dashboard filters work: date range · source · sentiment (+rating/search)
- [x] PDF: professional, charts embedded, top issues + examples, correct period in filename/header
- [x] Modular files exist (fetching ≠ analysis ≠ reporting ≠ dashboard) — no mega-file
- [x] Network/API failure → graceful log + message, app stays up
- [x] Docker one-command run works; no API keys/secrets committed (check git history/files)
- [x] `pytest --cov` ≥80% on core; tests pass offline (fixtures, no live calls)
- [x] Docs complete: architecture diagram, install guide, user manual, API guide, troubleshooting
- [x] Sample dataset committed; demo runs fully offline with `--use-sample-data`
- [x] README: new user setup → demo in <10 min verified by someone else
