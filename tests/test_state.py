from kobo2hb.models import Bookmark
from kobo2hb.state import SyncState


def bookmark(bookmark_id):
    return Bookmark(
        bookmark_id=bookmark_id,
        volume_id="book-1",
        content_id="chapter-1",
        chapter="Chapter",
        text="Text",
        annotation=None,
        date_created="2026-02-18T14:38:01.000",
        chapter_progress=0.1,
        kind="highlight",
    )


def test_sync_state_tracks_cards_and_only_returns_unsynced_bookmarks(tmp_path):
    state_path = tmp_path / "state.json"

    state = SyncState.load(state_path)
    assert state.card_id_for("book-1") is None
    assert state.unsynced_bookmarks("book-1", [bookmark("b1"), bookmark("b2")]) == [
        bookmark("b1"),
        bookmark("b2"),
    ]

    state.mark_synced("book-1", "card-1", ["b1"], "2026-06-14T22:30:00")
    state.save(state_path)

    reloaded = SyncState.load(state_path)
    assert reloaded.card_id_for("book-1") == "card-1"
    assert reloaded.unsynced_bookmarks("book-1", [bookmark("b1"), bookmark("b2")]) == [
        bookmark("b2")
    ]

