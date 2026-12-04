#!/usr/bin/env python3
"""Скачивает готовую озвучку эпизода (ElevenLabs) по манифесту anim/episodes/<ep>_voice.json
в .voice_cache/<ep>/<id>.mp3. Уже скачанные файлы не трогает: ссылки ElevenLabs живут
несколько часов, поэтому файлы хранятся в кэше GitHub Actions и дальше берутся оттуда.

    python anim/fetch_voice.py --episode ep01
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".voice_cache"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", default="ep01")
    args = ap.parse_args()
    man = json.loads((ROOT / "anim" / "episodes" / f"{args.episode}_voice.json").read_text(encoding="utf-8"))
    out = CACHE / args.episode
    out.mkdir(parents=True, exist_ok=True)
    missing = 0
    for line in man["lines"]:
        dst = out / f"{line['id']}.mp3"
        if dst.exists() and dst.stat().st_size > 2000:
            print(f"[voice] {dst.name}: уже в кэше ({dst.stat().st_size} байт)")
            continue
        ok = False
        for attempt in range(3):
            try:
                req = urllib.request.Request(line["url"], headers={"User-Agent": "anim-fetch/1.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = r.read()
                if len(data) < 2000:
                    raise ValueError(f"слишком маленький ответ: {len(data)} байт")
                dst.write_bytes(data)
                print(f"[voice] {dst.name}: скачан ({len(data)} байт)")
                ok = True
                break
            except Exception as e:  # noqa: BLE001
                print(f"[voice] {dst.name}: попытка {attempt + 1} не удалась: {e}")
                time.sleep(3 * (attempt + 1))
        if not ok:
            missing += 1
    if missing:
        print(f"::warning title=Озвучка::не удалось скачать {missing} файл(ов): ссылки ElevenLabs истекли. "
              "Эти реплики будут без голоса (только субтитры).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
