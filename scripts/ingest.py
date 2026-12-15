"""CLI pipeline: ingest -> analyse -> print summary.

Examples:
  python scripts/ingest.py --use-sample-data
  python scripts/ingest.py --source play
  python scripts/ingest.py --source csv --csv data/sample/sample_reviews.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import get_settings  # noqa: E402
from src.db.session import init_db, make_session_factory  # noqa: E402
from src.fetchers.csv_importer import import_csv_file  # noqa: E402
from src.logging_setup import setup_logging  # noqa: E402
from src.services.analysis_service import analyse_pending  # noqa: E402
from src.services.ingestion_service import ingest_records, run_ingestion  # noqa: E402
from src.services.stats_service import get_summary, get_top_issues  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["play", "appstore", "csv", "all"], default="all")
    parser.add_argument("--use-sample-data", action="store_true", help="load bundled sample CSV (offline demo)")
    parser.add_argument("--csv", default=None, help="CSV file to import (implies --source csv)")
    parser.add_argument("--package-id", default=None)
    parser.add_argument("--appstore-id", default=None)
    parser.add_argument("--count", type=int, default=None)
    args = parser.parse_args()

    settings = get_settings()
    setup_logging(settings.log_level)
    init_db()
    factory, _ = make_session_factory()
    session = factory()

    def do_csv(path):
        records, errors = import_csv_file(path)
        for e in errors[:20]:
            print(f"  CSV row issue: {e}")
        return ingest_records(session, records, "csv")

    try:
        if args.use_sample_data or args.csv:
            path = args.csv or str(settings.sample_csv_path)
            run = do_csv(path)
            print(f"CSV ingest: fetched={run.fetched} inserted={run.inserted} skipped={run.skipped}")
        else:
            if args.source in ("play", "all"):
                from src.fetchers.play_store import fetch_play_reviews
                run = run_ingestion(session, "play", lambda: fetch_play_reviews(
                    args.package_id or settings.play_package_id,
                    count=args.count or settings.play_count,
                    lang=settings.play_lang, country=settings.play_country))
                print(f"Play ingest: status={run.status} fetched={run.fetched} inserted={run.inserted} msg={run.message or ''}")
            if args.source in ("appstore", "all"):
                from src.fetchers.app_store import fetch_appstore_reviews
                run = run_ingestion(session, "appstore", lambda: fetch_appstore_reviews(
                    args.appstore_id or settings.appstore_app_id, country=settings.appstore_country))
                print(f"App Store ingest: status={run.status} fetched={run.fetched} inserted={run.inserted} msg={run.message or ''}")
            if args.source == "csv":
                print("No --csv path given; pass --csv <file> or --use-sample-data")
        result = analyse_pending(session)
        print(f"Analysis: {result['analysed']} new feedback(s) analysed")
        summary = get_summary(session)
        print(f"Summary: total={summary['total']} avg_score={summary['avg_score']} "
              f"+={summary['pct_positive']}% neutral={summary['pct_neutral']}% -={summary['pct_negative']}% "
              f"avg_rating={summary['avg_rating']}")
        print("Top issues:")
        for issue in get_top_issues(session, limit=5):
            print(f"  [{issue.priority}] {issue.name}: count={issue.count} neg={issue.negative_count} score={issue.priority_score}")
    finally:
        session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
