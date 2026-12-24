#!/usr/bin/env bash
# Weekly pipeline (FR-8): ingest fresh reviews -> analyse -> weekly PDF.
# Ingestion is dedupe-safe, so re-running this script never double-counts.
set -euo pipefail
cd "$(dirname "$0")/.."

python scripts/ingest.py --source all
python scripts/make_report.py --output weekly_report.pdf

# Optional cron entry (Mondays 09:00) — install with `crontab -e` after
# creating the log directory:  mkdir -p logs
#   0 9 * * 1 /path/to/this/repo/scripts/weekly.sh >> /path/to/this/repo/logs/weekly.log 2>&1
