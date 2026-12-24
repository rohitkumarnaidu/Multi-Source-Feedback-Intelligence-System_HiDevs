# Multi-Source Feedback Intelligence System

[![tests](https://img.shields.io/github/actions/workflow/status/rohitkumarnaidu/Multi-Source-Feedback-Intelligence-System_HiDevs/pytest.yml?branch=main)](https://github.com/rohitkumarnaidu/Multi-Source-Feedback-Intelligence-System_HiDevs/actions/workflows/pytest.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)

Aggregates feedback from **Google Play Store**, **Apple App Store (RSS)** and
**survey CSV exports** — keyless, no API keys needed — then analyses sentiment
(VADER with confidence scores), detects trends, flags critical issues by
negative frequency × negativity, and serves a **Streamlit dashboard**,
a **FastAPI/OpenAPI service** and **weekly PDF reports**.

Demo app (public): **Spotify** (`com.spotify.music` / App Store `324684580`) —
change two ids in `.env` to monitor any other app.

> Plan of record: [`requirements.md`](requirements.md) · [`TODO.md`](TODO.md)
> Docs: [Architecture](docs/architecture.md) · [Installation](docs/installation.md) ·
> [User manual](docs/user_manual.md) · [API guide](docs/api_guide.md) ·
> [Maintenance & troubleshooting](docs/maintenance.md) · [Case study](docs/case_study.md) ·
> [Video walkthrough script](docs/video_walkthrough.md)
>
> **Status (2026-12-24):** Phases 0–9 done & verified (41 tests, ~95% coverage,
> live Play + App Store fetch verified, GitHub Actions CI, pinned deps, MIT
> licence, Docker DB now persisted in its volume). Only required item left:
> record the Phase 10 video walkthrough — see [`TODO.md`](TODO.md).
> Needs **Python 3.11+** (3.11 in Docker/Codespaces, also verified on 3.14).

## GitHub Codespaces — zero-install (recommended for reviewers)
This repo ships [`.devcontainer/devcontainer.json`](.devcontainer/devcontainer.json):
open the repo on GitHub → **Code → Codespaces → Create codespace** (or
`.github.dev`). Python 3.11 + VS Code Python extensions are provisioned and
`pip install -r requirements.txt` runs automatically on create; ports
**8501** (dashboard) and **8000** (API) are forwarded — open them from the
**Ports** tab, not `localhost`. Then:
```sh
python scripts/ingest.py --use-sample-data   # offline demo, 344 reviews
streamlit run app.py                         # forwarded :8501 URL -> dashboard
uvicorn src.api.main:app --port 8000         # optional: :8000/docs Swagger
```
No secrets/keys needed. Full notes (rebuild caveat, DB volatility):
[`docs/installation.md` — Option C](docs/installation.md#option-c--github-codespaces-no-install).

## Quickstart — offline demo (2 minutes, no network)
```sh
pip install -r requirements.txt
python scripts/ingest.py --use-sample-data     # 344 sample reviews -> SQLite -> VADER analysis
streamlit run app.py                            # http://localhost:8501  (click "Load sample data" if your DB is empty, or just open after ingest)
```
In the dashboard (editorial weekly-briefing layout): read the headline +
KPI strip (30-second answer), try the sidebar filters (`7d`/`30d`/`All`
presets, source, sentiment, rating, search), check the ranked issues table
(**■ CRITICAL — Crashes & bugs** first), then **Generate weekly PDF report**.

![Dashboard — headline, KPI strip and sentiment trend](docs/screenshots/dashboard.png)

## Live data
```sh
python scripts/ingest.py --source all --count 200     # Play (google-play-scraper) + App Store RSS
python scripts/ingest.py --source csv --csv survey_export.csv
python scripts/make_report.py --output weekly_report.pdf
./scripts/weekly.sh   # same pipeline end-to-end (FR-8; cron example in docs/maintenance.md)
```
Verified live against Spotify: Play 20/20 and App Store 50/50 fetched+analysed
(App Store RSS caps at ~50 most-recent per storefront). Re-running ingestion
never duplicates reviews.

## API (OpenAPI/Swagger)
```sh
uvicorn src.api.main:app --port 8000     # Swagger UI: http://localhost:8000/docs
curl -X POST localhost:8000/ingest/sample-data
curl localhost:8000/feedbacks/1
curl "localhost:8000/issues?limit=3"
curl "localhost:8000/reports/weekly?days=7" -o weekly_report.pdf
```

## Docker
```sh
docker compose up --build   # dashboard :8501, API :8000
```

## Tests
```sh
python -m pytest tests -q                          # 41 tests, offline (fixtures, no network)
python -m pytest tests -q --cov=src --cov-report=term-missing   # ~95% coverage of src/
# Same suite runs in GitHub Actions (.github/workflows/pytest.yml) on every push/PR.
alembic upgrade head                                # create schema via migrations
```

## How it works

```mermaid
flowchart LR
    SRC[Play Store · App Store RSS · CSV] --> F[Fetchers<br/>normalise · retry x3]
    F --> ING[Ingestion<br/>dedupe · run log]
    ING --> DB[(SQLite feedback.db<br/>Postgres-ready)]
    DB --> ANA[Analysis<br/>VADER sentiment + confidence<br/>keyword issues]
    ANA --> DB
    DB --> STATS[stats_service<br/>single source of truth]
    STATS --> DASH[Streamlit dashboard<br/>weekly briefing]
    STATS --> API[FastAPI /docs]
    STATS --> PDF[Weekly PDF report]
    DASH --> PDF
```

Full diagrams (sequence, ER schema, deployment, design system):
[`docs/architecture.md`](docs/architecture.md).

Priority score: `negative_count × (1 + neg_ratio) × (1 + max(0, −avg_sentiment))`.
**Critical** = ≥5 reviews, ≥60% negative, negative average sentiment.

## Configuration
Copy `.env.example` to `.env` if you need overrides. Key vars:
`DATABASE_URL` (SQLite default; Postgres-ready), `PLAY_PACKAGE_ID`,
`APPSTORE_APP_ID`, `APPSTORE_COUNTRY`, `PLAY_COUNT`, `PLAY_LANG`, `PLAY_COUNTRY`, `LOG_LEVEL`.
No secrets are required by any MVP source; never commit `.env`.

## Known limitations (honest list)
- Play scraping is unofficial → Google may rate-limit; failures are logged in
  `ingestion_run` and never block other sources. Bundled sample data keeps the demo offline-safe.
- App Store RSS: ~50 most-recent reviews, one storefront per fetch.
- VADER is lexicon-based, English-centric: sarcasm/non-English can misclassify;
  per-review confidence flags uncertainty.
- Keyword topics are transparent rules, so generic words can occasionally group
  unrelated reviews (examples are shown for human verification).
