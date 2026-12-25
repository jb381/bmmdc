#!/usr/bin/env python3
"""Generates and mixes the synced studio narrator voiceover with sidechain music ducking.

Uses Microsoft Neural TTS (`en-US-BrianMultilingualNeural`) via `uvx edge-tts`, applies
broadcast vocal EQ + compression, and sidechain-ducks Blood's `foley.wav` soundtrack
under the narrator so the beat punches through every cut and breath while speech stays crisp.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

VIDEO_DIR = Path(__file__).resolve().parent
BUILD_DIR = VIDEO_DIR / ".build"
VO_DIR = BUILD_DIR / "vo"

VOICE = "en-US-BrianMultilingualNeural"

# (cue_id, start_sec, max_end_sec, rate, text)
CUES: list[tuple[str, float, float, str, str]] = [
    ("01_rust", 0.06, 2.34, "+10%", "Mermaid CLI. Rebuilt in Rust."),
    ("02_blood", 2.65, 5.26, "-9%", "No. Rebuilt in Blood."),
    ("03_batch", 5.46, 9.14, "+29%", "Twenty diagrams in four milliseconds. Nearly six thousand times faster."),
    ("04_size", 9.26, 12.94, "+26%", "Two point two megabytes versus seven hundred thirty five. Zero Chrome."),
    ("05_latency", 13.06, 16.74, "+26%", "One millisecond per S V G. Two thousand times faster P D F."),
    ("06_terminal", 16.93, 21.32, "+17%", "Native SVG, PNG, and PDF. Zero headless Chrome."),
    ("07_outro", 21.60, 24.44, "+31%", "bmmdc. Drop-in Mermaid, rebuilt in Blood."),
]


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def generate_cue(cue_id: str, rate: str, text: str) -> Path:
    key = hashlib.sha256(f"{VOICE}|{rate}|{text}|-2Hz".encode()).hexdigest()[:16]
    raw_mp3 = VO_DIR / f"{cue_id}_{key}.mp3"
    clean_wav = VO_DIR / f"{cue_id}.wav"
    temporary = raw_mp3.with_suffix(".tmp.mp3")
    cmd = [
        "uvx",
        "--from",
        "edge-tts",
        "edge-tts",
        "--voice",
        VOICE,
        f"--rate={rate}",
        "--pitch=-2Hz",
        "--text",
        text,
        "--write-media",
        str(temporary),
    ]
    for attempt in range(3):
        if raw_mp3.exists() and raw_mp3.stat().st_size > 1000:
            break
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            if attempt == 2:
                raise
            continue
        if res.returncode == 0 and temporary.exists() and temporary.stat().st_size > 1000:
            temporary.replace(raw_mp3)
            break
        if attempt == 2:
            raise RuntimeError(f"edge-tts failed for {cue_id}:\n{res.stderr}")

    # Trim leading/trailing silence and convert to 48kHz stereo WAV
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(raw_mp3),
            "-af",
            (
                "silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,"
                "areverse,"
                "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB,"
                "areverse,"
                "aresample=48000"
            ),
            "-ac",
            "2",
            "-ar",
            "48000",
            str(clean_wav),
        ],
        check=True,
    )
    return clean_wav


def main() -> int:
    VO_DIR.mkdir(parents=True, exist_ok=True)
    music_wav = BUILD_DIR / "foley.wav"
    if not music_wav.exists():
        print(f"error: {music_wav} missing — run .build/launch first", file=sys.stderr)
        return 1

    cue_paths: list[tuple[str, float, Path, float]] = []
    for cue_id, start_s, max_end_s, rate, text in CUES:
        wav = generate_cue(cue_id, rate, text)
        dur = probe_duration(wav)
        budget = max_end_s - start_s
        if dur > budget:
            # Preserve pitch and the full sentence, including final consonants.
            tempo = dur / (budget - 0.04)
            if tempo > 1.25:
                raise ValueError(f"{cue_id} needs a faster speaking rate ({tempo:.2f}x)")
            fitted = wav.with_suffix(".fit.wav")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav),
                            "-af", f"atempo={tempo}", str(fitted)], check=True)
            wav = fitted
            dur = probe_duration(wav)
        end_s = start_s + dur
        if end_s > max_end_s or (cue_paths and start_s < cue_paths[-1][1] + cue_paths[-1][3]):
            raise ValueError(f"Voiceover timing violation at {cue_id}")
        print(f"  {cue_id:12s}  {start_s:5.2f}s -> {end_s:5.2f}s / {max_end_s:5.2f}s [OK]  {text}")
        cue_paths.append((cue_id, start_s, wav, dur))

    # Build a single 25.0s narration track (48kHz stereo) with broadcast vocal processing
    inputs: list[str] = []
    filter_parts: list[str] = []
    mix_labels: list[str] = []
    for idx, (_, start_s, wav, _) in enumerate(cue_paths):
        inputs += ["-i", str(wav)]
        delay_ms = int(round(start_s * 1000))
        lbl = f"v{idx}"
        filter_parts.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},apad=whole_dur=25.0[{lbl}]")
        mix_labels.append(f"[{lbl}]")

    # Broadcast vocal chain: high-pass rumble cut, warm body + presence sheen, gentle compression
    vo_chain = (
        "".join(mix_labels)
        + f"amix=inputs={len(cue_paths)}:duration=first:normalize=0,"
        + "highpass=f=85,"
        + "equalizer=f=180:t=q:w=1.2:g=1.8,"
        + "equalizer=f=3200:t=q:w=1.3:g=2.4,"
        + "equalizer=f=9000:t=q:w=1.0:g=1.5,"
        + "acompressor=threshold=-18dB:ratio=3.2:attack=5:release=90:makeup=3.5,"
        + "alimiter=limit=0.92:attack=2:release=40,"
        + "atrim=0:25.0,asetpts=PTS-STARTPTS[vo]"
    )
    filter_parts.append(vo_chain)

    vo_full_wav = BUILD_DIR / "narration.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[vo]",
            "-c:a",
            "pcm_f32le",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(vo_full_wav),
        ],
        check=True,
    )

    # Mix music (foley.wav) + narration (narration.wav) with smooth sidechain ducking + final limiter
    final_wav = BUILD_DIR / "master.wav"
    mix_filter = (
        "[0:a]volume='1.05-0.53*clip((t-21.40)/0.12,0,1)*clip((22.86-t)/0.28,0,1)':eval=frame[m_base];"
        "[1:a]asplit=2[vo_sc][vo_mix];"
        "[m_base][vo_sc]sidechaincompress=threshold=0.077:ratio=3.5:attack=14:release=180:knee=4:makeup=1[m_ducked];"
        "[vo_mix]volume=0.92[vo_boost];"
        "[m_ducked][vo_boost]amix=inputs=2:duration=first:normalize=0,"
        "loudnorm=I=-13.5:TP=-1.8:LRA=5,"
        "atrim=0:25.0,asetpts=PTS-STARTPTS[out]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(music_wav),
            "-i",
            str(vo_full_wav),
            "-filter_complex",
            mix_filter,
            "-map",
            "[out]",
            "-c:a",
            "pcm_f32le",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(final_wav),
        ],
        check=True,
    )

    # Remux onto video/bmmdc-launch.mp4 unless --audio-only was passed
    audio_only = "--audio-only" in sys.argv[1:]
    mp4 = VIDEO_DIR / "bmmdc-launch.mp4"
    if not audio_only and mp4.exists():
        tmp_mp4 = BUILD_DIR / "launch_narrated.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(mp4),
                "-i",
                str(final_wav),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(tmp_mp4),
            ],
            check=True,
        )
        shutil.move(str(tmp_mp4), str(mp4))
        print(f"Updated {mp4} with narrated master mix.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
