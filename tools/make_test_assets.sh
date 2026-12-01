#!/bin/sh
# Generates the synthetic media used by tools/test6.py (needs ffmpeg).
#  scenes.webm  6 s: testsrc | smptebars | mandelbrot (shot changes at 2 s and 4 s), 300 Hz tone with pauses at 1.2-2.6 s and 3.6-5 s
#  move.webm    4 s 16:9: a white square moving left to right (auto reframe tracking)
#  music.wav    8 s 440 Hz tone (ducking)
set -e
OUT="${1:-/workspace/work/editor}"
cd "$OUT"
ffmpeg -v error -y -f lavfi -i testsrc=s=640x360:r=30:d=2 -f lavfi -i smptebars=s=640x360:r=30:d=2 -f lavfi -i mandelbrot=s=640x360:r=30 \
  -f lavfi -i "aevalsrc='0.5*sin(2*PI*300*t)*(between(t,0,1.2)+between(t,2.6,3.6)+between(t,5,6))':s=48000:d=6" \
  -filter_complex "[2]trim=duration=2,setpts=PTS-STARTPTS[m];[0][1][m]concat=n=3:v=1:a=0[v]" -map "[v]" -map 3 -c:v libvpx -b:v 1M -c:a libopus -t 6 scenes.webm
ffmpeg -v error -y -f lavfi -i color=c=0x101010:s=640x360:r=30:d=4 -f lavfi -i color=c=white:s=90x90:r=30:d=4 \
  -filter_complex "[0][1]overlay=x='30+t*130':y=135:shortest=1[v]" -map "[v]" -c:v libvpx -b:v 800k move.webm
ffmpeg -v error -y -f lavfi -i "sine=frequency=440:sample_rate=48000:duration=8" -af volume=0.6 music.wav
echo "wrote scenes.webm move.webm music.wav in $OUT"
