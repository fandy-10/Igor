#!/usr/bin/env python3
"""Обложка части 1: Яся в рыжем свете фальшивого сердца, мёртвое солнце, глаза Погасших в темноте."""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cairo  # noqa: E402
import numpy as np  # noqa: E402

import core  # noqa: E402
from bg import Cam, dead_sun, ident, sky  # noqa: E402
from core import H, W, Frame, default_grade, finish, glow  # noqa: E402
from ep01 import FAKE, YAS, title_word  # noqa: E402
from rig import Face, Pose  # noqa: E402
import fx  # noqa: E402


def main(out):
    T = 12.0
    core.BOIL[0] = 0
    fr = Frame((0.2, 0.22, 0.36))
    cam = Cam(540, 960, 1.0)
    cam.apply(fr)
    sky(fr, -400, 2400, stars=1.0, t=T, x0=-300, x1=1400)
    dead_sun(fr, 540, 520, 250, T, halo_k=1.3, crack_k=1.2)
    # глаза Погасших в темноте
    e = fr.ectx
    for i in range(70):
        x = core.rnd(i, 5) * W
        y = 1050 + core.rnd(i, 6) * 500
        if 250 < x < 830 and y > 1150:
            continue
        s = 0.4 + 0.6 * core.rnd(i, 7)
        for sx in (-1, 1):
            core.circle(e, x + sx * 7 * s, y, 2.6 * s)
            e.set_source_rgba(0.85, 0.95, 1.0, 0.9)
            e.fill()
            glow(e, x + sx * 7 * s, y, 22 * s, (0.6, 0.85, 1.0), a=0.35)
    f = Face(open_l=1.15, open_r=1.15, pupil=0.65, worry=0.8, brow_l=0.8, brow_r=0.8, mouth_open=0.16,
             gaze_x=0.1, gaze_y=-0.75)
    p = Pose(x=540, y=3500, s=4.3, turn=0.12, head_turn=0.15, head_look=0.7, head_tilt=-0.05, t=T, fake=True,
             light=1.1, light_col=FAKE, light_flicker=0.3, face=f, seed=80, wind=0.4)
    YAS.draw(fr, p)
    ident(fr)
    fx.snow(fr.ctx, T, wind=0.4, density=0.9)
    fr.apply_light()
    fr.compose_emit()
    title_word(fr, "ПОСЛЕДНИЙ", W / 2, 170, 118, 1.0, spacing=14, col=(1.0, 0.86, 0.58), glow_k=1.6)
    title_word(fr, "СВЕТ", W / 2, 330, 170, 1.0, spacing=34, col=(1.0, 0.82, 0.5), glow_k=1.8)
    fr.compose_emit(0.0)
    data = finish(fr.base, 0, bloom=1.0, grade=default_grade, grain=0.02)
    arr = np.frombuffer(data, np.uint8).reshape(H, W, 4)
    s = cairo.ImageSurface.create_for_data(bytearray(arr.tobytes()), cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    # плашка «ЧАСТЬ 1»
    c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(46)
    txt = "ЧАСТЬ 1 · ПОГАСШАЯ"
    ext = c.text_extents(txt)
    x = (W - ext.x_advance) / 2
    core.rrect(c, x - 28, 1795 - 52, ext.x_advance + 56, 74, 37)
    c.set_source_rgba(0.05, 0.03, 0.03, 0.75)
    c.fill()
    c.move_to(x, 1795)
    c.set_source_rgb(1.0, 0.75, 0.45)
    c.show_text(txt)
    s.write_to_png(str(out))
    print(out)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "output" / "lastlight_ep01_cover.png"
    out.parent.mkdir(exist_ok=True)
    main(out)
