# bmmdc launch film · V3.1

[Watch the 18.000-second film](bmmdc-launch.mp4) · 1,920 × 1,080 · 60 fps · 1,080 frames · H.264 + 48 kHz stereo AAC

## Render

Run from the repository root. Either render replaces the MP4.

```sh
./video/render.sh                # Narrated
NARRATOR=0 ./video/render.sh     # Instrumental
```

The Linux build uses Blood 0.0.23 with the locked `motion`, `timeline` and `audio` packages, Bash, curl, GNU tar, sha256sum, Fontconfig and FFmpeg with librsvg, libx264 and AAC. The script runs the existing `./bmmdc` binary or builds a release binary in `video/.build/`. The first run downloads Geist, Geist Mono, Instrument Serif and the Rust logo and verifies the archives and files by SHA-256.

Narration also requires Python 3.9+, ffprobe and uvx. The script checks for uvx before starting unless `NARRATOR=0`. It uses `edge-tts==7.4.2` and Microsoft's online Brian voices, with US English for the opening question and “No.” and multilingual Brian for the remaining lines. Takes are cached by voice, pitch, rate and text under `video/.build/vo/`. After rendering, run `python3 video/narrator.py` to replace the audio without encoding the picture again.

## Picture and sound

| Seconds | Scene |
| --- | --- |
| 0–1.5 | White Rust question and glass plucks. The chord cuts out at 1.38 s. |
| 1.5–3 | Reflected BLOOD title, brass and sub impact. The reply starts at 1.78 s. |
| 3–8 | Simulated race. The two measured results lock at 3.25 s and 5.50 s. |
| 8–12 | A dark [flowchart](flowchart.mmd), a default-theme [sequence](../fixtures/sequence.mmd) on a rounded white canvas with five-frame fades, and a Blood-themed [architecture diagram](architecture.mmd). |
| 12–15 | Install footprint fills 245 cells, then collapses to a partial cell. |
| 15–18 | Terminal-drop logo, typed command, GitHub URL and musical resolution. Speech must finish by 17.35 s. |

`main.blood` and `scenes.blood` sample the animation at 60 fps. FFmpeg adds glow to the BLOOD title and encodes six ranges concurrently. `foley.blood` uses Blood’s `audio.Score` for nine bars at 120 BPM. The terminal and mechanical key sounds share a clock. `narrator.py` trims pauses and checks all eight cues, failing on overruns or overlaps. The vocal drives a sidechain compressor on the music before final loudness processing.

## Measurements

The [recorded benchmark](../bench/results.json) renders 20 unique diagrams from the [corpus](../fixtures/corpus) to SVG in one Markdown file. Each run invokes the CLI once. mmdc 12.2.0 reuses Chromium within that run.

| CLI | Runs | Median elapsed time | On screen |
| --- | ---: | ---: | ---: |
| bmmdc | 15 | 3.162 ms | 3.16 ms |
| mmdc 12.2.0 | 3 | 8,420.931 ms | 8.42 s |

The counters simulate progress. The benchmark reports **2,663.2× faster** using the medians before display rounding.

The chip represents the 735.4 MiB mmdc installation including Chromium as 245 cells at approximately 3 MiB per cell. The 2.2 MiB native binary fills about 73% of one cell. The **334.6× smaller** figure uses the recorded byte counts before rounding. The narration says “megabytes” while the graphic shows MiB.
