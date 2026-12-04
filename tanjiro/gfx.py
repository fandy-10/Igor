"""Графические примитивы на skia: свет, текст, чипы, кольца, частицы."""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia

W, H = 1080, 1920
FONTS = Path(__file__).resolve().parent / "fonts"

# ----------------------------------------------------------------------------- цвета
CYAN = "#5EC8FF"
GOLD = "#FFC83A"
RED = "#FF3B5C"
ORANGE = "#FF8A3D"
GREEN = "#7CFFB0"
PINK = "#FF6FAE"
WHITE = "#FFFFFF"
KEY = {"c": CYAN, "g": GOLD, "r": RED, "o": ORANGE, "n": GREEN, "p": PINK, "w": WHITE}


def col(h, a=1.0):
    if isinstance(h, tuple):
        r, g, b = h[:3]
        return skia.Color(int(r), int(g), int(b), int(max(0, min(1, a)) * 255))
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(max(0, min(1, a)) * 255))


def mix(h1, h2, k):
    def rgb(h):
        h = h.lstrip("#")
        return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    a, b = rgb(h1), rgb(h2)
    return "#" + "".join(f"{int(round(x + (y - x) * k)):02x}" for x, y in zip(a, b))


# ----------------------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lin(t, t0, t1):
    return clamp((t - t0) / max(1e-6, t1 - t0))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 3


def ease_io(x):
    x = clamp(x)
    return 3 * x * x - 2 * x * x * x


def back_out(x, s=1.9):
    x = clamp(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def pop(t, t0, dur=0.12):
    """масштаб появления 0 -> 1.12 -> 1"""
    return back_out(lin(t, t0, t0 + dur))


def rnd(seed):
    return np.random.default_rng(seed)


# ----------------------------------------------------------------------------- paint
def paint(c="#ffffff", a=1.0, stroke=0.0, blur=0.0, blend=None, shader=None, cap_round=True):
    p = skia.Paint(AntiAlias=True)
    p.setColor(col(c, a) if isinstance(c, (str, tuple)) else c)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        if cap_round:
            p.setStrokeCap(skia.Paint.kRound_Cap)
            p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if blend:
        p.setBlendMode({"add": skia.BlendMode.kPlus, "screen": skia.BlendMode.kScreen,
                        "mult": skia.BlendMode.kMultiply, "src": skia.BlendMode.kSrc}[blend])
    if shader is not None:
        p.setShader(shader)
    return p


def radial(cx, cy, r, colors, stops=None):
    return skia.GradientShader.MakeRadial(skia.Point(cx, cy), max(1, r), [col(*c) if isinstance(c, tuple) and isinstance(c[0], str) else c for c in colors], stops)


def linear(x0, y0, x1, y1, colors, stops=None):
    return skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], [col(*c) if isinstance(c, tuple) and isinstance(c[0], str) else c for c in colors], stops)


def bg_radial(cv, cx, cy, r, inner, outer, mid=None):
    cols = [col(inner), col(mid), col(outer)] if mid else [col(inner), col(outer)]
    stops = [0, 0.45, 1] if mid else None
    cv.drawRect(skia.Rect(0, 0, W, H), paint(shader=radial(cx, cy, r, cols, stops)))


def glow(cv, x, y, r, c, a=1.0, blend="add"):
    """мягкое пятно света без блюра (радиальный градиент)"""
    sh = radial(x, y, r, [col(c, a), col(c, a * 0.35), col(c, 0)], [0, 0.35, 1])
    cv.drawCircle(x, y, r, paint(shader=sh, blend=blend))


def vignette(cv, strength=0.85, cx=W / 2, cy=H * 0.45):
    sh = radial(cx, cy, H * 0.75, [col("#000000", 0), col("#000000", 0), col("#000000", strength)], [0, 0.45, 1])
    cv.drawRect(skia.Rect(0, 0, W, H), paint(shader=sh))


# ----------------------------------------------------------------------------- пути
def path_poly(pts, close=True, smooth=0.0):
    p = skia.Path()
    if not smooth:
        p.moveTo(*pts[0])
        for q in pts[1:]:
            p.lineTo(*q)
    else:  # catmull-rom -> bezier
        n = len(pts)
        P = pts + pts[:3] if close else [pts[0]] + pts + [pts[-1]]
        p.moveTo(*(P[1] if not close else pts[0]))
        rng_ = range(n) if close else range(1, n)
        for i in rng_:
            if close:
                p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            else:
                p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            k = smooth / 6
            c1 = (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
            c2 = (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
            p.cubicTo(*c1, *c2, *p2)
    if close:
        p.close()
    return p


def ellipse_path(cx, cy, rx, ry):
    p = skia.Path()
    p.addOval(skia.Rect(cx - rx, cy - ry, cx + rx, cy + ry))
    return p


def rrect_path(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x, y, x + w, y + h), r, r))
    return p


def shaded(cv, path, base, shade=None, sdx=-14, sdy=0, outline="#0b0710", ow=6.0, rim=None,
           rdx=6, rdy=0, rim_a=0.85, hi=None, hdx=0, hdy=0, alpha=1.0):
    """Тун-заливка: база + полоса тени (смещённый путь) + rim-light + контур."""
    cv.save()
    cv.clipPath(path, doAntiAlias=True)
    if shade:
        cv.drawPath(path, paint(shade, alpha))
        m = skia.Matrix.Translate(sdx, sdy)
        p2 = skia.Path(path)
        p2.transform(m)
        cv.drawPath(p2, paint(base, alpha))
    else:
        cv.drawPath(path, paint(base, alpha))
    if rim:
        p4 = skia.Path(path)
        p4.transform(skia.Matrix.Translate(rdx, rdy))
        cv.save()
        cv.clipPath(p4, skia.ClipOp.kDifference, True)
        cv.drawPath(path, paint(rim, rim_a * alpha, blend="screen"))
        cv.restore()
    cv.restore()
    if outline and ow:
        cv.drawPath(path, paint(outline, alpha, stroke=ow))


# ----------------------------------------------------------------------------- шрифты/текст
@lru_cache(None)
def tf(name):
    files = {"mont": "Montserrat_900Black.ttf", "mont8": "Montserrat_800ExtraBold.ttf",
             "monti": "Montserrat_900Black_Italic.ttf", "osw": "Oswald_700Bold.ttf",
             "osw6": "Oswald_600SemiBold.ttf", "cav": "Caveat_700Bold.ttf", "russo": "RussoOne_400Regular.ttf",
             "jp": "IPAGothic_tanjiro.ttf", "jps": "IPAGothic_tanjiro.ttf"}
    return skia.Typeface.MakeFromFile(str(FONTS / files[name]))


@lru_cache(None)
def font(name, size):
    f = skia.Font(tf(name), size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    return f


def text_w(s, fname, size, tracking=0.0):
    f = font(fname, size)
    return f.measureText(s) + tracking * max(0, len(s) - 1)


def draw_text_raw(cv, s, x, y, f, p, tracking=0.0):
    if not tracking:
        cv.drawString(s, x, y, f, p)
        return
    for ch in s:
        cv.drawString(ch, x, y, f, p)
        x += f.measureText(ch) + tracking


def text(cv, s, x, y, fname="mont", size=60, c=WHITE, a=1.0, align="c", tracking=0.0,
         shadow=0.65, outline=0.0, ocol="#000000", ca=0.0, glow_c=None, glow_r=0.0,
         grad=None, scale=1.0, skew=0.0, rot=0.0, blur=0.0, extrude=0, ex_col="#000000"):
    """Текст: тень, обводка, хром. аберрация, свечение, градиент, экструзия (3D)."""
    if a <= 0.003 or not s:
        return 0
    f = font(fname, size)
    w = text_w(s, fname, size, tracking)
    ox = {"c": -w / 2, "l": 0, "r": -w}[align]
    cv.save()
    cv.translate(x, y)
    if rot:
        cv.rotate(rot)
    if scale != 1.0:
        cv.scale(scale, scale)
    if skew:
        cv.skew(skew, 0)
    bx, by = ox, size * 0.36  # базовая линия ~ центр строки
    if glow_c and glow_r:
        draw_text_raw(cv, s, bx, by, f, paint(glow_c, a * 0.75, blur=glow_r, blend="screen"), tracking)
    if shadow:
        draw_text_raw(cv, s, bx + size * 0.03, by + size * 0.06, f, paint("#000000", a * shadow, blur=size * 0.08), tracking)
    for i in range(extrude, 0, -1):
        draw_text_raw(cv, s, bx + i * 0.9, by + i * 1.2, f, paint(ex_col, a), tracking)
    if outline:
        draw_text_raw(cv, s, bx, by, f, paint(ocol, a, stroke=outline), tracking)
    if ca:
        draw_text_raw(cv, s, bx - ca, by, f, paint("#ff2a3a", a * 0.85, blend="screen", blur=blur), tracking)
        draw_text_raw(cv, s, bx + ca, by, f, paint("#20e8ff", a * 0.85, blend="screen", blur=blur), tracking)
    p = paint(c, a, blur=blur)
    if grad:
        p.setShader(linear(0, by - size * 0.75, 0, by + size * 0.05, [col(grad[0], a), col(grad[1], a)]))
    draw_text_raw(cv, s, bx, by, f, p, tracking)
    cv.restore()
    return w * scale


def title(cv, s, t, t0, x=W / 2, y=170, size=150, c=WHITE, grad=("#ffffff", "#bcd7ee"), a=1.0,
          align="c", ca=4.0, glow_c="#9fd3ff", fname="osw", intro=0.12, tint=CYAN, extrude=0, ex_col="#000",
          skew=0.0, shake=0.0, t1=None, out=0.15):
    """Тайтл-слово: появляется из блюра (увеличен, в цвете) и садится на место."""
    if t < t0:
        return
    k = lin(t, t0, t0 + intro)
    alpha = a * ease_out(k)
    if t1 is not None:
        alpha *= 1 - lin(t, t1 - out, t1)
    sc = 1.18 - 0.18 * ease_out(k)
    bl = (1 - k) * 10
    cc = mix(tint, c, ease_out(k)) if tint else c
    jx = jy = 0
    if shake:
        r = rnd(int(t * 60))
        jx, jy = r.normal(0, shake, 2)
    text(cv, s, x + jx, y + jy, fname, size, cc, alpha, align, tracking=size * 0.02, ca=ca, glow_c=glow_c,
         glow_r=size * 0.12, grad=grad if k > 0.6 else None, scale=sc, blur=bl, shadow=0.8,
         extrude=extrude, ex_col=ex_col, skew=skew)


def chip(cv, s, x, y, c=CYAN, size=34, a=1.0, fill="#0a0d18", fill_a=0.65, align="c", fname="osw",
         pad=(22, 12), radius=12, tc=None, scale=1.0):
    if a <= 0.003:
        return
    w = text_w(s, fname, size, size * 0.04)
    bw, bh = w + pad[0] * 2, size + pad[1] * 2
    ox = {"c": -bw / 2, "l": 0, "r": -bw}[align]
    cv.save()
    cv.translate(x, y)
    cv.scale(scale, scale)
    r = skia.RRect.MakeRectXY(skia.Rect(ox, -bh / 2, ox + bw, bh / 2), radius, radius)
    cv.drawRRect(r, paint(fill, fill_a * a))
    cv.drawRRect(r, paint(c, a * 0.5, stroke=5, blur=5, blend="screen"))
    cv.drawRRect(r, paint(c, a, stroke=2.2))
    cv.restore()
    text(cv, s, x + (ox + bw / 2) * scale, y, fname, size * scale, tc or c, a, "c", tracking=size * 0.04 * scale, shadow=0.0)
    return bw * scale


# ----------------------------------------------------------------------------- эффекты
def ring(cv, cx, cy, t, t0, dur=0.42, max_r=900, c=WHITE, width=5, a=1.0):
    if t < t0 or t > t0 + dur:
        return
    k = clamp((t - t0) / dur)
    r = 20 + (max_r - 20) * ease_out(k)
    al = a * max(0.0, 1 - k) ** 1.3
    cv.drawCircle(cx, cy, r, paint(c, al * 0.55, stroke=width * 4, blur=width * 2.5, blend="screen"))
    cv.drawCircle(cx, cy, r, paint(c, al, stroke=width * (1.2 - 0.6 * k)))


def rings(cv, cx, cy, t, t0, c=WHITE, max_r=900, n=2, delay=0.11, **kw):
    for i in range(n):
        ring(cv, cx, cy, t, t0 + i * delay, c=c, max_r=max_r * (1 - 0.18 * i), **kw)


def bokeh(cv, t, seed=1, n=18, colors=("#ff6fae", "#9b7bff", "#5ec8ff"), rmin=18, rmax=70, a=0.22,
          area=(0, 0, W, H), speed=18):
    r_ = rnd(seed)
    x0, y0, x1, y1 = area
    for i in range(n):
        x = r_.uniform(x0, x1)
        y = r_.uniform(y0, y1)
        rr = r_.uniform(rmin, rmax)
        ph = r_.uniform(0, 6.28)
        vx, vy = r_.normal(0, 1), -abs(r_.normal(0.6, 0.4))
        xx = (x + vx * speed * t + 8 * math.sin(t * 0.7 + ph) - x0) % (x1 - x0) + x0
        yy = (y + vy * speed * t - y0) % (y1 - y0) + y0
        cc = colors[i % len(colors)]
        aa = a * (0.6 + 0.4 * math.sin(t * 1.3 + ph))
        sh = radial(xx, yy, rr, [col(cc, aa), col(cc, aa * 0.8), col(cc, 0)], [0, 0.75, 1])
        cv.drawCircle(xx, yy, rr, paint(shader=sh, blend="screen"))


def embers(cv, t, seed=3, n=40, c="#ff5a3a", area=(0, 300, W, H), size=(2, 6), speed=160, a=0.9):
    r_ = rnd(seed)
    x0, y0, x1, y1 = area
    for i in range(n):
        x = r_.uniform(x0, x1)
        y = r_.uniform(y0, y1)
        s = r_.uniform(*size)
        sp = speed * r_.uniform(0.5, 1.3)
        ph = r_.uniform(0, 6.28)
        yy = (y - sp * t - y0) % (y1 - y0) + y0
        xx = x + 25 * math.sin(t * 2 + ph)
        aa = a * (0.5 + 0.5 * math.sin(t * 5 + ph))
        cv.drawCircle(xx, yy, s * 2.5, paint(c, aa * 0.35, blur=s * 1.5, blend="add"))
        cv.drawCircle(xx, yy, s, paint("#ffd9b0", aa, blend="add"))


def speed_lines(cv, cx, cy, t, n=70, c=WHITE, a=0.5, r0=420, seed=5):
    r_ = rnd(seed + int(t * 20))
    for i in range(n):
        ang = r_.uniform(0, 6.283)
        L = r_.uniform(300, 900)
        rr = r0 + r_.uniform(0, 300)
        w = r_.uniform(1, 3.5)
        x0, y0 = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr
        x1, y1 = cx + math.cos(ang) * (rr + L), cy + math.sin(ang) * (rr + L)
        cv.drawLine(x0, y0, x1, y1, paint(c, a * r_.uniform(0.3, 1), stroke=w))


def bat(cv, x, y, s, flap, c="#05030a", a=1.0):
    """силуэт летучей мыши, flap 0..1"""
    up = math.sin(flap * 6.283) * 0.6
    pts = [(0, -6), (8, -14), (22, -10 - 18 * up), (40, -16 - 30 * up), (52, -4 - 22 * up), (44, 0 - 10 * up),
           (36, 6 - 6 * up), (24, 2), (12, 10), (0, 6), (-12, 10), (-24, 2), (-36, 6 - 6 * up), (-44, 0 - 10 * up),
           (-52, -4 - 22 * up), (-40, -16 - 30 * up), (-22, -10 - 18 * up), (-8, -14)]
    p = path_poly([(x + px * s, y + py * s) for px, py in pts], smooth=0.6)
    cv.drawPath(p, paint(c, a))


def moon(cv, x, y, r, c="#fff1d6", halo="#ffb3a0", a=1.0):
    glow(cv, x, y, r * 4.0, halo, 0.35 * a)
    glow(cv, x, y, r * 2.0, c, 0.45 * a)
    cv.drawCircle(x, y, r, paint(c, a))
    for dx, dy, rr in ((-0.3, -0.2, 0.22), (0.25, 0.15, 0.16), (-0.05, 0.4, 0.1), (0.35, -0.35, 0.08)):
        cv.drawCircle(x + dx * r, y + dy * r, rr * r, paint("#e8cfae", 0.55 * a))


def heat_waves(cv, x, y, t, n=3, c=WHITE, a=0.6, h=120, sp=36):
    for i in range(n):
        xx = x + (i - (n - 1) / 2) * sp
        pts = []
        for k in range(12):
            yy = y - k * h / 11
            pts.append((xx + 9 * math.sin(k * 0.9 + t * 7 + i), yy))
        cv.drawPath(path_poly(pts, close=False, smooth=1.0), paint(c, a * (0.6 + 0.4 * math.sin(t * 3 + i)), stroke=5))


def photon(cv, x, y, r=10, c="#ffe39a", a=1.0, trail=None):
    if trail:
        tx, ty = trail
        sh = linear(tx, ty, x, y, [col(c, 0), col(c, 0.8 * a)])
        cv.drawLine(tx, ty, x, y, paint(stroke=r * 0.9, shader=sh, blend="add"))
    glow(cv, x, y, r * 5, c, 0.8 * a)
    cv.drawCircle(x, y, r, paint("#ffffff", a, blend="add"))


def counter_str(v, unit="", sep=" ", dec=0):
    if dec:
        s = f"{v:.{dec}f}".replace(".", ",")
    else:
        s = f"{int(round(v)):,}".replace(",", sep)
    return s + unit


def comic(cv, s, x, y, t, t0, size=110, c=WHITE, rot=-0.18, oc="#1a0c22", fill_g=None, dur=None, a=1.0):
    if t < t0 or (dur and t > t0 + dur):
        return
    sc = pop(t, t0, 0.14)
    al = a
    if dur:
        al *= 1 - lin(t, t0 + dur - 0.12, t0 + dur)
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(rot))
    text(cv, s, 0, 0, "monti", size, c, al, "c", outline=size * 0.16, ocol=oc, scale=sc, shadow=0.7,
         grad=fill_g, glow_c=c, glow_r=size * 0.1)
    cv.restore()


def hud_card(cv, x, y, w, h, a=1.0, c="#a8c8ff", title_s=None, title_c=None):
    r = skia.RRect.MakeRectXY(skia.Rect(x, y, x + w, y + h), 16, 16)
    cv.drawRRect(r, paint("#070a14", 0.72 * a))
    cv.drawRRect(r, paint(c, 0.55 * a, stroke=2))
    if title_s:
        text(cv, title_s, x + 22, y + 34, "osw", 30, title_c or c, a, "l", tracking=1.5, shadow=0)


def bar(cv, x, y, w, h, frac, c, a=1.0, bg="#1a2236", glow_on=True):
    r = skia.RRect.MakeRectXY(skia.Rect(x, y, x + w, y + h), h / 2, h / 2)
    cv.drawRRect(r, paint(bg, 0.9 * a))
    fw = max(h, w * clamp(frac))
    r2 = skia.RRect.MakeRectXY(skia.Rect(x, y, x + fw, y + h), h / 2, h / 2)
    if glow_on:
        cv.drawRRect(r2, paint(c, 0.6 * a, blur=h * 0.8, blend="screen"))
    cv.drawRRect(r2, paint(c, a))


def badge(cv, n, label, x, y, c, a=1.0, t=0, t0=0):
    """бейдж совета: круг с номером + подпись узким капсом"""
    sc = pop(t, t0, 0.16)
    cv.save()
    cv.translate(x, y)
    cv.scale(sc, sc)
    cv.drawCircle(0, 0, 44, paint(c, 0.55 * a, blur=14, blend="screen"))
    cv.drawCircle(0, 0, 40, paint(c, a))
    cv.drawCircle(0, 0, 40, paint("#ffffff", 0.5 * a, stroke=3))
    text(cv, str(n), 0, 2, "osw", 52, "#10131c", a, "c", shadow=0)
    cv.restore()
    text(cv, label, x + 66, y, "osw", 50, WHITE, a * ease_out(lin(t, t0 + 0.05, t0 + 0.2)), "l", tracking=1.5,
         shadow=0.8, ca=2.0)


def check(cv, x, y, s=1.0, c="#7CFFB0", a=1.0):
    """галочка (рисуется путём: в шрифтах нет знака ✓)"""
    p = path_poly([(x - 26 * s, y), (x - 8 * s, y + 18 * s), (x + 28 * s, y - 22 * s)], close=False)
    cv.drawPath(p, paint(c, 0.5 * a, stroke=18 * s, blur=8 * s, blend="screen"))
    cv.drawPath(p, paint(c, a, stroke=10 * s))


def cross(cv, x, y, s=1.0, c="#FF3B5C", a=1.0):
    for dx in (-1, 1):
        cv.drawLine(x - 20 * s, y - 20 * s * dx, x + 20 * s, y + 20 * s * dx, paint(c, 0.5 * a, stroke=16 * s, blur=6 * s, blend="screen"))
        cv.drawLine(x - 20 * s, y - 20 * s * dx, x + 20 * s, y + 20 * s * dx, paint(c, a, stroke=9 * s))
