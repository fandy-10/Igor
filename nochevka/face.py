"""
Головы персонажей анфас: глаза-«пуговицы» с точкой-зрачком, нос-крючок, рты, брови,
румянец, пот, слёзы, позеленение от тошноты, коричневые следы вокруг рта.

head(cr, who, x, y, s, ex, t, talk): who = "N" (я) или "F" (друг), ex — выражение (dict):
  eyes   open|closed|wide|tiny|happy|squeeze|half|heart|sparkle|spiral|sleepy
  look   (lx, ly) -1..1, куда смотрят зрачки
  brow   (raise, worry): raise +1 удивление, -1 злость; worry +1 «домиком»
  mouth  flat|smile|frown|o|talk|chew|gag|scream|grin|smack|bite|wavy|creepy|sleep|drool|yum
  sick   0..1 позеленение, blush 0..1, sweat 0..1, tears 0..1, smear 0..1 (вокруг рта)
  tilt   наклон головы (рад), cheeks 0..1 надутые щёки
"""
from __future__ import annotations

import math

from gfx import *  # noqa: F401,F403

DEF = dict(eyes="open", look=(0.0, 0.0), brow=(0.0, 0.0), mouth="flat", sick=0.0, blush=0.35, sweat=0.0,
           tears=0.0, smear=0.0, tilt=0.0, cheeks=0.0, steam=0.0)

CALM = ("flat", "smile", "frown", "o", "wavy", "sleep", "yum", "drool")


def X(**kw):
    e = dict(DEF)
    e.update(kw)
    return e


def blink(t, seed):
    ph = (t + seed * 1.37) % 3.7
    return ph < 0.12


# --------------------------------------------------------------------------- #
# Детали
# --------------------------------------------------------------------------- #
def eye(cr, kind, x, y, look, t, side, seed, lw, glasses=False):
    lx, ly = look
    if kind in ("open", "wide", "half", "sparkle") and blink(t, seed):
        kind = "closed"
    if kind in ("closed", "sleepy"):
        cr.new_path()
        if kind == "closed":
            cr.arc(x, y - 8, 20, 0.15 * math.pi, 0.85 * math.pi)
        else:
            cr.move_to(x - 20, y + 4)
            cr.curve_to(x - 8, y + 10, x + 8, y + 10, x + 20, y + 4)
        stroke(cr, INK, lw)
        return
    if kind == "happy":
        cr.new_path()
        cr.arc(x, y + 10, 19, 1.15 * math.pi, 1.85 * math.pi)
        stroke(cr, INK, lw * 1.1)
        return
    if kind == "squeeze":
        d = -side
        cr.new_path()
        cr.move_to(x - d * 18, y - 14)
        cr.line_to(x + d * 14, y)
        cr.line_to(x - d * 18, y + 14)
        stroke(cr, INK, lw * 1.1)
        return
    if kind == "heart":
        pul = 1 + 0.12 * math.sin(t * 10)
        heart_path(cr, x, y, 58 * pul)
        paint(cr, hexc("#ff3d6e"), INK, lw * 0.8)
        ell(cr, x - 10, y - 12, 6, 4)
        fill(cr, WHITE)
        return
    if kind == "spiral":
        ell(cr, x, y, 25, 29)
        paint(cr, WHITE, INK, lw * 0.8)
        cr.new_path()
        for i in range(50):
            a = i * 0.36 + t * 8 * side
            r = i * 0.42
            (cr.move_to if i == 0 else cr.line_to)(x + r * math.cos(a), y + r * math.sin(a))
        stroke(cr, INK, lw * 0.55)
        return
    rx, ry, pr = 25, 29, 7.5
    if kind == "wide":
        rx, ry, pr = 31, 36, 5.5
    elif kind == "tiny":
        rx, ry, pr = 25, 29, 3.5
    elif kind == "sparkle":
        rx, ry, pr = 27, 31, 13
    wellipse(cr, x, y, rx, ry, seed=seed, amp=0.8, n=20)
    paint(cr, WHITE, INK, lw * 0.85)
    px, py = x + lx * (rx - pr - 5), y + ly * (ry - pr - 5)
    ell(cr, px, py, pr, pr)
    fill(cr, INK)
    if kind == "sparkle":
        ell(cr, px - 4, py - 5, 4.5, 4.5)
        fill(cr, WHITE)
        ell(cr, px + 4, py + 4, 2.2, 2.2)
        fill(cr, WHITE)
    if kind == "half":
        cr.save()
        ell(cr, x, y, rx, ry)
        cr.clip()
        cr.rectangle(x - rx - 4, y - ry - 4, 2 * rx + 8, ry * 0.95)
        fill(cr, CUR["skin"])
        cr.move_to(x - rx, y - ry * 0.12)
        cr.line_to(x + rx, y - ry * 0.12)
        stroke(cr, INK, lw * 0.8)
        cr.restore()
        ell(cr, x, y, rx, ry)
        paint(cr, None, INK, lw * 0.85)


CUR = {"skin": SKIN_N}


def brow(cr, x, y, raise_, worry, side, lw, c=INK):
    up = raise_ * 12
    xi, xo = x - side * 20, x + side * 20
    yi = yo = y - up
    if raise_ < 0:
        yi += 14 * -raise_
        yo -= 5 * -raise_
    if worry:
        yi -= 14 * worry
        yo += 7 * worry
    cr.new_path()
    cr.move_to(xi, yi)
    cr.curve_to(xi + side * 12, yi - 7, xo - side * 12, yo - 7, xo, yo)
    stroke(cr, c, lw * 1.25)


def nose(cr, x, y, lw, big=False):
    k = 1.25 if big else 1.0
    cr.new_path()
    cr.move_to(x - 2 * k, y - 18 * k)
    cr.curve_to(x + 2 * k, y - 4 * k, x + 18 * k, y + 6 * k, x + 8 * k, y + 14 * k)
    cr.curve_to(x + 2 * k, y + 18 * k, x - 6 * k, y + 14 * k, x - 6 * k, y + 10 * k)
    stroke(cr, INK, lw * 0.85)


def drop(cr, x, y, s, c=SWEAT, lw=3.0):
    cr.new_path()
    cr.move_to(x, y - 14 * s)
    cr.curve_to(x + 10 * s, y, x + 8 * s, y + 10 * s, x, y + 10 * s)
    cr.curve_to(x - 8 * s, y + 10 * s, x - 10 * s, y, x, y - 14 * s)
    cr.close_path()
    paint(cr, c, INK, lw)


def mouth(cr, kind, x, y, talk, t, lw):
    tk = clamp(talk * 1.4)
    if talk > 0.06:
        if kind in CALM:
            kind = "talk_smile" if kind in ("smile", "yum") else "talk"
        elif kind == "grin":
            kind = "talk_smile"
        elif kind == "creepy":
            kind = "creepy_talk"
        elif kind == "chew":
            kind = "talk"
    if kind == "sleep":
        b = 1 + 0.25 * math.sin(t * 1.6)
        ell(cr, x, y, 7, 6 * b)
        paint(cr, MOUTH, INK, lw * 0.7)
    elif kind == "drool":
        cr.new_path()
        cr.arc(x, y - 10, 16, 0.2 * math.pi, 0.8 * math.pi)
        stroke(cr, INK, lw * 0.8)
        dl = 14 + 8 * math.sin(t * 1.3)
        cr.new_path()
        cr.move_to(x + 10, y + 3)
        cr.curve_to(x + 12, y + dl * 0.5, x + 8, y + dl, x + 12, y + dl + 4)
        stroke(cr, hexc("#bfe8ff"), lw * 0.9)
    elif kind == "flat":
        cr.new_path()
        cr.move_to(x - 18, y)
        cr.line_to(x + 18, y)
        stroke(cr, INK, lw * 0.9)
    elif kind in ("smile", "yum"):
        cr.new_path()
        cr.arc(x, y - 14, 22, 0.2 * math.pi, 0.8 * math.pi)
        stroke(cr, INK, lw * 0.9)
        if kind == "yum":     # язык облизывает губу
            tx = x + 10 * math.sin(t * 5)
            ell(cr, tx, y + 6, 10, 7)
            paint(cr, TONGUE, INK, lw * 0.6)
    elif kind == "frown":
        cr.new_path()
        cr.arc(x, y + 16, 18, 1.2 * math.pi, 1.8 * math.pi)
        stroke(cr, INK, lw * 0.9)
    elif kind == "o":
        ell(cr, x, y + 4, 11, 14)
        paint(cr, MOUTH, INK, lw * 0.8)
    elif kind == "wavy":
        cr.new_path()
        for i in range(17):
            px = x - 20 + i * 2.5
            py = y + 4 * math.sin(i * 1.1 + t * 7)
            (cr.move_to if i == 0 else cr.line_to)(px, py)
        stroke(cr, INK, lw * 0.85)
    elif kind == "talk":
        h = 4 + 20 * tk
        ell(cr, x, y + h * 0.3, 15 + 4 * tk, h)
        paint(cr, MOUTH, INK, lw * 0.8)
        if h > 11:
            ell(cr, x, y + h * 0.95, 8, 4)
            fill(cr, TONGUE)
    elif kind in ("talk_smile", "grin"):
        dep = 12 + 16 * tk if kind == "talk_smile" else 22
        wid = 28
        cr.new_path()
        cr.move_to(x - wid, y - 6)
        cr.curve_to(x - wid * 0.6, y - 3, x + wid * 0.6, y - 3, x + wid, y - 6)
        cr.curve_to(x + wid * 0.7, y + dep, x - wid * 0.7, y + dep, x - wid, y - 6)
        cr.close_path()
        paint(cr, MOUTH, INK, lw * 0.8)
        if dep > 14:
            ell(cr, x, y + dep * 0.55, wid * 0.42, dep * 0.25)
            fill(cr, TONGUE)
        cr.rectangle(x - wid * 0.68, y - 5, wid * 1.36, 6)
        fill(cr, WHITE)
    elif kind == "chew":
        # закрытый рот ходит из стороны в сторону, губы сжаты
        ph = math.sin(t * 11)
        cr.new_path()
        cr.move_to(x - 16 + 5 * ph, y + 2 * ph)
        cr.curve_to(x - 6, y - 6 - 3 * ph, x + 6, y + 6 + 3 * ph, x + 16 + 5 * ph, y - 2 * ph)
        stroke(cr, INK, lw)
    elif kind == "gag":
        # сжатые губы-волна, рот вот-вот откроется
        cr.new_path()
        for i in range(11):
            px = x - 16 + i * 3.2
            py = y + (4 if i % 2 else -4) + 1.5 * math.sin(t * 30)
            (cr.move_to if i == 0 else cr.line_to)(px, py)
        stroke(cr, INK, lw * 0.9)
    elif kind == "scream":
        k = 0.85 + 0.25 * tk + 0.05 * math.sin(t * 25)
        ell(cr, x, y + 12, 30 * k, 38 * k)
        paint(cr, hexc("#5e1726"), INK, lw * 0.9)
        ell(cr, x, y + 34 * k, 18 * k, 10 * k)
        fill(cr, TONGUE)
        cr.rectangle(x - 18 * k, y - 22 * k, 36 * k, 8)
        fill(cr, WHITE)
    elif kind == "bite":
        open_ = 0.5 + 0.5 * abs(math.sin(t * 3))
        h = 18 + 22 * open_
        ell(cr, x, y + 4, 32, h)
        paint(cr, hexc("#5e1726"), INK, lw * 0.9)
        cr.save()
        ell(cr, x, y + 4, 32, h)
        cr.clip()
        for row, yy in ((0, y + 4 - h), (1, y + 4 + h - 9)):
            for i in range(5):
                cr.rectangle(x - 26 + i * 11, yy, 9, 9)
        fill(cr, WHITE)
        cr.restore()
    elif kind == "smack":
        k = abs(math.sin(t * 8.5))
        if k > 0.45:
            ell(cr, x, y, 13, 10 * k)
            paint(cr, MOUTH, INK, lw * 0.8)
        else:
            cr.new_path()
            cr.move_to(x - 14, y)
            cr.curve_to(x - 4, y - 6, x + 4, y - 6, x + 14, y)
            stroke(cr, INK, lw * 0.9)
        tx = x + 16 * math.sin(t * 4.2)
        ell(cr, tx, y + 6, 11, 8)
        paint(cr, TONGUE, INK, lw * 0.6)
    elif kind in ("creepy", "creepy_talk"):
        dep = 26 + (14 * tk if kind == "creepy_talk" else 4 * math.sin(t * 3))
        wid = 44
        cr.new_path()
        cr.move_to(x - wid, y - 12)
        cr.curve_to(x - wid * 0.5, y - 2, x + wid * 0.5, y - 2, x + wid, y - 12)
        cr.curve_to(x + wid * 0.8, y + dep, x - wid * 0.8, y + dep, x - wid, y - 12)
        cr.close_path()
        paint(cr, hexc("#3d0f18"), INK, lw * 0.9)
        cr.save()
        cr.move_to(x - wid, y - 12)
        cr.curve_to(x - wid * 0.5, y - 2, x + wid * 0.5, y - 2, x + wid, y - 12)
        cr.curve_to(x + wid * 0.8, y + dep, x - wid * 0.8, y + dep, x - wid, y - 12)
        cr.clip()
        for i in range(7):
            tx = x - wid + 6 + i * 12.5
            cr.rectangle(tx, y - 14, 10, 13)
        fill(cr, hexc("#e9d8a6"))
        for i in range(3):     # коричневые пятна на зубах
            ell(cr, x - 24 + i * 22, y - 6, 5, 4)
        fill(cr, POO)
        cr.restore()


def smear(cr, x, y, k, seed):
    if k <= 0:
        return
    for i in range(6):
        a = i * 1.05 + 0.3
        rr = 26 + 8 * hrand(seed + i)
        wellipse(cr, x + rr * math.cos(a), y + 6 + rr * 0.55 * math.sin(a), 7 + 5 * hrand(seed + i, 2),
                 5 + 4 * hrand(seed + i, 3), seed=seed + i, amp=1.0, n=10)
        fill(cr, alpha(POO, 0.9 * k))


def stink_lines(cr, x, y, t, k=1.0, n=3, spread=40, height=110, c=None, lw=5):
    """Зелёные волнистые «запахи», поднимаются вверх."""
    if k <= 0:
        return
    c = c or STINK
    for i in range(n):
        ph = (t * 0.7 + i / n) % 1.0
        a = math.sin(math.pi * ph) * k
        x0 = x + (i - (n - 1) / 2) * spread
        cr.new_path()
        for j in range(14):
            yy = y - ph * 40 - j * height / 14
            xx = x0 + 8 * math.sin(j * 0.7 + t * 4 + i)
            (cr.move_to if j == 0 else cr.line_to)(xx, yy)
        stroke(cr, alpha(c, a), lw)


# --------------------------------------------------------------------------- #
# Головы
# --------------------------------------------------------------------------- #
def _skin(who, sick):
    base = SKIN_N if who == "N" else SKIN_F
    return mixc(base, GREEN_SICK, sick * 0.75)


def head(cr, who, x, y, s, ex, t, talk=0.0, seed=0):
    e = dict(DEF)
    e.update(ex)
    lw = 5.2 / max(0.7, s) ** 0.35
    skin = _skin(who, e["sick"])
    CUR["skin"] = skin
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    cr.rotate(e["tilt"])
    sd = 100 + seed + (0 if who == "N" else 50)
    if who == "N":
        rx, ry = 112, 104
        # уши
        for sd_ in (-1, 1):
            wellipse(cr, sd_ * 108, 10, 20, 26, seed=sd + sd_, amp=0.8, n=14)
            paint(cr, skin, INK, lw)
        wellipse(cr, 0, 0, rx, ry, seed=sd, amp=1.1, n=30)
        paint(cr, skin, INK, lw)
    else:
        rx, ry = 104, 112
        # кудри сзади (выступают по бокам)
        for i in range(9):
            a = math.pi + i * math.pi / 8
            wellipse(cr, 100 * math.cos(a), -20 + 92 * math.sin(a), 36, 34, seed=sd + 20 + i, amp=1.0, n=14)
            paint(cr, HAIR_F, INK, lw)
        for sd_ in (-1, 1):
            wellipse(cr, sd_ * 100, 18, 18, 24, seed=sd + sd_, amp=0.8, n=14)
            paint(cr, skin, INK, lw)
        wellipse(cr, 0, 0, rx, ry, seed=sd, amp=1.1, n=30)
        paint(cr, skin, INK, lw)
    # надутые щёки
    if e["cheeks"] > 0:
        for sd_ in (-1, 1):
            wellipse(cr, sd_ * (62 + 14 * e["cheeks"]), 52, 30 + 14 * e["cheeks"], 26 + 10 * e["cheeks"],
                     seed=sd + 7 + sd_, amp=0.8, n=16)
            paint(cr, skin, INK, lw * 0.7)
    # румянец
    if e["blush"] > 0:
        for sd_ in (-1, 1):
            ell(cr, sd_ * 66, 42, 20, 11)
            fill(cr, alpha(BLUSH, 0.55 * e["blush"]))
    if who == "N":     # веснушки
        for sd_ in (-1, 1):
            for i in range(3):
                ell(cr, sd_ * (52 + i * 11), 30 + (i % 2) * 7, 2.6, 2.6)
                fill(cr, alpha(SKIN_N_D, 0.9))
    # глаза и брови
    ey = -8 if who == "N" else -12
    exs = 42 if who == "N" else 40
    for sd_ in (-1, 1):
        eye(cr, e["eyes"], sd_ * exs, ey, e["look"], t, sd_, seed=sd + 3 * sd_ + (0.3 if who == "F" else 0),
            lw=lw)
    by = ey - 46
    rz, wr = e["brow"]
    for sd_ in (-1, 1):
        brow(cr, sd_ * exs, by, rz, wr, sd_, lw, HAIR_N_D if who == "N" else HAIR_F)
    nose(cr, 2, 22 if who == "N" else 18, lw, big=(who == "F"))
    my = 62 if who == "N" else 64
    smear(cr, 0, my, e["smear"], sd + 40)
    mouth(cr, e["mouth"], 0, my, talk, t, lw)
    # волосы спереди
    if who == "N":
        cr.new_path()
        pts = [(-112, -14), (-108, -62), (-80, -96), (-30, -112), (20, -112), (70, -100), (104, -66), (112, -18),
               (96, -46), (78, -40), (64, -64), (44, -48), (26, -72), (6, -52), (-14, -74), (-34, -52), (-56, -70),
               (-74, -44), (-92, -54)]
        wpoly(cr, pts, seed=sd + 11, amp=1.0)
        paint(cr, HAIR_N, INK, lw)
        # вихор на макушке
        wb = wob(t, 3, 1.4) * 4
        wpoly(cr, [(-14, -108), (-28, -150 + wb), (-4, -132), (10, -162 + wb), (20, -110)], seed=sd + 12, amp=0.6)
        paint(cr, HAIR_N, INK, lw)
    else:
        for i in range(11):
            a = math.pi * 1.05 + i * math.pi * 0.9 / 10
            r = 96 + 10 * hrand(i, 5)
            wellipse(cr, r * math.cos(a), -18 + r * 0.92 * math.sin(a) - 10, 34, 30, seed=sd + 30 + i, amp=1.0,
                     n=14)
            paint(cr, HAIR_F, INK, lw)
        for i in range(5):    # блики кудрей
            a = math.pi * 1.25 + i * 0.32
            cr.new_path()
            cr.arc(92 * math.cos(a), -28 + 86 * math.sin(a), 12, math.pi * 1.1, math.pi * 1.6)
            stroke(cr, HAIR_F_L, lw * 0.6)
        # очки
        for sd_ in (-1, 1):
            wellipse(cr, sd_ * exs, ey, 38, 38, seed=sd + 60 + sd_, amp=0.6, n=22)
            setc(cr, hexc("#cfe6ff", 0.18))
            cr.fill_preserve()
            stroke(cr, GLASS, lw * 1.05)
            cr.new_path()
            cr.arc(sd_ * exs - 6, ey - 4, 26, math.pi * 1.15, math.pi * 1.45)
            stroke(cr, hexc("#ffffff", 0.7), lw * 0.6)
        cr.new_path()
        cr.move_to(-exs + 38, ey - 4)
        cr.curve_to(-8, ey - 14, 8, ey - 14, exs - 38, ey - 4)
        stroke(cr, GLASS, lw)
        for sd_ in (-1, 1):
            cr.new_path()
            cr.move_to(sd_ * (exs + 38), ey - 6)
            cr.line_to(sd_ * 102, ey - 10)
            stroke(cr, GLASS, lw)
    # пот, слёзы
    if e["sweat"] > 0:
        k = e["sweat"]
        yy = -70 + 30 * ((t * 0.8) % 1.0)
        drop(cr, 98, yy, 1.5 * k, lw=lw * 0.6)
        if k > 0.6:
            drop(cr, -100, yy + 26, 1.1 * k, lw=lw * 0.6)
    if e["tears"] > 0:
        for sd_ in (-1, 1):
            kk = (t * 1.2 + (0.5 if sd_ > 0 else 0)) % 1.0
            drop(cr, sd_ * (exs + 8), ey + 30 + 70 * kk, 1.1, c=alpha(SWEAT, e["tears"] * (1 - kk * 0.6)),
                 lw=lw * 0.5)
    if e["steam"] > 0:
        stink_lines(cr, 0, -120, t, e["steam"], n=3, spread=60, height=70, c=hexc("#ffffff"), lw=4)
    cr.restore()


# --------------------------------------------------------------------------- #
# Туловище анфас, кисти
# --------------------------------------------------------------------------- #
def torso(cr, who, x, y, s, t, seed=0):
    """Плечи и грудь в пижаме (для средних и крупных планов), верх — у шеи (x, y)."""
    pj, pjd = (PJ_N, PJ_N_D) if who == "N" else (PJ_F, PJ_F_D)
    skin = SKIN_N if who == "N" else SKIN_F
    lw = 5.2 / max(0.7, s) ** 0.35
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    br = 2 * math.sin(t * 1.6)
    wrect(cr, -26, -20, 52, 40, seed=seed + 1, amp=0.6, r=8)     # шея
    paint(cr, skin, INK, lw)
    pts = [(-70, 0), (-140, 30 + br), (-170, 120), (-180, 420), (180, 420), (170, 120), (140, 30 + br), (70, 0)]
    wpoly(cr, pts, seed=seed + 2, amp=1.0)
    paint(cr, pj, INK, lw)
    if who == "F":      # полоски
        cr.save()
        wpoly(cr, pts, seed=seed + 2, amp=1.0)
        cr.clip()
        for i in range(7):
            cr.rectangle(-200, 40 + i * 52, 400, 18)
        fill(cr, alpha(pjd, 0.55))
        cr.restore()
    else:               # звёздочки
        for i, (sx, sy) in enumerate([(-90, 120), (60, 90), (-30, 220), (100, 260), (-120, 310), (20, 340)]):
            star_path(cr, sx, sy, 14, 6, 5, rot=-math.pi / 2 + i)
            fill(cr, alpha(hexc("#fff4c7"), 0.85))
    # воротник
    for sd_ in (-1, 1):
        wpoly(cr, [(0, 18), (sd_ * 70, 0), (sd_ * 64, 46)], seed=seed + 5 + sd_, amp=0.6)
        paint(cr, pjd, INK, lw * 0.9)
    cr.restore()


def hand(cr, x, y, s=1.0, rot=0.0, who="N", sick=0.0, pinch=False, point=False, seed=0):
    skin = _skin(who, sick)
    lw = 5.0 / max(0.7, s) ** 0.35
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    cr.scale(s, s)
    if point:
        wrect(cr, -9, -70, 18, 50, seed=seed + 3, amp=0.5, r=8)
        paint(cr, skin, INK, lw)
    wellipse(cr, 0, 0, 30, 26, seed=seed, amp=0.7, n=16)
    paint(cr, skin, INK, lw)
    if not point:
        for k in (-1, 0, 1):
            cr.new_path()
            cr.move_to(k * 12, -24)
            cr.line_to(k * 12, -10)
            stroke(cr, INK, lw * 0.6)
    if pinch:
        wellipse(cr, -22, -14, 12, 10, seed=seed + 1, amp=0.5, n=10)
        paint(cr, skin, INK, lw * 0.8)
    cr.restore()


def arm(cr, x0, y0, x1, y1, who="N", s=1.0, bend=0.0, seed=0):
    """Рука-трубка от плеча (x0, y0) до запястья (x1, y1), рукав пижамы."""
    pj = PJ_N if who == "N" else PJ_F
    lw = 5.0 / max(0.7, s) ** 0.35
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    cx, cy = mx + nx * bend, my + ny * bend
    wd = 26 * s
    cr.new_path()
    cr.move_to(x0, y0)
    cr.curve_to(cx, cy, cx, cy, x1, y1)
    stroke(cr, INK, wd + lw * 2)
    cr.new_path()
    cr.move_to(x0, y0)
    cr.curve_to(cx, cy, cx, cy, x1, y1)
    stroke(cr, pj, wd)
