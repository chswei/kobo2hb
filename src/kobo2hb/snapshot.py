from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3
import tempfile
from typing import Iterator
from urllib.parse import quote


@contextmanager
def temporary_snapshot(source: Path, keep: bool = False) -> Iterator[Path]:
    handle = tempfile.NamedTemporaryFile(prefix="kobo2hb-", suffix=".sqlite", delete=False)
    snapshot = Path(handle.name)
    handle.close()
    try:
        _sqlite_backup(source, snapshot)
        yield snapshot
    finally:
        if not keep:
            snapshot.unlink(missing_ok=True)


def _sqlite_backup(source: Path, snapshot: Path) -> None:
    source_uri = f"file:{quote(str(source), safe='/')}?mode=ro"
    source_conn = sqlite3.connect(source_uri, uri=True)
    try:
        snapshot_conn = sqlite3.connect(snapshot)
        try:
            source_conn.backup(snapshot_conn)
        finally:
            snapshot_conn.close()
    finally:
        source_conn.close()
