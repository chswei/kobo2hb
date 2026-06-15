from kobo2hb import cli
from kobo2hb.syncer import SyncResult


def test_sync_summary_labels_skipped_books(monkeypatch, capsys):
    def fake_sync(**kwargs):
        return SyncResult(created=1, appended=2, skipped_books=3, bookmarks_synced=4)

    monkeypatch.setattr(cli, "sync", fake_sync)

    cli.main(["sync"])

    assert capsys.readouterr().out == (
        "Synced 4 bookmark(s): 1 created, 2 appended, 3 skipped book(s).\n"
    )
