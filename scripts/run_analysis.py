"""Analyse any unanalysed feedback already in the DB."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db.session import init_db, make_session_factory  # noqa: E402
from src.services.analysis_service import analyse_pending  # noqa: E402


def main() -> int:
    init_db()
    factory, _ = make_session_factory()
    session = factory()
    try:
        print(analyse_pending(session))
    finally:
        session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
