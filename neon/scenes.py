"""Библиотека сцен. Каждая сцена: fn(L, c) -> dict(камера и эффекты).

c — контекст кадра (render.Ctx): c.t локальное время плана, c.dur длительность, c.u = t/dur,
c.T глобальное время, c.theme, c.heat (0..1, нарастание тревоги), c.p параметры плана,
c.tl тайминги слов (c.tl.at("фраза")), c.since("фраза") = c.T - начало фразы.
Возвращаемый словарь: zoom, cx, cy, rot, dx, dy, blur, desat, glitch, flash, warp.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

import art
from gfx import (ADraw, GREY, H, W, WHITE, Layers, Theme, catmull, ease_io, ease_out, ease_out_back, flicker, font,
                 hash01, lerp, noise1, pulse, ramp, text_size)


# =========================================================================== #
# Фоны
# =========================================================================== #
@lru_cache(maxsize=24)
def _void(theme: Theme, heat_q: int, room: bool) -> tuple:
    heat = heat_q / 10
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # нижнее свечение акцента: радиальный градиент от нижнего края
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 1.05) / (H * 0.42)) ** 2)
    g = np.clip(1 - r, 0, 1) ** 1.6 * (0.18 + 0.55 * heat)
    neon = np.array(theme.neon, np.float32)
    deep = np.array(theme.deep, np.float32)
    base = deep[None, None, :] * 0.35 * (1 - yy[..., None] / H) * 0.6
    base = base + neon[None, None, :] * g[..., None] * 0.55
    rng = np.random.default_rng(3)
    if room:
        # стена: штукатурка с пятнами и трещинами, обои в тонкую полоску
        n = cv2.resize(rng.random((H // 16, W // 16)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        n2 = cv2.resize(rng.random((H // 3, W // 3)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        wall = 16 + 10 * n + 6 * n2
        stripes = (np.sin(xx / 9.0) > 0.6).astype(np.float32) * 3
        wall = (wall + stripes) * (yy < 1330)
        base = base + wall[..., None] * np.array([0.9, 0.85, 1.1], np.float32)[None, None, :]
    else:
        n = cv2.resize(rng.random((H // 24, W // 24)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        base = base + (6 * n)[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    gl = Image.new("RGB", (W, H), (0, 0, 0))
    d = ADraw(img, "RGBA")
    gd = ADraw(gl, "RGBA")
    horizon = 1330 if room else 1250
    # перспективная сетка пола
    vx = W / 2
    for i in range(-14, 15):
        x_far = vx + i * 40
        x_near = vx + i * 260
        gd.line((x_far, horizon, x_near, H), fill=theme.neon + (int(30 + 60 * heat),), width=2)
        d.line((x_far, horizon, x_near, H), fill=(255, 255, 255, 10), width=1)
    for k in range(1, 14):
        y = horizon + (H - horizon) * (k / 13) ** 1.8
        gd.line((0, y, W, y), fill=theme.neon + (int(25 + 50 * heat),), width=2)
    if room:
        d.rectangle((0, horizon - 14, W, horizon), fill=(26, 22, 30, 255))   # плинтус
        d.line((0, horizon - 14, W, horizon - 14), fill=(255, 255, 255, 60), width=2)
        # трещины
        for _ in range(5):
            x, y = rng.uniform(0, W), rng.uniform(300, 1200)
            pts = [(x, y)]
            for _k in range(6):
                pts.append((pts[-1][0] + rng.uniform(-30, 30), pts[-1][1] + rng.uniform(5, 30)))
            d.line(pts, fill=(0, 0, 0, 120), width=2)
    return img, gl


def background(L: Layers, c, room=False):
    img, gl = _void(c.theme, int(round(c.heat * 10)), room)
    L.base.paste(img)
    L.glow.paste(gl)


def dust(L: Layers, c, n=40, region=(0, 300, W, 1600), seed=1, k=1.0, cone=None):
    """Пылинки медленно плывут вверх; cone=(x0,y0,x1,y1,spread) — только в луче света."""
    x0, y0, x1, y1 = region
    for i in range(n):
        hx, hy = hash01(i, seed), hash01(i, seed + 1)
        sp = 8 + 20 * hash01(i, seed + 2)
        x = x0 + (x1 - x0) * hx + math.sin(c.T * 0.4 + i) * 12
        y = y1 - ((y1 - y0) * hy + c.T * sp) % (y1 - y0)
        r = 1.5 + 2.5 * hash01(i, seed + 3)
        a = int(60 + 120 * flicker(c.T, i, 3, 0.4) * k)
        L.d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 225, 255, a))


def bokeh(L: Layers, c, n=14, seed=5, k=1.0):
    """Расфокусированные круги акцента на переднем плане."""
    for i in range(n):
        x = (hash01(i, seed) * W + c.T * (6 + 10 * hash01(i, seed + 1))) % (W + 200) - 100
        y = 300 + hash01(i, seed + 2) * 1300 + math.sin(c.T * 0.3 + i) * 30
        if abs(x - W / 2) < 260 and 600 < y < 1300:   # не на лице в центре кадра
            x += 520 if x > W / 2 else -520
        r = 18 + 40 * hash01(i, seed + 3)
        a = int((25 + 40 * hash01(i, seed + 4)) * k * flicker(c.T, i, 2, 0.6))
        L.g.ellipse((x - r, y - r * 1.25, x + r, y + r * 1.25), fill=c.theme.neon + (a,))


def light_cone(L: Layers, top, bottom_l, bottom_r, a=22, col=(200, 210, 255)):
    pts = [top[0], top[1], bottom_r, bottom_l]
    for k in range(4):
        sh = k * 18
        L.d.polygon([(pts[0][0] - sh, pts[0][1]), (pts[1][0] + sh, pts[1][1]), (pts[2][0] + sh * 2, pts[2][1]),
                     (pts[3][0] - sh * 2, pts[3][1])], fill=col + (int(a / (k + 1)),))


def cam(c, z0=1.0, z1=1.06, cx=W / 2, cy=H / 2, breath=0.006, hand=0.0, **kw):
    """Наезд z0->z1 по плану + «дыхание» камеры + ручная тряска."""
    z = lerp(z0, z1, ease_io(c.u)) * (1 + breath * math.sin(c.T * 2 * math.pi / 3.0))
    dx = noise1(c.T, 11, 0.8) * hand * 40
    dy = noise1(c.T, 12, 0.8) * hand * 40
    rot = noise1(c.T, 13, 0.5) * hand * 1.2
    d = dict(zoom=z, cx=cx, cy=cy, dx=dx, dy=dy, rot=rot)
    d.update(kw)
    return d


# =========================================================================== #
# Предметы
# =========================================================================== #
def wall_clock(L: Layers, c, cx, cy, r, hours=3.78, spin=0.0, gray=False, tick_t=None):
    th = c.theme
    neon = (200, 200, 200) if gray else th.neon
    L.circle((cx, cy), r, fill=(18, 16, 22), outline=WHITE, width=4, glow=neon, gw=12)
    L.circle((cx, cy), r * 0.9, outline=(255, 255, 255, 60), width=2)
    for i in range(60):
        a = i / 60 * 2 * math.pi
        l0 = r * (0.78 if i % 5 == 0 else 0.84)
        L.d.line((cx + math.cos(a) * l0, cy + math.sin(a) * l0, cx + math.cos(a) * r * 0.88, cy + math.sin(a) * r * 0.88),
                 fill=(255, 255, 255, 220 if i % 5 == 0 else 90), width=4 if i % 5 == 0 else 2)
    hrs = hours + spin
    sec = (c.T if tick_t is None else tick_t) % 60
    if tick_t is None:
        sec = math.floor(sec)
    for ang, ln, wd, col in ((hrs / 12 * 2 * math.pi, 0.5, 9, WHITE), ((hrs % 1) * 2 * math.pi, 0.72, 6, WHITE),
                             (sec / 60 * 2 * math.pi, 0.8, 3, neon)):
        a = ang - math.pi / 2
        L.line([(cx - math.cos(a) * r * 0.12, cy - math.sin(a) * r * 0.12),
                (cx + math.cos(a) * r * ln, cy + math.sin(a) * r * ln)], col, wd,
               glow=neon if col != WHITE else None, gw=wd * 3)
    L.circle((cx, cy), 8, fill=neon, outline=None, width=0)


def window(L: Layers, c, x0, y0, x1, y1, moon=1.0, swell=0.0):
    th = c.theme
    L.d.rectangle((x0, y0, x1, y1), fill=(8, 10, 22, 255))
    # небо, луна, облака
    mx, my = x0 + (x1 - x0) * 0.62, y0 + (y1 - y0) * 0.32
    mr = 46 * (1 + swell)
    for k in range(6, 0, -1):
        L.g.ellipse((mx - mr - k * 14, my - mr - k * 14, mx + mr + k * 14, my + mr + k * 14),
                    fill=(190, 200, 255, int(18 * moon / (1 + 3 * swell))))
    L.d.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(225, 228, 240, int(255 * moon)))
    L.d.ellipse((mx - mr * 0.5, my - mr * 0.3, mx - mr * 0.15, my + mr * 0.05), fill=(190, 192, 210, int(200 * moon)))
    L.d.ellipse((mx + mr * 0.1, my + mr * 0.25, mx + mr * 0.4, my + mr * 0.5), fill=(195, 196, 214, int(200 * moon)))
    # жалюзи
    for y in range(int(y0), int(y1), 26):
        L.d.rectangle((x0, y, x1, y + 9), fill=(30, 28, 40, 235))
    L.d.line((x0 + (x1 - x0) / 2, y0, x0 + (x1 - x0) / 2, y1), fill=(30, 28, 40, 255), width=10)
    L.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], None, WHITE, 4, glow=th.neon, gw=12)
    # шторы
    for side in (-1, 1):
        xx = x0 - 20 if side < 0 else x1 + 20
        pts = [(xx, y0 - 40), (xx - side * 70, y0 - 40), (xx - side * 60, y1 + 80), (xx + side * 10, y1 + 90)]
        L.d.polygon(pts, fill=(40, 30, 52, 255))
        for k in range(4):
            L.d.line([(xx - side * (12 + k * 14), y0 - 30), (xx - side * (10 + k * 13), y1 + 80)],
                     fill=(20, 14, 26, 200), width=4)
        L.poly(pts, None, WHITE, 3, glow=th.neon, gw=8, ga=150)


def nightstand(L: Layers, c, x0, y0, x1, y1, lamp=0.2, bottle=True):
    th = c.theme
    L.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (44, 30, 26), WHITE, 3, glow=th.neon, gw=8)
    L.d.line((x0 + 8, (y0 + y1) / 2, x1 - 8, (y0 + y1) / 2), fill=(20, 12, 10, 255), width=4)
    L.d.ellipse(((x0 + x1) / 2 - 8, (y0 + y1) / 2 + 30, (x0 + x1) / 2 + 8, (y0 + y1) / 2 + 46), fill=(160, 150, 140, 255))
    for k in range(5):
        L.d.line((x0 + 6, y0 + 20 + k * 30, x1 - 6, y0 + 24 + k * 30), fill=(30, 20, 18, 120), width=2)
    # лампа
    lx = x0 + (x1 - x0) * 0.35
    L.line([(lx, y0), (lx, y0 - 120)], (90, 90, 100), 6)
    shade_pts = [(lx - 50, y0 - 120), (lx + 50, y0 - 120), (lx + 30, y0 - 190), (lx - 30, y0 - 190)]
    L.poly(shade_pts, (int(60 + 120 * lamp), int(50 + 80 * lamp), int(70 + 140 * lamp)), WHITE, 3, glow=th.neon, gw=10)
    if lamp > 0.05:
        L.g.ellipse((lx - 120, y0 - 230, lx + 120, y0 - 60), fill=th.neon + (int(80 * lamp),))
    if bottle:
        bx = x0 + (x1 - x0) * 0.75
        L.poly([(bx - 18, y0), (bx + 18, y0), (bx + 18, y0 - 60), (bx - 18, y0 - 60)], (120, 70, 40), WHITE, 3,
               glow=th.neon, gw=8)
        L.d.rectangle((bx - 20, y0 - 78, bx + 20, y0 - 60), fill=(230, 230, 235, 255))
        L.d.rectangle((bx - 16, y0 - 46, bx + 16, y0 - 22), fill=(230, 225, 215, 230))


def shadow_figure(L: Layers, c, x, y, h, a=0.6, seed=0):
    """Тёмный силуэт-свидетель на заднем плане, с едва заметными глазами."""
    f = flicker(c.T, seed, 4, 0.5)
    w = h * 0.28
    sway = math.sin(c.T * 0.7 + seed) * 6
    pts = catmull([(x + sway, y - h), (x + w * 0.35 + sway, y - h * 0.92), (x + w * 0.3, y - h * 0.78),
                   (x + w * 0.6, y - h * 0.7), (x + w * 0.55, y), (x - w * 0.55, y), (x - w * 0.6, y - h * 0.7),
                   (x - w * 0.3, y - h * 0.78), (x - w * 0.35 + sway, y - h * 0.92)], 8)
    L.d.polygon(pts, fill=(4, 2, 8, int(230 * a)))
    L.g.line(pts + [pts[0]], fill=c.theme.neon + (int(70 * a * f),), width=6)
    ey = y - h * 0.86
    for sx in (-1, 1):
        L.d.ellipse((x + sway + sx * w * 0.12 - 4, ey - 3, x + sway + sx * w * 0.12 + 4, ey + 3),
                    fill=(230, 220, 255, int(200 * a * f)))
        L.g.ellipse((x + sway + sx * w * 0.12 - 10, ey - 8, x + sway + sx * w * 0.12 + 10, ey + 8),
                    fill=c.theme.neon + (int(220 * a * f),))


def person_icon(L: Layers, c, x, y, s=1.0, fill=(22, 18, 28), glow=True, label=None, core=0.0, col=WHITE):
    th = c.theme
    L.circle((x, y - 70 * s), 38 * s, fill=fill, outline=col, width=4, glow=th.neon if glow else None, gw=12)
    body = catmull([(x - 80 * s, y + 70 * s), (x - 70 * s, y - 2 * s), (x, y - 22 * s), (x + 70 * s, y - 2 * s),
                    (x + 80 * s, y + 70 * s)], 6, closed=False)
    L.d.polygon(body, fill=fill + (255,))
    L.line(body + [body[0]], col, 4, glow=th.neon if glow else None, gw=12)
    if core > 0:
        L.circle((x, y + 25 * s), 16 * s * (0.8 + 0.2 * core), fill=th.neon, outline=WHITE, width=2,
                 glow=th.neon, gw=40)
    if label:
        L.text((x, y + 110 * s), label, font("mono", int(30 * s)), col, anchor="mm")


def heart_shape(cx, cy, s, rot=-18):
    pts = []
    a = math.radians(rot)
    for i in range(60):
        t = i / 60 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        x *= s
        y *= s
        pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    return pts


def draw_heart(L: Layers, c, cx, cy, s, beat, alpha=1.0, gray=False):
    th = c.theme
    k = 1 + 0.12 * beat
    pts = heart_shape(cx, cy, s * k)
    L.d.polygon(pts, fill=th.neon + (int(90 * alpha),) if not gray else (200, 200, 200, int(80 * alpha)))
    L.line(pts + [pts[0]], WHITE, 4, alpha=255 * alpha, glow=th.neon if not gray else (180, 180, 180),
           gw=16, ga=255 * alpha)
    # аорта и сосуды
    for dx, h_ in ((-4, 7), (3, 8.5)):
        L.line([(cx + dx * s, cy - 10 * s), (cx + dx * s, cy - h_ * 2.2 * s), (cx + (dx + 7) * s, cy - h_ * 2.6 * s)],
               WHITE, 3, alpha=200 * alpha, glow=th.neon if not gray else None, gw=10, ga=200 * alpha)
    L.g.ellipse((cx - 22 * s * k, cy - 18 * s * k, cx + 22 * s * k, cy + 22 * s * k),
                fill=th.neon + (int(90 * beat * alpha),))


def beat_env(T, bpm):
    period = 60.0 / bpm
    ph = (T % period) / period
    return max(math.exp(-ph * 9), 0.6 * math.exp(-max(0, ph - 0.18) * 12) if ph > 0.18 else 0)


def lungs(L: Layers, c, cx, cy, s, breath, alpha=1.0):
    th = c.theme
    for sx in (-1, 1):
        k = 1 + 0.05 * breath
        pts = catmull([(cx + sx * 30 * s, cy - 120 * s), (cx + sx * 110 * s * k, cy - 80 * s),
                       (cx + sx * 150 * s * k, cy + 60 * s), (cx + sx * 130 * s * k, cy + 160 * s * k),
                       (cx + sx * 60 * s, cy + 150 * s * k), (cx + sx * 40 * s, cy)], 8)
        L.d.polygon(pts, fill=th.neon + (int(35 * alpha),))
        L.line(pts + [pts[0]], WHITE, 3, alpha=170 * alpha, glow=th.neon, gw=10, ga=170 * alpha)
        # бронхи
        L.line([(cx, cy - 160 * s), (cx, cy - 90 * s), (cx + sx * 60 * s, cy - 30 * s), (cx + sx * 90 * s, cy + 60 * s)],
               WHITE, 3, alpha=140 * alpha, glow=th.neon, gw=8, ga=140 * alpha)
        L.line([(cx + sx * 60 * s, cy - 30 * s), (cx + sx * 115 * s, cy - 10 * s)], WHITE, 2, alpha=120 * alpha,
               glow=th.neon, gw=6, ga=120 * alpha)


def veins(L: Layers, c, cx, cy, s, alpha=1.0, seed=2, n=10):
    r = np.random.default_rng(seed)
    for i in range(n):
        a = r.uniform(0, 2 * math.pi)
        x, y = cx, cy
        pts = [(x, y)]
        for _ in range(7):
            a += r.uniform(-0.5, 0.5)
            x += math.cos(a) * 34 * s
            y += math.sin(a) * 34 * s
            pts.append((x, y))
        L.g.line(pts, fill=c.theme.neon + (int(110 * alpha),), width=3)
        L.d.line(pts, fill=(255, 200, 255, int(50 * alpha)), width=1)


def capsule(L: Layers, c, cx, cy, ln, r, ang, col=(170, 150, 220), crack=0.0):
    a = math.radians(ang)
    dx, dy = math.cos(a) * ln / 2, math.sin(a) * ln / 2
    p0, p1 = (cx - dx, cy - dy), (cx + dx, cy + dy)
    L.d.line([p0, p1], fill=WHITE + (255,), width=int(r * 2 + 8))
    L.d.line([p0, (cx, cy)], fill=col + (255,), width=int(r * 2))
    L.d.line([(cx, cy), p1], fill=(225, 225, 235, 255), width=int(r * 2))
    for p, colr in ((p0, col), (p1, (225, 225, 235))):
        L.d.ellipse((p[0] - r - 4, p[1] - r - 4, p[0] + r + 4, p[1] + r + 4), fill=WHITE + (255,))
        L.d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=colr + (255,))
    L.d.line([(p0[0] + 4, p0[1] - r * 0.5), (p1[0] - 4, p1[1] - r * 0.5)], fill=(255, 255, 255, 120), width=int(r * 0.3))
    L.g.line([p0, p1], fill=c.theme.neon + (200,), width=int(r * 2 + 30))
    if crack > 0:
        pts = [(cx - 10, cy - r), (cx + 6, cy - r * 0.3), (cx - 8, cy + r * 0.2), (cx + 4, cy + r)]
        L.d.line(pts, fill=(10, 8, 12, 255), width=5)


# =========================================================================== #
# Сцены
# =========================================================================== #
def eyes_on_face(L, c, sx, sy, scale, mood_open=1.0, wide=0.5, pupil=0.38, veins_k=0.8, look_amp=1.0,
                 blink_at=(), stare=False):
    spr = art.face_sprite(c.theme, "gaunt" if stare else "tired", True)
    op = mood_open
    for bt in blink_at:
        d = c.t - bt
        if 0 <= d < 0.18:
            op = min(op, abs(d - 0.09) / 0.09)
    sac = (noise1(math.floor(c.T * 3) / 3, 21, 1) * 0.5 * look_amp, noise1(math.floor(c.T * 3) / 3, 22, 1) * 0.3 * look_amp)
    for key, side in (("eyeL", -1), ("eyeR", 1)):
        ex, ey = spr.anchor(key, sx, sy, scale)
        art.draw_eye(L, c.theme, ex, ey, scale, c.T, pupil=pupil, open_=op, wide=wide, look=sac, veins=veins_k,
                     side=side, wet=0.6 if stare else 1.0)
    return spr


def s_hook(L: Layers, c):
    """Сверхкрупно лицо в темноте, глаза распахнуты. Полосы лунного света от жалюзи."""
    background(L, c)
    sx, sy = W / 2, 960 + (art.FACE_H - 1200) / 2
    spr = art.face_sprite(c.theme, "tired", True)
    spr.paste_into(L, sx, sy, 1.0)
    eyes_on_face(L, c, sx, sy, 1.0, wide=0.7, pupil=0.36, blink_at=c.p.get("blinks", (1.4,)))
    art.draw_sweat(L, [(380, 640), (560, 620), (470, 600), (640, 700), (300, 760)], 1.0, c.T, 0.8)
    # полосы света от жалюзи
    for k in range(3):
        y = 760 + k * 120 + math.sin(c.T * 0.3) * 10
        L.d.polygon([(0, y), (W, y - 180), (W, y - 140), (0, y + 40)], fill=(200, 210, 255, 16))
    dust(L, c, 30, (0, 300, W, 1600), seed=2, k=0.7)
    bokeh(L, c, 10, k=0.8)
    ex, ey = spr.anchor("eyeL", sx, sy)
    return cam(c, 1.02, 1.10, cx=W / 2, cy=ey + 60)


def s_bedroom(L: Layers, c):
    """Общий план спальни: окно с луной, часы, тумбочка с таблетками, человек в кровати."""
    background(L, c, room=True)
    p = c.p
    awake_t = c.since(p["awake"]) if p.get("awake") else (999 if p.get("eyes_open") else -1)
    awake = awake_t >= 0
    hallu = p.get("hallu", 0.0)
    window(L, c, 110, 470, 430, 900, moon=1 - 0.4 * hallu, swell=0.25 * hallu * (1 + math.sin(c.T * 2)))
    light_cone(L, [(110, 470), (430, 470)], (300, 1380), (900, 1380), a=26 if not hallu else 40)
    spin = 0.0
    if awake:
        spin = (awake_t ** 1.6) * 0.9 if not p.get("spin_off") else 0
    wall_clock(L, c, 830, 640, 92, hours=p.get("hours", 1.2), spin=spin)
    if hallu > 0:
        shadow_figure(L, c, 1000, 1330, 640, a=0.75 * hallu, seed=1)
        shadow_figure(L, c, 560, 1330, 560, a=0.45 * hallu * flicker(c.T, 9, 3, 0.2), seed=2)
        # «сны наяву»: глаза на стене, плывущие циферблаты
        for i in range(5):
            x = 150 + i * 190 + math.sin(c.T * 0.8 + i) * 30
            y = 380 + (i % 2) * 110 + math.cos(c.T * 0.6 + i) * 20
            a = 0.5 * hallu * (0.5 + 0.5 * math.sin(c.T * 1.7 + i * 2))
            L.d.ellipse((x - 34, y - 14, x + 34, y + 14), fill=(230, 220, 240, int(160 * a)))
            L.d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(10, 0, 20, int(230 * a)))
            L.g.ellipse((x - 44, y - 22, x + 44, y + 22), outline=c.theme.neon + (int(200 * a),), width=6)
    nightstand(L, c, 24, 1150, 190, 1380, lamp=0.15 + 0.5 * hallu)
    bed = art.bed_sprite(c.theme, gaunt=bool(p.get("gaunt")))
    bx, by = 610, 1390
    bed.paste_into(L, bx, by, 0.9, anchor="b")
    ex, ey = bed.anchor("eye", bx, by, 0.9, mode="b")
    art.draw_side_eye(L, ex, ey, 0.9, open_=1.0 if awake else 0.0, theme=c.theme)
    dust(L, c, 50, (200, 500, 900, 1380), seed=4)
    bokeh(L, c, 8, k=0.6)
    if p.get("crane"):
        cy = lerp(820, 1080, ease_io(c.u))
        return cam(c, 1.16, 1.05, cx=W / 2, cy=cy, warp=0.6 * hallu)
    return cam(c, 1.0, 1.08, cx=600, cy=1150, warp=0.6 * hallu, hand=0.2 * hallu)


def s_pills(L: Layers, c):
    """Деталь: тумбочка, баночка снотворного, рассыпанные капсулы. Rack focus."""
    background(L, c)
    th = c.theme
    # столешница с текстурой дерева
    L.poly([(0, 1180), (W, 1180), (W, 1600), (0, 1600)], (46, 32, 28), WHITE, 3, glow=th.neon, gw=10)
    r = np.random.default_rng(6)
    for k in range(18):
        y = 1200 + k * 22 + r.uniform(-4, 4)
        L.d.line([(0, y), (W * 0.3, y + r.uniform(-6, 6)), (W, y + r.uniform(-8, 8))], fill=(24, 14, 12, 140), width=2)
    # баночка
    cx, base_y = 540, 1190
    bw, bh = 300, 470
    L.d.rounded_rectangle((cx - bw / 2, base_y - bh, cx + bw / 2, base_y), 30, fill=(110, 58, 26, 235))
    L.d.rounded_rectangle((cx - bw / 2 + 20, base_y - bh + 30, cx - bw / 2 + 60, base_y - 30), 20,
                          fill=(255, 220, 190, 60))
    L.d.rounded_rectangle((cx - bw / 2 - 12, base_y - bh - 110, cx + bw / 2 + 12, base_y - bh + 10), 16,
                          fill=(232, 232, 238, 255))
    for k in range(14):
        x = cx - bw / 2 + 4 + k * 23
        L.d.line((x, base_y - bh - 100, x, base_y - bh), fill=(170, 170, 180, 255), width=4)
    L.poly([(cx - bw / 2, base_y - bh), (cx + bw / 2, base_y - bh), (cx + bw / 2, base_y), (cx - bw / 2, base_y)],
           None, WHITE, 4, glow=th.neon, gw=14)
    # этикетка
    L.d.rectangle((cx - bw / 2 + 14, base_y - bh + 120, cx + bw / 2 - 14, base_y - 90), fill=(236, 230, 220, 255))
    L.d.text((cx, base_y - bh + 175), "СНОТВОРНОЕ", font=font("cap", 44), fill=(30, 20, 30, 255), anchor="mm")
    L.d.line((cx - 110, base_y - bh + 210, cx + 110, base_y - bh + 210), fill=th.neon + (255,), width=5)
    L.d.text((cx, base_y - bh + 255), "по 1 таб. на ночь", font=font("mono", 22), fill=(60, 50, 60, 255), anchor="mm")
    L.d.text((cx, base_y - bh + 295), "№ 30", font=font("mono", 26), fill=(60, 50, 60, 255), anchor="mm")
    for k in range(4):
        L.d.line((cx - 110, base_y - bh + 330 + k * 16, cx + 60 - k * 20, base_y - bh + 330 + k * 16),
                 fill=(120, 110, 120, 255), width=3)
    # рассыпанные капсулы
    for i, (x, y, a) in enumerate(((240, 1290, 20), (330, 1350, -35), (760, 1300, 60), (850, 1380, 10), (640, 1420, -70),
                                   (180, 1420, 80))):
        capsule(L, c, x, y + math.sin(c.T + i) * 0, 90, 20, a)
    # тёплый свет лампы сверху
    L.g.ellipse((cx - 400, 300, cx + 400, 900), fill=th.neon + (40,))
    dust(L, c, 30, (100, 400, 980, 1200), seed=6)
    bokeh(L, c, 12, k=1.0)
    blur = 9 * (1 - ease_out(c.t / 0.6))
    return cam(c, 1.0, 1.08, cx=540, cy=1000, blur=blur)


def s_dna(L: Layers, c):
    """Двойная спираль ДНК; одна «ступенька» сломана — мутация."""
    background(L, c)
    th = c.theme
    y0, y1 = 420, 1560
    amp = 210
    phase = c.T * 1.4
    mut_y = 1000
    hi = ramp(c.t, 0.6, 1.2)
    rungs = []
    for y in range(y0, y1, 34):
        a = (y - y0) / 95 + phase
        x1, x2 = W / 2 + amp * math.sin(a), W / 2 - amp * math.sin(a)
        z = math.cos(a)
        rungs.append((y, x1, x2, z))
    # дальняя нить
    for strand, sgn in ((0, 1), (1, -1)):
        pts = [(W / 2 + sgn * amp * math.sin((y - y0) / 95 + phase), y) for y in range(y0, y1, 8)]
        L.line(pts, WHITE, 5, alpha=200, glow=th.neon, gw=18, ga=200)
    for y, x1, x2, z in rungs:
        mut = abs(y - mut_y) < 40
        col = th.cap if (mut and hi > 0) else (200, 200, 210)
        a = 120 + 100 * abs(z)
        if mut and hi > 0:
            # разлом посередине
            mx = (x1 + x2) / 2
            gap = 18 * hi
            L.line([(x1, y), (mx - gap, y + 6 * hi)], col, 6, glow=th.neon, gw=26)
            L.line([(mx + gap, y - 6 * hi), (x2, y)], col, 6, glow=th.neon, gw=26)
            for k in range(6):
                sp = hash01(k, int(c.T * 10))
                L.g.ellipse((mx - 4 + (sp - 0.5) * 60, y - 4 + (hash01(k, 3) - 0.5) * 40,
                             mx + 4 + (sp - 0.5) * 60, y + 4 + (hash01(k, 3) - 0.5) * 40), fill=th.elec + (200,))
        else:
            L.d.line([(x1, y), (x2, y)], fill=col + (int(a),), width=4)
        for x in (x1, x2):
            L.circle((x, y), 9, fill=(30, 26, 40), outline=WHITE, width=3, glow=th.neon, gw=10)
    dust(L, c, 40, seed=7)
    bokeh(L, c, 14)
    return cam(c, 1.0, 1.0 + 0.25 * ease_io(ramp(c.t, 0.4, c.dur)), cx=W / 2, cy=lerp(H / 2, mut_y, ramp(c.t, 0.4, c.dur)))


def s_family(L: Layers, c):
    """Семейное древо: отец-носитель -> ты. Кольцо 50 %."""
    background(L, c)
    th = c.theme
    p1 = ease_out(c.t / 0.5)
    fx, mx_, y_par = 330, 750, 720
    L.line([(fx, y_par + 80), (fx, y_par + 160), (mx_, y_par + 160), (mx_, y_par + 80)], WHITE, 3, alpha=200 * p1,
           glow=th.neon, gw=10)
    kids = [(380, 1100, "ТЫ", True), (700, 1100, "БРАТ", False)]
    L.line([(540, y_par + 160), (540, y_par + 240), (380, y_par + 240), (380, 1000)], WHITE, 3, alpha=200 * p1,
           glow=th.neon, gw=10)
    L.line([(540, y_par + 240), (700, y_par + 240), (700, 1000)], (160, 160, 160), 3, alpha=160 * p1)
    person_icon(L, c, fx, y_par, 1.0, label="ОТЕЦ", core=1.0 if c.t > 0.3 else 0)
    person_icon(L, c, mx_, y_par, 1.0, glow=False, label="МАТЬ", col=(170, 170, 170))
    chance_t = c.since(c.p["chance"]) if c.p.get("chance") else -1
    for x, y, lab, me in kids:
        person_icon(L, c, x, y, 0.9, fill=(22, 18, 28), glow=me, label=lab, col=WHITE if me else (150, 150, 150),
                    core=1.0 if (me and chance_t > 0.6) else 0)
    # «ген» течёт от отца вниз
    tt = (c.T * 0.8) % 1
    path = [(fx, y_par + 30), (fx, y_par + 160), (540, y_par + 160), (540, y_par + 240), (380, y_par + 240), (380, 1000)]
    seg = int(tt * (len(path) - 1))
    f = tt * (len(path) - 1) - seg
    if seg < len(path) - 1:
        px = lerp(path[seg][0], path[seg + 1][0], f)
        py = lerp(path[seg][1], path[seg + 1][1], f)
        L.circle((px, py), 10, fill=th.neon, outline=WHITE, width=2, glow=th.neon, gw=40)
    if chance_t >= 0:
        k = ease_out(chance_t / 0.8)
        cx, cy, r = 540, 1400, 120
        L.arc((cx, cy), r, 0, 360, (80, 80, 90), 14)
        L.arc((cx, cy), r, -90, -90 + 180 * k, th.cap, 16, glow=th.neon, gw=40)
        L.text((cx, cy), f"{int(50 * k)}%", font("mono", 64), WHITE, anchor="mm", glow=th.neon, ga=160)
    dust(L, c, 30, seed=8)
    return cam(c, 1.0, 1.06, cy=1000)


def s_fold(L: Layers, c):
    """Белок: правильная спираль сворачивается в «лист» — прион."""
    background(L, c)
    th = c.theme
    n = 44
    k = ease_io(ramp(c.t, 0.5, 2.0))
    pts = []
    for i in range(n):
        a = i * 0.62 + c.T * 0.8
        hx, hy, hz = W / 2 + 150 * math.cos(a), 560 + i * 20, math.sin(a)
        row, col = divmod(i, 11)
        colx = col if row % 2 == 0 else 10 - col
        zx = 300 + colx * 48
        zy = 880 + row * 120 + (18 if col % 2 else -18)
        pts.append((lerp(hx, zx, k), lerp(hy, zy, k), lerp(hz, 0, k)))
    L.line([(x, y) for x, y, _ in pts], WHITE, 4, alpha=200, glow=th.neon if k > 0.3 else (150, 150, 170), gw=14)
    for i, (x, y, z) in enumerate(pts):
        r = 13 + 4 * z
        col = tuple(int(lerp(a, b, k)) for a, b in zip((190, 190, 210), th.neon))
        L.circle((x, y), r, fill=col, outline=WHITE, width=2, glow=th.neon if k > 0.5 else None, gw=12)
    if k > 0.6:
        # «шипы» неправильной упаковки
        for i in range(0, n, 3):
            x, y, _ = pts[i]
            L.line([(x, y), (x + 14, y - 26)], th.elec, 3, glow=th.elec, gw=10, ga=int(255 * (k - 0.6) / 0.4))
    lab_a = 1 - k
    L.text((W / 2, 470), "НОРМАЛЬНЫЙ БЕЛОК", font("mono", 34), WHITE, anchor="mm", alpha=255 * lab_a)
    L.text((W / 2, 780), "ПРИОН", font("cap", 80), th.cap, anchor="mm", glow=th.neon, ga=int(220 * k), alpha=255 * k)
    dust(L, c, 30, seed=9)
    bokeh(L, c, 10)
    return cam(c, 1.0, 1.08, cy=1000, glitch=0.5 * pulse(c.t, 1.4, 0.02, 0.08))


def _mini_protein(L, c, x, y, inf, s=1.0, ang=0.0):
    """Здоровый белок — мягкое кольцо-спираль (альфа-спирали); прион — колючий слипшийся «ёж»."""
    th = c.theme
    if inf < 0.5:
        pts = []
        for k in range(73):
            a = k / 72 * 2 * math.pi
            r = (24 + 6 * math.sin(8 * a + ang)) * s
            pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
        L.line(pts, (215, 215, 230), 3, glow=(170, 170, 200), gw=9, ga=60)
        for k in range(3):
            a = ang * 0.3 + k * 2.1
            L.d.ellipse((x + math.cos(a) * 24 * s - 4, y + math.sin(a) * 24 * s - 4,
                         x + math.cos(a) * 24 * s + 4, y + math.sin(a) * 24 * s + 4), fill=(235, 235, 245, 255))
        return
    rot = ang * 0.15
    star = []
    for k in range(12):
        a = rot + k / 12 * 2 * math.pi
        r = (36 if k % 2 == 0 else 13) * s * (1 + 0.12 * math.sin(k * 3.7))
        star.append((x + math.cos(a) * r, y + math.sin(a) * r))
    L.poly(star, fill=(38, 8, 46, 255), outline=th.cap, width=3, glow=th.neon, gw=12, ga=230)
    # «бета-листы» внутри: плоская гармошка
    zz = [(x - 14 * s + k * 7 * s, y + (5 if k % 2 else -5) * s) for k in range(5)]
    L.line(zz, th.elec, 2)


def s_chain(L: Layers, c):
    """Цепная реакция: заражение расходится по сетке белков от центра."""
    background(L, c)
    th = c.theme
    cols, rows = 7, 10
    x0, y0, dx, dy = 160, 470, 126, 112
    spread = c.t * 1.25
    for j in range(rows):
        for i in range(cols):
            x = x0 + i * dx + (dy / 2 if j % 2 else 0) * 0.5
            y = y0 + j * dy
            d = math.hypot(i - 3, (j - 4.5) * 0.9)
            inf = 1.0 if spread * 3.2 > d else 0.0
            flash_ = pulse(spread * 3.2 - d, 0, 0.02, 0.15) if inf else 0
            _mini_protein(L, c, x, y, inf, 1.0, c.T * 2 + i + j)
            if flash_ > 0.05:
                L.g.ellipse((x - 60, y - 60, x + 60, y + 60), fill=th.neon + (int(150 * flash_),))
            # стрелки заражения
            if inf and d > 0.5 and spread * 3.2 - d < 0.6:
                vx, vy = (i - 3), (j - 4.5)
                n = math.hypot(vx, vy) or 1
                L.line([(x - vx / n * 60, y - vy / n * 60), (x - vx / n * 20, y - vy / n * 20)], th.cap, 3,
                       glow=th.neon, gw=10)
    dust(L, c, 30, seed=10)
    return cam(c, 1.12, 1.0, cy=1000)


def s_brain(L: Layers, c):
    """Голова в профиль, рентген: мозг, таламус светится, губчатые дыры."""
    background(L, c)
    th = c.theme
    spr = art.brain_sprite(th)
    sx, sy, sc = W / 2 + 20, 1000, 1.0
    spr.paste_into(L, sx, sy, sc)
    tx, ty = spr.anchor("thalamus", sx, sy, sc)
    holes_k = c.p.get("holes", 1.0) * ramp(c.t, 0.2, c.dur) + c.p.get("holes0", 0.0)
    r = np.random.default_rng(31)
    for i in range(70):
        a = r.uniform(0, 2 * math.pi)
        dist = abs(r.normal(0, 1)) * 120 + 20
        hx, hy = tx + math.cos(a) * dist * 1.4, ty + math.sin(a) * dist
        if i / 70 > holes_k:
            break
        rr = r.uniform(5, 16) * (1.4 - dist / 400)
        L.d.ellipse((hx - rr, hy - rr, hx + rr, hy + rr), fill=(4, 0, 8, 255))
        L.d.ellipse((hx - rr, hy - rr, hx + rr, hy + rr), outline=th.cap + (200,), width=2)
        L.g.ellipse((hx - rr - 3, hy - rr - 3, hx + rr + 3, hy + rr + 3), outline=th.neon + (200,), width=4)
    beat = beat_env(c.T, 70)
    for sx_ in (-1, 1):
        L.d.ellipse((tx + sx_ * 28 - 34, ty - 24, tx + sx_ * 28 + 34, ty + 24),
                    fill=th.neon + (int(150 + 80 * beat),), outline=WHITE + (255,), width=3)
    L.g.ellipse((tx - 120, ty - 90, tx + 120, ty + 90), fill=th.neon + (int(110 + 100 * beat),))
    # линия сканера по голове
    sy_line = 420 + (c.t / max(0.1, c.dur)) * 1100
    L.d.line((120, sy_line, 960, sy_line), fill=(255, 255, 255, 90), width=2)
    L.g.line((120, sy_line, 960, sy_line), fill=th.neon + (180,), width=10)
    dust(L, c, 30, seed=11)
    bokeh(L, c, 10)
    return cam(c, 1.0, 1.0 + 0.32 * ease_io(c.u), cx=lerp(W / 2, tx, c.u), cy=lerp(H / 2 + 40, ty, c.u))


def s_gates(L: Layers, c):
    """Таламус как ворота сна: створки пытаются закрыться и не могут; сигналы льются внутрь."""
    background(L, c)
    th = c.theme
    cx, top, bot = W / 2, 560, 1420
    gw = 300
    # арка
    arch = [(cx - gw - 40, bot), (cx - gw - 40, top + 160)] + \
           [(cx + math.cos(math.pi - a / 20 * math.pi) * (gw + 40), top + 160 - math.sin(a / 20 * math.pi) * 170)
            for a in range(21)] + [(cx + gw + 40, top + 160), (cx + gw + 40, bot)]
    L.line(arch, WHITE, 6, glow=th.neon, gw=22)
    L.text((cx, top + 70), "СОН", font("cap", 64), WHITE, anchor="mm", glow=th.neon, ga=200)
    # створки: дёргаются к закрытию и отскакивают
    tries = c.t * 1.6
    ph = tries % 1
    close = (math.sin(ph * math.pi) ** 2) * 0.35
    jam = 1 if ph > 0.45 and ph < 0.55 else 0
    for side in (-1, 1):
        ang = (0.75 - close) * side
        hx = cx + side * gw
        w_ = gw * math.cos(ang * 1.2)
        door = [(hx, top + 180), (hx - side * w_, top + 210), (hx - side * w_, bot - 10), (hx, bot)]
        L.poly(door, (30, 22, 42, 230), WHITE, 4, glow=th.neon, gw=14)
        for k in range(1, 6):
            y = top + 180 + k * (bot - top - 180) / 6
            L.d.line([(hx, y), (hx - side * w_, y + 20 * (1 - k / 6))], fill=(255, 255, 255, 60), width=2)
        # сломанная петля
        L.circle((hx, top + 260), 14, fill=(20, 16, 24), outline=th.elec, width=3, glow=th.elec, gw=14)
        if jam:
            for k in range(8):
                a = hash01(k, int(c.T * 20)) * 2 * math.pi
                L.line([(hx, top + 260), (hx + math.cos(a) * 40, top + 260 + math.sin(a) * 40)], th.elec, 2,
                       glow=th.elec, gw=8)
    # сигналы-частицы, летящие сквозь ворота
    for i in range(40):
        f = (c.T * (0.6 + hash01(i, 1)) + hash01(i, 2)) % 1
        x = lerp(cx + (hash01(i, 3) - 0.5) * 900, cx + (hash01(i, 4) - 0.5) * 200, f)
        y = lerp(1700, 700, f)
        L.line([(x, y), (x, y + 40)], WHITE, 3, alpha=200 * (1 - f), glow=th.neon, gw=10, ga=255 * (1 - f))
    dust(L, c, 30, seed=12)
    return cam(c, 1.0, 1.08, cy=1000, dx=jam * 8, flash=0.15 * jam)


def s_sleepring(L: Layers, c):
    """24-часовой циферблат: дуга сна сжимается с 7,5 ч до 2 ч."""
    background(L, c)
    th = c.theme
    cx, cy, r = W / 2, 1000, 330
    k = ease_io(ramp(c.t, 0.3, 1.6))
    hours = lerp(7.5, 2.0, k)
    L.arc((cx, cy), r, 0, 360, (70, 70, 80), 24)
    for i in range(24):
        a = i / 24 * 2 * math.pi - math.pi / 2
        L.d.line((cx + math.cos(a) * (r + 24), cy + math.sin(a) * (r + 24), cx + math.cos(a) * (r + 44),
                  cy + math.sin(a) * (r + 44)), fill=(255, 255, 255, 200 if i % 6 == 0 else 90), width=4)
        if i % 6 == 0:
            L.text((cx + math.cos(a) * (r + 86), cy + math.sin(a) * (r + 86)), f"{i:02d}", font("mono", 30), GREY,
                   anchor="mm")
    # сон начинается в 23:00
    a0 = 23 / 24 * 360 - 90
    # фрагменты: сон рвётся на куски
    frag = 1 + int(3 * k)
    seg = hours / frag
    for f_ in range(frag):
        s0 = a0 + (f_ * (seg + 1.4 * k)) * 15
        L.arc((cx, cy), r, s0, s0 + seg * 15, th.cap, 26, glow=th.neon, gw=60)
    L.text((cx, cy - 40), f"{hours:.1f}".replace(".", ","), font("mono", 150), WHITE, anchor="mm", glow=th.neon, ga=160)
    L.text((cx, cy + 80), "ЧАСОВ СНА", font("mono", 36), GREY, anchor="mm")
    # луна
    L.circle((cx, cy - 210), 36, fill=(220, 220, 235), outline=WHITE, width=2, glow=th.neon, gw=30)
    L.d.ellipse((cx - 14, cy - 250, cx + 50, cy - 186), fill=(0, 0, 0, 255))
    dust(L, c, 30, seed=13)
    bokeh(L, c, 10)
    return cam(c, 1.0, 1.07, cy=1000)


def s_heart(L: Layers, c):
    """Средний план: торс и лицо; рентген грудной клетки — сердце колотится, лёгкие часто дышат."""
    background(L, c, room=True)
    th = c.theme
    bpm = c.p.get("bpm", 132)
    torso = art.torso_sprite(th, False)
    tx, ty = W / 2, 1420
    torso.paste_into(L, tx, ty, 1.0)
    face = art.face_sprite(th, "tired", False)
    fsc = 0.62
    fx, fy = art.face_on_torso(torso, tx, ty, 1.0, fsc)
    face.paste_into(L, fx, fy, fsc)
    eyes_on_face(L, c, fx, fy, fsc, wide=0.8, pupil=0.3, look_amp=2.0)
    art.draw_sweat(L, [(fx - 100, fy - 200), (fx + 60, fy - 230), (fx + 120, fy - 120), (fx - 140, fy - 90),
                       (fx + 20, fy - 260), (fx - 30, fy + 330), (fx + 40, fy + 370)], fsc * 1.4, c.T, 1.0)
    beat = beat_env(c.T, bpm)
    hx, hy = torso.anchor("heart", tx, ty)
    xray = ramp(c.t, 0.1, 0.5)
    lungs(L, c, tx, hy - 20, 1.25, math.sin(c.T * 2 * math.pi * 0.55), alpha=xray)
    draw_heart(L, c, hx, hy + 20, 5.2, beat, alpha=xray)
    veins(L, c, hx, hy + 20, 1.3, alpha=xray * (0.5 + 0.5 * beat), seed=4, n=12)
    shake = beat * 6
    return cam(c, 1.0, 1.1, cx=W / 2, cy=lerp(1000, hy, 0.5), hand=0.35, dx=shake)


def s_eye(L: Layers, c):
    """Сверхкрупно: зрачок сжимается в точку."""
    background(L, c)
    sk = art.eye_ecu_skin(c.theme)
    sk.paste_into(L, W / 2, 1000, 1.0)
    ex, ey = sk.anchor("eye", W / 2, 1000)
    k = ease_io(ramp(c.t, 0.25, 1.2))
    pupil = lerp(0.55, 0.11, k) + 0.02 * math.sin(c.T * 30) * k
    look = (noise1(math.floor(c.T * 4) / 4, 31, 1) * 0.25, noise1(math.floor(c.T * 4) / 4, 32, 1) * 0.2)
    art.draw_eye(L, c.theme, ex, ey, 6.6, c.T, pupil=pupil, open_=1.0, wide=0.35, look=look, veins=1.0, side=1)
    art.draw_sweat(L, [(250, 700), (820, 640), (700, 1300), (330, 1340)], 3.0, c.T, 1.0)
    return cam(c, 1.0, 1.12, cx=ex, cy=ey, breath=0.004, hand=0.08)


def s_panic(L: Layers, c):
    """Паника: голландский угол, тряска, туннель-«вертиго» за лицом, тени смыкаются."""
    background(L, c)
    th = c.theme
    # туннель (dolly zoom): кольца расходятся за головой
    for i in range(10):
        r = ((c.t * 380 + i * 120) % 1200) + 60
        a = int(90 * (1 - r / 1260))
        box = (W / 2 - r, 900 - r * 1.3, W / 2 + r, 900 + r * 1.3)
        L.d.ellipse(box, outline=th.neon + (int(a * 0.8),), width=5)
        L.d.ellipse(box, outline=(255, 255, 255, a // 4), width=2)
    spr = art.face_sprite(th, "tired", True)
    sx, sy = W / 2, 960 + (art.FACE_H - 1200) / 2
    tremor = noise1(c.T, 40, 18) * 4
    spr.paste_into(L, sx + tremor, sy, 1.0)
    eyes_on_face(L, c, sx + tremor, sy, 1.0, wide=1.0, pupil=0.62 + 0.08 * math.sin(c.T * 22), look_amp=3.0)
    art.draw_sweat(L, [(380, 640), (560, 620), (470, 600), (640, 700), (300, 760), (700, 560), (420, 820)], 1.0, c.T, 1.0)
    # тени-руки по краям кадра
    for side in (-1, 1):
        reach = 0.6 * ramp(c.t, 0, c.dur)
        x = W / 2 + side * (W / 2 + 60 - 260 * reach)
        for k in range(4):
            yy = 600 + k * 200 + math.sin(c.T * 3 + k) * 20
            pts = [(x, yy), (x - side * (120 + k * 20) * reach * 1.5, yy - 30), (x - side * 150 * reach * 1.5, yy + 10),
                   (x, yy + 60)]
            L.d.polygon(pts, fill=(0, 0, 0, 220))
    g = 0.7 * pulse(c.t, 0.5, 0.02, 0.1) + 0.9 * pulse(c.t, 1.6, 0.02, 0.1)
    return cam(c, 1.0, 1.12, cx=W / 2, cy=880, rot=-7 + noise1(c.T, 41, 2) * 2, hand=0.6, glitch=g)


def s_hands(L: Layers, c):
    """Руки сами «застёгивают» пуговицы, которых нет."""
    background(L, c, room=True)
    th = c.theme
    torso = art.torso_sprite(th, True)
    tx, ty = W / 2, 1450
    torso.paste_into(L, tx, ty, 1.0)
    face = art.face_sprite(th, "gaunt", False)
    fsc = 0.6
    fx, fy = art.face_on_torso(torso, tx, ty, 1.0, fsc)
    face.paste_into(L, fx, fy, fsc)
    eyes_on_face(L, c, fx, fy, fsc, wide=0.3, pupil=0.3, look_amp=0.1, stare=True)
    cyc = c.T * 2.4
    for side, off in ((-1, 0.0), (1, 0.5)):
        pose = int(((cyc + off) % 1) * 4) % 4
        arm = art.arm_sprite(th, side, pose, True)
        ox = noise1(c.T, 50 + side, 2) * 6
        oy = math.sin((cyc + off) * 2 * math.pi) * 10
        arm.paste_into(L, tx + ox, ty + oy, 1.0)
        px, py = arm.anchor("pinch", tx + ox, ty + oy)
        qx, qy = arm.anchor("thumb", tx + ox, ty + oy)
        bx, by = (px + qx) / 2, (py + qy) / 2
        # призрачная пуговица: пунктирный круг, мерцает и исчезает
        ga = 0.5 + 0.5 * math.sin(c.T * 7 + side)
        for k in range(10):
            a0 = k * 36 + c.T * 60
            L.arc((bx, by), 22, a0, a0 + 18, th.cap, 3, glow=th.neon, gw=10, ga=int(255 * ga))
    return cam(c, 1.0, 1.22, cx=W / 2, cy=lerp(1000, 1150, c.u), hand=0.15)


def _trace(L, c, x0, x1, y, fn, col, amp, w=4, glow=True, alpha=255):
    pts = []
    for i in range(0, int(x1 - x0), 5):
        pts.append((x0 + i, y + fn(i) * amp))
    L.line(pts, col, w, alpha=alpha, glow=c.theme.neon if glow else None, gw=w * 3, ga=alpha)


def s_eeg(L: Layers, c):
    """Монитор: ТЕЛО отключается, МОЗГ не спит. Пунктиром — как выглядел бы настоящий сон."""
    background(L, c)
    th = c.theme
    x0, y0, x1, y1 = 70, 440, 1010, 1130
    L.d.rounded_rectangle((x0, y0, x1, y1), 12, fill=(4, 6, 10, 235), outline=WHITE + (255,), width=3)
    L.g.rounded_rectangle((x0, y0, x1, y1), 12, outline=th.neon + (200,), width=12)
    for x in range(x0 + 20, x1, 40):
        L.d.line((x, y0 + 8, x, y1 - 8), fill=(255, 255, 255, 14), width=1)
    for y in range(y0 + 20, y1, 40):
        L.d.line((x0 + 8, y, x1 - 8, y), fill=(255, 255, 255, 14), width=1)
    # капсула падает и растворяется
    pf = ramp(c.t, 0, 0.7)
    if pf < 1:
        capsule(L, c, W / 2, lerp(300, 800, ease_out(pf)), 110, 26, 30 + 200 * pf)
    body_off = ramp(c.since(c.p["body_off"]) if c.p.get("body_off") else c.t, 0, 0.8)
    sc = c.T * 140
    rows = [("ТЕЛО", 590, lambda i: (1 - body_off) * (math.sin((i + sc) * 0.05) * 0.6 + noise1((i + sc) / 30, 3, 1) * 0.5)),
            ("МОЗГ", 815, lambda i: noise1((i + sc) / 9, 5, 1) * 0.9 + math.sin((i + sc) * 0.31) * 0.4),
            ("СОН (норма)", 1040, lambda i: math.sin((i + sc) * 0.018) * 0.9)]
    for k, (lab, y, fn) in enumerate(rows):
        L.text((x0 + 26, y - 92), lab, font("mono", 28), GREY if k == 2 else WHITE)
        if k == 2:
            _trace(L, c, x0 + 30, x1 - 30, y, fn, (120, 120, 130), 50, 3, glow=False, alpha=140)
            L.text((x1 - 26, y - 92), "НЕ НАЙДЕН", font("mono", 28), th.cap, anchor="ra", glow=th.neon, ga=150)
        else:
            _trace(L, c, x0 + 30, x1 - 30, y, fn, WHITE, 52 if k == 1 else 44, 4)
            st = "ВЫКЛ" if (k == 0 and body_off > 0.5) else "АКТИВЕН"
            L.text((x1 - 26, y - 92), st, font("mono", 28), th.cap if k == 1 else WHITE, anchor="ra")
    return cam(c, 1.0, 1.04, cy=900)


def s_gaunt(L: Layers, c):
    """Сутки мелькают: свет окна пробегает по лицу, глаза не закрываются."""
    background(L, c)
    th = c.theme
    spr = art.face_sprite(th, "gaunt", True)
    sx, sy = W / 2, 960 + (art.FACE_H - 1200) / 2
    spr.paste_into(L, sx, sy, 1.0)
    eyes_on_face(L, c, sx, sy, 1.0, wide=0.5, pupil=0.22, look_amp=0.05, veins_k=1.0, stare=True)
    speed = 1.5 + 3 * c.u
    for k in range(3):
        y = ((c.T * 900 * speed + k * 640) % 2400) - 300
        L.d.polygon([(0, y), (W, y - 300), (W, y - 200), (0, y + 100)], fill=(220, 225, 255, 34))
    day = (math.sin(c.T * speed * 2) + 1) / 2
    L.d.rectangle((0, 0, W, H), fill=(200, 210, 255, int(18 * day)))
    wall_clock(L, c, 900, 520, 70, hours=0, spin=c.T * 6, tick_t=c.T * 30)
    return cam(c, 1.0, 1.08, cy=880, breath=0.0)


def s_wasting(L: Layers, c):
    """Истощение: весы, слова рассыпаются на буквы."""
    background(L, c, room=True)
    th = c.theme
    torso = art.torso_sprite(th, True)
    tx, ty = W / 2 - 120, 1520
    torso.paste_into(L, tx, ty, 0.85)
    face = art.face_sprite(th, "gaunt", False)
    fsc = 0.52
    fx, fy = art.face_on_torso(torso, tx, ty, 0.85, fsc)
    face.paste_into(L, fx, fy, fsc)
    eyes_on_face(L, c, fx, fy, fsc, wide=0.2, pupil=0.22, look_amp=0.1, stare=True)
    # весы-циферблат
    gx, gy, gr = 830, 1180, 140
    kg = lerp(82, 54, ease_io(ramp(c.t, 0.2, 1.8)))
    L.circle((gx, gy), gr, fill=(16, 14, 22), outline=WHITE, width=4, glow=th.neon, gw=14)
    for i in range(11):
        a = math.radians(200 + i * 14)
        L.d.line((gx + math.cos(a) * gr * 0.75, gy + math.sin(a) * gr * 0.75, gx + math.cos(a) * gr * 0.9,
                  gy + math.sin(a) * gr * 0.9), fill=(255, 255, 255, 200), width=3)
    a = math.radians(200 + (kg - 50) / 40 * 140)
    L.line([(gx, gy), (gx + math.cos(a) * gr * 0.8, gy + math.sin(a) * gr * 0.8)], th.cap, 6, glow=th.neon, gw=20)
    L.text((gx, gy + 60), f"{kg:.0f} КГ", font("mono", 40), WHITE, anchor="mm")
    # слова рассыпаются
    phrase = "Я ХОЧУ СПАТЬ"
    f = font("cap", 76)
    tw, _ = text_size(phrase, f)
    x = W / 2 - tw / 2
    br = ramp(c.t, 0.8, c.dur)
    for i, ch in enumerate(phrase):
        cw = text_size(ch, f)[0] if ch != " " else 26
        fall = br * (0.5 + hash01(i, 4)) * 500 * ramp(br, hash01(i, 6) * 0.5, 1)
        rot_x = (hash01(i, 8) - 0.5) * 80 * br
        a_ = int(255 * (1 - ramp(br, 0.3 + hash01(i, 9) * 0.5, 1)))
        if ch != " ":
            ch2 = ch if br < 0.3 or hash01(i, int(c.T * 8)) > 0.4 else "АБВГДЕЖЗИКЛМНОП"[int(hash01(i, int(c.T * 8), 2) * 15)]
            L.text((x + rot_x, 560 + fall), ch2, f, WHITE, glow=th.neon, ga=a_ // 2, alpha=a_)
        x += cw + 4
    return cam(c, 1.0, 1.06, cy=1000)


def s_trapped(L: Layers, c):
    """«Внутри ты всё понимаешь»: мозг в дырах, а в центре — маленькая светящаяся фигура."""
    background(L, c)
    th = c.theme
    spr = art.brain_sprite(th)
    sx, sy = W / 2 + 20, 1000
    spr.paste_into(L, sx, sy, 1.0, alpha=0.75, glow_k=0.5)
    tx, ty = spr.anchor("thalamus", sx, sy)
    r = np.random.default_rng(31)
    for i in range(70):
        a = r.uniform(0, 2 * math.pi)
        dist = abs(r.normal(0, 1)) * 150 + 30
        hx, hy = tx + math.cos(a) * dist * 1.4, ty + math.sin(a) * dist
        rr = r.uniform(6, 18)
        L.d.ellipse((hx - rr, hy - rr, hx + rr, hy + rr), fill=(4, 0, 8, 255), outline=(120, 90, 140, 255), width=2)
    # фигурка-сознание стучит изнутри
    knock = pulse((c.t % 0.9), 0, 0.03, 0.2)
    fx, fy = tx, ty - 10
    L.circle((fx, fy - 30), 13, fill=th.neon, outline=WHITE, width=2, glow=th.neon, gw=30)
    L.line([(fx, fy - 16), (fx, fy + 22)], WHITE, 5, glow=th.neon, gw=18)
    L.line([(fx, fy - 6), (fx + 20 + knock * 10, fy - 26)], WHITE, 4, glow=th.neon, gw=14)
    L.line([(fx, fy - 6), (fx - 18, fy + 8)], WHITE, 4, glow=th.neon, gw=14)
    L.line([(fx, fy + 22), (fx - 10, fy + 50)], WHITE, 4, glow=th.neon, gw=14)
    L.line([(fx, fy + 22), (fx + 12, fy + 50)], WHITE, 4, glow=th.neon, gw=14)
    L.g.ellipse((fx - 90, fy - 110, fx + 90, fy + 90), fill=th.neon + (int(60 + 120 * knock),))
    # рамка-ловушка
    L.d.rectangle((fx - 70, fy - 80, fx + 70, fy + 80), outline=(255, 255, 255, 120), width=2)
    return cam(c, 1.0, 2.1, cx=lerp(W / 2, fx, ease_io(c.u)), cy=lerp(1000, fy, ease_io(c.u)), breath=0.0, desat=0.3)


def s_cold(L: Layers, c):
    """Холодная пауза: ч/б, часы тикают и замедляются; потом одно сердце акцента и ЭКГ в ноль."""
    background(L, c)
    th = c.theme
    hb = c.since(c.p["heart"]) if c.p.get("heart") else 999
    if hb < 0:
        wall_clock(L, c, W / 2, 980, 300, hours=4.1, gray=True, tick_t=c.T * (1 - 0.6 * c.u))
        return cam(c, 1.0, 1.06, cy=980, desat=1.0, breath=0.0)
    # сердце + ЭКГ
    stop = ramp(hb, 0.8, 1.6)
    bpm = lerp(55, 28, ramp(hb, 0, 1.2))
    beat = beat_env(c.T, bpm) * (1 - stop)
    draw_heart(L, c, W / 2, 820, 9, beat)
    y = 1250
    pts = []
    for i in range(0, 940, 4):
        tt = c.T - (940 - i) / 940 * 2.2
        ph = (tt % (60 / bpm)) / (60 / bpm)
        v = 0
        alive = (tt - (c.T - hb)) < 1.0
        if alive:
            if 0.1 < ph < 0.13:
                v = -0.3
            elif 0.13 < ph < 0.17:
                v = 1.0
            elif 0.17 < ph < 0.2:
                v = -0.5
        pts.append((70 + i, y - v * 150))
    L.line(pts, WHITE, 4, glow=th.neon, gw=16)
    return cam(c, 1.0, 1.04, cy=1000, desat=0.0, breath=0.0)


ITALY = [(6.6, 45.1), (7.0, 45.9), (8.4, 46.3), (9.3, 46.5), (10.4, 46.6), (12.2, 47.0), (13.7, 46.5), (13.6, 45.7),
         (12.4, 45.4), (12.3, 44.8), (12.5, 44.0), (13.6, 43.5), (14.2, 42.6), (15.1, 41.9), (16.0, 41.9), (17.0, 41.0),
         (18.0, 40.6), (18.5, 40.1), (17.9, 40.0), (17.2, 40.4), (16.6, 40.0), (16.5, 39.6), (17.1, 39.0), (16.6, 38.4),
         (16.0, 37.9), (15.6, 38.2), (15.8, 38.8), (15.6, 40.0), (14.9, 40.3), (14.3, 40.8), (13.0, 41.2), (12.2, 41.8),
         (11.1, 42.4), (10.5, 43.0), (10.2, 43.9), (9.3, 44.3), (8.4, 44.0), (7.5, 43.8), (7.0, 44.2)]
SICILY = [(12.4, 37.8), (13.4, 38.2), (15.6, 38.3), (15.1, 37.4), (15.2, 36.7), (14.4, 36.8), (12.6, 37.6)]
SARDINIA = [(8.2, 40.9), (9.2, 41.3), (9.8, 40.9), (9.6, 39.2), (9.0, 39.0), (8.4, 39.0), (8.4, 40.0)]


def _geo(lon, lat):
    return 500 + (lon - 12.3) * 70, 1000 - (lat - 41.8) * 70 * 1.32


def s_italy(L: Layers, c):
    """Карта Италии, метка — Венето, 1984–1986."""
    background(L, c)
    th = c.theme
    draw_k = ease_out(c.t / 1.0)
    for shape in (ITALY, SICILY, SARDINIA):
        pts = [_geo(*p) for p in shape]
        pts = catmull(pts, 4)
        n = max(2, int(len(pts) * draw_k))
        L.d.polygon(pts, fill=(18, 14, 26, int(200 * draw_k)))
        L.line(pts[:n] + ([pts[0]] if draw_k >= 1 else []), WHITE, 4, glow=th.neon, gw=14)
    for lon in range(6, 20, 2):
        x, _ = _geo(lon, 40)
        L.d.line((x, 420, x, 1560), fill=(255, 255, 255, 18), width=1)
    for lat in range(36, 48, 2):
        _, y = _geo(12, lat)
        L.d.line((60, y, 1020, y), fill=(255, 255, 255, 18), width=1)
    vx, vy = _geo(12.33, 45.44)
    pk = ramp(c.t, 0.6, 1.0)
    if pk > 0:
        for k in range(3):
            rr = ((c.t * 60 + k * 40) % 120)
            L.g.ellipse((vx - rr, vy - rr, vx + rr, vy + rr), outline=th.neon + (int(200 * (1 - rr / 120)),), width=4)
        L.line([(vx, vy), (vx, vy - 90 * pk)], WHITE, 4, glow=th.neon, gw=12)
        L.circle((vx, vy - 90 * pk), 22, fill=th.neon, outline=WHITE, width=3, glow=th.neon, gw=30)
        L.text((vx + 40, vy - 130), "ВЕНЕТО", font("mono", 40), WHITE, glow=th.neon, ga=120)
        L.text((vx + 40, vy - 84), "45.44°N  12.33°E", font("mono", 26), GREY)
    return cam(c, 1.0, 1.0 + 0.35 * ease_io(ramp(c.t, 0.5, c.dur)), cx=lerp(W / 2, vx, ramp(c.t, 0.5, c.dur)),
               cy=lerp(H / 2, vy, ramp(c.t, 0.5, c.dur)))


def s_globe(L: Layers, c):
    """Глобус: загораются точки — несколько десятков семей по всему миру."""
    background(L, c)
    th = c.theme
    cx, cy, R = W / 2, 1000, 400
    rot = c.T * 0.35
    L.circle((cx, cy), R, fill=(10, 8, 18), outline=WHITE, width=4, glow=th.neon, gw=20)
    for lat in range(-60, 90, 30):
        pts = []
        for lo in range(0, 361, 8):
            la, lo_ = math.radians(lat), math.radians(lo) + rot
            x, y, z = math.cos(la) * math.sin(lo_), -math.sin(la), math.cos(la) * math.cos(lo_)
            if z > 0:
                pts.append((cx + x * R, cy + y * R))
            elif len(pts) > 1:
                L.d.line(pts, fill=(255, 255, 255, 50), width=2)
                pts = []
        if len(pts) > 1:
            L.d.line(pts, fill=(255, 255, 255, 50), width=2)
    for lo in range(0, 360, 30):
        pts = []
        for la in range(-90, 91, 6):
            a, b = math.radians(la), math.radians(lo) + rot
            x, y, z = math.cos(a) * math.sin(b), -math.sin(a), math.cos(a) * math.cos(b)
            if z > 0:
                pts.append((cx + x * R, cy + y * R))
            elif len(pts) > 1:
                L.d.line(pts, fill=(255, 255, 255, 40), width=2)
                pts = []
        if len(pts) > 1:
            L.d.line(pts, fill=(255, 255, 255, 40), width=2)
    spots = [(45, 12), (48, 2), (51, 10), (40, -4), (52, -1), (47, 15), (38, -97), (40, -75), (34, -118), (36, 138),
             (35, 116), (-33, 151), (-23, -46), (19, -99), (52, 5), (50, 19), (41, 21), (55, 37), (31, 121),
             (43, 141), (-37, 145), (46, 7), (45, 9), (44, 11), (37, 127), (24, 121), (60, 25), (59, 18), (49, -123),
             (-34, -58), (33, -84), (42, -87), (29, 77), (39, 116), (53, -6), (-26, 28)]
    n_on = int(len(spots) * ease_out(ramp(c.t, 0.2, c.dur * 0.85)))
    for i, (la, lo) in enumerate(spots[:n_on]):
        a, b = math.radians(la), math.radians(lo) + rot
        x, y, z = math.cos(a) * math.sin(b), -math.sin(a), math.cos(a) * math.cos(b)
        if z <= 0:
            continue
        px, py = cx + x * R, cy + y * R
        L.circle((px, py), 7, fill=th.cap, outline=WHITE, width=2, glow=th.neon, gw=26)
    return cam(c, 1.0, 1.05, cy=1000)


def s_nocure(L: Layers, c):
    """Лечения нет: капсула трескается, крест."""
    background(L, c)
    th = c.theme
    crack = ramp(c.t, 0.2, 0.5)
    split = ease_out(ramp(c.t, 0.4, 1.0)) * 80
    a = math.radians(-30)
    for sgn in (-1, 1):
        cx, cy = W / 2 + sgn * split * math.cos(a), 960 + sgn * split * math.sin(a)
        capsule(L, c, cx, cy, 340, 80, -30, crack=crack)
    k = ease_out_back(ramp(c.t, 0.6, 0.9))
    if k > 0:
        s = 360 * k
        L.line([(W / 2 - s, 960 - s), (W / 2 + s, 960 + s)], th.cap, 18, glow=th.neon, gw=34, ga=170)
        L.line([(W / 2 + s, 960 - s), (W / 2 - s, 960 + s)], th.cap, 18, glow=th.neon, gw=34, ga=170)
    return cam(c, 1.0, 1.05, cy=960, glow=0.7, flash=0.22 * pulse(c.t, 0.62, 0.02, 0.12))


SCENES = {name[2:]: fn for name, fn in list(globals().items()) if name.startswith("s_") and callable(fn)}
