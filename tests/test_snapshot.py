import pytest

from kobo2hb.snapshot import temporary_snapshot


def test_temporary_snapshot_is_deleted_after_success(tmp_path):
    source = tmp_path / "KoboReader.sqlite"
    source.write_text("db", encoding="utf-8")

    with temporary_snapshot(source) as snapshot:
        assert snapshot.exists()
        assert snapshot.read_text(encoding="utf-8") == "db"

    assert not snapshot.exists()


def test_temporary_snapshot_is_deleted_after_failure(tmp_path):
    source = tmp_path / "KoboReader.sqlite"
    source.write_text("db", encoding="utf-8")

    with pytest.raises(RuntimeError):
        with temporary_snapshot(source) as snapshot:
            raise RuntimeError("boom")

    assert not snapshot.exists()


def test_temporary_snapshot_can_be_kept_for_debugging(tmp_path):
    source = tmp_path / "KoboReader.sqlite"
    source.write_text("db", encoding="utf-8")

    with temporary_snapshot(source, keep=True) as snapshot:
        kept_path = snapshot

    assert kept_path.exists()

