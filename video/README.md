# bmmdc launch film · V3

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
| 8–12 | Full-frame SVGs from the [flowchart](../fixtures/flowchart.mmd), [sequence](../fixtures/sequence.mmd) and [architecture](architecture.mmd) inputs in dark, default and blood themes. |
| 12–15 | Install footprint fills 245 cells, then collapses to a partial cell. |
| 15–18 | Terminal-drop logo, typed command and musical resolution. Speech must finish by 17.35 s. |

`main.blood` and `scenes.blood` sample the animation at 60 fps. FFmpeg adds glow to the BLOOD title and encodes six ranges concurrently. `foley.blood` uses Blood’s `audio.Score` for nine bars at 120 BPM. The terminal and mechanical key sounds share a clock. `narrator.py` trims pauses and checks all eight cues, failing on overruns or overlaps. The vocal drives a sidechain compressor on the music before final loudness processing.

## Measurements

The [recorded benchmark](../bench/results.json) compares one Markdown file containing 20 diagrams, with one CLI invocation per run and Chromium reused within each mmdc run. Median elapsed times are 8,594.014 ms for mmdc 12.2.0 (three runs) and 3.320 ms for bmmdc (15 runs). The counters and segment animation illustrate progress. The final times and 2,588.6× ratio come from the benchmark.

The chip rounds the 735.4 MiB installation including Chromium to 245 cells at 3 MiB per cell. The 2.2 MiB native binary fills about 73% of one cell. The 337.6× ratio uses the recorded byte counts before rounding.
