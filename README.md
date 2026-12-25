# bmmdc

[![CI](https://github.com/jb381/bmmdc/actions/workflows/ci.yml/badge.svg)](https://github.com/jb381/bmmdc/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/jb381/bmmdc)](https://github.com/jb381/bmmdc/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-e11d48.svg)](LICENSE)

**A browser-free Mermaid CLI for flowcharts, sequence, state, class, ER, Gantt, and pie diagrams — written in pure [Blood](https://github.com/anomalyco/blood).**

`bmmdc` compiles to a single **~2.3 MiB native binary** with **no Chromium, no Puppeteer, no Node.js, zero FFI, and zero `unsafe` code** — replacing a **735.4 MiB** browser-based render stack with sub-2ms native SVG/PDF generation and analytic anti-aliased SIMD PNG rasterization.

> [!NOTE]
> `bmmdc` is built on pre-alpha Blood (`v0.0.23`) using Blood's first-party `mermaid`, `svg`, `image`, `color`, and `xml` packages plus pure-Blood `classDiagram`, `erDiagram`, and `gantt` engines.

## Compatibility & Known Limitations

| Area | Status in `bmmdc 0.2.0` |
| --- | --- |
| **Supported diagrams (7)** | `flowchart` / `graph`, `sequenceDiagram`, `stateDiagram` / `stateDiagram-v2`, `pie` / `pie showData`, `classDiagram` / `classDiagram-v2`, `erDiagram`, `gantt` |
| **Not yet supported** | `mindmap`, `timeline`, `gitGraph`, `sankey`, `quadrantChart` |
| **Output formats** | Native **SVG 1.1** (full UTF-8 `<text>` + dashed strokes), **PNG** (pure-Blood SIMD rasterizer), **PDF 1.7** (native vector paths + Type1 text) |
| **Known raster/PDF caveats** | SVG preserves full Unicode and dashed strokes; PNG and PDF labels currently render ASCII (`32..126`), and `pkg/svg` rasterizes dashed sequence return arrows (`-->>`) as solid lines in PNG |
| **CLI flags** | Supports core `mmdc` flags (`-i`, `-o`, `-e`, `-t`, `-w`, `-H`, `-b`, `-s`, `-f`, `-c`, `-C`, `-I`, `-a`, `-q`, `-p` no-op) plus `--check`, `--bare`, and parallel directory mode; does not yet implement `--size`, `--jobs`, or `--no-font-embed` |

## Why?

Every time a CI pipeline or docs build runs `mmdc`, it boots Node.js, launches headless Chromium, serializes HTML over Puppeteer IPC, lays out a DOM, and screenshots it — burning **1.4–2.5 seconds per diagram** and **~735 MB of disk** just to turn 20 lines of Mermaid text into an SVG, PNG, or PDF.

`bmmdc` parses, runs Sugiyama layout, and emits SVG 1.1, anti-aliased PNG, and native vector PDF directly in compiled Blood.

## Benchmarks (`bmmdc 0.1.0` vs `mmdc 12.2.0`)

Measured on Linux x86_64 (`bench/run.py`, median of 15–25 runs for `bmmdc`, 5 runs for `mmdc` single-file, 1 run for `mmdc` 20-diagram batch). Reproducible via `python3 bench/run.py` (full raw data in [`bench/results.json`](bench/results.json)).

### Footprint

| Tool | Disk Footprint | Notes |
| --- | ---: | --- |
| **`bmmdc`** | **2.2 MB** | Single native binary (`blood build --release --lto thin`) |
| `mmdc 12.2.0` | 735.4 MB | `node_modules` (367.5 MB, 192 packages) + Chromium (367.9 MB) |
| **Difference** | **334.6× smaller** | No Node.js or headless browser required (links only system `libc`) |

### Speed (median wall time)

| Benchmark | `bmmdc` | `mmdc 12.2.0` | Speedup |
| --- | ---: | ---: | ---: |
| Single flowchart → SVG | **1.06 ms** | 1.48 s | **1,392.4×** |
| Complex architecture → SVG (`-t dark`) | **1.19 ms** | 1.50 s | **1,258.4×** |
| Sequence diagram → PNG (`-s 2`) | **22.4 ms** | 1.07 s | **47.8×** |
| Architecture → PDF (fitted) | **1.28 ms** | 2.52 s | **1,958.8×** |
| Markdown docs (2 diagrams → SVG) | **1.69 ms** | 1.57 s | **930.6×** |
| **Markdown 20 unique diagrams → SVG (1 process, browser reused)** | **3.16 ms** | 8.42 s | **2,663.2×** |
| Batch 20 unique diagrams → SVG *(vs 20 separate sequential `mmdc` runs)* | **3.36 ms** | 26.75 s | **7,955.9×** |
| Batch 50 diagrams → SVG (parallel directory mode) | **5.48 ms** | — | — |

All 20 unique corpus diagrams (`fixtures/corpus/01..20.mmd`: 8 flowcharts, 5 sequence diagrams, 5 state machines, 2 pie charts) are verified across SVG, 2× PNG, PDF, label presence, and upstream `mmdc 12.2.0` compatibility via `python3 bench/verify_parity.py`.

## Features

- **Drop-in `mmdc` CLI compatibility**:
  - `-i, --input` (`.mmd`, `.mermaid`, `.md`/`.markdown`, directory, or `-` for stdin)
  - `-o, --output` (`.svg`, `.png`, `.pdf`, `.md`, directory, or `-` for stdout)
  - `-e, --outputFormat` (`svg`, `png`, `pdf`)
  - `-t, --theme` (`default`, `dark`, `forest`, `neutral`, `base`, plus `blood`)
  - `-w, --width`, `-H, --height`, `-s, --scale`, `-b, --backgroundColor` (`transparent`, hex, `rgb(...)`, `rgba(...)`, named CSS colors)
  - `-f, --pdfFit`, `-c, --configFile` (JSON config + `themeVariables`), `-C, --cssFile`, `-I, --svgId`, `-a, --artefacts`, `-q, --quiet`
  - Accepts `-p, --puppeteerConfigFile` as a no-op so existing CI invocations work unchanged
- **3 Pure-Blood Output Backends (zero FFI, zero `unsafe`)**:
  - **SVG 1.1**: Deterministic standalone or `--bare` SVG with real `<text>`, custom `<style>`, and `<svg id="...">`
  - **PNG**: Analytic anti-aliased RGBA8 scanline rasterization via Blood's `pkg/svg` + built-in geometric sans-serif vector stroke font + pure-Blood PNG encoding via `pkg/image` (supports transparent backgrounds and arbitrary `-s` Retina scaling)
  - **PDF 1.7**: Direct native vector PDF writer from `mermaid.Scene` with rounded rects, Bezier curves, dashed lines, and selectable Type1 text (`Helvetica` / `Helvetica-Bold` / `Courier` / `Helvetica-Oblique`)
- **Markdown Extraction & Rewriting**:
  - `bmmdc -i README.md -o README.out.md -e svg` extracts all ```` ```mermaid ```` / `~~~mermaid` fences, renders them in parallel across CPU cores via `std.tasks.par_map`, and rewrites fences into `![diagram](./...)` links while leaving other code blocks untouched
- **Parallel Batch Directory Rendering & CI Validation**:
  - `bmmdc -i docs/ -o out/ -e svg` recursively renders an entire directory tree in parallel
  - `bmmdc -i docs/ --check` validates syntax and layout across every diagram in milliseconds with structured `file:line:col` errors

### Supported Diagrams

- `flowchart` / `graph` (`TD`, `TB`, `BT`, `LR`, `RL`, subgraphs, all classic node shapes, edge labels, `classDef`)
- `sequenceDiagram` (participants, actors, solid/dashed arrows, `alt`/`else`/`loop`/`opt` blocks, notes)
- `stateDiagram` / `stateDiagram-v2` (composite states, transitions, labels, start/end states)
- `pie` / `pie showData` (titles, labeled slices, percentages)
- `classDiagram` / `classDiagram-v2` (classes, stereotypes, attribute/method compartments, generics `~T~`, inheritance/realization/composition/aggregation/association arrows & labels)
- `erDiagram` (entity attribute tables with `PK`/`FK`/`UK` badges, identifying & non-identifying crow's-foot cardinality relationships)
- `gantt` (titles, sections, ISO dates, `after <id>` dependencies, durations `d`/`w`/`h`, `done`/`active`/`crit` bars, and `milestone` diamonds)

## Quick Start

### Quick Install (Prebuilt Binaries: macOS Apple Silicon & Linux x86_64)

Download the latest release binary from [GitHub Releases](https://github.com/jb381/bmmdc/releases):

```sh
# macOS (Apple Silicon / arm64)
curl -fsSL https://github.com/jb381/bmmdc/releases/latest/download/bmmdc-v0.2.0-macos-arm64.tar.gz | tar -xz
./bmmdc --version

# Linux (x86_64)
curl -fsSL https://github.com/jb381/bmmdc/releases/latest/download/bmmdc-v0.2.0-linux-x86_64.tar.gz | tar -xz
./bmmdc --version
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

## Project Layout

```text
.
├── .github/workflows/ci.yml      # CI matrix: Linux x86_64 + macOS arm64 (check, lint, test, parity)
├── .github/workflows/release.yml # Automated tag release builds for Linux x86_64 & macOS arm64
├── package.blood                 # Blood package manifest (mermaid, svg, image, color, xml)
├── package.lock                  # Verified dependency lockfile
├── main.blood                    # CLI entry point (Host + PoolTasks)
├── cli.blood                     # mmdc-compatible flag parser & help text
├── config.blood                  # Themes, CSS color parser, and Mermaid JSON config loader
├── scene_draw.blood              # Shared vector mermaid.Scene drawing primitives & header sniffer
├── diagram_class.blood           # Pure-Blood UML classDiagram / classDiagram-v2 engine
├── diagram_er.blood              # Pure-Blood erDiagram (crow's-foot ER) engine
├── diagram_gantt.blood           # Pure-Blood gantt timeline & milestone chart engine
├── render_svg.blood              # SVG 1.1 exporter with custom dims, CSS, ID, and background
├── font.blood                    # Pure-Blood geometric sans-serif stroke font for PNG rasterization
├── render_png.blood              # Analytic anti-aliased RGBA8 PNG renderer (pkg/svg + pkg/image)
├── render_pdf.blood              # Native vector PDF 1.7 exporter directly from mermaid.Scene
├── markdown.blood                # Fenced ```mermaid extractor & rewriter
├── runner.blood                  # Single-file, stdin/stdout, Markdown, --check, and parallel batch engine
├── core_tests.blood              # Unit + virtual MemFs/Stdio.Capture end-to-end tests
├── fixtures/                     # Sample Mermaid diagrams + 20-diagram unique corpus (`corpus/`)
├── examples/                     # Pre-rendered SVG & 2× PNG outputs from bmmdc
└── bench/                        # 20-diagram parity suite (`verify_parity.py`) & benchmarks (`run.py`)
```

## Reproducing Parity Checks & Benchmarks

```sh
cd bench && npm ci && cd ..
python3 bench/verify_parity.py
python3 bench/run.py
```

## License

MIT
