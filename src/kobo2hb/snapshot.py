from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import shutil
import tempfile
from typing import Iterator


@contextmanager
def temporary_snapshot(source: Path, keep: bool = False) -> Iterator[Path]:
    handle = tempfile.NamedTemporaryFile(prefix="kobo2hb-", suffix=".sqlite", delete=False)
    snapshot = Path(handle.name)
    handle.close()
    shutil.copy2(source, snapshot)
    try:
        yield snapshot
    finally:
        if not keep:
            snapshot.unlink(missing_ok=True)

