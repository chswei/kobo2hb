import sqlite3

from kobo2hb.kobo import parse_kobo_database


def create_kobo_fixture(path):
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
    conn.executemany(
        "INSERT INTO Bookmark VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                "bookmark-1",
                "book-1",
                "book-1!OEBPS!Text/Ch1.xhtml",
                "這是一段畫線文字",
                "這是一段讀者註記",
                "2026-02-18T14:38:01.000",
                0.25,
                "false",
                "note",
            ),
            (
                "bookmark-2",
                "book-1",
                "book-1!OEBPS!Text/Ch1.xhtml",
                "隱藏的範例畫線",
                "",
                "2026-02-18T14:40:00.000",
                0.35,
                "true",
                "highlight",
            ),
            (
                "bookmark-3",
                "book-1",
                "book-1!OEBPS!Text/Ch1.xhtml",
                "另一段畫線文字",
                None,
                "2026-02-18T15:25:59.000",
                0.94,
                0,
                "highlight",
            ),
        ],
    )
    conn.commit()
    conn.close()


def test_parse_kobo_database_reads_metadata_bookmarks_and_skips_hidden(tmp_path):
    db_path = tmp_path / "KoboReader.sqlite"
    create_kobo_fixture(db_path)

    books = parse_kobo_database(db_path)

    assert len(books) == 1
    book_notes = books[0]
    assert book_notes.book.title == "範例書：閱讀筆記"
    assert book_notes.book.authors == "Example Author"
    assert book_notes.book.publisher == "Example Publisher"
    assert book_notes.book.isbn == "9786267762196"
    assert book_notes.book.percent_read == 100
    assert book_notes.book.read_status == 2
    assert [bookmark.bookmark_id for bookmark in book_notes.bookmarks] == [
        "bookmark-1",
        "bookmark-3",
    ]
    assert book_notes.bookmarks[0].chapter == "第1章　範例章節"
    assert book_notes.bookmarks[0].annotation == "這是一段讀者註記"


def test_parse_kobo_database_prefers_toc_anchor_titles_over_xhtml_paths(tmp_path):
    db_path = tmp_path / "KoboReader.sqlite"
    conn = sqlite3.connect(db_path)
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
            ("book-2", None, None, "章節錨點範例書", None, None, None, None, 12, 1),
            (
                "book-2!item!xhtml/p-004.xhtml",
                "book-2",
                "章節錨點範例書",
                "xhtml/p-004.xhtml",
                None,
                None,
                None,
                None,
                0,
                0,
            ),
            (
                "book-2!item!xhtml/p-004.xhtml#mokuji-0004-2",
                "book-2",
                "章節錨點範例書",
                "1 第一章：重新開始",
                None,
                None,
                None,
                None,
                0,
                0,
            ),
        ],
    )
    conn.execute(
        "INSERT INTO Bookmark VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "bookmark-4",
            "book-2",
            "book-2!item!xhtml/p-004.xhtml",
            "這是一段位於 TOC anchor 章節中的畫線。",
            None,
            "2026-06-15T20:10:00.000",
            0.1,
            0,
            "highlight",
        ),
    )
    conn.commit()
    conn.close()

    books = parse_kobo_database(db_path)

    assert books[0].bookmarks[0].chapter == "1 第一章：重新開始"
