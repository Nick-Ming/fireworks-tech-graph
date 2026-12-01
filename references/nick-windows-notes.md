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

**Edit at the repo root, then sync.** The root is the source: `skills/fireworks-tech-graph`
is a mirror that `py tools\distribution.py --sync` deletes and rebuilds from the root, and
`py tools\distribution.py --check` lists any difference. A file that exists only in the mirror
is lost at the next sync, and an edit made only in the mirror leaves the root, and the next
sync, without it (found 2026-11-30: the live skill ran a `svg2png-core.js` three months
older than the root's).

**在 repo 根目錄編輯，然後同步。** 根目錄才是來源：`skills/fireworks-tech-graph` 是鏡像，
`py tools\distribution.py --sync` 會刪除它再從根目錄重建，`py tools\distribution.py --check`
會列出差異。只存在於鏡像的檔案會在下次同步時消失；只改鏡像的話，根目錄和下次同步都不會有那個修改
（2026-11-30 發現：生效中的 skill 執行的 `svg2png-core.js` 比根目錄的舊了三個月）。

Local additions that must survive an upstream merge: this file, `scripts/svg2png-core.js`,
`scripts/colour_key_check.py` with its test, `examples/ignition-mirror-stack-style9.json`,
and the `shutil.which("npm")` line in `tools/distribution.py` (without it the tool cannot
start npm on Windows).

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

## Trap 4 — `check` Passing Does Not Mean the Diagram Is Readable

`fireworks.py check` validates XML, markers, composition budgets and geometry. It
does **not** look at the rendered result. A diagram can return `ok: true` on all
four checks and still be unusable.

`check` 驗證 XML、marker、構圖預算與幾何，但**不會**看渲染結果。
四項全過的圖仍可能無法使用。

Observed on 2026-08-28 while drawing the Claude Code session loop at style 2, all
with `check ok = true`:

- `cylinder` — the shape's top and bottom ellipses were drawn straight through a
  two-line label, striking out the second line
- `terminal` — the decorative `$` prompt glyph landed on top of the node label
- `folder` — both the label and sublabel rendered *outside* the folder body,
  overlapping the container border below it

Root cause: the decorative `kind` shapes reserve their text box for one short
Latin line. A `label` + `sublabel` pair, especially with CJK, overflows it.

根因：裝飾性 `kind` 形狀只為一行短英文預留文字空間，
`label` + `sublabel` 兩行（尤其是中文）會溢出。

**Rule: for any node carrying a `sublabel`, use `rect` or `double_rect`.** Reserve
`cylinder`, `terminal`, `folder` and the other decorative kinds for single short
labels. `speech` tolerates two lines; those three do not.

**規則：任何帶 `sublabel` 的節點一律用 `rect` 或 `double_rect`。**

**Always look at the exported PNG before reporting the diagram done** — this is
working rule 2 (`verified = done`) applied to diagrams, and it is the only gate
that catches this class of defect. The skill's own workflow step 12 says the same.
Report `visual_review: passed` only after actually loading the image.

**回報完成前一定要看過匯出的 PNG** —— 這是把工作規則 2（驗證才算完成）套用在圖表上，
也是唯一能攔下這類缺陷的關卡。

## Trap 5 — Fill Colours Need a Key

`check` asks for a legend for arrow types only. A spec can colour its boxes five
ways and never say what a colour means. Observed on 2026-11-28: a routes diagram
used fill colours for status, and the reader had to ask twice what the boxes meant.

`check` 只要求箭頭類型的圖例。規格檔可以用五種顏色填方塊，卻完全不說明顏色的意思。
2026-11-28 的實例：一張途徑圖用填色表示狀態，讀者問了兩次色塊的意思。

**Rule: each fill colour has one meaning, and a colour key names it.** When the nodes
use two or more fill colours, add a container whose id is `key`, holding one small
node per colour with the meaning as its label. Run the check before rendering:

**規則：每個填色只有一個意思，並由顏色圖例說明。** 節點使用兩種以上填色時，
加一個 id 為 `key` 的容器，每種顏色放一個小節點，標籤寫它的意思。渲染前先執行檢查：

```powershell
py -I scripts/colour_key_check.py mine.json   # FAIL names a colour with no key entry, or with two
```

## Trap 6 — Dense Diagrams: Profile, Failing Arrow, Jogs

Observed on 2026-12-02 drawing a 37-node, 32-arrow electrical single line.

2026-12-02 繪製 37 個節點、32 條箭頭的電力單線圖時觀察到。

- `quality_profile: "showcase"` caps a diagram at 8 bends and 0 bridges. A tree with
  many L-shaped feeds fails `render` with `TOTAL_BEND_BUDGET` / `BRIDGE_BUDGET`. Use
  `"standard"` for dense diagrams; the geometry check still runs.
- `render` reports `no collision-free orthogonal route` without naming the arrow. Find it
  by rendering each arrow alone: copy the spec, keep one entry in `arrows`, render, and
  print the ids that fail. The composition errors (`NODE_GAP`, `CONTAINER_GUTTER`) show
  up in that loop too, so fix them first: 40 px between nodes, 20 px inside a container.
- A `corridor_y` is only a hint and can leave a small dogleg where two lanes meet. When
  the reader sees one, read the arrow's `d` in the SVG and pin `route_points` on the
  y the router already chose (`[[x1, y], [x2, y]]`); the path drops to three segments.

- `quality_profile: "showcase"` 限制 8 個轉折、0 個跨越；分支多的樹會失敗。密集圖用 `"standard"`。
- `render` 不說哪條箭頭失敗：一次只留一條箭頭渲染，列出失敗的 id。
- `corridor_y` 只是提示，可能留下小轉折；讀 SVG 的 `d`，用 `route_points` 釘在路由器選的 y 上。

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
python scripts/fireworks.py export-html out\mine.svg out\mine.html
```

The HTML export is a self-contained offline viewer — zoom, pan, theme toggle,
copy-SVG and SVG/PNG export, with no external requests. It opens by double-click
and travels as one file, which makes it the format to hand someone who wants to
look closely rather than just glance.

HTML 匯出是自足的離線檢視器（縮放、平移、主題切換、匯出），無任何外部請求，
雙擊即開、單檔可攜，適合給需要細看的人。

A green `check` plus a visual look at the PNG is the completion bar. `render`
succeeding alone is not enough — look at the image.

`check` 通過再加上實際看過 PNG 才算完成；只有 `render` 成功並不足夠。
