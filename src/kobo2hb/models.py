from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Book:
    volume_id: str
    title: str
    authors: str | None
    publisher: str | None
    isbn: str | None
    last_read: str | None
    percent_read: int | None
    read_status: int | None


@dataclass(frozen=True)
class Bookmark:
    bookmark_id: str
    volume_id: str
    content_id: str
    chapter: str | None
    text: str
    annotation: str | None
    date_created: str | None
    chapter_progress: float | None
    kind: str


@dataclass(frozen=True)
class BookNotes:
    book: Book
    bookmarks: list[Bookmark]

