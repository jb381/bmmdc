# bmmdc launch film

[Watch the 25-second film](bmmdc-launch.mp4) · 1920 × 1080 · 60 fps · H.264 + stereo AAC

Run `./video/render.sh` from the repository root. The Linux build uses Blood 0.0.23, Bash, curl, GNU tar, sha256sum, sed, Fontconfig, FFmpeg with librsvg, libx264 and AAC, ffprobe, Python 3 and uvx. The script uses the existing `./bmmdc` binary or builds it if missing.

The first run downloads Geist, Instrument Serif and the Rust logo and verifies all three SHA-256 digests. Narration uses the online Microsoft neural voice `en-US-BrianMultilingualNeural` through edge-tts. Each take is cached by voice, pitch, rate and text under `.build/vo/`. Run `NARRATOR=0 ./video/render.sh` for the instrumental version. Run `python3 video/narrator.py` after a render to replace the mix without re-encoding the picture.

## Picture and sound

- `main.blood` samples the timeline at 60 fps for 1,500 frames. `scenes.blood` uses motion easing and SVG to animate the titles, mirrored ripples and benchmark instruments.
- The terminal runs the command shown on screen against [architecture.mmd](architecture.mmd) at build time. The script changes the SVG palette for the red display while preserving the original layout and labels.
- `foley.blood` uses Blood’s audio.Score engine to render 48 kHz stereo. A D-major chime cuts to a brass swell and bass impact, then a 120 BPM D-minor groove. The keyboard and terminal share one clock. The instrumental master targets −13 LUFS.
- `narrator.py` checks each cue against its scene deadline, applies vocal EQ and compression, and sidechain-ducks the music. FFmpeg adds the red glow, encodes four frame ranges concurrently and muxes the narrated master.

## Reading the instruments

The figures are a fixed snapshot of [the recorded benchmark](../bench/results.json). Ratios use the original measurements before rounding.

- The batch compares one parallel directory render with 20 invocations of mmdc. The mmdc batch ran once. Packet motion illustrates concurrency.
- The size display rounds the Node dependencies and Chromium footprint to 245 cells of 3 MB each. The native executable occupies part of one cell.
- Each major dial division is 50 ms, with a full turn spanning three seconds. The dial compares the single flowchart SVG medians. PDF timings use the separate architecture benchmark.
