#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PATH:$HOME/.blood/bin:$HOME/.local/bin"
mkdir -p .build
if [[ ! -x ../bmmdc ]]; then (cd .. && blood build --release -o ./bmmdc); fi
../bmmdc -i architecture.mmd -o .build/arch.svg -t blood
# Keep the renderer’s geometry and labels, matching the display palette.
sed 's/#0c090b/none/g;s/#3a1820/none/g;s/#1c1115/#240406/g;s/#e11d48/#eb1927/g;
     s/#f43f5e/#ff2835/g;s/#f6efef/#ff534d/g;s/sans-serif/Geist/g' \
    .build/arch.svg >.build/arch-red.svg

fetch() {
    if [[ ! -f $1 ]]; then
        curl -fsSL --retry 3 "$2" -o "$1.tmp"
        mv "$1.tmp" "$1"
    fi
    echo "$3  $1" | sha256sum -c -
}
(
    cd .build
    fetch geist-1.10.0.tgz https://registry.npmjs.org/geist/-/geist-1.10.0.tgz \
        99d857a86c158a2b509beabc19cf3a2fc06526baf915a39d760a2a7f8c450d56
    fetch InstrumentSerif-Regular.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/instrumentserif/InstrumentSerif-Regular.ttf \
        498efd461f6ddfcb7a111bf9a565709d2085d48201d501ead960d93e84ffbb88
    fetch rust.svg https://www.rust-lang.org/logos/rust-logo-blk.svg \
        6d6e0fd29e2015bec5ca9bdbdc11ede1e84fb792c560599b58e564346825a229
    tar xf geist-1.10.0.tgz --wildcards '*.ttf'
    cp InstrumentSerif-Regular.ttf package/dist/fonts/
    cat >fonts.conf <<XML
<fontconfig>
<dir prefix="relative">package/dist/fonts</dir>
<cachedir>$PWD/font-cache</cachedir>
</fontconfig>
XML
)
export FONTCONFIG_FILE="$PWD/.build/fonts.conf"
blood build -o .build/launch
.build/launch
track=.build/foley.wav
if [[ ${NARRATOR:-1} != 0 ]]; then
    python3 narrator.py --audio-only
    track=.build/master.wav
fi

# Blur a quarter-resolution copy of the red light, preserving sharp strokes
# in the foreground. Leave the white opening untreated.
convert='scale=out_color_matrix=bt709,format=yuv420p'
glow="format=gbrp,split[sharp][halo];[halo]scale=480:270:flags=area,gblur=sigma=6:steps=2,lutrgb=r='max(0,val-14)*0.43':g='val*0.18':b='val*0.14',scale=1920:1080:flags=bilinear[soft];[sharp][soft]blend=all_mode=addition,$convert"
encode() {
    ffmpeg -nostdin -loglevel error -y -filter_threads 1 -framerate 60 -start_number "$1" -i .build/f%d.svg \
        -frames:v "$2" -vf "${3:-$glow}" -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
        -c:v libx264 -threads 2 -preset fast -crf 15 ".build/part$1.mp4"
}
encode 0 144 "$convert" & intro=$!
encode 144 408 & drop=$!
encode 552 456 & instruments=$!
encode 1008 492 & closing=$!
for pid in "$intro" "$drop" "$instruments" "$closing"; do wait "$pid"; done
printf "file 'part%s.mp4'\n" 0 144 552 1008 > .build/parts.txt
ffmpeg -loglevel error -y -f concat -i .build/parts.txt -i "$track" \
    -c:v copy -c:a aac -b:a 192k -movflags +faststart .build/launch.mp4
mv .build/launch.mp4 bmmdc-launch.mp4
