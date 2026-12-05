"""Сцены третьей серии (инфаркт): живое лицо с мимикой, сосуд и бляшка, тромб, сдавление,
иррадиация боли, гибель клеток, «время — мышца», некроз стенки, звонок в скорую.

Лицо — новый модуль face.py (мимика каждый кадр). Общие помощники — из scenes.py.
"""
from __future__ import annotations

import math

import numpy as np

import art
import face
from gfx import GREY, W, WHITE, Layers, catmull, clamp, ease_io, ease_out, ease_out_back, font, hash01, lerp, \
    noise1, pulse, ramp
from scenes import background, beat_env, bokeh, cam, draw_heart, dust, heart_shape

PLAQUE = (232, 196, 96)
BLOOD = (200, 40, 50)
DEAD = (120, 110, 112)


def _keys(c, keys):
    """[(фраза | секунды от начала плана, выражение)] -> [(t от начала плана, выражение)]."""
    out = []
    for k, e in keys:
        t = k if isinstance(k, (int, float)) else c.at(k) - c.shot.start
        out.append((t, e))
    return out


def face_expr(c, default="neutral"):
    keys = c.p.get("keys")
    if not keys:
        return face.expr(c.p.get("e", default))
    return face.expr_track(_keys(c, keys), c.t, c.p.get("ease", 0.35))


# =========================================================================== #
# Крупный план лица
# =========================================================================== #
def s_face(L: Layers, c):
    """Лицо крупно, мимика по ключам (p.keys). scream=True — крик: тряска, вспышки, удар зума."""
    background(L, c)
    th = c.theme
    p = c.p
    e = face_expr(c)
    if p.get("sweat"):
        e = e.mix(face.Expr(**{**e.__dict__, "sweat": 1.0}), clamp(c.t / 1.5))
    if p.get("pale"):
        e = e.mix(face.Expr(**{**e.__dict__, "pale": max(e.pale, p["pale"])}), clamp(c.t / 2.0))
    sx, sy = W / 2, 960 + (art.FACE_H - 1200) / 2
    scream = p.get("scream", False)
    # фон: красные удары пульса за головой
    beat = beat_env(c.T, p.get("bpm", 96))
    if p.get("red", 0) > 0:   # кольца пульса ЗА головой (на base, чтобы не заливать лицо свечением)
        for k in range(5):
            r = 470 + k * 70 + 50 * beat
            a = int((70 - k * 12) * p["red"] * (0.4 + 0.6 * beat))
            L.d.ellipse((sx - r, sy - 420 - r * 0.95, sx + r, sy - 420 + r * 0.95), outline=th.neon + (max(0, a),),
                        width=10)
    if scream:   # ударные линии от головы
        k = clamp(1 - c.t / max(0.1, c.dur))
        for i in range(22):
            a = math.pi * (1.05 + 0.9 * i / 21) + hash01(i, 3) * 0.1    # только вверх и в стороны от головы
            r0 = 560 + 80 * hash01(i, int(c.T * 12))
            r1 = r0 + 300 + 200 * hash01(i, 7)
            cy = sy - 380
            L.line([(sx + math.cos(a) * r0, cy + math.sin(a) * r0 * 1.2), (sx + math.cos(a) * r1, cy + math.sin(a) * r1 * 1.2)],
                   WHITE, 3, alpha=int(150 * k), glow=th.neon, gw=10, ga=int(110 * k))
    face.draw_face(L, th, sx, sy, 1.0, c.T, e, shoulders=True, seed=p.get("seed", 1), veins=0.6 + 0.4 * e.flush)
    dust(L, c, 24, (0, 300, W, 1600), seed=2, k=0.6)
    if not scream:
        bokeh(L, c, 8, k=0.6)
    ey = sy + (art.EYE_L[1] - art.FACE_H / 2)
    if scream:
        sh = (1 - clamp(c.t / max(0.1, c.dur))) * 1.0
        z = 1.08 + 0.10 * ease_out(clamp(c.t / 0.25)) - 0.04 * c.u
        return cam(c, z, z, cx=W / 2, cy=ey + 160, hand=1.2 * sh + 0.2, flash=0.35 * pulse(c.t, 0.0, 0.02, 0.25),
                   glitch=0.25 * pulse(c.t, 0.05, 0.02, 0.2))
    return cam(c, p.get("z0", 1.02), p.get("z1", 1.12), cx=W / 2, cy=ey + p.get("dy", 120), hand=p.get("hand", 0.15))


# =========================================================================== #
# Средний план: торс + живое лицо (+ рука на груди)
# =========================================================================== #
def _body(L: Layers, c, e, hand=0.0, tx=W / 2, ty=1420, squash=0.0):
    th = c.theme
    torso = art.torso_sprite(th, False)
    torso.paste_into(L, tx, ty + squash * 30, 1.0)
    fsc = 0.62
    fx, fy = art.face_on_torso(torso, tx, ty + squash * 30, 1.0, fsc)
    face.draw_face(L, th, fx, fy, fsc, c.T, e, shoulders=False, seed=c.p.get("seed", 2))
    if hand > 0:
        arm = art.arm_sprite(th, 1, 2, False)
        oy = (1 - hand) * 300 + math.sin(c.T * 7) * 3 * hand
        arm.paste_into(L, tx - 30, ty + oy, 1.0, alpha=clamp(hand * 1.5))
    return torso, (fx, fy, fsc)


def s_burn(L: Layers, c):
    """«Просто изжога»: человек трёт грудь; рентген — огонёк в пищеводе, а под ним сердце."""
    background(L, c, room=True)
    e = face_expr(c, "discomfort")
    torso, _ = _body(L, c, e)
    hx, hy = torso.anchor("heart", W / 2, 1420)
    xr = ramp(c.t, 0.5, 1.2)
    # пищевод и «огонёк» изжоги
    ox = W / 2 - 6
    L.line([(ox, 1040), (ox + 4, 1300), (ox - 10, 1520)], (255, 190, 120), 8, alpha=int(60 * xr), glow=(255, 140, 60),
           gw=24, ga=int(90 * xr))
    for i in range(9):
        y = 1450 - i * 22 - (c.T * 140 + i * 37) % 60
        f = 0.5 + 0.5 * math.sin(c.T * 13 + i * 2)
        L.circle((ox + noise1(c.T * 3, i, 1) * 10, y), 10 + 8 * f, fill=(255, 170, 70, int(110 * xr * f)), outline=None,
                 glow=(255, 120, 40), gw=20, ga=int(150 * xr * f))
    draw_heart(L, c, hx + 40, hy + 40, 3.6, 0.5 * beat_env(c.T, 88), alpha=0.6 * xr)
    return cam(c, 1.0, 1.12, cx=W / 2, cy=lerp(1050, 1200, c.u), hand=0.15)


def s_timer(L: Layers, c):
    """20 минут: сердце с коронарными артериями, обратный отсчёт; на «умирать» сектор сереет."""
    background(L, c)
    th = c.theme
    cx, cy = W / 2, 1000
    beat = beat_env(c.T, 92)
    draw_heart(L, c, cx, cy, 15, beat)
    # коронарные артерии по поверхности
    for pts in ([(0, -150), (-60, -60), (-90, 60), (-70, 170)], [(0, -150), (70, -80), (120, 40), (90, 160)],
                [(-60, -60), (-10, 20), (20, 140)]):
        P = [(cx + x * 1.2, cy + y * 1.2) for x, y in pts]
        L.line(catmull(P, 6, closed=False), (255, 210, 210), 6, glow=th.neon, gw=18)
    k = ease_io(ramp(c.since("умирать"), 0, 1.2)) if c.at("умирать") < c.shot.end + 1 else 0
    if k > 0:   # зона риска: нижне-левая часть сердца сереет
        pts = heart_shape(cx, cy, 15 * (1 + 0.12 * beat))
        sect = [p for p in pts if p[0] < cx + 40 and p[1] > cy - 20] + [(cx + 40, cy - 20)]
        L.d.polygon(sect, fill=DEAD + (int(200 * k),))
        L.line(sect + [sect[0]], (230, 230, 230), 3, alpha=int(200 * k))
    # кольцо отсчёта
    R = 420
    u = clamp(c.t / max(0.1, c.dur))
    L.arc((cx, cy), R, -90, -90 + 360 * (1 - u), WHITE, 6, glow=th.neon, gw=22)
    for i in range(60):
        a = math.radians(i * 6 - 90)
        r0 = R + (16 if i % 5 else 30)
        L.line([(cx + math.cos(a) * (R + 6), cy + math.sin(a) * (R + 6)), (cx + math.cos(a) * r0, cy + math.sin(a) * r0)],
               GREY, 2, alpha=150)
    return cam(c, 1.0, 1.08, cy=cy, hand=0.1)


# =========================================================================== #
# Сосуд, бляшка, тромб
# =========================================================================== #
def _artery(L: Layers, c, top=760, bot=1240, flow=1.0, block=0.0, plaque=1.0, crack=0.0, n=34):
    """Продольный разрез коронарной артерии. block 0..1 — тромб перекрывает просвет (x≈560)."""
    th = c.theme
    # стенки
    for y0, sgn in ((top, -1), (bot, 1)):
        L.d.rectangle((0, y0 + sgn * 70 if sgn < 0 else y0, W, y0 if sgn < 0 else y0 + 70), fill=(120, 40, 56, 255))
        for k in range(3):
            L.d.line([(0, y0 + sgn * k * 24), (W, y0 + sgn * k * 24)], fill=(255, 190, 200, 70 - k * 18), width=2)
        L.line([(0, y0), (W, y0)], WHITE, 4, glow=th.neon, gw=16)
    L.d.rectangle((0, top, W, bot), fill=(70, 10, 18, 160))
    # бляшка: жёлтый бугор на нижней стенке
    bx, bw, bh = 560, 230, 190 * plaque
    pts = catmull([(bx - bw, bot), (bx - bw * 0.5, bot - bh * 0.7), (bx, bot - bh), (bx + bw * 0.5, bot - bh * 0.75),
                   (bx + bw, bot)], 8, closed=False)
    L.d.polygon(pts + [(bx + bw, bot), (bx - bw, bot)], fill=PLAQUE + (240,))
    for i in range(14):
        x = bx - bw * 0.7 + hash01(i, 1) * bw * 1.4
        y = bot - hash01(i, 2) * bh * 0.7
        L.d.ellipse((x - 9, y - 7, x + 9, y + 7), fill=(255, 226, 150, 200))
    L.line(pts, (255, 240, 200), 4, glow=(255, 200, 80), gw=14)
    if crack > 0:   # разрыв покрышки бляшки
        cx_, cy_ = bx + 10, bot - bh * 0.98
        jag = [(cx_ - 40 * crack, cy_ + 4), (cx_ - 14 * crack, cy_ - 10 * crack), (cx_, cy_ + 22 * crack),
               (cx_ + 18 * crack, cy_ - 8 * crack), (cx_ + 44 * crack, cy_ + 6)]
        L.d.polygon(jag + [(cx_ + 20, cy_ + 50 * crack), (cx_ - 20, cy_ + 50 * crack)], fill=(90, 10, 20, 255))
        L.line(jag, (255, 120, 120), 4, glow=th.neon, gw=20)
    # эритроциты: текут слева направо; за тромбом — стоят и копятся
    stop_x = 560 - 120
    for i in range(n):
        lane = top + 40 + hash01(i, 5) * (bot - top - 80)
        sp = (180 + 140 * hash01(i, 6)) * flow
        x = (hash01(i, 7) * (W + 200) + c.T * sp) % (W + 200) - 100
        if block > 0.5 and x > stop_x:
            if hash01(i, 8) < block:       # за препятствием крови почти нет
                continue
        if block > 0.2:
            pile = stop_x - 30 - (i % 9) * 46 * (1 - 0.3 * block)
            x = lerp(x, min(x, pile), block)
        if abs(x - bx) < bw and lane > bot - bh * 1.05:
            continue
        r = 22
        tilt = c.T * 2 + i
        ry = r * (0.55 + 0.45 * abs(math.cos(tilt)))
        L.d.ellipse((x - r, lane - ry, x + r, lane + ry), fill=BLOOD + (230,), outline=(255, 150, 150, 255), width=2)
        L.d.ellipse((x - r * 0.45, lane - ry * 0.4, x + r * 0.45, lane + ry * 0.4), fill=(140, 20, 30, 200))


def s_artery(L: Layers, c):
    """Всё тихо: кровь течёт; на «лопается» покрышка бляшки трескается."""
    background(L, c)
    k = ease_out(ramp(c.since("лопается"), 0, 0.3))
    _artery(L, c, crack=k)
    if k > 0:   # брызги содержимого бляшки
        for i in range(18):
            d = (c.since("лопается")) * (120 + 160 * hash01(i, 3))
            a = -math.pi / 2 + (hash01(i, 4) - 0.5) * 2.2
            x, y = 570 + math.cos(a) * d, 1050 + math.sin(a) * d * 0.6
            L.circle((x, y), 6 + 4 * hash01(i, 5), fill=PLAQUE + (int(200 * (1 - clamp(d / 400))),), outline=None,
                     glow=(255, 200, 80), gw=14, ga=int(160 * (1 - clamp(d / 400))))
    fl = 0.5 * pulse(c.since("лопается"), 0, 0.02, 0.25)
    return cam(c, 1.0, 1.15, cx=560, cy=1000, hand=0.1, flash=fl)


def s_clot(L: Layers, c):
    """Тромбоциты слетаются на разрыв, нити фибрина, тромб наглухо закрывает просвет."""
    background(L, c)
    th = c.theme
    blk = ease_io(ramp(c.since("и тромб"), 0, 1.6))
    _artery(L, c, crack=1.0, block=blk, flow=1 - 0.85 * blk)
    # тромб растёт от разрыва вверх до верхней стенки
    cx_, base = 570, 1240 - 190
    top_y = lerp(base, 760, blk)
    gather = ease_out(ramp(c.t, 0.1, 1.6))
    if blk > 0:
        pts = catmull([(cx_ - 120, base), (cx_ - 150, lerp(base, top_y, 0.5)), (cx_ - 90, top_y), (cx_ + 80, top_y),
                       (cx_ + 140, lerp(base, top_y, 0.5)), (cx_ + 110, base)], 8)
        L.d.polygon(pts, fill=(150, 20, 30, 235))
        L.line(pts + [pts[0]], (255, 160, 160), 4, glow=th.neon, gw=18)
    # фибрин: сетка нитей
    for i in range(int(26 * max(gather * 0.4, blk))):
        x0 = cx_ - 140 + hash01(i, 1) * 280
        y0 = lerp(base, top_y, hash01(i, 2))
        x1 = cx_ - 140 + hash01(i, 3) * 280
        y1 = lerp(base, top_y, hash01(i, 4))
        L.line([(x0, y0), (x1, y1)], (255, 235, 235), 2, alpha=170, glow=th.neon, gw=6, ga=120)
    # тромбоциты: колючие диски летят к разрыву
    for i in range(36):
        u = clamp(gather * 1.4 - hash01(i, 9) * 0.6)
        sx = -80 + hash01(i, 10) * 420
        sy = 820 + hash01(i, 11) * 360
        tx = cx_ + (hash01(i, 12) - 0.5) * 220
        ty = lerp(base, top_y, hash01(i, 13)) if blk > 0 else base - hash01(i, 13) * 60
        x, y = lerp(sx, tx, ease_out(u)), lerp(sy, ty, ease_out(u))
        r = 13
        spikes = []
        for k in range(10):
            a = k / 10 * 2 * math.pi + c.T * 2 + i
            rr = r * (1.6 if k % 2 else 0.9) * (0.6 + 0.4 * u)
            spikes.append((x + math.cos(a) * rr, y + math.sin(a) * rr * 0.8))
        L.poly(spikes, fill=(235, 225, 240, 230), outline=WHITE, width=2, glow=th.neon, gw=8, ga=150)
    # «стоп» за тромбом
    if blk > 0.8:
        a = clamp((blk - 0.8) / 0.2)
        L.text((860, 1000), "×", font("cap", 160), th.cap, anchor="mm", glow=th.neon, alpha=int(255 * a))
    return cam(c, 1.05, 1.2, cx=560, cy=1000, hand=0.12 + 0.3 * blk)


# =========================================================================== #
# Сдавление и иррадиация
# =========================================================================== #
def s_press(L: Layers, c):
    """«Будто на грудь сел слон»: тиски сжимают грудь, сверху давит груз; лицо — гримаса боли."""
    background(L, c, room=True)
    th = c.theme
    e = face_expr(c, "pain")
    sq = ease_out(ramp(c.t, 0.1, 0.8))
    land = ease_out_back(ramp(c.since("будто"), 0, 0.45)) if c.at("будто") < c.shot.end else 0
    torso, _ = _body(L, c, e, hand=1.0, squash=0.4 * land)
    hx, hy = torso.anchor("heart", W / 2, 1420)
    # тиски с двух сторон
    for sx in (-1, 1):
        x = W / 2 + sx * lerp(620, 380, sq) + sx * math.sin(c.T * 30) * 3 * sq
        L.d.rectangle((x - 40 if sx > 0 else x - 200, 1250, x + 200 if sx > 0 else x + 40, 1500), fill=(26, 24, 34, 230))
        L.line([(x, 1250), (x, 1500)], WHITE, 5, glow=th.neon, gw=20)
        for k in range(3):
            ax = x - sx * (40 + k * 26)
            L.line([(ax + sx * 18, 1375 - 18), (ax, 1375), (ax + sx * 18, 1375 + 18)], th.cap, 4, glow=th.neon, gw=12,
                   ga=int(255 * sq))
    # груз сверху («5 тонн» — масса слона)
    if land > 0:
        y = lerp(300, 1110, land)
        L.d.rectangle((W / 2 - 220, y - 170, W / 2 + 220, y), fill=(30, 28, 36, 245))
        L.line([(W / 2 - 220, y - 170), (W / 2 + 220, y - 170), (W / 2 + 220, y), (W / 2 - 220, y),
                (W / 2 - 220, y - 170)], WHITE, 5, glow=th.neon, gw=22)
        L.text((W / 2, y - 85), "5 000 КГ", font("cap", 84), WHITE, anchor="mm", glow=th.neon)
    beat = beat_env(c.T, 118)
    L.g.ellipse((hx - 120, hy - 60, hx + 120, hy + 160), fill=th.neon + (int(120 * beat),))
    shake = pulse(c.since("будто"), 0.45, 0.02, 0.4) if land > 0 else 0
    return cam(c, 1.0, 1.1, cx=W / 2, cy=lerp(1050, 1180, c.u), hand=0.25 + 0.8 * shake, dy=shake * 30)


def _bolt(L, c, pts, k, seed):
    """Разряд боли вдоль ломаной pts, проявляется на долю k."""
    th = c.theme
    if k <= 0:
        return
    path = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for i in range(8):
            u = i / 8
            jx = (hash01(seed, i, int(c.T * 14)) - 0.5) * 26
            jy = (hash01(seed + 1, i, int(c.T * 14)) - 0.5) * 26
            path.append((lerp(x0, x1, u) + jx, lerp(y0, y1, u) + jy))
    path.append(pts[-1])
    n = max(2, int(len(path) * clamp(k)))
    L.line(path[:n], WHITE, 4, glow=th.neon, gw=26)


def s_radiate(L: Layers, c):
    """Схема тела: боль из сердца уходит в левую руку, челюсть, спину — по словам."""
    background(L, c)
    th = c.theme
    cx = W / 2
    # силуэт тела линиями (рентген-схема)
    head = [(cx + 120 * math.cos(a), 520 + 150 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
    L.poly(head, fill=(30, 22, 34, 200), outline=WHITE, width=4, glow=th.neon, gw=14)
    body = catmull([(cx - 60, 660), (cx - 70, 720), (cx - 300, 770), (cx - 350, 860), (cx - 380, 1200), (cx - 400, 1500),
                    (cx - 330, 1510), (cx - 290, 1200), (cx - 250, 960), (cx - 230, 1300), (cx - 220, 1700), (cx + 220, 1700),
                    (cx + 230, 1300), (cx + 250, 960), (cx + 290, 1200), (cx + 330, 1510), (cx + 400, 1500), (cx + 380, 1200),
                    (cx + 350, 860), (cx + 300, 770), (cx + 70, 720), (cx + 60, 660)], 5)
    L.poly(body, fill=(30, 22, 34, 200), outline=WHITE, width=4, glow=th.neon, gw=14)
    # позвоночник (спина) — пунктир
    for i in range(14):
        y = 760 + i * 60
        L.d.rounded_rectangle((cx - 16, y, cx + 16, y + 40), 6, fill=(60, 50, 70, 160), outline=(200, 200, 220, 120), width=2)
    hx, hy = cx + 60, 1000
    beat = beat_env(c.T, 120)
    draw_heart(L, c, hx, hy, 5.2, beat)
    arm_k = ease_out(ramp(c.since("левую руку"), 0, 0.5))
    jaw_k = ease_out(ramp(c.since("челюсть"), 0, 0.5))
    back_k = ease_out(ramp(c.since("спину"), 0, 0.5))
    # левая рука персонажа — справа на экране
    _bolt(L, c, [(hx + 40, hy - 40), (cx + 300, 800), (cx + 350, 1000), (cx + 365, 1250), (cx + 370, 1480)], arm_k, 3)
    _bolt(L, c, [(hx, hy - 60), (cx + 20, 760), (cx + 40, 640), (cx + 70, 600)], jaw_k, 7)
    _bolt(L, c, [(hx - 20, hy), (cx, 1050), (cx, 820), (cx, 1300)], back_k, 11)
    for k_, (x, y) in ((arm_k, (cx + 365, 1300)), (jaw_k, (cx + 70, 610)), (back_k, (cx, 1100))):
        if k_ > 0:
            r = 50 + 30 * math.sin(c.T * 8)
            L.g.ellipse((x - r, y - r, x + r, y + r), fill=th.neon + (int(150 * k_),))
    return cam(c, 1.0, 1.05, cy=1050, hand=0.12)


# =========================================================================== #
# Клетки, время, некроз
# =========================================================================== #
def s_cells(L: Layers, c):
    """Кардиомиоциты кирпичной кладкой: кислород пропадает, клетки сереют волной и гаснут навсегда."""
    background(L, c)
    th = c.theme
    wave = ease_io(ramp(c.t, 0.3, c.dur * 0.85)) * 1.25
    lock = ramp(c.since("не восстановятся"), 0, 0.3) if c.at("не восстановятся") < c.shot.end else 0
    cw, ch = 210, 92
    for row in range(14):
        y = 480 + row * (ch + 14)
        off = (row % 2) * cw / 2
        for col in range(-1, 6):
            x = col * (cw + 12) + off + 40
            d = clamp((wave - (x + 100) / W - hash01(row, col) * 0.15) * 4)
            beat = beat_env(c.T + hash01(row, col) * 0.05, 100) * (1 - d)
            sq = 1 - 0.05 * beat
            col_ = tuple(int(lerp(a, b, d)) for a, b in zip((190, 50, 64), DEAD))
            box = (x, y + ch * (1 - sq) / 2, x + cw * sq, y + ch - ch * (1 - sq) / 2)
            L.d.rounded_rectangle(box, 22, fill=col_ + (235,), outline=(255, 200, 210, int(220 * (1 - d) + 60)), width=3)
            for k in range(7):     # поперечная исчерченность
                xx = x + 24 + k * 26
                L.d.line([(xx, box[1] + 10), (xx, box[3] - 10)], fill=(255, 210, 220, int(70 * (1 - d) + 20)), width=2)
            nx, ny = x + cw / 2, y + ch / 2
            L.d.ellipse((nx - 16, ny - 11, nx + 16, ny + 11), fill=(90, 20, 50, int(220 * (1 - d))))
            if d > 0.95:            # трещина мёртвой клетки
                L.d.line([(x + 40, y + 20), (x + 90, y + 50), (x + 70, y + 80)], fill=(40, 36, 40, 200), width=3)
            elif d < 0.3 and hash01(row, col, 5) > 0.6:   # пузырьки кислорода
                ox = x + (c.T * 60 + hash01(row, col) * cw) % cw
                L.circle((ox, y - 7), 7, fill=None, outline=(200, 230, 255), width=2, glow=(120, 180, 255), gw=8, ga=150)
    if lock > 0:
        cx, cy = W / 2, 1100
        L.d.rounded_rectangle((cx - 150, cy - 40, cx + 150, cy + 200), 26, fill=(10, 8, 12, int(235 * lock)))
        L.arc((cx, cy - 40), 100, 180, 360, WHITE, 14, glow=th.neon, gw=30)
        L.line([(cx - 150, cy - 40), (cx + 150, cy - 40), (cx + 150, cy + 200), (cx - 150, cy + 200), (cx - 150, cy - 40)],
               WHITE, 6, glow=th.neon, gw=24)
        L.text((cx, cy + 80), "×", font("cap", 150), th.cap, anchor="mm", glow=th.neon)
    return cam(c, 1.0, 1.08, cy=1100, hand=0.08)


def s_clock(L: Layers, c):
    """«Время — это мышца»: стрелка идёт, и за ней гаснут сегменты сердечной мышцы по кругу."""
    background(L, c)
    th = c.theme
    cx, cy = W / 2, 1020
    swe = c.t / max(0.1, c.dur) * 300
    R0, R1 = 300, 440
    for i in range(48):
        a0 = i * 7.5 - 90
        dead = (a0 + 90) < swe
        col = DEAD if dead else (200, 46, 60)
        pts = []
        for a in np.linspace(a0 + 0.8, a0 + 6.7, 6):
            pts.append((cx + math.cos(math.radians(a)) * R1, cy + math.sin(math.radians(a)) * R1))
        for a in np.linspace(a0 + 6.7, a0 + 0.8, 6):
            pts.append((cx + math.cos(math.radians(a)) * R0, cy + math.sin(math.radians(a)) * R0))
        beat = 0 if dead else beat_env(c.T, 100)
        L.d.polygon(pts, fill=col + (int(220 + 30 * beat),))
        if not dead:
            L.g.polygon(pts, fill=th.neon + (int(60 + 80 * beat),))
    L.circle((cx, cy), 280, fill=(14, 10, 16, 240), outline=WHITE, width=5, glow=th.neon, gw=18)
    for i in range(12):
        a = math.radians(i * 30 - 90)
        L.line([(cx + math.cos(a) * 240, cy + math.sin(a) * 240), (cx + math.cos(a) * 270, cy + math.sin(a) * 270)],
               WHITE, 5)
    a = math.radians(swe - 90)
    L.line([(cx, cy), (cx + math.cos(a) * 250, cy + math.sin(a) * 250)], th.cap, 8, glow=th.neon, gw=24)
    a2 = math.radians(swe / 12 - 90 + 300)
    L.line([(cx, cy), (cx + math.cos(a2) * 170, cy + math.sin(a2) * 170)], WHITE, 10)
    L.circle((cx, cy), 14, fill=th.cap, outline=WHITE, width=3)
    return cam(c, 1.0, 1.1, cy=cy, hand=0.08)


def s_necro(L: Layers, c):
    """Разрез левого желудочка: мёртвая зона растёт от внутренней стенки наружу с каждой минутой."""
    background(L, c)
    th = c.theme
    cx, cy = W / 2, 1020
    beat = beat_env(c.T, 104)
    k = 1 + 0.04 * beat
    R0, R1 = 210 * k, 400 * k
    grow = ease_io(ramp(c.t, 0.2, c.dur * 0.9))
    for i in range(120):
        a0 = i * 3
        da = abs(((a0 - 120) + 180) % 360 - 180)        # мёртвый клин вокруг 120°
        span = 70 + 30 * grow
        depth = grow * clamp(1 - da / span) if da < span else 0
        rd = lerp(R0, R1, depth)
        for r_a, r_b, col in ((R0, rd, DEAD), (rd, R1, (196, 44, 58))):
            if r_b - r_a < 1:
                continue
            pts = [(cx + math.cos(math.radians(a)) * r_b, cy + math.sin(math.radians(a)) * r_b) for a in (a0, a0 + 3.2)]
            pts += [(cx + math.cos(math.radians(a)) * r_a, cy + math.sin(math.radians(a)) * r_a) for a in (a0 + 3.2, a0)]
            L.d.polygon(pts, fill=col + (235,))
    L.circle((cx, cy), R1, fill=None, outline=WHITE, width=5, glow=th.neon, gw=20)
    L.circle((cx, cy), R0, fill=(40, 6, 12, 220), outline=WHITE, width=4, glow=th.neon, gw=14)
    # перекрытая артерия на поверхности
    ax, ay = cx + math.cos(math.radians(120)) * (R1 + 30), cy + math.sin(math.radians(120)) * (R1 + 30)
    L.circle((ax, ay), 34, fill=(150, 20, 30), outline=WHITE, width=4, glow=th.neon, gw=16)
    L.text((ax, ay), "×", font("cap", 60), WHITE, anchor="mm")
    return cam(c, 1.0, 1.1, cy=cy, hand=0.1)


# =========================================================================== #
# Звонок
# =========================================================================== #
def s_call(L: Layers, c):
    """Телефон: набирается 103, кнопка вызова пульсирует; на «Сейчас» — вызов пошёл."""
    background(L, c)
    th = c.theme
    cx, cy = W / 2, 1060
    pw, ph = 470, 900
    L.d.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), 60, fill=(12, 10, 16, 250))
    L.d.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), 60, outline=(255, 255, 255, 255), width=6)
    L.g.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), 60, outline=th.neon + (255,), width=20)
    num = "103"
    n = int(clamp(c.t / 0.9) * len(num) + 0.999) if c.t > 0.05 else 0
    L.text((cx, cy - 260), num[:n], font("cap", 150), WHITE, anchor="mm", glow=th.neon)
    L.text((cx, cy - 160), "СКОРАЯ ПОМОЩЬ · 112", font("mono", 30), GREY, anchor="mm")
    keys = "123456789*0#"
    for i, ch in enumerate(keys):
        x = cx + (i % 3 - 1) * 120
        y = cy - 50 + (i // 3) * 100
        hit = num[:n].endswith(ch) and ch in num and 0 < c.t < 1.2
        L.circle((x, y), 40, fill=(40, 34, 50) if not hit else th.neon, outline=(220, 220, 230), width=2)
        L.text((x, y), ch, font("cap", 44), WHITE, anchor="mm")
    go = c.at("сейчас.") if True else 0
    calling = c.T >= go
    bp = 0.5 + 0.5 * math.sin(c.T * (14 if calling else 6))
    r = 60 + 8 * bp
    L.circle((cx, cy + 370), r, fill=(40, 200, 90), outline=WHITE, width=4, glow=(60, 255, 120), gw=30, ga=int(150 + 100 * bp))
    L.line([(cx - 22, cy + 360), (cx - 8, cy + 380), (cx + 22, cy + 352)], WHITE, 7)
    if calling:
        for k in range(3):
            rr = 80 + ((c.T - go) * 300 + k * 90) % 260
            L.circle((cx, cy + 370), rr, fill=None, outline=(80, 255, 140), width=3, glow=(60, 255, 120), gw=12,
                     ga=int(200 * (1 - (rr - 80) / 260)))
    fl = 0.45 * pulse(c.T, go, 0.02, 0.3)
    return cam(c, 1.0, 1.1, cy=cy, hand=0.1, flash=fl)


SCENES3 = {name[2:]: fn for name, fn in list(globals().items()) if name.startswith("s_") and callable(fn)}
