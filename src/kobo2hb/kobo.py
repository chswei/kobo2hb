from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
import sqlite3
from typing import Any

from .models import Book, Bookmark, BookNotes


def parse_kobo_database(path: Path) -> list[BookNotes]:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT
                b.BookmarkID,
                b.VolumeID,
                b.ContentID AS BookmarkContentID,
                b.Text,
                b.Annotation,
                b.DateCreated,
                b.ChapterProgress,
                b.Hidden,
                b.Type,
                book.Title AS RootTitle,
                book.Attribution,
                book.Publisher,
                book.ISBN,
                book.DateLastRead,
                book.___PercentRead,
                book.ReadStatus,
                chapter.BookTitle AS ChapterBookTitle,
                chapter.Title AS RawChapterTitle,
                named_chapter.Title AS NamedChapterTitle,
                (
                    SELECT toc.Title
                    FROM content toc
                    WHERE toc.ContentID LIKE b.ContentID || '#%'
                      AND toc.Title IS NOT NULL
                      AND trim(toc.Title) != ''
                    ORDER BY toc.ContentID
                    LIMIT 1
                ) AS AnchorChapterTitle
            FROM Bookmark b
            LEFT JOIN content book ON book.ContentID = b.VolumeID
            LEFT JOIN content chapter ON chapter.ContentID = b.ContentID
            LEFT JOIN content named_chapter ON named_chapter.ContentID = b.ContentID || '-1'
            ORDER BY b.VolumeID, b.DateCreated, b.BookmarkID
            """
        ).fetchall()
    finally:
        conn.close()

    grouped: OrderedDict[str, BookNotes] = OrderedDict()
    for row in rows:
        if _is_hidden(row["Hidden"]):
            continue
        text = _clean(row["Text"])
        annotation = _clean(row["Annotation"])
        if not text and not annotation:
            continue

        volume_id = str(row["VolumeID"])
        if volume_id not in grouped:
            title = _first_present(row["RootTitle"], row["ChapterBookTitle"], volume_id)
            grouped[volume_id] = BookNotes(
                book=Book(
                    volume_id=volume_id,
                    title=title,
                    authors=_clean(row["Attribution"]),
                    publisher=_clean(row["Publisher"]),
                    isbn=_clean(row["ISBN"]),
                    last_read=_clean(row["DateLastRead"]),
                    percent_read=_to_int(row["___PercentRead"]),
                    read_status=_to_int(row["ReadStatus"]),
                ),
                bookmarks=[],
            )

        chapter = _chapter_name(row)
        grouped[volume_id].bookmarks.append(
            Bookmark(
                bookmark_id=str(row["BookmarkID"]),
                volume_id=volume_id,
                content_id=str(row["BookmarkContentID"]),
                chapter=chapter,
                text=text or "",
                annotation=annotation,
                date_created=_clean(row["DateCreated"]),
                chapter_progress=_to_float(row["ChapterProgress"]),
                kind=_clean(row["Type"]) or "highlight",
            )
        )

    return list(grouped.values())


def _is_hidden(value: Any) -> bool:
    if value is None:
        return False
    return str(value).strip().lower() not in {"0", "false", ""}


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _first_present(*values: Any) -> str:
    for value in values:
        cleaned = _clean(value)
        if cleaned:
            return cleaned
    return ""


def _chapter_name(row: sqlite3.Row) -> str | None:
    anchor = _clean(row["AnchorChapterTitle"])
    if anchor:
        return anchor
    named = _clean(row["NamedChapterTitle"])
    if named:
        return named
    raw = _clean(row["RawChapterTitle"])
    if raw and not _looks_like_content_path(raw):
        return raw
    return None


def _looks_like_content_path(value: str) -> bool:
    lowered = value.lower()
    return lowered.startswith(("text/", "xhtml/")) or lowered.endswith((".xhtml", ".html"))


def _to_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)
