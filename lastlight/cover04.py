#!/usr/bin/env python3
"""
Обложка части 4 «Сердце Лампады».
Та же композиция, что у частей 1–3: сверху мёртвое солнце, в центре золотой заголовок и плашка,
снизу Яся крупно. За ней — зал Сердца: стеклянная клетка с тысячами искр, от неё к мёртвому солнцу
тянется цепь из света; в полутьме — Гаситель с открытой пустой заслонкой и нитью к клетке.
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
from bg5 import hall_cage, light_chain  # noqa: E402
from core import H, W, Frame, default_grade, finish, glow, hexc, linear, rnd  # noqa: E402
from cover import rim_surface  # noqa: E402
from ep01 import FAKE, GAS, YAS, title_word  # noqa: E402
from ep04 import gas_open_chest, gold_thread  # noqa: E402
from rig import Face, Pose, idle, solve  # noqa: E402

T = 18.0
HEAD_Y = 1290
SCALE = 2.3
HOR = 1330


def yasya_pose():
    f = Face(open_l=1.12, open_r=1.12, pupil=0.8, worry=0.7, brow_l=0.6, brow_r=0.6, mouth_open=0.06, smile=0.0,
             gaze_x=0.6, gaze_y=-0.2, blush=1.0, tear=0.4)
    p = Pose(x=420, y=0, s=SCALE, turn=0.3, head_turn=0.42, head_look=0.12, head_tilt=-0.06, t=T, fake=True,
             light=0.75, light_col=FAKE, light_flicker=0.0, face=f, seed=82, wind=0.55)
    p.arm_l = (0.18, 0.35)
    p.arm_r = (0.1, 0.5)
    j = solve(p, YAS.dims)
    p.y = HEAD_Y - j.head[1] * SCALE
    return p, j


def background(fr):
    c = fr.ctx
    sky(fr, -300, HOR + 20, top=hexc("05060d"), mid=hexc("151428"), hor=hexc("37223a"), stars=1.0, t=T, x0=-100,
        x1=1200, seed=61)
    dead_sun(fr, 540, 270, 150, T, halo_k=1.4, crack_k=1.2)
    # стены зала: тёмные колонны по краям, тёплый отсвет
    c.new_path()
    c.rectangle(0, 980, W, H - 980)
    c.set_source(linear(0, 980, 0, H, [(0, hexc("1a1420")), (1, hexc("2e2430"))]))
    c.fill()
    for x in (60, 1020):
        c.new_path()
        core.rrect(c, x - 60, 900, 120, H - 900, 10)
        c.set_source(linear(x - 60, 0, x + 60, 0, [(0, hexc("1e1824")), (0.5, hexc("3a3040")), (1, hexc("16121c"))]))
        c.fill()
    # клетка Сердца за спиной Яси
    top = hall_cage(fr, 790, 1150, 0.95, T, n=360, funnel=False, plinth=False, light_k=0.8, glow_k=0.8)
    light_chain(fr, [top, (640, 430)], T, k=0.9, link=26, width=0.7)
    # Гаситель в полутьме слева, нить к клетке
    pg = Pose(x=170, y=1560, s=0.62, turn=0.45, head_turn=0.4, t=T, seed=1)
    idle(pg, T, 1, 0.3)
    pg.arm_r = (0.9, 0.5)
    GAS[1].draw(fr, pg, pole=False)
    cx, cy = gas_open_chest(fr, GAS[1], pg, T)
    gold_thread(fr, (cx, cy), (790, 1150), T, k=0.8, seed=2, w=0.9)
    fx.fog_band(c, T, 1300, 1700, speed=0, col=(0.5, 0.36, 0.3), alpha_k=0.25)


def main(out):
    core.BOIL[0] = 0
    YAS.iris_r = 0.74
    YAS.brow_th = 0.078
    fr = Frame((0.2, 0.21, 0.34))
    Cam(540, 960, 1.0).apply(fr)
    background(fr)
    py, jy = yasya_pose()
    YAS.draw(fr, py)
    c = fr.ctx
    cx, cy = YAS.chest_center(jy, py)
    wx, wy = py.x + cx * py.s, py.y + cy * py.s
    fx.embers(fr.ctx, fr.ectx, T, wx, wy - 40, n=16, spread=300, rise=480, seed=23, col=(1.0, 0.62, 0.3), k=0.7,
              life=3.0)
    ident(fr)
    fx.snow(fr.ctx, T, wind=0.6, density=0.85, layers=(0, 1))
    fr.add_light(60, 600, 1100, (0.45, 0.55, 0.85), k=0.18)
    fr.add_light(900, 1300, 1000, (1.0, 0.6, 0.3), k=0.45)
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
    txt = "ЧАСТЬ 4 · СЕРДЦЕ ЛАМПАДЫ"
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
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "output" / "lastlight_ep04_cover.png"
    out.parent.mkdir(exist_ok=True)
    main(out)
