# bmmdc

[![CI](https://github.com/jb381/bmmdc/actions/workflows/ci.yml/badge.svg)](https://github.com/jb381/bmmdc/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/jb381/bmmdc)](https://github.com/jb381/bmmdc/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-e11d48.svg)](LICENSE)
[![BloodPkg](https://bloodpkg.org/badge/jb381/bmmdc.svg)](https://bloodpkg.org/pkg/jb381/bmmdc/)

**A browser-free Mermaid CLI for 13 diagram families — written in pure [Blood](https://github.com/anomalyco/blood).**

`bmmdc` compiles to a single **~2.4 MiB native binary** with **no Chromium, no Puppeteer, no Node.js, zero FFI, and zero `unsafe` code** — replacing a **735.4 MiB** browser-based render stack with ~1 ms native SVG/PDF generation, analytic anti-aliased SIMD PNG rasterization, and sub-millisecond `--watch` live reload.

> [!NOTE]
> `bmmdc` is built on pre-alpha Blood (`v0.0.23`) using Blood's first-party `mermaid`, `svg`, `image`, `color`, and `xml` packages plus 9 pure-Blood extension engines (`classDiagram`, `erDiagram`, `gantt`, `gitGraph`, `mindmap`, `timeline`, `sankey-beta`, `xychart-beta`, and `quadrantChart`).

## Compatibility & Known Limitations

| Area | Status in `bmmdc 0.4.1` |
| --- | --- |
| **Supported diagrams (13)** | `flowchart` / `graph`, `sequenceDiagram`, `stateDiagram` / `stateDiagram-v2`, `pie` / `pie showData`, `classDiagram` / `classDiagram-v2`, `erDiagram`, `gantt`, `gitGraph`, `mindmap`, `timeline`, `sankey-beta`, `xychart-beta`, `quadrantChart` |
| **Not yet supported** | `c4`, `architecture-beta`, `requirementDiagram`, `zenuml` |
| **Output formats** | Native **SVG 1.1** (full UTF-8 `<text>` + dashed strokes), **PNG** (pure-Blood SIMD rasterizer with real dashed stroke expansion + Latin-1 vector stroke font), **PDF 1.7** (native vector paths + WinAnsi Latin-1 Type1 text + standard paper sizes) |
| **Known raster/PDF caveats** | SVG preserves full Unicode (including CJK & emoji); PNG and PDF render ASCII + Latin-1 accented letters (`é`, `ü`, `ß`, `ñ`, `ç`, …) and common symbols (`×`, `÷`, `±`, `→`, `…`, `—`, `€`), while CJK/emoji labels remain SVG-only |
| **CLI flags (`mmdc 12.2.0` parity + extras)** | Full `mmdc` flag set (`-i`, `-o`, `-e`, `-t` 13 themes, `-w`, `-H`, `--size`, `-b`, `-s`, `-f`/`--pdfFit`, `--pdf-paper-format`, `-j`/`--jobs`, `--no-font-embed`, `-c`, `-C`, `-I`, `-a`, `-q`, `-p` no-op) plus `--check`, `-W`/`--watch`, `--bare`, `:::mermaid` fences, and parallel directory mode |

## Why?

Every time a CI pipeline or docs build runs `mmdc`, it boots Node.js, launches headless Chromium, serializes HTML over Puppeteer IPC, lays out a DOM, and screenshots it — burning **1.4–2.5 seconds per diagram** and **~735 MiB of disk** just to turn 20 lines of Mermaid text into an SVG, PNG, or PDF.

`bmmdc` parses, runs layout, and emits SVG 1.1, anti-aliased PNG, and native vector PDF directly in compiled Blood.

## Benchmarks (`bmmdc 0.4.0` vs `mmdc 12.2.0`)

Measured on Linux x86_64 (`bench/run.py`, median of 15–25 runs for `bmmdc`, 5 runs for `mmdc` single-file, 3 runs for single-process 20-diagram Markdown, 1 run for 20 sequential `mmdc` runs). Reproducible via `python3 bench/run.py` (full raw data in [`bench/results.json`](bench/results.json)).

### Footprint

| Tool | Disk Footprint | Notes |
| --- | ---: | --- |
| **`bmmdc`** | **2.4 MiB** | Single native binary (`blood build --release --lto thin`) |
| `mmdc 12.2.0` | 735.4 MiB | `node_modules` (367.5 MiB, 192 packages) + Chromium (367.9 MiB) |
| **Difference** | **305.3× smaller** | No Node.js or headless browser required (links only system `libc`) |

### Speed (median wall time)

| Benchmark | `bmmdc` | `mmdc 12.2.0` | Speedup |
| --- | ---: | ---: | ---: |
| Single flowchart → SVG | **1.16 ms** | 1.45 s | **1,253.6×** |
| Complex architecture → SVG (`-t dark`) | **1.30 ms** | 1.50 s | **1,161.0×** |
| Sequence diagram → PNG (`-s 2`) | **22.4 ms** | 1.02 s | **45.4×** |
| Architecture → PDF (fitted) | **1.38 ms** | 2.50 s | **1,810.9×** |
| Markdown docs (2 diagrams → SVG) | **1.78 ms** | 1.58 s | **885.0×** |
| **Markdown 20 unique diagrams → SVG (1 process, browser reused)** | **4.57 ms** | 8.42 s | **1,843.1×** |
| Batch 20 unique diagrams → SVG *(vs 20 separate sequential `mmdc` runs)* | **3.42 ms** | 26.25 s | **7,676.6×** |
| Batch 50 diagrams → SVG (parallel directory mode) | **5.88 ms** | — | — |

All 20 unique corpus diagrams (`fixtures/corpus/01..20.mmd`: 8 flowcharts, 5 sequence diagrams, 5 state machines, 2 pie charts) plus all 9 extended diagram families are verified across SVG, 2× PNG, PDF, label presence, and upstream `mmdc 12.2.0` compatibility via `python3 bench/verify_parity.py`.

## Features

- **Full `mmdc 12.2.0` CLI parity**:
  - `-i, --input` (`.mmd`, `.mermaid`, `.md`/`.markdown`, directory, or `-` for stdin)
  - `-o, --output` (`.svg`, `.png`, `.pdf`, `.md`, directory, or `-` for stdout)
  - `-e, --outputFormat` (`svg`, `png`, `pdf`)
  - `-t, --theme` (all 13 themes: `default`, `dark`, `forest`, `neutral`, `base`, `neo`, `neo-dark`, `redux`, `redux-dark`, `redux-color`, `redux-dark-color`, `null`, plus `blood`)
  - `-w, --width`, `-H, --height`, `--size` (max display width), `-s, --scale`, `-b, --backgroundColor` (`transparent`, hex, `rgb(...)`, `rgba(...)`, named CSS colors)
  - `-f, --pdfFit` (default fit), `--pdf-paper-format` (`Letter`, `Legal`, `Tabloid`, `Ledger`, `A0`–`A6`), `-j, --jobs` (bounded parallel workers), `--no-font-embed`
  - `-c, --configFile` (JSON config + `themeVariables`), inline `%%{init: ...}%%` directives (single- or double-quoted, single- or multi-line), `-C, --cssFile`, `-I, --svgId`, `-a, --artefacts`, `-q, --quiet`, `-p, --puppeteerConfigFile` (no-op for drop-in CI scripts)
- **3 Pure-Blood Output Backends (zero FFI, zero `unsafe`)**:
  - **SVG 1.1**: Deterministic standalone or `--bare` SVG with real `<text>`, custom `<style>`, and `<svg id="...">`
  - **PNG**: Analytic anti-aliased RGBA8 scanline rasterization via Blood's `pkg/svg` + explicit dashed-stroke segmentation + built-in geometric sans-serif stroke font with Latin-1 accents & symbols + pure-Blood PNG encoding via `pkg/image`
  - **PDF 1.7**: Direct native vector PDF writer from `mermaid.Scene` with rounded rects, Bezier curves, dashed lines, fitted or standard paper MediaBoxes, and selectable WinAnsi Type1 text (`Helvetica` / `Helvetica-Bold` / `Courier` / `Helvetica-Oblique`)
- **Markdown Extraction & Rewriting**:
  - `bmmdc -i README.md -o README.out.md -e svg` extracts ```` ```mermaid ````, `~~~mermaid`, and `:::mermaid` directive fences, renders them in parallel (respecting `-j/--jobs`), and rewrites fences into `![diagram](./...)` links while leaving other code blocks untouched
- **Parallel Batch Directory Rendering, Live `--watch`, & CI Validation**:
  - `bmmdc -i docs/ -o out/ -e svg -j 4` recursively renders an entire directory tree in parallel
  - `bmmdc -i docs/ -o out/ -e svg --watch` re-renders automatically in **<1 ms** whenever a diagram or Markdown file is saved
  - `bmmdc -i docs/ --check` validates syntax and layout across every diagram in milliseconds with structured `file:line:col` errors

### Supported Diagrams (13)

- `flowchart` / `graph` (`TD`, `TB`, `BT`, `LR`, `RL`, subgraphs, all classic node shapes, edge labels, `classDef`)
- `sequenceDiagram` (participants, actors, solid/dashed arrows, `alt`/`else`/`loop`/`opt` blocks, notes)
- `stateDiagram` / `stateDiagram-v2` (composite states, transitions, labels, start/end states)
- `pie` / `pie showData` (titles, labeled slices, percentages)
- `classDiagram` / `classDiagram-v2` (classes, stereotypes, attribute/method compartments, generics `~T~`, inheritance/realization/composition/aggregation/association arrows & labels)
- `erDiagram` (entity attribute tables with `PK`/`FK`/`UK` badges, identifying & non-identifying crow's-foot cardinality relationships)
- `gantt` (titles, sections, ISO dates, `after <id>` dependencies, durations `d`/`w`/`h`, `done`/`active`/`crit` bars, and `milestone` diamonds)
- `gitGraph` (branches, commits, tags, merges, cherry-picks, `NORMAL`/`REVERSE`/`HIGHLIGHT` commit styling)
- `mindmap` (indentation hierarchy, root/branch/leaf shapes, balanced horizontal Bezier tree layout)
- `timeline` (titles, color-coded sections, milestone spine, and stacked period event cards)
- `sankey-beta` / `sankey` (CSV `source,target,value` flows, multi-layer topological layout, translucent Hermite S-curve ribbons)
- `xychart-beta` / `xychart` (`title`, categorical/range `x-axis`, auto/explicit `y-axis`, multiple `bar` & `line` series)
- `quadrantChart` (2×2 priority matrices with tinted quadrants, axis labels, and collision-avoidant point labels)

## Quick Start

### Homebrew (macOS arm64 & Linux)

```sh
brew install jb381/tap/bmmdc
bmmdc --version
```

### One-Line Install (macOS arm64, Linux x86_64 & Linux arm64)

Auto-detects your platform, verifies `SHA256SUMS.txt`, and installs `bmmdc` to `~/.local/bin`:

```sh
curl -fsSL https://raw.githubusercontent.com/jb381/bmmdc/main/install.sh | sh
bmmdc --version
```

Or download a tarball directly from [GitHub Releases](https://github.com/jb381/bmmdc/releases):

```sh
# macOS (Apple Silicon / arm64)
curl -fsSL https://github.com/jb381/bmmdc/releases/latest/download/bmmdc-v0.4.1-macos-arm64.tar.gz | tar -xz

# Linux (x86_64)
curl -fsSL https://github.com/jb381/bmmdc/releases/latest/download/bmmdc-v0.4.1-linux-x86_64.tar.gz | tar -xz

# Linux (arm64)
curl -fsSL https://github.com/jb381/bmmdc/releases/latest/download/bmmdc-v0.4.1-linux-arm64.tar.gz | tar -xz
```

### GitHub Action (CI Validation & Docs Rendering)

Drop `bmmdc` into any GitHub Actions workflow with zero Node.js or Chromium setup:

```yaml
- name: Validate Mermaid diagrams
  uses: jb381/bmmdc@v0.4.1
  with:
    input: docs/
    check: "true"

- name: Render docs diagrams to SVG
  uses: jb381/bmmdc@v0.4.1
  with:
    input: docs/
    output: docs/rendered/
    format: svg
    theme: dark
```

### Build from Source

#### Prerequisites

- [Blood `v0.0.23`](https://github.com/anomalyco/blood):
  ```sh
  curl -fsSL https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh | sh
  ```
- Clang 16+ (Linux x86_64/arm64 or macOS arm64)

#### Build & Test

```sh
git clone https://github.com/jb381/bmmdc.git
cd bmmdc
blood pkg fetch
blood check
blood lint
blood test
blood build --release --lto thin bmmdc.main -o ./bmmdc
```

### Usage

```sh
# Render a flowchart to SVG
./bmmdc -i fixtures/flowchart.mmd -o out.svg

# Render an architecture diagram to Retina 2x PNG with the Blood theme
./bmmdc -i fixtures/architecture.mmd -o architecture.png -t blood -s 2

# Render a transparent PNG
./bmmdc -i fixtures/sequence.mmd -o sequence.png -t dark -b transparent -s 2

# Render a native vector PDF fitted to diagram bounds
./bmmdc -i fixtures/architecture.mmd -o architecture.pdf -f

# Pipe Mermaid from stdin to stdout
echo 'flowchart LR; A[Blood] --> B[Fast]' | ./bmmdc -i - -o - -e svg

# Extract and render all Mermaid blocks in Markdown
./bmmdc -i fixtures/docs.md -o docs.out.md -e svg

# Render an entire directory of diagrams in parallel
./bmmdc -i fixtures/ -o out/ -e svg -t blood

# Watch a file or directory and re-render in <1ms on every save
./bmmdc -i fixtures/sankey.mmd -o sankey.svg -t blood --watch

# Validate diagrams in CI without writing files
./bmmdc -i fixtures/ --check
```

## Rendered Examples

Generated directly by `./bmmdc` with zero Chromium and zero external fonts:

| Blood Theme (`architecture.mmd`, 2× PNG) | Dark Theme (`flowchart.mmd`, SVG) | Default Theme (`sequence.mmd`, SVG) |
| :---: | :---: | :---: |
| ![Architecture Blood PNG](examples/architecture-blood.png) | ![Flowchart Dark SVG](examples/flowchart-dark.svg) | ![Sequence Default SVG](examples/sequence-default.svg) |

| Class Diagram (`class.mmd`, Blood SVG) | ER Diagram (`er.mmd`, Dark SVG) | Gantt Chart (`gantt.mmd`, Blood SVG) |
| :---: | :---: | :---: |
| ![Class Diagram SVG](examples/class-blood.svg) | ![ER Diagram SVG](examples/er-dark.svg) | ![Gantt Chart SVG](examples/gantt-blood.svg) |

| Git Graph (`gitgraph.mmd`, Blood SVG) | Mindmap (`mindmap.mmd`, Dark SVG) | Timeline (`timeline.mmd`, Blood SVG) |
| :---: | :---: | :---: |
| ![Git Graph SVG](examples/gitgraph-blood.svg) | ![Mindmap SVG](examples/mindmap-dark.svg) | ![Timeline SVG](examples/timeline-blood.svg) |

| Sankey Flow (`sankey.mmd`, Blood SVG) | XY Chart (`xychart.mmd`, Dark SVG) | Quadrant Chart (`quadrant.mmd`, Blood SVG) |
| :---: | :---: | :---: |
| ![Sankey Flow SVG](examples/sankey-blood.svg) | ![XY Chart SVG](examples/xychart-dark.svg) | ![Quadrant Chart SVG](examples/quadrant-blood.svg) |

## Project Layout

```text
.
├── .github/workflows/ci.yml      # CI matrix: Linux x86_64, Linux arm64 & macOS arm64
├── .github/workflows/release.yml # Automated tag release builds for Linux x86_64/arm64 & macOS arm64
├── install.sh                    # Auto-detecting 1-line installer with SHA-256 verification
├── action.yml                    # Reusable composite GitHub Action (`uses: jb381/bmmdc@v0.4.0`)
├── package.blood                 # Blood package manifest (mermaid, svg, image, color, xml)
├── package.lock                  # Verified dependency lockfile
├── main.blood                    # CLI entry point (Host + PoolTasks)
├── cli.blood                     # mmdc 12.2.0 flag parser, --watch, paper formats & help text
├── config.blood                  # 13 themes, CSS color parser, and Mermaid JSON config loader
├── scene_draw.blood              # Shared vector mermaid.Scene drawing primitives & header sniffer
├── diagram_class.blood           # Pure-Blood UML classDiagram / classDiagram-v2 engine
├── diagram_er.blood              # Pure-Blood erDiagram (crow's-foot ER) engine
├── diagram_gantt.blood           # Pure-Blood gantt timeline & milestone chart engine
├── diagram_gitgraph.blood        # Pure-Blood gitGraph branch/commit/merge engine
├── diagram_mindmap.blood         # Pure-Blood mindmap indentation-tree engine
├── diagram_timeline.blood        # Pure-Blood timeline milestone & event-card engine
├── diagram_sankey.blood          # Pure-Blood sankey-beta layered flow-ribbon engine
├── diagram_xychart.blood         # Pure-Blood xychart-beta bar & line chart engine
├── diagram_quadrant.blood        # Pure-Blood quadrantChart 2×2 priority matrix engine
├── render_svg.blood              # SVG 1.1 exporter with custom dims, --size, CSS, ID, and background
├── font.blood                    # Pure-Blood geometric sans-serif stroke font (ASCII + Latin-1)
├── render_png.blood              # Analytic anti-aliased RGBA8 PNG renderer + dashed stroke expansion
├── render_pdf.blood              # Native vector PDF 1.7 exporter (WinAnsi Latin-1 + paper formats)
├── markdown.blood                # Fenced ```mermaid / ~~~mermaid / :::mermaid extractor & rewriter
├── runner.blood                  # Single-file, stdin/stdout, Markdown, --check, --watch & -j batch engine
├── core_tests.blood              # Unit + virtual MemFs/Stdio.Capture end-to-end tests
├── fixtures/                     # Sample Mermaid diagrams (13 families) + 20-diagram unique corpus
├── examples/                     # Pre-rendered SVG & 2× PNG outputs from bmmdc
└── bench/                        # 20-diagram + 9-family parity suite (`verify_parity.py`) & benchmarks
```

## Reproducing Parity Checks & Benchmarks

```sh
cd bench && npm ci && cd ..
python3 bench/verify_parity.py
python3 bench/run.py
```

## License

MIT
