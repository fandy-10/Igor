"""
Ядро рисовалки «Последнего света»: математика, шум, рукотворный контур, свет, пост-обработка.

Всё рисуется pycairo в кадр 1080x1920 (9:16). Освещение — «карта света»: сцена
рисуется в полных цветах, затем умножается на карту (тёмный эмбиент + тёплые
радиальные источники — искры в груди людей), сверху добавляются светящиеся
элементы и блум.
"""
from __future__ import annotations

import math
from contextlib import contextmanager

import cairo
import numpy as np

W, H = 1080, 1920
FPS = 30
TAU = math.tau

# Номер «кипения» линии (меняется каждые 3 кадра: рисованная анимация «на троечках»)
BOIL = [0]


# --------------------------------------------------------------------------- #
# Математика
# --------------------------------------------------------------------------- #
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def smoother(t):
    t = clamp(t)
    return t * t * t * (t * (t * 6 - 15) + 10)


def ease_out(t, p=3):
    t = clamp(t)
    return 1 - (1 - t) ** p


def ease_in(t, p=3):
    t = clamp(t)
    return t ** p


def ease_io(t):
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def back_out(t, s=1.7):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def remap(x, a, b, c=0.0, d=1.0):
    if b == a:
        return d
    return lerp(c, d, clamp((x - a) / (b - a)))


def win(t, a, b, fade=0.3):
    """Окно 0..1: плавно включается в a, выключается в b."""
    return smooth((t - a) / fade) * (1 - smooth((t - (b - fade)) / fade))


def pulse(t, t0, attack=0.05, decay=0.5):
    if t < t0:
        return 0.0
    d = t - t0
    if d < attack:
        return d / attack
    return math.exp(-(d - attack) / decay)


def _hash(i, seed=0):
    x = (int(i) * 374761393 + int(seed) * 668265263 + 0x9E3779B9) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    x ^= x >> 16
    return (x & 0xFFFFFF) / 0xFFFFFF


def rnd(i, seed=0, a=0.0, b=1.0):
    return a + (b - a) * _hash(i, seed)


def noise1(x, seed=0):
    i = math.floor(x)
    f = x - i
    u = f * f * (3 - 2 * f)
    return lerp(_hash(i, seed), _hash(i + 1, seed), u) * 2 - 1


def fbm1(x, seed=0, octaves=3):
    v, a, fr, n = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        v += a * noise1(x * fr, seed + o * 31)
        n += a
        a *= 0.5
        fr *= 2.03
    return v / n


def _h2(ix, iy, seed):
    return _hash(ix * 7919 + iy * 104729, seed)


def noise2(x, y, seed=0):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _h2(ix, iy, seed)
    b = _h2(ix + 1, iy, seed)
    c = _h2(ix, iy + 1, seed)
    d = _h2(ix + 1, iy + 1, seed)
    return lerp(lerp(a, b, ux), lerp(c, d, ux), uy) * 2 - 1


# --------------------------------------------------------------------------- #
# Цвет
# --------------------------------------------------------------------------- #
def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def mix(c1, c2, t):
    t = clamp(t)
    a1 = c1[3] if len(c1) > 3 else 1.0
    a2 = c2[3] if len(c2) > 3 else 1.0
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t), lerp(a1, a2, t))


def shade(c, k):
    """k<1 темнее, k>1 светлее (к белому)."""
    a = c[3] if len(c) > 3 else 1.0
    if k <= 1:
        return (c[0] * k, c[1] * k, c[2] * k, a)
    k = k - 1
    return (lerp(c[0], 1, k), lerp(c[1], 1, k), lerp(c[2], 1, k), a)


def alpha(c, a):
    return (c[0], c[1], c[2], a)


INK = hexc("1c1216")
WHITE = (1, 1, 1, 1)


def src(ctx, c):
    if isinstance(c, cairo.Pattern):
        ctx.set_source(c)
    elif len(c) == 3:
        ctx.set_source_rgb(*c)
    else:
        ctx.set_source_rgba(*c)


# --------------------------------------------------------------------------- #
# Контур «от руки»
# --------------------------------------------------------------------------- #
def ctx_scale(ctx):
    xx, yx, xy, yy, _, _ = ctx.get_matrix()
    return math.sqrt(abs(xx * yy - xy * yx)) or 1.0


def line_px(s, base=4.6):
    """Толщина линии на экране в зависимости от масштаба персонажа."""
    return base * (s ** 0.62)


def wobble(ctx, amp_px=1.4, freq=0.018, seed=0, boil=True):
    """Перекладывает текущий путь с лёгким дрожанием (шум по позиции)."""
    s = ctx_scale(ctx)
    amp = amp_px / s
    f = freq * s
    sd = seed + (BOIL[0] * 101 if boil else 0)
    ctx.set_tolerance(0.35 / s * 2)
    path = ctx.copy_path_flat()
    ctx.new_path()
    for kind, pts in path:
        if kind == cairo.PATH_MOVE_TO:
            x, y = pts
            ctx.move_to(x + amp * noise2(x * f, y * f, sd), y + amp * noise2(x * f, y * f, sd + 7))
        elif kind == cairo.PATH_LINE_TO:
            x, y = pts
            ctx.line_to(x + amp * noise2(x * f, y * f, sd), y + amp * noise2(x * f, y * f, sd + 7))
        elif kind == cairo.PATH_CLOSE_PATH:
            ctx.close_path()


def ink(ctx, fill=None, lw=1.0, col=INK, wob=1.3, seed=0, line_base=4.6, keep=False):
    """Залить и обвести текущий путь. lw — множитель толщины."""
    s = ctx_scale(ctx)
    if wob:
        wobble(ctx, wob, seed=seed)
    if fill is not None:
        src(ctx, fill)
        if lw:
            ctx.fill_preserve()
        else:
            if keep:
                ctx.fill_preserve()
            else:
                ctx.fill()
            return
    if lw:
        ctx.set_line_width(line_px(s, line_base) * lw / s)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        src(ctx, col)
        if keep:
            ctx.stroke_preserve()
        else:
            ctx.stroke()


def occlude(ectx, pathfn, even_odd=False):
    """Стирает свечение под непрозрачной формой (дом, стена), нарисованной поверх."""
    ectx.save()
    ectx.set_operator(cairo.OPERATOR_DEST_OUT)
    ectx.set_source_rgba(0, 0, 0, 1)
    ectx.new_path()
    pathfn(ectx)
    if even_odd:
        ectx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ectx.fill()
    ectx.restore()


def occlude_figure(ectx, j, head_r, body_w=70, hem=50, limb_w=42):
    """Стирает свечение позади силуэта персонажа (персонаж непрозрачен для дальнего света)."""
    ectx.save()
    ectx.set_operator(cairo.OPERATOR_DEST_OUT)
    ectx.set_source_rgba(0, 0, 0, 1)
    hx, hy = j.head
    ectx.new_path()
    ellipse(ectx, hx, hy - head_r * 0.05, head_r * 1.12, head_r * 1.18)
    ectx.fill()
    nx, ny = j.neck
    px, py = j.hip
    poly(ectx, [(nx - body_w * 0.8, ny), (nx + body_w * 0.8, ny), (px + body_w, py + hem), (px - body_w, py + hem)])
    ectx.fill()
    for a, b, c in ((j.sh_n, j.el_n, j.wr_n), (j.sh_f, j.el_f, j.wr_f), (j.hp_n, j.kn_n, j.an_n), (j.hp_f, j.kn_f, j.an_f)):
        ectx.new_path()
        poly(ectx, tube([a, b, c], [limb_w, limb_w * 0.9, limb_w * 0.8], caps=True))
        ectx.fill()
    ectx.restore()


def stroke(ctx, lw=1.0, col=INK, wob=1.0, seed=0, line_base=4.6):
    ink(ctx, None, lw=lw, col=col, wob=wob, seed=seed, line_base=line_base)


@contextmanager
def saved(ctx):
    ctx.save()
    try:
        yield ctx
    finally:
        ctx.restore()


@contextmanager
def clipped(ctx, pathfn):
    ctx.save()
    ctx.new_path()
    pathfn(ctx)
    ctx.clip()
    try:
        yield ctx
    finally:
        ctx.restore()


# --------------------------------------------------------------------------- #
# Геометрия
# --------------------------------------------------------------------------- #
def ellipse(ctx, cx, cy, rx, ry, rot=0.0):
    ctx.save()
    ctx.translate(cx, cy)
    if rot:
        ctx.rotate(rot)
    ctx.scale(max(rx, 1e-3), max(ry, 1e-3))
    ctx.new_sub_path()
    ctx.arc(0, 0, 1, 0, TAU)
    ctx.close_path()
    ctx.restore()


def circle(ctx, cx, cy, r):
    ctx.new_sub_path()
    ctx.arc(cx, cy, max(r, 1e-3), 0, TAU)
    ctx.close_path()


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def catmull(pts, n=8, closed=False):
    """Сплайн Катмулла-Рома через точки -> плотная ломаная."""
    if len(pts) < 3:
        return list(pts)
    P = list(pts)
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(P[-2])
    return out


def poly(ctx, pts, closed=True):
    if not pts:
        return
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    if closed:
        ctx.close_path()


def spline(ctx, pts, closed=True, n=8):
    poly(ctx, catmull(pts, n, closed), closed)


def tube(pts, widths, caps=False):
    """Контур «трубки» вдоль ломаной с толщинами в узлах (рука, нога, шарф)."""
    if caps:
        return _tube_caps(list(pts), widths)
    pts = list(pts)
    n = len(pts)
    left, right = [], []
    for i in range(n):
        if i == 0:
            dx, dy = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
        elif i == n - 1:
            dx, dy = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        w = widths[i] / 2
        left.append((pts[i][0] + nx * w, pts[i][1] + ny * w))
        right.append((pts[i][0] - nx * w, pts[i][1] - ny * w))
    return left + right[::-1]


def _tube_caps(pts, widths, k=7):
    """Трубка со скруглёнными концами."""
    n = len(pts)
    base = tube(pts, widths)
    left = base[:n]
    right = base[n:][::-1]

    def cap(c, w, ang_from):
        out = []
        for q in range(1, k):
            t = ang_from + math.pi * q / k
            out.append((c[0] + math.cos(t) * w / 2, c[1] + math.sin(t) * w / 2))
        return out

    (xa, ya), (xb, yb) = pts[-2], pts[-1]
    ae = math.atan2(yb - ya, xb - xa)
    end_cap = cap(pts[-1], widths[-1], ae + math.pi / 2)
    end_cap = [(pts[-1][0] + (x - pts[-1][0]), pts[-1][1] + (y - pts[-1][1])) for x, y in end_cap]
    (xa, ya), (xb, yb) = pts[0], pts[1]
    a0 = math.atan2(yb - ya, xb - xa)
    start_cap = cap(pts[0], widths[0], a0 - math.pi / 2)
    # left: нормаль (-dy, dx) -> это сторона угла a+pi/2
    # обход: left (старт->конец), торец (от left к right вокруг конца), right (конец->старт), торец старта
    end_cap = [(pts[-1][0] + math.cos(ae + math.pi / 2 - math.pi * q / k) * widths[-1] / 2,
                pts[-1][1] + math.sin(ae + math.pi / 2 - math.pi * q / k) * widths[-1] / 2) for q in range(1, k)]
    start_cap = [(pts[0][0] + math.cos(a0 - math.pi / 2 - math.pi * q / k) * widths[0] / 2,
                  pts[0][1] + math.sin(a0 - math.pi / 2 - math.pi * q / k) * widths[0] / 2) for q in range(1, k)]
    return left + end_cap + right[::-1] + start_cap


def resample_widths(ws, n):
    out = []
    for i in range(n):
        u = i / (n - 1) * (len(ws) - 1)
        k = min(int(u), len(ws) - 2)
        out.append(lerp(ws[k], ws[k + 1], u - k))
    return out


def ik2(ax, ay, tx, ty, l1, l2, bend=1):
    """Двухзвенная ИК: плечо/бедро (ax,ay) -> цель. Возвращает сустав (локоть/колено) и конец."""
    dx, dy = tx - ax, ty - ay
    d = math.hypot(dx, dy)
    d = min(d, (l1 + l2) * 0.999)
    d = max(d, abs(l1 - l2) + 1e-3)
    a = math.atan2(dy, dx)
    cosb = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    b = math.acos(clamp(cosb, -1, 1))
    ang = a - b * bend
    jx, jy = ax + math.cos(ang) * l1, ay + math.sin(ang) * l1
    ex, ey = ax + math.cos(a) * d, ay + math.sin(a) * d
    return (jx, jy), (ex, ey)


def rot(px, py, ang, cx=0.0, cy=0.0):
    c, s = math.cos(ang), math.sin(ang)
    x, y = px - cx, py - cy
    return cx + x * c - y * s, cy + x * s + y * c


# --------------------------------------------------------------------------- #
# Градиенты, свечение
# --------------------------------------------------------------------------- #
def radial(cx, cy, r, stops):
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, max(r, 1e-3))
    for off, c in stops:
        if len(c) == 3:
            g.add_color_stop_rgb(off, *c)
        else:
            g.add_color_stop_rgba(off, *c)
    return g


def linear(x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for off, c in stops:
        if len(c) == 3:
            g.add_color_stop_rgb(off, *c)
        else:
            g.add_color_stop_rgba(off, *c)
    return g


def glow(ctx, x, y, r, col, a=1.0, falloff=2.2):
    """Мягкое пятно света (для слоя эмиссии или карты света)."""
    stops = []
    for k in range(9):
        u = k / 8
        v = (1 - u) ** falloff
        stops.append((u, (col[0], col[1], col[2], a * v)))
    ctx.set_source(radial(x, y, r, stops))
    ctx.rectangle(x - r, y - r, 2 * r, 2 * r)
    ctx.fill()


# --------------------------------------------------------------------------- #
# Слои / кадр
# --------------------------------------------------------------------------- #
def new_surface(w=W, h=H, fmt=cairo.FORMAT_ARGB32):
    return cairo.ImageSurface(fmt, w, h)


class Frame:
    """Кадр: базовый слой, карта света, слой эмиссии."""

    def __init__(self, ambient=(0.24, 0.27, 0.42)):
        self.base = new_surface()
        self.ctx = cairo.Context(self.base)
        self.light = new_surface(fmt=cairo.FORMAT_RGB24)
        self.lctx = cairo.Context(self.light)
        self.lctx.set_source_rgb(*ambient)
        self.lctx.paint()
        self.lctx.set_operator(cairo.OPERATOR_ADD)
        self.emit = new_surface()
        self.ectx = cairo.Context(self.emit)
        self.ectx.set_operator(cairo.OPERATOR_ADD)
        self.lit = False

    def set_matrix(self, m):
        for c in (self.ctx, self.lctx, self.ectx):
            c.set_matrix(m)

    def add_light(self, x, y, r, col, k=1.0, falloff=1.6):
        glow(self.lctx, x, y, r, col, a=k, falloff=falloff)

    def apply_light(self):
        if self.lit:
            return
        c = self.ctx
        c.save()
        c.identity_matrix()
        c.set_operator(cairo.OPERATOR_MULTIPLY)
        c.set_source_surface(self.light, 0, 0)
        c.paint()
        c.restore()
        self.lit = True

    def compose_emit(self, k=1.0):
        c = self.ctx
        c.save()
        c.identity_matrix()
        c.set_operator(cairo.OPERATOR_ADD)
        c.set_source_surface(self.emit, 0, 0)
        c.paint_with_alpha(k)
        c.restore()


# --------------------------------------------------------------------------- #
# Пост-обработка (numpy)
# --------------------------------------------------------------------------- #
_POST_CACHE = {}


def _vignette():
    if "vig" not in _POST_CACHE:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        nx = (x - W / 2) / (W / 2)
        ny = (y - H / 2) / (H / 2)
        d = np.sqrt(nx * nx * 1.0 + ny * ny * 0.72)
        v = 1 - 0.62 * np.clip((d - 0.42) / 0.95, 0, 1) ** 1.6
        _POST_CACHE["vig"] = v[..., None].astype(np.float32)
    return _POST_CACHE["vig"]


def _grain(k):
    k = (k // 3) % 8
    key = ("grain", k)
    if key not in _POST_CACHE:
        rng = np.random.default_rng(1000 + k)
        g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        g = np.repeat(np.repeat(g, 2, 0), 2, 1)
        _POST_CACHE[key] = g[..., None]
    return _POST_CACHE[key]


def surface_to_np(surf):
    buf = surf.get_data()
    a = np.ndarray((surf.get_height(), surf.get_width(), 4), np.uint8, buf)
    return a


def bloom_layer(arr_f, thr=0.62, sig=(5, 16), ks=(0.55, 0.45), down=4):
    from scipy.ndimage import gaussian_filter
    h, w = arr_f.shape[:2]
    small = arr_f[: h - h % down, : w - w % down].reshape(h // down, down, w // down, down, 3).mean((1, 3))
    lum = small.max(axis=2, keepdims=True)
    br = small * np.clip((lum - thr) / (1 - thr + 1e-6), 0, 1)
    acc = np.zeros_like(br)
    for s, k in zip(sig, ks):
        acc += k * np.stack([gaussian_filter(br[..., c], s) for c in range(3)], -1)
    big = np.repeat(np.repeat(acc, down, 0), down, 1)
    out = np.zeros_like(arr_f)
    out[: big.shape[0], : big.shape[1]] = big
    return out


def finish(frame_surface, frame_idx, bloom=0.85, grain=0.007, vignette=True, grade=None,
           extra_bloom=None, flash=0.0, fade=1.0, tint=None):
    """Возвращает bytes BGRA для ffmpeg."""
    a = surface_to_np(frame_surface)
    f = a[..., :3].astype(np.float32) * (1 / 255.0)  # BGR
    if bloom > 0:
        src_b = f if extra_bloom is None else np.clip(f + extra_bloom, 0, 4)
        f = f + bloom * bloom_layer(src_b)
    if tint is not None:
        f = f * np.array(tint[::-1], np.float32)
    if grade is not None:
        f = grade(f)
    if flash > 0:
        f = f + flash
    if vignette:
        f = f * _vignette()
    if grain > 0:
        f = f + grain * _grain(frame_idx)
    if fade < 1:
        f = f * fade
    f = np.clip(f, 0, 1)
    # мягкий «плёночный» тонмап по плечу
    out = np.empty((H, W, 4), np.uint8)
    out[..., :3] = (f * 255 + 0.5).astype(np.uint8)
    out[..., 3] = 255
    return out.tobytes()


def default_grade(f):
    # тени уходят в холодный индиго, светлые — в тёплое золото
    lum = f.mean(axis=2, keepdims=True)
    sh = np.clip(1 - lum * 2.2, 0, 1)
    f = f + sh * np.array([0.035, 0.012, 0.006], np.float32)[None, None, :] * 0.9  # BGR: +blue
    f = np.clip(f, 0, 2)
    f = f ** np.array([1.04, 1.0, 0.97], np.float32)
    return f


# --------------------------------------------------------------------------- #
# Текст
# --------------------------------------------------------------------------- #
def text_path(ctx, txt, x, y, size, font="Inter", weight=cairo.FONT_WEIGHT_BOLD, align=0.5, spacing=0.0):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    if spacing:
        widths = [ctx.text_extents(ch).x_advance + spacing for ch in txt]
        total = sum(widths) - spacing
        cx = x - total * align
        for ch, wd in zip(txt, widths):
            ctx.move_to(cx, y)
            ctx.text_path(ch)
            cx += wd
        return total
    ext = ctx.text_extents(txt)
    ctx.move_to(x - ext.x_advance * align, y)
    ctx.text_path(txt)
    return ext.x_advance
