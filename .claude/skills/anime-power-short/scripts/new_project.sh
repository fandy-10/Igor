#!/usr/bin/env bash
# Новый ролик из шаблона sharingan/ (самый свежий движок: точка чёрного, тайминги ElevenLabs, кандзи):
#   bash .claude/skills/anime-power-short/scripts/new_project.sh <slug>
# Создаёт папку <slug>/ с движком (gfx, chars, render, audio, align, art_assets, шрифты, build.sh)
# и папку voice/<slug>/ для озвучки. script.py и scenes.py копируются как пример — их переписывают.
set -euo pipefail
SLUG="${1:?укажи имя папки латиницей, например sharingan}"
cd "$(git rev-parse --show-toplevel)"
case "$SLUG" in *[!a-z0-9_]*|"") echo "имя: только a-z, 0-9, _"; exit 1;; esac
[ -e "$SLUG" ] && { echo "папка $SLUG уже есть"; exit 1; }
mkdir -p "$SLUG" "voice/$SLUG"
TPL="${TPL:-sharingan}"
cp -r "$TPL/fonts" "$SLUG/"
cp "$TPL"/{gfx,chars,render,audio,align,art_assets,script,scenes}.py "$TPL/build.sh" \
   "$TPL/requirements.txt" "$SLUG/"
chmod +x "$SLUG/build.sh"
sed -i 's/^OUT=.*$/OUT="${OUT:-$NAME}"/' "$SLUG/build.sh"   # renders/<slug>.mp4
# в шаблоне build.sh имя выхода = имя папки
grep -q "^$SLUG/build/" .gitignore || printf '%s/build/\n' "$SLUG" >> .gitignore
echo "готово: $SLUG/  (перепиши script.py, scenes.py, добавь персонажа в chars.py; озвучка -> voice/$SLUG/01.mp3 ...)"
