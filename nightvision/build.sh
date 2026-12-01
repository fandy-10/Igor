#!/usr/bin/env bash
# Полная сборка ролика «Ночное зрение Алукарда».
# Нужны: ffmpeg, python3 и пакеты из nightvision/requirements.txt (+ libegl1 для skia).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 nightvision/align.py                 # озвучка voice/nightvision/*.mp3 -> тайминги слов
python3 nightvision/audio.py                 # подложка + эффекты + мастер -14 LUFS
python3 nightvision/render.py --jobs "${JOBS:-$(nproc)}"   # 3324 кадра 1080x1920 @ 60 fps
mkdir -p renders
ffmpeg -v error -y -i nightvision/build/video_only.mp4 -i nightvision/build/mix.wav \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 44100 -movflags +faststart \
  -shortest renders/nightvision_alucard.mp4
echo "готово: renders/nightvision_alucard.mp4"
