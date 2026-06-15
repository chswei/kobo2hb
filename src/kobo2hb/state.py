from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import tempfile

from .models import Bookmark


class StateError(RuntimeError):
    pass


@dataclass
class BookSync:
    card_id: str | None = None
    synced_bookmark_ids: set[str] = field(default_factory=set)
    last_sync: str | None = None


@dataclass
class SyncState:
    books: dict[str, BookSync] = field(default_factory=dict)
    version: int = 1

    @classmethod
    def load(cls, path: Path) -> "SyncState":
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise StateError(
                f"Invalid sync state at {path}. Move or delete this file and sync again."
            ) from exc
        books = {
            volume_id: BookSync(
                card_id=book_data.get("card_id"),
                synced_bookmark_ids=set(book_data.get("synced_bookmark_ids", [])),
                last_sync=book_data.get("last_sync"),
            )
            for volume_id, book_data in data.get("books", {}).items()
        }
        return cls(books=books, version=int(data.get("version", 1)))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version": self.version,
            "books": {
                volume_id: {
                    "card_id": book.card_id,
                    "synced_bookmark_ids": sorted(book.synced_bookmark_ids),
                    "last_sync": book.last_sync,
                }
                for volume_id, book in sorted(self.books.items())
            },
        }
        payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        handle = tempfile.NamedTemporaryFile(
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=path.parent,
            mode="w",
            encoding="utf-8",
            delete=False,
        )
        tmp_path = Path(handle.name)
        try:
            with handle:
                handle.write(payload)
            tmp_path.replace(path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

    def card_id_for(self, volume_id: str) -> str | None:
        book = self.books.get(volume_id)
        return book.card_id if book else None

    def unsynced_bookmarks(self, volume_id: str, bookmarks: list[Bookmark]) -> list[Bookmark]:
        synced = self.books.get(volume_id, BookSync()).synced_bookmark_ids
        return [bookmark for bookmark in bookmarks if bookmark.bookmark_id not in synced]

    def mark_synced(
        self,
        volume_id: str,
        card_id: str,
        bookmark_ids: list[str],
        synced_at: str,
    ) -> None:
        book = self.books.setdefault(volume_id, BookSync())
        book.card_id = card_id
        book.synced_bookmark_ids.update(bookmark_ids)
        book.last_sync = synced_at
