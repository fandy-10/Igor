#!/usr/bin/env python3
"""
Обложка части 2 «Те, кто за Стеной».
Та же композиция, что у части 1: сверху мёртвое солнце, в центре золотой заголовок и плашка части,
снизу Яся крупно. Но она уже за Стеной: позади — Стена Лампады с огоньками дозорных,
вокруг из тумана смотрят сотни Погасших, и среди холодных глаз — одна пара тёплых, янтарных (мама).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cairo  # noqa: E402
import numpy as np  # noqa: E402

import core  # noqa: E402
import fx  # noqa: E402
from bg import Cam, dead_sun, ident, sky  # noqa: E402
from core import H, W, Frame, circle, default_grade, ellipse, finish, glow, hexc, linear, rnd, src  # noqa: E402
from cover import rim_surface  # noqa: E402
from ep01 import FAKE, YAS, title_word  # noqa: E402
from people import Mother, extinguished  # noqa: E402
from rig import Face, Pose, idle, solve  # noqa: E402

T = 14.0
HEAD_Y = 1255
SCALE = 2.3
HOR = 1330                     # горизонт обложки
MOM = Mother()
CROWD = [extinguished(i + 10) for i in range(8)]


def gscale(y):
    return max(0.02, (y - HOR) / (H - HOR)) * 1.05


def yasya_pose():
    f = Face(open_l=1.1, open_r=1.1, pupil=0.95, worry=0.75, brow_l=0.62, brow_r=0.62, mouth_open=0.07, smile=0.0,
             gaze_x=0.62, gaze_y=0.05, blush=1.0)
    p = Pose(x=520, y=0, s=SCALE, turn=0.3, head_turn=0.46, head_look=0.02, head_tilt=-0.05, t=T, fake=True,
             light=0.75, light_col=FAKE, light_flicker=0.0, face=f, seed=81, wind=0.6)
    p.arm_l = (0.18, 0.35)
    p.arm_r = (0.1, 0.5)
    j = solve(p, YAS.dims)
    p.y = HEAD_Y - j.head[1] * SCALE
    return p


def wall_far(fr):
    """Стена Лампады на горизонте: тёмная лента с зубцами, башнями и тёплыми огоньками дозорных."""
    c, e = fr.ctx, fr.ectx
    top = HOR - 120
    pts = [(-50, HOR + 6), (-50, top)]
    x = -50
    i = 0
    while x < W + 50:
        tower = i % 7 == 3
        hh = 70 if tower else 0
        pts += [(x, top - hh), (x + 26, top - hh), (x + 26, top - hh - 12), (x + 40, top - hh - 12),
                (x + 40, top - hh)]
        x += 40
        i += 1
    pts += [(W + 50, top), (W + 50, HOR + 6)]
    c.new_path()
    core.poly(c, pts)
    c.set_source(linear(0, top - 80, 0, HOR, [(0, hexc("1d1a28")), (1, hexc("12111b"))]))
    c.fill()
    for k in range(26):
        xx = 20 + k * 41 + 14 * rnd(k, 70)
        yy = top - 6 - (70 if (k % 7 == 3) else 0) * (rnd(k, 71) > 0.4)
        circle(e, xx, yy, 2.6)
        e.set_source_rgba(1.0, 0.74, 0.4, 0.9)
        e.fill()
        glow(e, xx, yy, 34, (1.0, 0.6, 0.28), a=0.33)
    # тёплое марево над городом за Стеной
    glow(e, 540, top - 40, 700, (1.0, 0.55, 0.25), a=0.07)


def eyes_row(fr, n, y0, y1, seed, skip_center=0.0):
    c, e = fr.ctx, fr.ectx
    for i in range(n):
        z = rnd(i, seed)
        x = rnd(i, seed + 1) * (W + 160) - 80
        y = y0 + (y1 - y0) * z ** 1.4
        if skip_center and abs(x - 520) < skip_center and y > HOR + 40:
            continue
        s = 0.5 + 1.4 * z
        c.new_path()
        ellipse(c, x, y - 18 * s, 9 * s, 20 * s)
        src(c, hexc("11111a"))
        c.fill()
        a = 0.55 + 0.4 * z
        for sx in (-1, 1):
            circle(e, x + sx * 3.2 * s, y - 31 * s, 1.5 * s)
            e.set_source_rgba(0.85, 0.95, 1.0, a)
            e.fill()
        glow(e, x, y - 31 * s, 12 * s, (0.55, 0.8, 1.0), a=0.15 * a)


def background(fr):
    c = fr.ctx
    sky(fr, -300, HOR + 20, top=hexc("05060d"), mid=hexc("151428"), hor=hexc("37223a"), stars=1.0, t=T, x0=-100,
        x1=1200, seed=41)
    dead_sun(fr, 540, 270, 150, T, halo_k=1.4, crack_k=1.2)
    wall_far(fr)
    # снежная равнина за Стеной
    c.new_path()
    c.rectangle(0, HOR, W, H - HOR)
    c.set_source(linear(0, HOR, 0, H, [(0, hexc("262a40")), (0.5, hexc("3e4560")), (1, hexc("5c6482"))]))
    c.fill()
    for q in range(18):
        z = rnd(q, 60)
        y = HOR + (H - HOR) * z ** 1.6
        x = rnd(q, 61) * (W + 400) - 200
        s = 0.2 + z
        c.new_path()
        ellipse(c, x, y, 360 * s, 30 * s)
        src(c, core.alpha(hexc("8e96b2"), 0.28))
        c.fill()
    eyes_row(fr, 90, HOR + 8, HOR + 120, seed=7)
    fx.fog_band(c, T, HOR - 60, HOR + 220, speed=0, col=(0.42, 0.46, 0.62), alpha_k=0.45)


def crowd(fr):
    """Погасшие на средних планах по бокам и мама среди них — с янтарными глазами."""
    pos = [(70, 1720, 0, 0.5), (200, 1560, 2, 0.45), (1050, 1540, 3, -0.45), (40, 1470, 4, 0.4),
           (790, 1450, 5, -0.4), (330, 1440, 6, 0.3), (1000, 1420, 1, -0.35)]
    figs = [(y, x, i, turn) for (x, y, i, turn) in pos]
    figs.append((1690, 905, "mom", -0.5))
    figs.sort(key=lambda a: (a[2] == "mom", a[0]))      # мама — последней, поверх притемнения
    c = fr.ctx
    for (y, x, i, turn) in figs:
        s = gscale(y)
        if i == "mom":
            # всех Погасших позади притапливаем во тьму — светятся только глаза
            c.save()
            c.set_source(linear(0, HOR, 0, H, [(0, (0.03, 0.03, 0.06, 0.55)), (1, (0.03, 0.03, 0.06, 0.4))]))
            c.rectangle(0, HOR - 200, W, H)
            c.fill()
            c.restore()
            f = Face(open_l=0.95, open_r=0.95, mouth_open=0.05, smile=0.1, pupil=1.0, gaze_x=-0.45, gaze_y=0.1,
                     worry=0.45, brow_l=0.35, brow_r=0.35)
            p = Pose(x=x, y=y, s=s, turn=turn, head_turn=-0.45, head_tilt=0.08, t=T, seed=401, dead=True, face=f,
                     wind=0.5)
            idle(p, T, 401, 0.5)
            p.arm_r = (0.35, 0.25)
            p.hand_r = "open"
            MOM.draw(fr, p)
            glow(fr.ectx, x - 20 * s, y - 545 * s, 210 * s, (1.0, 0.6, 0.25), a=0.12)
            continue
        f = Face(open_l=1.0, open_r=1.0, mouth_open=0.12, pupil=1.0, gaze_x=-0.3 * math.copysign(1, turn))
        p = Pose(x=x, y=y, s=s, turn=turn, head_turn=0.6 * turn, head_tilt=0.08 * math.sin(i * 1.7), t=T,
                 seed=200 + i, dead=True, face=f)
        idle(p, T, 200 + i, 0.6)
        p.arm_l = (0.05, 0.1)
        p.arm_r = (0.05, 0.1)
        CROWD[i].draw(fr, p)


def main(out):
    core.BOIL[0] = 0
    YAS.iris_r = 0.74
    YAS.brow_th = 0.078
    fr = Frame((0.18, 0.2, 0.33))
    Cam(540, 960, 1.0).apply(fr)
    background(fr)
    crowd(fr)
    ident(fr)
    fx.fog_band(fr.ctx, T, 1440, 1800, speed=0, col=(0.45, 0.5, 0.66), alpha_k=0.22)
    p = yasya_pose()
    YAS.draw(fr, p)
    j = solve(p, YAS.dims)
    cx, cy = YAS.chest_center(j, p)
    wx, wy = p.x + cx * p.s, p.y + cy * p.s
    fx.embers(fr.ctx, fr.ectx, T, wx, wy - 40, n=16, spread=300, rise=480, seed=22, col=(1.0, 0.62, 0.3), k=0.7,
              life=3.0)
    ident(fr)
    fx.snow(fr.ctx, T, wind=0.6, density=0.85, layers=(0, 1))
    fr.add_light(1100, 1500, 900, (1.0, 0.6, 0.3), k=0.1)
    fr.add_light(60, 600, 1100, (0.45, 0.55, 0.85), k=0.22)
    fr.apply_light()
    c = fr.ctx
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    c.set_source_surface(rim_surface(p), 0, 0)
    c.paint()
    c.restore()
    fr.compose_emit()
    c.save()
    c.set_source(linear(0, 500, 0, 960, [(0, (0, 0, 0, 0)), (0.5, (0.02, 0.015, 0.03, 0.38)), (1, (0, 0, 0, 0))]))
    c.rectangle(0, 500, W, 460)
    c.fill()
    c.restore()
    title_word(fr, "ПОСЛЕДНИЙ", W / 2, 645, 112, 1.0, spacing=14, col=(1.0, 0.87, 0.6), glow_k=1.7)
    title_word(fr, "СВЕТ", W / 2, 808, 172, 1.0, spacing=36, col=(1.0, 0.83, 0.52), glow_k=1.9)
    fr.compose_emit(0.0)
    data = finish(fr.base, 0, bloom=1.0, grade=default_grade, grain=0.012)
    arr = np.frombuffer(data, np.uint8).reshape(H, W, 4)
    s = cairo.ImageSurface.create_for_data(bytearray(arr.tobytes()), cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(44)
    txt = "ЧАСТЬ 2 · ТЕ, КТО ЗА СТЕНОЙ"
    ext = c.text_extents(txt)
    x = (W - ext.x_advance) / 2
    yb = 893
    core.rrect(c, x - 28, yb - 50, ext.x_advance + 56, 72, 36)
    c.set_source_rgba(0.05, 0.03, 0.03, 0.78)
    c.fill()
    c.move_to(x, yb)
    c.set_source_rgb(1.0, 0.76, 0.46)
    c.show_text(txt)
    s.write_to_png(str(out))
    print(out)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "output" / "lastlight_ep02_cover.png"
    out.parent.mkdir(exist_ok=True)
    main(out)
