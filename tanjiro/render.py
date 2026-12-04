#!/usr/bin/env python3
"""Рендер ролика 1080x1920, 60 fps (планы — в scenes.py этой папки).

  python <папка>/align.py                       # 1) озвучка -> build/voice.wav + тайминги слов
  python <папка>/render.py --stills 0.5,5.6,12  # кадры-превью в build/stills/
  python <папка>/render.py                      # 2) полный рендер -> build/video_only.mp4
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
import skia

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import gfx as G  # noqa: E402
import scenes as S  # noqa: E402

W, H, FPS = 1080, 1920, 60
BUILD = HERE / "build"


# ----------------------------------------------------------------------------- отрисовка
def draw_shot(i, t):
    arr = np.zeros((H, W, 4), np.uint8)
    cv = skia.Surface(arr).getCanvas()
    cv.clear(skia.ColorBLACK)
    st, fn, _ = S.SHOTS[i]
    fn(cv, t, t - st)
    return arr[:, :, :3].astype(np.float32) / 255.0


def hblur(img, amount, shift):
    """горизонтальный смаз (whip): усреднение сдвинутых копий"""
    k = max(1, int(amount))
    ker = np.ones((1, k), np.float32) / k
    out = cv2.filter2D(img, -1, ker, borderType=cv2.BORDER_REFLECT)
    if shift:
        M = np.float32([[1, 0, shift], [0, 1, 0]])
        out = cv2.warpAffine(out, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return out


def gblur(img, s):
    if s < 0.3:
        return img
    return cv2.GaussianBlur(img, (0, 0), s)


def compose_scene(t):
    i = S.shot_at(t)
    st, _, kind = S.SHOTS[i]
    nxt = S.SHOTS[i + 1] if i + 1 < len(S.SHOTS) else None
    # переход на выходе в следующий план (смаз/растворение начинаются заранее)
    if nxt is not None:
        nst, _, nkind = nxt
        if nkind == "whip" and t >= nst - 0.14:
            k = (t - (nst - 0.14)) / 0.14
            img = draw_shot(i, t)
            return hblur(img, 8 + 160 * k ** 1.5, -260 * k ** 2) * (1 + 0.25 * k), 0.0
        if nkind in ("dissolve", "zoomfade") and t >= nst - 0.12:
            k = (t - (nst - 0.12)) / 0.27
            a, b = draw_shot(i, t), draw_shot(i + 1, t)
            img = a * (1 - k) + b * k
            if nkind == "dissolve":
                img = gblur(img, 14 * math.sin(k * math.pi)) * (1 - 0.35 * math.sin(k * math.pi)) + 0.35 * math.sin(k * math.pi) * 0.55
            return img, 0.0
    lt = t - st
    if kind == "whip" and lt < 0.14:
        k = 1 - lt / 0.14
        img = draw_shot(i, t)
        return hblur(img, 8 + 160 * k ** 1.5, 300 * k ** 2) * (1 + 0.25 * k), 0.0
    if kind in ("dissolve", "zoomfade") and lt < 0.15:
        k = (lt + 0.12) / 0.27
        a, b = draw_shot(i - 1, t), draw_shot(i, t)
        img = a * (1 - k) + b * k
        if kind == "dissolve":
            img = gblur(img, 14 * math.sin(k * math.pi)) * (1 - 0.35 * math.sin(k * math.pi)) + 0.35 * math.sin(k * math.pi) * 0.55
        return img, 0.0
    if kind == "white" and t < st + 0.0:
        pass
    # белая вспышка вокруг склейки: рисуем старый план до st
    if nxt is not None and nxt[2] == "white" and t >= nxt[0] - 0.1:
        return draw_shot(i, t), 0.0
    return draw_shot(i, t), 0.0


def flash_amount(t):
    """белый слой (screen) поверх кадра: флэш-каты, белые вспышки, шов петли"""
    a = 0.0
    for i, (st, _, kind) in enumerate(S.SHOTS):
        if i == 0:
            continue
        age = t - st
        if kind in ("flash", "impact"):
            if 0 <= age < 0.4:
                a = max(a, (0.19 if kind == "flash" else 0.3) * math.exp(-age / 0.095))
        elif kind == "white":
            a = max(a, white_profile(age))
        elif kind == "whip":
            if -0.1 <= age < 0.25:
                a = max(a, 0.12 * math.exp(-abs(age) / 0.08))
        elif kind == "dissolve":
            if 0 <= age < 0.3:
                a = max(a, 0.08 * math.exp(-age / 0.1))
    for ev in S.EXTRA_WHITE:
        a = max(a, white_profile(t - ev))
    # шов петли: вспышка в LOOP_EV продолжается в начале ролика
    age = t - S.LOOP_EV if t >= S.LOOP_EV else t + (S.T_END - S.LOOP_EV)
    if 0 <= age < 0.4:
        a = max(a, 0.24 * math.exp(-age / 0.1))
    return min(1.0, a)


def white_profile(age):
    if -0.1 <= age < 0:
        return (1 + age / 0.1) ** 2
    if 0 <= age < 0.05:
        return 1.0
    if 0.05 <= age < 0.25:
        return (1 - (age - 0.05) / 0.2) ** 1.6
    return 0.0


def is_inverted(t):
    for ev in S.INVERT:
        if 0 <= t - ev < 1.0 / 30:
            return True
    return False


# ----------------------------------------------------------------------------- пост
VIG = None


def vignette_map():
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.46) / (H * 0.62)) ** 2)
        VIG = (1 - 0.42 * np.clip(d - 0.35, 0, 1) ** 1.4)[..., None].astype(np.float32)
    return VIG


def post(img, t):
    # bloom: яркие места -> размытие в 1/4 разрешения -> обратно
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    lum = small.max(axis=2, keepdims=True)
    hi = small * np.clip((lum - 0.55) / 0.45, 0, 1)
    b1 = cv2.GaussianBlur(hi, (0, 0), 5)
    b2 = cv2.GaussianBlur(hi, (0, 0), 18)
    bloom = cv2.resize(b1 * 0.55 + b2 * 0.65, (W, H), interpolation=cv2.INTER_LINEAR)
    img = img + bloom * (1 - img * 0.5)
    # виньетка
    img = img * vignette_map()
    # лёгкая S-кривая + цветной подъём теней (p1 ~ 7-10)
    img = np.clip(img, 0, 1.4)
    img = img / (1 + img * 0.18) * 1.18
    lift = np.array([0.008, 0.008, 0.018], np.float32)
    img = np.clip(img, 0, None) * 1.14                     # ночные сцены темнее эталона: экспозиция +14%
    img = img * (1 - lift) + lift
    # мягкое плечо: белое упирается в ~243, клиппинг остаётся только во вспышках
    img = np.where(img > 0.8, 0.8 + (1 - np.exp(-(img - 0.8) / 0.155)) * 0.155, img)
    # вспышки
    fa = flash_amount(t)
    if fa > 0:
        img = 1 - (1 - np.clip(img, 0, 1)) * (1 - fa)
    if is_inverted(t):
        inv = 1 - np.clip(img, 0, 1)
        img = inv * np.array([0.55, 0.95, 1.05], np.float32)
    return np.clip(img, 0, 1)


def render_frame(n):
    t = n / FPS
    img, _ = compose_scene(t)
    u8 = np.ascontiguousarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    arr = np.dstack([u8, np.full((H, W, 1), 255, np.uint8)])
    cv = skia.Surface(arr).getCanvas()
    S.overlays(cv, t)
    S.captions(cv, t)
    out = post(arr[:, :, :3].astype(np.float32) / 255.0, t)
    return (out * 255 + 0.5).astype(np.uint8)


# ----------------------------------------------------------------------------- рендер
def worker(args):
    idx, a, b, path = args
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-x264-params", "keyint=60",
           str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for n in range(a, b):
        p.stdin.write(render_frame(n).tobytes())
        if (n - a) % 120 == 0:
            el = time.time() - t0
            print(f"[part {idx}] {n - a}/{b - a} frames, {el:.0f}s", flush=True)
    p.stdin.close()
    p.wait()
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    args = ap.parse_args()
    if args.stills:
        out = BUILD / "stills"
        out.mkdir(parents=True, exist_ok=True)
        import PIL.Image
        for s in args.stills.split(","):
            t = float(s)
            PIL.Image.fromarray(render_frame(int(round(t * FPS)))).save(out / f"t{t:06.2f}.png")
        print("stills ->", out)
        return
    total = int(round((args.end or S.T_END) * FPS))
    first = int(round(args.start * FPS))
    n = total - first
    jobs = args.jobs
    parts = []
    tmp = BUILD / "parts"
    tmp.mkdir(parents=True, exist_ok=True)
    for j in range(jobs):
        a = first + n * j // jobs
        b = first + n * (j + 1) // jobs
        parts.append((j, a, b, tmp / f"part{j:02d}.mp4"))
    t0 = time.time()
    with Pool(jobs) as pool:
        files = pool.map(worker, parts)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{f.name}'\n" for f in files))
    video = BUILD / "video_only.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    str(video)], check=True)
    print(f"video done in {time.time() - t0:.0f}s -> {video}")


if __name__ == "__main__":
    main()
