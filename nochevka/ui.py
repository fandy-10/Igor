"""Интерфейс поверх кадра: таймер сверху, заголовок-хук, субтитры по 1–3 слова."""
from __future__ import annotations

from gfx import *  # noqa: F401,F403

ROLE_COLOR = {"N": hexc("#ffffff"), "F": hexc("#ffc94d")}
SUB_Y = 905          # ~70% высоты кадра
SUB_SIZE = 62


def draw_timer(cr, f):
    """Часы 02:59:5x -> 03:00:00 ровно на словах «Три часа ночи»."""
    base = 3 * 3600 - f.tl.at("n02", 0.0) - 0.15
    sec = int(base + f.t)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    s_txt = f"{h:02d}:{m:02d}:{s:02d}"
    w = text_w(cr, s_txt, 26, mono=True) + 34
    rrect(cr, 360 - w / 2, 88, w, 46, 12)
    fill(cr, hexc("#14101c", 0.78))
    text(cr, s_txt, 360, 111, 26, WHITE, None, mono=True)


def draw_title(cr, f):
    st, en = f.tl.span["n01"]
    p = f.t - st
    if p < 0 or f.t > en + 0.4:
        return
    out = 1 - clamp((f.t - en) / 0.4)
    rows = [("ЧТО ДЕЛАТЬ, ЕСЛИ", 50, WHITE), ("ОБОСРАЛСЯ", 92, RED), ("НА НОЧЁВКЕ", 64, YELLOW),
            ("С ДРУГОМ?", 64, WHITE)]
    a = out * ease(p / 0.3)
    rrect(cr, 34, 150, 652, 380, 34)
    fill(cr, hexc("#120c1a", 0.62 * a))
    for i, (s, size, c) in enumerate(rows):
        k = back_out((p - 0.1 - 0.13 * i) / 0.35) * out
        if k <= 0:
            continue
        cr.save()
        cr.translate(360, 202 + i * 88 + (10 if i == 1 else 0))
        cr.scale(k, k)
        cr.rotate(-0.03 if i % 2 else 0.025)
        text(cr, s, 0, 0, size, c, INK, size * 0.2)
        cr.restore()


def draw_subtitle(cr, f):
    if not f.sub:
        return
    role, chunk, age = f.sub
    base = ROLE_COLOR.get(role, WHITE)
    words = [(w.upper(), r) for w, r in chunk]
    size = SUB_SIZE
    sp = text_w(cr, " ", size)
    tot = sum(text_w(cr, w, size) for w, _ in words) + sp * (len(words) - 1)
    if tot > 660:
        size = SUB_SIZE * 660 / tot
        sp = text_w(cr, " ", size)
        tot = 660
    k = 0.82 + 0.18 * back_out(age / 0.14)
    cr.save()
    cr.translate(360, SUB_Y)
    cr.scale(k, k)
    x = -tot / 2
    for w, r in words:
        ww = text_w(cr, w, size)
        text(cr, w, x + 3, 5, size, hexc("#000000", 0.45), None, anchor="l")      # тень
        text(cr, w, x, 0, size, RED if r else base, INK, size * 0.16, anchor="l")
        x += ww + sp
    cr.restore()


def draw(cr, f):
    if f.shot != "choice":
        draw_timer(cr, f)
    draw_title(cr, f)
    draw_subtitle(cr, f)
