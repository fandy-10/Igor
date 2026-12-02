#!/usr/bin/env python3
"""
Аватарка канала в стиле «Последнего света»: Яся смотрит в камеру, позади — мёртвое солнце,
его корона обрамляет голову как нимб; снизу — рыжий свет фальшивого сердца. Безопасная зона под круг.

  python lastlight/avatar.py              -> renders/channel_avatar.png (1024x1024) + _800.png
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
from cover import _Layer  # noqa: E402
from ep01 import FAKE, YAS  # noqa: E402
from rig import Face, Pose, solve  # noqa: E402

T = 8.6          # момент между выдохами (без облачка пара у лица)
CX, CY = 540, 960          # центр квадрата (кадр 1080x1920 -> кроп 1080x1080)
HEAD_Y = 850
SCALE = 2.6


def pose():
    f = Face(open_l=1.03, open_r=1.03, pupil=1.08, worry=0.35, brow_l=0.25, brow_r=0.25, smile=0.18, mouth_open=0.0,
             gaze_x=-0.12, gaze_y=0.05, blush=1.0)
    p = Pose(x=CX + 10, y=0, s=SCALE, turn=0.22, head_turn=0.26, head_look=0.05, head_tilt=-0.05, t=T, fake=True,
             light=0.75, light_col=FAKE, light_flicker=0.0, face=f, seed=80, wind=0.45)
    p.arm_l = (0.15, 0.3)
    p.arm_r = (0.1, 0.4)
    j = solve(p, YAS.dims)
    p.y = HEAD_Y - j.head[1] * SCALE
    return p


def backlight(p):
    """Контровой свет со всех сторон силуэта — от короны солнца за спиной."""
    lay = _Layer()
    YAS.draw(lay, p)
    a = core.surface_to_np(lay.base)[..., 3].astype(np.float32) / 255.0
    edge = np.zeros_like(a)
    for dy, dx, k in ((14, 0, 1.0), (8, 10, 0.7), (8, -10, 0.7), (-6, 12, 0.35), (-6, -12, 0.35)):
        edge = np.maximum(edge, k * np.clip(a - nd_shift(a, (dy, dx), order=1), 0, 1))
    edge = gaussian_filter(edge, 2.4) * a
    # сильнее сверху (ближе к солнцу), слабее внизу
    ys = np.linspace(1, 0, H, dtype=np.float32)[:, None]
    edge *= np.clip(0.35 + 1.1 * ys, 0, 1.3)
    col = np.array([0.32, 0.55, 1.0], np.float32)   # BGR — огненно-оранжевый
    rgb = edge[..., None] * col * 0.9
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, out.get_data())
    buf[..., :3] = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    buf[..., 3] = (np.clip(rgb.max(axis=2), 0, 1) * 255).astype(np.uint8)
    out.mark_dirty()
    return out


def main(out_dir):
    core.BOIL[0] = 0
    YAS.iris_r = 0.74
    YAS.brow_th = 0.078
    fr = Frame((0.2, 0.2, 0.33))
    Cam(540, 960, 1.0).apply(fr)
    sky(fr, 300, 1700, top=hexc("05060d"), mid=hexc("140f22"), hor=hexc("2a1624"), stars=1.0, t=T, x0=-50, x1=1150,
        seed=4)
    # мёртвое солнце за головой — корона как нимб
    dead_sun(fr, CX, HEAD_Y - 30, 345, T, halo_k=1.5, crack_k=1.3)
    # глаза Погасших во тьме у нижнего края
    e = fr.ectx
    for i in range(26):
        z = rnd(i, 41)
        x = rnd(i, 42) * W
        y = 1180 + 300 * z
        if 250 < x < 830:
            continue
        s = 0.6 + 0.9 * z
        for sx in (-1, 1):
            core.circle(e, x + sx * 7 * s, y, 2.4 * s)
            e.set_source_rgba(0.85, 0.95, 1.0, 0.6 + 0.3 * z)
            e.fill()
        glow(e, x, y, 24 * s, (0.55, 0.8, 1.0), a=0.15)
    p = pose()
    YAS.draw(fr, p)
    j = solve(p, YAS.dims)
    cx, cy = YAS.chest_center(j, p)
    wx, wy = p.x + cx * p.s, p.y + cy * p.s
    fx.embers(fr.ctx, fr.ectx, T, wx, wy - 30, n=16, spread=380, rise=520, seed=31, col=(1.0, 0.62, 0.3), k=0.75,
              life=3.0)
    ident(fr)
    fx.snow(fr.ctx, T, wind=0.45, density=0.55, layers=(0, 1))
    fr.add_light(CX, HEAD_Y - 40, 900, (0.9, 0.45, 0.35), k=0.18)
    fr.add_light(80, 500, 900, (0.45, 0.55, 0.85), k=0.18)
    fr.apply_light()
    c = fr.ctx
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    c.set_source_surface(backlight(p), 0, 0)
    c.paint()
    c.restore()
    fr.compose_emit()
    data = finish(fr.base, 0, bloom=1.0, grade=default_grade, grain=0.01, vignette=False)
    arr = np.frombuffer(data, np.uint8).reshape(H, W, 4)
    sq = arr[CY - 540:CY + 540, :, :].copy()
    # мягкая круговая виньетка (под круглую обрезку соцсетей)
    yy, xx = np.mgrid[0:1080, 0:1080].astype(np.float32)
    d = np.sqrt((xx - 540) ** 2 + (yy - 540) ** 2) / 540
    v = 1 - 0.55 * np.clip((d - 0.62) / 0.5, 0, 1) ** 1.5
    sq[..., :3] = (sq[..., :3].astype(np.float32) * v[..., None]).astype(np.uint8)
    surf = cairo.ImageSurface.create_for_data(bytearray(sq.tobytes()), cairo.FORMAT_ARGB32, 1080, 1080)
    out_dir.mkdir(parents=True, exist_ok=True)
    for size, name in ((1024, "channel_avatar.png"), (800, "channel_avatar_800.png")):
        o = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        cc = cairo.Context(o)
        cc.scale(size / 1080, size / 1080)
        pat = cairo.SurfacePattern(surf)
        pat.set_filter(cairo.FILTER_BEST)
        cc.set_source(pat)
        cc.paint()
        o.write_to_png(str(out_dir / name))
        print(out_dir / name)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "renders")
