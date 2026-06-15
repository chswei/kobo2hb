from __future__ import annotations

from collections import OrderedDict
from datetime import datetime

from .models import Bookmark, BookNotes


def render_initial_markdown(book_notes: BookNotes, synced_at: datetime) -> str:
    parts = [
        f"# {book_notes.book.title}",
        "",
        "## 書籍資訊",
        "",
        _metadata_table(book_notes, synced_at),
        "",
        "## Highlights",
        "",
        _render_bookmarks(book_notes.bookmarks),
    ]
    return "\n".join(parts).rstrip() + "\n"


def render_append_markdown(bookmarks: list[Bookmark], synced_at: datetime) -> str:
    parts = [
        "",
        f"## Sync {_format_datetime(synced_at)}",
        "",
        _render_bookmarks(bookmarks),
    ]
    return "\n".join(parts).rstrip() + "\n"


def _metadata_table(book_notes: BookNotes, synced_at: datetime) -> str:
    rows: list[tuple[str, str]] = []
    if book_notes.book.authors:
        rows.append(("作者", book_notes.book.authors))
    if book_notes.book.publisher:
        rows.append(("出版社", book_notes.book.publisher))
    if book_notes.book.isbn:
        rows.append(("ISBN", book_notes.book.isbn))
    rows.extend(
        [
            ("閱讀狀態", _read_status(book_notes.book.read_status)),
            ("閱讀進度", _percent(book_notes.book.percent_read)),
        ]
    )
    if book_notes.book.last_read:
        rows.append(("最後閱讀", _format_kobo_datetime(book_notes.book.last_read)))
    rows.extend(
        [
            ("最後同步", _format_datetime(synced_at)),
            ("Highlight 數", str(_highlight_count(book_notes.bookmarks))),
            ("Note 數", str(_note_count(book_notes.bookmarks))),
        ]
    )
    lines = ["| 欄位 | 內容 |", "|---|---|"]
    lines.extend(f"| {_table_cell(label)} | {_table_cell(value)} |" for label, value in rows)
    return "\n".join(lines)


def _render_bookmarks(bookmarks: list[Bookmark]) -> str:
    grouped: OrderedDict[str, list[Bookmark]] = OrderedDict()
    for bookmark in bookmarks:
        grouped.setdefault(bookmark.chapter or "未命名章節", []).append(bookmark)

    sections: list[str] = []
    for chapter, chapter_bookmarks in grouped.items():
        sections.append(f"### {chapter}")
        sections.append("")
        for bookmark in chapter_bookmarks:
            sections.append(_blockquote(bookmark.text))
            if bookmark.annotation:
                sections.append("")
                sections.append("你的註記：")
                sections.append("")
                sections.append(_blockquote(bookmark.annotation))
            sections.append("")
    return "\n".join(sections).rstrip()


def _blockquote(text: str) -> str:
    lines = text.splitlines() or [""]
    return "\n".join(f"> {line}" for line in lines)


def _highlight_count(bookmarks: list[Bookmark]) -> int:
    return sum(1 for bookmark in bookmarks if bookmark.kind != "note")


def _note_count(bookmarks: list[Bookmark]) -> int:
    return sum(1 for bookmark in bookmarks if bookmark.kind == "note")


def _read_status(status: int | None) -> str:
    return {0: "未讀", 1: "閱讀中", 2: "已讀完"}.get(status, "未知")


def _percent(percent_read: int | None) -> str:
    if percent_read is None:
        return "未知"
    return f"{percent_read}%"


def _format_kobo_datetime(value: str) -> str:
    try:
        return _format_datetime(datetime.fromisoformat(value))
    except ValueError:
        return value


def _format_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M")


def _table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")

