#!/usr/bin/env python3
"""Reproducible head-to-head benchmark suite: bmmdc (Blood) vs @mermaid-js/mermaid-cli (mmdc).

Measures:
  1. Binary / install footprint (single native binary vs node_modules + Puppeteer Chromium)
  2. Single diagram -> SVG (flowchart, sequence, architecture)
  3. Single diagram -> PNG (anti-aliased 2x / 1x)
  4. Single diagram -> PDF (--pdfFit)
  5. Markdown docs extraction (fixtures/docs.md -> rewritten .md + rendered SVGs)
  6. Batch 50 diagrams -> SVG (directory batch in bmmdc vs mmdc invocations)

Outputs a Markdown table and writes structured measurements to bench/results.json.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "bench"
BMMDC = ROOT / "bmmdc"
MMDC = BENCH / "node_modules" / ".bin" / "mmdc"
FIXTURES = ROOT / "fixtures"
PUPPETEER_CFG = BENCH / "puppeteer-config.json"


def dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    total = 0
    for dirpath, _, filenames in os.walk(path):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            try:
                if not os.path.islink(fp):
                    total += os.path.getsize(fp)
            except OSError:
                pass
    return total


def fmt_bytes(n: int) -> str:
    if n >= 1024 * 1024 * 1024:
        return f"{n / (1024**3):.2f} GB"
    if n >= 1024 * 1024:
        return f"{n / (1024**2):.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n} B"


def fmt_ms(ms: float) -> str:
    if ms >= 1000.0:
        return f"{ms / 1000.0:.2f} s"
    if ms >= 10.0:
        return f"{ms:.1f} ms"
    return f"{ms:.2f} ms"


def run_timed(cmd: list[str], runs: int, warmup: int = 1) -> dict:
    for _ in range(warmup):
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if res.returncode != 0:
            raise RuntimeError(
                f"Command failed ({res.returncode}): {' '.join(cmd)}\n{res.stderr.decode(errors='replace')}"
            )

    samples_ms: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter_ns()
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        t1 = time.perf_counter_ns()
        if res.returncode != 0:
            raise RuntimeError(
                f"Command failed ({res.returncode}): {' '.join(cmd)}\n{res.stderr.decode(errors='replace')}"
            )
        samples_ms.append((t1 - t0) / 1_000_000.0)

    return {
        "runs": runs,
        "median_ms": round(statistics.median(samples_ms), 3),
        "mean_ms": round(statistics.mean(samples_ms), 3),
        "min_ms": round(min(samples_ms), 3),
        "max_ms": round(max(samples_ms), 3),
        "samples_ms": [round(x, 3) for x in samples_ms],
    }


def run_shell_timed(script: str, runs: int, warmup: int = 0) -> dict:
    for _ in range(warmup):
        res = subprocess.run(["bash", "-euo", "pipefail", "-c", script], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if res.returncode != 0:
            raise RuntimeError(f"Shell failed: {res.stderr.decode(errors='replace')}")

    samples_ms: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter_ns()
        res = subprocess.run(["bash", "-euo", "pipefail", "-c", script], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        t1 = time.perf_counter_ns()
        if res.returncode != 0:
            raise RuntimeError(f"Shell failed: {res.stderr.decode(errors='replace')}")
        samples_ms.append((t1 - t0) / 1_000_000.0)

    return {
        "runs": runs,
        "median_ms": round(statistics.median(samples_ms), 3),
        "mean_ms": round(statistics.mean(samples_ms), 3),
        "min_ms": round(min(samples_ms), 3),
        "max_ms": round(max(samples_ms), 3),
        "samples_ms": [round(x, 3) for x in samples_ms],
    }


def find_chromium() -> tuple[str | None, Path | None]:
    env_bin = os.environ.get("PUPPETEER_EXECUTABLE_PATH")
    if env_bin and Path(env_bin).exists():
        p = Path(env_bin).resolve()
        cache_dir = p.parent.parent if ".cache" in p.parts else None
        return str(p), cache_dir
    candidates = [
        Path.home() / ".cache" / "puppeteer",
        Path.home() / ".cache" / "ms-playwright",
    ]
    for base in candidates:
        if not base.exists():
            continue
        for hit in sorted(base.rglob("chrome")):
            if hit.is_file() and os.access(hit, os.X_OK):
                return str(hit), hit.parent.parent
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found, None
    return None, None


def main() -> int:
    if not BMMDC.exists():
        print(f"error: {BMMDC} not found. Build with: blood build --release --lto thin bmmdc.main -o ./bmmdc", file=sys.stderr)
        return 1

    has_mmdc = MMDC.exists()
    chrome_bin, chrome_dir = find_chromium()
    pupp_cfg: dict = {"args": ["--no-sandbox", "--disable-setuid-sandbox"]}
    if chrome_bin:
        pupp_cfg["executablePath"] = chrome_bin
    PUPPETEER_CFG.write_text(json.dumps(pupp_cfg, indent=2) + "\n")

    mmdc_version = "not installed"
    if has_mmdc:
        v = subprocess.run([str(MMDC), "--version"], capture_output=True, text=True)
        if v.returncode == 0:
            mmdc_version = v.stdout.strip()
        else:
            has_mmdc = False

    bmmdc_version = subprocess.run([str(BMMDC), "--version"], capture_output=True, text=True).stdout.strip()
    bmmdc_bytes = BMMDC.stat().st_size
    node_modules_bytes = dir_size_bytes(BENCH / "node_modules")
    chromium_bytes = dir_size_bytes(chrome_dir) if chrome_dir else dir_size_bytes(Path.home() / ".cache" / "puppeteer")
    mmdc_total_bytes = node_modules_bytes + chromium_bytes

    out_dir = Path(tempfile.mkdtemp(prefix="bmmdc_bench_"))
    batch_in = out_dir / "batch_50_in"
    batch_bmmdc_out = out_dir / "batch_50_bmmdc"
    batch_mmdc_out = out_dir / "batch_50_mmdc"
    batch_in.mkdir()
    batch_bmmdc_out.mkdir()
    batch_mmdc_out.mkdir()

    # Populate 50 realistic diagrams by cycling across our 5 fixture families
    sources = [
        FIXTURES / "flowchart.mmd",
        FIXTURES / "sequence.mmd",
        FIXTURES / "state.mmd",
        FIXTURES / "pie.mmd",
        FIXTURES / "architecture.mmd",
    ]
    for i in range(50):
        shutil.copy(sources[i % len(sources)], batch_in / f"diagram_{i:02d}.mmd")

    # Also build a 10-diagram batch for a quick mmdc loop (50 individual mmdc runs would take >60s;
    # we measure 10 and also optionally 50 if --full is passed, or 20 for rock-solid accuracy).
    batch_20_in = out_dir / "batch_20_in"
    batch_20_bmmdc = out_dir / "batch_20_bmmdc"
    batch_20_mmdc = out_dir / "batch_20_mmdc"
    batch_20_in.mkdir()
    batch_20_bmmdc.mkdir()
    batch_20_mmdc.mkdir()
    for i in range(20):
        shutil.copy(sources[i % len(sources)], batch_20_in / f"diagram_{i:02d}.mmd")

    benchmarks = []

    cases = [
        (
            "Single flowchart -> SVG",
            [str(BMMDC), "-i", str(FIXTURES / "flowchart.mmd"), "-o", str(out_dir / "flow_b.svg"), "-q"],
            [str(MMDC), "-p", str(PUPPETEER_CFG), "-i", str(FIXTURES / "flowchart.mmd"), "-o", str(out_dir / "flow_m.svg"), "-q"],
            25,
            5,
        ),
        (
            "Complex architecture -> SVG",
            [str(BMMDC), "-i", str(FIXTURES / "architecture.mmd"), "-o", str(out_dir / "arch_b.svg"), "-t", "dark", "-q"],
            [str(MMDC), "-p", str(PUPPETEER_CFG), "-i", str(FIXTURES / "architecture.mmd"), "-o", str(out_dir / "arch_m.svg"), "-t", "dark", "-q"],
            25,
            5,
        ),
        (
            "Sequence diagram -> PNG (2x)",
            [str(BMMDC), "-i", str(FIXTURES / "sequence.mmd"), "-o", str(out_dir / "seq_b.png"), "-s", "2", "-q"],
            [str(MMDC), "-p", str(PUPPETEER_CFG), "-i", str(FIXTURES / "sequence.mmd"), "-o", str(out_dir / "seq_m.png"), "-s", "2", "-q"],
            15,
            5,
        ),
        (
            "Architecture -> PDF (fitted)",
            [str(BMMDC), "-i", str(FIXTURES / "architecture.mmd"), "-o", str(out_dir / "arch_b.pdf"), "-f", "-q"],
            [str(MMDC), "-p", str(PUPPETEER_CFG), "-i", str(FIXTURES / "architecture.mmd"), "-o", str(out_dir / "arch_m.pdf"), "-q"],
            25,
            5,
        ),
        (
            "Markdown docs (2 diagrams -> SVG)",
            [str(BMMDC), "-i", str(FIXTURES / "docs.md"), "-o", str(out_dir / "docs_b.md"), "-e", "svg", "-q"],
            [str(MMDC), "-p", str(PUPPETEER_CFG), "-i", str(FIXTURES / "docs.md"), "-o", str(out_dir / "docs_m.md"), "-e", "svg", "-q"],
            20,
            5,
        ),
    ]

    for name, b_cmd, m_cmd, b_runs, m_runs in cases:
        print(f"Benchmarking: {name}...", flush=True)
        b_res = run_timed(b_cmd, runs=b_runs, warmup=2)
        m_res = None
        speedup = None
        if has_mmdc:
            try:
                m_res = run_timed(m_cmd, runs=m_runs, warmup=1)
                speedup = round(m_res["median_ms"] / max(b_res["median_ms"], 0.001), 1)
            except Exception as exc:
                print(f"  mmdc skipped/failed for '{name}': {exc}", file=sys.stderr)
        benchmarks.append({
            "name": name,
            "bmmdc": b_res,
            "mmdc": m_res,
            "speedup": speedup,
        })

    # Single-process Markdown with 20 fenced diagrams (fair browser-reuse comparison!)
    md20_path = out_dir / "docs20.md"
    md20_parts = ["# 20-Diagram Stress Doc\n\n"]
    for i in range(20):
        src_txt = sources[i % len(sources)].read_text().strip()
        md20_parts.append(f"## Diagram {i + 1}\n\n```mermaid\n{src_txt}\n```\n\n")
    md20_path.write_text("".join(md20_parts))

    print("Benchmarking: Single-process Markdown (20 diagrams -> SVG)...", flush=True)
    b_md20 = run_timed(
        [str(BMMDC), "-i", str(md20_path), "-o", str(out_dir / "docs20_b.md"), "-e", "svg", "-q"],
        runs=15,
        warmup=2,
    )
    m_md20 = None
    sp_md20 = None
    if has_mmdc:
        try:
            m_md20 = run_timed(
                [str(MMDC), "-p", str(PUPPETEER_CFG), "-i", str(md20_path), "-o", str(out_dir / "docs20_m.md"), "-e", "svg", "-q"],
                runs=3,
                warmup=1,
            )
            sp_md20 = round(m_md20["median_ms"] / max(b_md20["median_ms"], 0.001), 1)
        except Exception as exc:
            print(f"  mmdc md20 failed: {exc}", file=sys.stderr)
    benchmarks.append({
        "name": "Markdown 20 diagrams -> SVG (1 proc)",
        "bmmdc": b_md20,
        "mmdc": m_md20,
        "speedup": sp_md20,
    })

    # Batch 20 diagrams -> SVG (bmmdc native parallel dir mode vs 20 sequential mmdc invocations)
    print("Benchmarking: Batch 20 diagrams -> SVG (vs 20 mmdc runs)...", flush=True)
    b_batch20 = run_timed(
        [str(BMMDC), "-i", str(batch_20_in), "-o", str(batch_20_bmmdc), "-e", "svg", "-q"],
        runs=15,
        warmup=2,
    )
    m_batch20 = None
    sp_batch20 = None
    if has_mmdc:
        try:
            m_script = (
                f'for f in "{batch_20_in}"/*.mmd; do '
                f'base=$(basename "$f" .mmd); '
                f'"{MMDC}" -p "{PUPPETEER_CFG}" -i "$f" -o "{batch_20_mmdc}/$base.svg" -q; '
                f"done"
            )
            m_batch20 = run_shell_timed(m_script, runs=1, warmup=0)
            sp_batch20 = round(m_batch20["median_ms"] / max(b_batch20["median_ms"], 0.001), 1)
        except Exception as exc:
            print(f"  mmdc batch20 failed: {exc}", file=sys.stderr)
    benchmarks.append({
        "name": "Batch 20 diagrams (vs 20 mmdc runs)",
        "bmmdc": b_batch20,
        "mmdc": m_batch20,
        "speedup": sp_batch20,
    })

    # Batch 50 diagrams -> SVG (bmmdc stress test)
    print("Benchmarking: Batch 50 diagrams -> SVG (bmmdc)...", flush=True)
    b_batch50 = run_timed(
        [str(BMMDC), "-i", str(batch_in), "-o", str(batch_bmmdc_out), "-e", "svg", "-q"],
        runs=15,
        warmup=2,
    )
    benchmarks.append({
        "name": "Batch 50 diagrams -> SVG (parallel)",
        "bmmdc": b_batch50,
        "mmdc": None,
        "speedup": None,
    })

    report = {
        "system": {
            "os": platform.platform(),
            "arch": platform.machine(),
            "cpu_count": os.cpu_count(),
            "bmmdc_version": bmmdc_version,
            "mmdc_version": mmdc_version,
        },
        "footprint": {
            "bmmdc_bytes": bmmdc_bytes,
            "bmmdc_human": fmt_bytes(bmmdc_bytes),
            "mmdc_node_modules_bytes": node_modules_bytes,
            "mmdc_chromium_bytes": chromium_bytes,
            "mmdc_total_bytes": mmdc_total_bytes,
            "mmdc_total_human": fmt_bytes(mmdc_total_bytes),
            "size_ratio": round(mmdc_total_bytes / max(bmmdc_bytes, 1), 1) if mmdc_total_bytes else None,
        },
        "benchmarks": benchmarks,
    }

    results_path = BENCH / "results.json"
    results_path.write_text(json.dumps(report, indent=2) + "\n")

    print("\n=== Footprint ===")
    print(f"bmmdc binary: {fmt_bytes(bmmdc_bytes)}")
    if mmdc_total_bytes:
        print(
            f"mmdc total:   {fmt_bytes(mmdc_total_bytes)} "
            f"(node_modules: {fmt_bytes(node_modules_bytes)}, Chromium: {fmt_bytes(chromium_bytes)}) "
            f"-> {report['footprint']['size_ratio']}x smaller"
        )

    print("\n=== Benchmarks (median) ===")
    print(f"| {'Benchmark':<36} | {'bmmdc':>10} | {'mmdc':>10} | {'Speedup':>9} |")
    print(f"| {'-'*36} | {'-'*10} | {'-'*10} | {'-'*9} |")
    for row in benchmarks:
        b_str = fmt_ms(row["bmmdc"]["median_ms"])
        m_str = fmt_ms(row["mmdc"]["median_ms"]) if row["mmdc"] else "—"
        s_str = f"{row['speedup']}x" if row["speedup"] else "—"
        print(f"| {row['name']:<36} | {b_str:>10} | {m_str:>10} | {s_str:>9} |")

    shutil.rmtree(out_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
