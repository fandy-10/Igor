"""Графика серии «Ваня строит бункер»: плоский 2D-разрез земли, персонажи, реквизит, выноски, субтитры.

Логический холст 720x1280 (рендер масштабируется до 1080x1920). Мировые координаты: y=0 — поверхность
земли, вниз — положительный y. Всё рисуется pycairo.
"""
from __future__ import annotations

import math
import random

import cairo

W, H = 720, 1280
FONT = "Inter ExtraBold"
FONT_B = "Inter Black"


def hexc(h, a=None):
    h = h.lstrip("#")
    c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return c if a is None else (*c, a)


def mix(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease(k):
    k = clamp(k)
    return k * k * (3 - 2 * k)


def ease_out(k):
    k = clamp(k)
    return 1 - (1 - k) ** 3


def back_out(k):
    k = clamp(k)
    c = 1.9
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


def lerp(a, b, k):
    return a + (b - a) * k


OUT = hexc("2A2230")
SKIN = hexc("F6C59E")
SKIN_SH = hexc("E3A57E")
YEL = hexc("FFD23F")
RAD = hexc("C6FF3D")
ORANGE = hexc("FF7A3D")
WHITE = (1, 1, 1)
LW = 3.2

P = {
    "sky_day": (hexc("6FC3E0"), hexc("D8F3F2")),
    "sky_siren": (hexc("C8505A"), hexc("F7B39A")),
    "sky_blast": (hexc("FF9A3D"), hexc("FFE7A6")),
    "sky_fall": (hexc("6F7A4C"), hexc("C9C98F")),
    "sky_night": (hexc("1C2140"), hexc("40406A")),
    "grass": hexc("7DCB6A"), "grass_d": hexc("5AA84E"),
    "earth1": hexc("C08347"), "earth2": hexc("A56A38"), "earth3": hexc("86532C"),
    "stone": hexc("D6B48C"),
    "conc": hexc("C9CDD1"), "conc_d": hexc("9EA5AC"),
    "inside": hexc("5B4A42"), "inside_l": hexc("7A6455"),
    "plank": hexc("C98F55"), "plank_d": hexc("9C6B3C"),
    "hole": hexc("3A2A22"),
}


# --------------------------------------------------------------------------- #
# Базовые фигуры
# --------------------------------------------------------------------------- #
def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def fill_stroke(ctx, fill, lw=LW, stroke=OUT, alpha=1.0):
    if fill is not None:
        ctx.set_source_rgba(*fill[:3], alpha if len(fill) == 3 else fill[3] * alpha)
        if lw:
            ctx.fill_preserve()
        else:
            ctx.fill()
    if lw:
        ctx.set_source_rgba(*stroke[:3], alpha)
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()


def box(ctx, x, y, w, h, fill, r=4, lw=LW, alpha=1.0):
    rrect(ctx, x, y, w, h, r)
    fill_stroke(ctx, fill, lw, alpha=alpha)


def circle(ctx, x, y, r, fill, lw=LW, alpha=1.0):
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    fill_stroke(ctx, fill, lw, alpha=alpha)


def ellipse(ctx, x, y, rx, ry, fill, lw=LW, alpha=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(rx, ry)
    ctx.new_path()
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    fill_stroke(ctx, fill, lw, alpha=alpha)


def poly(ctx, pts, fill, lw=LW, alpha=1.0, close=True):
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    if close:
        ctx.close_path()
    fill_stroke(ctx, fill, lw, alpha=alpha)


def line(ctx, pts, color=OUT, lw=LW, alpha=1.0, dash=None):
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.set_source_rgba(*color[:3], alpha)
    ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if dash:
        ctx.set_dash(dash)
    ctx.stroke()
    if dash:
        ctx.set_dash([])


def limb(ctx, x0, y0, x1, y1, w, color):
    line(ctx, [(x0, y0), (x1, y1)], OUT, w + 2 * LW)
    line(ctx, [(x0, y0), (x1, y1)], color, w)


def glow(ctx, x, y, r, color=RAD, a=0.7):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *color[:3], a)
    g.add_color_stop_rgba(0.45, *color[:3], a * 0.35)
    g.add_color_stop_rgba(1, *color[:3], 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


# --------------------------------------------------------------------------- #
# Текст
# --------------------------------------------------------------------------- #
def set_font(ctx, size, face=FONT):
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text(ctx, s, x, y, size=40, color=WHITE, outline=0, ocolor=OUT, face=FONT, alpha=1.0, anchor="c", shadow=0.0):
    set_font(ctx, size, face)
    e = ctx.text_extents(s)
    if anchor == "c":
        tx = x - e.width / 2 - e.x_bearing
    elif anchor == "l":
        tx = x - e.x_bearing
    else:
        tx = x - e.width - e.x_bearing
    ty = y - e.height / 2 - e.y_bearing
    if shadow:
        ctx.move_to(tx + size * 0.04, ty + size * 0.07)
        ctx.text_path(s)
        ctx.set_source_rgba(0, 0, 0, shadow * alpha)
        ctx.fill()
    ctx.move_to(tx, ty)
    ctx.text_path(s)
    if outline:
        ctx.set_source_rgba(*ocolor[:3], alpha)
        ctx.set_line_width(outline)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*color[:3], alpha)
    ctx.fill()
    return e.width


def text_width(ctx, s, size, face=FONT):
    set_font(ctx, size, face)
    return ctx.text_extents(s).x_advance


def pop_word(ctx, s, x, y, k, size=60, color=WHITE, ocolor=OUT, rot=0.0, alpha=1.0):
    """Комиксное звукоподражание: выпрыгивает с перелётом масштаба."""
    if k <= 0:
        return
    sc = back_out(k / 0.35) if k < 0.35 else 1.0
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(sc, sc)
    text(ctx, s, 0, 0, size, color, outline=size * 0.16, ocolor=ocolor, face=FONT_B, alpha=alpha, shadow=0.25)
    ctx.restore()


def caption(ctx, s, k, yellow=False, y=H * 0.745):
    """Главный субтитр: одно слово по центру, белый/жёлтый, с обводкой и тенью."""
    sc = 0.82 + 0.18 * back_out(k / 0.12) if k < 0.12 else 1.0
    size = 66 if len(s) <= 12 else max(44, int(66 * 12 / len(s)))
    ctx.save()
    ctx.translate(W / 2, y)
    ctx.scale(sc, sc)
    col = YEL if yellow else WHITE
    text(ctx, s, 0, 0, size, col, outline=11, ocolor=hexc("1A1420"), face=FONT_B, shadow=0.35)
    ctx.restore()


def callout(ctx, s, ax, ay, bx, by, k, style="white", size=24):
    """Выноска-подпись: точка на объекте, линия, «таблетка» с текстом (экранные координаты)."""
    if k <= 0:
        return
    a = clamp(k / 0.25)
    sc = back_out(k / 0.3)
    # линия
    lk = ease(k / 0.25)
    mx, my = ax + (bx - ax) * lk, ay + (by - ay) * lk
    line(ctx, [(ax, ay), (mx, my)], WHITE, 3.2, alpha=a)
    line(ctx, [(ax, ay), (mx, my)], ORANGE if style == "orange" else OUT, 1.6, alpha=a)
    circle(ctx, ax, ay, 6.5, ORANGE if style == "orange" else WHITE, lw=2.4, alpha=a)
    tw = text_width(ctx, s, size)
    pw, ph = tw + size * 1.1, size * 1.65
    ctx.save()
    ctx.translate(bx, by)
    ctx.scale(sc, sc)
    rrect(ctx, -pw / 2 + 2, -ph / 2 + 4, pw, ph, ph / 2)
    ctx.set_source_rgba(0, 0, 0, 0.25 * a)
    ctx.fill()
    fill = ORANGE if style == "orange" else (WHITE if style == "white" else hexc("2A2230"))
    rrect(ctx, -pw / 2, -ph / 2, pw, ph, ph / 2)
    fill_stroke(ctx, fill, 2.6, alpha=a)
    tc = WHITE if style in ("orange", "dark") else OUT
    text(ctx, s, 0, 1, size, tc, face=FONT, alpha=a)
    ctx.restore()


# --------------------------------------------------------------------------- #
# Персонажи
# --------------------------------------------------------------------------- #
VANYA = dict(shirt=hexc("3DAA55"), stripe=WHITE, pants=hexc("2F8C46"), shoe=WHITE, toe=hexc("E2463F"), hat=hexc("D8413A"),
             fur=hexc("EBDCC6"))
HERO = dict(shirt=hexc("2F5D9E"), stripe=hexc("FF9F1C"), pants=hexc("23477A"), shoe=hexc("4A3528"), toe=hexc("4A3528"),
            hat=hexc("FFC83D"))
NPC_COLORS = ["B5179E", "F77F00", "3A86FF", "8AC926", "6A4C93", "E63946", "2A9D8F", "F4A261", "457B9D", "D62828"]


def person(ctx, x, y, s=1.0, face=1, who="vanya", pose=None, npc=0):
    """Персонаж в профиль-3/4. (x, y) — точка между ступнями. pose — словарь параметров позы."""
    p = dict(la=0.25, ra=-0.2, ll=0.0, rl=0.0, tilt=0.0, mouth="smile", eyes="open", glow=0.0, lean=0.0,
             look=0.0, sweat=0.0, crouch=0.0, cheeks=0.0, nose=0.0, pupil=0.0)
    if pose:
        p.update(pose)
    if who == "vanya":
        pal = VANYA
    elif who == "hero":
        pal = HERO
    else:
        c = hexc(NPC_COLORS[npc % len(NPC_COLORS)])
        pal = dict(shirt=c, stripe=mix(c, WHITE, 0.4), pants=hexc("33415C"), shoe=hexc("3B2E2A"), toe=hexc("3B2E2A"),
                   hat=None, hair=hexc(["3B2618", "8C5A2B", "1E1E1E", "D9A441", "5C3A21"][npc % 5]))
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s * face, s)
    if p["glow"] > 0:
        glow(ctx, 0, -70, 150 * (0.85 + 0.15 * p["glow"]), RAD, 0.75 * p["glow"])
    ctx.rotate(p["tilt"])
    cr = p["crouch"]
    hip_y = -44 + cr * 14
    # ноги
    for ang, back in ((p["rl"], True), (p["ll"], False)):
        lx = 7 if back else -5
        fx, fy = lx + math.sin(ang) * 40, hip_y + math.cos(ang) * 40 * (1 - cr * 0.3)
        limb(ctx, lx, hip_y, fx, fy, 15, mix(pal["pants"], OUT, 0.18) if back else pal["pants"])
        # кед
        ctx.save()
        ctx.translate(fx, fy)
        ctx.rotate(ang * 0.6)
        rrect(ctx, -9, -6, 24, 11, 5)
        fill_stroke(ctx, pal["shoe"])
        rrect(ctx, 8, -6, 8, 11, 4)
        fill_stroke(ctx, pal["toe"], 2)
        ctx.restore()
    # задняя рука
    sh_y = hip_y - 36
    ctx.save()
    ctx.translate(0, 0)
    ctx.rotate(p["lean"])
    ax, ay = 9, sh_y + 4
    bx, by = ax + math.sin(p["ra"]) * 36, ay + math.cos(p["ra"]) * 36
    limb(ctx, ax, ay, bx, by, 12, mix(pal["shirt"], OUT, 0.2))
    circle(ctx, bx, by, 7, mix(SKIN, OUT, 0.1), 2.6)
    # торс
    rrect(ctx, -18, sh_y - 6, 36, 50, 14)
    fill_stroke(ctx, pal["shirt"])
    if who == "vanya":
        line(ctx, [(-4, sh_y - 2), (-4, sh_y + 40)], WHITE, 3)
        line(ctx, [(4, sh_y - 2), (4, sh_y + 40)], WHITE, 3)
    elif who == "hero":
        line(ctx, [(-17, sh_y + 16), (17, sh_y + 16)], pal["stripe"], 4)
    # голова
    hx, hy = 2 + p["look"] * 3, sh_y - 30
    if who == "vanya":
        # уши шапки сзади
        rrect(ctx, -26, hy - 4, 14, 28, 6)
        fill_stroke(ctx, pal["hat"])
    circle(ctx, hx, hy, 24, SKIN)
    if p["glow"] > 0:
        circle(ctx, hx, hy, 24, (*RAD, 0.35 * p["glow"]), 0)
    # глаза
    ex = hx + 9
    if p["eyes"] == "closed":
        line(ctx, [(ex - 6, hy - 3), (ex - 1, hy - 1)], OUT, 2.6)
        line(ctx, [(ex + 5, hy - 3), (ex + 10, hy - 1)], OUT, 2.6)
    elif p["eyes"] == "x":
        for cx in (ex - 3, ex + 8):
            line(ctx, [(cx - 3, hy - 6), (cx + 3, hy)], OUT, 2.4)
            line(ctx, [(cx + 3, hy - 6), (cx - 3, hy)], OUT, 2.4)
    else:
        big = 1.35 if p["eyes"] == "wide" else 1.0
        for cx in (ex - 3, ex + 8):
            ellipse(ctx, cx, hy - 3, 4.6 * big, 5.6 * big, WHITE, 1.8)
            circle(ctx, cx + 1.4 + p["pupil"], hy - 2.5, 2.3, OUT, 0)
    # нос и рот
    circle(ctx, hx + 21, hy + 3, 4.2, SKIN_SH, 2.0)
    mx, my = hx + 12, hy + 12
    m = p["mouth"]
    if m == "smile":
        ctx.new_path()
        ctx.arc(mx, my - 4, 7, 0.2, math.pi - 0.4)
        fill_stroke(ctx, None, 2.6)
    elif m == "grin":
        ctx.new_path()
        ctx.arc(mx, my - 5, 9, 0.05, math.pi - 0.2)
        ctx.close_path()
        fill_stroke(ctx, hexc("5A1F24"), 2.4)
        box(ctx, mx - 6, my - 5, 5, 4, WHITE, 0.5, 1.0)
        box(ctx, mx + 1, my - 5, 5, 4, WHITE, 0.5, 1.0)
    elif m == "open":
        ellipse(ctx, mx, my, 6.5, 8, hexc("5A1F24"), 2.4)
        ellipse(ctx, mx, my + 4, 4, 2.6, hexc("E46A6A"), 0)
    elif m == "o":
        ellipse(ctx, mx + 1, my, 3.4, 4.2, hexc("5A1F24"), 2.2)
    elif m == "sad":
        ctx.new_path()
        ctx.arc(mx, my + 5, 6, math.pi + 0.5, 2 * math.pi - 0.5)
        fill_stroke(ctx, None, 2.6)
    else:
        line(ctx, [(mx - 6, my), (mx + 6, my)], OUT, 2.6)
    if who == "vanya":
        for fx_, fy_ in ((hx + 2, hy + 6), (hx + 6, hy + 9), (hx - 1, hy + 10)):
            circle(ctx, fx_, fy_, 1.3, hexc("C9784A"), 0)
    if p["cheeks"]:
        circle(ctx, hx + 5, hy + 8, 6, (*hexc("FF8A8A"), 0.5 * p["cheeks"]), 0)
    # шапка
    if who == "vanya":
        ctx.new_path()
        ctx.arc(hx, hy - 6, 25, math.pi, 2 * math.pi)
        ctx.close_path()
        fill_stroke(ctx, pal["hat"])
        rrect(ctx, hx - 27, hy - 12, 54, 11, 5)
        fill_stroke(ctx, pal["fur"])
        rrect(ctx, hx - 20, hy - 2, 11, 24, 5)
        fill_stroke(ctx, pal["hat"])
    elif who == "hero":
        ctx.new_path()
        ctx.arc(hx, hy - 7, 24, math.pi, 2 * math.pi)
        ctx.close_path()
        fill_stroke(ctx, pal["hat"])
        rrect(ctx, hx - 26, hy - 10, 60, 7, 3)
        fill_stroke(ctx, pal["hat"])
        line(ctx, [(hx, hy - 30), (hx, hy - 10)], mix(pal["hat"], OUT, 0.25), 3)
        rrect(ctx, hx - 22, hy - 4, 8, 16, 3)
        fill_stroke(ctx, hexc("5B3A22"), 2)
    else:
        ctx.new_path()
        ctx.arc(hx - 2, hy - 4, 25, math.pi * 0.95, 2 * math.pi + 0.1)
        ctx.close_path()
        fill_stroke(ctx, pal["hair"])
    # пот
    if p["sweat"] > 0:
        for i, (dx, dy) in enumerate(((-24, -14), (26, -22), (-14, -30))):
            ph = (p["sweat"] * 1.7 + i * 0.33) % 1
            ctx.save()
            ctx.translate(hx + dx, hy + dy + ph * 22)
            ctx.new_path()
            ctx.move_to(0, -7)
            ctx.curve_to(5, 0, 4, 5, 0, 5)
            ctx.curve_to(-4, 5, -5, 0, 0, -7)
            fill_stroke(ctx, hexc("8FD3FF"), 1.8, alpha=1 - ph)
            ctx.restore()
    # передняя рука
    ax, ay = -6, sh_y + 4
    bx, by = ax + math.sin(p["la"]) * 36, ay + math.cos(p["la"]) * 36
    limb(ctx, ax, ay, bx, by, 12, pal["shirt"])
    if who == "vanya":
        line(ctx, [(ax + (bx - ax) * 0.2, ay + (by - ay) * 0.2), (ax + (bx - ax) * 0.8, ay + (by - ay) * 0.8)], WHITE, 2.4)
    circle(ctx, bx, by, 7, SKIN, 2.6)
    ctx.restore()
    ctx.restore()
    # координаты кисти передней руки в мировых (для реквизита)
    return (x + (bx * math.cos(p["lean"]) - by * math.sin(p["lean"])) * s * face,
            y + (bx * math.sin(p["lean"]) + by * math.cos(p["lean"])) * s)


def walk_pose(t, speed=6.0, amp=0.55, **kw):
    a = math.sin(t * speed) * amp
    d = dict(ll=a, rl=-a, la=-a * 0.8, ra=a * 0.8)
    d.update(kw)
    return d


# --------------------------------------------------------------------------- #
# Реквизит
# --------------------------------------------------------------------------- #
def baton(ctx, x, y, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    rrect(ctx, -34, -8, 68, 16, 8)
    fill_stroke(ctx, hexc("E3A04F"))
    for i in range(4):
        line(ctx, [(-22 + i * 14, -5), (-16 + i * 14, 4)], hexc("B8742F"), 2.4)
    ctx.restore()


def shovel(ctx, x, y, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    line(ctx, [(0, -40), (0, 34)], OUT, 9)
    line(ctx, [(0, -40), (0, 34)], hexc("B07A45"), 5)
    poly(ctx, [(-12, 30), (12, 30), (10, 52), (0, 60), (-10, 52)], hexc("A9B4BE"))
    ctx.restore()


def fridge(ctx, x, y, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    box(ctx, -28, -110, 56, 110, hexc("F2F4F5"), 8)
    line(ctx, [(-28, -72), (28, -72)], OUT, 2.6)
    line(ctx, [(18, -100), (18, -84)], OUT, 4)
    line(ctx, [(18, -60), (18, -36)], OUT, 4)
    circle(ctx, -10, -92, 5, hexc("FF5D73"), 1.6)
    ctx.restore()


def can(ctx, x, y, s=1.0, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(s, s)
    box(ctx, -10, -24, 20, 24, hexc("3F7CC9"), 3, 2.2)
    box(ctx, -10, -18, 20, 10, WHITE, 1, 1.4)
    line(ctx, [(-6, -13), (6, -13)], hexc("3F7CC9"), 2)
    ctx.restore()


def chicken(ctx, x, y, s=1.0, face=1, flap=0.0, t=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s * face, s)
    line(ctx, [(-4, -6), (-6, 6)], hexc("F2A007"), 3)
    line(ctx, [(5, -6), (6, 6)], hexc("F2A007"), 3)
    ellipse(ctx, 0, -20, 20, 15, WHITE, 2.6)
    poly(ctx, [(-18, -26), (-30, -36), (-24, -18)], WHITE, 2.4)
    circle(ctx, 14, -36, 9, WHITE, 2.4)
    poly(ctx, [(22, -38), (30, -35), (22, -32)], hexc("F2A007"), 1.6)
    poly(ctx, [(9, -45), (12, -52), (15, -46), (18, -51), (19, -43)], hexc("E2463F"), 1.6)
    circle(ctx, 16, -38, 1.8, OUT, 0)
    ctx.save()
    ctx.translate(-2, -22)
    ctx.rotate(-flap * 1.2)
    ellipse(ctx, -2, -2, 12, 7, hexc("EDEDED"), 2.2)
    ctx.restore()
    ctx.restore()


def snowman(ctx, x, y, s=1.0, g=1.0):
    glow(ctx, x, y - 60 * s, 120 * s, RAD, 0.6 * g)
    c = mix(hexc("E9FFB0"), RAD, 0.5)
    circle(ctx, x, y - 26 * s, 28 * s, c)
    circle(ctx, x, y - 70 * s, 21 * s, c)
    circle(ctx, x, y - 104 * s, 16 * s, c)
    circle(ctx, x + 5 * s, y - 108 * s, 2.4 * s, OUT, 0)
    circle(ctx, x - 5 * s, y - 108 * s, 2.4 * s, OUT, 0)
    poly(ctx, [(x, y - 102 * s), (x + 20 * s, y - 99 * s), (x, y - 97 * s)], ORANGE, 1.6)
    for i in range(3):
        circle(ctx, x, y - (60 + i * 11) * s, 2.4 * s, OUT, 0)


def radiation_sign(ctx, x, y, r, color=YEL):
    circle(ctx, x, y, r, color, 2.4)
    ctx.set_source_rgb(*OUT)
    for i in range(3):
        a0 = -math.pi / 2 + i * 2 * math.pi / 3 - 0.5
        ctx.new_path()
        ctx.arc(x, y, r * 0.82, a0, a0 + 1.0)
        ctx.arc_negative(x, y, r * 0.28, a0 + 1.0, a0)
        ctx.close_path()
        ctx.fill()
    circle(ctx, x, y, r * 0.17, OUT, 0)


def confetti(ctx, cx, cy, lt, n=70, spread=380, seed=3):
    if lt < 0 or lt > 2.6:
        return
    rnd = random.Random(seed)
    cols = [hexc(c) for c in ("FF5D73", "FFD23F", "3DDC97", "4CC9F0", "B388EB", "FF9F1C")]
    for _ in range(n):
        a = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05)
        v = rnd.uniform(0.45, 1.0) * spread
        x = cx + math.cos(a) * v * min(lt * 2.4, 1.0 + lt * 0.12)
        y = cy + math.sin(a) * v * min(lt * 2.4, 1.0) + 140 * lt * lt
        rot = rnd.uniform(0, 6) + lt * rnd.uniform(-8, 8)
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(rot)
        ctx.set_source_rgba(*rnd.choice(cols), clamp(2.6 - lt))
        ctx.rectangle(-5, -3, 10, 6)
        ctx.fill()
        ctx.restore()


def cross(ctx, x, y, k, r=26, color=None):
    """Красный крестик «нельзя»."""
    if k <= 0:
        return
    sc = back_out(k / 0.35)
    color = color or hexc("FF4D4D")
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(sc, sc)
    for a in (1, -1):
        line(ctx, [(-r, -r * a), (r, r * a)], OUT, 15)
        line(ctx, [(-r, -r * a), (r, r * a)], color, 9)
    ctx.restore()
