# System Architecture

## System overview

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
    STATS --> DASH[Streamlit dashboard<br/>editorial weekly briefing]
    STATS --> API[FastAPI<br/>/docs OpenAPI]
    STATS --> PDF[reporting/pdf_report.py<br/>ReportLab + matplotlib charts]
    DASH --> PDF
```

## Ingestion & analysis flow

```mermaid
sequenceDiagram
    participant OP as Operator or API client
    participant F as Fetcher (Play / App Store / CSV)
    participant ING as ingestion_service
    participant DB as Database (SQLite)
    participant ANA as analysis_service
    participant STATS as stats_service
    participant UI as Dashboard / API / PDF

    OP->>F: run ingestion (CLI or POST /ingest/*)
    F-->>F: fetch with retry x3, backoff
    F->>ING: normalised FeedbackRecord list
    loop per record
        ING->>DB: insert if (source, external_id, app_id) unseen
        DB-->>ING: inserted or skipped-duplicate
    end
    ING->>DB: write ingestion_run (fetched/inserted/skipped/status)
    OP->>ANA: analyse pending feedback
    ANA->>ANA: VADER sentiment label, score, confidence
    ANA->>ANA: keyword topics + feature-request flags
    ANA->>DB: sentiment_result + feedback_issue links
    UI->>STATS: request summary / trends / top issues
    STATS->>DB: filtered aggregates
    DB-->>UI: numbers (identical across dashboard, API, PDF)
```

## Database schema

```mermaid
erDiagram
    FEEDBACK ||--|| SENTIMENT_RESULT : "has exactly one"
    FEEDBACK ||--o{ FEEDBACK_ISSUE : "tagged with"
    ISSUE ||--o{ FEEDBACK_ISSUE : "applies to"
    INGESTION_RUN {
        int id PK
        string source
        datetime started_at
        int fetched
        int inserted
        int skipped
        int errors
        string status
        text message
    }
    FEEDBACK {
        int id PK
        string source "play | appstore | csv"
        string external_id
        string app_id
        string author
        float rating
        text text
        datetime created_at
        string language
        text raw_json
    }
    SENTIMENT_RESULT {
        int id PK
        int feedback_id FK
        string label "positive | neutral | negative"
        float score "VADER compound -1..1"
        float confidence "0..1"
        string model
    }
    ISSUE {
        int id PK
        string name UK
        string category "bug | feature | complaint | praise"
        text keywords
        datetime first_seen
        datetime last_seen
    }
    FEEDBACK_ISSUE {
        int id PK
        int feedback_id FK
        int issue_id FK
        float relevance_score
    }
```

Unique constraint on `feedback(source, external_id, app_id)` makes every
ingestion idempotent — re-runs insert 0 rows and log duplicates as skipped.

## Deployment

```mermaid
flowchart TB
    USER[Browser] -->|":8501 dashboard"| DASH
    DEV[Developer / curl / Swagger] -->|":8000 API"| API
    subgraph HOST["Docker Compose host"]
        DASH[dashboard<br/>streamlit run app.py]
        API2[api<br/>uvicorn src.api.main:app]
        VOL[(feedback-data volume<br/>feedback.db SQLite)]
        DASH --> VOL
        API2 --> VOL
    end
    API -.-> API2
```

Local (non-Docker) runs use the same two processes against a local
`feedback.db`; Alembic manages schema changes for both. In Docker,
compose sets `DATABASE_URL=sqlite:////app/data-db/feedback.db` so the
DB file lives inside the `feedback-data` volume and persists.

**GitHub Codespaces** runs the same two processes inside
`.devcontainer/devcontainer.json` (Python 3.11, `pip install -r requirements.txt`
on create, ports 8501/8000 forwarded) — see
[Installation — Option C](installation.md#option-c--github-codespaces-no-install).
Without that file GitHub falls back to its generic multi-language image.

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

## Dashboard design system

The dashboard follows evidence-based dashboard guidance (Nielsen Norman Group
on pre-attentive encoding, Microsoft's Power BI dashboard tips, ONS chart
guidance): an editorial "weekly briefing" rather than a card-grid template.

- **Palette (single token set):** paper `#FAF8F3`, ink `#1C1917`, muted text
  `#78716C`, hairlines `#E7E2D6`, navy `#2C4A73` (primary/trend), slate
  `#4A5A6E` (neutral bars), sage `#3E7C59` / warm grey `#C9C2B2` / brick
  `#A63A2E` (positive/neutral/negative), ochre `#B45309` (rating average).
  Theme lives in `.streamlit/config.toml`; chart colours in
  `src/dashboard/charts.py` mirror it.
- **Rules:** quantity by length/position only; colour only for meaning
  (brick also marks Critical); no pies/donuts, gradients, shadows or 3D;
  direct labels instead of legends; priority always written as text, never
  colour alone; headline under the masthead states the finding; KPI strip
  uses tabular figures, directional deltas and an SVG sparkline.

## Scaling note
SQLite is the default for a single-host demo. For 10× load, point `DATABASE_URL` at Postgres (same SQLAlchemy models/Alembic migrations) and run the API/dashboard as separate Docker services — no code change needed.
