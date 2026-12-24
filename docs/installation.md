# Installation & Setup Guide

**No API keys are required** for any source in this project:
Google Play fetching uses the keyless `google-play-scraper`, the App Store
uses Apple's public RSS feed, and CSV import is a local file. The demo app is
the public **Spotify** app — change ids in `.env` to monitor any other app.

## Setup at a glance

```mermaid
flowchart TD
    A[Clone/open repo] --> B{Local, Docker or Codespaces?}
    B -->|Local| C[venv + pip install -r requirements.txt]
    B -->|Docker| D[docker compose up --build]
    B -->|Codespaces| D2[.devcontainer: Python 3.11<br/>postCreate installs requirements.txt]
    C --> E{Sample or live data?}
    D --> E
    D2 --> E
    E -->|Sample offline| F[python scripts/generate_sample_data.py<br/>python scripts/ingest.py --use-sample-data]
    E -->|Live public app| G[python scripts/ingest.py --source all --count 200]
    F --> H[streamlit run app.py :8501]
    G --> H
    H --> I{Need the API too?}
    I -->|Yes| J[uvicorn src.api.main:app :8000<br/>Swagger at /docs]
    I -->|No| K[Done — dashboard only]
    J --> K
```

## Option A — Local (Python 3.11+)
```sh
git clone <this-repo> && cd Multi-Source-Feedback-Intelligence-System_HiDevs
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # optional — defaults already point at Spotify + SQLite

# 1) Offline demo with bundled sample data (344 reviews, ~2 seconds):
python scripts/generate_sample_data.py   # only needed if data/sample/sample_reviews.csv is missing
python scripts/ingest.py --use-sample-data

# 2) Dashboard:
streamlit run app.py            # http://localhost:8501

# 3) Optional API (Swagger UI at /docs):
uvicorn src.api.main:app --port 8000

# 4) Optional weekly PDF:
python scripts/make_report.py --output weekly_report.pdf
```

### Live data instead of sample data
```sh
python scripts/ingest.py --source all --count 200        # Play + App Store (Spotify)
python scripts/ingest.py --source csv --csv path/to/export.csv
```
Re-running is safe: duplicates are skipped automatically.

## Option B — Docker
```sh
docker compose up --build
# Dashboard: http://localhost:8501   API + Swagger: http://localhost:8000/docs
```
Data persists in the `feedback-data` volume — compose sets
`DATABASE_URL=sqlite:////app/data-db/feedback.db`, i.e. the DB file lives
*inside* the mounted volume. On first open, click
**“Load sample data”** in the dashboard to seed the demo.

## Option C — GitHub Codespaces (no install)
This repo includes [`.devcontainer/devcontainer.json`](../.devcontainer/devcontainer.json),
so GitHub Codespaces (and VS Code Dev Containers) build a reproducible env
instead of GitHub's generic multi-language default image:

- **Base:** Debian Bookworm + Python **3.11** (matches `Dockerfile`'s
  `python:3.11-slim`) + Git feature.
- **On create (`postCreateCommand`):** `pip install -r requirements.txt` runs automatically.
- **Extensions:** Python + Pylance are installed for everyone opening the Codespace.
- **Ports:** `8501` (dashboard, auto-open browser) and `8000` (API) are
  forwarded and labelled in the **Ports** tab — use those URLs, not `localhost`
  (in a Codespace `localhost:8501` inside the browser points at *your* machine).
- **Env:** `DATABASE_URL`/`LOG_LEVEL` defaults are set in the devcontainer;
  copy `.env.example` → `.env` only if you want to change app ids. **No secrets needed.**

```sh
# inside the Codespace terminal (deps were installed on create):
python scripts/ingest.py --use-sample-data   # 344 offline sample reviews
streamlit run app.py                         # -> open forwarded :8501 in Ports tab
uvicorn src.api.main:app --port 8000         # optional -> :8000/docs in Ports tab
python -m pytest tests -q                    # 41 tests, offline
```

> ⚠️ **Two caveats reviewers miss:**
> 1. **Existing Codespaces don't pick this up automatically.** A Codespace
>    created before `.devcontainer/` was added keeps the old default image
>    (e.g. Python 3.14 + Node/Java/Go/… preinstalled, deps not auto-installed).
>    Either create a **new** Codespace from the updated branch, or run
>    **Codespaces: Rebuild Container** from the Command Palette.
> 2. **`feedback.db` is not durable.** It lives in the Codespace workspace and
>    is deleted with the Codespace. Commit/push code (the DB itself is
>    git-ignored) and re-run `--use-sample-data` in any new Codespace.
>    Optional speed-up (repo-owner setting, not code): enable
>    **Prebuilds** under repo *Settings → Codespaces* so new Codespaces start in seconds.

## Configuration (`.env`)
| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./feedback.db` | DB connection (swap in Postgres URL for scale) |
| `PLAY_PACKAGE_ID` | `com.spotify.music` | Google Play app id to monitor |
| `APPSTORE_APP_ID` | `324684580` | Apple App Store id (numeric) |
| `APPSTORE_COUNTRY` | `us` | App Store storefront for the RSS feed |
| `PLAY_COUNT` | `200` | Max Play reviews per fetch |
| `PLAY_LANG` | `en` | Language for Play fetch |
| `PLAY_COUNTRY` | `us` | Country for Play fetch |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

## Database migrations
```sh
alembic upgrade head     # create schema from scratch (or: any app run auto-creates tables for SQLite demo)
alembic downgrade base   # roll back
```

## Verify your setup
```sh
python -m pytest tests -q                    # 41 tests
python -m pytest tests -q --cov=src          # coverage report (>80% required; currently ~95%)
curl http://localhost:8000/health            # {"status":"ok","feedback_count":344}
```
The same suite also runs in GitHub Actions (`.github/workflows/pytest.yml`,
Python 3.11) on every push/PR — see the `tests` badge in the README.
