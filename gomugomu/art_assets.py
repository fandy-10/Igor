#!/usr/bin/env python3
"""PNG для канала в стиле ролика: аватар, обложки видео, шапка канала.

  python nightvision/art_assets.py      -> renders/channel/*.png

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


def hud_ring(cv, cx, cy, r, c=CYAN, a=1.0, ticks=72):
    cv.drawCircle(cx, cy, r, paint(c, 0.45 * a, stroke=10, blur=8, blend="screen"))
    cv.drawCircle(cx, cy, r, paint(c, a, stroke=3))
    for i in range(ticks):
        ang = i / ticks * 6.283
        L = 18 if i % 6 == 0 else 8
        cv.drawLine(cx + math.cos(ang) * (r + 8), cy + math.sin(ang) * (r + 8), cx + math.cos(ang) * (r + 8 + L),
                    cy + math.sin(ang) * (r + 8 + L), paint(c, a * (0.9 if i % 6 == 0 else 0.5), stroke=2.5))


# ----------------------------------------------------------------------------- аватар
def avatar():
    """Эмблема канала: «ночной» глаз с HUD-кольцом (подходит к любому ролику)."""
    import scenes as S
    arr, cv = canvas(800, 800)
    bg(cv, 800, 800, 400, 400, 560, "#1c2c56", "#020308", mid="#0a1430")
    G.bokeh(cv, T, seed=3, n=14, colors=("#5ec8ff", "#9b7bff", "#ff6fae"), a=0.2, area=(0, 0, 800, 800))
    hud_ring(cv, 400, 400, 330, CYAN, 0.9)
    S.eye_front(cv, 400, 410, 0.86, 120, T, iris_c="#2a8f9a")
    glow(cv, 400, 410, 210, CYAN, 0.35)
    # красный «вампирский» блик в зрачке
    glow(cv, 400, 410, 70, RED, 0.55)
    cv.drawCircle(400, 410, 22, paint("#ff4a5a", 0.9))
    finish(arr, "avatar.png", bloom=0.8, vig=0.2)


def avatar_alucard():
    arr, cv = canvas(800, 800)
    bg(cv, 800, 800, 400, 330, 620, "#9a0f1c", "#030102", mid="#3a050b")
    G.moon(cv, 400, 250, 250, c="#ffe9d6", halo="#ff6a5a")
    C.alucard_head(cv, 400, 820, 2.7, T, eye_glow=1.0, glint=0.55)
    G.embers(cv, T, seed=5, n=26, c="#ff3a2a", area=(0, 300, 800, 800))
    finish(arr, "avatar_alucard.png", bloom=0.8, vig=0.25)


# ----------------------------------------------------------------------------- обложки
def aura(cv, cx, cy, rx, ry, a=1.0):
    import scenes as S
    S.aura_red(cv, cx, cy, T, rx=rx, ry=ry, a=a)


def cover_shorts():
    import scenes as S
    arr, cv = canvas(1080, 1920)
    bg(cv, 1080, 1920, 540, 820, 1300, "#a0101e", "#020001", mid="#3a050b")
    G.moon(cv, 540, 830, 330, c="#ffe9d6", halo="#ff6a5a")
    G.speed_lines(cv, 540, 980, T, n=90, c="#ffd0d0", a=0.2, r0=600)
    S.bats(cv, T, seed=31, n=9, area=(0, 520, 1080, 1100))
    aura(cv, 540, 1150, 560, 640, 0.45)
    C.alucard_head(cv, 540, 1540, 3.05, T, eye_glow=1.0, glint=0.5)
    G.embers(cv, T, seed=6, n=50, c="#ff3a2a", area=(0, 700, 1080, 1920))
    # шкала чувствительности справа (как термометр в референсе)
    x, y0, y1 = 985, 560, 1180
    r = skia.RRect.MakeRectXY(skia.Rect(x - 16, y0, x + 16, y1), 16, 16)
    cv.drawRRect(r, paint("#0a0d18", 0.85))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 16, y0, x + 16, y1), 16, 16),
                 paint(shader=linear(0, y1, 0, y0, [col("#3a6aff"), col(CYAN), col(GOLD), col("#ffffff")])))
    cv.drawRRect(r, paint("#ffffff", 0.8, stroke=3))
    text(cv, "×1 000 000", x + 10, y0 - 40, "osw", 44, WHITE, 1, "r", glow_c=GOLD, glow_r=10)
    text(cv, "×1", x, y1 + 40, "osw", 36, "#c8d6ff", 1, "c")
    # тексты
    text(cv, "ТЫ ВИДИШЬ", 540, 150, "osw", 120, WHITE, 1, "c", tracking=3, ca=3, glow_c="#ffb0b0", glow_r=10,
         grad=("#ffffff", "#ffd6d6"))
    text(cv, "В ТЕМНОТЕ", 540, 330, "osw", 210, WHITE, 1, "c", tracking=4, ca=5, glow_c=GOLD, glow_r=18,
         grad=("#ffffff", "#ffd36a"), extrude=8, ex_col="#5a2a04")
    chip(cv, "КАК АЛУКАРД", 540, 1525, c="#ff6a6a", size=46, fill="#1a0406", fill_a=0.8)
    text(cv, "НОЧНОЕ ЗРЕНИЕ", 540, 1665, "osw", 150, WHITE, 1, "c", tracking=3, ca=4, glow_c=CYAN, glow_r=16,
         grad=("#ffffff", "#bfe4ff"))
    text(cv, "УЖЕ В ТВОИХ ГЛАЗАХ", 540, 1795, "mont", 44, GOLD, 1, "c", outline=4, ocol="#000000")
    finish(arr, "cover_shorts.png", bloom=0.6, vig=0.3)


def cover_16x9():
    import scenes as S
    arr, cv = canvas(1280, 720)
    bg(cv, 1280, 720, 900, 300, 900, "#a0101e", "#020001", mid="#3a050b")
    cv.drawRect(skia.Rect(0, 0, 1280, 720), paint(shader=linear(0, 0, 760, 0, [col("#05070f", 0.95), col("#05070f", 0)])))
    G.moon(cv, 960, 230, 210, c="#ffe9d6", halo="#ff6a5a")
    G.speed_lines(cv, 930, 380, T, n=70, c="#ffd0d0", a=0.18, r0=380)
    S.bats(cv, T, seed=41, n=6, area=(500, 60, 1280, 420))
    C.alucard_head(cv, 960, 765, 1.85, T, eye_glow=1.0, glint=0.5)
    G.embers(cv, T, seed=7, n=30, c="#ff3a2a", area=(600, 200, 1280, 720))
    text(cv, "ТЫ ВИДИШЬ", 60, 150, "osw", 96, WHITE, 1, "l", tracking=2, ca=3, glow_c="#ffb0b0", glow_r=8)
    text(cv, "В ТЕМНОТЕ", 60, 290, "osw", 150, WHITE, 1, "l", tracking=3, ca=4, glow_c=GOLD, glow_r=14,
         grad=("#ffffff", "#ffd36a"), extrude=6, ex_col="#5a2a04")
    chip(cv, "×1 000 000", 60, 430, c=GOLD, size=56, align="l", fill="#140c02", fill_a=0.85)
    text(cv, "НОЧНОЕ ЗРЕНИЕ АЛУКАРДА", 60, 560, "mont", 42, CYAN, 1, "l", outline=4, ocol="#000000")
    text(cv, "КАК ЭТО РАБОТАЕТ НА САМОМ ДЕЛЕ", 60, 625, "mont", 30, "#e8e8f0", 0.9, "l", outline=3, ocol="#000000")
    finish(arr, "cover_16x9.png", bloom=0.6, vig=0.25)


# ----------------------------------------------------------------------------- шапка
def banner():
    """2560×1440. Текст — в центре ~900×250 (безопасная зона YouTube 1546×423 с запасом), персонажи — в полосе 2560×423."""
    import scenes as S
    w, h = 2560, 1440
    arr, cv = canvas(w, h)
    cv.drawRect(skia.Rect(0, 0, w, h), paint(shader=linear(0, 0, w, 0, [col("#0a1636"), col("#060814"), col("#2a0408"),
                                                                       col("#7a0a16")], [0, 0.42, 0.62, 1])))
    cv.drawRect(skia.Rect(0, 0, w, h), paint(shader=radial(w / 2, h / 2, 1500, [col("#000000", 0), col("#000000", 0.75)])))
    G.bokeh(cv, T, seed=9, n=40, colors=("#5ec8ff", "#9b7bff", "#ff6fae"), rmin=20, rmax=90, a=0.2,
            area=(0, 300, 1300, 1140))
    G.embers(cv, T, seed=12, n=60, c="#ff3a2a", area=(1500, 300, w, 1140))
    # слева: «научный» глаз в HUD-кольце (видно на ПК и ТВ)
    hud_ring(cv, 470, 720, 165, CYAN, 0.9)
    S.eye_front(cv, 470, 724, 0.43, 110, T, iris_c="#2a8f9a")
    glow(cv, 470, 724, 140, CYAN, 0.3)
    # справа: Алукард с луной (лицо целиком в полосе 2560×423, которую видно на ПК)
    G.moon(cv, 2090, 640, 190, c="#ffe9d6", halo="#ff6a5a")
    aura(cv, 2090, 800, 330, 330, 0.4)
    C.alucard_head(cv, 2090, 975, 1.3, T, eye_glow=1.0, glint=0.5)
    # центр: компактный блок ~900×250, влезает в безопасную зону 1546×423 даже при приближении
    text(cv, "КАК ЭТО РАБОТАЕТ", w / 2, 618, "osw", 42, "#dfe8f5", 1, "c", tracking=8, ca=1.5)
    text(cv, "СИЛЫ ИЗ АНИМЕ", w / 2, 712, "osw", 118, WHITE, 1, "c", tracking=4, ca=4, glow_c="#ff8a8a", glow_r=14,
         grad=("#ffffff", "#ffd0d0"), extrude=6, ex_col="#3a0a10")
    x = w / 2 - 250
    for label, c in (("НАУКА", CYAN), ("АНИМЕ", RED), ("60 СЕКУНД", GOLD)):
        chip(cv, label, x, 812, c=c, size=30, fill_a=0.75)
        x += 250
    finish(arr, "banner.png", bloom=0.8, vig=0.15)


def cover_shorts_luffy():
    import scenes as S
    arr, cv = canvas(1080, 1920)
    S.sunset(cv, T, sun_y=820, sun_r=330)
    G.speed_lines(cv, 540, 980, T, n=90, c="#fff1d6", a=0.2, r0=600)
    S.steam(cv, T, 540, 1150, rx=460, ry=600, a=0.8, c="#ffc8dc")
    C.luffy_head(cv, 540, 1520, 2.9, T, laugh=0.35)
    # шкала растяжения справа
    x, y0, y1 = 985, 560, 1180
    r = skia.RRect.MakeRectXY(skia.Rect(x - 16, y0, x + 16, y1), 16, 16)
    cv.drawRRect(r, paint("#0a0d18", 0.85))
    cv.drawRRect(r, paint(shader=linear(0, y1, 0, y0, [col("#3a6aff"), col(CYAN), col(GOLD), col("#ffffff")])))
    cv.drawRRect(r, paint("#ffffff", 0.8, stroke=3))
    text(cv, "90%", x, y0 - 40, "osw", 48, WHITE, 1, "c", glow_c=GOLD, glow_r=10)
    text(cv, "ТВОЁ ТЕЛО", 540, 150, "osw", 120, WHITE, 1, "c", tracking=3, ca=3, glow_c="#ffd27a", glow_r=10,
         grad=("#ffffff", "#ffe0b0"))
    text(cv, "ИЗ РЕЗИНЫ", 540, 330, "osw", 210, WHITE, 1, "c", tracking=4, ca=5, glow_c=GOLD, glow_r=18,
         grad=("#ffffff", "#ffd36a"), extrude=8, ex_col="#5a2a04")
    chip(cv, "КАК ЛУФФИ", 540, 1525, c="#ff6a6a", size=46, fill="#1a0406", fill_a=0.8)
    text(cv, "ГОМУ-ГОМУ", 540, 1665, "osw", 150, WHITE, 1, "c", tracking=3, ca=4, glow_c="#ffb36a", glow_r=16,
         grad=("#ffffff", "#ffe0b0"))
    text(cv, "УЖЕ В ТВОИХ НОГАХ", 540, 1795, "mont", 44, GOLD, 1, "c", outline=4, ocol="#000000")
    finish(arr, "gomugomu_cover_shorts.png", bloom=0.6, vig=0.3)


def cover_16x9_luffy():
    import scenes as S
    arr, cv = canvas(1280, 720)
    S.sunset(cv, T, sun_y=300, sun_r=230, cx=960, width=1280)
    cv.drawRect(skia.Rect(0, 0, 1280, 720), paint(shader=linear(0, 0, 760, 0, [col("#05070f", 0.92), col("#05070f", 0)])))
    S.steam(cv, T, 960, 520, rx=300, ry=300, a=0.7, c="#ffc8dc")
    C.luffy_head(cv, 960, 790, 1.85, T, laugh=0.35)
    text(cv, "ТВОЁ ТЕЛО", 60, 150, "osw", 96, WHITE, 1, "l", tracking=2, ca=3, glow_c="#ffd27a", glow_r=8)
    text(cv, "ИЗ РЕЗИНЫ", 60, 290, "osw", 150, WHITE, 1, "l", tracking=3, ca=4, glow_c=GOLD, glow_r=14,
         grad=("#ffffff", "#ffd36a"), extrude=6, ex_col="#5a2a04")
    chip(cv, "90% ЭНЕРГИИ ОБРАТНО", 60, 430, c=GOLD, size=44, align="l", fill="#140c02", fill_a=0.85)
    text(cv, "ГОМУ-ГОМУ ЛУФФИ", 60, 560, "mont", 42, CYAN, 1, "l", outline=4, ocol="#000000")
    text(cv, "КАК ЭТО РАБОТАЕТ НА САМОМ ДЕЛЕ", 60, 625, "mont", 30, "#e8e8f0", 0.9, "l", outline=3, ocol="#000000")
    finish(arr, "gomugomu_cover_16x9.png", bloom=0.6, vig=0.25)


def main():
    cover_shorts_luffy()
    cover_16x9_luffy()


if __name__ == "__main__":
    main()
