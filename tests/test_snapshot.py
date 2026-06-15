import sqlite3

import pytest

from kobo2hb.snapshot import temporary_snapshot


def create_sqlite_source(path, value="db"):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE data (value TEXT)")
    conn.execute("INSERT INTO data VALUES (?)", (value,))
    conn.commit()
    conn.close()


def read_snapshot_value(path):
    conn = sqlite3.connect(path)
    try:
        return conn.execute("SELECT value FROM data").fetchone()[0]
    finally:
        conn.close()


def test_temporary_snapshot_is_deleted_after_success(tmp_path):
    source = tmp_path / "KoboReader.sqlite"
    create_sqlite_source(source)

    with temporary_snapshot(source) as snapshot:
        assert snapshot.exists()
        assert read_snapshot_value(snapshot) == "db"

    assert not snapshot.exists()


def test_temporary_snapshot_is_deleted_after_failure(tmp_path):
    source = tmp_path / "KoboReader.sqlite"
    create_sqlite_source(source)

    with pytest.raises(RuntimeError):
        with temporary_snapshot(source) as snapshot:
            raise RuntimeError("boom")

    assert not snapshot.exists()


def test_temporary_snapshot_can_be_kept_for_debugging(tmp_path):
    source = tmp_path / "KoboReader.sqlite"
    create_sqlite_source(source)

    with temporary_snapshot(source, keep=True) as snapshot:
        kept_path = snapshot

    assert kept_path.exists()
    assert read_snapshot_value(kept_path) == "db"


def test_temporary_snapshot_includes_committed_wal_contents(tmp_path):
    source = tmp_path / "KoboReader.sqlite"
    conn = sqlite3.connect(source)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("CREATE TABLE data (value TEXT)")
        conn.commit()
        conn.execute("INSERT INTO data VALUES ('from wal')")
        conn.commit()

        with temporary_snapshot(source) as snapshot:
            assert read_snapshot_value(snapshot) == "from wal"
    finally:
        conn.close()
