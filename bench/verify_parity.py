#!/usr/bin/env python3
"""Parity & output-fidelity test suite across the 20-diagram unique corpus.

Verifies for every diagram in fixtures/corpus/*.mmd:
  1. bmmdc renders valid SVG 1.1 (<svg ... viewBox=... </svg>) with positive dimensions
  2. bmmdc renders valid PNG (signature + IHDR dimensions > 0)
  3. bmmdc renders valid PDF 1.7 (%PDF-1.7 ... %%EOF)
  4. Expected key labels from the Mermaid source appear in bmmdc's SVG output
  5. When mmdc is installed, mmdc 12.2.0 also parses and renders all 20 diagrams cleanly
     in a single Markdown pass, confirming 100% corpus validity on upstream Mermaid.
"""

from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BMMDC = ROOT / "bmmdc"
MMDC = ROOT / "bench" / "node_modules" / ".bin" / "mmdc"
CORPUS = ROOT / "fixtures" / "corpus"
PUPPETEER_CFG = ROOT / "bench" / "puppeteer-config.json"

# Representative tokens expected in SVG output for each corpus file
EXPECTED_TOKENS: dict[str, list[str]] = {
    "01_microservices.mmd": ["Web Client", "API Gateway", "Checkout Service", "Orders DB"],
    "02_compiler_pipeline.mmd": ["Lexer", "Typed AST", "Ownership", "Native Binary"],
    "03_k8s_ingress.mmd": ["GeoDNS", "Envoy Ingress", "Service Mesh", "Vector Index"],
    "04_cache_strategy.mmd": ["Incoming Read", "Singleflight Lock", "Primary Postgres"],
    "05_ml_training.mmd": ["Parquet Lake", "Feature Store", "Model Registry"],
    "06_incident_response.mmd": ["PagerDuty Alert", "Severity Level", "Blameless Postmortem"],
    "07_git_branching.mmd": ["main", "feat/svg-export", "v0.1.0", "v0.1.1"],
    "08_event_sourcing.mmd": ["Command API", "Event Store", "Balance Projector"],
    "09_oauth2_pkce.mmd": ["User Agent", "Auth Server", "PKCE Valid"],
    "10_stripe_webhook.mmd": ["Payment Provider", "Billing Worker", "Ledger DB"],
    "11_tls_handshake.mmd": ["Client", "TLS Server", "ClientHello"],
    "12_websocket_chat.mmd": ["Sender Client", "Redis PubSub", "Delivery ACK"],
    "13_distributed_lock.mmd": ["Worker 1", "Lock Service", "Object Store"],
    "14_raft_consensus.mmd": ["Follower", "Candidate", "Leader"],
    "15_order_lifecycle.mmd": ["Created", "Authorized", "Shipped", "Delivered"],
    "16_tcp_connection.mmd": ["Closed", "Listen", "Established", "TimeWait"],
    "17_ci_job_states.mmd": ["Pending", "Provisioning", "Running", "Passed"],
    "18_media_transcode.mmd": ["Uploaded", "Transcoding", "Published"],
    "19_cloud_spend.mmd": ["Compute Clusters", "Managed Databases", "Observability"],
    "20_repo_languages.mmd": ["Blood", "TypeScript", "Python"],
}


def check_svg(path: Path, tokens: list[str]) -> tuple[float, float]:
    txt = path.read_text(encoding="utf-8")
    assert txt.startswith("<svg "), f"{path.name}: missing <svg header"
    assert "</svg>" in txt, f"{path.name}: missing </svg> footer"
    m = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', txt)
    assert m, f"{path.name}: missing viewBox"
    w, h = float(m.group(1)), float(m.group(2))
    assert w > 10 and h > 10, f"{path.name}: degenerate SVG size {w}x{h}"
    for tok in tokens:
        assert tok in txt, f"{path.name}: expected label token {tok!r} missing in SVG"
    return w, h


def check_png(path: Path) -> tuple[int, int]:
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name}: invalid PNG header"
    assert raw[12:16] == b"IHDR", f"{path.name}: missing IHDR"
    w, h = struct.unpack(">II", raw[16:24])
    assert w > 10 and h > 10, f"{path.name}: degenerate PNG size {w}x{h}"
    assert b"IEND" in raw[-16:], f"{path.name}: missing IEND"
    return w, h


def check_pdf(path: Path) -> int:
    raw = path.read_bytes()
    assert raw.startswith(b"%PDF-1.7\n"), f"{path.name}: invalid PDF header"
    assert b"%%EOF" in raw[-32:], f"{path.name}: missing %%EOF"
    assert b"/Type /Page" in raw, f"{path.name}: missing Page object"
    return len(raw)


def main() -> int:
    files = sorted(CORPUS.glob("*.mmd"))
    assert len(files) == 20, f"Expected 20 unique corpus diagrams, found {len(files)}"

    with tempfile.TemporaryDirectory(prefix="bmmdc_parity_") as td:
        out = Path(td)
        svg_dir = out / "svg"
        png_dir = out / "png"
        pdf_dir = out / "pdf"

        # 1. Batch render all 20 unique diagrams to SVG, PNG (2x), and PDF
        subprocess.run([str(BMMDC), "-i", str(CORPUS), "-o", str(svg_dir), "-e", "svg", "-q"], check=True)
        subprocess.run([str(BMMDC), "-i", str(CORPUS), "-o", str(png_dir), "-e", "png", "-s", "2", "-q"], check=True)
        subprocess.run([str(BMMDC), "-i", str(CORPUS), "-o", str(pdf_dir), "-e", "pdf", "-f", "-q"], check=True)

        for f in files:
            stem = f.stem
            tokens = EXPECTED_TOKENS.get(f.name, [])
            sw, sh = check_svg(svg_dir / f"{stem}.svg", tokens)
            pw, ph = check_png(png_dir / f"{stem}.png")
            pdf_len = check_pdf(pdf_dir / f"{stem}.pdf")
            print(f"  OK {f.name:<28s} SVG={sw:6.1f}x{sh:<6.1f}  PNG2x={pw:4d}x{ph:<4d}  PDF={pdf_len:6d} B")

        # 2. Verify upstream mmdc 12.2.0 accepts all 20 unique diagrams in one Markdown pass
        if MMDC.exists() and PUPPETEER_CFG.exists():
            md_path = out / "corpus20.md"
            md_parts = ["# 20-Diagram Unique Corpus\n\n"]
            for idx, f in enumerate(files, 1):
                md_parts.append(f"## {idx}. {f.stem}\n\n```mermaid\n{f.read_text().strip()}\n```\n\n")
            md_path.write_text("".join(md_parts))

            m_out = out / "mmdc_out.md"
            subprocess.run(
                [str(MMDC), "-p", str(PUPPETEER_CFG), "-i", str(md_path), "-o", str(m_out), "-e", "svg", "-q"],
                check=True,
            )
            rendered = sorted(out.glob("mmdc_out-*.svg"))
            assert len(rendered) == 20, f"mmdc rendered {len(rendered)}/20 corpus SVGs"
            for r in rendered:
                assert r.stat().st_size > 200, f"mmdc output {r.name} unexpectedly tiny"
            print(f"\nUpstream parity: mmdc 12.2.0 cleanly rendered all {len(rendered)}/20 unique corpus diagrams.")

        # 3. Verify extended pure-Blood diagram families (9 engines -> 13 families total)
        extended = [
            ("class.mmd", ["Renderer", "SvgBackend", "PngBackend", "Scene"]),
            ("er.mmd", ["CUSTOMER", "ORDER", "LINE_ITEM", "PRODUCT"]),
            ("gantt.mmd", ["Core Engine", "Diagram Expansion", "v0.2.0 Tag"]),
            ("gitgraph.mmd", ["main", "feat/diagrams", "v0.3.0"]),
            ("mindmap.mmd", ["bmmdc", "Backends", "Diagrams", "Zero Chrome"]),
            ("timeline.mmd", ["Evolution of bmmdc", "v0.1.0", "v0.3.0"]),
            ("sankey.mmd", ["Web", "API Gateway", "Cache Hit", "200 OK"]),
            ("xychart.mmd", ["CI Diagram Render Time", "Batch50", "10000"]),
            ("quadrant.mmd", ["Mermaid CLI Feature Priority", "Quick Wins", "Zero Chrome CLI"]),
        ]
        for fname, tokens in extended:
            src = ROOT / "fixtures" / fname
            stem = src.stem
            svg_p = out / f"ext_{stem}.svg"
            png_p = out / f"ext_{stem}.png"
            pdf_p = out / f"ext_{stem}.pdf"
            subprocess.run([str(BMMDC), "-i", str(src), "-o", str(svg_p), "-q"], check=True)
            subprocess.run([str(BMMDC), "-i", str(src), "-o", str(png_p), "-s", "2", "-q"], check=True)
            subprocess.run([str(BMMDC), "-i", str(src), "-o", str(pdf_p), "-f", "-q"], check=True)
            sw, sh = check_svg(svg_p, tokens)
            pw, ph = check_png(png_p)
            pdf_len = check_pdf(pdf_p)
            print(f"  OK ext/{fname:<24s} SVG={sw:6.1f}x{sh:<6.1f}  PNG2x={pw:4d}x{ph:<4d}  PDF={pdf_len:6d} B")

    print("\nPASS: 20/20 unique corpus + 9 extended diagram families (13 total) verified across SVG, PNG (2x), PDF, and labels.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
