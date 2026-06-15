from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .heptabase import CommandRunner, HeptabaseCLI
from .kobo import parse_kobo_database
from .models import BookNotes
from .render import render_append_markdown, render_initial_markdown
from .snapshot import temporary_snapshot
from .state import SyncState


DEFAULT_READER_PATH = Path("/Volumes/KOBOeReader")
DEFAULT_STATE_PATH = Path(".kobo2hb/state.json")
DEFAULT_WHITEBOARD_NAME: str | None = None


class SyncError(RuntimeError):
    pass


@dataclass(frozen=True)
class SyncResult:
    created: int
    appended: int
    skipped_books: int
    bookmarks_synced: int


def sync(
    *,
    reader_path: Path = DEFAULT_READER_PATH,
    state_path: Path = DEFAULT_STATE_PATH,
    whiteboard_name: str | None = DEFAULT_WHITEBOARD_NAME,
    keep_snapshot: bool = False,
    runner: CommandRunner | None = None,
    now_iso: str | None = None,
) -> SyncResult:
    db_path = reader_path / ".kobo" / "KoboReader.sqlite"
    if not db_path.exists():
        raise SyncError(f"Kobo database not found: {db_path}")

    now = _parse_now(now_iso)
    state = SyncState.load(state_path)
    heptabase = HeptabaseCLI(runner=runner)

    with temporary_snapshot(db_path, keep=keep_snapshot) as snapshot:
        books = parse_kobo_database(snapshot)

    whiteboard_id = heptabase.resolve_whiteboard_id(whiteboard_name) if whiteboard_name else None
    return _sync_books(books, state, state_path, heptabase, whiteboard_id, now)


def _sync_books(
    books: list[BookNotes],
    state: SyncState,
    state_path: Path,
    heptabase: HeptabaseCLI,
    whiteboard_id: str | None,
    now: datetime,
) -> SyncResult:
    created = 0
    appended = 0
    skipped_books = 0
    bookmarks_synced = 0
    synced_at = now.isoformat(timespec="seconds")

    for book_notes in books:
        new_bookmarks = state.unsynced_bookmarks(book_notes.book.volume_id, book_notes.bookmarks)
        card_id = state.card_id_for(book_notes.book.volume_id)

        if not new_bookmarks:
            skipped_books += 1
        elif card_id is None:
            content = render_initial_markdown(
                BookNotes(book=book_notes.book, bookmarks=new_bookmarks),
                synced_at=now,
            )
            card_id = heptabase.create_note(content)
            created += 1
        else:
            content = render_append_markdown(new_bookmarks, synced_at=now)
            heptabase.append_note(card_id, content)
            appended += 1

        if new_bookmarks:
            bookmark_ids = [bookmark.bookmark_id for bookmark in new_bookmarks]
            state.mark_synced(book_notes.book.volume_id, card_id, bookmark_ids, synced_at)
            state.save(state_path)
            bookmarks_synced += len(new_bookmarks)

        if whiteboard_id and card_id:
            heptabase.add_card_to_whiteboard(whiteboard_id, card_id)

    return SyncResult(
        created=created,
        appended=appended,
        skipped_books=skipped_books,
        bookmarks_synced=bookmarks_synced,
    )


def _parse_now(now_iso: str | None) -> datetime:
    if now_iso is None:
        return datetime.now().replace(microsecond=0)
    return datetime.fromisoformat(now_iso)
