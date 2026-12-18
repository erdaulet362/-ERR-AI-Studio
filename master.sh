#!/bin/bash
set -eu
cd "$(dirname "$0")/runtime/minute"
ffmpeg -v error -y -i story.mp4 -i audio.wav -i story.srt -map 0:v -map 1:a -map 2:s -c:v copy -af 'volume=2.8dB,alimiter=limit=0.72:level=false:latency=true' -ar 48000 -ac 2 -c:a aac -b:a 192k -c:s mov_text -metadata:s:s:0 language=kaz -movflags +faststart master.tmp.mp4
ffmpeg -v error -xerror -i master.tmp.mp4 -map 0:v -map 0:a -f null -
ffmpeg -hide_banner -i master.tmp.mp4 -vn -af ebur128=peak=true -f null - 2>&1|tail -13 >sound.txt
mv master.tmp.mp4 ERR-Star-60.mp4
