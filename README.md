# bmmdc

**A browser-free Mermaid CLI for flowcharts, sequence diagrams, state diagrams, and pie charts — written in pure [Blood](https://github.com/anomalyco/blood).**

`bmmdc` compiles to a single **2.2 MiB native binary** with **no Chromium, no Puppeteer, no Node.js, zero FFI, and zero `unsafe` code** — replacing a **735.4 MiB** browser-based render stack with sub-2ms native SVG/PDF generation and analytic anti-aliased SIMD PNG rasterization.

> [!NOTE]
> `bmmdc` is built on pre-alpha Blood (`v0.0.23`) using Blood's first-party `mermaid`, `svg`, `image`, `color`, and `xml` packages.

## Compatibility & Known Limitations

| Area | Status in `bmmdc 0.1.0` |
| --- | --- |
| **Supported diagrams** | `flowchart` / `graph`, `sequenceDiagram`, `stateDiagram` / `stateDiagram-v2`, `pie` / `pie showData` |
| **Not yet supported** | `classDiagram` (coming in Blood `dev`), `erDiagram`, `gantt`, `mindmap`, `timeline` |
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
| **Difference** | **337.6x smaller** | No Node.js or headless browser required (links only system `libc`) |

### Speed (median wall time)

| Benchmark | `bmmdc` | `mmdc 12.2.0` | Speedup |
| --- | ---: | ---: | ---: |
| Single flowchart → SVG | **1.06 ms** | 1.44 s | **1,362.9×** |
| Complex architecture → SVG (`-t dark`) | **1.19 ms** | 1.51 s | **1,268.1×** |
| Sequence diagram → PNG (`-s 2`) | **21.9 ms** | 1.06 s | **48.4×** |
| Architecture → PDF (fitted) | **1.24 ms** | 2.51 s | **2,033.1×** |
| Markdown docs (2 diagrams → SVG) | **1.65 ms** | 1.56 s | **947.8×** |
| **Markdown 20 diagrams → SVG (1 process, browser reused)** | **3.32 ms** | 8.59 s | **2,588.6×** |
| Batch 20 diagrams → SVG *(vs 20 separate sequential `mmdc` runs)* | **4.46 ms** | 26.16 s | **5,872.7×** |
| Batch 50 diagrams → SVG (parallel directory mode) | **5.68 ms** | — | — |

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

### Supported Diagrams (`Blood v0.0.23` `pkg/mermaid`)

- `flowchart` / `graph` (`TD`, `TB`, `BT`, `LR`, `RL`, subgraphs, all classic node shapes, edge labels, `classDef`)
- `sequenceDiagram` (participants, actors, solid/dashed arrows, `alt`/`else`/`loop`/`opt` blocks, notes)
- `stateDiagram` / `stateDiagram-v2` (composite states, transitions, labels, start/end states)
- `pie` / `pie showData` (titles, labeled slices, percentages)

## Quick Start

### Quick Install (Prebuilt Linux x86_64 Binary)

Download the latest release binary from [GitHub Releases](https://github.com/jb381/bmmdc/releases):

```sh
curl -fsSL https://github.com/jb381/bmmdc/releases/latest/download/bmmdc-v0.1.0-linux-x86_64.tar.gz | tar -xz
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

## Project Layout

```text
.
├── .github/workflows/ci.yml  # CI: Blood check, lint, test & release smoke test
├── package.blood             # Blood package manifest (mermaid, svg, image, color, xml)
├── package.lock              # Verified dependency lockfile
├── main.blood                # CLI entry point (Host + PoolTasks)
├── cli.blood                 # mmdc-compatible flag parser & help text
├── config.blood              # Themes, CSS color parser, and Mermaid JSON config loader
├── render_svg.blood          # SVG 1.1 exporter with custom dims, CSS, ID, and background
├── font.blood                # Pure-Blood geometric sans-serif stroke font for PNG rasterization
├── render_png.blood          # Analytic anti-aliased RGBA8 PNG renderer (pkg/svg + pkg/image)
├── render_pdf.blood          # Native vector PDF 1.7 exporter directly from mermaid.Scene
├── markdown.blood            # Fenced ```mermaid extractor & rewriter
├── runner.blood              # Single-file, stdin/stdout, Markdown, --check, and parallel batch engine
├── core_tests.blood          # Unit + virtual MemFs/Stdio.Capture end-to-end tests
├── fixtures/                 # Sample Mermaid diagrams and Markdown docs
├── examples/                 # Pre-rendered SVG & 2× PNG outputs from bmmdc
├── bench/                    # Reproducible head-to-head benchmark suite (bmmdc vs mmdc)
└── video/                    # 18s 1080p60 launch film generator (Blood motion/timeline/audio) & MP4
```

## Launch Video

The 18-second launch film ([`video/bmmdc-launch.mp4`](video/bmmdc-launch.mp4), 1920×1080 @ 60fps) is generated by a standalone Blood package in [`video/`](video/README.md) using Blood's `motion`, `timeline`, and `audio` packages (`audio.Score` electronic soundtrack + synced neural narration + `ffmpeg`):

```sh
./video/render.sh              # full narrated cut
NARRATOR=0 ./video/render.sh   # pure-Blood music-only cut
```

## Reproducing Benchmarks

```sh
cd bench && npm install && cd ..
python3 bench/run.py
```

## License

MIT
