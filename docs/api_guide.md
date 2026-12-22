# API Integration Guide (for developers)

Base URL (local): `http://localhost:8000` — interactive Swagger UI at `/docs`,
raw OpenAPI schema at `/openapi.json`. No authentication in the MVP (internal tool).

## Endpoints
| Method & path | Purpose |
|---|---|
| `GET /health` | Liveness + total feedback count |
| `GET /feedbacks?start&end&source&sentiment&search&limit&offset` | Filtered feedback list (includes sentiment + confidence) |
| `GET /feedbacks/{id}` | Single feedback by id (404 if it does not exist) |
| `GET /stats/summary?start&end&source&sentiment` | Totals, % pos/neu/neg, avg rating, per-source breakdown |
| `GET /trends?source&days=7&end` | Daily series + WoW comparison (direction: up/down/flat) |
| `GET /issues?start&end&source&limit` | All issues ranked by priority score |
| `GET /issues/top` | Single highest-priority issue (404 if DB empty) |
| `POST /ingest/play` | Fetch Play reviews (`{"package_id","count","lang","country"}` optional) |
| `POST /ingest/appstore` | Fetch App Store RSS reviews (`{"appstore_id","country"}` optional) |
| `POST /ingest/csv` (multipart `file`) | Upload a survey CSV export |
| `POST /ingest/sample-data` | Load bundled demo dataset (offline) |
| `GET /reports/weekly?days=7&source` | Weekly PDF (binary, `Content-Disposition: attachment`) |

Dates are ISO-8601 (`2026-12-01T00:00:00Z`). `sentiment` ∈ `positive|neutral|negative`.
Errors return FastAPI-standard bodies, e.g. `{"detail": "CSV must contain a text…"}` with HTTP 422.
On a brand-new database the API creates its tables automatically (verified in a fresh Docker container).

## Request flow

```mermaid
sequenceDiagram
    participant C as API client
    participant API as FastAPI
    participant ING as ingestion / analysis services
    participant DB as Database
    participant REP as PDF report

    C->>API: POST /ingest/sample-data (or /ingest/play, /ingest/appstore, /ingest/csv)
    API->>ING: fetch + normalise records
    ING->>DB: insert unseen feedback (dedupe), log ingestion_run
    ING->>DB: attach VADER sentiment + issue links
    API-->>C: {status, fetched, inserted, skipped}
    C->>API: GET /feedbacks / /stats/summary / /trends / /issues
    API->>DB: filtered aggregates via stats_service
    API-->>C: JSON (label + confidence included per review)
    C->>API: GET /reports/weekly?days=7
    API->>REP: build PDF from same stats_service numbers
    REP-->>C: application/pdf (attachment)
```

## Examples
```sh
# Seed demo data, then ask questions
curl -X POST localhost:8000/ingest/sample-data
curl "localhost:8000/stats/summary"
curl "localhost:8000/feedbacks?sentiment=negative&limit=5"
curl localhost:8000/feedbacks/1        # single review; 404 {"detail": "Feedback not found."} if missing
curl "localhost:8000/issues?limit=3"
curl "localhost:8000/trends?days=7"
curl -X POST localhost:8000/ingest/play -H 'Content-Type: application/json' -d '{"count":200}'
curl -X POST localhost:8000/ingest/csv -F file=@survey_export.csv
curl "localhost:8000/reports/weekly?days=7" -o weekly_report.pdf
```

## Response example — `GET /issues`
```json
[{"name": "Crashes & bugs", "category": "bug", "count": 34, "negative_count": 34,
  "positive_count": 0, "avg_sentiment": -0.6028, "avg_rating": 1.12, "neg_ratio": 1.0,
  "priority_score": 108.99, "priority": "Critical",
  "examples": ["The app freezes when I try to download songs offline, so frustrating."]}]
```

## Notes for integrators
- Ingestion is idempotent: re-posting never duplicates (unique on source + external id + app).
- A failed source fetch returns `{"status": "failed", "message": …}` and is logged in the
  `ingestion_run` table; it never blocks other sources or the read endpoints.
- Priority formula: `negative_count × (1 + neg_ratio) × (1 + max(0, −avg_sentiment))`.
