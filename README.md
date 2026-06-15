# kobo2hb

Sync highlights and annotations from a connected Kobo reader into Heptabase note
cards.

`kobo2hb` is a small local-first CLI for readers who annotate on a Kobo device
and want those highlights to become durable Heptabase notes. It reads Kobo's
local SQLite database from a mounted reader, renders each book's highlights as
Markdown in memory, writes note cards through the official Heptabase CLI, and
adds the cards to a `Kobo Notes` whiteboard.

The tool is append-only: after the first import, later runs only append newly
seen Kobo `BookmarkID` values to the existing Heptabase card for that book.

## Usage

Connect the Kobo reader so it mounts at `/Volumes/KOBOeReader`, make sure the
Heptabase desktop app has CLI enabled, then run:

```bash
uv run kobo2hb sync
```

The sync command:

- reads `.kobo/KoboReader.sqlite` from the mounted Kobo
- creates a temporary SQLite snapshot and deletes it afterward
- creates one Heptabase note card per book
- appends later highlights to the same card
- places synced cards on the `Kobo Notes` whiteboard
- stores local sync state in `.kobo2hb/state.json`

No Markdown backup files are written by default.

## Note Format

Each Heptabase card starts with readable book metadata, then grouped highlights:

```markdown
# Book Title

## 書籍資訊

| 欄位 | 內容 |
|---|---|
| 作者 | ... |
| 出版社 | ... |
| ISBN | ... |
| 閱讀狀態 | 已讀完 |
| 閱讀進度 | 100% |
| 最後閱讀 | ... |
| 最後同步 | ... |
| Highlight 數 | ... |
| Note 數 | ... |

## Highlights

### Chapter Title

> Highlight text
```

Internal Kobo IDs are kept in local sync state, not in the Heptabase note body.

## Debugging

Keep the temporary SQLite snapshot only when needed:

```bash
uv run kobo2hb sync --keep-snapshot
```

Run tests with:

```bash
uv run pytest -q
```
