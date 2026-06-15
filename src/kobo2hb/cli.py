from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .heptabase import HeptabaseError
from .state import StateError
from .syncer import DEFAULT_READER_PATH, DEFAULT_STATE_PATH, SyncError, sync


def main(argv: list[str] | None = None) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "sync":
        try:
            result = sync(
                reader_path=args.reader_path,
                state_path=args.state_path,
                whiteboard_name=args.whiteboard_name,
                keep_snapshot=args.keep_snapshot,
            )
        except (HeptabaseError, StateError, SyncError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc
        print(
            "Synced "
            f"{result.bookmarks_synced} bookmark(s): "
            f"{result.created} created, {result.appended} appended, "
            f"{result.skipped_books} skipped book(s)."
        )
        return
    parser.print_help()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kobo2hb")
    subparsers = parser.add_subparsers(dest="command", required=True)
    sync_parser = subparsers.add_parser("sync", help="Sync Kobo highlights into Heptabase")
    sync_parser.add_argument(
        "--reader-path",
        type=Path,
        default=DEFAULT_READER_PATH,
        help=f"Kobo mount path (default: {DEFAULT_READER_PATH})",
    )
    sync_parser.add_argument(
        "--state-path",
        type=Path,
        default=DEFAULT_STATE_PATH,
        help=f"Sync state path (default: {DEFAULT_STATE_PATH})",
    )
    sync_parser.add_argument(
        "--whiteboard-name",
        default=None,
        help="Optional Heptabase whiteboard name to place synced cards on",
    )
    sync_parser.add_argument(
        "--keep-snapshot",
        action="store_true",
        help="Keep the temporary Kobo SQLite snapshot for debugging",
    )
    return parser
