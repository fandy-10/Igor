"""Живое лицо: живописная основа + мимика, которая рисуется каждый кадр.

Старое лицо (art.face_sprite) было «запечённым»: брови, рот и складки стояли намертво, а купольный
шейдер давал пластиковый 3D-вид. Здесь иначе:
- основа (cached): кожа плоскостями света и тени, как мазками, тёплые и холодные зоны, мазковая
  фактура, волосы прядями. Бровей, рта и мимических морщин в основе НЕТ;
- мимика (каждый кадр): брови (подъём внутренних/внешних концов, сведение), веки и прищур, рот
  (открытие, растяжение, уголки, зубы, оскал), морщины лба, межбровья, «гусиные лапки»,
  носогубные складки, бледность / прилив крови, пот, моргание, микродвижения.
Выражения задаются пресетами (EXPR) и плавно смешиваются по ключам во времени (expr_track).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, fields, replace
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import art
from art import EYE_L, EYE_R, FACE_H, FACE_W, blur, darken, ell, lighten, paint
from gfx import Canvas2x, Layers, Theme, catmull, clamp, hash01, lerp, noise1, scale_pts, shade, sprite_from, \
    tex_noise

SKIN = (214, 168, 146)
HAIR = (34, 27, 26)
SHIRT = (40, 40, 52)
BROW = (40, 30, 29)
# голова пошире, с нормальной мужской челюстью (у старой был острый «инопланетный» подбородок)
HEAD = [(450, 104), (598, 128), (696, 236), (728, 388), (720, 518), (696, 616), (648, 714), (572, 792),
        (450, 826), (328, 792), (252, 714), (204, 616), (180, 518), (172, 388), (204, 236), (302, 128)]


# =========================================================================== #
# Выражение
# =========================================================================== #
@dataclass(frozen=True)
class Expr:
    brow_in: float = 0.0     # + внутренние концы бровей вверх (страх, мольба); − вниз (боль, злость)
    brow_out: float = 0.0    # + внешние концы вверх (удивление)
    knit: float = 0.0        # сведение бровей к переносице
    eye_open: float = 1.0    # 0 — зажмурен, 1 — обычно
    wide: float = 0.0        # распахнутые глаза
    squint: float = 0.0      # прищур: нижнее веко и щёки вверх
    pupil: float = 0.40
    look_x: float = 0.0
    look_y: float = 0.0
    mouth_open: float = 0.0  # 0..1 (1 — крик)
    mouth_wide: float = 0.0  # растяжение губ в стороны
    corners: float = 0.0     # + улыбка, − уголки вниз
    teeth: float = 0.0       # видимость зубов
    clench: float = 0.0      # стиснутые зубы (оскал боли)
    sneer: float = 0.0       # подъём верхней губы, глубокие носогубки
    pale: float = 0.0        # серо-синюшная бледность
    flush: float = 0.0       # прилив крови
    sweat: float = 0.0

    def mix(self, o: "Expr", k: float) -> "Expr":
        k = clamp(k)
        return Expr(**{f.name: lerp(getattr(self, f.name), getattr(o, f.name), k) for f in fields(Expr)})


EXPR = {
    "neutral": Expr(),
    "calm": Expr(eye_open=0.92, corners=0.05),
    "uneasy": Expr(brow_in=0.35, knit=0.35, eye_open=0.9, corners=-0.25, mouth_wide=0.1, look_x=-0.3),
    "discomfort": Expr(brow_in=-0.2, knit=0.6, squint=0.35, eye_open=0.8, corners=-0.35, mouth_wide=0.25,
                       mouth_open=0.06, sneer=0.2),
    "worried": Expr(brow_in=0.7, knit=0.45, eye_open=1.0, wide=0.2, corners=-0.35, mouth_open=0.05),
    "fear": Expr(brow_in=1.0, brow_out=0.45, knit=0.5, eye_open=1.15, wide=0.85, pupil=0.3, mouth_open=0.22,
                 mouth_wide=0.4, corners=-0.45, teeth=0.2),
    "terror": Expr(brow_in=1.0, brow_out=0.7, knit=0.55, eye_open=1.25, wide=1.0, pupil=0.62, mouth_open=0.42,
                   mouth_wide=0.55, corners=-0.6, teeth=0.45, pale=0.6, sweat=1.0),
    "pain": Expr(brow_in=-0.75, knit=1.0, eye_open=0.32, squint=0.85, mouth_open=0.12, mouth_wide=0.8,
                 corners=-0.55, teeth=1.0, clench=1.0, sneer=0.75, flush=0.25, sweat=0.6),
    "agony": Expr(brow_in=-0.4, brow_out=-0.2, knit=1.0, eye_open=0.0, squint=1.0, mouth_open=1.0, mouth_wide=0.75,
                  corners=-0.5, teeth=1.0, sneer=1.0, flush=0.5),
    "gasp": Expr(brow_in=0.85, brow_out=0.3, knit=0.6, eye_open=1.1, wide=0.6, mouth_open=0.55, mouth_wide=0.05,
                 corners=-0.3, teeth=0.3, pale=0.4),
    "grim": Expr(brow_in=-0.25, knit=0.55, eye_open=0.95, corners=-0.15, mouth_wide=0.1, look_x=0.0, look_y=0.0),
    "urgent": Expr(brow_in=0.3, knit=0.7, eye_open=1.05, wide=0.35, corners=-0.2, mouth_open=0.1, mouth_wide=0.2),
}


def expr(e) -> Expr:
    return EXPR[e] if isinstance(e, str) else e


def expr_track(keys, t: float, ease=0.35) -> Expr:
    """keys: [(t, expr|name), ...] по возрастанию t. Между ключами — плавный переход длиной ease с."""
    keys = [(k, expr(e)) for k, e in keys]
    cur = keys[0][1]
    for (t0, _), (t1, e1) in zip(keys, keys[1:]):
        if t >= t1:
            cur = e1
            continue
        if t >= t1 - ease:
            u = (t - (t1 - ease)) / ease
            cur = cur.mix(e1, u * u * (3 - 2 * u))
        break
    return cur


def alive(e: Expr, T: float, seed: int = 0, tremor: float | None = None) -> Expr:
    """Микрожизнь: моргание, саккады, дрожь мышц при боли, дыхание губ."""
    pain = clamp(max(e.knit, -e.brow_in, e.clench))
    tr = (0.25 + 0.75 * pain) if tremor is None else tremor
    jit = lambda s, r: noise1(T, seed * 31 + s, r)   # noqa: E731
    # моргание примерно раз в 3.4 с (не при зажмуренных глазах)
    ph = (T + hash01(seed, 1) * 3) % 3.4
    blink = 1.0
    if ph < 0.16 and e.eye_open > 0.35:
        blink = abs(ph - 0.08) / 0.08
    sac_t = math.floor(T * 2.5) / 2.5
    return replace(
        e,
        eye_open=e.eye_open * blink,
        look_x=e.look_x + noise1(sac_t, seed + 7, 1) * 0.28,
        look_y=e.look_y + noise1(sac_t, seed + 8, 1) * 0.16,
        brow_in=e.brow_in + jit(3, 9) * 0.06 * tr,
        knit=e.knit + jit(4, 7) * 0.05 * tr,
        corners=e.corners + jit(5, 6) * 0.06 * tr,
        mouth_open=max(0.0, e.mouth_open + 0.02 * math.sin(T * 2 * math.pi / 3.2) + jit(6, 11) * 0.03 * tr),
        squint=e.squint + jit(9, 8) * 0.05 * tr,
    )


# =========================================================================== #
# Основа лица (кэш)
# =========================================================================== #
def _stroke_tex(h, w, seed, ang=62, ln=11):
    """Мазковая фактура: шум, размазанный вдоль направления кисти."""
    rng = np.random.default_rng(seed)
    n = rng.random((h // 2, w // 2)).astype(np.float32)
    k = np.zeros((ln, ln), np.float32)
    a = math.radians(ang)
    for i in range(ln):
        x = int(round(ln / 2 + (i - ln / 2) * math.cos(a)))
        y = int(round(ln / 2 + (i - ln / 2) * math.sin(a)))
        if 0 <= x < ln and 0 <= y < ln:
            k[y, x] = 1
    n = cv2.filter2D(n, -1, k / max(1, k.sum()))
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)
    return (n - n.min()) / max(1e-6, n.max() - n.min())


def _hair_outline():
    """Короткая взъерошенная стрижка: мягкие неровные пряди по силуэту, чёлка набок."""
    out = []
    n = 40
    for i in range(n + 1):
        a = math.pi * 0.97 + math.pi * 1.06 * i / n         # от левого виска через макушку к правому
        lobe = 9 * math.sin(i * 1.3 + 0.6) + 6 * math.sin(i * 2.9) + 5 * (hash01(i, 77) - 0.5)
        x = 450 + (324 + lobe * 0.5) * math.cos(a)
        y = 452 + (372 + lobe) * math.sin(a)
        out.append((x, y))
    # линия роста волос справа налево: височные углы + чёлка, зачёсанная вправо
    line = [(734, 452), (716, 360), (694, 300), (660, 262), (618, 246), (580, 252), (548, 246), (512, 250),
            (474, 244), (436, 252), (398, 262), (356, 270), (316, 282), (276, 300), (240, 334), (214, 384),
            (190, 452)]
    return out + line


def _hair_strands(hair_c):
    """Пряди рисуются прямо в цвет волос (видны только внутри маски волос, на лоб не вылезают)."""
    h, w = hair_c.shape[:2]
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    r = np.random.default_rng(9)
    for i in range(520):
        # от макушки (450, 170) веером вниз-наружу; спереди — чёлка, зачёсанная вправо
        a = r.uniform(math.pi * 0.0, math.pi * 1.0)
        x0 = 450 + r.uniform(-60, 60)
        y0 = 150 + r.uniform(-30, 40)
        ln = r.uniform(90, 260)
        dx, dy = math.cos(a) * 1.15, math.sin(a) * 0.9 + 0.25
        if dy > 0.6:                      # чёлка: тянется вправо
            dx += 0.45
        pts = [(x0, y0)]
        for k in range(1, 8):
            bend = math.sin(k / 7 * math.pi) * r.uniform(-5, 5)
            pts.append((pts[-1][0] + dx * ln / 7 + bend, pts[-1][1] + dy * ln / 7))
        if pts[-1][0] < 470 and i % 4 == 0:
            c = int(r.uniform(90, 130))
            d.line(pts, fill=(c, c - 12, c - 10, 34), width=int(r.uniform(3, 7)), joint="curve")
        else:
            c = int(r.uniform(8, 24))
            d.line(pts, fill=(c, c - 3, c - 3, 60), width=int(r.uniform(2, 5)), joint="curve")
    arr = np.asarray(im, np.float32)
    a = arr[..., 3:4] / 255.0
    hair_c[:] = hair_c * (1 - a) + arr[..., :3] * a


@lru_cache(maxsize=6)
def face_base(theme: Theme, shoulders: bool = True, gaunt: bool = False):
    w, h = FACE_W, FACE_H
    cv = Canvas2x(w, h)
    head_pts = catmull(HEAD, 10)
    if gaunt:
        head_pts = [(450 + (x - 450) * (1 - 0.06 * clamp((y - 520) / 200)), y) for x, y in head_pts]
    head = cv.mask(lambda d, s: d.polygon(scale_pts(head_pts, s), fill=255))
    ears = cv.mask(lambda d, s: (d.ellipse([v * s for v in ell(190, 478, 30, 66)], fill=255),
                                 d.ellipse([v * s for v in ell(710, 478, 30, 66)], fill=255)))
    nw = 100 if not gaunt else 86
    neck = cv.mask(lambda d, s: d.polygon(scale_pts(catmull(
        [(450 - nw, 700), (450 + nw, 700), (450 + nw + 20, 900), (450 + nw + 60, 1010), (450 - nw - 60, 1010),
         (450 - nw - 20, 900)], 6), s), fill=255))
    hair = cv.mask(lambda d, s: d.polygon(scale_pts(catmull(_hair_outline(), 4), s), fill=255))

    # ---- кожа: мягкий объём (почти плоский) + живописные плоскости ----
    warm = (255, 244, 236)
    head_c = shade(head, SKIN, rim=theme.neon, rim_side=1, ambient=0.66, key=0.40, rim_k=0.42, spec=0.0, bulge=0.3,
                   tex=0.05, seed=11, cool=warm)
    ears_c = shade(ears, tuple(c * 0.9 for c in SKIN), rim=theme.neon, rim_side=1, ambient=0.6, key=0.3, bulge=0.4,
                   tex=0.05, cool=warm)
    neck_c = shade(neck, tuple(c * 0.86 for c in SKIN), rim=theme.neon, rim_side=1, ambient=0.6, key=0.3, bulge=0.3,
                   tex=0.05, seed=5, cool=warm)

    def m(fn, b):
        return blur(cv.mask(fn), b)

    # свет: лоб, спинка носа, скула со стороны ключа (слева сверху)
    lighten(head_c, m(lambda d, s: d.ellipse([v * s for v in ell(420, 290, 165, 95)], fill=255), 30), 0.12)
    lighten(head_c, m(lambda d, s: d.ellipse([v * s for v in ell(318, 560, 78, 62)], fill=255), 22), 0.10)
    lighten(head_c, m(lambda d, s: d.polygon(scale_pts([(436, 450), (452, 450), (458, 572), (432, 572)], s),
                                             fill=255), 6), 0.14)
    # тень: теневая сторона лица (справа), виски, под скулами, под челюстью
    darken(head_c, m(lambda d, s: d.polygon(scale_pts(
        [(612, 230), (706, 360), (712, 520), (660, 660), (580, 790), (520, 836), (590, 690), (628, 540), (640, 400)],
        s), fill=255), 26), 0.26)
    for sx, k in ((-1, 0.10), (1, 0.16)):
        darken(head_c, m(lambda d, s, sx=sx: d.ellipse([v * s for v in ell(450 + sx * 226, 392, 40, 92)], fill=255),
                         22), k)
        darken(head_c, m(lambda d, s, sx=sx: d.ellipse([v * s for v in ell(450 + sx * 168, 650, 64, 36)], fill=255),
                         20), k + 0.04 + 0.1 * gaunt)
    darken(head_c, m(lambda d, s: d.polygon(scale_pts(
        [(250, 700), (330, 790), (450, 846), (570, 790), (650, 700), (600, 800), (450, 870), (300, 800)], s),
        fill=255), 16), 0.22)
    # глазницы — мягко (сами глаза рисуются каждый кадр)
    for ex, ey in (EYE_L, EYE_R):
        darken(head_c, m(lambda d, s, ex=ex, ey=ey: d.ellipse([v * s for v in ell(ex, ey - 8, 88, 48)], fill=255),
                         22), 0.16)
        paint(head_c, m(lambda d, s, ex=ex, ey=ey: d.ellipse([v * s for v in ell(ex + 4, ey + 38, 62, 18)],
                                                             fill=255), 10), (110, 70, 96), 0.22)
    # нос: боковая тень, кончик, крылья, ноздри, падающая тень под носом
    darken(head_c, m(lambda d, s: d.polygon(scale_pts([(462, 452), (478, 456), (500, 584), (474, 600)], s),
                                            fill=255), 8), 0.30)
    lighten(head_c, m(lambda d, s: d.ellipse([v * s for v in ell(446, 584, 24, 18)], fill=255), 7), 0.22)
    for nx_ in (420, 482):
        paint(head_c, m(lambda d, s, nx_=nx_: d.ellipse([v * s for v in ell(nx_, 614, 15, 8)], fill=255), 2),
              (60, 32, 34), 0.8)
        darken(head_c, m(lambda d, s, nx_=nx_: d.arc([v * s for v in ell(nx_ + (nx_ - 450) * 0.3, 600, 22, 20)],
                                                      90 if nx_ < 450 else -30, 210 if nx_ < 450 else 90, fill=255,
                                                      width=int(3 * s)), 1.4), 0.35)
    darken(head_c, m(lambda d, s: d.ellipse([v * s for v in ell(456, 632, 44, 9)], fill=255), 6), 0.22)
    # губной желобок и ямка над подбородком
    for px in (440, 460):
        darken(head_c, m(lambda d, s, px=px: d.line(scale_pts([(px, 630), (px - (450 - px) * 0.3, 670)], s),
                                                     fill=255, width=int(3 * s)), 3), 0.10)
    darken(head_c, m(lambda d, s: d.ellipse([v * s for v in ell(452, 752, 42, 9)], fill=255), 6), 0.14)
    lighten(head_c, m(lambda d, s: d.ellipse([v * s for v in ell(446, 790, 40, 22)], fill=255), 10), 0.08)
    # тёплые и холодные зоны (живопись, а не пластик)
    for sx in (-1, 1):
        paint(head_c, m(lambda d, s, sx=sx: d.ellipse([v * s for v in ell(450 + sx * 150, 590, 74, 52)], fill=255),
                        26), (204, 104, 98), 0.16)
    paint(head_c, m(lambda d, s: d.ellipse([v * s for v in ell(450, 584, 30, 22)], fill=255), 10), (206, 108, 100),
          0.20)
    stub = m(lambda d, s: d.polygon(scale_pts(catmull(
        [(300, 640), (380, 662), (450, 652), (520, 662), (600, 640), (612, 740), (530, 818), (450, 840), (370, 818),
         (288, 740)], 6), s), fill=255), 16)
    paint(head_c, stub, (118, 112, 132), 0.14)
    rng = np.random.default_rng(5)
    dots = (rng.random((h, w)) > 0.6).astype(np.float32)
    darken(head_c, stub * cv2.GaussianBlur(dots, (0, 0), 0.6), 0.10)
    paint(ears_c, m(lambda d, s: (d.ellipse([v * s for v in ell(190, 478, 16, 44)], fill=255),
                                  d.ellipse([v * s for v in ell(710, 478, 16, 44)], fill=255)), 6), (150, 80, 80), 0.4)
    # мазковая фактура + мелкая пятнистость кожи
    st = _stroke_tex(h, w, 13)
    mot = tex_noise(h, w, 17, 2.0)
    for arr in (head_c, neck_c, ears_c):
        arr *= (0.955 + 0.09 * st)[..., None]
        arr *= (0.97 + 0.06 * mot)[..., None]
    # мягкая постеризация: лёгкая «ступенька» тонов, как у живописного портрета
    q = 18.0
    head_c[:] = head_c * 0.8 + (np.round(head_c / q) * q) * 0.2
    # подложка под глазами (глаз рисуется поверх)
    for ex, ey in (EYE_L, EYE_R):
        paint(head_c, m(lambda d, s, ex=ex, ey=ey: d.ellipse([v * s for v in ell(ex, ey + 2, 58, 20)], fill=255), 3),
              (70, 42, 44), 0.55)

    # тень от подбородка на шее, кадык
    darken(neck_c, m(lambda d, s: d.ellipse([v * s for v in ell(450, 760, 160, 74)], fill=255), 22), 0.55)
    darken(neck_c, m(lambda d, s: d.line(scale_pts([(470, 860), (476, 960)], s), fill=255, width=int(10 * s)), 8),
           0.15)
    # волосы: плоские массы + пряди
    hair_c = shade(hair, HAIR, rim=theme.neon, rim_side=1, ambient=0.62, key=0.5, rim_k=0.55, bulge=0.5, tex=0.35,
                   seed=21)
    _hair_strands(hair_c)
    parts = [(ears, ears_c), (neck, neck_c)]
    if shoulders:
        sh = cv.mask(lambda d, s: d.polygon(scale_pts(catmull(
            [(-40, 1660), (-40, 1150), (40, 1060), (160, 1000), (300, 955), (450, 990), (600, 955), (740, 1000),
             (860, 1060), (940, 1150), (940, 1660)], 8), s), fill=255))
        sh_c = shade(sh, SHIRT, rim=theme.neon, rim_side=1, ambient=0.5, key=0.5, bulge=0.5, tex=0.2, seed=41)
        parts.append((sh, sh_c))
    parts += [(head, head_c), (hair, hair_c)]

    def details(d, ad):
        if shoulders:
            d.line(catmull([(300, 958), (390, 1040), (450, 1060), (510, 1040), (600, 958)], 6, closed=False),
                   fill=(16, 16, 22, 255), width=7)
            for x0, x1 in ((160, 230), (700, 650), (250, 300), (760, 700)):
                d.line([(x0, 1070), (x1, 1300)], fill=(20, 18, 26, 150), width=4)

    def gdet(g):
        for sx in (-1, 1):
            x = 450 + sx * 232
            pts = catmull([(x, 300), (x + sx * 8, 345), (x - sx * 4, 390), (x + sx * 6, 430)], 5, closed=False)
            g.line(pts, fill=theme.neon + (80,), width=3)

    anchors = {"eyeL": EYE_L, "eyeR": EYE_R, "mouth": (450, 696), "forehead": (450, 300), "chin": (450, 830),
               "neck": (450, 960), "nose": (450, 590)}
    spr = sprite_from(w, h, parts, theme, details=details, glow_details=gdet, anchors=anchors, outline_w=3, glow_w=8)
    if not shoulders:
        ys = np.arange(h, dtype=np.float32)
        fade = np.clip((990 - ys) / 110, 0, 1)
        spr.alpha *= fade[:, None]
        spr.glow = (spr.glow.astype(np.float32) * fade[:, None, None]).astype(np.uint8)
    skin = np.clip(head + ears + neck * (1 - hair), 0, 1) * (1 - hair)
    if not shoulders:
        skin *= np.clip((990 - np.arange(h, dtype=np.float32)) / 110, 0, 1)[:, None]
    spr.skin = (skin * 255).astype(np.uint8)
    return spr


@lru_cache(maxsize=16)
def _skin_mask(theme: Theme, shoulders: bool, gaunt: bool, s: float) -> Image.Image:
    sk = face_base(theme, shoulders, gaunt).skin
    if abs(s - 1) > 1e-3:
        sk = cv2.resize(sk, (max(1, int(FACE_W * s)), max(1, int(FACE_H * s))), interpolation=cv2.INTER_AREA)
    return Image.fromarray(sk, "L")


# =========================================================================== #
# Мимика
# =========================================================================== #
def _thru(p0, mid, p2, n=14):
    """Квадратичная кривая, которая ПРОХОДИТ через mid (а не тянется к нему как к контрольной точке)."""
    c = (2 * mid[0] - (p0[0] + p2[0]) / 2, 2 * mid[1] - (p0[1] + p2[1]) / 2)
    return _bez(p0, c, p2, n)


def _bez(p0, p1, p2, n=14):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def _tile(L: Layers, box, s, draw_fn, ss=2, soft=0.6):
    """Рисует фрагмент лица в отдельном тайле со сглаживанием (2×) и мягкостью, кладёт на base."""
    x0, y0, x1, y1 = [int(v) for v in box]
    tw, th = max(2, x1 - x0), max(2, y1 - y0)
    im = Image.new("RGBA", (tw * ss, th * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    draw_fn(d, lambda x, y: ((x - x0) * ss, (y - y0) * ss), ss, im)
    im = im.resize((tw, th), Image.LANCZOS)
    if soft > 0:
        im = im.filter(ImageFilter.GaussianBlur(soft))
    L.base.paste(im, (x0, y0), im)


def _brow(L: Layers, P, s, side, e: Expr):
    """Бровь: сужающийся мазок + волоски. side −1 — левая на экране."""
    inner_x = 450 + side * (46 - 16 * e.knit)
    pts_f = [
        (inner_x, 398 - 26 * e.brow_in + 7 * e.knit),
        (450 + side * 84, 386 - 18 * e.brow_in * 0.7 - 6 * e.brow_out + 4 * e.knit - 4 * max(0, -e.brow_in)),
        (450 + side * 132, 382 - 10 * e.brow_out - 6 * max(0, e.brow_in) * 0.4),
        (450 + side * 178, 398 - 14 * e.brow_out + 4 * max(0, e.brow_in)),
    ]
    cl = catmull(pts_f, 6, closed=False)
    widths = np.interp(np.linspace(0, 1, len(cl)), [0, 0.3, 0.7, 1], [24, 20, 13, 5])
    sp = [P(x, y) for x, y in cl]
    xs = [p[0] for p in sp]
    ys = [p[1] for p in sp]
    pad = 30 * s
    box = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)

    def fn(d, Q, ss, im):
        top, bot = [], []
        for i, (x, y) in enumerate(sp):
            j0, j1 = max(0, i - 1), min(len(sp) - 1, i + 1)
            dx, dy = sp[j1][0] - sp[j0][0], sp[j1][1] - sp[j0][1]
            n = math.hypot(dx, dy) or 1
            nx, ny = -dy / n, dx / n
            wv = widths[i] * s / 2
            top.append(Q(x + nx * wv * 1.1, y + ny * wv * 1.1))
            bot.append(Q(x - nx * wv * 0.9, y - ny * wv * 0.9))
        d.polygon(top + bot[::-1], fill=BROW + (215,))
        rr = np.random.default_rng(11 + side)
        for k in range(46):
            u = rr.random()
            i = int(u * (len(sp) - 1))
            x, y = sp[i]
            wv = widths[i] * s
            ox, oy = rr.uniform(-0.45, 0.45) * wv * 0.6, rr.uniform(-0.5, 0.5) * wv
            # волоски у переносицы растут вверх, дальше — вдоль брови к виску
            tx, ty = sp[min(len(sp) - 1, i + 1)][0] - sp[max(0, i - 1)][0], sp[min(len(sp) - 1, i + 1)][1] - sp[max(0, i - 1)][1]
            tn = math.hypot(tx, ty) or 1
            up = clamp(1 - u * 4)
            dx_, dy_ = lerp(tx / tn, 0, up), lerp(ty / tn - 0.35, -1, up)
            ln = (8 + 6 * (1 - u)) * s
            x2, y2 = x + ox + dx_ * ln, y + oy + dy_ * ln
            d.line([Q(x + ox, y + oy), Q(x2, y2)], fill=(24, 18, 18, 200), width=max(1, int(1.6 * s * ss)))

    _tile(L, box, s, fn, soft=0.5)


def _mouth(L: Layers, P, s, e: Expr):
    mo, mw = clamp(e.mouth_open, 0, 1.2), clamp(e.mouth_wide, -0.4, 1)
    hw = 66 * (1 + 0.26 * mw - 0.18 * mo * (1 - mw))
    oh = 96 * mo                                      # высота раскрытия
    cy_c = 694 - 12 * e.corners + 0.32 * oh           # уголки опускаются при открытом рте
    yu = 690 - 9 * e.sneer - 0.18 * oh                # внутренний край верхней губы (центр)
    yl = 699 + 0.82 * oh                              # внутренний край нижней губы (центр)
    if e.clench > 0:
        gap = 10 * e.clench * (1 - mo)
        yu -= gap * 0.5
        yl = max(yl, yu + gap + 2)
    th_u = 12 * (1 - 0.45 * mw) * (1 - 0.3 * mo)
    th_l = 17 * (1 - 0.45 * mw) * (1 - 0.25 * mo)
    Lc, Rc = (450 - hw, cy_c), (450 + hw, cy_c)
    pale = clamp(e.pale)
    lip_u = tuple(int(lerp(a, b, pale)) for a, b in zip((140, 80, 82), (118, 100, 118)))
    lip_l = tuple(int(lerp(a, b, pale)) for a, b in zip((166, 102, 100), (138, 118, 136)))
    # все кривые проходят через заданные точки (катмулл-ром), губы сужаются к уголкам
    sag = -6 * e.corners * (1 - mo)       # закрытый рот: уголки вниз — средняя линия дугой
    k6 = 0.62
    inner_u = catmull([Lc, (450 - hw * k6, yu + 1 + sag * 0.5 + 0.18 * oh * 0.6), (450, yu + sag),
                       (450 + hw * k6, yu + 1 + sag * 0.5 + 0.18 * oh * 0.6), Rc], 6, closed=False)
    inner_l = catmull([Rc, (450 + hw * k6, yl - 0.16 * oh + sag * 0.5), (450, yl + sag),
                       (450 - hw * k6, yl - 0.16 * oh + sag * 0.5), Lc], 6, closed=False)
    outer_u = catmull([Lc, (450 - hw * 0.62, yu - th_u * 0.85 + 0.18 * oh * 0.6 + sag * 0.5),
                       (450 - 17, yu - th_u - 2 + sag), (450, yu - th_u + 3 + sag), (450 + 17, yu - th_u - 2 + sag),
                       (450 + hw * 0.62, yu - th_u * 0.85 + 0.18 * oh * 0.6 + sag * 0.5), Rc], 5, closed=False)
    outer_l = catmull([Rc, (450 + hw * 0.6, yl + th_l * 0.8 - 0.16 * oh + sag * 0.5), (450, yl + th_l + sag),
                       (450 - hw * 0.6, yl + th_l * 0.8 - 0.16 * oh + sag * 0.5), Lc], 6, closed=False)
    pts_all = inner_u + inner_l + outer_u + outer_l
    sp_all = [P(x, y) for x, y in pts_all]
    pad = 26 * s
    box = (min(p[0] for p in sp_all) - pad, min(p[1] for p in sp_all) - pad,
           max(p[0] for p in sp_all) + pad, max(p[1] for p in sp_all) + pad + 20 * s)

    def fn(d, Q, ss, im):
        S = lambda pts: [Q(*P(x, y)) for x, y in pts]   # noqa: E731
        # тень под нижней губой и в уголках (кожа вокруг рта мнётся)
        lo_c = P(450, yl + th_l + 8 + sag)
        r = 46 * s * (1 + 0.3 * mw)
        d.ellipse([*Q(lo_c[0] - r, lo_c[1] - 9 * s), *Q(lo_c[0] + r, lo_c[1] + 11 * s)], fill=(70, 34, 38, 46))
        for cx_ in (Lc, Rc):
            q = P(*cx_)
            d.ellipse([*Q(q[0] - 9 * s, q[1] - 7 * s), *Q(q[0] + 9 * s, q[1] + 7 * s)], fill=(60, 28, 30, 70))
        opening = inner_u + inner_l
        if yl - yu > 3:
            d.polygon(S(opening), fill=(36, 12, 16, 255))
            # язык при широко открытом рте
            if mo > 0.35:
                tc = P(450, yl - 0.12 * oh)
                tr = hw * 0.55 * s
                d.ellipse([*Q(tc[0] - tr, tc[1] - tr * 0.45), *Q(tc[0] + tr, tc[1] + tr * 0.5)], fill=(150, 66, 76, 230))
            # зубы: верхний ряд от внутреннего края верхней губы, нижний — при крике/оскале
            if e.teeth > 0.05:
                ta = int(255 * clamp(e.teeth))
                mk = Image.new("L", im.size, 0)
                ImageDraw.Draw(mk).polygon(S(opening), fill=255)
                tim = Image.new("RGBA", im.size, (0, 0, 0, 0))
                td = ImageDraw.Draw(tim, "RGBA")
                tooth_h = 15 + 6 * e.clench
                up = inner_u + [(x, y + tooth_h) for x, y in inner_u[::-1]]
                td.polygon(S(up), fill=(228, 218, 204, ta))
                if e.clench > 0.3:
                    lo_h = 9 + 5 * e.clench
                    lo = inner_l + [(x, y - lo_h) for x, y in inner_l[::-1]]
                    td.polygon(S(lo), fill=(208, 198, 186, ta))
                # промежутки между зубами
                for k in range(-4, 5):
                    x = 450 + k * hw / 5.2
                    yy = np.interp(x, [p[0] for p in inner_u], [p[1] for p in inner_u])
                    td.line([Q(*P(x, yy)), Q(*P(x, yy + tooth_h - 2))], fill=(150, 130, 120, int(ta * 0.7)),
                            width=max(1, int(1.2 * s * ss)))
                if e.clench > 0.3:
                    td.line(S([(450 - hw * 0.9, (yu + yl) / 2), (450 + hw * 0.9, (yu + yl) / 2)]),
                            fill=(90, 70, 70, ta), width=max(1, int(2 * s * ss)))
                # тень верхней губы на зубах
                td.line(S(inner_u), fill=(70, 40, 40, int(ta * 0.6)), width=max(1, int(4 * s * ss)))
                im.alpha_composite(Image.composite(tim, Image.new("RGBA", im.size, (0, 0, 0, 0)), mk))
        # губы
        d.polygon(S(outer_u + inner_u[::-1]), fill=lip_u + (235,))
        d.polygon(S(inner_l + outer_l), fill=lip_l + (225,))
        # блик на нижней губе и линия смыкания
        hl = P(442, yl + th_l * 0.55 + sag)
        d.ellipse([*Q(hl[0] - 18 * s, hl[1] - 4 * s), *Q(hl[0] + 18 * s, hl[1] + 4 * s)], fill=(255, 220, 214, 70))
        if yl - yu <= 3:
            d.line(S(inner_u), fill=(44, 20, 24, 240), width=max(1, int(3.5 * s * ss)))
        else:
            d.line(S(inner_u), fill=(44, 20, 24, 200), width=max(1, int(2 * s * ss)))
        # контур верхней губы чуть темнее (живописный акцент)
        d.line(S(outer_u), fill=(110, 60, 62, 90), width=max(1, int(1.5 * s * ss)))

    _tile(L, box, s, fn, soft=0.55)


def _wrinkles(L: Layers, P, s, e: Expr):
    d = L.d
    W_ = lambda a: (88, 48, 46, int(clamp(a) * 150))      # noqa: E731
    Hl = lambda a: (255, 228, 218, int(clamp(a) * 45))    # noqa: E731
    lw = max(1, int(2.6 * s))

    def ln(pts, a):
        if a <= 0.02:
            return
        sp = [P(x, y) for x, y in pts]
        d.line([(x, y - 2.5 * s) for x, y in sp], fill=Hl(a), width=lw)
        d.line(sp, fill=W_(a), width=lw, joint="curve")

    # горизонтальные морщины лба (страх — дугой вверх в центре)
    a = clamp(max(0, e.brow_in) * 0.7 + max(0, e.brow_out) * 0.6)
    for i, y in enumerate((318, 342, 364)):
        bow = 10 * max(0, e.brow_in) - 4 * max(0, e.brow_out)
        for x0, x1, xm in ((-120 + i * 14, -12, -60), (14, 112 - i * 12, 60)):
            mid_y = y - bow * (1 - abs(xm) / 140) + 2 * math.sin(i * 2 + xm)
            pts = _bez((450 + x0, y + 5 - bow * 0.2), (450 + xm, mid_y - 3), (450 + x1, y + 1 - bow * 0.8), 10)
            ln(pts, a * (0.75 - i * 0.15))
    # межбровье: вертикальные складки при сведении / боли
    a = clamp(e.knit * 0.9 + max(0, -e.brow_in) * 0.5)
    for sx in (-1, 1):
        x = 450 + sx * (14 + 4 * (1 - e.knit))
        ln(_bez((x + sx * 2, 404), (x - sx * 3, 388), (x + sx * 3, 372), 8), a * 0.75)
    # переносица мнётся при оскале
    ln(_bez((420, 438), (450, 446 + 4 * e.sneer), (480, 438), 8), e.sneer * 0.7)
    # гусиные лапки и мешки при прищуре
    a = clamp(e.squint)
    for (ex, ey), side in ((EYE_L, -1), (EYE_R, 1)):
        ox = ex + side * 70
        for k, dy in enumerate((-14, 0, 14)):
            ln([(ox, ey + dy * 0.5), (ox + side * 26, ey + dy * 1.4 + 2)], a * (0.8 - abs(k - 1) * 0.2))
        ln(_bez((ex - 52, ey + 30), (ex, ey + 44 - 8 * a), (ex + 52, ey + 30), 10), a * 0.8)
    # носогубные складки углубляются при оскале, крике, улыбке
    a = clamp(0.25 + e.sneer * 0.6 + e.mouth_open * 0.4 + e.squint * 0.25 + max(0, e.corners) * 0.4)
    for sx in (-1, 1):
        x0 = 450 + sx * 40
        hw = 66 * (1 + 0.26 * e.mouth_wide)
        pts = catmull([(x0, 612 - 6 * e.sneer), (450 + sx * (66 + 6 * e.sneer), 650),
                       (450 + sx * (hw + 14), 700 + 0.3 * 96 * e.mouth_open)], 6, closed=False)
        ln(pts, a)
    # подбородок морщится при опущенных уголках
    ln(_bez((428, 780), (450, 772), (472, 780), 6), clamp(-e.corners) * 0.5 * (1 - e.mouth_open))


def _tint(L: Layers, theme, cx, cy, s, shoulders, gaunt, col, a):
    if a <= 0.01:
        return
    mk = _skin_mask(theme, shoulders, gaunt, round(s, 3))
    x0, y0 = int(cx - mk.width / 2), int(cy - mk.height / 2)
    lut = [int(v * a) for v in range(256)]
    L.base.paste(Image.new("RGB", mk.size, col), (x0, y0), mk.point(lut))


def draw_face(L: Layers, theme: Theme, cx, cy, s: float, T: float, e: Expr, shoulders=True, gaunt=False,
              life=True, seed=0, veins=0.5):
    """Лицо целиком: основа + оттенок кожи + морщины + глаза + брови + рот + пот."""
    if life:
        e = alive(e, T, seed)
    spr = face_base(theme, shoulders, gaunt)
    spr.paste_into(L, cx, cy, s)

    def P(x, y):
        return cx + (x - FACE_W / 2) * s, cy + (y - FACE_H / 2) * s

    _tint(L, theme, cx, cy, s, shoulders, gaunt, (168, 178, 192), 0.32 * clamp(e.pale))
    _tint(L, theme, cx, cy, s, shoulders, gaunt, (206, 70, 66), 0.22 * clamp(e.flush))
    _wrinkles(L, P, s, e)
    look = (clamp(e.look_x, -1, 1), clamp(e.look_y, -1, 1))
    op = clamp(e.eye_open * (1 - 0.4 * clamp(e.squint)), 0, 1.3)
    for (ex, ey), side in ((EYE_L, -1), (EYE_R, 1)):
        x, y = P(ex, ey)
        if op < 0.3:   # веко: кожа поверх тёмной подложки глаза
            lid_a = int(255 * clamp((0.3 - op) / 0.2))
            _tile(L, (x - 80 * s, y - 50 * s, x + 80 * s, y + 50 * s), s, lambda d, Q, ss, im, x=x, y=y: d.ellipse(
                [*Q(x - 64 * s, y - 26 * s), *Q(x + 64 * s, y + 22 * s)], fill=(178, 128, 114, lid_a)), soft=3)
        art.draw_eye(L, theme, x, y + 4 * s * clamp(e.squint), s, T, pupil=e.pupil, open_=op, wide=e.wide, look=look,
                     veins=veins, side=side)
        if op < 0.15 and e.squint > 0.5:      # зажмуренный глаз: складки века
            for k in range(3):
                pts = _bez((ex - 56, ey - 10 - k * 9), (ex, ey - 26 - k * 12), (ex + 56, ey - 10 - k * 9), 10)
                L.d.line([P(*p) for p in pts], fill=(90, 50, 50, 120 - k * 30), width=max(1, int(2.2 * s)))
    for side in (-1, 1):
        _brow(L, P, s, side, e)
    _mouth(L, P, s, e)
    if e.sweat > 0.02:
        pts = [(330, 300), (560, 285), (470, 330), (640, 420), (262, 430), (380, 250), (610, 560), (300, 600),
               (520, 270), (680, 330)]
        art.draw_sweat(L, [P(x, y) for x, y in pts], s * 1.3, T, clamp(e.sweat))
    return spr
