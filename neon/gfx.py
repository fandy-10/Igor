"""Графическое ядро стиля «неоновый рентген».

Кадр собирается из двух слоёв одного размера:
  base — то, что видно как есть (чёрный фон, тёмные формы, белые контуры, кожа);
  glow — только неон: из него строится трёхслойное свечение (bloom) и складывается с base.

Рисование — Pillow (ImageDraw в режиме RGBA смешивает полупрозрачные заливки),
тяжёлые операции (размытие, шейдинг, камера, зерно) — numpy + OpenCV.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).resolve().parent
FONT_DIR = ROOT / "fonts"

WHITE = (255, 255, 255)
GREY = (176, 176, 176)
DARK = (14, 12, 18)


# --------------------------------------------------------------------------- #
# Темы (раздел 11 скилла): один неоновый акцент + контрастный цвет
# --------------------------------------------------------------------------- #
def hexrgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


THEMES = {
    "red": dict(neon="#FF2D3D", elec="#7FB8FF", cap="#FF3A4E", deep="#2A0000"),
    "toxic": dict(neon="#39FF6A", elec="#F2FF7A", cap="#3DF06A", deep="#00240A"),
    "ice": dict(neon="#3DD8FF", elec="#D6C4FF", cap="#43CCF5", deep="#00202A"),
    "violet": dict(neon="#B14DFF", elec="#FF9AD5", cap="#C27BFF", deep="#1A0030"),
    "amber": dict(neon="#FFB000", elec="#BFE3FF", cap="#FFB21F", deep="#2A1800"),
    "cyber": dict(neon="#FF2BD6", elec="#2BE6FF", cap="#FF4BDA", deep="#2A0024"),
}


@dataclass(frozen=True)
class Theme:
    name: str
    neon: tuple
    elec: tuple
    cap: tuple
    deep: tuple

    @staticmethod
    def get(name: str) -> "Theme":
        d = THEMES[name]
        return Theme(name, hexrgb(d["neon"]), hexrgb(d["elec"]), hexrgb(d["cap"]), hexrgb(d["deep"]))

    def dim(self, k: float) -> tuple:
        return tuple(int(c * k) for c in self.neon)

    def mix(self, other: tuple, k: float) -> tuple:
        return tuple(int(a * (1 - k) + b * k) for a, b in zip(self.neon, other))


# --------------------------------------------------------------------------- #
# Математика анимации
# --------------------------------------------------------------------------- #
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_c(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_io(t):
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clamp(t)
    return t * t * t


def ease_out_back(t, s=1.70158):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def ramp(t, a, b):
    """0 до a, 1 после b, плавно между."""
    if b <= a:
        return 1.0 if t >= a else 0.0
    return smooth((t - a) / (b - a))


def pulse(t, start, attack=0.05, decay=0.4):
    """Импульс: быстрый рост и экспоненциальный спад."""
    dt = t - start
    if dt < 0:
        return 0.0
    if dt < attack:
        return dt / attack
    return math.exp(-(dt - attack) / decay)


def hash01(*xs) -> float:
    """Детерминированный «шум» 0..1 от набора чисел."""
    h = 0
    for x in xs:
        h = (h * 1000003) ^ int(x * 1000 + 7919) & 0xFFFFFFFF
        h = (h ^ (h >> 13)) * 0x5BD1E995 & 0xFFFFFFFF
    h ^= h >> 15
    return (h & 0xFFFFFF) / float(0xFFFFFF)


def flicker(t, seed=0, rate=12.0, lo=0.85):
    """Неоновое мерцание: свет никогда не бывает «мёртвым»."""
    a = hash01(math.floor(t * rate), seed)
    b = hash01(math.floor(t * rate) + 1, seed)
    f = t * rate - math.floor(t * rate)
    return lo + (1 - lo) * lerp(a, b, f)


def noise1(t, seed=0, rate=1.0):
    """Плавный 1D-шум −1..1."""
    x = t * rate
    i = math.floor(x)
    f = smooth(x - i)
    return lerp(hash01(i, seed), hash01(i + 1, seed), f) * 2 - 1


# --------------------------------------------------------------------------- #
# Шрифты
# --------------------------------------------------------------------------- #
_FONT_PATHS = {
    "cap": [FONT_DIR / "Oswald_700Bold.ttf"],
    "cap2": [FONT_DIR / "Oswald_600SemiBold.ttf"],
    "title": [FONT_DIR / "Montserrat_900Black.ttf"],
    "bold": [FONT_DIR / "Montserrat_800ExtraBold.ttf"],
    "mono": [Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"),
             Path("/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf")],
}


@lru_cache(maxsize=256)
def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    for p in _FONT_PATHS.get(kind, []) + _FONT_PATHS["cap"]:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def text_size(text: str, f) -> tuple[int, int]:
    x0, y0, x1, y1 = f.getbbox(text)
    return x1 - x0, y1 - y0


# --------------------------------------------------------------------------- #
# Слои кадра
# --------------------------------------------------------------------------- #
class ADraw(ImageDraw.ImageDraw):
    """ImageDraw, у которого текст на RGB-холсте честно учитывает альфу заливки.

    PIL при mode="RGBA" смешивает фигуры, но текст рисует непрозрачным: буквы с alpha=0
    оставались видны. Здесь текст рендерится в маску L и вклеивается с нужной прозрачностью."""

    def __init__(self, im, mode=None):
        super().__init__(im, mode)
        self._target = im

    def text(self, xy, text, fill=None, font=None, anchor=None, spacing=4, align="left", stroke_width=0,
             stroke_fill=None, **kw):
        fa = fill[3] if isinstance(fill, tuple) and len(fill) == 4 else 255
        sa = stroke_fill[3] if isinstance(stroke_fill, tuple) and len(stroke_fill) == 4 else fa
        if self._target.mode != "RGB" or (fa >= 255 and (stroke_width <= 0 or sa >= 255)):
            return super().text(xy, text, fill=fill, font=font, anchor=anchor, spacing=spacing, align=align,
                                stroke_width=stroke_width, stroke_fill=stroke_fill, **kw)
        if max(fa, sa if stroke_width > 0 else 0) < 4 or not text:
            return None
        x0, y0, x1, y1 = self.textbbox(xy, text, font=font, anchor=anchor, spacing=spacing, align=align,
                                       stroke_width=stroke_width)
        x0, y0 = int(math.floor(x0)) - 2, int(math.floor(y0)) - 2
        x1, y1 = int(math.ceil(x1)) + 2, int(math.ceil(y1)) + 2
        if x1 <= 0 or y1 <= 0 or x0 >= self._target.width or y0 >= self._target.height:
            return None
        loc = (xy[0] - x0, xy[1] - y0)
        size = (x1 - x0, y1 - y0)

        def mask(sw):
            m = Image.new("L", size, 0)
            ImageDraw.Draw(m).text(loc, text, fill=255, font=font, anchor=anchor, spacing=spacing, align=align,
                                   stroke_width=sw, stroke_fill=255)
            return m

        inner = mask(0)
        if stroke_width > 0 and sa >= 4:
            sc = stroke_fill[:3] if stroke_fill is not None else (0, 0, 0)
            outer = mask(stroke_width)
            self._target.paste(Image.new("RGB", size, tuple(int(c) for c in sc)), (x0, y0),
                               outer.point(lambda v: v * sa // 255))
        if fa >= 4:
            fc = fill[:3] if fill is not None else (255, 255, 255)
            self._target.paste(Image.new("RGB", size, tuple(int(c) for c in fc)), (x0, y0),
                               inner.point(lambda v: v * fa // 255))
        return None


class Layers:
    """base + glow. d / g — ImageDraw со смешиванием прозрачности."""

    def __init__(self, base: Image.Image | None = None, w: int = W, h: int = H):
        self.w, self.h = w, h
        self.base = base.copy() if base is not None else Image.new("RGB", (w, h), (0, 0, 0))
        self.glow = Image.new("RGB", (w, h), (0, 0, 0))
        self.d = ADraw(self.base, "RGBA")
        self.g = ADraw(self.glow, "RGBA")

    # ---- неоновые примитивы: белый контур + свечение акцента ----
    def line(self, pts, col=WHITE, width=4, glow=None, gw=None, ga=255, alpha=255):
        pts = [tuple(map(float, p)) for p in pts]
        if alpha > 0 and width > 0:
            self.d.line(pts, fill=col[:3] + (int(alpha),), width=int(width), joint="curve")
        if glow is not None:
            self.g.line(pts, fill=glow[:3] + (int(ga),), width=int(gw or width * 3), joint="curve")

    def poly(self, pts, fill=None, outline=WHITE, width=4, glow=None, gw=None, ga=255, closed=True):
        pts = [tuple(map(float, p)) for p in pts]
        if fill is not None:
            self.d.polygon(pts, fill=fill if len(fill) == 4 else fill + (255,))
        if outline is not None and width > 0:
            ring = pts + [pts[0]] if closed else pts
            self.d.line(ring, fill=outline[:3] + (255,) if len(outline) == 3 else outline, width=int(width),
                        joint="curve")
        if glow is not None:
            ring = pts + [pts[0]] if closed else pts
            self.g.line(ring, fill=glow[:3] + (int(ga),), width=int(gw or width * 3), joint="curve")

    def circle(self, c, r, fill=None, outline=WHITE, width=4, glow=None, gw=None, ga=255):
        x, y = c
        box = (x - r, y - r, x + r, y + r)
        if fill is not None or (outline is not None and width > 0):
            self.d.ellipse(box, fill=fill if fill is None or len(fill) == 4 else fill + (255,),
                           outline=None if outline is None else (outline[:3] + (255,) if len(outline) == 3 else outline),
                           width=int(width))
        if glow is not None:
            self.g.ellipse(box, outline=glow[:3] + (int(ga),), width=int(gw or width * 3))

    def arc(self, c, r, a0, a1, col=WHITE, width=4, glow=None, gw=None, ga=255):
        x, y = c
        box = (x - r, y - r, x + r, y + r)
        if col is not None:
            self.d.arc(box, a0, a1, fill=col[:3] + (255,), width=int(width))
        if glow is not None:
            self.g.arc(box, a0, a1, fill=glow[:3] + (int(ga),), width=int(gw or width * 3))

    def text(self, xy, s, f, col=WHITE, anchor="la", glow=None, ga=200, alpha=255, stroke=0):
        if glow is not None:
            self.g.text(xy, s, font=f, fill=glow[:3] + (int(ga),), anchor=anchor, stroke_width=max(2, stroke + 2),
                        stroke_fill=glow[:3] + (int(ga),))
        self.d.text(xy, s, font=f, fill=col[:3] + (int(alpha),), anchor=anchor, stroke_width=stroke,
                    stroke_fill=(0, 0, 0, int(alpha)))

    def dark(self, alpha):
        """Затемнить base (для окон поверх героя)."""
        self.d.rectangle((0, 0, self.w, self.h), fill=(0, 0, 0, int(clamp(alpha, 0, 1) * 255)))

    def paste(self, spr: "Sprite", x, y, scale=1.0, alpha=1.0, glow_k=1.0, anchor="c"):
        spr.paste_into(self, x, y, scale, alpha, glow_k, anchor)


# --------------------------------------------------------------------------- #
# Спрайты: цвет + альфа + собственное свечение
# --------------------------------------------------------------------------- #
class Sprite:
    def __init__(self, rgb: np.ndarray, alpha: np.ndarray, glow: np.ndarray | None = None, pad: int = 0,
                 anchors: dict | None = None):
        self.rgb = rgb.astype(np.uint8)
        self.alpha = np.clip(alpha, 0, 1).astype(np.float32)
        self.glow = glow.astype(np.uint8) if glow is not None else None
        self.pad = pad
        self.h, self.w = alpha.shape[:2]
        self.anchors = anchors or {}
        self._cache: dict = {}

    def _scaled(self, scale: float, alpha: float):
        key = (round(scale, 3), round(alpha, 2))
        if key in self._cache:
            return self._cache[key]
        if abs(scale - 1) > 1e-3:
            sw, sh = max(1, int(self.w * scale)), max(1, int(self.h * scale))
            interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
            rgb = cv2.resize(self.rgb, (sw, sh), interpolation=interp)
            a = cv2.resize(self.alpha, (sw, sh), interpolation=interp)
            gl = cv2.resize(self.glow, (sw, sh), interpolation=interp) if self.glow is not None else None
        else:
            rgb, a, gl = self.rgb, self.alpha, self.glow
        im = Image.fromarray(rgb, "RGB")
        mk = Image.fromarray(np.clip(a * alpha * 255, 0, 255).astype(np.uint8), "L")
        gim = Image.fromarray(gl, "RGB") if gl is not None else None
        out = (im, mk, gim)
        if len(self._cache) > 8:
            self._cache.clear()
        self._cache[key] = out
        return out

    def paste_into(self, L: Layers, x, y, scale=1.0, alpha=1.0, glow_k=1.0, anchor="c"):
        if alpha <= 0.003:
            return
        im, mk, gim = self._scaled(scale, alpha)
        if anchor == "c":
            px, py = int(x - im.width / 2), int(y - im.height / 2)
        elif anchor == "b":
            px, py = int(x - im.width / 2), int(y - im.height)
        else:
            px, py = int(x), int(y)
        L.base.paste(im, (px, py), mk)
        if gim is not None and glow_k > 0:
            add_region(L.glow, gim, px, py, glow_k * alpha)

    def anchor(self, name, x, y, scale=1.0, mode="c"):
        """Точка спрайта (в его координатах) -> координаты кадра при данной вставке."""
        ax, ay = self.anchors[name]
        if mode == "c":
            return x + (ax - self.w / 2) * scale, y + (ay - self.h / 2) * scale
        if mode == "b":
            return x + (ax - self.w / 2) * scale, y + (ay - self.h) * scale
        return x + ax * scale, y + ay * scale


def add_region(dst: Image.Image, src: Image.Image, x: int, y: int, k: float = 1.0):
    """Аддитивно добавляет src в dst с позиции (x, y), с обрезкой по краям."""
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.width, x + src.width), min(dst.height, y + src.height)
    if x1 <= x0 or y1 <= y0:
        return
    s = src.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    if k < 0.999:
        s = Image.fromarray((np.asarray(s, np.float32) * k).astype(np.uint8))
    region = dst.crop((x0, y0, x1, y1))
    dst.paste(ImageChops.add(region, s), (x0, y0))


# --------------------------------------------------------------------------- #
# «Живописный» шейдер: объём из маски (карта высот -> нормали -> свет)
# --------------------------------------------------------------------------- #
_KEY = np.array([-0.55, -0.65, 0.52])  # холодный ключ сверху-слева
_KEY = _KEY / np.linalg.norm(_KEY)


@lru_cache(maxsize=8)
def tex_noise(h: int, w: int, seed: int = 1, scale: float = 1.0) -> np.ndarray:
    """Многослойный шум 0..1 (поры, ткань, штукатурка)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for div in (64, 24, 8, 3, 1):
        d = max(1, int(div * scale))
        small = rng.random((max(2, h // d), max(2, w // d))).astype(np.float32)
        acc += cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC) * amp
        tot += amp
        amp *= 0.6
    acc /= tot
    acc = (acc - acc.min()) / max(1e-6, acc.max() - acc.min())
    return acc


def shade(mask: np.ndarray, color, rim=None, rim_side=1.0, ambient=0.28, key=0.85, rim_k=0.9,
          spec=0.0, bulge=1.0, tex=0.10, seed=3, cool=(205, 215, 255)) -> np.ndarray:
    """Возвращает RGB float32 (h, w, 3) для маски 0..1.

    Объём: расстояние до края -> купол -> нормали; Ламберт от холодного ключа,
    контровой свет акцента по кромке (rim_side: +1 справа, −1 слева), блики, фактура."""
    h, w = mask.shape
    m8 = (mask > 0.5).astype(np.uint8)
    dist = cv2.distanceTransform(m8, cv2.DIST_L2, 5).astype(np.float32)
    # маска без нулей (форма больше холста) даёт «бесконечное» расстояние: ограничиваем радиус,
    # иначе ядро размытия становится гигантским и съедает гигабайты памяти
    dist = np.minimum(dist, 0.5 * max(h, w))
    r = min(max(4.0, float(dist.max()) * 0.9), 0.5 * min(h, w))
    hgt = np.sqrt(np.clip(dist / r, 0, 1)) * bulge
    hgt = cv2.GaussianBlur(hgt, (0, 0), min(40.0, max(1.0, r * 0.08)))
    gy, gx = np.gradient(hgt * r)
    nz = np.ones_like(gx)
    n = np.sqrt(gx * gx + gy * gy + nz * nz)
    nx, ny, nz = -gx / n, -gy / n, nz / n
    lam = np.clip(nx * _KEY[0] + ny * _KEY[1] + nz * _KEY[2], 0, 1)
    col = np.array(color, np.float32)[None, None, :]
    cool_c = np.array(cool, np.float32)[None, None, :] / 255.0
    lit = ambient + key * lam[..., None] * cool_c
    out = col * lit
    if tex > 0:
        nzt = tex_noise(h, w, seed)
        out *= (1 - tex / 2 + tex * nzt)[..., None]
    if rim is not None:
        edge = np.clip(1 - nz, 0, 1) ** 2.2
        side = np.clip(nx * rim_side * 1.4 + 0.25, 0, 1)
        rimv = edge * side * rim_k
        out += np.array(rim, np.float32)[None, None, :] * rimv[..., None]
    if spec > 0:
        hv = np.array([_KEY[0], _KEY[1], _KEY[2] + 1.0])
        hv /= np.linalg.norm(hv)
        sp = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1) ** 40 * spec
        out += 255 * sp[..., None]
    return np.clip(out, 0, 255)


def outline_of(mask: np.ndarray, width: int = 3) -> np.ndarray:
    """Кольцо по краю маски (снаружи) шириной width px, 0..1."""
    m8 = (mask > 0.5).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * width + 1, 2 * width + 1))
    dil = cv2.dilate(m8, k)
    ring = (dil - m8).astype(np.float32)
    return cv2.GaussianBlur(ring, (0, 0), 0.7)


class Canvas2x:
    """Маски рисуются в 2× (сглаживание), потом сжимаются."""

    def __init__(self, w: int, h: int):
        self.w, self.h = w, h

    def mask(self, fn) -> np.ndarray:
        im = Image.new("L", (self.w * 2, self.h * 2), 0)
        d = ImageDraw.Draw(im)
        fn(d, 2.0)
        a = np.asarray(im, np.float32) / 255.0
        return cv2.resize(a, (self.w, self.h), interpolation=cv2.INTER_AREA)


def compose_parts(w: int, h: int, parts, theme: Theme, outline_w: int = 3, glow_w: int = 7,
                  outline_alpha: float = 1.0, glow_alpha: float = 1.0, outline_mask=None) -> tuple:
    """parts: [(mask, rgb_float)] по порядку художника. Возвращает (rgb, alpha, glow, union)."""
    rgb = np.zeros((h, w, 3), np.float32)
    alpha = np.zeros((h, w), np.float32)
    for mask, col in parts:
        a = mask[..., None]
        rgb = rgb * (1 - a) + col * a
        alpha = alpha + mask * (1 - alpha)
    union = alpha if outline_mask is None else outline_mask
    glow = np.zeros((h, w, 3), np.float32)
    if outline_w > 0:
        ring = outline_of(union, outline_w)
        rgb = rgb * (1 - ring[..., None] * outline_alpha) + 255 * ring[..., None] * outline_alpha
        alpha = np.maximum(alpha, ring * outline_alpha)
        gring = outline_of(union, glow_w)
        glow = np.array(theme.neon, np.float32)[None, None, :] * gring[..., None] * glow_alpha
    return rgb, alpha, glow, union


def sprite_from(w, h, parts, theme, details=None, glow_details=None, anchors=None, **kw) -> Sprite:
    """Собирает спрайт; details(draw_rgba_on_rgb, s) дорисовывает линии/текстуры поверх."""
    rgb, alpha, glow, _ = compose_parts(w, h, parts, theme, **kw)
    if details is not None or glow_details is not None:
        im = Image.fromarray(rgb.astype(np.uint8), "RGB")
        gim = Image.fromarray(np.clip(glow, 0, 255).astype(np.uint8), "RGB")
        ad = Image.fromarray((alpha * 255).astype(np.uint8), "L")
        if details is not None:
            details(ImageDraw.Draw(im, "RGBA"), ImageDraw.Draw(ad))
        if glow_details is not None:
            glow_details(ImageDraw.Draw(gim, "RGBA"))
        rgb = np.asarray(im, np.float32)
        glow = np.asarray(gim, np.float32)
        alpha = np.asarray(ad, np.float32) / 255.0
    return Sprite(rgb, alpha, np.clip(glow, 0, 255), anchors=anchors)


# --------------------------------------------------------------------------- #
# Кривые
# --------------------------------------------------------------------------- #
def catmull(points, n=12, closed=True):
    """Сглаживание ломаной сплайном Катмулла-Рома."""
    pts = [np.array(p, float) for p in points]
    out = []
    m = len(pts)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0 = pts[(i - 1) % m] if closed or i > 0 else pts[0]
        p1 = pts[i]
        p2 = pts[(i + 1) % m]
        p3 = pts[(i + 2) % m] if closed or i + 2 < m else pts[-1]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            p = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                       (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append((float(p[0]), float(p[1])))
    if not closed:
        out.append(tuple(map(float, pts[-1])))
    return out


def scale_pts(pts, s, ox=0.0, oy=0.0):
    return [(x * s + ox, y * s + oy) for x, y in pts]


# --------------------------------------------------------------------------- #
# Сборка кадра: свечение, камера, плёнка
# --------------------------------------------------------------------------- #
def bloom(glow: np.ndarray, k=1.0) -> np.ndarray:
    """Трёхслойное неоновое свечение (≈ 8 / 24 / 80 px на 1080 px), float32."""
    g = glow.astype(np.float32)
    h, w = g.shape[:2]
    s4 = cv2.resize(g, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    b1 = cv2.GaussianBlur(s4, (0, 0), 1.6)
    b2 = cv2.GaussianBlur(s4, (0, 0), 5.5)
    s8 = cv2.resize(s4, (w // 8, h // 8), interpolation=cv2.INTER_AREA)
    b3 = cv2.GaussianBlur(s8, (0, 0), 9.0)
    up = cv2.resize(b1 * 0.95 + b2 * 0.75, (w, h), interpolation=cv2.INTER_LINEAR)
    up += cv2.resize(b3 * 0.55, (w, h), interpolation=cv2.INTER_LINEAR)
    return (g * 0.75 + up * 1.15) * k


def compose(L: Layers, glow_k=1.0) -> np.ndarray:
    base = np.asarray(L.base, np.float32)
    gl = np.asarray(L.glow, np.float32)
    out = base + bloom(gl, glow_k)
    return out


def camera(img: np.ndarray, zoom=1.0, cx=W / 2, cy=H / 2, dx=0.0, dy=0.0, rot=0.0) -> np.ndarray:
    """Наезд/сдвиг/поворот: точка (cx, cy) уходит в центр кадра, масштаб zoom."""
    if abs(zoom - 1) < 1e-4 and abs(cx - W / 2) < 0.5 and abs(cy - H / 2) < 0.5 and dx == 0 and dy == 0 and rot == 0:
        return img
    m = cv2.getRotationMatrix2D((cx, cy), rot, zoom)
    m[0, 2] += W / 2 - cx + dx
    m[1, 2] += H / 2 - cy + dy
    return cv2.warpAffine(img, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


@lru_cache(maxsize=1)
def vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2)
    ny = (yy - H / 2) / (H / 2)
    r = np.sqrt(nx * nx * 1.0 + ny * ny * 0.75)
    v = 1 - 0.32 * np.clip(r - 0.45, 0, 1) ** 1.4 * 1.6
    return np.clip(v, 0.45, 1)[..., None]


@lru_cache(maxsize=1)
def grain_bank() -> list:
    rng = np.random.default_rng(77)
    bank = []
    for _ in range(6):
        n = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
        bank.append(n[..., None])
    return bank


def post(img: np.ndarray, frame: int, theme: Theme, grain=4.5, ca=1.5, desat=0.0, flash=0.0,
         invert=0.0, lift=6.0, glitch=0.0) -> np.ndarray:
    """Плёнка и оптика: тонировка теней, виньетка, зерно, хроматическая аберрация,
    обесцвечивание (холодная пауза), вспышка, глич."""
    out = img
    # тени в тёмный акцент, приподнятые чёрные
    deep = np.array(theme.deep, np.float32)[None, None, :]
    lum = out.mean(axis=2, keepdims=True)
    tint = np.clip(1 - lum / 90.0, 0, 1)
    out = out + deep * 0.35 * tint + lift * (1 - lum / 255.0)
    if desat > 0:
        g = (out[..., 0:1] * 0.3 + out[..., 1:2] * 0.59 + out[..., 2:3] * 0.11)
        out = out * (1 - desat) + g * desat
    out = out * vignette_mask()
    if grain > 0:
        bank = grain_bank()
        shadow = 1.0 + 0.6 * np.clip(1 - lum / 120.0, 0, 1)
        out = out + bank[frame % len(bank)] * grain * shadow
    if flash > 0:
        out = out * (1 - flash * 0.6) + 255 * flash
    if invert > 0:
        out = out * (1 - invert) + (255 - np.clip(out, 0, 255)) * invert
    out = np.clip(out, 0, 255).astype(np.uint8)
    if ca > 0.4:
        s = int(round(ca))
        out[..., 0] = np.roll(out[..., 0], s, axis=1)
        out[..., 2] = np.roll(out[..., 2], -s, axis=1)
    if glitch > 0:
        out = do_glitch(out, frame, glitch)
    return out


def do_glitch(img: np.ndarray, frame: int, k: float) -> np.ndarray:
    rng = np.random.default_rng(frame * 31 + 5)
    out = img.copy()
    for _ in range(int(4 + 10 * k)):
        y = int(rng.integers(0, H - 40))
        hh = int(rng.integers(8, 60))
        sh = int(rng.integers(-60, 60) * k)
        out[y:y + hh] = np.roll(out[y:y + hh], sh, axis=1)
    s = int(6 * k) + 1
    out[..., 0] = np.roll(out[..., 0], s, axis=1)
    out[..., 2] = np.roll(out[..., 2], -s, axis=1)
    return out


def blur_img(img: np.ndarray, sigma: float) -> np.ndarray:
    if sigma <= 0.3:
        return img
    return cv2.GaussianBlur(img, (0, 0), sigma)
