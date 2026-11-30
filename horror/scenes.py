"""Фоны, камера, цветокоррекция и частицы."""
from __future__ import annotations

import math
import random

import cairo

import art
from art import hexc, shape, line, ell, rect, OUT

W, H = 720, 1280


# --------------------------------------------------------------------------- #
# Камера и цвет
# --------------------------------------------------------------------------- #
def ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def camera(ctx, k, z0=1.0, z1=1.08, c0=(W / 2, H / 2), c1=None, shake=0.0, t=0.0):
    """Медленный наезд/панорама: масштаб z вокруг точки c."""
    c1 = c1 or c0
    e = ease(k)
    z = z0 + (z1 - z0) * e
    cx = c0[0] + (c1[0] - c0[0]) * e
    cy = c0[1] + (c1[1] - c0[1]) * e
    if shake:
        cx += shake * math.sin(t * 61) * 6
        cy += shake * math.cos(t * 47) * 6
    ctx.translate(W / 2, H / 2)
    ctx.scale(z, z)
    ctx.translate(-cx, -cy)


def grade(ctx, kind, amount=1.0):
    if amount <= 0:
        return
    ctx.save()
    ctx.identity_matrix()
    if kind == "warm":
        ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
        ctx.set_source_rgba(1.0, 0.72, 0.35, 0.35 * amount)
        ctx.paint()
    elif kind == "cold":
        ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        ctx.set_source_rgba(0.55, 0.65, 0.98, 0.75 * amount)
        ctx.paint()
    elif kind == "night":
        ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        ctx.set_source_rgba(0.42, 0.47, 0.62, 0.85 * amount)
        ctx.paint()
    elif kind == "red":
        ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        ctx.set_source_rgba(1.0, 0.42, 0.42, 0.75 * amount)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)
        ctx.set_source_rgba(0.55, 0.05, 0.08, 0.18 * amount)
        ctx.paint()
    elif kind == "dark":
        ctx.set_source_rgba(0, 0, 0, amount)
        ctx.paint()
    ctx.restore()


def vignette(ctx, strength=0.7):
    ctx.save()
    ctx.identity_matrix()
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.28, W / 2, H / 2, H * 0.78)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, strength)
    ctx.set_source(g)
    ctx.paint()
    ctx.restore()


def blurred(ctx, draw, factor=5):
    """Нарисовать фон в уменьшенном виде и растянуть — получается размытие для крупных планов."""
    sw, sh = W // factor, H // factor
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sw, sh)
    c2 = cairo.Context(surf)
    c2.scale(1 / factor, 1 / factor)
    c2.set_matrix(cairo.Matrix(*ctx.get_matrix()).multiply(cairo.Matrix(1 / factor, 0, 0, 1 / factor, 0, 0)))
    draw(c2)
    ctx.save()
    ctx.identity_matrix()
    ctx.scale(factor, factor)
    ctx.set_source_surface(surf, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
    ctx.paint()
    ctx.restore()


# --------------------------------------------------------------------------- #
# Частицы
# --------------------------------------------------------------------------- #
_RAIN = [(random.Random(i).random(), random.Random(i * 7 + 1).random(), random.Random(i * 13 + 5).random())
         for i in range(170)]


def rain(ctx, t, density=1.0, alpha=0.5, slant=0.18, speed=1700, length=46, area=(0, 0, W, H)):
    x0, y0, w, h = area
    ctx.save()
    ctx.set_line_width(2)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    n = int(len(_RAIN) * density)
    for i in range(n):
        rx, ry, rs = _RAIN[i]
        sp = speed * (0.75 + 0.5 * rs)
        y = (ry * h + t * sp) % (h + 80) - 40 + y0
        x = x0 + (rx * (w + 200) - 100 + (y - y0) * slant) % (w + 100)
        ctx.set_source_rgba(0.8, 0.88, 1.0, alpha * (0.5 + 0.5 * rs))
        ctx.move_to(x, y)
        ctx.line_to(x - slant * length, y - length * (0.7 + 0.5 * rs))
        ctx.stroke()
    ctx.restore()


def ripples(ctx, t, x, y, w, n=6, seed=0, color=(0.75, 0.85, 1.0)):
    rnd = random.Random(seed)
    for i in range(n):
        px = x + rnd.uniform(0, w)
        ph = rnd.random()
        k = (t * 0.9 + ph) % 1.0
        ctx.save()
        ctx.translate(px, y + rnd.uniform(-10, 10))
        ctx.scale(1, 0.3)
        ctx.arc(0, 0, 6 + 40 * k, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(*color, 0.5 * (1 - k))
        ctx.set_line_width(2)
        ctx.stroke()


# --------------------------------------------------------------------------- #
# Фоны
# --------------------------------------------------------------------------- #
WALL = hexc("7a5233")
WALL_D = hexc("5a3a22")
FLOOR = hexc("5d3d24")


def logs_wall(ctx, x0=-200, x1=W + 200, y0=-200, y1=1000, h=74):
    art.plain_rect(ctx, x0, y0, x1 - x0, y1 - y0, WALL)
    y = y0
    i = 0
    while y < y1:
        line(ctx, [(x0, y), (x1, y + 4 * math.sin(i))], WALL_D, 4, seed=500 + i, amp=1.4)
        # блики брёвен
        ctx.set_source_rgba(1, 0.85, 0.6, 0.06)
        ctx.rectangle(x0, y + 10, x1 - x0, 16)
        ctx.fill()
        # сучки
        rnd = random.Random(i)
        for _ in range(2):
            kx = rnd.uniform(x0 + 50, x1 - 50)
            shape(ctx, ell(kx, y + h / 2, 9, 5, n=14), WALL_D, None, seed=600 + i, amp=0.4)
        y += h
        i += 1


def window(ctx, x, y, w, h, t, night=True, face=None, face_k=0.0, rain_on=True):
    shape(ctx, rect(x - 16, y - 16, w + 32, h + 32), hexc("4a2f1c"), seed=510)
    sky = hexc("1d2747") if night else hexc("6f8fb8")
    art.plain_rect(ctx, x, y, w, h, sky)
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    # дальний берег и озеро
    shape(ctx, [(x - 10, y + h * 0.62), (x + w * 0.3, y + h * 0.5), (x + w * 0.7, y + h * 0.58), (x + w + 10, y + h * 0.5),
                (x + w + 10, y + h + 10), (x - 10, y + h + 10)], hexc("141b33"), None, seed=511)
    art.plain_rect(ctx, x, y + h * 0.72, w, h * 0.3, hexc("27355e"))
    if face is not None:
        face(ctx, face_k)
    if rain_on:
        rain(ctx, t, density=0.5, alpha=0.6, area=(x, y, w, h), length=30)
    # стекающие капли по стеклу
    rnd = random.Random(3)
    for i in range(7):
        px = x + rnd.uniform(10, w - 10)
        k = (t * (0.15 + rnd.random() * 0.2) + rnd.random()) % 1.0
        ctx.set_source_rgba(0.85, 0.92, 1, 0.55)
        ctx.arc(px, y + k * h, 4, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_line_width(2)
        ctx.move_to(px, y + k * h - 4)
        ctx.line_to(px, y + max(0, k - 0.15) * h)
        ctx.stroke()
    ctx.restore()
    # рама-крест (если в окне лицо — только тонкая горизонталь сверху)
    if face is None:
        shape(ctx, rect(x + w / 2 - 7, y, 14, h), hexc("4a2f1c"), seed=512, lw=4)
        shape(ctx, rect(x, y + h * 0.45 - 7, w, 14), hexc("4a2f1c"), seed=513, lw=4)
    else:
        shape(ctx, rect(x, y + h * 0.2 - 6, w, 12), hexc("4a2f1c"), seed=513, lw=4)
    shape(ctx, rect(x, y, w, h), None, seed=514)


def door(ctx, x, y, w, h, open_k=0.0, outside=None):
    shape(ctx, rect(x - 14, y - 14, w + 28, h + 14), hexc("3e2614"), seed=520)
    if open_k > 0 and outside:
        ctx.save()
        ctx.rectangle(x, y, w, h)
        ctx.clip()
        outside(ctx)
        ctx.restore()
    dw = w * (1 - 0.82 * open_k)
    shape(ctx, rect(x, y, dw, h), hexc("6b4426"), seed=521)
    for i in range(1, 4):
        line(ctx, [(x + dw * i / 4, y + 6), (x + dw * i / 4, y + h - 6)], hexc("4d2f19"), 3, seed=522 + i)
    shape(ctx, ell(x + dw - 26, y + h * 0.52, 10, 10, n=12), hexc("c9a646"), seed=526, lw=3)


def wall_clock(ctx, x, y, hh, mm, t):
    shape(ctx, [(x - 46, y - 60), (x + 46, y - 60), (x + 46, y + 150), (x - 46, y + 150)], hexc("4a2f1c"), seed=530)
    shape(ctx, ell(x, y, 38, 38), hexc("efe6cf"), seed=531, lw=4)
    ang = math.sin(t * 3.1) * 0.35
    ctx.set_source_rgb(*hexc("c9a646"))
    ctx.set_line_width(3)
    ctx.move_to(x, y + 50)
    ctx.line_to(x + math.sin(ang) * 80, y + 50 + math.cos(ang) * 80)
    ctx.stroke()
    ctx.arc(x + math.sin(ang) * 80, y + 50 + math.cos(ang) * 80, 12, 0, 2 * math.pi)
    ctx.fill()
    for (ln, a, lw) in ((22, (hh % 12 + mm / 60) / 12, 5), (31, mm / 60, 3)):
        th = a * 2 * math.pi - math.pi / 2
        ctx.set_source_rgb(*OUT)
        ctx.set_line_width(lw)
        ctx.move_to(x, y)
        ctx.line_to(x + ln * math.cos(th), y + ln * math.sin(th))
        ctx.stroke()


def floor(ctx, y0=980, y1=1500, x0=-200, x1=W + 200):
    art.plain_rect(ctx, x0, y0, x1 - x0, y1 - y0, FLOOR)
    line(ctx, [(x0, y0), (x1, y0)], OUT, 5, seed=540)
    for i in range(-6, 14):
        xb = W / 2 + i * 90
        line(ctx, [(W / 2 + (xb - W / 2) * 0.35, y0), (xb + (xb - W / 2) * 0.9, y1)], hexc("402914"), 3, seed=541 + i)


def interior(ctx, t, lit=True, clock=(23, 41), window_face=None, face_k=0.0, door_open=0.0, show_door=True,
             outside=None, lamp_on=None):
    lamp_on = lit if lamp_on is None else lamp_on
    logs_wall(ctx)
    window(ctx, 420, 200, 230, 300, t, face=window_face, face_k=face_k)
    if show_door:
        door(ctx, 40, 420, 210, 560, door_open, outside)
    wall_clock(ctx, 320, 260, clock[0], clock[1], t)
    floor(ctx)
    # столик и лампа
    shape(ctx, rect(470, 760, 210, 26), hexc("6b4426"), seed=550)
    shape(ctx, rect(490, 786, 22, 200), hexc("5a3a22"), seed=551, lw=4)
    shape(ctx, rect(640, 786, 22, 200), hexc("5a3a22"), seed=552, lw=4)
    art.lamp(ctx, 575, 760, lamp_on, t)


def interior_dark(ctx, t, **kw):
    interior(ctx, t, lit=False, **kw)


def sky(ctx, top=hexc("0f1530"), bottom=hexc("2b3768")):
    g = cairo.LinearGradient(0, -200, 0, 900)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bottom)
    ctx.set_source(g)
    ctx.rectangle(-300, -300, W + 600, 1300)
    ctx.fill()


def house(ctx, x, y, w, h, lit=True, seed=0):
    shape(ctx, rect(x, y, w, h), hexc("2a2230"), seed=560 + seed)
    shape(ctx, [(x - 20, y), (x + w / 2, y - h * 0.55), (x + w + 20, y)], hexc("1c1724"), seed=561 + seed)
    wx, wy = x + w * 0.32, y + h * 0.3
    shape(ctx, rect(wx, wy, w * 0.36, h * 0.34), hexc("f2c45a") if lit else hexc("2f3550"), seed=562 + seed, lw=4)
    if lit:
        art.radial_glow(ctx, wx + w * 0.18, wy + h * 0.17, 90, hexc("ffcf6a"), 0.25)


def exterior(ctx, t, postman_at=None, postman_scale=0.3, postman_k=0.0):
    sky(ctx)
    # луна за тучами
    art.radial_glow(ctx, 560, 150, 160, hexc("c8d4ff"), 0.25)
    shape(ctx, ell(560, 150, 38, 38), hexc("dfe5f5"), None, seed=570)
    for i, (cx, cy, rx) in enumerate(((480, 170, 160), (650, 130, 140), (150, 90, 200))):
        shape(ctx, ell(cx + 10 * math.sin(t * 0.2 + i), cy, rx, 36), hexc("1a2142"), None, seed=571 + i)
    # дальний берег, лес
    pts = [(-200, 560)]
    for i in range(24):
        x = -200 + i * 50
        pts.append((x + 25, 470 - (i % 3) * 22))
        pts.append((x + 50, 560))
    pts += [(W + 300, 620), (-200, 620)]
    shape(ctx, pts, hexc("10162a"), None, seed=575, amp=0.8)
    # озеро
    art.plain_rect(ctx, -200, 600, W + 400, 300, hexc("1f2a52"))
    for i in range(6):
        line(ctx, [(-100 + i * 140, 640 + i * 28), (60 + i * 140, 640 + i * 28)], (0.55, 0.65, 0.95, 0.35), 3, seed=576 + i)
    ripples(ctx, t, -100, 700, W + 200, 10, seed=1)
    # мостки
    shape(ctx, [(240, 640), (480, 640), (640, 1300), (80, 1300)], hexc("4a3a3a"), seed=580)
    for i in range(14):
        yy = 640 + (i / 14) ** 1.3 * 660
        wpx = 240 - (yy - 640) / 660 * 160
        line(ctx, [(wpx, yy), (W - wpx + 0, yy)], hexc("2b2229"), 3, seed=581 + i)
    for px in (260, 460):
        shape(ctx, rect(px - 8, 600, 16, 60), hexc("2b2229"), seed=595 + px)
    # дома по берегам
    house(ctx, -60, 760, 200, 170, True, 1)
    house(ctx, 590, 740, 220, 180, False, 2)
    # почтальон на мостках вдали
    if postman_at is not None:
        ctx.save()
        ctx.translate(*postman_at)
        ctx.scale(postman_scale, postman_scale)
        art.postman(ctx, {"t": t, "mouth": 0.0})
        ctx.restore()
    # лужи с рябью
    ripples(ctx, t * 1.3, 100, 1150, 500, 6, seed=2)
    rain(ctx, t, density=1.0, alpha=0.55)


def porch(ctx, t, steps_k=0.0, legs_k=None):
    """Крыльцо снаружи: доски, дверь, мокрые следы."""
    sky(ctx, hexc("121a36"), hexc("1f2a52"))
    shape(ctx, rect(-200, -200, 520, 1100), hexc("3b2a20"), seed=600)
    door(ctx, 330, 160, 330, 720)
    shape(ctx, [(-200, 880), (W + 200, 880), (W + 200, 1500), (-200, 1500)], hexc("4a3a32"), seed=601)
    for i in range(10):
        y = 880 + i * 60
        line(ctx, [(-200, y), (W + 200, y)], hexc("2c221d"), 3, seed=602 + i)
    # мокрые следы босых ног появляются по очереди
    steps = [(120, 1250), (230, 1150), (300, 1060), (390, 990), (440, 925)]
    for i, (x, y) in enumerate(steps):
        a = ease((steps_k * len(steps) - i) * 2)
        if a <= 0:
            continue
        s = 1 - (1250 - y) / 900
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(s, s * 0.55)
        ctx.set_source_rgba(0.35, 0.45, 0.65, 0.75 * a)
        ctx.arc(0, 0, 26, 0, 2 * math.pi)
        ctx.fill()
        for j in range(5):
            ctx.arc(-20 + j * 10, -38, 6, 0, 2 * math.pi)
            ctx.fill()
        ctx.restore()
    if legs_k is not None:
        # ноги почтальона: босые, бледные, с брюк течёт вода
        lx = 470 + 60 * legs_k
        for side, off in ((-1, -46), (1, 46)):
            shape(ctx, [(lx + off - 34, 240), (lx + off + 34, 240), (lx + off + 28, 840), (lx + off - 28, 840)],
                  art.COAT_POST, seed=610 + side)
            shape(ctx, [(lx + off - 24, 836), (lx + off + 24, 836), (lx + off + 34 * side + 10, 900),
                        (lx + off - 30, 900)], art.SKIN_POST, seed=612 + side, lw=4)
        shape(ctx, [(lx - 90, 120), (lx + 90, 120), (lx + 86, 300), (lx - 86, 300)], art.COAT_POST, seed=614)
        art.drops(ctx, t, lx, 820, n=5, spread=70, speed=260, fall=120, seed=9)
    rain(ctx, t, density=0.7, alpha=0.45)


def under_door(ctx, t, water_k=0.0):
    """Низкий ракурс: щель под дверью, вода течёт к бочке."""
    logs_wall(ctx, y1=700)
    shape(ctx, rect(150, -200, 420, 820), hexc("6b4426"), seed=620)
    # щель под дверью светится холодным
    art.plain_rect(ctx, 150, 612, 420, 18, hexc("8fb3ff"))
    art.radial_glow(ctx, 360, 640, 260, hexc("7fa7ff"), 0.35)
    floor(ctx, 630, 1500)
    # вода расползается языком от щели к бочке (справа внизу)
    if water_k > 0:
        tipx, tipy = 360 + 220 * water_k, 640 + 470 * water_k
        left, right = [], []
        n = 14
        for i in range(n + 1):
            a = i / n
            cx = 360 + (tipx - 360) * a
            cy = 632 + (tipy - 632) * a
            wdt = (200 * (1 - a) + 30) * (0.9 + 0.1 * math.sin(a * 7 + t * 2))
            left.append((cx - wdt + 25 * math.sin(a * 5 + t), cy))
            right.append((cx + wdt * 0.9 + 20 * math.sin(a * 6 + t * 1.3), cy))
        pts = [(160, 628)] + left + [(tipx, tipy + 25)] + right[::-1] + [(560, 628)]
        shape(ctx, pts, (0.42, 0.58, 0.85, 0.78), (0.18, 0.28, 0.5, 0.9), 3.5, seed=621, amp=1.5)
        for i in range(3):
            line(ctx, [(300 + i * 60, 700 + i * 90), (380 + i * 60, 705 + i * 90)], (0.8, 0.9, 1, 0.6), 3, seed=622 + i)
        ripples(ctx, t, 260, 760, 200, 4, seed=5)
    # край бочки справа внизу
    art.barrel(ctx, 640, 1080, 360, 400)


def barrel_pov(ctx, t, inner, slit_w=140, open_k=1.0):
    """Вид из бочки через щель между досками."""
    ctx.save()
    pts = [(W / 2 - slit_w / 2, -100), (W / 2 + slit_w / 2, -100), (W / 2 + slit_w * 0.6, H / 2),
           (W / 2 + slit_w / 2, H + 100), (W / 2 - slit_w / 2, H + 100), (W / 2 - slit_w * 0.6, H / 2)]
    art.path_smooth(ctx, art._jitter(art._resample(pts, True), True, 7, 2.0), True)
    ctx.clip()
    inner(ctx)
    ctx.restore()
    # доски бочки изнутри
    for side in (-1, 1):
        x_edge = W / 2 + side * slit_w / 2
        xs = [x_edge, x_edge + side * 900]
        pts = [(xs[0], -100), (xs[0] + side * slit_w * 0.1, H / 2), (xs[0], H + 100), (xs[1], H + 100), (xs[1], -100)]
        shape(ctx, pts, hexc("2a1a0f"), OUT, 8, seed=630 + side, amp=2.0)
        for j in range(1, 4):
            xx = x_edge + side * j * 120
            line(ctx, [(xx, -100), (xx + side * 10, H / 2), (xx, H + 100)], hexc("1a100a"), 5, seed=640 + j * side)
    # капли воды стекают по доскам
    art.drops(ctx, t, W / 2 - slit_w / 2 - 20, 300, n=3, spread=10, speed=200, fall=500, seed=31)
