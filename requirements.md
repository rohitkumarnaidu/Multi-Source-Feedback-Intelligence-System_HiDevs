# Multi-Source Feedback Intelligence System — Requirements

> Status: **Implemented** (Phases 0–9 done & verified; 2026-12-24: 41 tests,
> ~95% coverage, live Play + App Store fetch verified, GitHub Actions CI,
> pinned deps, MIT licence; Phase 10 video recording still pending — see `TODO.md`).
> Repo today: full system — fetchers, VADER analysis, stats service, Streamlit
> dashboard, FastAPI/OpenAPI, weekly PDF, Docker, Alembic, sample data (344 rows).

---

## 1. Project Overview

A Python-based system that aggregates feedback from multiple real-world sources,
analyses it (sentiment, trends, recurring issues), and presents it via a
Streamlit dashboard + stakeholder-ready weekly PDF reports.

**Goal:** Help a product manager monitor app-store reviews/surveys in near
real-time, detect emerging bugs/feature requests automatically, prioritise
issues by frequency × negative sentiment, and generate reports — without
manually reading thousands of reviews.

### Target users
| Persona | Need |
|---|---|
| Product Manager | "Is satisfaction going up/down? What's breaking this week?" in <30 s |
| Support / CX | Flag critical negative issues early, reply/prioritise |
| Developers | Recurring bug reports grouped with examples + frequency |
| Stakeholders/Execs | Weekly PDF summary with charts + top issues, no technical help needed |

### Sources (MVP — at least 2 required, aim for all 3)
1. **Google Play Store reviews** — via `google-play-scraper` (unofficial, no API key).
2. **Apple App Store reviews** — via public RSS feed (no API key), per country/storefront + app id.
3. **CSV survey exports** — file upload / watched folder (Typeform, Google Forms, SurveyMonkey-style exports).

> **Decided:** public app — **Spotify** (`com.spotify.music` on Google Play,
> App Store id `324684580`, country `us`). Configurable via env vars
> (`PLAY_PACKAGE_ID`, `APPSTORE_APP_ID`, `APPSTORE_COUNTRY`) so any app can be
> swapped in. Sample data ships regardless so the demo never depends on live network.

---

## 2. Scope

### In scope (MVP = evaluation criteria)
- Fetch + normalise reviews from ≥2 sources (target: all 3).
- Sentiment classification **with confidence scores**.
- Trend detection (sentiment over time, up/down).
- Issue prioritisation (critical = frequent + strongly negative).
- Streamlit dashboard with filters (date range, source, sentiment, rating, search).
- Weekly PDF report (charts + top issues).
- Modular code: separate fetching / analysis / reporting / dashboard / API.
- Graceful error handling (API limits, network failures, bad CSV rows).
- Setup docs incl. env vars / API keys (none needed for MVP sources — document that).

### Out of scope (MVP)
- Posting replies back to stores automatically (suggest-only is Bonus).
- Native mobile app, voice/image processing (Bonus, §11).
- Auth/multi-tenancy (single-team internal tool; add basic config note only).

### Assumptions / risks
- Play scraping is unofficial → rate-limit/toS risk; must fail gracefully + ship fallback sample data.
- App Store RSS is region-specific and capped (~50 recent reviews/feed); document this.
- CSV schema varies by tool → configurable column mapping + validation errors, never crash.
- Sentiment model: MVP English-only, offline-capable (see §7). Multi-language = Bonus.

---

## 3. Functional Requirements

### FR-1 Multi-source ingestion
- [x] Play fetcher: fetch reviews for a package id (count/lang/country configurable), handle pagination/rate limits, retry with backoff.
- [x] App Store fetcher: fetch RSS (`itunes.apple.com/<country>/rss/customerreviews/id=<app_id>/sortby=mostrecent/json`), parse to common schema.
- [x] CSV importer: upload + CLI path import; map columns (date, text, rating, source/title) via config; validate rows, skip+log bad rows with counts.
- [x] Normalise every source into one common `Feedback` record (see §6): id, source, external_id, app_id, author, rating (1–5), title, text, date, language, url, raw payload.
- [x] Deduplication on `(source, external_id)` — re-running ingestion must not double-count.
- [x] Ingestion run log: source, started/finished, fetched/inserted/skipped/errors.

### FR-2 Sentiment analysis
- [x] Classify each feedback: `positive | neutral | negative` + confidence (0–1) + raw score.
- [x] Store model name/version alongside result (reproducibility).
- [x] Handle edge cases: empty/short text, emoji, ALL-CAPS, sarcasm noted as limitation.
- [x] Batch-process 1,000+ records without manual steps (background/CLI command).

### FR-3 Trend detection
- [x] Daily/weekly aggregates: avg sentiment score, % positive/negative, avg rating — by source and overall.
- [x] Detect direction: increasing / decreasing / flat vs previous period (e.g. WoW delta + % change).
- [x] Surface "emerging" signals: sudden spike in negative reviews or a topic (simple threshold/rule-based is fine for MVP).

### FR-4 Issue / topic extraction & prioritisation
- [x] Extract recurring topics/issues from negative (and feature-request) text — keyword/keyword-phrases + simple clustering or TF-IDF; no heavy ML required for MVP.
- [x] Per issue: name, feedback count, % of negative, avg sentiment/rating, first/last seen, trend, example reviews.
- [x] Priority score = frequency × negativity (document formula in code+docs); rank issues, flag **Critical** (top-N / threshold: high count + strongly negative).
- [x] Feature-request detection: flag texts containing request language ("please add", "wish", "would be nice"…) as a separate category.

### FR-5 Streamlit dashboard
- [x] KPI cards: total feedback, avg rating, % positive/neutral/negative, reviews this period vs last.
- [x] Sentiment trend chart over time (line), source breakdown (pie/bar), rating distribution (histogram/bar).
- [x] Top issues / trending topics table (priority, count, sentiment, examples).
- [x] Filters: **date range, source, sentiment**, rating, search text, app.
- [x] Feedback explorer: paginated table/detail view of individual reviews.
- [x] "Download weekly PDF" button; "Refresh data" button (re-run fetchers).
- [x] Clean layout, empty-state + error messages (no stack traces shown to business users).

### FR-6 Weekly PDF report
- [x] Professional multi-page PDF: title/date/app, executive summary (3–5 bullets, auto-generated from data), KPI table, sentiment trend chart, source comparison, rating distribution, Top issues table (with examples), WoW changes, methodology/footer note.
- [x] Charts embedded as images (matplotlib), generated from same data layer as dashboard.
- [x] Selectable period (default: last 7 days) + source filter; filename includes app + date range.

### FR-7 API (supports OpenAPI deliverable)
- [x] FastAPI app exposing: `GET /health`, `GET /feedbacks` (filters+paging), `GET /feedbacks/{id}`, `GET /stats/summary`, `GET /trends`, `GET /issues`, `GET /issues/top`, `POST /ingest/play`, `POST /ingest/appstore`, `POST /ingest/csv`, `GET /reports/weekly` (PDF).
- [x] Auto OpenAPI/Swagger UI at `/docs`; request/response schemas validated (Pydantic).

### FR-8 Scheduling / demo data
- [x] CLI + cron entry to run ingestion→analysis→report weekly (`scripts/weekly.sh`; cron/systemd example in `docs/maintenance.md`).
- [x] Built-in sample dataset loader (`--use-sample-data`) so dashboard/report work offline with zero network/keys.

---

## 4. Non-Functional Requirements

| Area | Requirement | How verified |
|---|---|---|
| Performance | Process 1,000+ feedbacks/hour; dashboard queries <2 s on sample data | Timed ingest/analysis run noted in README |
| Reliability | <1% error rate on valid inputs; failures logged, never silent | Error handling tests (§9) |
| Scalability | Handle 10× load without architecture change (same schema, DB swap SQLite→Postgres) | Documented; DB via SQLAlchemy |
| Usability | Business user answers "how are we doing?" in <30 s, no technical help | Dashboard defaults to KPIs + top issues above the fold |
| Maintainability | <2 h/week ops; config in `.env` only; structured logs | Docs: maintenance guide |
| Security | No secrets in repo; `.env` git-ignored; validate all uploads | `.gitignore` + example `.env.example` |
| Portability | Runs via `pip install -r requirements.txt` **and** Docker | Dockerfile + compose smoke test |
| Testability | >80% coverage on core (fetchers-parsers, analysis, prioritisation, API) | `pytest --cov` report |

---

## 5. Proposed Architecture / Module Layout

```
Multi-Source-Feedback-Intelligence-System_HiDevs/
├── app.py                    # Streamlit entrypoint (thin)
├── src/
│   ├── config.py             # settings from .env
│   ├── db/                   # models.py, session.py, migrations/
│   ├── fetchers/             # base.py, play_store.py, app_store.py, csv_importer.py
│   ├── analysis/             # sentiment.py, topics.py, trends.py, prioritisation.py
│   ├── services/             # ingestion_service.py, stats_service.py
│   ├── api/                  # main.py, routes/
│   ├── dashboard/            # pages/components, charts.py
│   └── reporting/            # pdf_report.py, charts.py
├── scripts/                  # ingest.py, run_analysis.py, make_report.py
├── tests/                    # unit/ + integration/ + fixtures/
├── data/sample/              # sample CSV/JSON (offline demo)
├── docs/                     # architecture, integration guide, user manual, troubleshooting
├── Dockerfile / docker-compose.yml
├── .devcontainer/ (Codespaces, Python 3.11) · .github/workflows/pytest.yml (CI) · LICENSE (MIT)
└── requirements.txt (pinned) / .env.example
```
Rule: fetchers know nothing about sentiment; analysis knows nothing about
Streamlit; dashboard & PDF both read from `services/` — one source of truth.

---

## 6. Data Model (DB schema — SQLite MVP, Postgres-ready)

- **feedback**: `id, source(play|appstore|csv), external_id, app_id, author, rating, title, text, created_at, language, url, raw_json, ingested_at` — unique `(source, external_id, app_id)`.
- **sentiment_result**: `feedback_id FK, label, score, confidence, model, created_at`.
- **issue**: `id, name/label, category(bug|feature_request|complaint|praise), keywords, first_seen, last_seen`.
- **feedback_issue**: `feedback_id, issue_id, relevance_score` (many-to-many).
- **ingestion_run**: `id, source, started_at, finished_at, fetched, inserted, skipped, errors, status`.
- **weekly_snapshot** (optional): period aggregates for trend/history & PDF.
- Migrations via Alembic (`alembic upgrade head` must work from empty DB).

---

## 7. Tech Stack (proposed — confirm in Build kickoff)

- Python 3.11+, Streamlit, Plotly (dashboard charts)
- FastAPI + Pydantic (API/OpenAPI), Uvicorn
- `google-play-scraper`, `requests`/`feedparser` (App Store RSS), `pandas` (CSV)
- Sentiment MVP: **VADER (`vaderSentiment`)** — decided. Fast, offline, gives
  compound scores; confidence derived/normalised & documented (see
  `src/analysis/sentiment.py`). DB: **SQLite** decided (Postgres-ready via
  `DATABASE_URL`).
- SQLAlchemy + Alembic, SQLite default (`DATABASE_URL` env to switch to Postgres)
- PDF: `reportlab` (or `fpdf2`) + `matplotlib` charts
- Tests: `pytest`, `pytest-cov`, `httpx`/`TestClient`
- Docker + docker-compose

---

## 8. Error Handling Requirements

- Every fetcher: timeouts, retry (3×, exponential backoff), rate-limit backoff, clear log lines; one source failing must not block others.
- CSV: missing columns/bad dates/empty text → row-level report, import rest.
- DB/API: transaction rollback on failure; API returns proper HTTP codes + `{detail}` messages.
- Dashboard: friendly empty/error states; PDF generation failure shows message, not crash.
- Structured logging everywhere (no bare `print` in `src/`); ingestion errors recorded in `ingestion_run`.

---

## 9. Deliverables Checklist (from brief)

### Code
- [x] Complete source code + README quickstart
- [x] Docker configuration (Dockerfile + compose, one-command run)
- [x] API docs (FastAPI `/docs` OpenAPI/Swagger, + `docs/api_guide.md` with examples)
- [x] DB schema + Alembic migration scripts
- [x] Test suite, **>80% coverage** on core modules (`pytest --cov=src`)
- [x] `.env.example`, pinned `requirements.txt` (exact `==` versions, Python ≥3.11)
- [x] GitHub Actions CI (`.github/workflows/pytest.yml`: tests + coverage on push/PR) + MIT `LICENSE`

### Documentation
- [x] System architecture diagram (`docs/architecture.md` + diagram, e.g. Mermaid)
- [x] Installation & setup guide (local + Docker, env vars, no-key note)
- [x] User manual for business users (dashboard walkthrough, filters, PDF button — screenshots/descriptions)
- [x] API integration guide for developers (endpoints, curl examples)
- [x] Maintenance & troubleshooting guide (rate limits, RSS limits, re-running, DB reset, logs, <2 h/week routine)

### Sample data & demos
- [x] Sample dataset (realistic Play+AppStore+CSV mix, ≥300 rows) in `data/sample/`
- [x] Live demo with pre-loaded data (`--use-sample-data` one command)
- [x] Video walkthrough script/checklist (record in final phase; note: may be "demo script + screenshots" if no recording possible)
- [x] Case-study blurb: 1-page example findings from sample data ("Week of X: negativity +12%, top issue = battery…") — template in docs

---

## 10. Acceptance Criteria (maps 1:1 to Evaluation Criteria)

- [x] **Multi-source:** ≥2 sources fetched & normalised into DB (goal: 3).
- [x] **Sentiment:** label + confidence stored & shown; sanity-checked on labelled sample rows (document accuracy on a small hand-labelled set if claimed).
- [x] **Trends:** WoW direction computed and displayed (dashboard + PDF).
- [x] **Prioritisation:** ranked issue list with explicit Critical flags + documented scoring formula.
- [x] **Dashboard:** filters for date/source/sentiment all functional; KPIs + ≥2 charts visible on load.
- [x] **PDF:** generated weekly report opens, contains charts + top issues + summary.
- [x] **Code quality:** modules above exist; no logic dumped in `app.py`.
- [x] **Error handling:** killing network / bad CSV / bad app id produces logs + friendly message, app stays up.
- [x] **Docs:** a new teammate can run demo from README alone in <10 min.

### Success criteria (brief)
- Technical: 1,000+ feedbacks/hr, <1% errors · Business: actionable top-issues list ·
  User: answer in <30 s · Maintenance: <2 h/week · Scalability: 10× without redesign.

---

## 11. Bonus / Stretch (only after MVP checklist passes)

Real-time alerts on sentiment threshold · predictive forecast · competitor
benchmarking · multi-language sentiment · audio/image feedback · auto-suggested
responses · integration marketplace · mobile app. Track in `TODO.md` Bonus
section — do not let these block MVP.

---

## 12. Decisions (resolved at kickoff)

1. Demo app: **public app — Spotify** (`com.spotify.music` / App Store `324684580`, `us`), env-configurable.
2. Sentiment engine: **VADER** (`vaderSentiment`).
3. DB: **SQLite** default (`DATABASE_URL` env allows Postgres later, no code change).
4. Execution order: **one developer, phases sequentially** (TODO Phases 0→10 in order).
5. Video walkthrough: **actual recording** — script + shot list in `docs/video_walkthrough.md`; team records it in Phase 10.
6. Dev environment: **GitHub Codespaces via `.devcontainer/devcontainer.json`** (Python 3.11, deps auto-installed on create, ports 8501/8000 forwarded) — in addition to local + Docker. See `docs/installation.md` Option C.
