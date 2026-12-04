"""Интерфейс поверх кадра (шкала любви, титры, карточки ночей, субтитры) и мелкие эффекты."""
from __future__ import annotations

import math

import cairo

from gfx import *  # noqa: F401,F403


def draw_stink(cr, f, x, y, amount, t):
    for i in range(3):
        cr.new_path()
        x0 = x - 40 + i * 40
        ph = t * 3 + i
        for k in range(16):
            yy = y - k * 4 - (t * 30 + i * 10) % 20
            xx = x0 + 7 * math.sin(k * 0.6 + ph)
            (cr.move_to if k == 0 else cr.line_to)(xx, yy)
        stroke(cr, alpha(GAS_D, 0.8 * amount), 4)


def draw_burst(cr, s, x, y, size, k, rot=-0.12, seed=0, col=YELLOW, txtc=RED):
    if k <= 0:
        return
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    cr.scale(k, k)
    w = max(text_w(cr, s, size) * 0.62 + 26, size * 1.2)
    cr.save()
    cr.scale(1.0, 0.62)
    star_path(cr, 0, 0, w, w * 0.78, 13, jitter=0.25, seed=seed)
    cr.restore()
    paint(cr, col, INK, 5)
    text(cr, s, 0, 0, size, txtc, INK, size * 0.18)
    cr.restore()


def draw_zzz(cr, x, y, t, scale=1.0, big=False):
    for i in range(3):
        ph = ((t * 0.45) + i / 3) % 1
        a = math.sin(math.pi * ph)
        sz = (20 + 18 * ph) * scale * (1.4 if big else 1)
        text(cr, "Z", x + ph * 60 * scale + 8 * math.sin(ph * 7), y - ph * 110 * scale, sz,
             alpha(hexc("#cfe3ff") if not big else hexc("#ffd36b"), a), alpha(INK, a))


# --------------------------------------------------------------------------- #
# Интерфейс
# --------------------------------------------------------------------------- #
METER_WORDS = [(0.12, "ЯРОСТЬ"), (0.22, "ОТВРАЩЕНИЕ"), (0.38, "ЛЮБОПЫТСТВО"), (0.55, "ПРИВЫКАНИЕ"),
               (0.75, "УДОВОЛЬСТВИЕ"), (0.95, "ЗАВИСИМОСТЬ"), (9.0, "ЛЮБОВЬ")]


def meter_word(v):
    for lim, w in METER_WORDS:
        if v < lim:
            return w
    return METER_WORDS[-1][1]


def meter_color(v):
    stops = [(0.0, hexc("#e8402a")), (0.35, hexc("#ff9a3c")), (0.6, hexc("#ffd84d")), (1.0, hexc("#ff4f9a"))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if v <= b:
            return mixc(ca, cb, (v - a) / (b - a))
    return stops[-1][1]


def draw_meter(cr, f, vis):
    if vis <= 0.01:
        return
    v = clamp(f.v["meter"])
    t = f.t
    cr.save()
    cr.push_group()
    rrect(cr, 40, 30, 640, 118, 30)
    paint(cr, hexc("#1d1428", 0.78), hexc("#ffffff", 0.25), 3)
    x0, x1, y = 128, 592, 74
    rrect(cr, x0, y - 15, x1 - x0, 30, 15)
    g = cairo.LinearGradient(x0, 0, x1, 0)
    for pos, c in [(0, "#e8402a"), (0.35, "#ff9a3c"), (0.6, "#ffd84d"), (1.0, "#ff4f9a")]:
        g.add_color_stop_rgba(pos, *hexc(c))
    cr.set_source(g)
    cr.fill_preserve()
    paint(cr, None, INK, 4)
    # иконки
    ell(cr, 88, y, 28, 28)
    paint(cr, hexc("#e8402a"), INK, 4)
    for sx in (-1, 1):
        cr.move_to(88 + sx * 16, y - 12)
        cr.line_to(88 + sx * 5, y - 6)
        stroke(cr, INK, 4)
        ell(cr, 88 + sx * 9, y + 1, 3.5, 3.5)
        setc(cr, INK)
        cr.fill()
    cr.new_path()
    cr.arc(88, y + 18, 10, 1.15 * math.pi, 1.85 * math.pi)
    stroke(cr, INK, 3.5)
    hb = 1 + 0.08 * math.sin(t * 6) * v
    heart_path(cr, 632, y + 2, 58 * hb)
    paint(cr, hexc("#ff3d6e"), INK, 4)
    # бегунок-лицо
    mx = x0 + (x1 - x0) * v
    ell(cr, mx, y, 22, 22)
    paint(cr, meter_color(v), INK, 4)
    if v < 0.3:
        for sx in (-1, 1):
            cr.move_to(mx + sx * 12, y - 9)
            cr.line_to(mx + sx * 4, y - 4)
            stroke(cr, INK, 3)
        cr.new_path()
        cr.arc(mx, y + 12, 7, 1.2 * math.pi, 1.8 * math.pi)
        stroke(cr, INK, 3)
    elif v < 0.6:
        for sx in (-1, 1):
            ell(cr, mx + sx * 7, y - 3, 2.8, 2.8)
            setc(cr, INK)
            cr.fill()
        cr.move_to(mx - 7, y + 8)
        cr.line_to(mx + 7, y + 8)
        stroke(cr, INK, 3)
    elif v < 0.9:
        for sx in (-1, 1):
            cr.new_path()
            cr.arc(mx + sx * 7, y - 1, 4, 1.15 * math.pi, 1.85 * math.pi)
            stroke(cr, INK, 2.6)
        cr.new_path()
        cr.arc(mx, y + 3, 8, 0.2 * math.pi, 0.8 * math.pi)
        stroke(cr, INK, 3)
    else:
        for sx in (-1, 1):
            heart_path(cr, mx + sx * 8, y - 2, 11)
            setc(cr, hexc("#ff2d5f"))
            cr.fill()
        cr.new_path()
        cr.arc(mx, y + 4, 8, 0.15 * math.pi, 0.85 * math.pi)
        stroke(cr, INK, 3)
    word = meter_word(v)
    text(cr, word, 360, 122, 25, meter_color(v), INK, 5)
    cr.pop_group_to_source()
    cr.paint_with_alpha(vis)
    cr.restore()


def draw_title(cr, f, ev):
    p = f.t - ev["t"]
    dur = ev.get("dur", 4.5)
    if p < 0 or p > dur:
        return
    out = 1 - clamp((p - dur + 0.45) / 0.45)
    cr.save()
    rrect(cr, 30, 190, 660, 400, 36)
    setc(cr, hexc("#140d1c", 0.72 * out * ease(p / 0.3)))
    cr.fill()
    lines = [("ЧТО ЕСЛИ…", 62, YELLOW), ("ПЕРДЕТЬ ЖЕНЕ", 70, WHITE), ("В ЛИЦО", 82, WHITE),
             ("КАЖДУЮ НОЧЬ?", 64, hexc("#a6e04a"))]
    for i, (s, size, c) in enumerate(lines):
        k = back_out((p - 0.12 * i) / 0.35) * out
        if k <= 0:
            continue
        cr.save()
        y = 255 + i * 92
        cr.translate(360, y)
        cr.scale(k, k)
        cr.rotate(-0.03 if i % 2 else 0.03)
        text(cr, s, 0, 0, size, c, INK, size * 0.2)
        cr.restore()
    cr.restore()


def draw_card(cr, f, ev):
    p = f.t - ev["t"]
    if p < 0 or p > 2.2:
        return
    k = back_out((p - 0.05) / 0.4) * (1 - clamp((p - 1.6) / 0.45))
    if k <= 0:
        return
    cr.save()
    cr.translate(360, 610)
    cr.scale(k, k)
    # месяц
    cr.new_path()
    cr.arc(0, -120, 52, 0, TAU)
    cr.new_sub_path()
    cr.arc_negative(22, -138, 46, TAU, 0)
    cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    paint(cr, hexc("#ffe98a"), INK, 4)
    cr.set_fill_rule(cairo.FILL_RULE_WINDING)
    for i, (sx, sy) in enumerate([(-120, -150), (110, -90), (-90, -60), (140, -170)]):
        star_path(cr, sx, sy, 12 + 4 * math.sin(f.t * 5 + i), 5, 4)
        paint(cr, hexc("#fff6c0"), None, 0)
    text(cr, ev["text"], 0, 20, 118, hexc("#ffffff"), INK, 20)
    cr.restore()


def draw_end(cr, f, ev):
    p = f.t - ev["t"]
    if p < 0:
        return
    k = back_out(p / 0.4)
    cr.save()
    rrect(cr, 40, 200, 640, 220, 34)
    setc(cr, hexc("#140d1c", 0.75 * clamp(p / 0.3)))
    cr.fill()
    cr.translate(360, 270)
    cr.scale(k, k)
    text(cr, "А ВЫ БЫ ТАК СМОГЛИ?", 0, 0, 48, YELLOW, INK, 9)
    text(cr, "Пишите в комментариях", 0, 70, 36, WHITE, INK, 7)
    by = 118 + 8 * math.sin(f.t * 6)
    cr.move_to(-16, by)
    cr.line_to(16, by)
    cr.line_to(0, by + 18)
    cr.close_path()
    paint(cr, WHITE, INK, 3)
    cr.restore()


ROLE_COLOR = {"W": hexc("#ffb6d3"), "H": hexc("#a9d6ff"), "N": hexc("#ffffff")}


def draw_subtitle(cr, f):
    sub = f.sub
    if not sub:
        return
    role, words, active, k = sub
    size = 46
    maxw = 640
    lines, cur, cw = [], [], 0.0
    sp = text_w(cr, " ", size)
    for i, wd in enumerate(words):
        ww = text_w(cr, wd, size)
        if cur and cw + sp + ww > maxw:
            lines.append(cur)
            cur, cw = [], 0.0
        cur.append((i, wd, ww))
        cw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    lines = lines[-3:]
    y0 = 1150 - (len(lines) - 1) * 58 / 2
    base = ROLE_COLOR.get(role, WHITE)
    cr.save()
    cr.push_group()
    for li, line in enumerate(lines):
        tot = sum(w for _, _, w in line) + sp * (len(line) - 1)
        x = 360 - tot / 2
        for i, wd, ww in line:
            col = YELLOW if i == active else base
            text(cr, wd, x, y0 + li * 58, size, col, INK, 9, anchor="l")
            x += ww + sp
    cr.pop_group_to_source()
    cr.paint_with_alpha(k)
    cr.restore()


