"""Запускается только в GitHub Actions перед сборкой APK.

Для тайтлов из app/src/main/assets/catalog.json находит обложки и оценки по ID MyAnimeList:
сначала одним-двумя запросами к AniList GraphQL (поле idMal), для оставшихся — через Jikan.
Постеры сжимаются в webp и кладутся в assets/posters/<id>.webp, данные — в assets/catalog_meta.json.
Эти файлы генерируются при сборке и в git не попадают. Ошибки не прерывают сборку:
приложение само подгрузит недостающие постеры из сети.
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
DEADLINE = time.time() + 5 * 60

ANILIST_QUERY = """
query ($ids: [Int], $page: Int) {
  Page(page: $page, perPage: 50) {
    media(idMal_in: $ids, type: ANIME) {
      idMal
      title { romaji english }
      coverImage { extraLarge large }
      averageScore
      popularity
      siteUrl
      trailer { id site }
      studios(isMain: true) { nodes { name } }
      duration
    }
  }
}
"""


def http(url, data=None, headers=None, timeout=15):
    h = dict(UA)
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def anilist(ids):
    found = {}
    for page in (1, 2):
        body = json.dumps({"query": ANILIST_QUERY, "variables": {"ids": ids, "page": page}}).encode()
        try:
            raw = http("https://graphql.anilist.co", body, {"Content-Type": "application/json", "Accept": "application/json"})
        except Exception as e:
            print(f"AniList недоступен: {e}", flush=True)
            break
        media = json.loads(raw)["data"]["Page"]["media"]
        for m in media:
            if not m.get("idMal"):
                continue
            trailer = m.get("trailer") or {}
            found[m["idMal"]] = {
                "image": (m.get("coverImage") or {}).get("extraLarge") or (m.get("coverImage") or {}).get("large"),
                "score": round(m["averageScore"] / 10, 2) if m.get("averageScore") else None,
                "members": m.get("popularity"),
                "url": f"https://myanimelist.net/anime/{m['idMal']}",
                "trailer": f"https://www.youtube.com/watch?v={trailer['id']}" if trailer.get("site") == "youtube" and trailer.get("id") else None,
                "studios": [n["name"] for n in ((m.get("studios") or {}).get("nodes") or [])],
                "duration": f"{m['duration']} min per ep" if m.get("duration") else None,
                "src_title": (m.get("title") or {}).get("romaji"),
            }
        if len(media) < 50:
            break
    return found


def jikan(aid):
    d = json.loads(http(f"https://api.jikan.moe/v4/anime/{aid}", timeout=8))["data"]
    jpg = d["images"]["jpg"]
    return {
        "image": jpg.get("large_image_url") or jpg.get("image_url"),
        "score": d.get("score"),
        "members": d.get("members"),
        "rank": d.get("rank"),
        "status": d.get("status"),
        "url": d.get("url"),
        "trailer": (d.get("trailer") or {}).get("url"),
        "studios": [s["name"] for s in d.get("studios") or []],
        "duration": d.get("duration"),
        "rating": d.get("rating"),
        "src_title": d.get("title"),
    }


def save_meta(meta):
    with open(os.path.join(ASSETS, "catalog_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)


def main():
    os.makedirs(POSTERS, exist_ok=True)
    with open(os.path.join(ASSETS, "catalog.json"), encoding="utf-8") as f:
        catalog = json.load(f)
    items = catalog["anime"]
    info = anilist([x["id"] for x in items])
    print(f"AniList: найдено {len(info)}/{len(items)}", flush=True)

    jikan_ok = True
    meta, ok = {}, 0
    for item in items:
        aid = item["id"]
        if time.time() > DEADLINE:
            print(f"SKIP {aid:>6}  {item['original']}: лимит времени", flush=True)
            continue
        m = info.get(aid)
        if m is None and jikan_ok:
            try:
                m = jikan(aid)
                time.sleep(0.5)
            except Exception as e:
                print(f"Jikan недоступен ({e}), дальше без него", flush=True)
                jikan_ok = False
        if not m or not m.get("image"):
            print(f"ERR {aid:>6}  {item['original']}: нет данных", flush=True)
            continue
        try:
            im = Image.open(io.BytesIO(http(m["image"], timeout=20))).convert("RGB")
            w = 360
            h = round(im.height * w / im.width)
            im.resize((w, h), Image.LANCZOS).save(os.path.join(POSTERS, f"{aid}.webp"), "WEBP", quality=80)
            ok += 1
        except Exception as e:
            print(f"IMG {aid:>6}  {item['original']}: {e}", flush=True)
        meta[str(aid)] = {k: v for k, v in m.items() if k != "src_title"}
        save_meta(meta)
        print(f"OK  {aid:>6}  {item['original']}  <=  {m.get('src_title')}", flush=True)
    save_meta(meta)
    print(f"Постеров: {ok}/{len(items)}")


if __name__ == "__main__":
    main()
