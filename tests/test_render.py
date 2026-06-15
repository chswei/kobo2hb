from datetime import datetime

from kobo2hb.models import Book, Bookmark, BookNotes
from kobo2hb.render import render_append_markdown, render_initial_markdown


def sample_book_notes(isbn="9786267762196"):
    book = Book(
        volume_id="book-1",
        title="範例書：閱讀筆記",
        authors="Example Author",
        publisher="Example Publisher",
        isbn=isbn,
        last_read="2026-06-13T14:58:58.977",
        percent_read=100,
        read_status=2,
    )
    bookmarks = [
        Bookmark(
            bookmark_id="bookmark-1",
            volume_id="book-1",
            content_id="chapter-1",
            chapter="第1章　範例章節",
            text="這是一段畫線文字",
            annotation="這是一段讀者註記\n這是第二行註記",
            date_created="2026-02-18T14:38:01.000",
            chapter_progress=0.25,
            kind="note",
        ),
        Bookmark(
            bookmark_id="bookmark-2",
            volume_id="book-1",
            content_id="chapter-1",
            chapter="第1章　範例章節",
            text="另一段畫線文字",
            annotation=None,
            date_created="2026-02-18T15:25:59.000",
            chapter_progress=0.94,
            kind="highlight",
        ),
    ]
    return BookNotes(book=book, bookmarks=bookmarks)


def test_render_initial_markdown_includes_readable_metadata_and_no_internal_ids():
    markdown = render_initial_markdown(
        sample_book_notes(),
        synced_at=datetime(2026, 6, 14, 22, 30),
    )

    assert markdown.startswith("# 範例書：閱讀筆記\n")
    assert "| 作者 | Example Author |" in markdown
    assert "| 出版社 | Example Publisher |" in markdown
    assert "| ISBN | 9786267762196 |" in markdown
    assert "| 閱讀狀態 | 已讀完 |" in markdown
    assert "| 閱讀進度 | 100% |" in markdown
    assert "| Highlight 數 | 1 |" in markdown
    assert "| Note 數 | 1 |" in markdown
    assert "來源" not in markdown
    assert "book-1" not in markdown
    assert "bookmark-1" not in markdown
    assert "## Highlights" in markdown
    assert "### 第1章　範例章節" in markdown
    assert "> 這是一段畫線文字" in markdown
    assert "你的註記：" in markdown
    assert "> 這是一段讀者註記" in markdown
    assert "> 這是第二行註記" in markdown


def test_render_initial_markdown_omits_isbn_when_missing():
    markdown = render_initial_markdown(
        sample_book_notes(isbn=None),
        synced_at=datetime(2026, 6, 14, 22, 30),
    )

    assert "| ISBN |" not in markdown


def test_render_append_markdown_only_contains_new_sync_section():
    markdown = render_append_markdown(
        sample_book_notes().bookmarks,
        synced_at=datetime(2026, 6, 15, 7, 5),
    )

    assert markdown.startswith("\n## Sync 2026-06-15 07:05\n")
    assert "## 書籍資訊" not in markdown
    assert "### 第1章　範例章節" in markdown
