import json
from pathlib import Path
import sqlite3

import pytest

from kobo2hb.heptabase import HeptabaseError
from kobo2hb.state import SyncState
from kobo2hb.syncer import sync


def create_sync_fixture(path, bookmark_ids):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE content (
            ContentID TEXT PRIMARY KEY,
            BookID TEXT,
            BookTitle TEXT,
            Title TEXT,
            Attribution TEXT,
            Publisher TEXT,
            ISBN TEXT,
            DateLastRead TEXT,
            ___PercentRead INTEGER,
            ReadStatus INTEGER
        );
        CREATE TABLE Bookmark (
            BookmarkID TEXT PRIMARY KEY,
            VolumeID TEXT NOT NULL,
            ContentID TEXT NOT NULL,
            Text TEXT,
            Annotation TEXT,
            DateCreated TEXT,
            ChapterProgress REAL,
            Hidden BOOL,
            Type TEXT
        );
        """
    )
    conn.executemany(
        "INSERT INTO content VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                "book-1",
                None,
                None,
                "範例書：閱讀筆記",
                "Example Author",
                "Example Publisher",
                "9786267762196",
                "2026-06-13T14:58:58.977",
                100,
                2,
            ),
            (
                "book-1!OEBPS!Text/Ch1.xhtml",
                "book-1",
                "範例書：閱讀筆記",
                "Text/Ch1.xhtml",
                None,
                None,
                None,
                None,
                0,
                0,
            ),
            (
                "book-1!OEBPS!Text/Ch1.xhtml-1",
                "book-1",
                "範例書：閱讀筆記",
                "第1章　範例章節",
                None,
                None,
                None,
                None,
                0,
                0,
            ),
        ],
    )
    for index, bookmark_id in enumerate(bookmark_ids):
        conn.execute(
            "INSERT INTO Bookmark VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                bookmark_id,
                "book-1",
                "book-1!OEBPS!Text/Ch1.xhtml",
                f"highlight {bookmark_id}",
                None,
                f"2026-02-18T14:{38 + index:02d}:01.000",
                0.25,
                0,
                "highlight",
            ),
        )
    conn.commit()
    conn.close()


class FakeRunner:
    def __init__(self):
        self.calls = []
        self.note_contents = []

    def __call__(self, command):
        self.calls.append(command)
        if "--content-file" in command:
            path = Path(command[command.index("--content-file") + 1])
            assert path.exists()
            self.note_contents.append(path.read_text(encoding="utf-8"))
        if command[:3] == ["heptabase", "whiteboard", "list"]:
            return json.dumps({"whiteboards": [{"id": "wb-1", "name": "Kobo Notes"}]})
        if command[:3] == ["heptabase", "note", "create"]:
            return json.dumps({"id": "card-1", "title": "範例書：閱讀筆記"})
        if command[:3] == ["heptabase", "note", "append"]:
            return json.dumps({"id": "card-1", "title": "範例書：閱讀筆記", "contentMd5": "md5"})
        if command[:3] == ["heptabase", "whiteboard", "add-card"]:
            return json.dumps({"ok": True})
        raise AssertionError(f"unexpected command: {command}")


class FailFirstWhiteboardRunner(FakeRunner):
    def __init__(self):
        super().__init__()
        self.remaining_whiteboard_failures = 1

    def __call__(self, command):
        if command[:3] == ["heptabase", "whiteboard", "add-card"]:
            self.calls.append(command)
            if self.remaining_whiteboard_failures:
                self.remaining_whiteboard_failures -= 1
                raise HeptabaseError("whiteboard add failed")
            return json.dumps({"ok": True})
        return super().__call__(command)


def test_sync_creates_then_appends_only_new_bookmarks_without_whiteboard_by_default(tmp_path):
    reader = tmp_path / "KOBOeReader"
    db_dir = reader / ".kobo"
    db_dir.mkdir(parents=True)
    db_path = db_dir / "KoboReader.sqlite"
    state_path = tmp_path / "state.json"
    runner = FakeRunner()

    create_sync_fixture(db_path, ["bookmark-1"])

    first = sync(reader_path=reader, state_path=state_path, runner=runner, now_iso="2026-06-14T22:30:00")

    assert first.created == 1
    assert first.appended == 0
    assert first.bookmarks_synced == 1
    assert any(call[:3] == ["heptabase", "note", "create"] for call in runner.calls)
    assert not any(call[:2] == ["heptabase", "whiteboard"] for call in runner.calls)

    db_path.unlink()
    create_sync_fixture(db_path, ["bookmark-1", "bookmark-2"])

    second = sync(reader_path=reader, state_path=state_path, runner=runner, now_iso="2026-06-15T07:05:00")

    append_calls = [call for call in runner.calls if call[:3] == ["heptabase", "note", "append"]]
    assert second.created == 0
    assert second.appended == 1
    assert second.bookmarks_synced == 1
    assert len(append_calls) == 1
    assert "highlight bookmark-2" in runner.note_contents[-1]
    assert "highlight bookmark-1" not in runner.note_contents[-1]


def test_sync_adds_cards_to_whiteboard_when_name_is_provided(tmp_path):
    reader = tmp_path / "KOBOeReader"
    db_dir = reader / ".kobo"
    db_dir.mkdir(parents=True)
    db_path = db_dir / "KoboReader.sqlite"
    state_path = tmp_path / "state.json"
    runner = FakeRunner()

    create_sync_fixture(db_path, ["bookmark-1"])

    result = sync(
        reader_path=reader,
        state_path=state_path,
        runner=runner,
        whiteboard_name="Kobo Notes",
        now_iso="2026-06-14T22:30:00",
    )

    assert result.created == 1
    assert result.bookmarks_synced == 1
    assert any(call[:3] == ["heptabase", "whiteboard", "list"] for call in runner.calls)
    assert any(call[:3] == ["heptabase", "whiteboard", "add-card"] for call in runner.calls)


def test_whiteboard_failure_does_not_duplicate_note_write_on_retry(tmp_path):
    reader = tmp_path / "KOBOeReader"
    db_dir = reader / ".kobo"
    db_dir.mkdir(parents=True)
    db_path = db_dir / "KoboReader.sqlite"
    state_path = tmp_path / "state.json"
    runner = FailFirstWhiteboardRunner()

    create_sync_fixture(db_path, ["bookmark-1"])

    with pytest.raises(HeptabaseError, match="whiteboard add failed"):
        sync(
            reader_path=reader,
            state_path=state_path,
            runner=runner,
            whiteboard_name="Kobo Notes",
            now_iso="2026-06-14T22:30:00",
        )

    state = SyncState.load(state_path)
    assert state.card_id_for("book-1") == "card-1"
    assert state.books["book-1"].synced_bookmark_ids == {"bookmark-1"}

    result = sync(
        reader_path=reader,
        state_path=state_path,
        runner=runner,
        whiteboard_name="Kobo Notes",
        now_iso="2026-06-15T07:05:00",
    )

    create_calls = [call for call in runner.calls if call[:3] == ["heptabase", "note", "create"]]
    append_calls = [call for call in runner.calls if call[:3] == ["heptabase", "note", "append"]]
    add_calls = [call for call in runner.calls if call[:3] == ["heptabase", "whiteboard", "add-card"]]
    assert result.created == 0
    assert result.appended == 0
    assert result.bookmarks_synced == 0
    assert len(create_calls) == 1
    assert append_calls == []
    assert len(add_calls) == 2
