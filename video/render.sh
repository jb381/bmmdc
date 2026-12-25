#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .build
if [[ ! -x ../bmmdc ]]; then (cd .. && blood build --release -o ./bmmdc); fi
for item in architecture:blood flowchart:dark sequence:default; do
    name=${item%:*}
    ../bmmdc -i "../fixtures/$name.mmd" -t "${item#*:}" -o ".build/$name.svg"
done

# Isolate our display fonts from the host's collection.
(
    cd .build
    if [[ ! -f geist-1.10.0.tgz ]]; then
        curl -fsSLo geist-1.10.0.tgz https://registry.npmjs.org/geist/-/geist-1.10.0.tgz
    fi
    echo '99d857a86c158a2b509beabc19cf3a2fc06526baf915a39d760a2a7f8c450d56  geist-1.10.0.tgz' | sha256sum -c -
    tar xf geist-1.10.0.tgz --wildcards '*.ttf'
    cat > fonts.conf <<XML
<fontconfig>
<include>/etc/fonts/fonts.conf</include>
<dir prefix="relative">package/dist/fonts</dir>
</fontconfig>
XML
)
export FONTCONFIG_FILE="$PWD/.build/fonts.conf"
blood build -o .build/launch
.build/launch

# librsvg decodes one frame at a time. Encode the four scenes concurrently
# and concatenate their H.264 streams without recompressing.
encode() {
    ffmpeg -nostdin -loglevel error -y -framerate 60 -start_number "$1" -i .build/f%d.svg \
        -frames:v "$2" -vf 'scale=out_color_matrix=bt709,format=yuv420p' \
        -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
        -c:v libx264 -threads 2 -preset fast -crf 15 ".build/part$1.mp4"
}
encode 0 210 & hook=$!
encode 210 330 & race=$!
encode 540 270 & diagrams=$!
encode 810 180 & outro=$!
for pid in "$hook" "$race" "$diagrams" "$outro"; do wait "$pid"; done
printf "file 'part%s.mp4'\n" 0 210 540 810 > .build/parts.txt
AUDIO_TRACK=.build/foley.wav
if [[ "${NARRATOR:-1}" != "0" ]] && command -v uvx >/dev/null 2>&1; then
    python3 narrator.py --audio-only
    AUDIO_TRACK=.build/master.wav
fi
ffmpeg -loglevel error -y -f concat -i .build/parts.txt -i "$AUDIO_TRACK" \
    -c:v copy -c:a aac -b:a 192k -movflags +faststart .build/launch.mp4
mv .build/launch.mp4 bmmdc-launch.mp4
