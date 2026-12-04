"""
«ПОСЛЕДНИЙ СВЕТ». Часть 3 — «Мама». Раскадровка (21 план, 94,5 с).
Продолжение части 2: тот же мир, персонажи, движок и голоса.
"""
from __future__ import annotations

import math

import cairo
import numpy as np

import fx
from bg import Cam, dead_sun, ident, sky
from bg2 import gate
from bg3 import HZ, ground_scale, plain_ground
from bg4 import (HZR, INS_SIZE, INS_Y, INSCRIPTION, SHARDS, SUN_C, heart_cage, horizon_wall, mural, ruins,
                 shard_path)
from core import (H, INK, TAU, W, alpha, circle, clamp, default_grade, ease_in, ease_io, ease_out, ellipse, glow, hexc,
                  lerp, linear, poly, radial, remap, rnd, saved, shade, smooth, src, text_path)
from ep01 import FAKE, GAS, YAS, Shot, bokeh, face_blink, night_backdrop, title_word, wind
from ep02 import far_eyes
from parts import hand_skin
from people import Adult, Mother, extinguished, tong_scar, townsfolk
from rig import Face, Pose, idle, saccade, solve, walk
from timeline03 import DURATION, LINES, speak

NAME = "lastlight_ep03"
SUBS = "subs03"

MOM = Mother()
MOM.cfg["scar"] = True
CROWD = [extinguished(i + 10, scar=True) for i in range(12)]
MAN = townsfolk(4)
MAN_DEAD = Adult(**{**MAN.cfg, "pale": True, "dead": True, "skin": hexc("a9b9c8"), "mitt": hexc("8a96a4")})
AMBER = (1.0, 0.62, 0.22)
BRASS = hexc("c9a04e")


def yas_light(fr, x, y, k=1.0, r=900):
    fl = 0.82 + 0.18 * math.sin(fr_t[0] * 17) * math.sin(fr_t[0] * 5.3)
    fr.add_light(x, y, r, FAKE, k=0.45 * k * fl)


fr_t = [0.0]


def dim(fr, a=0.45, y0=0, y1=H):
    c = fr.ctx
    with saved(c):
        c.identity_matrix()
        c.rectangle(0, y0, W, y1 - y0)
        src(c, (0.03, 0.03, 0.06, a))
        c.fill()


def mom_face(T, lid=None, pupil=1.0, **kw):
    f = Face(open_l=1.0, open_r=1.0, mouth_open=0.05, pupil=pupil, worry=0.45, brow_l=0.35, brow_r=0.35, smile=0.1)
    for k, v in kw.items():
        setattr(f, k, v)
    if lid is not None:
        m = speak(lid, T)
        f.mouth_open = clamp(m * 0.65) + 0.04
        f.mouth_wide = -0.25 + 0.35 * math.sin(T * 8.3)
    face_blink(f, T, 14, 0.6)
    return f


# =========================================================================== #
# 1. Мама: «Ясенька… как ты выросла»
# =========================================================================== #
def s01(fr, t, T):
    night_backdrop(fr, top=hexc("06070d"), bot=hexc("141624"))
    bokeh(fr, T, n=9, seed=81, k=0.5, cold=True)
    f = mom_face(T, "01", smile=0.25 + 0.1 * smooth(remap(T, 2.2, 3.2)), gaze_x=-0.35, gaze_y=0.25, worry=0.6,
                 brow_l=0.5, brow_r=0.5)
    p = Pose(x=600, y=2560, s=3.3, turn=-0.35, head_turn=-0.38, head_tilt=0.1, head_look=-0.1, t=T, seed=401,
             dead=True, face=f, wind=wind(T) * 0.5)
    idle(p, T, 401, 0.5)
    cam = Cam(540, 960, 1.02 + 0.035 * t)
    cam.apply(fr)
    MOM.draw(fr, p)
    ident(fr)
    fl = 0.8 + 0.2 * math.sin(T * 19) * math.sin(T * 6)
    fr.add_light(-150, 1700, 1600, FAKE, k=0.55 * fl)
    fr.add_light(1200, 300, 1200, (0.45, 0.55, 0.85), k=0.35)
    glow(fr.ectx, 520, 820, 520, AMBER, a=0.1)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(0, 1, 2), density=0.6)
    return dict(bloom=1.0)


# =========================================================================== #
# 2. Мама касается щеки Яси
# =========================================================================== #
def s02(fr, t, T):
    plain_ground(fr, T, sun_x=800, sun_y=320, sun_r=120)
    far_eyes(fr, T, n=90, seed=31)
    fx.fog_band(fr.ctx, T, HZ - 40, HZ + 260, speed=10, col=(0.42, 0.46, 0.62), alpha_k=0.5)
    for k, (x, y) in enumerate(((120, 1230), (960, 1250), (300, 1150), (820, 1140))):
        p = Pose(x=x, y=y, s=ground_scale(y), turn=0.4 if x < 540 else -0.4, head_turn=0.3 if x < 540 else -0.3, t=T,
                 seed=210 + k, dead=True, face=Face(mouth_open=0.1))
        idle(p, T, 210 + k, 0.5)
        CROWD[k].draw(fr, p)
    dim(fr, 0.4, HZ - 300, H)
    # Яся смотрит вверх на маму
    fy = Face(open_l=1.12, open_r=1.12, worry=0.8, brow_l=0.7, brow_r=0.7, pupil=0.9, gaze_x=0.6, gaze_y=-0.55,
              mouth_open=0.1, tremble=0.6, tear=smooth(remap(t, 1.5, 3.5)))
    face_blink(fy, T, 21, 0.5)
    py = Pose(x=400, y=1760, s=0.92, turn=0.55, head_turn=0.55, head_look=0.38, t=T, fake=True, light=1.0,
              light_col=FAKE, light_flicker=1.0, face=fy, seed=91, wind=wind(T))
    idle(py, T, 91)
    py.arm_l = (0.25, 0.5)
    py.arm_r = (0.3, 0.6)
    jy = solve(py, YAS.dims)
    hx, hy = py.x + jy.head[0] * py.s, py.y + jy.head[1] * py.s
    R = YAS.dims["head_r"] * py.s
    # мама наклоняется
    u = ease_io(remap(t, 0.4, 1.9))
    fm = mom_face(T, None, gaze_x=-0.55, gaze_y=0.45, smile=0.2, worry=0.55)
    pm = Pose(x=650, y=1740, s=0.92, turn=-0.6, head_turn=-0.55, head_look=-0.4, head_tilt=0.12, t=T, seed=402,
              dead=True, face=fm, wind=wind(T) * 0.5)
    idle(pm, T, 402, 0.5)
    pm.lean = 0.18 * u
    pm.bob = 26 * u
    cheek = (hx + 0.75 * R, hy + 0.25 * R)
    rest = (cheek[0] + 120, cheek[1] + 260)
    tx, ty = lerp(rest[0], cheek[0], u), lerp(rest[1], cheek[1], u)
    pm.hand_r_target = ((tx - pm.x) / pm.s, (ty - pm.y) / pm.s)
    pm.hand_r = "open"
    YAS.draw(fr, py)
    MOM.draw(fr, pm)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=0.95)


# =========================================================================== #
# 3. Глаза мамы светятся тёплым
# =========================================================================== #
def s03(fr, t, T):
    night_backdrop(fr, top=hexc("05060b"), bot=hexc("10121c"))
    bokeh(fr, T, n=8, seed=82, k=0.45, cold=True)
    pulse = smooth(remap(T, 10.7, 11.6))
    f = mom_face(T, None, pupil=0.85 + 0.15 * pulse, gaze_x=-0.2, gaze_y=0.1, smile=0.15, open_l=1.0, open_r=1.0)
    p = Pose(x=560, y=0, s=7.6, turn=-0.12, head_turn=-0.18, head_tilt=0.06, t=T, seed=403, dead=True, face=f,
             wind=wind(T) * 0.3)
    idle(p, T, 403, 0.3)
    j = solve(p, MOM.dims)
    p.y = 1010 - j.head[1] * p.s - 0.1 * MOM.dims["head_r"] * p.s
    cam = Cam(540, 960, 1.0 + 0.05 * t)
    cam.apply(fr)
    MOM.draw(fr, p)
    ident(fr)
    fr.add_light(300, 2300, 1500, FAKE, k=0.4)
    fr.add_light(900, 0, 1200, (0.45, 0.55, 0.85), k=0.3)
    glow(fr.ectx, 540, 960, 700, AMBER, a=0.06 + 0.08 * pulse)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(1, 2), density=0.5)
    return dict(bloom=1.05)


# =========================================================================== #
# 4. «Я помнила тебя… Мы не мёртвые, Ясь»
# =========================================================================== #
def s04(fr, t, T):
    plain_ground(fr, T, sun_x=260, sun_y=300, sun_r=110)
    far_eyes(fr, T, n=110, seed=41)
    fx.fog_band(fr.ctx, T, HZ - 40, HZ + 300, speed=10, col=(0.42, 0.46, 0.62), alpha_k=0.55)
    dim(fr, 0.35, HZ - 300, H)
    firm = smooth(remap(T, 16.6, 17.2))
    f = mom_face(T, "03", gaze_x=-0.3, gaze_y=0.35, smile=0.2 * (1 - firm), worry=0.55 - 0.3 * firm,
                 brow_l=0.4 - 0.25 * firm, brow_r=0.4 - 0.25 * firm, angry=0.15 * firm)
    p = Pose(x=700, y=2300, s=2.2, turn=-0.35, head_turn=-0.4, head_look=-0.2, head_tilt=0.06, t=T, seed=404,
             dead=True, face=f, wind=wind(T) * 0.6)
    idle(p, T, 404, 0.6)
    cam = Cam(540, 960, 1.0 + 0.02 * t)
    cam.apply(fr)
    MOM.draw(fr, p)
    # Яся со спины в левом нижнем углу
    py = Pose(x=150, y=2780, s=2.9, turn=0.0, t=T, back=True, fake=True, light=1.0, light_col=FAKE, light_flicker=1.0,
              seed=92, wind=wind(T))
    idle(py, T, 92)
    py.head_tilt = -0.08
    YAS.draw(fr, py)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.7)
    return dict(bloom=0.95)


# =========================================================================== #
# 5. Круг Погасших. «Наш свет не погас. Его вынули»
# =========================================================================== #
def s05(fr, t, T):
    plain_ground(fr, T, sun_x=820, sun_y=300, sun_r=110)
    far_eyes(fr, T, n=120, seed=51)
    fx.fog_band(fr.ctx, T, HZ - 40, HZ + 240, speed=10, col=(0.42, 0.46, 0.62), alpha_k=0.5)
    figs = []
    for k in range(11):
        a = math.pi * 0.92 + (math.pi * 1.16) * k / 10
        x = 540 + 470 * math.cos(a)
        y = 1420 + 230 * math.sin(a)
        figs.append((y, "c", k, x))
    figs.append((1560, "mom", 0, 610))
    figs.append((1575, "yas", 0, 460))
    touch = ease_io(remap(T, 22.6, 23.3))
    for (y, kind, k, x) in sorted(figs):
        s = ground_scale(y)
        if kind == "c":
            tc = clamp((540 - x) / 400, -1, 1) * 0.7
            p = Pose(x=x, y=y, s=s, turn=tc, head_turn=tc * 0.8, head_tilt=0.08 * math.sin(k * 1.7), t=T,
                     seed=220 + k, dead=True, face=Face(mouth_open=0.1, pupil=1.0))
            idle(p, T, 220 + k, 0.5)
            p.arm_l = (0.05, 0.1)
            p.arm_r = (0.05, 0.1)
            CROWD[k % len(CROWD)].draw(fr, p)
        elif kind == "mom":
            f = mom_face(T, "04", gaze_x=-0.4, gaze_y=0.2)
            p = Pose(x=x, y=y, s=s, turn=-0.5, head_turn=-0.45, head_look=-0.15, t=T, seed=405, dead=True, face=f)
            idle(p, T, 405, 0.5)
            if touch > 0:
                j = solve(p, MOM.dims)
                cx, cy = MOM.chest_center(j, p)
                rest = (j.wr_n[0], j.wr_n[1])
                p.hand_r_target = (lerp(rest[0], cx - 10, touch), lerp(rest[1], cy + 10, touch))
                p.hand_r = "open"
            MOM.draw(fr, p)
        else:
            f = Face(open_l=1.1, open_r=1.1, worry=0.8, brow_l=0.6, brow_r=0.6, pupil=0.8, gaze_x=0.5, gaze_y=-0.4)
            face_blink(f, T, 22)
            p = Pose(x=x, y=y, s=s, turn=0.5, head_turn=0.5, head_look=0.3, t=T, fake=True, light=1.0, light_col=FAKE,
                     light_flicker=1.0, face=f, seed=93, wind=wind(T))
            idle(p, T, 93)
            YAS.draw(fr, p)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=0.95)


# =========================================================================== #
# 6. Макро: ворот распахнут, под инеем — окошко и шрамы от щипцов
# =========================================================================== #
FROST = [(rnd(i, 1) * W, 520 + rnd(i, 2) * 1150, 3 + 9 * rnd(i, 3) ** 2, rnd(i, 4) * TAU) for i in range(520)]


def frost_star(c, x, y, r, a):
    c.new_path()
    for k in range(3):
        aa = a + k * math.pi / 3
        c.move_to(x - math.cos(aa) * r, y - math.sin(aa) * r)
        c.line_to(x + math.cos(aa) * r, y + math.sin(aa) * r)
    c.set_line_width(max(1.0, r * 0.22))
    c.stroke()


def sleeve(c, x0, y0, x1, y1, w):
    """Рукав маминой куртки: от запястья (x0,y0) к (x1,y1), с меховой манжетой."""
    from core import catmull, ink as _ink, resample_widths, tube
    mx, my = (x0 + x1) / 2 + w * 0.3, (y0 + y1) / 2
    pts = catmull([(x0, y0), (mx, my), (x1, y1)], 6)
    c.new_path()
    poly(c, tube(pts, resample_widths([w * 0.9, w * 1.1, w * 1.3], len(pts))))
    _ink(c, hexc("3a5452"), lw=1.0, seed=997, wob=0.5)
    ang = math.atan2(y1 - y0, x1 - x0)
    c.new_path()
    ellipse(c, x0 + math.cos(ang) * w * 0.25, y0 + math.sin(ang) * w * 0.25, w * 0.62, w * 0.3, ang + math.pi / 2)
    _ink(c, hexc("7a8a88"), lw=0.9, seed=998, wob=0.6)


def s06(fr, t, T):
    c, e = fr.ctx, fr.ectx
    night_backdrop(fr, top=hexc("0a0b12"), bot=hexc("151722"))
    cam = Cam(540, 1000, 1.0 + 0.035 * t)
    cam.apply(fr)
    open_k = ease_io(remap(T, 24.4, 25.8))
    wipe = lerp(-200, W + 200, ease_io(remap(T, 26.0, 28.0)))
    WX, WY, WR = 540, 1080, 190
    # кожа груди
    c.new_path()
    poly(c, [(-200, 2400), (-200, 300), (W + 200, 300), (W + 200, 2400)])
    c.set_source(linear(0, 300, 0, 2000, [(0, hexc("aab4c0")), (1, hexc("8a94a6"))]))
    c.fill()
    # ключицы и тень шеи
    src(c, alpha(hexc("6a7488"), 0.6))
    c.set_line_width(10)
    for sx in (-1, 1):
        c.move_to(540 + sx * 70, 640)
        c.curve_to(540 + sx * 200, 600, 540 + sx * 360, 640, 540 + sx * 520, 600)
    c.stroke()
    c.new_path()
    ellipse(c, 540, 420, 220, 160)
    src(c, alpha(hexc("5a6478"), 0.5))
    c.fill()
    # окошко со шрамами (крупно)
    with saved(c), saved(e):
        c.translate(WX, WY)
        c.scale(WR / 28, WR / 28)
        c.new_path()
        circle(c, 0, 0, 28)
        c.set_source(linear(-28, -28, 28, 28, [(0, hexc("9a8a62")), (0.5, hexc("6f6a60")), (1, hexc("3e3a34"))]))
        c.fill_preserve()
        c.set_line_width(0.9)
        src(c, INK)
        c.stroke()
        inner = 28 * 0.74
        c.new_path()
        circle(c, 0, 0, inner)
        c.set_source(radial(-4, -4, inner, [(0, hexc("0a0a10")), (1, hexc("1e2430"))]))
        c.fill()
        # отражение в мёртвом стекле
        c.new_path()
        ellipse(c, -7, -8, 6, 3, -0.6)
        src(c, (0.6, 0.66, 0.8, 0.35))
        c.fill()
        c.set_line_width(2.4)
        src(c, hexc("3a3a40"))
        c.move_to(-inner, 0)
        c.line_to(inner, 0)
        c.move_to(0, -inner)
        c.line_to(0, inner)
        c.stroke()
        # заклёпки кольца
        for k in range(12):
            a = TAU * k / 12
            circle(c, math.cos(a) * 25, math.sin(a) * 25, 0.9)
            src(c, hexc("2a2620"))
            c.fill()
        tong_scar(c, 28, inner, 7)
    # ворот куртки распахивается
    for side in (-1, 1):
        ang = -side * (0.04 + 0.42 * open_k)
        with saved(c):
            c.translate(540 + side * 40, 380)
            c.rotate(ang)
            c.translate(-(540 + side * 40), -380)
            x0 = 540 + side * (60 + 90 * open_k)
            pts = [(x0, 380), (x0 + side * 40, 900), (x0 + side * 120, 1500), (x0 + side * 140, 2400),
                   (x0 + side * 900, 2400), (x0 + side * 900, 300), (x0 + side * 160, 300)]
            c.new_path()
            poly(c, pts)
            c.set_source(linear(x0, 0, x0 + side * 700, 0, [(0, hexc("4a6a66")), (0.2, hexc("3a5452")), (1, hexc("263836"))]))
            from core import ink as _ink
            _ink(c, None, lw=0, wob=0.6, seed=990 + side, keep=True)
            c.fill_preserve()
            from core import stroke as _stroke
            _stroke(c, lw=1.3, seed=990 + side, wob=0)
            # меховая опушка борта
            c.new_path()
            c.move_to(x0, 380)
            c.line_to(x0 + side * 40, 900)
            c.line_to(x0 + side * 120, 1500)
            c.line_to(x0 + side * 140, 2400)
            c.set_line_width(46)
            src(c, hexc("7a8a88"))
            c.stroke()
            # заплатка и шов
            c.new_path()
            from core import rrect
            rrect(c, x0 + side * 260 - 60, 1250, 120, 100, 10)
            src(c, hexc("4e6e6a"))
            c.fill_preserve()
            c.set_dash([10, 8])
            c.set_line_width(3)
            src(c, hexc("a8b4b0"))
            c.stroke()
            c.set_dash([])
    # иней: стирается пальцами слева направо
    src(c, (0.9, 0.95, 1.0, 0.85))
    for (x, y, r, a) in FROST:
        if x < wipe - 60 and 760 < y < 1420:
            continue
        frost_star(c, x, y, r, a)
    # пальцы мамы
    if 0 < remap(T, 25.9, 28.3) < 1:
        hx = wipe - 40
        hy = 1180 + 60 * math.sin(T * 3)
        sleeve(c, hx + 40, hy + 10, hx + 260, H + 300, 190)
        hand_skin(c, hx, hy, -1.9, 120, hexc("b8c2cc"), kind="open", seed=995, thumb_side=1)
    ident(fr)
    fl = 0.82 + 0.18 * math.sin(T * 17) * math.sin(T * 5.3)
    fr.add_light(250, 1900, 1300, FAKE, k=0.55 * fl)
    fr.add_light(900, 200, 1200, (0.45, 0.55, 0.85), k=0.3)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(1, 2), density=0.5)
    return dict(bloom=0.9)


# =========================================================================== #
# 7. Ряд Погасших: у каждого такой же шрам
# =========================================================================== #
def s07(fr, t, T):
    night_backdrop(fr, top=hexc("090a12"), bot=hexc("1c1e2c"))
    bokeh(fr, T, n=8, seed=83, k=0.35, cold=True)
    pan = lerp(0, 900, ease_io(t / 3.2))
    for k in range(6):
        x = 120 + k * 360 - pan
        p = Pose(x=x, y=0, s=2.5, turn=0.05 * math.sin(k), head_turn=0.1 * math.sin(k * 2), head_tilt=0.05 * math.sin(k),
                 t=T, seed=240 + k, dead=True, face=Face(mouth_open=0.1, pupil=1.0))
        idle(p, T, 240 + k, 0.5)
        j = solve(p, CROWD[k].dims)
        cx, cy = CROWD[k].chest_center(j, p)
        p.y = 1080 - cy * p.s + 40 * math.sin(k * 1.3)
        CROWD[(k + 4) % len(CROWD)].draw(fr, p)
    fx.fog_band(fr.ctx, T, 1300, 1920, speed=20, col=(0.42, 0.46, 0.62), alpha_k=0.4)
    fr.add_light(540, 2200, 1100, FAKE, k=0.25)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.7)
    return dict(bloom=0.95)


# =========================================================================== #
# 8. Воспоминание: за воротами Гаситель вынимает искру щипцами
# =========================================================================== #
def memory_grade(f):
    lum = f.mean(axis=2, keepdims=True)
    warm = np.clip((f[..., 2:3] - f[..., 0:1]) * 2.2 - 0.15, 0, 1)
    cold = lum * np.array([1.18, 0.98, 0.8], np.float32)[None, None, :]
    f = cold * (1 - warm) + f * warm
    return default_grade(f * 0.95)


def tongs(fr, hand, tip, open_k=0.3, s=1.0, spark=0.0, t=0.0):
    """Латунные щипцы: рукояти у hand, губки у tip; spark — искра в губках (0..1)."""
    c, e = fr.ctx, fr.ectx
    dx, dy = tip[0] - hand[0], tip[1] - hand[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    piv = (hand[0] + dx * 0.62, hand[1] + dy * 0.62)
    for side in (-1, 1):
        h = (hand[0] + nx * side * 22 * s, hand[1] + ny * side * 22 * s)
        j = (tip[0] + nx * side * (6 + 26 * open_k) * s, tip[1] + ny * side * (6 + 26 * open_k) * s)
        c.new_path()
        c.move_to(*h)
        c.line_to(*piv)
        c.curve_to(piv[0] + ux * 60 * s + nx * side * 30 * open_k * s, piv[1] + uy * 60 * s + ny * side * 30 * open_k * s,
                   j[0] - ux * 30 * s + nx * side * 18 * s, j[1] - uy * 30 * s + ny * side * 18 * s, j[0], j[1])
        c.set_line_width(13 * s)
        src(c, INK)
        c.stroke_preserve()
        c.set_line_width(8 * s)
        c.set_source(linear(hand[0], hand[1], tip[0], tip[1], [(0, hexc("8a6a30")), (0.5, hexc("e8c070")), (1, hexc("a07a38"))]))
        c.stroke()
    circle(c, piv[0], piv[1], 9 * s)
    src(c, hexc("6a5024"))
    c.fill()
    if spark > 0:
        fl = 0.85 + 0.15 * math.sin(t * 23) * math.sin(t * 7)
        circle(e, tip[0] + ux * 6 * s, tip[1] + uy * 6 * s, 13 * s)
        e.set_source_rgba(1, 0.95, 0.75, spark)
        e.fill()
        glow(e, tip[0], tip[1], 90 * s, (1.0, 0.75, 0.38), a=0.8 * spark * fl)
        glow(e, tip[0], tip[1], 260 * s, (1.0, 0.6, 0.28), a=0.3 * spark * fl)
        fr.lctx.save()
        glow(fr.lctx, tip[0], tip[1], 700 * s, (1.0, 0.7, 0.4), a=0.5 * spark * fl)
        fr.lctx.restore()


PULL_T = 36.3


def s08a(fr, t, T):
    cam = Cam(560, 1330, 1.5 + 0.03 * t)
    gate(fr, cam, T, open_k=0.6)
    cam.apply(fr)
    pulled = T >= PULL_T
    # человек на коленях
    fm = Face(open_l=1.15, open_r=1.15, worry=1.0, brow_l=0.9, brow_r=0.9, pupil=0.6, mouth_open=0.25 if not pulled else 0.4,
              tremble=1.0, gaze_x=0.6, gaze_y=0.2)
    face_blink(fm, T, 31, 0.4)
    pm = Pose(x=420, y=1760, s=0.95, turn=0.6, head_turn=0.5, head_look=0.15 - 0.3 * pulled, t=T, seed=31,
              light=lerp(1.0, 0.0, smooth(remap(T, PULL_T, PULL_T + 0.3))), light_col=(1.0, 0.78, 0.4), face=fm)
    pm.bob = 150
    pm.foot_l = (-40, 0)
    pm.foot_r = (110, 0)
    pm.lean = -0.1 + 0.25 * smooth(remap(T, PULL_T, PULL_T + 0.6))
    pm.arm_l = (0.6, 1.4)
    pm.arm_r = (0.5, 1.2)
    who = MAN_DEAD if T > PULL_T + 0.5 else MAN
    if who is MAN_DEAD:
        pm.face.pupil = smooth(remap(T, PULL_T + 0.6, PULL_T + 1.2))
    who.draw(fr, pm)
    cx, cy = (lambda j: who.chest_center(j, pm))(solve(pm, who.dims))
    chest = (pm.x + cx * pm.s, pm.y + cy * pm.s)
    # Гаситель
    pg = Pose(x=800, y=1760, s=1.0, turn=-0.7, head_turn=-0.6, head_tilt=-0.15, t=T, seed=6)
    idle(pg, T, 6)
    pg.lean = 0.2
    reach = ease_io(remap(T, 33.6, 35.4))
    back = ease_io(remap(T, PULL_T, PULL_T + 1.0))
    tip = (lerp(chest[0] + 240, chest[0] + 18, reach) + 160 * back, lerp(chest[1] - 60, chest[1], reach) - 140 * back)
    hand = (pg.x - 60, pg.y - 330)
    jg = solve(pg, GAS[0].dims)
    pg.hand_r_target = ((hand[0] - pg.x) / pg.s, (hand[1] - pg.y) / pg.s)
    pg.hand_l_target = ((hand[0] + 40 - pg.x) / pg.s, (hand[1] + 30 - pg.y) / pg.s)
    pg.hand_r = pg.hand_l = "grip"
    open_k = 0.5 if T < PULL_T - 0.25 else 0.08
    GAS[0].draw(fr, pg, pole=False)
    tongs(fr, hand, tip, open_k=open_k, s=1.0, spark=1.0 if pulled else 0.0, t=T)
    if pulled:
        # шлейф искорок от груди к щипцам
        for k in range(10):
            u = (k / 10 + T * 1.5) % 1
            x = lerp(chest[0], tip[0], u) + 10 * math.sin(k * 3 + T * 6)
            y = lerp(chest[1], tip[1], u) + 10 * math.cos(k * 2 + T * 5)
            circle(fr.ectx, x, y, 2.5)
            fr.ectx.set_source_rgba(1, 0.8, 0.45, 0.7 * (1 - back * 0.6))
            fr.ectx.fill()
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.7)
    return dict(bloom=1.0, grade=memory_grade, fade=0.9 + 0.06 * math.sin(T * 31) * math.sin(T * 7))


def s08b(fr, t, T):
    cam = Cam(500, 1420 + 20 * t, 1.12 - 0.04 * t)
    close = ease_io(remap(T, 39.2, 41.6))
    gate(fr, cam, T, open_k=lerp(0.6, 0.0, close))
    cam.apply(fr)
    # Гасители уходят в ворота, несут фонарь-клетку с искрой
    for k in range(2):
        u = clamp(t / 3.0)
        x = lerp(600 + k * 150, 540 + k * 60, u)
        y = lerp(1820, 1700, u)
        s = lerp(0.85, 0.65, u)
        p = Pose(x=x, y=y, s=s, turn=0.0, t=T, back=True, seed=7 + k)
        walk(p, 260 * t, stride=90, lift=14)
        GAS[k + 1].draw(fr, p, pole=k == 1)
        if k == 0:
            j = solve(p, GAS[1].dims)
            lx, ly = p.x + j.wr_n[0] * p.s, p.y + (j.wr_n[1] + 70) * p.s
            fl = 0.85 + 0.15 * math.sin(T * 21)
            c = fr.ctx
            c.new_path()
            c.rectangle(lx - 20 * s, ly - 26 * s, 40 * s, 52 * s)
            src(c, alpha(hexc("c9a04e"), 0.9))
            c.set_line_width(5 * s)
            c.stroke()
            glow(fr.ectx, lx, ly, 70 * s, (1, 0.75, 0.38), a=0.8 * fl * (1 - close * 0.7))
            circle(fr.ectx, lx, ly, 8 * s)
            fr.ectx.set_source_rgba(1, 0.95, 0.75, 0.9 * (1 - close * 0.7))
            fr.ectx.fill()
    # человек остаётся на коленях в снегу, глаза становятся белыми
    f = Face(open_l=1.0, open_r=1.0, mouth_open=0.12, pupil=smooth(remap(T, 40.4, 41.2)), gaze_x=0.0)
    pm = Pose(x=330, y=1930, s=0.95, turn=0.35, head_turn=0.25, head_look=-0.25, t=T, seed=31, dead=True, face=f)
    pm.bob = 150
    pm.foot_l = (-40, 0)
    pm.foot_r = (110, 0)
    pm.lean = 0.2
    pm.arm_l = (0.1, 0.2)
    pm.arm_r = (0.1, 0.2)
    MAN_DEAD.draw(fr, pm)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    dark = smooth(remap(T, 41.2, 42.4))
    return dict(bloom=0.95, grade=memory_grade, fade=(1 - 0.55 * dark) * (0.92 + 0.05 * math.sin(T * 29)))


# =========================================================================== #
# 9. «Без искры не умирают… До сегодняшнего дня»
# =========================================================================== #
def s09(fr, t, T):
    night_backdrop(fr, top=hexc("070810"), bot=hexc("161826"))
    bokeh(fr, T, n=10, seed=84, k=0.5, cold=True)
    warm = smooth(remap(T, 47.6, 48.6))
    f = mom_face(T, "08", pupil=0.8 + 0.2 * warm, gaze_x=0.45, gaze_y=0.25, smile=0.1 + 0.3 * warm, worry=0.6 - 0.2 * warm)
    pm = Pose(x=330, y=2380, s=2.4, turn=0.45, head_turn=0.45, head_look=-0.15, head_tilt=-0.08, t=T, seed=406,
              dead=True, face=f, wind=wind(T) * 0.5)
    idle(pm, T, 406, 0.5)
    fy = Face(open_l=1.1, open_r=1.1, worry=0.75 - 0.3 * warm, brow_l=0.6, brow_r=0.6, pupil=0.85, gaze_x=-0.5,
              gaze_y=-0.35, mouth_open=0.08, smile=0.25 * warm, tear=0.8, tremble=0.4 * (1 - warm))
    face_blink(fy, T, 23, 0.5)
    py = Pose(x=800, y=2470, s=2.4, turn=-0.45, head_turn=-0.5, head_look=0.25, t=T, fake=True, light=1.0,
              light_col=FAKE, light_flicker=1.0, face=fy, seed=94, wind=wind(T))
    idle(py, T, 94)
    cam = Cam(540, 960, 1.0 + 0.02 * t)
    cam.apply(fr)
    MOM.draw(fr, pm)
    YAS.draw(fr, py)
    ident(fr)
    fr.add_light(700, 1800, 900, FAKE, k=0.35 + 0.2 * warm)
    glow(fr.ectx, 300, 900, 500, AMBER, a=0.05 + 0.08 * warm)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(0, 1, 2), density=0.6)
    return dict(bloom=1.0)


# =========================================================================== #
# 10. Мама ведёт Ясю через равнину, Погасшие следом
# =========================================================================== #
def s10(fr, t, T):
    v = 90
    cam_x = v * t * 2.2
    plain_ground(fr, T, sun_x=860, sun_y=300, sun_r=120, cam_x=cam_x)
    far_eyes(fr, T, n=60, seed=61, y0=HZ + 4, y1=HZ + 60)
    fx.fog_band(fr.ctx, T, HZ - 30, HZ + 220, speed=10, col=(0.42, 0.46, 0.62), alpha_k=0.45)
    for k in range(6):
        y = 1400 - 60 * (k % 2) - 30 * k
        s = ground_scale(y)
        x = 300 - k * 140 + 10 * math.sin(T + k)
        p = Pose(x=x, y=y, s=s, turn=0.7, head_turn=0.55, t=T, seed=320 + k, dead=True, speed=v,
                 face=Face(mouth_open=0.1, pupil=1.0))
        walk(p, v * t * 2.2 + k * 50, stride=95, lift=12, bob_amp=3, arm_amp=0.12)
        p.lean = 0.12
        CROWD[(k + 5) % len(CROWD)].draw(fr, p)
    ident(fr)
    fm = mom_face(T, None, gaze_x=0.6, gaze_y=0.3, smile=0.15)
    pm = Pose(x=560, y=1520, s=ground_scale(1520), turn=0.75, head_turn=0.5, t=T, seed=407, dead=True, face=fm,
              speed=v * 2, wind=wind(T))
    walk(pm, v * t * 2.2 + 30, stride=118, lift=16)
    MOM.draw(fr, pm)
    f = Face(open_l=1.05, open_r=1.05, worry=0.4, brow_l=0.3, brow_r=0.3, pupil=0.9, smile=0.1)
    sx, sy = saccade(T, 12, 0.4)
    f.gaze_x = -0.4 + sx * 0.5
    face_blink(f, T, 24)
    py = Pose(x=740, y=1600, s=ground_scale(1600), turn=0.75, head_turn=-0.2 + 0.3 * math.sin(T * 0.7), head_look=0.2,
              t=T, fake=True, light=1.0, light_col=FAKE, light_flicker=1.0, face=f, seed=95, wind=wind(T), speed=v * 2)
    walk(py, v * t * 2.2, stride=112)
    YAS.draw(fr, py)
    fx.snow(fr.ctx, T, cam_x=cam_x, wind=wind(T), density=0.8)
    return dict(bloom=0.95)


# =========================================================================== #
# 11. Руины: «Здесь был город. Задолго до Лампады»
# =========================================================================== #
def walkers_world(fr, T, t, x0, y, s, v=60):
    fm = mom_face(T, None, gaze_x=0.4, gaze_y=-0.3)
    pm = Pose(x=x0 + v * t, y=y, s=s, turn=0.75, head_turn=0.4, head_look=0.3, t=T, seed=408, dead=True, face=fm,
              wind=wind(T))
    walk(pm, v * t / s, stride=118, lift=16)
    MOM.draw(fr, pm)
    py = Pose(x=x0 + 90 * s + v * t, y=y + 14, s=s, turn=0.75, head_turn=0.2, head_look=0.35, t=T, fake=True, light=1.0,
              light_col=FAKE, light_flicker=1.0, face=face_blink(Face(gaze_y=-0.5, pupil=1.0), T, 25), seed=96,
              wind=wind(T))
    walk(py, v * t / s, stride=112)
    YAS.draw(fr, py)
    return py


def s11(fr, t, T):
    u = ease_io(t / 3.6)
    cam = Cam(lerp(500, 560, u), lerp(800, 860, u), lerp(0.74, 0.82, u))
    ruins(fr, cam, T, sun_glow=0.0)
    cam.apply(fr)
    walkers_world(fr, T, t, -150, HZR + 300, 0.55)
    ident(fr)
    fx.fog_band(fr.ctx, T, 1300, 1920, speed=16, col=(0.45, 0.5, 0.66), alpha_k=0.3)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.85)
    return dict(bloom=0.95)


# =========================================================================== #
# 12. Рельеф солнца, разбитого на тысячи осколков
# =========================================================================== #
def s12(fr, t, T):
    u = ease_io(t / 3.8)
    cam = Cam(540, lerp(600, 640, u), lerp(1.75, 1.95, u))
    gx = lerp(330, 760, u)
    gy = 600 + 40 * math.sin(T * 0.7)
    ruins(fr, cam, T, glint=(gx, gy, 260, 1.0), sun_glow=0.3 * smooth(remap(T, 61.0, 62.4)))
    cam.apply(fr)
    fl = 0.82 + 0.18 * math.sin(T * 17) * math.sin(T * 5.3)
    fr.add_light(gx, gy + 140, 420, FAKE, k=0.65 * fl)
    ident(fr)
    py = Pose(x=230 + 80 * u, y=2380, s=2.3, turn=0.0, t=T, back=True, fake=True, light=1.0, light_col=FAKE,
              light_flicker=1.0, seed=97, wind=wind(T))
    idle(py, T, 97)
    py.head_tilt = 0.05
    YAS.draw(fr, py)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(1, 2), density=0.6)
    return dict(bloom=0.95)


# =========================================================================== #
# 13. Надпись: мамины пальцы ведут по буквам, буквы наливаются золотом
# =========================================================================== #
LINE_REVEAL = ((63.0, 64.7), (65.0, 66.5), (66.7, 68.1))


def s13(fr, t, T):
    cam = Cam(540, 905, 1.17 + 0.03 * t)
    rv = [ease_io(remap(T, a, b)) for a, b in LINE_REVEAL]
    ruins(fr, cam, T, reveal=rv, sun=False)
    cam.apply(fr)
    # активная строка и кончик пальца
    k = 0
    for i, (a, b) in enumerate(LINE_REVEAL):
        if T >= a - 0.2:
            k = i
    c = fr.ctx
    c.select_font_face("Liberation Serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    w = text_path(c, INSCRIPTION[k], 540, INS_Y[k], INS_SIZE, font="Liberation Serif", spacing=6.0)
    c.new_path()
    fxp = 540 - w / 2 + w * rv[k]
    fyp = INS_Y[k] - 8
    with saved(c):
        sleeve(c, fxp + 46, fyp + 52, fxp + 150, fyp + 420, 52)
        hand_skin(c, fxp + 40, fyp + 40, 2.6, 24, hexc("b8c2cc"), kind="pinch", seed=996, thumb_side=-1)
    fl = 0.82 + 0.18 * math.sin(T * 17) * math.sin(T * 5.3)
    fr.add_light(330, 1050, 420, FAKE, k=0.55 * fl)
    glow(fr.ectx, fxp, fyp, 70, (1.0, 0.72, 0.35), a=0.35)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(1, 2), density=0.5)
    return dict(bloom=1.0)


# =========================================================================== #
# 14. Панно: древние люди поднимают осколки к небу, Тьма ползёт
# =========================================================================== #
def s14(fr, t, T):
    night_backdrop(fr, top=hexc("0a0a12"), bot=hexc("181a26"))
    u = ease_io(t / 3.6)
    cam = Cam(540, lerp(1150, 850, u), 1.0 + 0.04 * t)
    cam.apply(fr)
    gx = lerp(200, 900, u)
    mural(fr, T, 40, 260, 1000, 1400, glint_x=None, dark_k=1.0 + 0.15 * u)
    fl = 0.82 + 0.18 * math.sin(T * 17) * math.sin(T * 5.3)
    fr.add_light(gx, 1300, 650, FAKE, k=0.6 * fl)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(1, 2), density=0.5)
    return dict(bloom=0.95)


# =========================================================================== #
# 15. Небо: мёртвое солнце — и швы осколков на нём загораются
# =========================================================================== #
def s15(fr, t, T):
    c, e = fr.ctx, fr.ectx
    u = ease_io(t / 4.2)
    cam = Cam(540, lerp(1100, 960, u), 1.0)
    cam.apply(fr)
    sky(fr, -400, 2300, top=hexc("04050b"), mid=hexc("121226"), hor=hexc("2e2236"), stars=1.0, t=T, x0=-200, x1=1300,
        seed=61)
    SX, SY, SR = 540, 700, 300
    dead_sun(fr, SX, SY, SR, T, halo_k=1.2, crack_k=1.0)
    k = smooth(remap(T, 73.2, 75.4))
    if k > 0:
        for sh in SHARDS:
            if sh[4]:
                continue
            ph = 0.6 + 0.4 * math.sin(T * 3 + sh[5])
            shard_path(e, SX, SY, SR * 0.96, sh, gap=2.0)
            e.set_source_rgba(1.0, 0.68, 0.3, 0.5 * k * ph)
            e.set_line_width(3.2)
            e.stroke()
        glow(e, SX, SY, SR * 1.6, (1.0, 0.55, 0.25), a=0.12 * k)
    # горизонт и Яся снизу
    c.new_path()
    c.rectangle(-200, 1640, 1500, 800)
    c.set_source(linear(0, 1640, 0, 2200, [(0, hexc("2a2e44")), (1, hexc("4e5674"))]))
    c.fill()
    far_eyes(fr, T, n=80, seed=71, y0=1648, y1=1720)
    py = Pose(x=560, y=2010, s=0.9, turn=0.0, t=T, back=True, fake=True, light=1.0, light_col=FAKE, light_flicker=1.0,
              seed=98, wind=wind(T))
    idle(py, T, 98)
    py.head_tilt = 0.0
    YAS.draw(fr, py)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=1.0)


# =========================================================================== #
# 16. Мама указывает на горизонт: «…горит там»
# =========================================================================== #
def s16(fr, t, T):
    c = fr.ctx
    hz = 1180
    sky(fr, -100, hz + 20, top=hexc("05060d"), mid=hexc("151428"), hor=hexc("3a2436"), stars=1.0, t=T, x0=-100, x1=1200,
        seed=71)
    dead_sun(fr, 820, 330, 110, T, halo_k=0.9)
    horizon_wall(fr, hz, T, tower_x=300, scale=1.7)
    c.new_path()
    c.rectangle(-50, hz, W + 100, H - hz + 50)
    c.set_source(linear(0, hz, 0, H, [(0, hexc("262a40")), (0.5, hexc("3e4560")), (1, hexc("6a7290"))]))
    c.fill()
    far_eyes(fr, T, n=40, seed=81, y0=hz + 6, y1=hz + 50)
    fx.fog_band(c, T, hz - 50, hz + 140, speed=8, col=(0.42, 0.46, 0.62), alpha_k=0.4)
    point = ease_io(remap(T, 76.8, 77.8))
    f = mom_face(T, "13", gaze_x=-0.6, gaze_y=-0.1)
    pm = Pose(x=640, y=1880, s=1.15, turn=-0.8, head_turn=-0.75, head_look=0.15, t=T, seed=409, dead=True, face=f,
              wind=wind(T))
    idle(pm, T, 409, 0.5)
    pm.arm_r = (lerp(0.1, 1.9, point), lerp(0.2, 0.05, point))
    pm.hand_r = "open"
    fy = Face(open_l=1.1, open_r=1.1, worry=0.55, brow_l=0.45, brow_r=0.45, pupil=0.85, gaze_x=-0.6, gaze_y=-0.15)
    face_blink(fy, T, 26)
    py = Pose(x=880, y=1900, s=1.1, turn=-0.75, head_turn=-0.7, head_look=0.1, t=T, fake=True, light=1.0,
              light_col=FAKE, light_flicker=1.0, face=fy, seed=99, wind=wind(T))
    idle(py, T, 99)
    YAS.draw(fr, py)
    MOM.draw(fr, pm)
    fx.snow(c, T, wind=wind(T), density=0.8)
    return dict(bloom=1.0)


# =========================================================================== #
# 17. Сердце Лампады: стеклянная клетка, в ней тысячи вынутых искр
# =========================================================================== #
def s17(fr, t, T):
    c = fr.ctx
    u = ease_io(t / 5.4)
    sky(fr, -100, 2100, top=hexc("06050a"), mid=hexc("1a1222"), hor=hexc("3a2028"), stars=0.6, t=T, x0=-100, x1=1200,
        seed=91)
    dead_sun(fr, 540, 170, 90, T, halo_k=0.8)
    s = lerp(1.25, 1.6, u)
    beam = smooth(remap(T, 82.2, 84.4))
    heart_cage(fr, 540, lerp(1060, 1000, u), s, T, beam=beam)
    fx.embers(c, fr.ectx, T, 540, 1250, n=40, spread=700, rise=900, seed=41, col=(1, 0.65, 0.3), k=0.9, life=4)
    fx.snow(c, T, wind=wind(T), density=0.7)
    return dict(bloom=1.05)


# =========================================================================== #
# 18. Яся: решимость
# =========================================================================== #
def s18(fr, t, T):
    night_backdrop(fr, top=hexc("08090f"), bot=hexc("1a1c2a"))
    bokeh(fr, T, n=10, seed=85, k=0.6)
    set_ = smooth(remap(t, 0.6, 1.6))
    f = Face(open_l=1.05, open_r=1.05, worry=0.5 - 0.35 * set_, angry=0.35 * set_, brow_l=0.4 - 0.5 * set_,
             brow_r=0.4 - 0.5 * set_, pupil=0.8, mouth_open=0.0, smile=-0.1, gaze_x=-0.35, gaze_y=-0.05, tear=0.4)
    face_blink(f, T, 27, 0.5)
    p = Pose(x=540, y=2950, s=4.5, turn=-0.3, head_turn=-0.35, head_look=0.05, t=T, fake=True, light=0.9,
             light_col=FAKE, light_flicker=1.0, face=f, seed=100, wind=wind(T) * 0.8)
    idle(p, T, 100, 1.0)
    cam = Cam(540, 960, 1.0 + 0.05 * t)
    cam.apply(fr)
    YAS.draw(fr, p)
    ident(fr)
    fr.add_light(-200, 700, 1300, (1.0, 0.6, 0.3), k=0.35)
    fr.add_light(1200, 500, 1200, (0.45, 0.55, 0.85), k=0.3)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(0, 1, 2), density=0.6)
    return dict(bloom=0.95)


# =========================================================================== #
# 19. Титр
# =========================================================================== #
def s19(fr, t, T):
    c = fr.ctx
    c.set_source_rgb(0.02, 0.015, 0.02)
    c.paint()
    e = fr.ectx
    a0 = smooth(remap(t, 0.2, 1.6))
    if a0 > 0:
        dead_sun(fr, W / 2, H * 0.34, 120, T, halo_k=a0)
        c.save()
        c.set_source_rgba(0.02, 0.015, 0.02, 1 - a0)
        c.paint()
        c.restore()
    fx.embers(c, e, T, W / 2, H * 0.75, n=40, spread=900, rise=900, seed=40, col=(1, 0.6, 0.3), k=0.8, life=5)
    a1 = smooth(remap(t, 0.6, 1.8))
    title_word(fr, "ПОСЛЕДНИЙ", W / 2, H * 0.52, 124, a1, spacing=16, col=(1.0, 0.84, 0.55), glow_k=1.6)
    title_word(fr, "СВЕТ", W / 2, H * 0.52 + 160, 190, a1, spacing=36, col=(1.0, 0.8, 0.5), glow_k=1.8)
    a2 = smooth(remap(t, 2.0, 2.8))
    title_word(fr, "ЧАСТЬ 3  ·  МАМА", W / 2, H * 0.52 + 270, 46, a2, col=(0.95, 0.9, 0.85), spacing=5, glow_k=0.5)
    a3 = smooth(remap(t, 3.4, 4.2))
    title_word(fr, "продолжение следует…", W / 2, H * 0.88, 46, a3, col=(0.85, 0.8, 0.75), spacing=3, glow_k=0.4)
    fade = 1 - smooth(remap(t, 5.5, 6.1))
    return dict(bloom=1.0, fade=fade, vignette=True)


SHOTS = [
    Shot("01_mom", 0.0, 4.6, s01, ambient=(0.24, 0.26, 0.4), fade_in=0.4),
    Shot("02_touch", 4.6, 8.6, s02, ambient=(0.36, 0.38, 0.55)),
    Shot("03_eyes", 8.6, 12.2, s03, ambient=(0.24, 0.26, 0.4)),
    Shot("04_remember", 12.2, 19.0, s04, ambient=(0.34, 0.36, 0.52)),
    Shot("05_circle", 19.0, 24.0, s05, ambient=(0.36, 0.38, 0.55)),
    Shot("06_scar", 24.0, 30.2, s06, ambient=(0.3, 0.32, 0.46)),
    Shot("07_row", 30.2, 33.4, s07, ambient=(0.28, 0.3, 0.44)),
    Shot("08a_tongs", 33.4, 37.8, s08a, ambient=(0.3, 0.32, 0.48), fade_in=0.3),
    Shot("08b_gate", 37.8, 42.4, s08b, ambient=(0.4, 0.42, 0.58), fade_out=0.3),
    Shot("09_warm", 42.4, 49.6, s09, ambient=(0.24, 0.26, 0.4), fade_in=0.3),
    Shot("10_walk", 49.6, 55.2, s10, ambient=(0.36, 0.38, 0.55)),
    Shot("11_ruins", 55.2, 58.8, s11, ambient=(0.36, 0.38, 0.55)),
    Shot("12_sun", 58.8, 62.6, s12, ambient=(0.26, 0.28, 0.42)),
    Shot("13_words", 62.6, 68.6, s13, ambient=(0.24, 0.26, 0.4)),
    Shot("14_mural", 68.6, 72.2, s14, ambient=(0.34, 0.35, 0.5)),
    Shot("15_sky", 72.2, 76.4, s15, ambient=(0.34, 0.36, 0.52)),
    Shot("16_point", 76.4, 80.2, s16, ambient=(0.36, 0.38, 0.55)),
    Shot("17_heart", 80.2, 85.6, s17, ambient=(0.4, 0.34, 0.36)),
    Shot("18_yasya", 85.6, 88.4, s18, ambient=(0.2, 0.22, 0.36), fade_out=0.3),
    Shot("19_title", 88.4, 94.5, s19, ambient=(0.3, 0.3, 0.4)),
]


def shot_at(T):
    fr_t[0] = T
    for s in SHOTS:
        if s.t0 <= T < s.t1:
            return s
    return SHOTS[-1]
