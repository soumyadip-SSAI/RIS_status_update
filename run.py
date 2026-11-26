"""Daily KPI status update (see README.md).

    python run.py                                   # compare the two newest DB pulls, update the changed surveys
    python run.py --dry-run                         # everything calculated, nothing written
    python run.py --latest-date 2026-11-26 --previous-date 2026-11-24    # compare these two pulls instead

Exit code 0 = done (also when nothing changed), 1 = failed (nothing written).
"""
import argparse
import logging
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"


def main(argv=None):
    parser = argparse.ArgumentParser(description="KPI status update: recalculate the surveys whose defect status "
                                                 "changed between the two newest DB pulls.")
    parser.add_argument("--dry-run", action="store_true", help="calculate everything, write nothing")
    parser.add_argument("--latest-date", type=date.fromisoformat, metavar="YYYY-MM-DD",
                        help="DB pull to use as the latest (default: the newest day)")
    parser.add_argument("--previous-date", type=date.fromisoformat, metavar="YYYY-MM-DD",
                        help="DB pull to compare with (default: the newest day before the latest)")
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):  # logs contain '—' / '×' that the Windows console cannot print
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    log = logging.getLogger("status_update")

    from status_update import pipeline
    from status_update.config import ENV_FILE, Settings
    try:
        if not ENV_FILE.is_file():
            log.warning("No %s — defaults / environment variables used", ENV_FILE)
        pipeline.run(Settings.from_env(), args.latest_date, args.previous_date, dry_run=args.dry_run)
        return 0
    except Exception:
        log.exception("KPI status update FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
