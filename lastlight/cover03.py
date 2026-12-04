#!/usr/bin/env python3
"""
Обложка части 3 «Мама».
Та же композиция, что у частей 1–2: сверху мёртвое солнце, в центре золотой заголовок и плашка,
снизу Яся крупно. За её плечом — мама с янтарными глазами, ладонь у дочери на плече;
по краям — руины древнего города, в тумане холодные глаза Погасших.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cairo  # noqa: E402
import numpy as np  # noqa: E402

import core  # noqa: E402
import fx  # noqa: E402
from bg import Cam, dead_sun, ident, sky  # noqa: E402
from bg4 import STONE, broken_arch, column, sun_relief  # noqa: E402
from core import H, W, Frame, default_grade, finish, glow, hexc, linear, rnd  # noqa: E402
from cover import rim_surface  # noqa: E402
from cover02 import eyes_row  # noqa: E402
from ep01 import FAKE, YAS, title_word  # noqa: E402
from people import Mother  # noqa: E402
from rig import Face, Pose, idle, solve  # noqa: E402

T = 16.0
HEAD_Y = 1290
SCALE = 2.3
HOR = 1330
MOM = Mother()


def yasya_pose():
    f = Face(open_l=1.08, open_r=1.08, pupil=0.95, worry=0.35, brow_l=0.35, brow_r=0.35, mouth_open=0.03, smile=0.18,
             gaze_x=0.55, gaze_y=-0.3, blush=1.0, tear=0.5)
    p = Pose(x=440, y=0, s=SCALE, turn=0.3, head_turn=0.42, head_look=0.12, head_tilt=-0.06, t=T, fake=True,
             light=0.75, light_col=FAKE, light_flicker=0.0, face=f, seed=82, wind=0.55)
    p.arm_l = (0.18, 0.35)
    p.arm_r = (0.1, 0.5)
    j = solve(p, YAS.dims)
    p.y = HEAD_Y - j.head[1] * SCALE
    return p, j


def mom_pose(py, jy):
    f = Face(open_l=0.95, open_r=0.95, pupil=1.0, worry=0.4, brow_l=0.3, brow_r=0.3, mouth_open=0.03, smile=0.25,
             gaze_x=-0.5, gaze_y=0.35)
    s = 2.05
    p = Pose(x=800, y=0, s=s, turn=-0.4, head_turn=-0.45, head_look=-0.25, head_tilt=0.1, t=T, seed=410, dead=True,
             face=f, wind=0.5)
    idle(p, T, 410, 0.3)
    j = solve(p, MOM.dims)
    p.y = 1085 - j.head[1] * s
    # ладонь на плече у Яси
    R = YAS.dims["head_r"] * py.s
    shx = py.x + 0.85 * R
    shy = HEAD_Y + 1.42 * R
    p.hand_r_target = ((shx - p.x) / s, (shy - p.y) / s)
    p.hand_r = "open"
    return p


def background(fr):
    c = fr.ctx
    sky(fr, -300, HOR + 20, top=hexc("05060d"), mid=hexc("151428"), hor=hexc("37223a"), stars=1.0, t=T, x0=-100,
        x1=1200, seed=51)
    dead_sun(fr, 540, 270, 150, T, halo_k=1.4, crack_k=1.2)
    # руины по краям
    with core.saved(c), core.saved(fr.ectx):
        for cc in (c, fr.ectx):
            cc.translate(0, 0)
        column(c, 60, HOR + 40, 420, w=74, seed=11)
        column(c, 200, HOR + 30, 260, w=66, seed=12)
        column(c, 1020, HOR + 40, 480, w=78, seed=13)
        broken_arch(c, 840, 1110, HOR + 20, 300, seed=14, keep=0.55)
    # рельеф солнца — едва видный за фигурами, тлеет золотом
    with core.saved(c), core.saved(fr.ectx):
        for cc in (c, fr.ectx):
            cc.translate(620, 1210)
            cc.scale(0.62, 0.62)
            cc.translate(-540, -560)
        sun_relief(fr, T, glow_k=1.0, detail=0.6)
    c.new_path()
    c.rectangle(0, HOR, W, H - HOR)
    c.set_source(linear(0, HOR, 0, H, [(0, hexc("262a40")), (0.5, hexc("3e4560")), (1, hexc("5c6482"))]))
    c.fill()
    eyes_row(fr, 70, HOR + 8, HOR + 110, seed=17)
    fx.fog_band(c, T, HOR - 60, HOR + 220, speed=0, col=(0.42, 0.46, 0.62), alpha_k=0.45)


def main(out):
    core.BOIL[0] = 0
    YAS.iris_r = 0.74
    YAS.brow_th = 0.078
    fr = Frame((0.2, 0.21, 0.34))
    Cam(540, 960, 1.0).apply(fr)
    background(fr)
    py, jy = yasya_pose()
    pm = mom_pose(py, jy)
    MOM.draw(fr, pm)
    glow(fr.ectx, 760, 1080, 260, (1.0, 0.6, 0.25), a=0.1)
    YAS.draw(fr, py)
    # ладонь мамы поверх плеча Яси
    jm = solve(pm, MOM.dims)
    c = fr.ctx
    with core.saved(c):
        c.translate(pm.x, pm.y)
        c.scale(pm.s, pm.s)
        MOM.arm(c, jm, pm, near=True)
    cx, cy = YAS.chest_center(jy, py)
    wx, wy = py.x + cx * py.s, py.y + cy * py.s
    fx.embers(fr.ctx, fr.ectx, T, wx, wy - 40, n=16, spread=300, rise=480, seed=23, col=(1.0, 0.62, 0.3), k=0.7,
              life=3.0)
    ident(fr)
    fx.snow(fr.ctx, T, wind=0.6, density=0.85, layers=(0, 1))
    fr.add_light(60, 600, 1100, (0.45, 0.55, 0.85), k=0.22)
    fr.apply_light()
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    c.set_source_surface(rim_surface(py), 0, 0)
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
    txt = "ЧАСТЬ 3 · МАМА"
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
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "output" / "lastlight_ep03_cover.png"
    out.parent.mkdir(exist_ok=True)
    main(out)
