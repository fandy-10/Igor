"""Графика: палитра, «рукотворный» контур с лёгким дрожанием (boil), текст. pycairo, холст 720x1280."""
from __future__ import annotations

import math

import cairo

TAU = 2 * math.pi
W, H = 720, 1280
FONT = "Inter"          # fonts-inter в Actions; без него fontconfig подставит DejaVu Sans
MONO = "DejaVu Sans Mono"

# «Кипение» линий: контур слегка перерисовывается 8 раз в секунду, как в рисованной анимации
BOIL = {"k": 0}


def set_boil(t: float) -> None:
    BOIL["k"] = int(t * 8)


# --------------------------------------------------------------------------- #
# Утилиты
# --------------------------------------------------------------------------- #
def hexc(h: str, a: float = 1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def mixc(c1, c2, k: float):
    return tuple(a + (b - a) * k for a, b in zip(c1, c2))


def alpha(c, a: float):
    return (c[0], c[1], c[2], c[3] * a)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x * x * x


def back_out(x):
    x = clamp(x)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def lerp(a, b, k):
    return a + (b - a) * k


def ramp(t, t0, t1):
    """0 до t0, 1 после t1, плавно между."""
    if t1 <= t0:
        return 1.0 if t >= t0 else 0.0
    return ease((t - t0) / (t1 - t0))


def hrand(i: float, k: float = 0.0) -> float:
    """Детерминированное «случайное» 0..1."""
    v = math.sin(i * 127.1 + k * 311.7 + 0.123) * 43758.5453
    return v - math.floor(v)


def wob(t, i=0.0, f=1.0):
    return math.sin(t * f * 2.1 + i * 1.7) * 0.6 + math.sin(t * f * 3.3 + i * 4.1) * 0.4


# --------------------------------------------------------------------------- #
# Палитра
# --------------------------------------------------------------------------- #
INK = hexc("#241a24")
WHITE = hexc("#ffffff")
RED = hexc("#f04a3a")
YELLOW = hexc("#ffd84d")
BLUSH = hexc("#ff7b8f")
MOUTH = hexc("#7a2234")
TONGUE = hexc("#ff7d93")
SWEAT = hexc("#9fdcff")

# Я (рассказчик): каштановый вихор, веснушки, горчичная пижама
SKIN_N = hexc("#f6c9a3")
SKIN_N_D = hexc("#dea47e")
HAIR_N = hexc("#8a4f2a")
HAIR_N_D = hexc("#6b3a1d")
PJ_N = hexc("#f0b93f")
PJ_N_D = hexc("#c98f22")

# Друг: смуглый, чёрные кудри, круглые очки, мятная пижама в полоску
SKIN_F = hexc("#d79f76")
SKIN_F_D = hexc("#b47c55")
HAIR_F = hexc("#2b2333")
HAIR_F_L = hexc("#43394d")
PJ_F = hexc("#62c3a1")
PJ_F_D = hexc("#3e9c7c")
GLASS = hexc("#3a2f3a")

GREEN_SICK = hexc("#a9d66b")

# Говно
POO = hexc("#8a5528")
POO_D = hexc("#5f3716")
POO_L = hexc("#b0763d")
STINK = hexc("#9bd14b")

# Комната ночью
WALL = hexc("#323a6e")
WALL_D = hexc("#272d58")
FLOOR = hexc("#3b2f4d")
FLOOR_D = hexc("#2d2340")
SHEET = hexc("#dfe3f6")
SHEET_D = hexc("#b9bfdc")
BLANKET = hexc("#d9604f")
BLANKET_D = hexc("#b04436")
BLANKET_P = hexc("#f2d16b")
PILLOW = hexc("#f4f6ff")
WOOD = hexc("#8a5a3e")
WOOD_D = hexc("#6a412b")
MOON = hexc("#fff1b0")
LAMP = hexc("#ffb85c")


def setc(cr, c):
    cr.set_source_rgba(*c)


# --------------------------------------------------------------------------- #
# Пути
# --------------------------------------------------------------------------- #
def ell(cr, cx, cy, rx, ry, rot=0.0):
    """Ровный эллипс (для мелочей: зрачки, блики)."""
    cr.save()
    cr.translate(cx, cy)
    cr.rotate(rot)
    cr.scale(max(rx, 0.01), max(ry, 0.01))
    cr.new_sub_path()
    cr.arc(0, 0, 1, 0, TAU)
    cr.restore()


def _smooth_closed(cr, pts):
    """Замкнутая сглаженная кривая через точки (Catmull-Rom -> Безье)."""
    n = len(pts)
    cr.new_sub_path()
    cr.move_to(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        cr.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    cr.close_path()


def _smooth_open(cr, pts):
    n = len(pts)
    cr.move_to(*pts[0])
    for i in range(n - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < n else pts[i + 1]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        cr.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])


def _jit(seed, i, amp):
    k = BOIL["k"]
    return ((hrand(seed + i * 0.731, k) - 0.5) * 2 * amp, (hrand(seed + i * 1.37 + 9.1, k) - 0.5) * 2 * amp)


def wellipse(cr, cx, cy, rx, ry, rot=0.0, seed=0.0, amp=1.2, n=28):
    """Эллипс «от руки»: чуть неровный, слегка дрожит от кадра к кадру."""
    pts = []
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(n):
        a = TAU * i / n
        jx, jy = _jit(seed, i, amp)
        x, y = rx * math.cos(a) + jx, ry * math.sin(a) + jy
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    _smooth_closed(cr, pts)


def wpoly(cr, pts, seed=0.0, amp=1.2, closed=True):
    """Сглаженный многоугольник/линия через точки с дрожанием."""
    pp = []
    for i, (x, y) in enumerate(pts):
        jx, jy = _jit(seed, i, amp)
        pp.append((x + jx, y + jy))
    if closed:
        _smooth_closed(cr, pp)
    else:
        cr.new_path()
        _smooth_open(cr, pp)


def wline(cr, pts, c=None, lw=5.0, seed=0.0, amp=1.0):
    wpoly(cr, pts, seed, amp, closed=False)
    stroke(cr, c or INK, lw)


def wrect(cr, x, y, w, h, seed=0.0, amp=1.2, r=6.0):
    """Прямоугольник «от руки» со скруглёнными углами."""
    pts = []
    k = 4
    for i in range(k):
        pts.append((x + r + (w - 2 * r) * i / k, y))
    pts.append((x + w - r * 0.3, y + r * 0.3))
    for i in range(k):
        pts.append((x + w, y + r + (h - 2 * r) * i / k))
    pts.append((x + w - r * 0.3, y + h - r * 0.3))
    for i in range(k):
        pts.append((x + w - r - (w - 2 * r) * i / k, y + h))
    pts.append((x + r * 0.3, y + h - r * 0.3))
    for i in range(k):
        pts.append((x, y + h - r - (h - 2 * r) * i / k))
    pts.append((x + r * 0.3, y + r * 0.3))
    wpoly(cr, pts, seed, amp, True)


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def paint(cr, fill=None, line=INK, lw=5.0):
    if fill is not None:
        setc(cr, fill)
        if lw and line is not None:
            cr.fill_preserve()
        else:
            cr.fill()
            return
    if lw and line is not None:
        stroke(cr, line, lw)
    else:
        cr.new_path()


def stroke(cr, c=INK, lw=5.0):
    setc(cr, c)
    cr.set_line_width(lw)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.stroke()


def fill(cr, c):
    setc(cr, c)
    cr.fill()


def heart_path(cr, x, y, s):
    cr.new_sub_path()
    cr.move_to(x, y + s * 0.38)
    cr.curve_to(x - s * 0.62, y - s * 0.02, x - s * 0.48, y - s * 0.62, x, y - s * 0.24)
    cr.curve_to(x + s * 0.48, y - s * 0.62, x + s * 0.62, y - s * 0.02, x, y + s * 0.38)
    cr.close_path()


def star_path(cr, x, y, r1, r2, n=5, rot=-math.pi / 2, jitter=0.0, seed=0):
    cr.new_sub_path()
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        if jitter:
            r *= 1 + jitter * (hrand(seed + i) - 0.5)
        a = rot + i * math.pi / n
        (cr.move_to if i == 0 else cr.line_to)(x + r * math.cos(a), y + r * math.sin(a))
    cr.close_path()


def glow(cr, x, y, r, c, a=0.5):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, c[0], c[1], c[2], a)
    g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
    cr.set_source(g)
    cr.new_path()
    cr.arc(x, y, r, 0, TAU)
    cr.fill()


def vignette(cr, strength=0.6, c=(0.04, 0.03, 0.08)):
    g = cairo.RadialGradient(W / 2, H * 0.45, H * 0.28, W / 2, H * 0.45, H * 0.78)
    g.add_color_stop_rgba(0, c[0], c[1], c[2], 0)
    g.add_color_stop_rgba(1, c[0], c[1], c[2], strength)
    cr.set_source(g)
    cr.paint()


def tint(cr, c, a):
    if a <= 0:
        return
    cr.set_source_rgba(c[0], c[1], c[2], a)
    cr.paint()


# --------------------------------------------------------------------------- #
# Текст
# --------------------------------------------------------------------------- #
def _font(cr, size, mono=False, bold=True):
    cr.select_font_face(MONO if mono else FONT, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)


def text(cr, s, x, y, size, fill_c=WHITE, outline=INK, lw=None, rot=0.0, anchor="c", mono=False, bold=True):
    cr.save()
    _font(cr, size, mono, bold)
    ext = cr.text_extents(s)
    cr.translate(x, y)
    cr.rotate(rot)
    dx = -ext.x_advance / 2 if anchor == "c" else (-ext.x_advance if anchor == "r" else 0)
    cr.move_to(dx, size * 0.36)
    cr.text_path(s)
    if outline is not None:
        setc(cr, outline)
        cr.set_line_width(lw if lw is not None else size * 0.17)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.stroke_preserve()
    setc(cr, fill_c)
    cr.fill()
    cr.restore()


def text_w(cr, s, size, mono=False, bold=True) -> float:
    cr.save()
    _font(cr, size, mono, bold)
    w = cr.text_extents(s).x_advance
    cr.restore()
    return w
