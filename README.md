# kobo2hb

[繁體中文](README.zh-TW.md)

Sync highlights and annotations from a Kobo reader into Heptabase note cards.

`kobo2hb` is a small local-first CLI for readers who annotate on a Kobo device
and want those highlights to become durable Heptabase notes. It reads Kobo's
local `.kobo/KoboReader.sqlite` database from a mounted reader, renders each
book's highlights and notes as Markdown in memory, and writes note cards through
the official `heptabase` CLI. If you want, it can also place the synced cards on
a Heptabase whiteboard of your choice.

It does not modify your Kobo database, and it does not touch Heptabase's private
application storage directly.

## Who This Is For

- You read and annotate on a Kobo device.
- You want your Kobo highlights and notes in Heptabase.
- You want one Heptabase note card per book.
- You want later highlights to append to the same existing book card.
- You may or may not want those cards placed on a Heptabase whiteboard.

## Features

- Reads highlights and annotations from Kobo's SQLite database.
- Creates one Heptabase note card per book.
- Appends only newly seen Kobo `BookmarkID` values on later syncs.
- Optionally adds synced cards to a Heptabase whiteboard you name.
- Includes readable book metadata such as author, publisher, ISBN, reading
  progress, and sync time.
- Creates a temporary SQLite snapshot and deletes it after use.
- Stores local sync state in `.kobo2hb/state.json` to prevent duplicate imports.

## Requirements

Before you start, make sure you have:

- macOS
- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- A Kobo reader mounted at `/Volumes/KOBOeReader`
- The Heptabase desktop app
- Heptabase CLI enabled

You can check the environment with:

```bash
uv --version
heptabase --version
ls /Volumes/KOBOeReader/.kobo/KoboReader.sqlite
```

If the Heptabase CLI server is not running, try:

```bash
heptabase start
```

## Installation

Clone the repository:

```bash
git clone git@github.com:chswei/kobo2hb.git
cd kobo2hb
```

Install dependencies:

```bash
uv sync
```

Run the test suite:

```bash
uv run pytest -q
```

## First Sync

1. Connect your Kobo reader to your Mac.
2. Confirm it is mounted at `/Volumes/KOBOeReader`.
3. Open the Heptabase desktop app and make sure the CLI is enabled.
4. Run:

```bash
uv run kobo2hb sync
```

On the first sync, `kobo2hb` will:

- scan Kobo books that have highlights or notes
- create one Heptabase note card per book
- import all existing highlights and notes for those books
- create `.kobo2hb/state.json` to remember synced `BookmarkID` values

By default, cards are not placed on a whiteboard.

## Optional: Add Cards to a Whiteboard

If you want synced cards to appear on a Heptabase whiteboard, create or choose a
whiteboard first, then pass its name explicitly:

```bash
uv run kobo2hb sync --whiteboard-name "Kobo Notes"
```

The whiteboard name does not have to be `Kobo Notes`; use whatever fits your
workspace:

```bash
uv run kobo2hb sync --whiteboard-name "Reading Notes"
```

If the whiteboard is missing or if multiple whiteboards have the exact same
name, the sync stops with a clear error instead of guessing.

For day-to-day use, if you want your Kobo notes on a whiteboard, use the same
command every time you sync:

```bash
uv run kobo2hb sync --whiteboard-name "Kobo Notes"
```

Cards already on the whiteboard are not duplicated; the Heptabase CLI leaves
them unchanged.

## Later Syncs

After the first sync, you can disconnect your Kobo, keep reading, add more
highlights, reconnect it, and sync again.

If you do not use a whiteboard:

```bash
uv run kobo2hb sync
```

If you do use a whiteboard, keep passing the same whiteboard name:

```bash
uv run kobo2hb sync --whiteboard-name "Kobo Notes"
```

The tool compares Kobo bookmarks against `.kobo2hb/state.json`:

- Already-synced highlights are skipped.
- New highlights and notes are appended to the existing Heptabase card for that
  book.
- When you pass `--whiteboard-name`, cards created or updated during that run
  are placed on the named whiteboard.
- Deleted Kobo highlights are not deleted from Heptabase.

This append-only behavior is intentional. It avoids accidentally overwriting
manual edits you may have made in Heptabase.

## Note Format

Each Heptabase card starts with readable book metadata, followed by grouped
highlights:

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

你的註記：

> Annotation text
```

Internal sync values such as Kobo `VolumeID`, Kobo `BookmarkID`, and Heptabase
`cardId` are stored only in local sync state. They are not written into the
Heptabase note body.

## Common Options

Use a custom Kobo mount path:

```bash
uv run kobo2hb sync --reader-path /Volumes/KOBOeReader
```

Use a custom sync state path:

```bash
uv run kobo2hb sync --state-path .kobo2hb/state.json
```

Place synced cards on a Heptabase whiteboard:

```bash
uv run kobo2hb sync --whiteboard-name "Kobo Notes"
```

Keep the temporary SQLite snapshot for debugging:

```bash
uv run kobo2hb sync --keep-snapshot
```

Do not keep snapshots during normal use. A snapshot contains your Kobo library,
reading state, highlights, and annotations.

## Re-importing Everything

If you deleted the old Heptabase cards and want to import everything again, reset
the local sync state first.

Back it up:

```bash
mkdir -p .kobo2hb/backups
cp .kobo2hb/state.json .kobo2hb/backups/state-before-reset.json
rm .kobo2hb/state.json
```

Then sync again:

```bash
uv run kobo2hb sync
```

## Troubleshooting

### Kobo Database Not Found

You may see:

```text
Kobo database not found: /Volumes/KOBOeReader/.kobo/KoboReader.sqlite
```

Check:

```bash
ls /Volumes
ls /Volumes/KOBOeReader/.kobo/KoboReader.sqlite
```

If the Kobo has just been plugged in, wait a few seconds and try again.

### Whiteboard Not Found

This only applies when you use `--whiteboard-name`.

Create a Heptabase whiteboard with the name you want, for example:

```text
Kobo Notes
```

Then check:

```bash
heptabase whiteboard list --name-filter "Kobo Notes"
```

You can use any whiteboard name. Pass the exact name to:

```bash
uv run kobo2hb sync --whiteboard-name "Your Whiteboard Name"
```

### Heptabase CLI Not Available

Make sure the Heptabase desktop app is open, then run:

```bash
heptabase start
heptabase --version
```

### No New Content After Running Sync

If the sync reports no new content, `.kobo2hb/state.json` probably already
contains those Kobo `BookmarkID` values. That is the duplicate-import protection
working as intended.

## Data Safety

- Reads Kobo SQLite data without writing back to Kobo.
- Writes to Heptabase only through the official `heptabase` CLI.
- Does not modify Heptabase's private local database.
- Deletes temporary SQLite snapshots by default.
- Ignores `.kobo2hb/` so local sync state and reading data are not committed.

## Development

Run tests:

```bash
uv run pytest -q
```

Show CLI help:

```bash
uv run kobo2hb --help
uv run kobo2hb sync --help
```
