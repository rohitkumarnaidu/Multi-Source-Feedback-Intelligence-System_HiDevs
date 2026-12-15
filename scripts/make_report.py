"""Generate the weekly PDF report from current DB data."""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import get_settings  # noqa: E402
from src.db.session import init_db, make_session_factory  # noqa: E402
from src.reporting.pdf_report import generate_weekly_report  # noqa: E402
from src.services.stats_service import get_summary, get_top_issues, get_trends  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="weekly_report.pdf")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--source", default=None)
    args = parser.parse_args()

    settings = get_settings()
    init_db()
    factory, _ = make_session_factory()
    session = factory()
    try:
        end = datetime.now(timezone.utc)
        path = generate_weekly_report(
            args.output, session=session, days=args.days, source=args.source,
            app_label=settings.play_package_id, end=end,
        )
        print(f"wrote {path}")
        print(get_summary(session, source=args.source))
        for i in get_top_issues(session, limit=3):
            print(i.priority, i.name, i.count)
        print(get_trends(session, days=args.days, end=end)["comparison"]["direction"])
    finally:
        session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
