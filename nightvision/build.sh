#!/usr/bin/env bash
# Полная сборка ролика из этой папки: озвучка voice/<папка>/NN.mp3 -> renders/<папка>.mp4
# Нужны: ffmpeg, python3 и пакеты из requirements.txt (+ libegl1 для skia).
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
NAME="$(basename "$DIR")"
OUT="${OUT:-nightvision_alucard}"   # имя файла в renders/
cd "$DIR/.."
python3 "$NAME/align.py"                              # тайминги слов
python3 "$NAME/audio.py"                              # подложка + эффекты + мастер -14 LUFS
python3 "$NAME/render.py" --jobs "${JOBS:-$(nproc)}"  # кадры 1080x1920 @ 60 fps
mkdir -p renders
ffmpeg -v error -y -i "$NAME/build/video_only.mp4" -i "$NAME/build/mix.wav" \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 44100 -movflags +faststart \
  -shortest "renders/$OUT.mp4"
echo "готово: renders/$OUT.mp4"
