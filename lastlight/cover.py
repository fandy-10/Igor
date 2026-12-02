#!/usr/bin/env python3
"""
Обложка части 1.
Сверху — мёртвое солнце, в центре — заголовок, под ним Яся (3/4, голова и грудь) в рыжем свете
фальшивого сердца, с огненным контровым светом от короны солнца; за ней — Стена и глаза Погасших.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cairo  # noqa: E402
import numpy as np  # noqa: E402
from scipy.ndimage import gaussian_filter, shift as nd_shift  # noqa: E402

import core  # noqa: E402
import fx  # noqa: E402
from bg import Cam, dead_sun, ident, sky  # noqa: E402
from core import H, W, Frame, default_grade, finish, glow, hexc, linear, rnd  # noqa: E402
from ep01 import FAKE, YAS, title_word  # noqa: E402
from rig import Face, Pose, solve  # noqa: E402

T = 12.0
HEAD_Y = 1185     # центр головы Яси на обложке
SCALE = 2.3


def yasya_pose():
    f = Face(open_l=1.04, open_r=1.04, pupil=1.05, worry=0.45, brow_l=0.3, brow_r=0.3, mouth_open=0.0, smile=0.12,
             gaze_x=0.25, gaze_y=-0.38, blush=1.0)
    p = Pose(x=545, y=0, s=SCALE, turn=0.3, head_turn=0.36, head_look=0.3, head_tilt=-0.07, t=T, fake=True,
             light=0.72, light_col=FAKE, light_flicker=0.0, face=f, seed=80, wind=0.55)
    p.arm_l = (0.18, 0.35)
    p.arm_r = (0.1, 0.5)
    j = solve(p, YAS.dims)
    p.y = HEAD_Y - j.head[1] * SCALE
    return p


class _Layer:
    """Кадр-заглушка для силуэта: рисуем персонажа только ради альфы."""

    def __init__(self):
        self.base = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.ctx = cairo.Context(self.base)
        self.lctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, W, H))
        self.ectx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H))


def rim_surface(p):
    """Контровой свет по верхнему краю силуэта (корона солнца) и холодный — сбоку."""
    lay = _Layer()
    YAS.draw(lay, p)
    a = core.surface_to_np(lay.base)[..., 3].astype(np.float32) / 255.0
    top = np.clip(a - nd_shift(a, (16, 5), order=1), 0, 1)
    side = np.clip(a - nd_shift(a, (4, -14), order=1), 0, 1)
    top = gaussian_filter(top, 2.2) * a
    side = gaussian_filter(side, 2.0) * a
    warm = np.array([0.35, 0.55, 1.0], np.float32)    # BGR: огненно-оранжевый
    cold = np.array([1.0, 0.78, 0.5], np.float32)     # BGR: холодный голубой
    rgb = top[..., None] * warm * 0.8 + side[..., None] * cold * 0.28
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, out.get_data())
    buf[..., :3] = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    buf[..., 3] = (np.clip(rgb.max(axis=2), 0, 1) * 255).astype(np.uint8)
    out.mark_dirty()
    return out


def background(fr):
    c, e = fr.ctx, fr.ectx
    sky(fr, -300, 1700, top=hexc("06070f"), mid=hexc("171428"), hor=hexc("3a2230"), stars=1.0, t=T, x0=-100,
        x1=1200)
    dead_sun(fr, 540, 270, 150, T, halo_k=1.4, crack_k=1.2)
    # туманная равнина у горизонта и глаза Погасших в темноте
    c.set_source(linear(0, 1300, 0, 1920, [(0, hexc("221f30")), (0.3, hexc("1a1a2a")), (1, hexc("0c0c14"))]))
    c.rectangle(0, 1300, W, 620)
    c.fill()
    # дальний силуэт города с огоньками
    pts = [(0, 1320)]
    for i in range(28):
        x = i * 40
        hh = 30 + 70 * rnd(i, 30)
        pts += [(x, 1320 - hh), (x + 20, 1320 - hh - 26 * rnd(i, 31)), (x + 40, 1320 - hh)]
    pts += [(W, 1320), (W, 1340), (0, 1340)]
    c.new_path()
    core.poly(c, pts)
    core.src(c, hexc("15131f"))
    c.fill()
    for i in range(40):
        x, y = rnd(i, 32) * W, 1250 + 70 * rnd(i, 33)
        glow(e, x, y, 10, (1.0, 0.7, 0.35), a=0.5)
    for i in range(55):
        z = rnd(i, 11)
        x = rnd(i, 12) * W
        y = 1370 + z ** 1.3 * 430
        if 330 < x < 790 and y > 1380:
            continue
        s = 0.6 + 1.1 * z
        a = 0.45 + 0.5 * z
        for sx in (-1, 1):
            core.circle(e, x + sx * 7 * s, y, 2.3 * s)
            e.set_source_rgba(0.85, 0.95, 1.0, a)
            e.fill()
        glow(e, x, y, 22 * s, (0.55, 0.8, 1.0), a=0.18 * a)
    fx.fog_band(c, T, 1280, 1700, speed=0, col=(0.45, 0.48, 0.62), alpha_k=0.35)
    fr.lctx.save()
    glow(fr.lctx, 540, 280, 1500, (0.9, 0.45, 0.35), a=0.22, falloff=1.3)
    fr.lctx.restore()


def main(out):
    core.BOIL[0] = 0
    YAS.iris_r = 0.74
    YAS.brow_th = 0.078
    fr = Frame((0.2, 0.21, 0.34))
    Cam(540, 960, 1.0).apply(fr)
    background(fr)
    p = yasya_pose()
    YAS.draw(fr, p)
    j = solve(p, YAS.dims)
    cx, cy = YAS.chest_center(j, p)
    wx, wy = p.x + cx * p.s, p.y + cy * p.s
    fx.embers(fr.ctx, fr.ectx, T, wx, wy - 40, n=18, spread=300, rise=480, seed=21, col=(1.0, 0.62, 0.3), k=0.7,
              life=3.0)
    ident(fr)
    fx.snow(fr.ctx, T, wind=0.5, density=0.8, layers=(0, 1))
    # мягкий тёплый подсвет лица снизу и холодный сверху-слева
    fr.add_light(60, 600, 1100, (0.45, 0.55, 0.85), k=0.22)
    fr.apply_light()
    # контровой свет поверх освещения
    c = fr.ctx
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    c.set_source_surface(rim_surface(p), 0, 0)
    c.paint()
    c.restore()
    fr.compose_emit()
    # заголовок — по центру кадра
    c.save()
    c.set_source(linear(0, 560, 0, 920, [(0, (0, 0, 0, 0)), (0.5, (0.02, 0.015, 0.03, 0.35)), (1, (0, 0, 0, 0))]))
    c.rectangle(0, 560, W, 360)
    c.fill()
    c.restore()
    title_word(fr, "ПОСЛЕДНИЙ", W / 2, 700, 112, 1.0, spacing=14, col=(1.0, 0.87, 0.6), glow_k=1.7)
    title_word(fr, "СВЕТ", W / 2, 865, 172, 1.0, spacing=36, col=(1.0, 0.83, 0.52), glow_k=1.9)
    fr.compose_emit(0.0)
    data = finish(fr.base, 0, bloom=1.0, grade=default_grade, grain=0.012)
    arr = np.frombuffer(data, np.uint8).reshape(H, W, 4)
    s = cairo.ImageSurface.create_for_data(bytearray(arr.tobytes()), cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(44)
    txt = "ЧАСТЬ 1 · ПОГАСШАЯ"
    ext = c.text_extents(txt)
    x = (W - ext.x_advance) / 2
    yb = 1838
    core.rrect(c, x - 28, yb - 50, ext.x_advance + 56, 72, 36)
    c.set_source_rgba(0.05, 0.03, 0.03, 0.78)
    c.fill()
    c.move_to(x, yb)
    c.set_source_rgb(1.0, 0.76, 0.46)
    c.show_text(txt)
    s.write_to_png(str(out))
    print(out)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "output" / "lastlight_ep01_cover.png"
    out.parent.mkdir(exist_ok=True)
    main(out)
