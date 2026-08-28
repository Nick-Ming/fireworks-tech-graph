# Windows Notes and Authoring Traps

Local addendum for this machine. Load it before authoring a diagram spec by hand
or exporting PNG on Windows. Everything here was verified on 2026-08-28.

本機補充說明。手寫圖表規格或在 Windows 匯出 PNG 之前先讀這份。
以下內容皆於 2026-08-28 在本機驗證過。

## Install Layout

Repo lives at `C:\src\fireworks-tech-graph` (origin = the personal fork, `upstream`
= yizhiyanhua-ai, push to upstream disabled). `~\.claude\skills\fireworks-tech-graph`
is a **directory junction** onto `skills/fireworks-tech-graph`, so `git pull` updates
the live skill. Do not replace the junction with a copy.

repo 位於 `C:\src\fireworks-tech-graph`；`~\.claude\skills\fireworks-tech-graph`
是指向 `skills/fireworks-tech-graph` 的 **directory junction**，因此 `git pull`
會直接更新生效中的 skill。不要把 junction 換成複製。

Local additions that must survive an upstream merge: this file and
`scripts/svg2png-core.js` (mirrored into the repo-root `scripts/` too).

## PNG Export on Windows

`cairosvg` does **not** work here — the wheel ships no native `libcairo-2.dll` and
import fails at `ctypes.util.find_library`. `rsvg-convert` is a Linux/brew tool.
The bundled `scripts/svg2png.js` hardcodes `require("puppeteer")`, which forces a
~200 MB bundled-Chromium download and ignores `FIREWORKS_PUPPETEER_PATH`.

Windows 上 `cairosvg` 不能用（wheel 未附原生 `libcairo-2.dll`）；`rsvg-convert`
是 Linux/brew 工具；內建的 `svg2png.js` 寫死完整版 `puppeteer`。

Use `scripts/svg2png-core.js` instead — `puppeteer-core` against the system Chrome:

```powershell
npm install --prefix C:\src\fireworks-tech-graph puppeteer-core   # once
$env:FIREWORKS_PUPPETEER_PATH = "C:\Program Files\Google\Chrome\Application\chrome.exe"
node C:\src\fireworks-tech-graph\scripts\svg2png-core.js .\out
```

Node resolves `puppeteer-core` from the repo-root `node_modules` by real path, so
this works through the junction with no `NODE_PATH` set.

Node 依實體路徑解析 `puppeteer-core`，所以透過 junction 也能運作，不必設 `NODE_PATH`。

GIF export additionally needs `ffmpeg` on PATH — not currently installed.
`python scripts/fireworks.py doctor` reports what is available.

## Trap 1 — Arrow Key Names

The key is `arrows`, and each entry uses `source` / `target` / `protocol`:

```json
{ "id": "edit", "source": "designer", "target": "gateway-fe",
  "source_port": "right", "target_port": "left",
  "flow": "read", "label": "編輯", "protocol": "8043" }
```

`edges` / `from` / `to` / `technology` are the WRONG names. The dangerous part is
that `validate` **accepts them silently** and even reports a plausible `"edges": 4`
count — the failure only surfaces at `render` as a misleading
`no collision-free label position for '...'`.

`edges` / `from` / `to` / `technology`是錯的鍵名。危險之處在於 `validate`
會靜默接受，錯誤要到 `render` 才以誤導性的訊息浮現。

If you see that error, check the key names **before** touching the layout.

## Trap 2 — Ports Are Not Optional

Every arrow needs explicit `source_port` and `target_port`
(`"left" | "right" | "top" | "bottom"`). Without them the router produces a dogleg
and the label placer finds no collision-free slot. Straight horizontal or vertical
runs between centre-aligned nodes are what the placer is tuned for.

每條 arrow 都要明確指定 `source_port` 與 `target_port`，否則路由會轉折，
標籤放置器找不到不重疊的位置。

## Trap 3 — Do Not Hand-Author Coordinates

There is **no auto-layout**. Every node carries explicit `x` / `y` / `width` /
`height`, and the geometry validator refuses to emit a diagram rather than ship an
overlap. Hand-placing a fresh grid burns many render/fail cycles.

沒有自動排版。每個節點都要明確座標，幾何驗證器寧可拒絕輸出也不會產生重疊。
從零手刻座標會浪費大量 render/fail 循環。

**Start from a fixture and replace only the text.** `fixtures/` holds one proven
layout per style; pick the style, keep the geometry, swap labels, descriptions,
`technology`, and arrow `label` / `protocol`.

**從 fixture 出發，只換文字。**

```python
import json
d = json.load(open('fixtures/c4-review-canvas-style9.json', encoding='utf-8'))
d['title'] = "..."
for n in d['nodes']:
    n['label'], n['description'] = ...     # geometry untouched
for a in d['arrows']:
    a['label'], a['protocol'] = ...
json.dump(d, open('mine.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
```

Only widen a box or move a row once the content no longer fits, and re-run
`render` after each change — it is the fastest collision oracle available.

## Traditional Chinese Labels

CJK renders correctly in SVG and in PNG via the Chrome path; verified with mixed
繁體中文 / English labels, descriptions, arrow labels, titles and subtitles.
Keep `ensure_ascii=False` when writing the JSON so the spec stays readable.

繁體中文在 SVG 與（經 Chrome 的）PNG 皆正確渲染，已用中英混排標籤驗證。
寫 JSON 時保留 `ensure_ascii=False`，規格檔才好讀。

CJK is wider per character than Latin — a label that fits in English may trip the
collision check in Chinese. Shorten the label rather than widening the diagram.

中文字元比拉丁字母寬，英文放得下的標籤換成中文可能觸發碰撞檢查；
優先縮短標籤，而不是把圖放大。

## Verify Loop

```powershell
python scripts/fireworks.py validate architecture mine.json   # schema + semantics
python scripts/fireworks.py render   architecture mine.json out\mine.svg
python scripts/fireworks.py check    out\mine.svg             # geometry assertion
node   scripts/svg2png-core.js .\out
```

A green `check` plus a visual look at the PNG is the completion bar. `render`
succeeding alone is not enough — look at the image.

`check` 通過再加上實際看過 PNG 才算完成；只有 `render` 成功並不足夠。
