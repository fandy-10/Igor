"""Запускается только в GitHub Actions перед сборкой APK.

Для каждого тайтла из app/src/main/assets/catalog.json берёт данные из Jikan (MyAnimeList),
скачивает постер, сжимает в webp и кладёт в assets/posters/<id>.webp, а оценки и ссылки —
в assets/catalog_meta.json. Эти файлы генерируются при сборке и в git не попадают.
Ошибки по отдельным тайтлам не прерывают сборку: приложение подгрузит постер из сети.
"""
import io
import json
import os
import time
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets")
POSTERS = os.path.join(ASSETS, "posters")
UA = {"User-Agent": "Animedroch-build/2.0"}
DEADLINE = time.time() + 5 * 60  # не больше 5 минут на все постеры


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
                return r.read()
        except Exception:
            if i == tries - 1 or time.time() > DEADLINE:
                raise
            time.sleep(2 + 2 * i)


def save_meta(meta):
    with open(os.path.join(ASSETS, "catalog_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)


def main():
    os.makedirs(POSTERS, exist_ok=True)
    with open(os.path.join(ASSETS, "catalog.json"), encoding="utf-8") as f:
        catalog = json.load(f)
    meta, ok = {}, 0
    for item in catalog["anime"]:
        aid = item["id"]
        if time.time() > DEADLINE:
            print(f"SKIP {aid:>6}  {item['original']}: лимит времени", flush=True)
            continue
        try:
            d = json.loads(get(f"https://api.jikan.moe/v4/anime/{aid}"))["data"]
            jpg = d["images"]["jpg"]
            img = jpg.get("large_image_url") or jpg.get("image_url")
            meta[str(aid)] = {
                "image": img,
                "score": d.get("score"),
                "members": d.get("members"),
                "rank": d.get("rank"),
                "status": d.get("status"),
                "url": d.get("url"),
                "trailer": (d.get("trailer") or {}).get("url"),
                "studios": [s["name"] for s in d.get("studios") or []],
                "duration": d.get("duration"),
                "rating": d.get("rating"),
            }
            im = Image.open(io.BytesIO(get(img))).convert("RGB")
            w = 360
            h = round(im.height * w / im.width)
            im.resize((w, h), Image.LANCZOS).save(os.path.join(POSTERS, f"{aid}.webp"), "WEBP", quality=80)
            ok += 1
            save_meta(meta)
            print(f"OK  {aid:>6}  {item['original']}  <=  MAL: {d.get('title')}", flush=True)
        except Exception as e:
            print(f"ERR {aid:>6}  {item['original']}: {e}", flush=True)
        time.sleep(0.8)
    save_meta(meta)
    print(f"Постеров: {ok}/{len(catalog['anime'])}")


if __name__ == "__main__":
    main()
