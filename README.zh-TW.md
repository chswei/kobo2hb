# kobo2hb

[English](README.md)

把 Kobo 閱讀器上的畫線與註記同步到 Heptabase note cards。

`kobo2hb` 是一個本機優先的小型 CLI 工具。它會從接上 Mac 的 Kobo
閱讀器讀取 `.kobo/KoboReader.sqlite`，把每本書的 highlights / notes
整理成 Markdown，並透過官方 `heptabase` CLI 寫入 Heptabase。如果你需要，
也可以指定要把同步後的卡片放到哪一個 Heptabase whiteboard。

它不會修改 Kobo 閱讀器資料庫，也不會直接碰 Heptabase 的內部資料庫。

## 適合誰

- 你主要在 Kobo 閱讀器上畫線、寫註記。
- 你想把 Kobo 筆記整理到 Heptabase。
- 你希望同一本書只對應一張 Heptabase note card。
- 你希望之後新增的 highlights 自動接到同一張卡片後面。
- 你想自己決定要不要把卡片放進 whiteboard，以及要放到哪一個 whiteboard。

## 功能特色

- 從 Kobo 閱讀器的 SQLite 資料庫讀取 highlights / notes。
- 每本書建立一張 Heptabase note card。
- 新增畫線採 append-only：後續同步只追加新的 `BookmarkID`。
- 可選擇是否把同步後的卡片加入指定 Heptabase whiteboard。
- 筆記中包含書籍 metadata，例如作者、出版社、ISBN、閱讀進度、同步時間。
- 暫存 SQLite snapshot 用完即刪除。
- 本機 `.kobo2hb/state.json` 記錄同步狀態，避免重複匯入。

## 需求

請先準備：

- macOS
- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- Kobo 閱讀器，接上後會掛載到 `/Volumes/KOBOeReader`
- Heptabase 桌面版
- Heptabase CLI 已啟用

可以用這些指令確認環境：

```bash
uv --version
heptabase --version
ls /Volumes/KOBOeReader/.kobo/KoboReader.sqlite
```

如果 Heptabase CLI 尚未啟動，可以先試：

```bash
heptabase start
```

## 安裝

Clone repo：

```bash
git clone git@github.com:chswei/kobo2hb.git
cd kobo2hb
```

安裝開發依賴：

```bash
uv sync
```

確認測試通過：

```bash
uv run pytest -q
```

## 第一次同步

1. 把 Kobo 閱讀器接上 Mac。
2. 確認 Kobo 掛載在 `/Volumes/KOBOeReader`。
3. 確認 Heptabase 桌面版開著，CLI 可用。
4. 執行：

```bash
uv run kobo2hb sync
```

第一次同步會：

- 掃描 Kobo 裡有 highlights / notes 的書。
- 每本書建立一張 Heptabase note card。
- 把每本書的全部 highlights / notes 匯入。
- 建立 `.kobo2hb/state.json`，記錄已同步的 `BookmarkID`。

預設情況下，卡片不會被放進任何 whiteboard。

## 可選：把卡片加入 whiteboard

如果你想讓同步後的卡片出現在某個 Heptabase whiteboard，請先建立或選定
whiteboard，然後明確指定名稱：

```bash
uv run kobo2hb sync --whiteboard-name "Kobo Notes"
```

whiteboard 不一定要叫 `Kobo Notes`，可以用任何符合你工作區習慣的名稱：

```bash
uv run kobo2hb sync --whiteboard-name "Reading Notes"
```

如果找不到指定 whiteboard，或有多個 whiteboard 名稱完全相同，工具會停止並
顯示錯誤，不會自行猜測。

日常使用時，如果你想讓 Kobo 筆記都出現在某個 whiteboard，建議每次同步都用
同一條指令：

```bash
uv run kobo2hb sync --whiteboard-name "Kobo Notes"
```

已經在 whiteboard 裡的 card 不會被重複新增，Heptabase CLI 會保持原狀。

## 之後再次同步

之後你可以拔掉 Kobo 繼續閱讀、畫線，再接回 Mac 後重新同步。

如果你不需要 whiteboard：

```bash
uv run kobo2hb sync
```

如果你有在用 whiteboard，建議每次都繼續指定同一個 whiteboard：

```bash
uv run kobo2hb sync --whiteboard-name "Kobo Notes"
```

工具會比對 `.kobo2hb/state.json`：

- 已同步過的 highlights 會跳過。
- 新增的 highlights / notes 會 append 到同一本書原本的 Heptabase card。
- 只要這次執行有傳入 `--whiteboard-name`，有建立或更新的 cards 會被放進指定
  whiteboard。
- Kobo 上刪掉的 highlights 不會從 Heptabase 刪除。

這是刻意採用的 append-only 行為，可以避免不小心覆蓋你在 Heptabase 裡手動整理過的內容。

## 筆記格式

每本書的 Heptabase card 會長得像這樣：

```markdown
# 書名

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

### 章節名稱

> 畫線內容

你的註記：

> 註記內容
```

`VolumeID`、`BookmarkID`、Heptabase `cardId` 這類內部同步資訊不會寫進 note
正文，只會保存在本機 `.kobo2hb/state.json`。

## 常用選項

指定 Kobo 掛載位置：

```bash
uv run kobo2hb sync --reader-path /Volumes/KOBOeReader
```

指定同步狀態檔：

```bash
uv run kobo2hb sync --state-path .kobo2hb/state.json
```

把同步後的卡片放進指定 Heptabase whiteboard：

```bash
uv run kobo2hb sync --whiteboard-name "Kobo Notes"
```

保留暫存 SQLite snapshot 以便除錯：

```bash
uv run kobo2hb sync --keep-snapshot
```

平常不建議保留 snapshot，因為裡面包含你的書庫、閱讀狀態、畫線與註記。

## 重新匯入

如果你已經刪掉 Heptabase 裡的舊卡，想整批重新匯入，需要先移除目前的 sync state。

建議先備份：

```bash
mkdir -p .kobo2hb/backups
cp .kobo2hb/state.json .kobo2hb/backups/state-before-reset.json
rm .kobo2hb/state.json
```

再重新同步：

```bash
uv run kobo2hb sync
```

## 疑難排解

### 找不到 Kobo database

錯誤類似：

```text
Kobo database not found: /Volumes/KOBOeReader/.kobo/KoboReader.sqlite
```

請確認：

```bash
ls /Volumes
ls /Volumes/KOBOeReader/.kobo/KoboReader.sqlite
```

如果 Kobo 還沒掛載完成，等幾秒後再試。

### 找不到指定 whiteboard

只有在你使用 `--whiteboard-name` 時才會需要 whiteboard。

請在 Heptabase 建立一個名稱完全相同的 whiteboard，例如：

```text
Kobo Notes
```

然後確認：

```bash
heptabase whiteboard list --name-filter "Kobo Notes"
```

你可以使用任何 whiteboard 名稱，執行同步時傳入完整名稱即可：

```bash
uv run kobo2hb sync --whiteboard-name "你的 Whiteboard 名稱"
```

### Heptabase CLI 無法使用

請確認 Heptabase 桌面版開著，並執行：

```bash
heptabase start
heptabase --version
```

### 重跑後沒有新增內容

如果輸出顯示沒有新增內容，通常代表 `.kobo2hb/state.json` 裡已經記錄過那些
`BookmarkID`。這是正常的防重複匯入機制。

## 資料安全

- 只讀取 Kobo SQLite，不寫回 Kobo。
- 只透過官方 `heptabase` CLI 寫入 Heptabase。
- 不直接操作 Heptabase 的本機資料庫。
- SQLite snapshot 預設用完即刪。
- `.kobo2hb/` 已列入 `.gitignore`，不應提交同步狀態或個人閱讀資料。

## 開發

執行測試：

```bash
uv run pytest -q
```

查看 CLI help：

```bash
uv run kobo2hb --help
uv run kobo2hb sync --help
```
