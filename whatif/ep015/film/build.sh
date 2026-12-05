#!/bin/sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd); LIB=${LIB:-/root/lemo-opuscar}
cd "$HERE"; "$LIB/.venv/bin/python" timeline.py
cd "$LIB"; node core/render/video.mjs "$HERE" --size 1080x1920 --fps 30 --workers 2 --out "$HERE/out/video.mp4"
cd "$HERE"; "$LIB/.venv/bin/python" mix.py
M=$(ffmpeg -hide_banner -i out/mix.wav -af highpass=f=60,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
g(){ echo "$M" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
ffmpeg -y -loglevel error -i out/video.mp4 -i out/mix.wav -af "highpass=f=60,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true" -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -ar 48000 -b:a 192k -movflags +faststart -shortest KyaHogaAgar_015.mp4
