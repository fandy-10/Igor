"""Ядро рисования: Skia (векторы со сглаживанием), цвета, кривые, свет и тени, шум, камера, пост-обработка.

Все функции анимации — чистые функции времени: кадры рендерятся параллельно и в любом порядке.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import skia

W, H, FPS = 1080, 1920, 30
HERE = Path(__file__).resolve().parent
TAU = math.tau


# --------------------------------------------------------------------------- #
# Математика
# --------------------------------------------------------------------------- #
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def inv(a, b, x):
    return clamp((x - a) / (b - a)) if b != a else 0.0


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
    return clamp(t) ** p


def ease_io(t):
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def back_out(t, s=1.7):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def elastic_out(t):
    t = clamp(t)
    if t in (0.0, 1.0):
        return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * TAU / 3) + 1


def pulse(t, a, b, fade=0.15):
    """1 внутри [a,b] с мягкими краями."""
    return smooth(inv(a - fade, a, t)) * (1 - smooth(inv(b, b + fade, t)))


def mixp(p, q, t):
    return (lerp(p[0], q[0], t), lerp(p[1], q[1], t))


def rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def add(p, q, k=1.0):
    return (p[0] + q[0] * k, p[1] + q[1] * k)


def sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def length(v):
    return math.hypot(v[0], v[1])


def norm(v):
    d = math.hypot(v[0], v[1]) or 1.0
    return (v[0] / d, v[1] / d)


def perp(v):
    return (-v[1], v[0])


def down(a, L):
    """Вектор длины L под углом a от вертикали вниз (a>0 — вперёд, к +x)."""
    return (math.sin(a) * L, math.cos(a) * L)


def up(a, L):
    return (math.sin(a) * L, -math.cos(a) * L)


# --------------------------------------------------------------------------- #
# Шум (детерминированный: кадр зависит только от времени)
# --------------------------------------------------------------------------- #
def hash1(n: float) -> float:
    s = math.sin(n * 127.1 + 311.7) * 43758.5453
    return s - math.floor(s)


def vnoise(x: float, seed: float = 0.0) -> float:
    """Плавный 1D шум в диапазоне [-1, 1]."""
    i = math.floor(x)
    f = x - i
    a = hash1(i + seed * 17.13)
    b = hash1(i + 1 + seed * 17.13)
    u = f * f * (3 - 2 * f)
    return (a + (b - a) * u) * 2 - 1


def fbm(x: float, seed=0.0, oct=3):
    s, amp, fr = 0.0, 0.5, 1.0
    for k in range(oct):
        s += amp * vnoise(x * fr, seed + k * 3.7)
        amp *= 0.5
        fr *= 2.1
    return s


class Rng:
    def __init__(self, seed):
        self.r = np.random.default_rng(seed)

    def u(self, a=0.0, b=1.0):
        return float(self.r.uniform(a, b))

    def i(self, a, b):
        return int(self.r.integers(a, b))

    def choice(self, seq):
        return seq[int(self.r.integers(0, len(seq)))]


# --------------------------------------------------------------------------- #
# Цвет
# --------------------------------------------------------------------------- #
def hexc(h: str):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)


def col(c):
    return hexc(c) if isinstance(c, str) else c


def cmix(a, b, t):
    a, b = col(a), col(b)
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def cmul(a, k):
    a = col(a)
    return (a[0] * k, a[1] * k, a[2] * k)


def c4(c, a=1.0):
    c = col(c)
    return skia.Color4f(clamp(c[0]), clamp(c[1]), clamp(c[2]), clamp(a))


def ci(c, a=1.0) -> int:
    c = col(c)
    return skia.ColorSetARGB(int(clamp(a) * 255), int(clamp(c[0]) * 255), int(clamp(c[1]) * 255), int(clamp(c[2]) * 255))


# --------------------------------------------------------------------------- #
# Кисти
# --------------------------------------------------------------------------- #
BLEND = {
    "add": skia.BlendMode.kPlus, "screen": skia.BlendMode.kScreen, "mul": skia.BlendMode.kMultiply,
    "atop": skia.BlendMode.kSrcATop, "erase": skia.BlendMode.kDstOut, "overlay": skia.BlendMode.kOverlay,
    "dodge": skia.BlendMode.kColorDodge,
}


def P(c="#ffffff", a=1.0, stroke=0.0, blur=0.0, blend=None, shader=None, cap="round", outer=False):
    p = skia.Paint(AntiAlias=True)
    p.setColor4f(c4(c, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap if cap == "round" else skia.Paint.kButt_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur > 0.05:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(
            skia.BlurStyle.kOuter_BlurStyle if outer else skia.BlurStyle.kNormal_BlurStyle, blur))
    if blend:
        p.setBlendMode(BLEND[blend])
    if shader is not None:
        p.setShader(shader)
        p.setAlphaf(clamp(a))
    return p


def lin(p0, p1, stops):
    """Линейный градиент: stops = [(pos, color, alpha), ...]."""
    return skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)],
                                          [ci(c, a) for _, c, a in stops], [s for s, _, _ in stops])


def rad(center, r, stops):
    return skia.GradientShader.MakeRadial(skia.Point(*center), max(0.1, r),
                                          [ci(c, a) for _, c, a in stops], [s for s, _, _ in stops])


# --------------------------------------------------------------------------- #
# Контуры
# --------------------------------------------------------------------------- #
def poly(pts, closed=True) -> skia.Path:
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    return p


def spline(pts, closed=True, k=1.0) -> skia.Path:
    """Сглаженный контур Катмулла–Рома через точки. k<1 — «туже», k>1 — «круглее»."""
    n = len(pts)
    p = skia.Path()
    if n < 3:
        return poly(pts, closed)
    p.moveTo(*pts[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[(i + 1) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 6, p1[1] + (p2[1] - p0[1]) * k / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 6, p2[1] - (p3[1] - p1[1]) * k / 6)
        p.cubicTo(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        p.close()
    return p


def path_spec(spec, closed=True) -> skia.Path:
    """Контур из точек с пометкой острых углов: [(x, y), (x, y, 's'), ...].
    Гладкие точки проходят сплайном, острые — углом."""
    n = len(spec)
    pts = [(s[0], s[1]) for s in spec]
    sharp = [len(s) > 2 and s[2] == "s" for s in spec]
    p = skia.Path()
    p.moveTo(*pts[0])
    last = n if closed else n - 1
    for i in range(last):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        if not closed:
            if i == 0:
                p0 = p1
            if i + 2 >= n:
                p3 = p2
        t1 = (0, 0) if sharp[i] else ((p2[0] - p0[0]) / 6, (p2[1] - p0[1]) / 6)
        t2 = (0, 0) if sharp[(i + 1) % n] else ((p3[0] - p1[0]) / 6, (p3[1] - p1[1]) / 6)
        p.cubicTo(p1[0] + t1[0], p1[1] + t1[1], p2[0] - t2[0], p2[1] - t2[1], p2[0], p2[1])
    if closed:
        p.close()
    return p


def circle(x, y, r) -> skia.Path:
    return skia.Path.Circle(x, y, max(0.01, r))


def ellipse(x, y, rx, ry, a=0.0) -> skia.Path:
    p = skia.Path.Oval(skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry))
    if a:
        m = skia.Matrix()
        m.setRotate(math.degrees(a), x, y)
        p.transform(m)
    return p


def capsule(a, b, ra, rb, steps=8) -> skia.Path:
    """Конус-капсула от a (радиус ra) к b (радиус rb): сегмент конечности."""
    d = sub(b, a)
    L = length(d)
    if L < 1e-3 or L <= abs(ra - rb):
        return circle(a[0], a[1], max(ra, rb)) if ra >= rb else circle(b[0], b[1], rb)
    th = math.atan2(d[1], d[0])
    dl = math.asin(clamp((ra - rb) / L, -0.99, 0.99))
    h = math.pi / 2 - dl
    pts = []
    for k in range(steps + 1):            # дуга у b: короткая сторона
        ang = th + h - (2 * h) * k / steps
        pts.append((b[0] + math.cos(ang) * rb, b[1] + math.sin(ang) * rb))
    for k in range(steps + 1):            # дуга у a: длинная сторона
        ang = th - h - (TAU - 2 * h) * k / steps
        pts.append((a[0] + math.cos(ang) * ra, a[1] + math.sin(ang) * ra))
    return poly(pts)


def taper(pts, widths, closed_cap=True) -> skia.Path:
    """Мазок переменной толщины вдоль ломаной (пряди волос, шарф, хвосты)."""
    n = len(pts)
    if isinstance(widths, (int, float)):
        widths = [widths] * n
    left, right = [], []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        t = norm(sub(b, a))
        nn = perp(t)
        w = widths[i] / 2
        left.append((pts[i][0] + nn[0] * w, pts[i][1] + nn[1] * w))
        right.append((pts[i][0] - nn[0] * w, pts[i][1] - nn[1] * w))
    outline = left + right[::-1]
    return spline(outline, closed=True, k=0.9)


def union(*paths) -> skia.Path:
    out = paths[0]
    for q in paths[1:]:
        r = skia.Op(out, q, skia.PathOp.kUnion_PathOp)
        out = r if r is not None else out
    return out


def diff(a, b) -> skia.Path:
    r = skia.Op(a, b, skia.PathOp.kDifference_PathOp)
    return r if r is not None else skia.Path()


def inter(a, b) -> skia.Path:
    r = skia.Op(a, b, skia.PathOp.kIntersect_PathOp)
    return r if r is not None else skia.Path()


def moved(path, dx, dy) -> skia.Path:
    q = skia.Path(path)
    q.offset(dx, dy)
    return q


def xformed(path, m: skia.Matrix) -> skia.Path:
    q = skia.Path(path)
    q.transform(m)
    return q


# --------------------------------------------------------------------------- #
# Свет: цел-шейдинг и контровой свет
# --------------------------------------------------------------------------- #
class Light:
    """Освещение персонажа в его локальных координатах.
    key: направление на основной источник (единичный вектор), key_col — цвет света,
    amb — цвет тени (окружающий), rim — цвет контрового света, rim_dir — откуда он."""

    def __init__(self, key=(0.6, -0.8), key_col="#ffd9a0", amb="#1b2140", rim="#ffb35c", rim_dir=(-0.8, -0.3),
                 shade=0.55, rim_amt=0.9, key_amt=0.0):
        self.key = norm(key)
        self.key_col = col(key_col)
        self.amb = col(amb)
        self.rim = col(rim)
        self.rim_dir = norm(rim_dir)
        self.shade = shade
        self.rim_amt = rim_amt
        self.key_amt = key_amt

    def flipped(self):
        L = Light(key=(-self.key[0], self.key[1]), rim_dir=(-self.rim_dir[0], self.rim_dir[1]))
        L.key_col, L.amb, L.rim, L.shade, L.rim_amt, L.key_amt = (self.key_col, self.amb, self.rim, self.shade,
                                                                   self.rim_amt, self.key_amt)
        return L


def shaded(cv, path, base, light: Light, depth=9.0, rim_w=3.0, soft=2.5, dark=1.0, rim=1.0, alpha=1.0):
    """Залить форму, наложить тень с теневой стороны и тонкий контровой блик."""
    cv.drawPath(path, P(base, alpha))
    if alpha < 0.05:
        return
    cv.save()
    cv.clipPath(path, skia.ClipOp.kIntersect, True)
    if light.shade > 0 and dark > 0:
        sh = diff(path, moved(path, light.key[0] * depth, light.key[1] * depth))
        cv.drawPath(sh, P(light.amb, light.shade * dark * alpha, blur=soft, blend="mul"))
    if light.key_amt > 0:
        hl = diff(path, moved(path, -light.key[0] * depth * 0.8, -light.key[1] * depth * 0.8))
        cv.drawPath(hl, P(light.key_col, 0.35 * light.key_amt * alpha, blur=soft * 1.5, blend="screen"))
    if light.rim_amt > 0 and rim > 0:
        rp = diff(path, moved(path, -light.rim_dir[0] * rim_w, -light.rim_dir[1] * rim_w))
        cv.drawPath(rp, P(light.rim, light.rim_amt * rim * alpha, blur=0.8, blend="screen"))
    cv.restore()


def glow(cv, x, y, r, c, a=1.0, core=0.0):
    """Мягкое свечение (аддитивно)."""
    if a <= 0.003 or r <= 0.5:
        return
    sh = rad((x, y), r, [(0.0, c, a), (0.25, c, a * 0.45), (0.6, c, a * 0.12), (1.0, c, 0.0)])
    cv.drawCircle(x, y, r, P(c, 1.0, shader=sh, blend="add"))
    if core > 0:
        cv.drawCircle(x, y, r * 0.12, P("#ffffff", core * a, blur=r * 0.06, blend="add"))


def light_pool(cv, x, y, r, c, a=1.0, sy=1.0):
    """Световое пятно с эллиптическим сжатием (свет фонаря на стене/земле)."""
    cv.save()
    cv.translate(x, y)
    cv.scale(1, sy)
    sh = rad((0, 0), r, [(0.0, c, a), (0.5, c, a * 0.35), (1.0, c, 0.0)])
    cv.drawCircle(0, 0, r, P(c, 1.0, shader=sh, blend="screen"))
    cv.restore()


# --------------------------------------------------------------------------- #
# Камера и слои
# --------------------------------------------------------------------------- #
class Cam:
    def __init__(self, x=W / 2, y=H / 2, zoom=1.0, rot=0.0):
        self.x, self.y, self.zoom, self.rot = x, y, zoom, rot

    def push(self, cv, depth=1.0):
        """Слой на глубине depth: 1 — основной план, 0 — бесконечность, >1 — передний план."""
        cv.save()
        cv.translate(W / 2, H / 2)
        if self.rot:
            cv.rotate(math.degrees(self.rot) * min(1.0, depth + 0.3))
        z = self.zoom ** depth if self.zoom > 0 else 1
        cv.scale(z, z)
        cv.translate(-(W / 2 + (self.x - W / 2) * depth), -(H / 2 + (self.y - H / 2) * depth))

    @staticmethod
    def pop(cv):
        cv.restore()


def shake(t, amp, freq=23.0, seed=1.0):
    return (amp * fbm(t * freq, seed), amp * fbm(t * freq, seed + 9.1))


# --------------------------------------------------------------------------- #
# Шрифты и текст
# --------------------------------------------------------------------------- #
_MGR = None


@lru_cache(maxsize=None)
def typeface(name: str):
    global _MGR
    if _MGR is None:
        _MGR = skia.FontMgr.New_Custom_Empty()
    return _MGR.makeFromFile(str(HERE / "fonts" / name))


def font(name, size):
    f = skia.Font(typeface(name), size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    return f


def text_w(s, f):
    return f.measureText(s)


def draw_text(cv, s, x, y, f, c="#ffffff", a=1.0, align="center", stroke=0.0, stroke_c="#000000", glow_c=None,
              glow_r=0.0, glow_a=0.6, shadow=0.0, tracking=0.0):
    if a <= 0.003:
        return
    if tracking:
        widths = [f.measureText(ch) + tracking for ch in s]
        w = sum(widths) - tracking
    else:
        w = f.measureText(s)
    x0 = x - (w / 2 if align == "center" else (w if align == "right" else 0))

    def put(paint):
        if tracking:
            xx = x0
            for ch, cw in zip(s, widths):
                cv.drawString(ch, xx, y, f, paint)
                xx += cw
        else:
            cv.drawString(s, x0, y, f, paint)

    if shadow:
        put(P("#000000", a * 0.55, blur=shadow))
    if glow_c and glow_r:
        put(P(glow_c, a * glow_a, blur=glow_r, blend="add"))
    if stroke:
        put(P(stroke_c, a, stroke=stroke))
    put(P(c, a))
    return w


# --------------------------------------------------------------------------- #
# Пост-обработка (numpy / OpenCV)
# --------------------------------------------------------------------------- #
@lru_cache(maxsize=4)
def _vignette(strength=1.0):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    d = np.sqrt(dx * dx * 1.0 + dy * dy * 0.75)
    v = 1 - np.clip((d - 0.55) / 0.9, 0, 1) ** 1.6 * 0.85 * strength
    return v[..., None]


@lru_cache(maxsize=1)
def _grain_bank():
    rng = np.random.default_rng(7)
    bank = []
    for _ in range(12):
        g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        g = cv2.GaussianBlur(g, (0, 0), 0.6)
        bank.append(cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)[..., None])
    return bank


def post(rgba: np.ndarray, frame: int, grade: dict) -> np.ndarray:
    """RGBA uint8 -> RGB uint8 с цветокоррекцией, свечением, виньеткой и зерном."""
    img = rgba[..., :3].astype(np.float32) * (1 / 255.0)
    # свечение (bloom) в два масштаба
    thr = grade.get("bloom_thr", 0.62)
    k = grade.get("bloom", 0.85)
    if k > 0:
        bright = np.clip(img - thr, 0, None)
        small = cv2.resize(bright, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        b1 = cv2.GaussianBlur(small, (0, 0), 6)
        b2 = cv2.GaussianBlur(cv2.resize(small, (W // 16, H // 16), interpolation=cv2.INTER_AREA), (0, 0), 5)
        bloom = cv2.resize(b1, (W, H), interpolation=cv2.INTER_LINEAR) * 1.1 + \
            cv2.resize(b2, (W, H), interpolation=cv2.INTER_LINEAR) * 1.6
        img += bloom * k
    # цвет: подъём теней, оттенок, контраст
    lift = np.array(col(grade.get("lift", (0.02, 0.025, 0.05))), np.float32)
    gain = np.array(col(grade.get("gain", (1.0, 0.97, 0.92))), np.float32)
    img = img * gain + lift * (1 - np.clip(img, 0, 1))
    con = grade.get("contrast", 1.08)
    if con != 1.0:
        img = np.clip(img, 0, None)
        x = np.clip(img, 0, 1)
        img = np.where(img > 1, img, 0.5 + (x - 0.5) * con)
    sat = grade.get("sat", 1.0)
    if sat != 1.0:
        lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
        img = lum[..., None] + (img - lum[..., None]) * sat
    # мягкое ограничение пересветов
    img = np.where(img > 0.85, 0.85 + (1 - np.exp(-(img - 0.85) * 4)) * 0.15, img)
    img *= _vignette(grade.get("vignette", 1.0))
    img += _grain_bank()[frame % 12] * (grade.get("grain", 0.022))
    fade = grade.get("fade", 0.0)
    if fade:
        img *= (1 - fade)
    flash = grade.get("flash", 0.0)
    if flash:
        img = img + (1 - img) * flash * np.array(col(grade.get("flash_c", "#fff3da")), np.float32)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def new_surface():
    arr = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(arr)
    return arr, surf
