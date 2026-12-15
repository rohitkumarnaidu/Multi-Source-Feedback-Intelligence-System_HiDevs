# System Architecture

```mermaid
flowchart LR
    subgraph Sources
        PLAY[Google Play Store<br/>google-play-scraper · keyless]
        APP[Apple App Store RSS<br/>itunes customerreviews · keyless]
        CSV[Survey CSV exports<br/>upload / CLI]
    end
    subgraph Fetchers
        F1[fetchers/play_store.py]
        F2[fetchers/app_store.py]
        F3[fetchers/csv_importer.py]
        BASE[fetchers/base.py<br/>FeedbackRecord + retries]
    end
    PLAY --> F1
    APP --> F2
    CSV --> F3
    F1 --> BASE
    F2 --> BASE
    F3 --> BASE
    BASE --> ING[services/ingestion_service<br/>dedupe + ingestion_run log]
    ING --> DB[(SQLite default<br/>DATABASE_URL → Postgres ready<br/>Alembic migrations)]
    DB --> ANA[services/analysis_service]
    ANA --> SENT[analysis/sentiment.py<br/>VADER + confidence]
    ANA --> TOP[analysis/topics.py<br/>keyword issues + feature requests]
    SENT --> DB
    TOP --> DB
    DB --> STATS[services/stats_service<br/>single source of truth]
    STATS --> DASH[Streamlit dashboard<br/>app.py + dashboard/charts.py]
    STATS --> API[FastAPI<br/>/docs OpenAPI]
    STATS --> PDF[reporting/pdf_report.py<br/>ReportLab + matplotlib charts]
    DASH --> PDF
```

## Module responsibilities
| Module | Responsibility | Must not know about |
|---|---|---|
| `src/fetchers/` | Fetch + parse one source into `FeedbackRecord` | DB, sentiment, UI |
| `src/services/ingestion_service.py` | Persist + dedupe + run log | Scraping details |
| `src/analysis/` | Pure logic: sentiment (VADER), topics, prioritisation formula, trends | DB, Streamlit |
| `src/services/analysis_service.py` | Batch-apply analysis to pending rows | HTTP/UI |
| `src/services/stats_service.py` | All read queries/aggregates | Rendering |
| `src/api/`, `app.py`, `src/reporting/` | Thin presentation layers over services | Business rules |

## Data flow
1. A fetcher returns normalised `FeedbackRecord`s (retry ×3, backoff).
2. Ingestion dedupes on `(source, external_id, app_id)` and logs an `ingestion_run` row — re-runs are safe.
3. Analysis attaches `sentiment_result` (label/score/confidence/model) and links feedback → issues.
4. Dashboard, API and PDF all read through `stats_service`, so their numbers always agree.
5. Priority: `negative_count × (1 + neg_ratio) × (1 + max(0, −avg_sentiment))`; **Critical** = ≥5 reviews, ≥60% negative, negative average sentiment.

## Scaling note
SQLite is the default for a single-host demo. For 10× load, point `DATABASE_URL` at Postgres (same SQLAlchemy models/Alembic migrations) and run the API/dashboard as separate Docker services — no code change needed.
