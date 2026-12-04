#!/usr/bin/env python3
"""PNG для канала в стиле ролика: аватар, обложки видео, шапка канала.

  python sharingan/art_assets.py      -> renders/sharingan_cover_*.png

Размеры под YouTube:
  avatar.png / avatar_alucard.png   800×800 (показывается кругом)
  cover_shorts.png                  1080×1920 (обложка вертикального ролика)
  cover_16x9.png                    1280×720  (обложка для обычного видео)
  banner.png                        2560×1440 (безопасная зона 1546×423 по центру)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cv2
import numpy as np
import skia
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chars as C  # noqa: E402
import gfx as G  # noqa: E402
from gfx import CYAN, GOLD, RED, WHITE, paint, col, radial, linear, glow, text, chip  # noqa: E402

OUT = HERE.parent / "renders"
T = 0.37  # «момент» анимации для поз/частиц


def canvas(w, h):
    arr = np.zeros((h, w, 4), np.uint8)
    cv = skia.Surface(arr).getCanvas()
    cv.clear(skia.ColorBLACK)
    return arr, cv


def bg(cv, w, h, cx, cy, r, inner, outer, mid=None):
    cols = [col(inner), col(mid), col(outer)] if mid else [col(inner), col(outer)]
    cv.drawRect(skia.Rect(0, 0, w, h), paint(shader=radial(cx, cy, r, cols, [0, 0.45, 1] if mid else None)))


def finish(arr, path, bloom=0.9, vig=0.3, circle=False):
    img = arr[:, :, :3].astype(np.float32) / 255
    h, w = img.shape[:2]
    small = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    hi = small * np.clip((small.max(2, keepdims=True) - 0.55) / 0.45, 0, 1)
    b = cv2.GaussianBlur(hi, (0, 0), 5) * 0.55 + cv2.GaussianBlur(hi, (0, 0), 18) * 0.65
    img = img + cv2.resize(b, (w, h)) * (1 - img * 0.5) * bloom
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w * 0.62)) ** 2 + ((yy - h * 0.48) / (h * 0.62)) ** 2)
    img *= (1 - vig * np.clip(d - 0.35, 0, 1) ** 1.4)[..., None]
    img = np.clip(img, 0, 1.4)
    img = img / (1 + img * 0.18) * 1.18
    lift = np.array([0.012, 0.011, 0.024], np.float32)
    img = img * (1 - lift) + lift
    img = np.clip(np.where(img > 0.8, 0.8 + (1 - np.exp(-(img - 0.8) / 0.155)) * 0.155, img), 0, 1)
    out = (img * 255 + 0.5).astype(np.uint8)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(OUT / path, optimize=True)
    print("->", OUT / path, f"{w}x{h}")


def night(cv, w, h, cx, cy, r):
    bg(cv, w, h, cx, cy, r * 3.6, "#7a0a16", "#020001", mid="#2a0408")
    glow(cv, cx, cy, r * 3.0, "#ff2a2a", 0.35)
    cv.drawCircle(cx, cy, r, paint(shader=radial(cx, cy - r * 0.3, r * 1.2, [col("#ffb0a0"), col("#e0303a"), col("#8a0a14")])))
    for dx, dy, rr in ((-0.3, -0.2, 0.2), (0.25, 0.15, 0.14), (-0.05, 0.4, 0.09)):
        cv.drawCircle(cx + dx * r, cy + dy * r, rr * r, paint("#6a0610", 0.35))


def cover_shorts_itachi():
    import scenes as S
    arr, cv = canvas(1080, 1920)
    night(cv, 1080, 1920, 540, 860, 330)
    G.speed_lines(cv, 540, 980, T, n=90, c="#ffd0d0", a=0.2, r0=600)
    S.crows(cv, T + 3.1, seed=31, n=9, area=(0, 560, 1080, 1100))
    C.itachi_head(cv, 540, 1530, 2.9, T, spin=25, eye_glow=0.9)
    G.embers(cv, T, seed=6, n=50, c="#ff3a2a", area=(0, 700, 1080, 1920))
    # глаз-шаринган справа как «значок»
    C.sharingan_eye(cv, 930, 700, 95, rot=30, glow_k=0.8)
    text(cv, "写輪眼", 150, 700, "jps", 64, "#ffd6d6", 0.9, "c", glow_c="#ff4a4a", glow_r=10)
    text(cv, "ТВОЙ МОЗГ ВИДИТ", 540, 150, "osw", 104, WHITE, 1, "c", tracking=3, ca=3, glow_c="#ffb0b0", glow_r=10,
         grad=("#ffffff", "#ffd6d6"))
    text(cv, "БУДУЩЕЕ", 540, 330, "osw", 210, WHITE, 1, "c", tracking=4, ca=5, glow_c="#ff5a5a", glow_r=18,
         grad=("#ffffff", "#ffb0b0"), extrude=8, ex_col="#5a0a14")
    chip(cv, "КАК ИТАЧИ", 540, 1525, c="#ff6a6a", size=46, fill="#1a0406", fill_a=0.8)
    text(cv, "ШАРИНГАН", 540, 1665, "osw", 150, WHITE, 1, "c", tracking=3, ca=4, glow_c="#ff4a4a", glow_r=16,
         grad=("#ffffff", "#ffc8c8"))
    text(cv, "УЖЕ В ТВОЁМ МОЗГЕ", 540, 1795, "mont", 44, GOLD, 1, "c", outline=4, ocol="#000000")
    finish(arr, "sharingan_cover_shorts.png", bloom=0.6, vig=0.3)


def cover_16x9_itachi():
    import scenes as S
    arr, cv = canvas(1280, 720)
    night(cv, 1280, 720, 960, 300, 230)
    cv.drawRect(skia.Rect(0, 0, 1280, 720), paint(shader=linear(0, 0, 760, 0, [col("#05070f", 0.92), col("#05070f", 0)])))
    S.crows(cv, T + 3.1, seed=41, n=6, area=(560, 60, 1280, 420))
    C.itachi_head(cv, 960, 780, 1.85, T, spin=25, eye_glow=0.9)
    G.embers(cv, T, seed=7, n=30, c="#ff3a2a", area=(600, 200, 1280, 720))
    text(cv, "ТВОЙ МОЗГ ВИДИТ", 60, 150, "osw", 84, WHITE, 1, "l", tracking=2, ca=3, glow_c="#ffb0b0", glow_r=8)
    text(cv, "БУДУЩЕЕ", 60, 290, "osw", 150, WHITE, 1, "l", tracking=3, ca=4, glow_c="#ff5a5a", glow_r=14,
         grad=("#ffffff", "#ffb0b0"), extrude=6, ex_col="#5a0a14")
    chip(cv, "НА 0,1 СЕКУНДЫ ВПЕРЁД", 60, 430, c=GOLD, size=44, align="l", fill="#140c02", fill_a=0.85)
    text(cv, "ШАРИНГАН ИТАЧИ", 60, 560, "mont", 42, "#ff8a8a", 1, "l", outline=4, ocol="#000000")
    text(cv, "КАК ЭТО РАБОТАЕТ НА САМОМ ДЕЛЕ", 60, 625, "mont", 30, "#e8e8f0", 0.9, "l", outline=3, ocol="#000000")
    finish(arr, "sharingan_cover_16x9.png", bloom=0.6, vig=0.25)


def main():
    cover_shorts_itachi()
    cover_16x9_itachi()


if __name__ == "__main__":
    main()
