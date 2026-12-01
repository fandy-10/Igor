"""
Погода и атмосфера: пепельный снег (3 слоя глубины), туман из шумовой текстуры, искры, лучи.
"""
from __future__ import annotations

import math

import cairo
import numpy as np

from core import H, TAU, W, circle, clamp, fbm1, glow, lerp, noise1, radial, rnd

_CACHE = {}


def wind_at(t, base=0.35, gust=0.5, seed=1):
    """Ветер: основной + порывы."""
    g = fbm1(t * 0.18, seed)
    gg = max(0.0, fbm1(t * 0.35 + 10, seed + 3)) ** 2 * 2
    return base + gust * g + gust * gg


def snow(ctx, t, cam_x=0.0, cam_y=0.0, wind=0.4, density=1.0, seed=5, layers=(0, 1, 2), col=(0.86, 0.85, 0.88),
         area=(W, H), speed=1.0, near_k=1.0):
    """Пепельный снег в экранных координатах (ctx — без камеры). cam_* — для параллакса."""
    w, h = area
    specs = {
        0: dict(n=int(420 * density), r=(1.0, 2.2), v=(40, 70), a=(0.35, 0.6), par=0.25, blur=False),
        1: dict(n=int(170 * density), r=(2.4, 4.4), v=(80, 130), a=(0.55, 0.85), par=0.6, blur=False),
        2: dict(n=int(26 * density * near_k), r=(9, 22), v=(160, 240), a=(0.25, 0.45), par=1.4, blur=True),
    }
    for L in layers:
        sp = specs[L]
        for i in range(sp["n"]):
            k = i * 7 + L * 10007 + seed * 131
            r = lerp(*sp["r"], rnd(k, 1))
            v = lerp(*sp["v"], rnd(k, 2)) * speed
            x0 = rnd(k, 3) * (w + 200)
            y0 = rnd(k, 4) * (h + 200)
            ph = rnd(k, 5) * TAU
            sway = 18 + 30 * rnd(k, 6)
            y = (y0 + v * t - cam_y * sp["par"]) % (h + 200) - 100
            x = (x0 + wind * v * 0.9 * t + sway * math.sin(t * (0.6 + rnd(k, 7)) + ph) - cam_x * sp["par"]) % (w + 200) - 100
            a = lerp(*sp["a"], rnd(k, 8))
            if sp["blur"]:
                ctx.set_source(radial(x, y, r, [(0, (col[0], col[1], col[2], a)), (1, (col[0], col[1], col[2], 0))]))
                ctx.rectangle(x - r, y - r, 2 * r, 2 * r)
                ctx.fill()
            else:
                # хлопья пепла слегка неправильной формы
                ctx.set_source_rgba(col[0], col[1], col[2], a)
                ctx.save()
                ctx.translate(x, y)
                ctx.rotate(ph + t * (rnd(k, 9) - 0.5) * 2)
                ctx.scale(1.0, 0.6 + 0.4 * rnd(k, 10))
                circle(ctx, 0, 0, r)
                ctx.restore()
                ctx.fill()


def _noise_tex(w, h, scale, seed, octaves=4):
    key = ("noise", w, h, scale, seed)
    if key in _CACHE:
        return _CACHE[key]
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gw, gh = max(2, int(w / scale * 2 ** o)), max(2, int(h / scale * 2 ** o))
        g = rng.random((gh + 1, gw + 1)).astype(np.float32)
        g[:, -1] = g[:, 0]
        g[-1, :] = g[0, :]
        ys = np.linspace(0, gh, h, endpoint=False)
        xs = np.linspace(0, gw, w, endpoint=False)
        yi, xi = ys.astype(int), xs.astype(int)
        yf, xf = ys - yi, xs - xi
        yf = yf * yf * (3 - 2 * yf)
        xf = xf * xf * (3 - 2 * xf)
        a = g[yi][:, xi]
        b = g[yi][:, xi + 1]
        c = g[yi + 1][:, xi]
        d = g[yi + 1][:, xi + 1]
        v = (a * (1 - xf) + b * xf) * (1 - yf)[:, None] + (c * (1 - xf) + d * xf) * yf[:, None]
        acc += amp * v
        tot += amp
        amp *= 0.5
    acc /= tot
    _CACHE[key] = acc
    return acc


def fog_surface(w, h, scale, seed, col, contrast=1.8, bias=-0.35):
    key = ("fogsurf", w, h, scale, seed, col, contrast, bias)
    if key in _CACHE:
        return _CACHE[key]
    n = _noise_tex(w, h, scale, seed)
    a = np.clip((n - 0.5) * contrast + 0.5 + bias, 0, 1)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    buf = np.ndarray((h, w, 4), np.uint8, surf.get_data())
    a8 = (a * 255).astype(np.uint8)
    buf[..., 0] = (a * col[2] * 255).astype(np.uint8)
    buf[..., 1] = (a * col[1] * 255).astype(np.uint8)
    buf[..., 2] = (a * col[0] * 255).astype(np.uint8)
    buf[..., 3] = a8
    surf.mark_dirty()
    _CACHE[key] = surf
    return surf


def fog_band(ctx, t, y0, y1, speed=12.0, scale=260, seed=3, col=(0.62, 0.66, 0.8), alpha_k=0.6, cam_x=0.0,
             par=1.0, x_range=(0, W)):
    """Полоса тумана между y0 и y1 (экранные координаты), прокручивается ветром."""
    tw, th = 1024, 512
    surf = fog_surface(tw, th, scale, seed, col)
    hgt = y1 - y0
    sy = hgt / th
    sx = sy * 1.6
    off = (speed * t - cam_x * par) % (tw * sx)
    ctx.save()
    ctx.rectangle(x_range[0], y0, x_range[1] - x_range[0], hgt)
    ctx.clip()
    # мягкие края по вертикали через маску
    mask = cairo.LinearGradient(0, y0, 0, y1)
    mask.add_color_stop_rgba(0, 0, 0, 0, 0)
    mask.add_color_stop_rgba(0.35, 0, 0, 0, alpha_k)
    mask.add_color_stop_rgba(0.7, 0, 0, 0, alpha_k)
    mask.add_color_stop_rgba(1, 0, 0, 0, 0)
    xx = x_range[0] - off
    while xx < x_range[1]:
        pat = cairo.SurfacePattern(surf)
        pat.set_matrix(cairo.Matrix(1 / sx, 0, 0, 1 / sy, -xx / sx, -y0 / sy))
        pat.set_filter(cairo.FILTER_BILINEAR)
        ctx.set_source(pat)
        ctx.mask(mask)
        xx += tw * sx
    ctx.restore()


def embers(ctx, ectx, t, x, y, n=12, spread=60, rise=160, seed=0, col=(1.0, 0.6, 0.25), k=1.0, life=2.5):
    """Искры, поднимающиеся от источника."""
    for i in range(n):
        ph = (t / life + rnd(i, seed)) % 1.0
        px = x + (rnd(i, seed + 1) - 0.5) * spread + 30 * math.sin(t * 2 + i) * ph
        py = y - ph * rise * (0.6 + 0.8 * rnd(i, seed + 2))
        a = math.sin(math.pi * ph) * k
        r = 1.6 + 2.2 * rnd(i, seed + 3)
        for c, kk in ((ctx, 1.0), (ectx, 0.8)):
            if c is None:
                continue
            c.set_source_rgba(col[0], col[1], col[2], a * kk)
            circle(c, px, py, r)
            c.fill()
        if ectx is not None:
            glow(ectx, px, py, r * 6, col, a=0.35 * a, falloff=2)


def god_rays(ectx, x, y, ang, length, width, col, a=0.25, n=5, t=0.0, seed=0):
    for i in range(n):
        da = (i - (n - 1) / 2) * width / max(n - 1, 1) + 0.03 * math.sin(t * 0.7 + i + seed)
        aa = ang + da
        g = cairo.LinearGradient(x, y, x + math.cos(aa) * length, y + math.sin(aa) * length)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], a * (0.6 + 0.4 * math.sin(t * 0.9 + i * 1.7 + seed)))
        g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ectx.set_source(g)
        w = 0.05
        ectx.move_to(x, y)
        ectx.line_to(x + math.cos(aa - w) * length, y + math.sin(aa - w) * length)
        ectx.line_to(x + math.cos(aa + w) * length, y + math.sin(aa + w) * length)
        ectx.close_path()
        ectx.fill()
