"""
«ПОСЛЕДНИЙ СВЕТ». Часть 2 — «Те, кто за Стеной». Раскадровка (22 плана, 90 с).
Продолжение части 1: тот же мир, персонажи, движок и голоса.
"""
from __future__ import annotations

import math

import cairo

import fx
from bg import Cam, Street, dead_sun, ident, sky
from bg2 import Workshop, gate
from bg3 import (DOOR, HZ, TUNNEL_END, door_frame, door_outside, floorboards, ground_scale, plain_ground, tunnel,
                 wall_outside, workshop_door_bg)
from core import (H, INK, TAU, W, alpha, circle, clamp, ease_in, ease_io, ease_out, ellipse, fbm1, glow, hexc, lerp,
                  linear, noise1, poly, pulse, radial, remap, rnd, saved, shade, smooth, src, tube, ink, win)
from ep01 import (EXT, FAKE, FATHER, GAS, GOLD, SHOP, STREET2, YAS, Shot, bokeh, face_blink, night_backdrop, title_word,
                  wind)
from parts import hand_skin
from people import Mother, extinguished, townsfolk
from rig import Face, Pose, blink, idle, run, saccade, solve, walk
from timeline02 import DURATION, LINES, speak

NAME = "lastlight_ep02"
SUBS = "subs02"

MOM = Mother()
STREET3 = Street(seed=12, lit=0.42)
CROWD = [extinguished(i + 10) for i in range(10)]
TOWNSMAN = townsfolk(1)


# --------------------------------------------------------------------------- #
# Общие детали
# --------------------------------------------------------------------------- #
def snuffer(fr, x, y, s, ang, leak=0.0, leak_col=GOLD, t=0.0, flicker=0.0):
    """Гасильный колпак: шарнир в (x, y); ang=0 — раструбом вниз. leak — свет, пробивающийся из-под края."""
    c, e = fr.ctx, fr.ectx
    with saved(c), saved(e):
        for cc in (c, e):
            cc.translate(x, y)
            cc.rotate(ang)
            cc.scale(s, s)
        c.new_path()
        c.rectangle(-6, 0, 12, 22)
        src(c, hexc("6a4a20"))
        c.fill()
        c.new_path()
        c.move_to(0, 18)
        c.curve_to(-22, 26, -30, 70, -38, 92)
        c.curve_to(-14, 100, 14, 100, 38, 92)
        c.curve_to(30, 70, 22, 26, 0, 18)
        c.close_path()
        c.set_source(linear(-38, 0, 38, 0, [(0, hexc("5a4220")), (0.35, hexc("e8b864")), (1, hexc("4a3418"))]))
        ink(c, None, lw=0, wob=0.4, seed=92, keep=True)
        c.fill_preserve()
        from core import stroke
        stroke(c, lw=0.9, wob=0, seed=92)
        src(c, alpha(hexc("2a1a10"), 0.6))
        c.set_line_width(1.5)
        for q in range(3):
            c.move_to(-28 + q * 4, 48 + q * 14)
            c.curve_to(-10, 52 + q * 14, 10, 52 + q * 14, 28 - q * 4, 48 + q * 14)
        c.stroke()
        if leak > 0:
            k = leak * (1 - flicker * (0.55 + 0.45 * math.sin(t * 17) * math.sin(t * 6.1)))
            # тонкое кольцо света из-под края раструба
            e.new_path()
            ellipse(e, 0, 94, 44, 8)
            e.set_source_rgba(leak_col[0], leak_col[1], leak_col[2], 0.9 * k)
            e.set_line_width(4)
            e.stroke()
            glow(e, 0, 96, 120, leak_col, a=0.55 * k, falloff=1.8)
            # лучи по поверхности
            for q in range(5):
                a = math.pi / 2 + (q - 2) * 0.5
                g = cairo.LinearGradient(0, 94, math.cos(a) * 190, 94 + math.sin(a) * 30)
                g.add_color_stop_rgba(0, leak_col[0], leak_col[1], leak_col[2], 0.4 * k)
                g.add_color_stop_rgba(1, leak_col[0], leak_col[1], leak_col[2], 0)
                e.set_source(g)
                e.move_to(-30 + q * 15, 94)
                e.line_to(math.cos(a) * 190 + (q - 2) * 50, 98 + math.sin(a) * 20)
                e.line_to(math.cos(a) * 190 + (q - 2) * 50 + 30, 98 + math.sin(a) * 20)
                e.close_path()
                e.fill()
            # раскалённые швы колпака
            e.set_line_width(1.6)
            for q in range(3):
                e.move_to(-28 + q * 4, 48 + q * 14)
                e.curve_to(-10, 52 + q * 14, 10, 52 + q * 14, 28 - q * 4, 48 + q * 14)
            e.set_source_rgba(leak_col[0], leak_col[1] * 0.8, leak_col[2] * 0.6, 0.45 * k)
            e.stroke()
    if leak > 0:
        fr.lctx.save()
        mx = x - math.sin(ang) * 94 * s
        my = y + math.cos(ang) * 94 * s
        glow(fr.lctx, mx, my, 700 * s, leak_col, a=0.4 * leak, falloff=1.6)
        fr.lctx.restore()


def pole(fr, x0, y0, x1, y1, w=1.0):
    c = fr.ctx
    c.new_path()
    c.move_to(x0, y0)
    c.line_to(x1, y1)
    c.set_line_width(14 * w)
    src(c, INK)
    c.stroke_preserve()
    c.set_line_width(9 * w)
    src(c, hexc("5a4030"))
    c.stroke()


def chest_of(person, p):
    j = solve(p, person.dims)
    cx, cy = person.chest_center(j, p)
    return p.x + cx * p.s, p.y + cy * p.s


def gas_holding_pole(fr, g, pg, tip, back_len=520, cap_ang=None, leak=0.0, leak_col=GOLD, flicker=0.0, cap_s=1.0):
    """Гаситель держит шест обеими руками, колпак на конце (шарнир в tip)."""
    from rig import solve as _solve
    j = _solve(pg, g.dims)
    sx = pg.x + (j.sh_n[0] + j.sh_f[0]) / 2 * pg.s
    sy = pg.y + (j.sh_n[1] + 60) * pg.s
    dx, dy = tip[0] - sx, tip[1] - sy
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    h1 = (sx + ux * 60 * pg.s, sy + uy * 60 * pg.s + 40 * pg.s)
    h2 = (sx - ux * 90 * pg.s, sy - uy * 90 * pg.s + 60 * pg.s)
    pg.hand_r_target = ((h1[0] - pg.x) / pg.s, (h1[1] - pg.y) / pg.s)
    pg.hand_l_target = ((h2[0] - pg.x) / pg.s, (h2[1] - pg.y) / pg.s)
    pg.hand_r = pg.hand_l = "grip"
    base = (sx - ux * back_len * pg.s * 0.6, sy - uy * back_len * pg.s * 0.6 + 50 * pg.s)
    pole(fr, base[0], base[1], tip[0], tip[1], w=pg.s)
    g.draw(fr, pg, pole=False)
    ang = cap_ang if cap_ang is not None else math.atan2(uy, ux) - math.pi / 2
    snuffer(fr, tip[0], tip[1], cap_s * pg.s * 1.1, ang, leak=leak, leak_col=leak_col, t=pg.t, flicker=flicker)


# =========================================================================== #
# 1. Колокол спас: колпак взлетает с окошка
# =========================================================================== #
def s01(fr, t, T):
    night_backdrop(fr)
    bokeh(fr, T, n=12, seed=31, k=0.8)
    lift = ease_io(remap(t, 0.4, 1.6))
    flare = pulse(t, 0.55, 0.06, 0.5)
    f = Face(open_l=1.2 - 0.1 * lift, open_r=1.2 - 0.1 * lift, pupil=0.55 + 0.25 * lift, worry=1.0 - 0.3 * lift,
             brow_l=0.9, brow_r=0.9, mouth_open=0.16 + 0.1 * flare, tremble=1.0 - 0.6 * lift,
             gaze_y=lerp(0.6, -0.8, lift), gaze_x=0.1)
    face_blink(f, T, 2, 0.3)
    p = Pose(x=540, y=2700, s=4.8, turn=0.1, head_turn=0.0, head_look=lerp(-0.35, 0.4, lift), t=T, fake=True,
             light=lerp(0.35, 1.0, lift) + 0.5 * flare, light_col=FAKE, light_flicker=1.0, seed=1, face=f)
    idle(p, T, 1, 1.5)
    p.breathe = (t / 0.7) % 1.0
    cam = Cam(540, 1050, 1.25 - 0.08 * lift, shake=0.9 * pulse(t, 0.15, 0.02, 0.4), t=T)
    cam.apply(fr)
    YAS.draw(fr, p)
    wx, wy = chest_of(YAS, p)
    bx = wx + 30 + lift * 380
    by = wy + 60 - lift * 1500
    pole(fr, bx + 40 + 300 * lift, by - 1400, bx, by - 120, w=3.2)
    snuffer(fr, bx, by - 360, 3.6, -0.5 * lift, leak=0.0)
    glow(fr.ectx, wx, wy, 260, FAKE, a=0.5 * flare)
    return dict(bloom=1.0)


# =========================================================================== #
# 2. Гаситель оборачивается к Стене — Яся ускользает
# =========================================================================== #
def s02(fr, t, T):
    x_g, x_y = 1700, 1300
    cam = Cam(1450, -560, 0.92 + 0.02 * t)
    STREET2.draw_sky(fr, cam, T, sun_xy=(0.8, 0.08))
    STREET2.draw_far(fr, cam, T)
    STREET2.draw_main(fr, cam, T)
    STREET2.draw_ground(fr, cam, T)
    cam.apply(fr)
    turn_away = smooth(remap(t, 0.0, 0.8))
    pg = Pose(x=x_g, y=40, s=1.02, turn=lerp(-0.7, 0.6, turn_away), head_turn=lerp(-0.6, 0.9, turn_away), t=T, seed=0)
    idle(pg, T, 0)
    pg.head_look = 0.4 * turn_away
    pg.arm_r = (lerp(1.2, 0.3, turn_away), -0.3)
    GAS[0].draw(fr, pg, pole_target=(x_g + lerp(-400, 60, turn_away), lerp(-760, -1580, turn_away)))
    # Яся пятится, потом разворачивается
    back = ease_in(remap(t, 0.5, 1.9), 2)
    turn = lerp(0.75, -0.8, smooth(remap(t, 1.0, 1.5)))
    f = Face(open_l=1.15, open_r=1.15, worry=1.0, brow_l=0.8, brow_r=0.8, pupil=0.6, mouth_open=0.12, tremble=0.6,
             gaze_x=0.6 if t < 1.2 else -0.5)
    face_blink(f, T, 4)
    py = Pose(x=x_y - 260 * back, y=120, s=1.0, turn=turn, head_turn=turn, t=T, fake=True, light=1.0, light_col=FAKE,
              light_flicker=1.0, face=f, seed=60, wind=wind(T), speed=200 * back)
    if t > 1.2:
        walk(py, 260 * back, stride=120, dirn=-1)
    else:
        idle(py, T, 60)
    YAS.draw(fr, py)
    STREET2.draw_fg(fr, cam, T)
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.95)


# =========================================================================== #
# 3. Бег по улице
# =========================================================================== #
RUN_V = 430


def s03(fr, t, T):
    x = 1000 - RUN_V * t
    cam = Cam(x - 140, -520, 0.8)
    STREET2.draw_sky(fr, cam, T, sun_xy=(0.8, 0.08))
    STREET2.draw_far(fr, cam, T)
    STREET2.draw_main(fr, cam, T)
    STREET2.draw_ground(fr, cam, T)
    cam.apply(fr)
    # прохожие замерли, смотрят на Стену
    for k, (px, sd) in enumerate(((-300, 3), (-980, 5))):
        pp = Pose(x=px, y=80 + 90 * k, s=0.96, turn=0.6, head_turn=0.9, head_look=0.35, t=T, seed=sd, light=0.95,
                  light_col=GOLD)
        idle(pp, T, sd)
        townsfolk(sd).draw(fr, pp)
    f = Face(open_l=1.1, open_r=1.1, worry=0.9, brow_l=0.7, brow_r=0.7, pupil=0.7, mouth_open=0.35, mouth_wide=-0.3,
             gaze_x=-0.4)
    face_blink(f, T, 6)
    p = Pose(x=x, y=150, s=1.0, turn=-0.85, head_turn=-0.7, t=T, fake=True, light=1.0, light_col=FAKE,
             light_flicker=1.0, face=f, seed=61, wind=wind(T), speed=RUN_V)
    ph = run(p, RUN_V * t, dirn=-1)
    YAS.draw(fr, p)
    # снежная пыль из-под ног
    c = fr.ctx
    for i in range(16):
        age = (t * 2.5 + i / 16) % 1.0
        sx = x + 60 + age * 220 + 30 * rnd(i, 3)
        sy = 150 - 30 * age * (1 - age) * 4 - 10 * rnd(i, 4)
        circle(c, sx, sy, 5 + 6 * age)
        c.set_source_rgba(0.85, 0.88, 0.95, 0.6 * (1 - age))
        c.fill()
    STREET2.draw_fg(fr, cam, T)
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T) + 0.6)
    return dict(bloom=0.95)


# =========================================================================== #
# 4. Ворота закрывают, падает засов
# =========================================================================== #
BAR_T = 10.55


def s04(fr, t, T):
    sh = pulse(T, BAR_T, 0.02, 0.4)
    cam = Cam(540, 900 - 20 * t, 0.78 + 0.02 * t, shake=1.2 * sh, t=T)
    open_k = 0.6 * (1 - smooth(remap(t, 0.15, 1.75)))
    gate(fr, cam, T, open_k=open_k)
    cam.apply(fr)
    c = fr.ctx
    # тяжёлый засов падает в скобы
    u = ease_in(remap(T, BAR_T - 0.45, BAR_T), 2)
    by = lerp(-200, 1120, u) + (8 * math.sin((T - BAR_T) * 40) * math.exp(-(T - BAR_T) * 8) if T > BAR_T else 0)
    for xx in (150, 930):
        c.new_path()
        from core import rrect
        rrect(c, xx - 40, 1090, 80, 90, 8)
        ink(c, hexc("3a3a42"), lw=1.0, seed=xx)
    c.new_path()
    from core import rrect
    rrect(c, 60, by, 960, 70, 12)
    ink(c, hexc("4a3220"), lw=1.2, seed=99)
    src(c, alpha(INK, 0.5))
    c.set_line_width(3)
    for k in range(6):
        c.move_to(100 + k * 160, by + 10)
        c.line_to(140 + k * 160, by + 60)
    c.stroke()
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.9, flash=0.05 * sh)


# =========================================================================== #
# 5. Гасители идут по домам, окна гаснут
# =========================================================================== #
def s05(fr, t, T):
    STREET3.lit = 0.42 - 0.3 * smooth(t / 3.6)
    cam = Cam(200 + 90 * t, -560, 0.78)
    STREET3.draw_sky(fr, cam, T, sun_xy=(0.2, 0.08))
    STREET3.draw_far(fr, cam, T)
    STREET3.draw_main(fr, cam, T)
    STREET3.draw_ground(fr, cam, T)
    cam.apply(fr)
    for k in range(3):
        x = 520 + 110 * t - k * 250
        pg = Pose(x=x, y=60 + 50 * (k % 2), s=1.0, turn=0.7, head_turn=0.6, t=T, seed=k, speed=110)
        walk(pg, 110 * t + k * 90, stride=150, dirn=1, bob_amp=4)
        pg.arm_r = (0.3, -0.35)
        GAS[k].draw(fr, pg, pole_target=(x + 60, -1560 + 20 * math.sin(T * 2 + k)))
    STREET3.draw_fg(fr, cam, T)
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.9)


# =========================================================================== #
# 6. Проверка искр: колпак накрывает окошко — настоящая искра горит и под ним
# =========================================================================== #
def s06a(fr, t, T):
    STREET3.lit = 0.12
    cam = Cam(560, -620, 1.02 + 0.03 * t)
    STREET3.draw_sky(fr, cam, T, sun_xy=(0.2, 0.08))
    STREET3.draw_far(fr, cam, T)
    STREET3.draw_main(fr, cam, T)
    STREET3.draw_ground(fr, cam, T)
    cam.apply(fr)
    f = Face(open_l=1.1, open_r=1.1, worry=0.9, brow_l=0.6, brow_r=0.6, pupil=0.7, gaze_x=0.5, gaze_y=0.4)
    face_blink(f, T, 8)
    pt = Pose(x=320, y=10, s=1.05, turn=0.55, head_turn=0.4, head_look=0.15, t=T, seed=1, light=0.95, light_col=GOLD,
              face=f)
    idle(pt, T, 1)
    pt.arm_l = (-0.25, 0.4)
    pt.arm_r = (-0.2, 0.5)
    pt.hand_l = pt.hand_r = "open"
    TOWNSMAN.draw(fr, pt)
    wx, wy = chest_of(TOWNSMAN, pt)
    u = ease_io(remap(t, 0.5, 2.0))
    tip = (lerp(wx + 520, wx + 108, u), lerp(wy - 260, wy, u))
    pg = Pose(x=940, y=60, s=1.02, turn=-0.7, head_turn=-0.6, head_tilt=-0.1, t=T, seed=2)
    idle(pg, T, 2)
    gas_holding_pole(fr, GAS[2], pg, tip, cap_ang=lerp(0.0, math.pi / 2, u), leak=0.9 * smooth(remap(t, 1.9, 2.3)))
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.95)


def chest_macro(fr, T, person, p, cap_k, leak, leak_col, flicker, cam_zoom=1.0):
    cam = Cam(540, 960, cam_zoom)
    cam.apply(fr)
    person.draw(fr, p)
    wx, wy = chest_of(person, p)
    snuffer(fr, wx + 110 * p.s, wy, 1.05 * p.s, math.pi / 2, leak=leak, leak_col=leak_col, t=T, flicker=flicker)
    pole(fr, wx + 220 * p.s, wy, wx + 1400 * p.s, wy - 120 * p.s, w=p.s)


def s06b(fr, t, T):
    night_backdrop(fr, top=hexc("0a0a14"), bot=hexc("181822"))
    bokeh(fr, T, n=10, seed=41, k=0.6)
    pt = Pose(x=420, y=2800, s=3.6, turn=0.5, head_turn=0.4, head_look=0.3, t=T, seed=1, light=0.7, light_col=GOLD)
    idle(pt, T, 1, 0.6)
    wx, wy = chest_of(TOWNSMAN, pt)
    pt.y += 1000 - wy
    chest_macro(fr, T, TOWNSMAN, pt, 1.0, 0.6, GOLD, 0.05, cam_zoom=1.0 + 0.03 * t)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(1, 2), density=0.5)
    return dict(bloom=1.05)


# =========================================================================== #
# 7. Дома: Яся накрывает фальшивое сердце ладонью — огонь задыхается
# =========================================================================== #
def s07(fr, t, T):
    cam = Cam(560, 1180, 1.0 + 0.02 * t, shake=0.08, t=T)
    SHOP.draw(fr, Cam(cam.cx + 200, cam.cy + 300, 1.5), T, fire=0.55)
    c = fr.ctx
    c.save()
    c.identity_matrix()
    c.set_source_rgba(0.05, 0.03, 0.04, 0.55)
    c.paint()
    c.restore()
    cam.apply(fr)
    cover = smooth(remap(t, 0.5, 0.9)) * (1 - smooth(remap(t, 2.4, 2.7)))
    choke = smooth(remap(t, 0.9, 2.2)) * (1 - smooth(remap(t, 2.5, 3.2)))
    f = Face(open_l=1.05 + 0.15 * choke, open_r=1.05 + 0.15 * choke, worry=1.0, brow_l=0.6 + 0.3 * choke,
             brow_r=0.6 + 0.3 * choke, pupil=0.75 - 0.15 * choke, mouth_open=0.05 + 0.25 * choke, mouth_wide=-0.3,
             tremble=0.6, gaze_y=0.75, gaze_x=0.05)
    face_blink(f, T, 6, 1 - choke)
    p = Pose(x=540, y=2620, s=3.0, turn=0.2, head_turn=0.22, head_look=-0.45, t=T, fake=True,
             light=1.0 - 0.75 * choke, light_col=FAKE, light_flicker=1.0, face=f, seed=50)
    idle(p, T, 50, 1.2)
    from rig import solve as _s
    j = _s(p, YAS.dims)
    cx, cy = YAS.chest_center(j, p)
    if cover > 0:
        p.hand_l_target = (lerp(j.wr_n[0], cx - 2, cover), lerp(j.wr_n[1], cy + 12, cover))
        p.hand_l = "mitt"
    YAS.draw(fr, p)
    return dict(bloom=0.95)


# =========================================================================== #
# 8. Стук в дверь. «Открывайте. Проверка»
# =========================================================================== #
KNOCKS = (25.15, 25.5, 25.85)


def s08(fr, t, T):
    shake = sum(pulse(T, k, 0.01, 0.12) for k in KNOCKS)
    open_k = ease_out(remap(T, 27.6, 28.3), 2)
    cam = Cam(540, 1060, 0.92 + 0.02 * t, shake=0.5 * shake, t=T)
    cam.apply(fr)
    workshop_door_bg(fr, T)
    door_outside(fr, T, snow_k=1.0)
    # Гаситель в проёме (виден, когда дверь открыта)
    if open_k > 0:
        pg = Pose(x=560, y=1720, s=1.0, turn=-0.15, head_turn=-0.1, head_tilt=-0.08, t=T, seed=3)
        idle(pg, T, 3)
        pg.arm_r = (0.3, -0.3)
        with saved(fr.ctx):
            fr.ctx.rectangle(DOOR["x0"], DOOR["top"], DOOR["x1"] - DOOR["x0"], DOOR["bot"] - DOOR["top"] + 400)
            fr.ctx.clip()
            GAS[2].draw(fr, pg, pole_target=(640, 380))
    with saved(fr.ctx):
        fr.ctx.translate(3 * shake * math.sin(T * 80), 0)
        door_frame(fr, T, open_k)
    # снег задувает в мастерскую
    c = fr.ctx
    if open_k > 0:
        for i in range(60):
            age = ((T - 27.6) * 0.9 + rnd(i, 3)) % 1.0
            x = lerp(500, 100 - 300 * rnd(i, 4), age)
            y = lerp(800 + 900 * rnd(i, 5), 1500 + 400 * rnd(i, 6), age)
            circle(c, x, y, 3 + 3 * rnd(i, 7))
            c.set_source_rgba(0.9, 0.92, 0.98, 0.8 * (1 - age) * open_k)
            c.fill()
    # тёплый свет печи слева, холод из проёма
    ident(fr)
    fr.add_light(-300, 1200, 1500, (1.0, 0.55, 0.25), k=0.7)
    fr.add_light(540, 1100, 900 + 500 * open_k, (0.45, 0.55, 0.85), k=0.2 + 0.35 * open_k)
    return dict(bloom=0.95)


# =========================================================================== #
# 9. Отец: «Ясь, в подпол… Беги» — и закрывает люк
# =========================================================================== #
def father_talk(T, lid, worry=0.9):
    f = Face(open_l=1.0, open_r=1.0, worry=worry, brow_l=0.5, brow_r=0.5, pupil=0.8)
    m = speak(lid, T)
    f.mouth_open = clamp(m * 0.75)
    f.mouth_wide = -0.2 + 0.4 * math.sin(T * 9)
    face_blink(f, T, 7)
    return f


def s09a(fr, t, T):
    cam = Cam(560, 1130 - 6 * t, 1.0 + 0.015 * t, shake=0.12, t=T)
    SHOP.draw(fr, Cam(cam.cx + 120, cam.cy + 380, 1.6), T, fire=0.6)
    c = fr.ctx
    c.save()
    c.identity_matrix()
    c.set_source_rgba(0.06, 0.04, 0.05, 0.5)
    c.paint()
    c.restore()
    cam.apply(fr)
    f = father_talk(T, "06")
    f.gaze_x = -0.35
    f.gaze_y = 0.35
    pf = Pose(x=640, y=3060, s=2.75, turn=-0.4, head_turn=-0.45, head_look=-0.2, t=T, light=0.5, light_flicker=0.6,
              face=f, seed=42)
    idle(pf, T, 42)
    pf.head_tilt -= 0.08
    pf.lean = 0.12
    FATHER.draw(fr, pf)
    fr.add_light(-200, 1100, 1300, (1.0, 0.55, 0.25), k=0.6)
    fr.add_light(1200, 600, 1000, (0.4, 0.5, 0.8), k=0.3)
    return dict(bloom=0.85)


HATCH = (720, 2000, 300)    # x, y пола, ширина люка


def s09b(fr, t, T):
    cam = Cam(620, 1560, 1.05)
    SHOP.draw(fr, cam, T, fire=0.6)
    cam.apply(fr)
    c = fr.ctx
    hx, fy, hw = HATCH
    # проём люка в полу
    c.new_path()
    c.rectangle(hx - hw / 2, fy - 6, hw, 80)
    src(c, hexc("050404"))
    c.fill()
    # Яся спускается в подпол — видна только над полом
    sink = ease_in(remap(t, 0.3, 2.4), 2)
    f = Face(open_l=1.1, open_r=1.1, worry=1.0, brow_l=0.8, brow_r=0.8, pupil=0.65, tremble=0.8, mouth_open=0.1,
             gaze_x=-0.6, gaze_y=-0.4)
    face_blink(f, T, 3)
    py = Pose(x=hx, y=fy + 240 + 560 * sink, s=1.1, turn=-0.3, head_turn=-0.5, head_look=0.3, t=T, fake=True, light=1.0,
              light_col=FAKE, light_flicker=1.0, face=f, seed=62)
    idle(py, T, 62)
    py.arm_l = (2.4, 0.5)
    py.arm_r = (2.2, 0.6)
    with saved(c), saved(fr.ectx):
        for cc in (c, fr.ectx):
            cc.rectangle(hx - hw / 2 - 200, -4000, hw + 400, 4000 + fy)
            cc.clip()
        YAS.draw(fr, py)
    # отец на колене держит крышку люка
    close = ease_io(remap(T, 33.9, 34.6))
    f2 = father_talk(T, "06")
    f2.gaze_x = 0.5
    f2.gaze_y = 0.5
    pf = Pose(x=hx - 330, y=fy, s=1.15, turn=0.6, head_turn=0.55, head_look=-0.4, t=T, light=0.5, light_flicker=0.6,
              face=f2, seed=43)
    pf.bob = 150
    pf.foot_l = (-40, 0)
    pf.foot_r = (120, 0)
    pf.lean = 0.35
    lid_ang = lerp(1.35, 0.0, close)
    lid_end = (hx - hw / 2 + math.cos(-lid_ang) * hw, fy - 10 + math.sin(-lid_ang) * hw)
    pf.hand_r_target = ((lid_end[0] - pf.x) / pf.s, (lid_end[1] - pf.y) / pf.s)
    pf.hand_r = "grip"
    FATHER.draw(fr, pf)
    # крышка люка
    c.new_path()
    x0, y0 = hx - hw / 2, fy - 8
    c.move_to(x0, y0)
    c.line_to(lid_end[0], lid_end[1])
    c.set_line_width(34)
    src(c, INK)
    c.stroke_preserve()
    c.set_line_width(26)
    src(c, hexc("6a4a32"))
    c.stroke()
    circle(c, (x0 + lid_end[0]) / 2, (y0 + lid_end[1]) / 2, 12)
    src(c, hexc("8a8a92"))
    c.fill()
    return dict(bloom=0.9)


# =========================================================================== #
# 10. Отец сам встаёт под колпак
# =========================================================================== #
def s10(fr, t, T):
    cam = Cam(760, 1380 - 10 * t, 0.86 + 0.02 * t)
    SHOP.draw(fr, cam, T, fire=0.7)
    cam.apply(fr)
    f = Face(open_l=0.95, open_r=0.95, worry=0.5, brow_l=0.1, brow_r=0.1, pupil=0.8, smile=-0.1, gaze_x=0.4)
    face_blink(f, T, 7)
    pf = Pose(x=560, y=2000, s=1.18, turn=0.5, head_turn=0.45, head_look=0.15, t=T, light=0.5, light_flicker=0.9,
              face=f, seed=44)
    idle(pf, T, 44)
    pf.arm_l = (-0.2, 0.3)
    pf.arm_r = (-0.1, 0.35)
    FATHER.draw(fr, pf)
    wx, wy = chest_of(FATHER, pf)
    u = ease_io(remap(T, 35.4, 36.4))
    tip = (lerp(wx + 520, wx + 118, u), lerp(wy - 240, wy, u))
    pg = Pose(x=1180, y=2040, s=1.05, turn=-0.7, head_turn=-0.6, head_tilt=-0.12, t=T, seed=5)
    idle(pg, T, 5)
    gas_holding_pole(fr, GAS[2], pg, tip, cap_ang=lerp(0.0, math.pi / 2, u), leak=0.35 * smooth(remap(T, 36.3, 36.7)),
                     leak_col=(1.0, 0.72, 0.4), flicker=0.9)
    return dict(bloom=0.9)


# =========================================================================== #
# 11. «Тускнеет. Забрать»
# =========================================================================== #
def s11a(fr, t, T):
    night_backdrop(fr, top=hexc("120c0c"), bot=hexc("201410"))
    bokeh(fr, T, n=10, seed=51, k=0.7)
    m = speak("08", T)
    pg = Pose(x=600, y=2700, s=2.85, turn=-0.25, head_turn=-0.15, t=T, seed=1)
    idle(pg, T, 1, 0.5)
    pg.head_tilt = -0.1 + 0.04 * math.sin(T * 1.3)
    pg.lean = 0.12
    cam = Cam(540, 960, 1.0 + 0.04 * t)
    cam.apply(fr)
    GAS[2].draw(fr, pg, pole=False)
    j = solve(pg, GAS[2].dims)
    hx, hy = j.head
    R = GAS[2].dims["head_r"]
    gx = pg.x + (hx + math.sin(pg.head_turn) * 0.35 * R) * pg.s
    gy = pg.y + (hy + 0.55 * R) * pg.s
    for i in range(4):
        ph = (T * 1.1 + i * 0.25) % 1.0
        a = (0.15 + 0.6 * m) * (1 - ph)
        r = 30 + ph * 140
        fr.ctx.set_source(radial(gx - ph * 60, gy + 30 - ph * 160, r, [(0, (0.85, 0.88, 0.95, 0.35 * a)), (1, (0.85, 0.88, 0.95, 0))]))
        circle(fr.ctx, gx - ph * 60, gy + 30 - ph * 160, r)
        fr.ctx.fill()
    ident(fr)
    fr.add_light(-200, 1300, 1700, (1.0, 0.55, 0.25), k=0.75)
    fr.add_light(1200, 300, 1000, (0.4, 0.5, 0.8), k=0.25)
    return dict(bloom=0.9)


def s11b(fr, t, T):
    cam = Cam(700, 1420, 0.85, shake=0.4 * pulse(t, 0.25, 0.02, 0.3), t=T)
    SHOP.draw(fr, cam, T, fire=0.7)
    cam.apply(fr)
    grab = ease_out(remap(t, 0.1, 0.45), 2)
    f = Face(open_l=0.95, open_r=0.95, worry=0.6, brow_l=0.2, brow_r=0.2, pupil=0.8, gaze_x=-0.5, gaze_y=0.7)
    face_blink(f, T, 7)
    pf = Pose(x=700, y=2000, s=1.18, turn=-0.15, head_turn=-0.4, head_look=-0.55, t=T, light=0.42, light_flicker=0.9,
              face=f, seed=45)
    idle(pf, T, 45)
    pf.arm_l = (-0.15 * grab, 0.2)
    pf.arm_r = (-0.15 * grab, 0.2)
    j = solve(pf, FATHER.dims)
    for k, (gx, sd, side) in enumerate(((380, 0, 1), (1040, 2, -1))):
        pg = Pose(x=gx + side * 60 * (1 - grab), y=2030, s=1.05, turn=0.6 * side, head_turn=0.5 * side, t=T, seed=sd)
        idle(pg, T, sd)
        sh = j.sh_n if side > 0 else j.sh_f
        tx = pf.x + (sh[0] - side * 10) * pf.s
        ty = pf.y + (sh[1] + 90) * pf.s
        pg.hand_r_target = ((lerp(tx + side * -200, tx, grab) - pg.x) / pg.s, (ty - pg.y) / pg.s)
        pg.hand_r = "grip"
        if k == 0:
            GAS[sd].draw(fr, pg, pole=False)
    FATHER.draw(fr, pf)
    pg = Pose(x=1040 - 60 * (1 - grab), y=2030, s=1.05, turn=-0.6, head_turn=-0.5, t=T, seed=2)
    idle(pg, T, 2)
    sh = j.sh_f
    tx = pf.x + (sh[0] + 10) * pf.s
    ty = pf.y + (sh[1] + 90) * pf.s
    pg.hand_r_target = ((lerp(tx + 200, tx, grab) - pg.x) / pg.s, (ty - pg.y) / pg.s)
    pg.hand_r = "grip"
    GAS[2].draw(fr, pg, pole=False)
    return dict(bloom=0.9)


# =========================================================================== #
# 12. Яся в подполе: полосы света сквозь доски, слёзы
# =========================================================================== #
def s12(fr, t, T):
    night_backdrop(fr, top=hexc("060404"), bot=hexc("0c0806"))
    f = Face(open_l=1.05, open_r=1.05, worry=1.0, brow_l=0.9, brow_r=0.9, pupil=0.7, mouth_open=0.12, mouth_wide=-0.3,
             tremble=1.0, gaze_y=-0.75, gaze_x=0.08, tear=0.3 + 0.7 * smooth(t / 2.2))
    face_blink(f, T, 4, 0.6)
    p = Pose(x=540, y=2900, s=4.2, turn=0.15, head_turn=0.2, head_look=0.6, t=T, fake=True, light=0.7, light_col=FAKE,
             light_flicker=1.0, face=f, seed=70)
    idle(p, T, 70, 1.4)
    p.breathe = (t / 0.9) % 1.0
    cam = Cam(540, 940, 1.0 + 0.03 * t)
    cam.apply(fr)
    YAS.draw(fr, p)
    ident(fr)
    e = fr.ectx
    # полосы света из щелей пола ложатся на лицо
    for k, (y0, w) in enumerate(((620, 26), (900, 44), (1220, 22))):
        y = y0 + 6 * math.sin(T * 0.7 + k)
        g = cairo.LinearGradient(0, y - w, 0, y + w)
        g.add_color_stop_rgba(0, 1, 0.7, 0.35, 0)
        g.add_color_stop_rgba(0.5, 1, 0.7, 0.35, 0.28 + 0.06 * math.sin(T * 3 + k))
        g.add_color_stop_rgba(1, 1, 0.7, 0.35, 0)
        e.set_source(g)
        e.move_to(0, y - w - 40)
        e.line_to(W, y - w + 40)
        e.line_to(W, y + w + 40)
        e.line_to(0, y + w - 40)
        e.close_path()
        e.fill()
        fr.add_light(540, y, 700, (1.0, 0.7, 0.4), k=0.12)
    # пыль в воздухе подпола
    for q in range(30):
        px = (rnd(q, 81) * W + T * 15) % W
        py = (rnd(q, 82) * H + T * 8 * (rnd(q, 83) - 0.5)) % H
        circle(e, px, py, 1.4)
        e.set_source_rgba(1, 0.8, 0.6, 0.25)
        e.fill()
    return dict(bloom=0.95)


# =========================================================================== #
# 13. Сквозь щель: отец подмигивает живым глазом
# =========================================================================== #
WINK = (47.1, 47.62)


def s13(fr, t, T):
    night_backdrop(fr, top=hexc("2a1a12"), bot=hexc("3a2418"))
    wink = 1.0
    if WINK[0] < T < WINK[1]:
        u = (T - WINK[0]) / (WINK[1] - WINK[0])
        wink = abs(u - 0.5) * 2
        wink = wink ** 0.6
    f = Face(open_l=0.95 * wink, open_r=0.95, worry=0.5, brow_l=0.3 - 0.4 * (1 - wink), brow_r=0.4, pupil=0.85,
             smile=0.25 * (1 - wink) + 0.12, gaze_x=0.0, gaze_y=0.55)
    pf = Pose(x=560, y=2520, s=2.9, turn=-0.1, head_turn=-0.12, head_look=-0.75, head_tilt=0.06, t=T, light=0.38,
              light_flicker=0.9, face=f, seed=46)
    idle(pf, T, 46, 0.5)
    cam = Cam(540, 960, 1.0 + 0.015 * t)
    cam.apply(fr)
    FATHER.draw(fr, pf)
    # руки Гасителей в чёрных перчатках на его плечах
    j = solve(pf, FATHER.dims)
    for side, sh in ((-1, j.sh_n), (1, j.sh_f)):
        hx = pf.x + sh[0] * pf.s
        hy = pf.y + (sh[1] + 30) * pf.s
        hand_skin(fr.ctx, hx, hy, side * 2.4, 70, hexc("1e1a1c"), kind="grip", seed=90 + side, thumb_side=-side,
                  glove=hexc("1a1618"))
    ident(fr)
    fr.add_light(-100, 1300, 1400, (1.0, 0.55, 0.25), k=0.6)
    floorboards(fr, [(330, 16), (690, 300), (1450, 22)], T)
    return dict(bloom=0.95)


# =========================================================================== #
# 14. Старый водосток
# =========================================================================== #
def s14(fr, t, T):
    v = 190
    x = 1150 + v * t
    stop = smooth(remap(t, 4.6, 5.2))
    cam = Cam(min(x + 110, TUNNEL_END - 200), -285, 1.72)
    tunnel(fr, cam, T, grate_open=ease_out(remap(t, 4.8, 5.4)))
    cam.apply(fr)
    f = Face(open_l=1.0, open_r=1.0, worry=0.8, brow_l=0.5, brow_r=0.5, pupil=0.8, gaze_x=0.5, tremble=0.3,
             tear=0.4)
    face_blink(f, T, 9)
    p = Pose(x=x - 40 * stop * 0, y=40, s=0.92, turn=0.85, head_turn=0.75, head_look=0.1, t=T, fake=True, light=1.0,
             light_col=FAKE, light_flicker=1.0, face=f, seed=72, speed=v * (1 - stop))
    walk(p, v * t, stride=95, lift=16, bob_amp=4, weight=1 - stop)
    p.bob += 70
    p.lean = 0.42
    if t > 4.5:
        reach = smooth(remap(t, 4.5, 5.0))
        p.arm_r = (lerp(0.2, 1.7, reach), lerp(0.4, 0.1, reach))
        p.hand_r = "open"
    YAS.draw(fr, p)
    # блики её огонька на сосульках
    c, e = fr.ctx, fr.ectx
    for q in range(10):
        ix = math.floor((x - 300) / 46) * 46 + q * 46
        glow(e, ix + 1, -660, 26, FAKE, a=0.35 * clamp(1 - abs(ix - x) / 450))
    return dict(bloom=1.0)


# =========================================================================== #
# 15. Стена снаружи: «Туда, где триста лет не ступал живой»
# =========================================================================== #
def s15(fr, t, T):
    cam = Cam(540, lerp(-900, -760, t / 4.0), lerp(0.52, 0.58, t / 4.0))
    wall_outside(fr, cam, T)
    cam.apply(fr)
    u = clamp(t / 4.0)
    f = Face(open_l=1.1, open_r=1.1, worry=0.6, brow_l=0.6, brow_r=0.6, pupil=0.8, gaze_y=-0.4, mouth_open=0.08)
    face_blink(f, T, 10)
    p = Pose(x=540 + 40 * u, y=lerp(-20, 260, u), s=lerp(0.48, 0.62, u), turn=0.0, head_turn=0.25 * math.sin(T * 0.8),
             head_look=0.25, t=T, fake=True, light=1.0, light_col=FAKE, light_flicker=1.0, face=f, seed=73,
             wind=wind(T) * 1.3)
    # шаги к зрителю
    ph = (t * 0.95) % 1.0
    for side, off in ((-1, 0.0), (1, 0.5)):
        q = (ph + off) % 1.0
        lift = 20 * max(0.0, math.sin(TAU * q)) ** 1.3
        if side < 0:
            p.foot_l = (-16, lift)
        else:
            p.foot_r = (16, lift)
    p.bob = 4 * math.cos(4 * math.pi * ph)
    p.arm_l = (0.12, 0.3)
    p.arm_r = (0.12, 0.3)
    YAS.draw(fr, p)
    ident(fr)
    fx.fog_band(fr.ctx, T, cam.to_screen(0, -300)[1], cam.to_screen(0, 300)[1] + 200, speed=26,
                col=(0.5, 0.55, 0.72), alpha_k=0.45)
    fx.snow(fr.ctx, T, wind=wind(T) * 1.5, density=0.9)
    return dict(bloom=0.95)


# =========================================================================== #
# 16. Погасшие повсюду — и расступаются
# =========================================================================== #
# (x на экране у ступней, y ступней, индекс фигуры)
CROWD_POS = [(170, 1500, 0), (900, 1480, 1), (360, 1330, 2), (720, 1320, 3), (90, 1210, 4), (540, 1180, 5),
             (980, 1200, 6), (260, 1080, 7), (800, 1060, 8), (470, 1010, 9)]
PART_T = (64.3, 65.7)


def far_eyes(fr, t, n=120, seed=7, look=1.0, y0=None, y1=None):
    e = fr.ectx
    y0 = HZ + 8 if y0 is None else y0
    y1 = HZ + 140 if y1 is None else y1
    for i in range(n):
        z = rnd(i, seed)
        x = rnd(i, seed + 1) * (W + 200) - 100
        y = lerp(y0, y1, z ** 1.5)
        s = 0.4 + 1.2 * z
        fr.ctx.new_path()
        ellipse(fr.ctx, x, y - 18 * s, 9 * s, 20 * s)
        src(fr.ctx, hexc("12121a"))
        fr.ctx.fill()
        for sx in (-1, 1):
            circle(e, x + sx * 3 * s, y - 30 * s, 1.4 * s)
            e.set_source_rgba(0.85, 0.95, 1.0, 0.85 * look)
            e.fill()


def s16(fr, t, T):
    plain_ground(fr, T, sun_x=760, sun_y=330, sun_r=130)
    far_eyes(fr, T, n=140, seed=7)
    fx.fog_band(fr.ctx, T, HZ - 40, HZ + 260, speed=14, col=(0.42, 0.46, 0.62), alpha_k=0.5)
    part = ease_io(remap(T, *PART_T))
    for (x, y, i) in sorted(CROWD_POS, key=lambda a: a[1]):
        s = ground_scale(y) * 0.98
        side = -1 if x < 540 else 1
        dx = side * part * (230 - abs(x - 540) * 0.25) * s * 1.3
        moving = 0 < part < 1
        look = 0.3 + 0.7 * smooth(remap(T, 61.6, 62.6))
        f = Face(open_l=1.0, open_r=1.0, mouth_open=0.12, pupil=look)
        p = Pose(x=x + dx, y=y, s=s, turn=lerp(0.25 * side, -0.6 * side, smooth(remap(T, PART_T[0] - 0.2, PART_T[0] + 0.5))) * 0.6,
                 head_turn=-0.25 * side * (1 - part) + 0.0, head_tilt=0.1 * math.sin(i * 1.7), t=T, seed=200 + i,
                 dead=True, face=f)
        if moving:
            walk(p, x * 3 + part * 160, stride=70, lift=10, dirn=side, bob_amp=2)
        else:
            idle(p, T, 200 + i, 0.6)
        p.arm_l = (0.05, 0.1)
        p.arm_r = (0.05, 0.1)
        CROWD[i].draw(fr, p)
    # Яся со спины на переднем плане
    py = Pose(x=540, y=2060, s=1.85, turn=0.0, t=T, back=True, fake=True, light=1.0, light_col=FAKE, light_flicker=1.0,
              seed=74, wind=wind(T))
    idle(py, T, 74)
    py.arm_l = (0.18, 0.35)
    py.arm_r = (0.18, 0.35)
    YAS.draw(fr, py)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=0.95)


# =========================================================================== #
# 17. Молча пошли за мной
# =========================================================================== #
def s17(fr, t, T):
    v = 95
    cam_x = v * t * 2.2
    plain_ground(fr, T, sun_x=820, sun_y=300, sun_r=120, wall_left=True, cam_x=cam_x)
    far_eyes(fr, T, n=60, seed=17, y0=HZ + 4, y1=HZ + 60)
    fx.fog_band(fr.ctx, T, HZ - 30, HZ + 220, speed=10, col=(0.42, 0.46, 0.62), alpha_k=0.45)
    # процессия Погасших позади (слева)
    for k in range(6):
        y = 1420 - 70 * (k % 2) - 30 * k
        s = ground_scale(y)
        x = 360 - k * 150 + 10 * math.sin(T + k)
        p = Pose(x=x, y=y, s=s, turn=0.7, head_turn=0.55, t=T, seed=300 + k, dead=True, speed=v,
                 face=Face(mouth_open=0.1, pupil=1.0))
        walk(p, v * t * 2.2 + k * 50, stride=95, lift=12, bob_amp=3, arm_amp=0.12)
        p.lean = 0.12
        CROWD[(k + 3) % len(CROWD)].draw(fr, p)
    ident(fr)
    fx.fog_band(fr.ctx, T, 1050, 1650, speed=-18, col=(0.42, 0.46, 0.62), alpha_k=0.3, x_range=(0, 380))
    f = Face(open_l=1.0, open_r=1.0, worry=0.8, brow_l=0.5, brow_r=0.5, pupil=0.75)
    sx, sy = saccade(T, 9, 0.4)
    f.gaze_x = -0.5 + sx * 0.5
    face_blink(f, T, 11)
    p = Pose(x=660, y=1560, s=ground_scale(1560), turn=0.75, head_turn=0.2 + 0.4 * math.sin(T * 0.6), t=T, fake=True,
             light=1.0, light_col=FAKE, light_flicker=1.0, face=f, seed=75, wind=wind(T), speed=v * 2)
    walk(p, v * t * 2.2, stride=112)
    YAS.draw(fr, p)
    fx.snow(fr.ctx, T, cam_x=cam_x, wind=wind(T), density=0.8)
    return dict(bloom=0.95)


# =========================================================================== #
# 18. Из тумана выходит женщина: «Ярослава…»
# =========================================================================== #
def s18(fr, t, T):
    plain_ground(fr, T, sun_x=760, sun_y=330, sun_r=130)
    far_eyes(fr, T, n=60, seed=27)
    u = ease_out(remap(t, 0.0, 1.6), 2)
    m = speak("13", T)
    fm = Face(open_l=0.85, open_r=0.85, mouth_open=clamp(m * 0.6) + 0.05, pupil=0.25, gaze_x=-0.4, gaze_y=0.2,
              worry=0.4, brow_l=0.3, brow_r=0.3)
    pm = Pose(x=lerp(880, 780, u), y=1500, s=ground_scale(1500), turn=-0.6, head_turn=-0.5, head_tilt=0.06, t=T,
              seed=400, dead=True, face=fm, speed=60 * (1 - u))
    if u < 1:
        walk(pm, 100 * u, stride=80, lift=10, dirn=-1, bob_amp=2)
    else:
        idle(pm, T, 400, 0.6)
    reach = smooth(remap(t, 1.2, 2.2))
    pm.arm_r = (lerp(0.1, 1.25, reach), lerp(0.2, 0.15, reach))
    pm.hand_r = "open"
    MOM.draw(fr, pm)
    # туман, из которого она выходит
    fx.fog_band(fr.ctx, T, 900, 1750, speed=8, col=(0.45, 0.5, 0.66), alpha_k=0.75 * (1 - u) + 0.15, x_range=(560, W))
    fy = Face(open_l=1.1, open_r=1.1, worry=0.9, brow_l=0.8, brow_r=0.8, pupil=0.7, mouth_open=0.1, gaze_x=0.6)
    face_blink(fy, T, 12, 0.4)
    stop = smooth(remap(t, 0.0, 0.5))
    py = Pose(x=300, y=1560, s=ground_scale(1560), turn=0.75, head_turn=0.6, t=T, fake=True, light=1.0, light_col=FAKE,
              light_flicker=1.0, face=fy, seed=76, wind=wind(T), speed=90 * (1 - stop))
    walk(py, 60 * t * (1 - stop) + 400, stride=110, weight=1 - stop)
    YAS.draw(fr, py)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=0.95)


# =========================================================================== #
# 19. «Так меня звала только мама»
# =========================================================================== #
def s19(fr, t, T):
    night_backdrop(fr, top=hexc("08090f"), bot=hexc("1a1c2a"))
    bokeh(fr, T, n=10, seed=61, k=0.6, cold=True)
    f = Face(open_l=1.15, open_r=1.15, worry=1.0, brow_l=0.9, brow_r=0.9, pupil=0.65, mouth_open=0.14, mouth_wide=-0.3,
             tremble=0.9, gaze_x=0.35, gaze_y=0.0, tear=smooth(t / 2.8))
    face_blink(f, T, 13, 0.5)
    p = Pose(x=520, y=2950, s=4.5, turn=0.3, head_turn=0.35, head_look=0.05, t=T, fake=True, light=0.9,
             light_col=FAKE, light_flicker=1.0, face=f, seed=77, wind=wind(T) * 0.6)
    idle(p, T, 77, 1.3)
    cam = Cam(540, 960, 1.0 + 0.04 * t, shake=0.15, t=T)
    cam.apply(fr)
    YAS.draw(fr, p)
    ident(fr)
    fr.add_light(1200, 600, 1200, (0.45, 0.55, 0.85), k=0.35)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(0, 1, 2), density=0.6)
    return dict(bloom=0.9)


# =========================================================================== #
# 20. Лицо мамы: янтарные глаза загораются
# =========================================================================== #
EYES_T = 80.3


def s20(fr, t, T):
    night_backdrop(fr, top=hexc("06070d"), bot=hexc("141624"))
    bokeh(fr, T, n=8, seed=71, k=0.5, cold=True)
    ignite = smooth(remap(T, EYES_T, EYES_T + 0.9))
    f = Face(open_l=0.9 + 0.15 * ignite, open_r=0.9 + 0.15 * ignite, mouth_open=0.06, smile=0.15 * ignite,
             pupil=0.12 + 0.88 * ignite, gaze_x=-0.3, gaze_y=0.15, worry=0.5, brow_l=0.4, brow_r=0.4)
    face_blink(f, T, 14, 0.3)
    p = Pose(x=600, y=2560, s=3.3, turn=-0.35, head_turn=-0.38, head_tilt=0.08, t=T, seed=401, dead=True, face=f,
             wind=wind(T) * 0.5)
    idle(p, T, 401, 0.5)
    cam = Cam(540, 960, 1.0 + 0.035 * t)
    cam.apply(fr)
    MOM.draw(fr, p)
    ident(fr)
    fl = 0.8 + 0.2 * math.sin(T * 19) * math.sin(T * 6)
    fr.add_light(-150, 1700, 1600, FAKE, k=0.55 * fl)
    fr.add_light(1200, 300, 1200, (0.45, 0.55, 0.85), k=0.35)
    glow(fr.ectx, 540, 820, 520, (1.0, 0.62, 0.25), a=0.12 * ignite)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(0, 1, 2), density=0.6)
    return dict(bloom=1.0)


# =========================================================================== #
# 21. Титр
# =========================================================================== #
def s21(fr, t, T):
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
    title_word(fr, "ЧАСТЬ 2  ·  ТЕ, КТО ЗА СТЕНОЙ", W / 2, H * 0.52 + 270, 46, a2, col=(0.95, 0.9, 0.85), spacing=5,
               glow_k=0.5)
    a3 = smooth(remap(t, 3.4, 4.2))
    title_word(fr, "продолжение следует…", W / 2, H * 0.88, 46, a3, col=(0.85, 0.8, 0.75), spacing=3, glow_k=0.4)
    fade = 1 - smooth(remap(t, 5.8, 6.4))
    return dict(bloom=1.0, fade=fade, vignette=True)


SHOTS = [
    Shot("01_bell", 0.0, 2.5, s01, ambient=(0.16, 0.18, 0.3)),
    Shot("02_turn", 2.5, 4.4, s02, ambient=(0.2, 0.22, 0.36)),
    Shot("03_run", 4.4, 8.6, s03, ambient=(0.2, 0.22, 0.36)),
    Shot("04_gate", 8.6, 11.2, s04, ambient=(0.42, 0.44, 0.62)),
    Shot("05_march", 11.2, 15.0, s05, ambient=(0.2, 0.22, 0.36)),
    Shot("06a_check", 15.0, 18.4, s06a, ambient=(0.2, 0.22, 0.36)),
    Shot("06b_cap", 18.4, 21.0, s06b, ambient=(0.16, 0.18, 0.3)),
    Shot("07_choke", 21.0, 25.0, s07, ambient=(0.16, 0.15, 0.22)),
    Shot("08_door", 25.0, 28.6, s08, ambient=(0.16, 0.15, 0.22)),
    Shot("09a_father", 28.6, 31.8, s09a, ambient=(0.16, 0.15, 0.22)),
    Shot("09b_hatch", 31.8, 35.0, s09b, ambient=(0.18, 0.16, 0.22)),
    Shot("10_undercap", 35.0, 39.4, s10, ambient=(0.18, 0.16, 0.22)),
    Shot("11a_mask", 39.4, 41.6, s11a, ambient=(0.18, 0.16, 0.22)),
    Shot("11b_seize", 41.6, 43.0, s11b, ambient=(0.18, 0.16, 0.22)),
    Shot("12_floor", 43.0, 45.4, s12, ambient=(0.08, 0.07, 0.1)),
    Shot("13_wink", 45.4, 50.2, s13, ambient=(0.2, 0.17, 0.2)),
    Shot("14_tunnel", 50.2, 55.6, s14, ambient=(0.1, 0.11, 0.17), fade_in=0.3),
    Shot("15_wall", 55.6, 59.6, s15, ambient=(0.42, 0.44, 0.62)),
    Shot("16_crowd", 59.6, 66.4, s16, ambient=(0.36, 0.38, 0.55)),
    Shot("17_follow", 66.4, 71.4, s17, ambient=(0.36, 0.38, 0.55)),
    Shot("18_mother", 71.4, 75.0, s18, ambient=(0.36, 0.38, 0.55)),
    Shot("19_yasya", 75.0, 78.6, s19, ambient=(0.2, 0.22, 0.36)),
    Shot("20_eyes", 78.6, 83.6, s20, ambient=(0.24, 0.26, 0.4), fade_out=0.3),
    Shot("21_title", 83.6, 90.0, s21, ambient=(0.3, 0.3, 0.4)),
]


def shot_at(T):
    for s in SHOTS:
        if s.t0 <= T < s.t1:
            return s
    return SHOTS[-1]
