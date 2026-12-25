# bmmdc launch film

[Watch the 16.5-second clip](bmmdc-launch.mp4) · 1920 × 1080 · 60 fps · H.264 + stereo AAC

Run `./video/render.sh` from the repository root. The Linux build uses Blood 0.0.23, Bash, curl, GNU tar, sha256sum, Fontconfig and FFmpeg with librsvg, libx264 and AAC. The script uses the existing `./bmmdc` binary or builds it if missing. The first run downloads the pinned Geist font package and checks its SHA-256 digest. All intermediate files stay in the ignored `video/.build/` directory.

## How it works

- `render.sh` runs bmmdc on the flowchart, sequence and architecture fixtures with the dark, default and blood themes respectively.
- `main.blood` uses Blood’s `timeline` package to sample 990 frames. `scenes.blood` animates the text, original SVG artwork, benchmark counters and actual diagram outputs using `motion`.
- `foley.blood` composes a 120 BPM D-minor electronic soundtrack + cut-synced hardware foley directly in Blood's `audio.Score` engine (`Rack.braun_kit`, `Rack.warm_analog_sub`, `Rack.glass_fm_pluck`, `Rack.hardware_foley`, `Rack.tension_riser`, sidechain ducking, studio reverb, and `-13.0 LUFS` mastering) and bounces a 48 kHz stereo WAV.
- `narrator.py` generates a synced neural voiceover (`en-US-BrianMultilingualNeural` via `uvx edge-tts`), applies broadcast vocal EQ/compression, and sidechain-ducks the Blood soundtrack cleanly underneath the narrator (pass `NARRATOR=0 ./video/render.sh` for the music-only mix).
- FFmpeg rasterizes the SVG frames with librsvg and Fontconfig for text shaping, encodes four scenes concurrently, then joins them with the sound effects and moves the MP4 index to the front for streaming.

## Measurements

The on-screen figures are a fixed snapshot of [the recorded benchmark](../bench/results.json). The browser alone occupies 367.9 MB, rounded to 368 MB. The 735.4 MB total includes Node dependencies. Ratios use the original measurements before rounding.

The race illustrates a per-file mmdc 12.2.0 loop against bmmdc’s parallel directory mode. Intermediate counts and timers are animated independently so both runs fit on screen. Only the final times are measured. The mmdc batch ran once. Each comparison bar uses its own linear range, with a round marker to keep subpixel widths visible.
