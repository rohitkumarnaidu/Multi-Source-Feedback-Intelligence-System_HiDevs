# Maintenance & Troubleshooting Guide

Target: **< 2 hours/week** of operations. The weekly routine is two commands.

## Weekly routine (5 minutes)

```mermaid
flowchart TD
    A[Ingest fresh reviews<br/>scripts/ingest.py --source all] --> B{ingestion_run<br/>status ok?}
    B -->|failed| C[Check logs / troubleshooting below<br/>other sources still worked]
    C --> A
    B -->|ok or partial| D[Open dashboard<br/>read headline + section 03 issues]
    D --> E[Generate weekly PDF<br/>scripts/make_report.py]
    E --> F[Back up feedback.db]
    F --> G{Code changed?}
    G -->|Yes| H[pytest -q<br/>41 tests, offline]
    G -->|No| I[Done this week]
    H --> I
```

```sh
python scripts/ingest.py --source all            # fresh Play + App Store reviews (idempotent)
python scripts/make_report.py --output weekly_report.pdf   # stakeholder PDF
```
Append `python -m pytest tests -q` after any code change (41 tests, offline, ~10 s).

## Scheduling (FR-8) — cron example
[`scripts/weekly.sh`](../scripts/weekly.sh) runs the whole pipeline
(ingest → analyse → weekly PDF; dedupe-safe). Weekly cron entry
(Mondays 09:00) — adjust paths, then `crontab -e`:

```cron
mkdir -p logs   # once, in the repo root
0 9 * * 1 /path/to/this/repo/scripts/weekly.sh >> /path/to/this/repo/logs/weekly.log 2>&1
```

systemd equivalent: a weekly `OnCalendar=Mon 09:00` timer whose service
execs the same `scripts/weekly.sh` (`WorkingDirectory=` = repo root).

## Routine care
| Task | How | Frequency |
|---|---|---|
| Check ingestion health | Dashboard loads; or `GET /health`; or `SELECT * FROM ingestion_run ORDER BY id DESC LIMIT 5;` | Weekly |
| Back up data | Copy `feedback.db` (SQLite) or `pg_dump` — single file/DB, that’s all the state | Weekly |
| Update dependencies | Bump the exact pin in `requirements.txt` (deps are pinned with `==`), `pip install -r requirements.txt`, run tests, watch for `google-play-scraper` API changes | Monthly |
| Review top issues | Dashboard “Top issues” + PDF — product decision, not maintenance | Weekly |

## Troubleshooting
**Dashboard shows “No feedback yet”**
Run `python scripts/ingest.py --use-sample-data` (offline demo) or check `DATABASE_URL` points at the DB you ingested into.

**Play fetch fails / returns 0 reviews**
- The scraper is unofficial: Google may rate-limit or change markup. Error is retried 3× with backoff, then recorded as a `failed` ingestion_run — App Store/CSV still work.
- Check `PLAY_PACKAGE_ID` is correct and the app is public in that country; try a smaller `PLAY_COUNT`.
- Known gotcha already handled: newer `google-play-scraper` requires the `Sort` enum, not int `2` (see `src/fetchers/play_store.py`).

**App Store fetch returns few reviews**
Apple’s RSS feed is storefront-specific and capped at ~50 most-recent reviews per page. Change `APPSTORE_COUNTRY` for other regions; expect recency bias.

**CSV import rejects my file**
Header must contain a text-like column (`text`, `content`, `review`, `feedback`, `comment`, …). Dates accept `YYYY-MM-DD[ HH:MM:SS]`, ISO-8601, `DD/MM/YYYY`. Bad rows are listed in the API response/`row_errors` and skipped — the rest imports.

**Sentiment looks wrong on a review**
VADER is lexicon-based: sarcasm, domain slang and non-English text can misclassify. Confidence (shown per review) signals uncertainty. The hand-labelled sanity check scored 9/10 on obvious sentences — treat borderline items manually.

**Counts differ between dashboard and PDF**
They share `stats_service`, so they shouldn’t. Check both use the same date window/source filter — the PDF header prints the exact period used (it falls back to the latest 7 days present in data if your chosen window is empty).

**Reset everything**
```sh
rm feedback.db && python scripts/ingest.py --use-sample-data   # fresh demo DB
# Production schema: alembic downgrade base && alembic upgrade head
```

**Docker volume stale?**
`docker compose down -v` wipes the `feedback-data` volume (DB gone — re-seed with sample data). Without `-v` your data persists across restarts.

**Codespaces: dashboard/API unreachable or wrong Python/deps**
- Use the forwarded URLs from the **Ports** tab (`8501`/`8000`) — `localhost`
  in your browser is your own machine, not the Codespace.
- On an *old* Codespace created before `.devcontainer/` existed you are on
  GitHub's default image (deps were never auto-installed). Create a new
  Codespace from current `main`, or **Codespaces: Rebuild Container**.
- `feedback.db` dies with the Codespace — re-seed with
  `python scripts/ingest.py --use-sample-data` in each new Codespace.

## Logs
All modules log via `src/logging_setup.py` as
`timestamp | LEVEL | module | message`. Set `LOG_LEVEL=DEBUG` in `.env` for
fetcher-level detail. Ingestion failures are additionally persisted in the
`ingestion_run` table (`status`, `errors`, `message`).
