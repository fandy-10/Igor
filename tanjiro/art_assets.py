#!/usr/bin/env python3
"""PNG для канала в стиле ролика: аватар, обложки видео, шапка канала.

  python tanjiro/art_assets.py      -> renders/tanjiro_cover_*.png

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


def cover_shorts_tanjiro():
    import scenes as S
    arr, cv = canvas(1080, 1920)
    S.forest(cv, T, 860, 330)
    G.speed_lines(cv, 540, 980, T, n=90, c="#cfe8ff", a=0.2, r0=600)
    S.water_swirl(cv, 540, 1250, 520, T + 0.6, a=0.9)
    C.tanjiro_head(cv, 540, 1530, 2.9, T, mouth="flat", rim=S.WATER, rim_a=0.5)
    G.embers(cv, T, seed=6, n=50, c="#8fd8ff", area=(0, 700, 1080, 1920))
    S.heart(cv, 930, 700, 70, 0.05, S.RED)
    text(cv, "全集中", 150, 700, "jps", 64, "#e6f4ff", 0.9, "c", glow_c=S.WATER, glow_r=10)
    text(cv, "ТЫ УПРАВЛЯЕШЬ", 540, 150, "osw", 104, WHITE, 1, "c", tracking=3, ca=3, glow_c="#bfe8ff", glow_r=10,
         grad=("#ffffff", "#d6f0ff"))
    text(cv, "СЕРДЦЕМ", 540, 330, "osw", 210, WHITE, 1, "c", tracking=4, ca=5, glow_c="#ff5a5a", glow_r=18,
         grad=("#ffffff", "#ffb0b0"), extrude=8, ex_col="#5a0a14")
    chip(cv, "КАК ТАНДЖИРО", 540, 1525, c="#ffb36a", size=46, fill="#1a0c04", fill_a=0.8)
    text(cv, "ДЫХАНИЕ", 540, 1665, "osw", 150, WHITE, 1, "c", tracking=3, ca=4, glow_c=S.WATER, glow_r=16,
         grad=("#ffffff", "#c8ecff"))
    text(cv, "ТОРМОЗ ДЛЯ СЕРДЦА", 540, 1795, "mont", 44, GOLD, 1, "c", outline=4, ocol="#000000")
    finish(arr, "tanjiro_cover_shorts.png", bloom=0.6, vig=0.3)


def cover_16x9_tanjiro():
    import scenes as S
    arr, cv = canvas(1280, 720)
    bg(cv, 1280, 720, 960, 300, 900, "#16305a", "#020308", mid="#081428")
    G.moon(cv, 960, 230, 200, c="#f2f6ff", halo="#8fc8ff")
    cv.drawRect(skia.Rect(0, 0, 1280, 720), paint(shader=linear(0, 0, 760, 0, [col("#05070f", 0.92), col("#05070f", 0)])))
    S.water_swirl(cv, 960, 600, 330, T + 0.6, a=0.85)
    C.tanjiro_head(cv, 960, 790, 1.85, T, mouth="flat", rim=S.WATER, rim_a=0.5)
    G.embers(cv, T, seed=7, n=30, c="#8fd8ff", area=(600, 200, 1280, 720))
    text(cv, "ТЫ УПРАВЛЯЕШЬ", 60, 150, "osw", 84, WHITE, 1, "l", tracking=2, ca=3, glow_c="#bfe8ff", glow_r=8)
    text(cv, "СЕРДЦЕМ", 60, 290, "osw", 150, WHITE, 1, "l", tracking=3, ca=4, glow_c="#ff5a5a", glow_r=14,
         grad=("#ffffff", "#ffb0b0"), extrude=6, ex_col="#5a0a14")
    chip(cv, "ОДИН ВЫДОХ — И ПУЛЬС НИЖЕ", 60, 430, c=GOLD, size=40, align="l", fill="#140c02", fill_a=0.85)
    text(cv, "ДЫХАНИЕ ТАНДЖИРО", 60, 560, "mont", 42, "#8fd8ff", 1, "l", outline=4, ocol="#000000")
    text(cv, "КАК ЭТО РАБОТАЕТ НА САМОМ ДЕЛЕ", 60, 625, "mont", 30, "#e8e8f0", 0.9, "l", outline=3, ocol="#000000")
    finish(arr, "tanjiro_cover_16x9.png", bloom=0.6, vig=0.25)


def main():
    cover_shorts_tanjiro()
    cover_16x9_tanjiro()


if __name__ == "__main__":
    main()
