"""Детали лиц: глаза, брови, рты, капли, прищепка, кисти рук."""
from __future__ import annotations

import math

from gfx import *  # noqa: F401,F403


# --------------------------------------------------------------------------- #
# Лица: глаза, брови, рты
# --------------------------------------------------------------------------- #
def blink(t, seed):
    ph = (t + seed * 1.37) % 3.9
    return ph < 0.13


def draw_eye(cr, kind, x, y, s, look, t, side, lashes=False, seed=0):
    """side: -1 левый глаз, +1 правый (на экране)."""
    lx, ly = look
    if kind in ("open", "wide", "sparkle", "puppy", "sly", "half", "angry") and blink(t, seed):
        kind = "closed"
    if kind == "peek":
        kind = "closed" if side < 0 else "peekopen"
    if kind == "closed":
        cr.new_path()
        cr.arc(x, y - 6 * s, 12 * s, 0.18 * math.pi, 0.82 * math.pi)
        stroke(cr, INK, 3.6 * s)
        if lashes:
            for k in (-1, 0, 1):
                a = math.pi / 2 + k * 0.45
                cx, cy = x + 12 * s * math.cos(a), y - 6 * s + 12 * s * math.sin(a)
                cr.move_to(cx, cy)
                cr.line_to(cx + 6 * s * math.cos(a), cy + 6 * s * math.sin(a))
                stroke(cr, INK, 2.5 * s)
        return
    if kind == "happy":
        cr.new_path()
        cr.arc(x, y + 6 * s, 12 * s, 1.15 * math.pi, 1.85 * math.pi)
        stroke(cr, INK, 4 * s)
        return
    if kind in ("squeeze", "xx"):
        k = 1.3 if kind == "xx" else 1.0
        d = -side
        cr.move_to(x - d * 11 * s * k, y - 9 * s * k)
        cr.line_to(x + d * 9 * s * k, y)
        cr.line_to(x - d * 11 * s * k, y + 9 * s * k)
        stroke(cr, INK, 4 * s)
        return
    if kind == "spiral":
        cr.new_path()
        for i in range(60):
            a = i * 0.33 + t * 9 * side
            r = i * 0.24 * s
            px, py = x + r * math.cos(a), y + r * math.sin(a)
            (cr.move_to if i == 0 else cr.line_to)(px, py)
        stroke(cr, INK, 2.6 * s)
        return
    if kind == "heart":
        pul = 1 + 0.12 * math.sin(t * 9)
        heart_path(cr, x, y, 30 * s * pul)
        paint(cr, hexc("#ff3d6e"), INK, 3 * s)
        ell(cr, x - 6 * s, y - 7 * s, 3.5 * s, 2.5 * s)
        setc(cr, WHITE)
        cr.fill()
        return
    rx, ry = 11 * s, 14 * s
    pr = 6.5 * s
    if kind == "wide":
        rx, ry, pr = 15 * s, 19 * s, 3.8 * s
    elif kind in ("sparkle", "puppy"):
        rx, ry, pr = 13 * s, 16 * s, 9.5 * s
    ell(cr, x, y, rx, ry)
    paint(cr, WHITE, INK, 3.2 * s)
    px, py = x + lx * (rx - pr - 2 * s), y + ly * (ry - pr - 2 * s)
    ell(cr, px, py, pr, pr)
    setc(cr, INK)
    cr.fill()
    ell(cr, px - pr * 0.35, py - pr * 0.4, pr * 0.32, pr * 0.32)
    setc(cr, WHITE)
    cr.fill()
    if kind in ("sparkle", "puppy"):
        ell(cr, px + pr * 0.35, py + pr * 0.35, pr * 0.18, pr * 0.18)
        setc(cr, WHITE)
        cr.fill()
        if kind == "puppy":
            cr.new_path()
            cr.arc(x, y + 2 * s, rx * 0.95, 0.2 * math.pi, 0.8 * math.pi)
            stroke(cr, hexc("#9fe0ff"), 2.4 * s)
    # веки
    lid = {"sly": 0.5, "half": 0.55, "peekopen": 0.45, "angry": 0.35}.get(kind)
    if lid:
        cr.save()
        ell(cr, x, y, rx, ry)
        cr.clip()
        cr.new_path()
        ly0 = y - ry + 2 * ry * lid
        if kind == "angry":
            xin, xout = x - side * rx, x + side * rx
            yin, yout = ly0 + 6 * s, ly0 - 6 * s
            left, right = ((xin, yin), (xout, yout)) if xin < xout else ((xout, yout), (xin, yin))
            cr.move_to(x - rx - 3, y - ry - 3)
            cr.line_to(x + rx + 3, y - ry - 3)
            cr.line_to(right[0] + 3, right[1])
            cr.line_to(left[0] - 3, left[1])
            cr.close_path()
        else:
            cr.rectangle(x - rx - 3, y - ry - 3, 2 * rx + 6, ly0 - (y - ry - 3))
        setc(cr, f_lid_color[0])
        cr.fill_preserve()
        stroke(cr, INK, 3 * s)
        cr.restore()
        ell(cr, x, y, rx, ry)
        paint(cr, None, INK, 3.2 * s)
    if lashes:
        for k in (0, 1):
            a = -math.pi / 2 + side * (0.6 + k * 0.35)
            cx, cy = x + rx * math.cos(a), y + ry * math.sin(a)
            cr.move_to(cx, cy)
            cr.line_to(cx + 7 * s * math.cos(a), cy + 7 * s * math.sin(a))
            stroke(cr, INK, 2.5 * s)


f_lid_color = [SKIN_W]


def draw_brow(cr, x, y, s, raise_, side, worry=0.0, thick=4.0, color=INK, asym=0.0):
    """raise_: +1 удивление, -1 злость (внутренний край вниз); worry: внутренний край вверх."""
    up = raise_ * 7 * s + asym * side * 6 * s
    xi, xo = x - side * 13 * s, x + side * 13 * s     # внутренний край ближе к центру лица
    yi = yo = y - up
    if raise_ < 0:
        yi += 9 * s * -raise_
        yo -= 4 * s * -raise_
    if worry:
        yi -= 9 * s * worry
        yo += 5 * s * worry
    cr.move_to(xi, yi)
    cr.curve_to(xi + side * 8 * s, yi - 5 * s, xo - side * 8 * s, yo - 5 * s, xo, yo)
    stroke(cr, color, thick * s)


def draw_mouth(cr, kind, x, y, s, talk, t):
    talking = talk > 0.06
    tk = clamp(talk * 1.4)
    if talking and kind in ("sleep", "flat", "smile", "smug", "hmm", "cat", "pout", "o_small", "wavy",
                            "sly", "down", "puff", "wobble", "whistle", "snore", "sleep_big"):
        kind = "talk_smile" if kind in ("smile", "smug", "cat", "sly") else "talk"
    if talking and kind == "grin":
        kind = "talk_smile"
    if talking and kind == "grit":
        kind = "grit_open"
    if talking and kind == "bigsmile":
        kind = "bigsmile_talk"

    if kind == "sleep":
        b = 1 + 0.25 * math.sin(t * 1.6)
        ell(cr, x, y, 5 * s, 4.5 * s * b)
        paint(cr, hexc("#7a2a3a"), INK, 2.5 * s)
    elif kind in ("sleep_big", "snore"):
        b = 0.6 + 0.4 * abs(math.sin(t * (1.8 if kind == "snore" else 2.6)))
        ell(cr, x, y, 10 * s, 10 * s * b)
        paint(cr, hexc("#7a2a3a"), INK, 3 * s)
    elif kind == "flat":
        cr.move_to(x - 13 * s, y)
        cr.line_to(x + 13 * s, y)
        stroke(cr, INK, 3.5 * s)
    elif kind == "smile":
        cr.new_path()
        cr.arc(x, y - 10 * s, 15 * s, 0.2 * math.pi, 0.8 * math.pi)
        stroke(cr, INK, 3.6 * s)
    elif kind == "down":
        cr.new_path()
        cr.arc(x, y + 12 * s, 13 * s, 1.2 * math.pi, 1.8 * math.pi)
        stroke(cr, INK, 3.6 * s)
    elif kind == "pout":
        cr.new_path()
        cr.arc(x, y + 6 * s, 7 * s, 1.15 * math.pi, 1.85 * math.pi)
        stroke(cr, INK, 3.4 * s)
    elif kind == "cat":
        cr.new_path()
        cr.arc(x - 6 * s, y - 2 * s, 6 * s, 0.05 * math.pi, 0.95 * math.pi)
        cr.new_sub_path()
        cr.arc(x + 6 * s, y - 2 * s, 6 * s, 0.05 * math.pi, 0.95 * math.pi)
        stroke(cr, INK, 3.4 * s)
    elif kind == "smug" or kind == "sly":
        cr.move_to(x - 16 * s, y + 2 * s)
        cr.curve_to(x - 4 * s, y + 6 * s, x + 8 * s, y + 2 * s, x + 17 * s, y - 8 * s)
        stroke(cr, INK, 3.6 * s)
        cr.move_to(x + 14 * s, y - 11 * s)
        cr.line_to(x + 19 * s, y - 5 * s)
        stroke(cr, INK, 2.5 * s)
    elif kind == "hmm":
        cr.move_to(x - 4 * s, y + 2 * s)
        cr.line_to(x + 12 * s, y - 2 * s)
        stroke(cr, INK, 3.5 * s)
    elif kind == "wavy":
        cr.new_path()
        for i in range(21):
            px = x - 16 * s + i * 1.6 * s
            py = y + 3.2 * s * math.sin(i * 0.95 + t * 6)
            (cr.move_to if i == 0 else cr.line_to)(px, py)
        stroke(cr, INK, 3.4 * s)
    elif kind == "wobble":
        cr.new_path()
        for i in range(9):
            px = x - 14 * s + i * 3.5 * s
            py = y + (3 * s if i % 2 else -3 * s) + math.sin(t * 30) * s
            (cr.move_to if i == 0 else cr.line_to)(px, py)
        stroke(cr, INK, 3.2 * s)
    elif kind in ("o", "o_small", "whistle"):
        r = {"o": (9, 12), "o_small": (5, 5), "whistle": (5, 6)}[kind]
        ell(cr, x, y, r[0] * s, r[1] * s)
        paint(cr, hexc("#7a2a3a"), INK, 3 * s)
    elif kind == "cough":
        k = 0.6 + 0.4 * abs(math.sin(t * 11))
        ell(cr, x, y, 13 * s, 11 * s * k, 0.2)
        paint(cr, hexc("#7a2a3a"), INK, 3 * s)
    elif kind == "puff":
        cr.move_to(x - 7 * s, y)
        cr.line_to(x + 7 * s, y)
        stroke(cr, INK, 3.5 * s)
    elif kind in ("grin", "talk_smile", "bigsmile", "bigsmile_talk"):
        dep = {"grin": 12, "talk_smile": 8 + 12 * tk, "bigsmile": 20, "bigsmile_talk": 14 + 10 * tk}[kind]
        wid = 20 if kind in ("grin", "talk_smile") else 24
        cr.new_path()
        cr.move_to(x - wid * s, y - 4 * s)
        cr.curve_to(x - wid * 0.6 * s, y - 2 * s, x + wid * 0.6 * s, y - 2 * s, x + wid * s, y - 4 * s)
        cr.curve_to(x + wid * 0.7 * s, y + dep * s, x - wid * 0.7 * s, y + dep * s, x - wid * s, y - 4 * s)
        cr.close_path()
        paint(cr, hexc("#8e2b3e"), INK, 3.2 * s)
        if dep > 10:
            ell(cr, x, y + dep * 0.55 * s, wid * 0.45 * s, dep * 0.28 * s)
            setc(cr, hexc("#ff7d93"))
            cr.fill()
        cr.rectangle(x - wid * 0.7 * s, y - 3.5 * s, wid * 1.4 * s, 4.5 * s)
        setc(cr, WHITE)
        cr.fill()
    elif kind == "smack":
        # причмокивание: губы то сжимаются, то раскрываются, язык облизывает губы
        k = abs(math.sin(t * 8.5))
        if k > 0.45:
            ell(cr, x, y, 9 * s, 7 * s * k)
            paint(cr, hexc("#8e2b3e"), INK, 3 * s)
        else:
            cr.move_to(x - 9 * s, y)
            cr.curve_to(x - 3 * s, y - 4 * s, x + 3 * s, y - 4 * s, x + 9 * s, y)
            stroke(cr, INK, 3.4 * s)
        tx = x + 12 * s * math.sin(t * 4.2)
        ell(cr, tx, y + 4 * s, 8 * s, 6 * s)
        paint(cr, hexc("#ff7d93"), INK, 2.4 * s)
        cr.move_to(tx, y + 1 * s)
        cr.line_to(tx, y + 7 * s)
        stroke(cr, hexc("#d9536b"), 1.6 * s)
    elif kind == "talk":
        h = 3 + 13 * tk
        ell(cr, x, y + h * 0.3 * s, (11 + 3 * tk) * s, h * s)
        paint(cr, hexc("#8e2b3e"), INK, 3 * s)
        if h > 8:
            ell(cr, x, y + h * 0.9 * s, 6 * s, 3 * s)
            setc(cr, hexc("#ff7d93"))
            cr.fill()
    elif kind == "scream":
        k = 0.85 + 0.25 * tk + 0.05 * math.sin(t * 25)
        ell(cr, x, y + 8 * s, 24 * s * k, 30 * s * k)
        paint(cr, hexc("#6d1d2c"), INK, 3.6 * s)
        ell(cr, x, y + 26 * s * k, 14 * s * k, 8 * s * k)
        setc(cr, hexc("#ff7d93"))
        cr.fill()
        cr.rectangle(x - 15 * s * k, y - 18 * s * k, 30 * s * k, 7 * s)
        setc(cr, WHITE)
        cr.fill()
        ell(cr, x, y - 4 * s * k, 3 * s, 5 * s)
        setc(cr, hexc("#ff7d93"))
        cr.fill()
    elif kind in ("grit", "grit_open"):
        h = 15 if kind == "grit" else 15 + 10 * tk
        rrect(cr, x - 20 * s, y - h / 2 * s, 40 * s, h * s, 6 * s)
        paint(cr, WHITE, INK, 3 * s)
        if kind == "grit_open":
            cr.rectangle(x - 18 * s, y - 1.5 * s, 36 * s, 3 * s)
            setc(cr, hexc("#6d1d2c"))
            cr.fill()
        for i in (-1, 0, 1):
            cr.move_to(x + i * 10 * s, y - h / 2 * s)
            cr.line_to(x + i * 10 * s, y + h / 2 * s)
            stroke(cr, INK, 2 * s)


def draw_drop(cr, x, y, s, c=hexc("#9fdcff")):
    cr.move_to(x, y - 12 * s)
    cr.curve_to(x + 9 * s, y, x + 7 * s, y + 9 * s, x, y + 9 * s)
    cr.curve_to(x - 7 * s, y + 9 * s, x - 9 * s, y, x, y - 12 * s)
    cr.close_path()
    paint(cr, c, INK, 2.5 * s)


def draw_pin(cr, x, y, rot):
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    rrect(cr, -30, -7, 60, 14, 5)
    paint(cr, hexc("#e6b36a"), INK, 3)
    rrect(cr, -30, -2, 60, 4, 2)
    paint(cr, hexc("#c08c47"), None, 0)
    ell(cr, 6, 0, 8, 9)
    paint(cr, hexc("#c7ccd6"), INK, 2.5)
    cr.restore()


def draw_hand(cr, x, y, s=1.0, rot=0.0, c=SKIN_W):
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    ell(cr, 0, 0, 17 * s, 15 * s)
    paint(cr, c, INK, 3.4)
    for k in (-1, 0, 1):
        cr.move_to(k * 7 * s, -14 * s)
        cr.line_to(k * 7 * s, -6 * s)
        stroke(cr, INK, 2.2)
    cr.restore()


