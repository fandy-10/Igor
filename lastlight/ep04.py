"""
«ПОСЛЕДНИЙ СВЕТ». Часть 4 — «Сердце Лампады». Раскадровка (21 план, 95 с).
Продолжение части 3: тот же мир, персонажи, движок и голоса.
"""
from __future__ import annotations

import math

import cairo

import fx
from bg import Cam, Street, dead_sun, ident, sky
from bg3 import TUNNEL_END, tunnel, wall_outside
from bg5 import (HALL_CAGE, HALL_S, OCULUS_Y, BRASS, BRASS_DK, WARM, hall, hall_cage, light_chain, maker_plate,
                 rooftops, shutter_macro, stair_core, stair_y, stairs, sun_bound, tower_view)
from core import (H, INK, TAU, W, alpha, back_out, circle, clamp, ease_in, ease_io, ease_out, ellipse, glow, hexc, lerp,
                  linear, poly, pulse, radial, remap, rnd, rrect, saved, shade, smooth, spline, src, stroke, ink)
from ep01 import FAKE, FATHER, GAS, YAS, Shot, bokeh, face_blink, night_backdrop, title_word, wind
from ep02 import chest_of, gas_holding_pole
from parts import mitten
from people import Gasitel, Mother
from rig import Face, Pose, idle, saccade, solve, walk
from timeline04 import DURATION, LINES, speak

NAME = "lastlight_ep04"
SUBS = "subs04"

MOM = Mother()
MOM.cfg["scar"] = True
STREET4 = Street(seed=21, lit=0.42)
GAS5 = GAS + [Gasitel(seed=3), Gasitel(seed=4)]
AMBER = (1.0, 0.62, 0.22)
fr_t = [0.0]


# --------------------------------------------------------------------------- #
# Общие детали
# --------------------------------------------------------------------------- #
def talk_face(T, lid, k=0.7, **kw):
    f = Face(open_l=1.0, open_r=1.0, pupil=1.0, worry=0.45, brow_l=0.35, brow_r=0.35, mouth_open=0.04)
    for a, v in kw.items():
        setattr(f, a, v)
    if lid is not None:
        m = speak(lid, T)
        f.mouth_open = clamp(m * k) + 0.03
        f.mouth_wide = -0.25 + 0.35 * math.sin(T * 8.3)
    face_blink(f, T, 14, 0.6)
    return f


def mask_breath(fr, g, p, T, lid):
    """Пар из решётки маски Гасителя в такт речи."""
    m = speak(lid, T) if lid else 0.0
    j = solve(p, g.dims)
    hx, hy = j.head
    R = g.dims["head_r"]
    gx = p.x + (hx + math.sin(p.head_turn) * 0.35 * R) * p.s
    gy = p.y + (hy + 0.55 * R) * p.s
    dirn = -1 if p.turn < 0 else 1
    for i in range(4):
        ph = (T * 1.1 + i * 0.25) % 1.0
        a = (0.12 + 0.6 * m) * (1 - ph)
        r = (30 + ph * 140) * p.s
        x = gx + dirn * ph * 60 * p.s
        y = gy + (30 - ph * 160) * p.s
        fr.ctx.set_source(radial(x, y, r, [(0, (0.85, 0.88, 0.95, 0.35 * a)), (1, (0.85, 0.88, 0.95, 0))]))
        circle(fr.ctx, x, y, r)
        fr.ctx.fill()


def gold_thread(fr, p0, p1, T, k=1.0, sag=0.12, seed=0, w=1.0):
    """Тонкая светящаяся нить (как у марионетки)."""
    if k <= 0:
        return
    e = fr.ectx
    x0, y0 = p0
    x1, y1 = p1
    pts = []
    n = 24
    L = math.hypot(x1 - x0, y1 - y0)
    for i in range(n + 1):
        u = i / n
        x = lerp(x0, x1, u)
        y = lerp(y0, y1, u) + sag * L * 4 * u * (1 - u) * 0.25
        wob = 6 * math.sin(u * 7 + T * 3 + seed) * math.sin(math.pi * u)
        nx, ny = -(y1 - y0) / (L or 1), (x1 - x0) / (L or 1)
        pts.append((x + nx * wob, y + ny * wob))
    for wd, a in ((14 * w, 0.1), (5 * w, 0.3), (2.2 * w, 0.9)):
        e.new_path()
        e.move_to(*pts[0])
        for p in pts[1:]:
            e.line_to(*p)
        e.set_line_width(wd)
        e.set_source_rgba(1.0, 0.76, 0.4, a * k)
        e.stroke()
    # бегущая вверх искорка
    u = (T * 0.7 + seed * 0.37) % 1.0
    i = int(u * n)
    glow(e, pts[i][0], pts[i][1], 22 * w, (1.0, 0.8, 0.45), a=0.6 * k)


def gas_open_chest(fr, g, p, T, open_k=1.0):
    """Открытая заслонка на груди Гасителя: латунное кольцо, внутри — пустота с инеем."""
    x, y = chest_of(g, p)
    s = p.s
    c, e = fr.ctx, fr.ectx
    R = 34 * s
    sq = 0.55 + 0.45 * abs(math.cos(p.turn))
    with saved(c), saved(e):
        for cc in (c, e):
            cc.translate(x, y)
            cc.scale(sq, 1)
        # разошедшаяся пелерина вокруг
        c.new_path()
        ellipse(c, 0, 0, R * 1.9, R * 1.75)
        src(c, hexc("26242c"))
        c.fill()
        c.new_path()
        circle(c, 0, 0, R * 1.32)
        c.set_source(radial(-R * 0.4, -R * 0.4, R * 1.6, [(0, shade(BRASS, 1.2)), (1, BRASS_DK)]))
        c.fill()
        circle(c, 0, 0, R * 1.32)
        stroke(c, lw=0.8 * s, wob=0, seed=7)
        c.new_path()
        circle(c, 0, 0, R)
        c.set_source(radial(0, 0, R, [(0, hexc("000000")), (0.75, hexc("04050a")), (1, hexc("1a2232"))]))
        c.fill()
        for q in range(22):
            a = TAU * rnd(q, 61)
            rr = R * (0.82 + 0.16 * rnd(q, 62))
            px, py = math.cos(a) * rr, math.sin(a) * rr
            L = R * (0.12 + 0.2 * rnd(q, 63))
            e.new_path()
            e.move_to(px, py)
            e.line_to(px - math.cos(a) * L, py - math.sin(a) * L)
            e.set_line_width(1.6 * s)
            e.set_source_rgba(0.75, 0.88, 1.0, 0.5 * open_k)
            e.stroke()
        # откинутая створка на петле
        c.new_path()
        ellipse(c, -R * 1.32 - R * 0.28 * open_k, 0, R * 0.32 * open_k + 2, R * 1.0)
        c.set_source(linear(-R * 1.7, 0, -R * 1.2, 0, [(0, BRASS_DK), (1, shade(BRASS, 1.1))]))
        c.fill()
        ellipse(c, -R * 1.32 - R * 0.28 * open_k, 0, R * 0.32 * open_k + 2, R * 1.0)
        stroke(c, lw=0.7 * s, wob=0, seed=8)
    return x, y


def jerk(T, times, amp=1.0, dur=0.35):
    v = 0.0
    for t0 in times:
        v += pulse(T, t0, 0.04, dur)
    return amp * v


def yas_light(fr, x, y, k=1.0, r=900):
    fl = 0.82 + 0.18 * math.sin(fr_t[0] * 17) * math.sin(fr_t[0] * 5.3)
    fr.add_light(x, y, r, FAKE, k=0.45 * k * fl)


def dim(fr, a=0.45):
    c = fr.ctx
    with saved(c):
        c.identity_matrix()
        c.rectangle(0, 0, W, H)
        src(c, (0.03, 0.03, 0.06, a))
        c.fill()


# =========================================================================== #
# 1. У водостока: «Мне в город нельзя, Ясь… Найди отца»
# =========================================================================== #
def s01(fr, t, T):
    cam = Cam(560, -240 + 10 * t, 1.55 + 0.03 * t)
    wall_outside(fr, cam, T, sun=False)
    cam.apply(fr)
    fy = Face(open_l=1.1, open_r=1.1, worry=0.75, brow_l=0.6, brow_r=0.6, pupil=0.85, gaze_x=0.6, gaze_y=-0.5,
              mouth_open=0.05, tremble=0.3, tear=0.3)
    face_blink(fy, T, 31)
    py = Pose(x=420, y=400, s=0.72, turn=0.6, head_turn=0.6, head_look=0.32, t=T, fake=True, light=1.0,
              light_col=FAKE, light_flicker=1.0, face=fy, seed=101, wind=wind(T))
    idle(py, T, 101)
    jy = solve(py, YAS.dims)
    hx, hy = py.x + jy.head[0] * py.s, py.y + jy.head[1] * py.s
    R = YAS.dims["head_r"] * py.s
    fm = talk_face(T, "01", gaze_x=-0.6, gaze_y=0.45, worry=0.6, brow_l=0.45, brow_r=0.45, smile=0.05)
    pm = Pose(x=665, y=390, s=0.8, turn=-0.6, head_turn=-0.55, head_look=-0.3, head_tilt=0.1, t=T, seed=411,
              dead=True, face=fm, wind=wind(T) * 0.5)
    idle(pm, T, 411, 0.5)
    u = ease_io(remap(T, 5.2, 6.1))
    pm.lean = 0.12 + 0.1 * u
    pm.bob = 14 * u
    tgt = (hx + 0.3 * R, hy + 1.5 * R)
    rest = (pm.x - 40, pm.y - 230 * pm.s)
    tx, ty = lerp(rest[0], tgt[0], u), lerp(rest[1], tgt[1], u)
    pm.hand_r_target = ((tx - pm.x) / pm.s, (ty - pm.y) / pm.s)
    pm.hand_r = "open"
    YAS.draw(fr, py)
    MOM.draw(fr, pm)
    glow(fr.ectx, pm.x - 20, pm.y - 540 * pm.s, 120, AMBER, a=0.12)
    cx, cy = chest_of(YAS, py)
    ident(fr)
    sx, sy = cam.to_screen(cx, cy)
    yas_light(fr, sx, sy, 1.2, 1000)
    fr.add_light(1200, 200, 1300, (0.45, 0.55, 0.85), k=0.35)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=0.95)


# =========================================================================== #
# 2. Яся уходит в водосток, мама остаётся у Стены
# =========================================================================== #
def s02(fr, t, T):
    cam = Cam(560, -260, 1.25 - 0.03 * t)
    wall_outside(fr, cam, T, sun=False)
    cam.apply(fr)
    u = clamp(t / 3.4)
    f = Face(open_l=1.0, open_r=1.0, worry=0.6, brow_l=0.4, brow_r=0.4)
    py = Pose(x=lerp(470, 545, u), y=lerp(420, 40, u), s=lerp(0.72, 0.5, u), turn=0.0, t=T, fake=True, light=1.0,
              light_col=FAKE, light_flicker=1.0, face=f, seed=102, wind=wind(T), back=True)
    ph = (t * 1.0) % 1.0
    for side, off in ((-1, 0.0), (1, 0.5)):
        q = (ph + off) % 1.0
        lift = 18 * max(0.0, math.sin(TAU * q)) ** 1.3
        if side < 0:
            py.foot_l = (-16, lift)
        else:
            py.foot_r = (16, lift)
    py.bob = 4 * math.cos(4 * math.pi * ph) + 50 * smooth(remap(t, 2.4, 3.4))
    py.lean = 0.3 * smooth(remap(t, 2.4, 3.4))
    fm = talk_face(T, None, gaze_x=-0.4, gaze_y=0.0, worry=0.7, brow_l=0.55, brow_r=0.55)
    pm = Pose(x=790, y=470, s=0.84, turn=-0.45, head_turn=-0.45, head_look=0.0, head_tilt=0.08, t=T, seed=412,
              dead=True, face=fm, wind=wind(T) * 0.5)
    idle(pm, T, 412, 0.5)
    pm.arm_r = (0.25 + 0.15 * smooth(remap(t, 1.5, 2.5)), 0.4)
    pm.hand_r = "open"
    YAS.draw(fr, py)
    MOM.draw(fr, pm)
    glow(fr.ectx, pm.x - 30, pm.y - 540 * pm.s, 110, AMBER, a=0.12)
    cx, cy = chest_of(YAS, py)
    ident(fr)
    sx, sy = cam.to_screen(cx, cy)
    yas_light(fr, sx, sy - 60, 1.0, 900)
    fr.add_light(1200, 200, 1300, (0.45, 0.55, 0.85), k=0.35)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=0.95)


# =========================================================================== #
# 3. Водосток — назад, в город
# =========================================================================== #
def s03(fr, t, T):
    v = 180
    x = TUNNEL_END - 250 - v * t
    cam = Cam(x - 110, -285, 1.72)
    tunnel(fr, cam, T, grate_open=1.0)
    cam.apply(fr)
    f = Face(open_l=1.0, open_r=1.0, worry=0.5, brow_l=0.3, brow_r=0.3, pupil=0.85, gaze_x=-0.5, angry=0.2)
    face_blink(f, T, 9)
    p = Pose(x=x, y=62, s=0.92, turn=-0.85, head_turn=-0.75, head_look=0.05, t=T, fake=True, light=1.0,
             light_col=FAKE, light_flicker=1.0, face=f, seed=103, speed=v)
    walk(p, v * t, stride=95, lift=16, bob_amp=4, dirn=-1)
    p.bob += 70
    p.lean = 0.42
    YAS.draw(fr, p)
    e = fr.ectx
    for q in range(10):
        ix = math.floor((x - 300) / 46) * 46 + q * 46
        glow(e, ix + 1, -660, 26, FAKE, a=0.35 * clamp(1 - abs(ix - x) / 450))
    return dict(bloom=1.0)


# =========================================================================== #
# 4. Город спит, тёмных окон стало больше
# =========================================================================== #
def s04(fr, t, T):
    STREET4.lit = 0.42 - 0.24 * smooth(remap(t, 0.6, 4.0))
    cam = Cam(600 + 70 * t, -520, 0.8)
    STREET4.draw_sky(fr, cam, T, sun_xy=(0.25, 0.09))
    STREET4.draw_far(fr, cam, T)
    STREET4.draw_main(fr, cam, T)
    STREET4.draw_ground(fr, cam, T)
    cam.apply(fr)
    f = Face(open_l=1.05, open_r=1.05, worry=0.6, brow_l=0.4, brow_r=0.4, gaze_y=-0.3, gaze_x=0.4)
    v = 120
    p = Pose(x=420 + v * t, y=90, s=0.62, turn=0.8, head_turn=0.6, head_look=0.25, t=T, fake=True, light=0.9,
             light_col=FAKE, light_flicker=1.0, face=f, seed=104, speed=v, wind=wind(T))
    walk(p, v * t, stride=110, dirn=1, bob_amp=4)
    YAS.draw(fr, p)
    cx, cy = chest_of(YAS, p)
    STREET4.draw_fg(fr, cam, T)
    ident(fr)
    sx, sy = cam.to_screen(cx, cy)
    yas_light(fr, sx, sy, 0.8, 500)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.9)


# =========================================================================== #
# 5. Патруль Гасителей; Яся прячется, прикрывая огонёк ладонями
# =========================================================================== #
def s05(fr, t, T):
    STREET4.lit = 0.18
    cam = Cam(1100 + 30 * t, -560, 0.9)
    STREET4.draw_sky(fr, cam, T, sun_xy=(0.7, 0.08))
    STREET4.draw_far(fr, cam, T)
    STREET4.draw_main(fr, cam, T)
    STREET4.draw_ground(fr, cam, T)
    cam.apply(fr)
    for k in range(3):
        x = 700 + 130 * t + k * 240
        pg = Pose(x=x, y=40 + 40 * (k % 2), s=0.95, turn=0.7, head_turn=0.55, t=T, seed=k, speed=130)
        walk(pg, 130 * t + k * 90, stride=150, dirn=1, bob_amp=4)
        pg.arm_r = (0.3, -0.35)
        GAS[k].draw(fr, pg, pole_target=(x + 60, -1500 + 20 * math.sin(T * 2 + k)))
    ident(fr)
    # угол дома на переднем плане
    c = fr.ctx
    c.new_path()
    c.rectangle(-20, -20, 300, H + 40)
    c.set_source(linear(0, 0, 300, 0, [(0, hexc("141018")), (1, hexc("2a2230"))]))
    c.fill()
    src(c, alpha(INK, 0.5))
    c.set_line_width(3)
    for k in range(30):
        y = k * 70
        c.move_to(-20, y)
        c.line_to(280, y)
        x = 120 if k % 2 else 40
        c.move_to(x, y)
        c.line_to(x, y + 70)
    c.stroke()
    c.new_path()
    c.move_to(280, -20)
    c.line_to(280, H + 20)
    stroke(c, lw=1.4, seed=5)
    # Яся прижалась к стене, выглядывает
    cover = smooth(remap(t, 0.2, 0.8))
    f = Face(open_l=1.15, open_r=1.15, worry=0.9, brow_l=0.75, brow_r=0.75, pupil=0.75, gaze_x=0.85, gaze_y=0.05,
             mouth_open=0.08, tremble=0.6)
    face_blink(f, T, 33, 0.4)
    p = Pose(x=330, y=2330, s=2.5, turn=0.75, head_turn=0.8, head_look=0.0, t=T, fake=True,
             light=lerp(1.0, 0.35, cover), light_col=FAKE, light_flicker=1.0, face=f, seed=105, wind=wind(T) * 0.4)
    idle(p, T, 105, 0.6)
    p.lean = -0.05
    j = solve(p, YAS.dims)
    cx, cy = YAS.chest_center(j, p)
    p.hand_r_target = (lerp(30, cx + 6, cover), lerp(-120, cy + 4, cover))
    p.hand_l_target = (lerp(-20, cx - 8, cover), lerp(-120, cy + 14, cover))
    p.hand_r = p.hand_l = "open"
    YAS.draw(fr, p)
    wx, wy = p.x + cx * p.s, p.y + cy * p.s
    glow(fr.ectx, wx, wy, 120, FAKE, a=0.25 * cover)
    fr.add_light(wx, wy, 600, FAKE, k=0.3 * (1 - 0.6 * cover))
    fr.add_light(900, 500, 1200, (0.45, 0.55, 0.85), k=0.3)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.7)
    return dict(bloom=0.9)


# =========================================================================== #
# 6. Башня Сердца
# =========================================================================== #
def s06(fr, t, T):
    cam = Cam(540, 960 - 30 * t, 1.0 + 0.035 * t)
    cam.apply(fr)
    tower_view(fr, T, glow_k=1.0)
    rooftops(fr, T, y0=1580, seed=9, lit=0.15)
    f = Face(open_l=1.1, open_r=1.1, worry=0.5, brow_l=0.4, brow_r=0.4)
    p = Pose(x=560, y=1990, s=0.8, turn=0.0, head_look=0.5, t=T, fake=True, light=1.0, light_col=FAKE,
             light_flicker=1.0, face=f, seed=106, wind=wind(T), back=True)
    idle(p, T, 106)
    YAS.draw(fr, p)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=1.0)


# =========================================================================== #
# 7. Двести ступеней вверх — с каждой теплее
# =========================================================================== #
def s07(fr, t, T):
    v = 150
    x = 300 + v * t
    y = stair_y(x)
    warm = smooth(remap(t, 0.0, 5.0)) * 0.85 + 0.1
    cam = Cam(x + 60, y - 260, 1.15)
    stairs(fr, cam, T, warm=warm)
    cam.apply(fr)
    f = Face(open_l=1.05, open_r=1.05, worry=0.55, brow_l=0.4, brow_r=0.4, pupil=0.85, gaze_x=0.5, gaze_y=-0.4,
             mouth_open=0.12 + 0.05 * math.sin(T * 3))
    face_blink(f, T, 17)
    p = Pose(x=x, y=y, s=0.95, turn=0.8, head_turn=0.65, head_look=0.35, t=T, fake=True, light=1.0,
             light_col=FAKE, light_flicker=1.0, face=f, seed=107, speed=v)
    walk(p, v * t * 1.25, stride=80, lift=34, dirn=1, bob_amp=5)
    p.lean = 0.18
    p.arm_l = (0.3 + 0.2 * math.sin(T * 5), 0.5)
    YAS.draw(fr, p)
    cx, cy = chest_of(YAS, p)
    stair_core(fr, cam, T)
    ident(fr)
    sx, sy = cam.to_screen(cx, cy)
    yas_light(fr, sx, sy, 1.2, 800)
    return dict(bloom=0.95)


# =========================================================================== #
# 8. Зал Сердца: тысячи искр в стеклянной клетке
# =========================================================================== #
def s08(fr, t, T):
    u = ease_io(clamp(t / 4.6))
    cam = Cam(0, lerp(-1150, -1080, u), lerp(0.4, 0.55, u))
    hall(fr, cam, T, beam=0.35)
    ident(fr)
    f = Face(open_l=1.2, open_r=1.2, worry=0.4, brow_l=0.8, brow_r=0.8, pupil=0.6)
    p = Pose(x=lerp(250, 300, u), y=2250, s=1.75, turn=0.15, head_look=0.45, t=T, fake=True, light=1.0,
             light_col=FAKE, light_flicker=1.0, face=f, seed=108, back=True)
    idle(p, T, 108, 0.8)
    YAS.draw(fr, p)
    fr.add_light(300, 1900, 900, (1.0, 0.6, 0.3), k=0.35)
    return dict(bloom=1.05)


# =========================================================================== #
# 9. Искры бьются о стекло, как мотыльки — и тянутся к её ладони
# =========================================================================== #
def s09(fr, t, T):
    c, e = fr.ctx, fr.ectx
    night_backdrop(fr, top=hexc("1a0e0a"), bot=hexc("2a1408"))
    touch = smooth(remap(t, 0.4, 1.4))
    hand = (lerp(980, 720, touch), lerp(1600, 1180, touch))
    att = smooth(remap(t, 1.2, 3.6)) * 0.85
    cam = Cam(540, 960, 1.0 + 0.04 * t)
    cam.apply(fr)
    hall_cage(fr, 380, 1250, 6.0, T, n=520, funnel=False, plinth=False, attract=hand, att_k=att, swirl=0.6,
              light_k=0.6, glow_k=0.18)
    dim(fr, 0.25)
    # блики на стекле
    for k, (x0, y0, x1, y1) in enumerate(((140, 300, 60, 1100), (980, 260, 1040, 900))):
        e.new_path()
        e.move_to(x0, y0)
        e.curve_to(x0 - 30, (y0 + y1) / 2, x1 + 30, (y0 + y1) / 2, x1, y1)
        e.set_line_width(26 - k * 10)
        e.set_source_rgba(1, 0.97, 0.9, 0.16)
        e.stroke()
    # удары-вспышки «мотыльков» о стекло рядом с ладонью
    for q in range(9):
        ph = (T * 1.6 + rnd(q, 91)) % 1.0
        x = hand[0] + (rnd(q, 92) - 0.5) * 260
        y = hand[1] + (rnd(q, 93) - 0.5) * 260
        a = (1 - ph) ** 3 * att
        glow(e, x, y, 30 + 50 * ph, (1.0, 0.9, 0.6), a=0.6 * a)
    # рукав и митенка Яси
    ident(fr)
    cam.apply(fr)
    sx0, sy0 = hand[0] + 330, hand[1] + 760
    c.new_path()
    c.move_to(sx0 - 120, sy0 + 200)
    c.curve_to(sx0 - 140, sy0 - 200, hand[0] + 140, hand[1] + 260, hand[0] + 70, hand[1] + 120)
    c.line_to(hand[0] + 190, hand[1] + 60)
    c.curve_to(hand[0] + 300, hand[1] + 260, sx0 + 140, sy0 - 120, sx0 + 160, sy0 + 200)
    c.close_path()
    c.set_source(linear(sx0 - 140, 0, sx0 + 160, 0, [(0, hexc("2f6461")), (1, hexc("214845"))]))
    ink(c, None, lw=0, wob=0.6, seed=1501, keep=True)
    c.fill_preserve()
    stroke(c, lw=1.3, wob=0, seed=1501)
    for q in range(4):
        c.new_path()
        c.move_to(sx0 - 130 + q * 10, sy0 - 60 - q * 140)
        c.line_to(sx0 + 120 + q * 4, sy0 - 120 - q * 140)
        c.set_line_width(4)
        src(c, alpha(hexc("78b0a4"), 0.6))
        c.stroke()
    mitten(c, hand[0] + 110, hand[1] + 70, -2.5, 46, hexc("d7a03a"), cuff_col=hexc("a8772a"), kind="open",
           skin=hexc("f0c39b"), seed=3)
    glow(e, hand[0], hand[1], 220, (1.0, 0.75, 0.4), a=0.35 * att)
    fr.add_light(hand[0], hand[1], 700, (1.0, 0.65, 0.35), k=0.5)
    return dict(bloom=1.1)


# =========================================================================== #
# 10. Цепь из света уходит вверх, сквозь окулюс
# =========================================================================== #
def s10(fr, t, T):
    u = ease_io(clamp(t / 4.8))
    cam = Cam(0, lerp(-1300, OCULUS_Y + 250, u), lerp(0.62, 0.7, u))
    hall(fr, cam, T, beam=1.0)
    ident(fr)
    return dict(bloom=1.05)


# =========================================================================== #
# 11. Солнце в цепях: пытается проснуться — цепь затягивается
# =========================================================================== #
def s11(fr, t, T):
    sky(fr, -100, 2100, top=hexc("06050c"), mid=hexc("1a1428"), hor=hexc("3a2436"), stars=1.0, t=T, x0=-100,
        x1=1200, seed=93)
    cam = Cam(540, 960, 1.0 + 0.03 * t)
    cam.apply(fr)
    wake = 0.75 * smooth(remap(T, 44.2, 45.6)) * (1 - smooth(remap(T, 46.6, 47.4)))
    wake += 0.15 * math.sin(T * 7) * smooth(remap(T, 44.2, 45.0)) * (1 - smooth(remap(T, 46.6, 47.2)))
    tight = smooth(remap(T, 46.4, 47.0))
    sun_bound(fr, T, 540, 760, 290, wake=max(0.0, wake), tight=tight, from_pt=(540, 2200))
    if tight > 0:
        glow(fr.ectx, 540, 760, 500, (1.0, 0.7, 0.35), a=0.3 * pulse(T, 46.7, 0.05, 0.6))
    ident(fr)
    return dict(bloom=1.05)


# =========================================================================== #
# 12. Гаситель кормит Сердце: «Сердце голодно. Нужно ещё»
# =========================================================================== #
def lantern(fr, x, y, s, T, k=1.0):
    c, e = fr.ctx, fr.ectx
    c.new_path()
    rrect(c, x - 34 * s, y - 50 * s, 68 * s, 100 * s, 14 * s)
    c.set_source(radial(x, y, 70 * s, [(0, hexc("fff0c0")), (1, hexc("c07030"))]))
    c.fill()
    for q in range(3):
        c.new_path()
        c.move_to(x - 34 * s + q * 34 * s, y - 50 * s)
        c.line_to(x - 34 * s + q * 34 * s, y + 50 * s)
        c.set_line_width(5 * s)
        src(c, BRASS_DK)
        c.stroke()
    c.new_path()
    rrect(c, x - 34 * s, y - 50 * s, 68 * s, 100 * s, 14 * s)
    stroke(c, lw=1.0 * s, seed=3, wob=0.2)
    c.new_path()
    poly(c, [(x - 40 * s, y - 50 * s), (x, y - 80 * s), (x + 40 * s, y - 50 * s)])
    ink(c, BRASS, lw=0.9 * s, seed=4, wob=0.2)
    glow(e, x, y, 140 * s, WARM, a=0.6 * k)
    for i in range(14):
        px = x + (rnd(i, 1) - 0.5) * 50 * s
        py = y + (rnd(i, 2) - 0.5) * 80 * s + 6 * s * math.sin(T * 5 + i)
        circle(e, px, py, 3 * s)
        e.set_source_rgba(1, 0.9, 0.6, 0.9 * k)
        e.fill()


def s12(fr, t, T):
    cam = Cam(-560, -620, 1.0)
    hall(fr, cam, T, beam=1.0)
    cam.apply(fr)
    pour = smooth(remap(t, 1.2, 2.0))
    pg = Pose(x=-820, y=-120, s=1.2, turn=0.6, head_turn=0.45, head_look=0.15, t=T, seed=0)
    idle(pg, T, 0, 0.4)
    mouth = (-150 * HALL_S * 1.12 - 120 * HALL_S, HALL_CAGE[1] + 210 * HALL_S * 0.45 - 260 * HALL_S)
    hold = (lerp(-700, mouth[0] + 20, pour), lerp(-640, mouth[1] - 90, pour))
    pg.hand_r_target = ((hold[0] + 10 - pg.x) / pg.s, (hold[1] + 60 - pg.y) / pg.s)
    pg.hand_l_target = ((hold[0] - 40 - pg.x) / pg.s, (hold[1] + 80 - pg.y) / pg.s)
    pg.hand_r = pg.hand_l = "grip"
    GAS[0].draw(fr, pg, pole=False)
    tilt = pour
    lantern(fr, hold[0], hold[1], 1.3, T)
    # струя искр в воронку
    e = fr.ectx
    if pour > 0.3:
        for i in range(40):
            ph = (T * 1.3 + rnd(i, 21)) % 1.0
            x = lerp(hold[0] + 30, mouth[0], ph) + 10 * math.sin(T * 6 + i)
            y = lerp(hold[1] + 40, mouth[1], ph) - 40 * math.sin(math.pi * ph)
            circle(e, x, y, 3.5)
            e.set_source_rgba(1, 0.85, 0.5, 0.9 * tilt)
            e.fill()
            if i % 4 == 0:
                glow(e, x, y, 20, WARM, a=0.4 * tilt)
    mask_breath(fr, GAS[0], pg, T, "08")
    ident(fr)
    fr.add_light(200, 700, 1200, (1.0, 0.6, 0.3), k=0.5)
    return dict(bloom=1.0)


# =========================================================================== #
# 13. Заслонка: ключ, щелчок — а за ней ничего
# =========================================================================== #
def s13(fr, t, T):
    key_k = smooth(remap(T, 53.3, 53.9)) * (1 - smooth(remap(T, 54.9, 55.3)))
    turn = ease_io(remap(T, 54.0, 54.6))
    open_k = ease_out(remap(T, 55.0, 56.0))
    thread = ease_in(remap(T, 59.3, 60.2))
    z = 1.0 + 0.02 * t + 0.35 * ease_io(remap(T, 58.4, 60.2))
    cam = Cam(540, 900, z, shake=0.25 * pulse(T, 54.6, 0.02, 0.3), t=T)
    cam.apply(fr)
    shutter_macro(fr, T, open_k=open_k, key_k=key_k, key_turn=turn, thread_k=thread)
    ident(fr)
    fr.add_light(900, 300, 1300, (1.0, 0.6, 0.3), k=0.35)
    fr.add_light(540, 900, 700, (0.5, 0.6, 0.9), k=0.2 * open_k)
    return dict(bloom=0.9)


# =========================================================================== #
# 14. Только нить к Сердцу — как у куклы
# =========================================================================== #
def gas_puppet(T, x, y, s, seed, turn=-0.35, k=1.0, times=()):
    jk = jerk(T, times, 1.0, 0.4) * k
    pg = Pose(x=x, y=y, s=s, turn=turn, head_turn=turn * 0.8, t=T, seed=seed)
    idle(pg, T, seed, 0.2)
    pg.head_tilt = 0.25 * math.sin(seed * 2.1) * 0.4 + 0.18 * jk
    pg.head_look = 0.1 + 0.2 * jk
    pg.arm_r = (0.15 + 1.4 * jk, 0.2 + 0.6 * jk)
    pg.arm_l = (0.1 + 0.5 * jk, 0.3)
    pg.bob = -14 * jk
    pg.lean = -0.06 * jk
    return pg


def s14(fr, t, T):
    cam = Cam(620, -600, 1.05 + 0.02 * t)
    hall(fr, cam, T, beam=1.0)
    cam.apply(fr)
    dim(fr, 0.0)
    pg = gas_puppet(T, 760, 0, 1.15, 1, turn=-0.35, times=(61.7, 63.0))
    GAS[1].draw(fr, pg, pole=False)
    x, y = gas_open_chest(fr, GAS[1], pg, T)
    tug = jerk(T, (61.7, 63.0), 1.0, 0.4)
    gold_thread(fr, (x, y), (HALL_CAGE[0], HALL_CAGE[1]), T, k=0.8 + 0.4 * tug, sag=-0.05 * tug, seed=1, w=1.2)
    ident(fr)
    fr.add_light(-200, 400, 1400, (1.0, 0.6, 0.3), k=0.55)
    return dict(bloom=1.0)


# =========================================================================== #
# 15. Все Гасители на нитях: их ведёт огонь башни
# =========================================================================== #
PUP = [(-1150, 120, 1.0, -0.5), (1150, 120, 1.0, -0.5), (-650, 380, 1.15, 0.4), (650, 380, 1.15, -0.4),
       (0, 620, 1.3, 0.0)]


def s15(fr, t, T):
    u = ease_io(clamp(t / 5.4))
    cam = Cam(0, lerp(-900, -820, u), lerp(0.43, 0.47, u))
    hall(fr, cam, T, beam=1.0)
    cam.apply(fr)
    flare = smooth(remap(T, 67.3, 67.9))
    times = (65.0, 66.2, 67.5, 68.6)
    for i, (x, y, s, turn) in enumerate(sorted(PUP, key=lambda a: a[1])):
        back = i == len(PUP) - 1
        tr = -turn if x > 0 else abs(turn) if x < 0 else 0.0
        pg = gas_puppet(T, x, y, s, 10 + i, turn=tr if not back else 0.0, times=times)
        pg.back = back
        GAS5[i].draw(fr, pg, pole=False)
        if back:
            cx, cy = chest_of(GAS5[i], pg)
        else:
            cx, cy = gas_open_chest(fr, GAS5[i], pg, T)
        gold_thread(fr, (cx, cy), (HALL_CAGE[0], HALL_CAGE[1] + 100), T, k=0.7 + 0.6 * flare, seed=i, w=1.6)
    glow(fr.ectx, HALL_CAGE[0], HALL_CAGE[1], 900, WARM, a=0.2 * flare)
    ident(fr)
    return dict(bloom=1.05)


# =========================================================================== #
# 16. Отец у клетки: чинит трещину — «Ясь?.. Тебе нельзя сюда»
# =========================================================================== #
CRACK = (HALL_CAGE[0] + 150 * HALL_S * 0.55, HALL_CAGE[1] + 210 * HALL_S * 0.72)


def chain_to(fr, p0, p1, n=12, col=hexc("4a4048")):
    c = fr.ctx
    for q in range(n):
        u = q / (n - 1)
        x = lerp(p0[0], p1[0], u)
        y = lerp(p0[1], p1[1], u) + 40 * math.sin(math.pi * u)
        c.new_path()
        ellipse(c, x, y, 11, 16, 0.7 if q % 2 else -0.2)
        c.set_line_width(6)
        src(c, INK)
        c.stroke_preserve()
        c.set_line_width(3.5)
        src(c, col)
        c.stroke()


def hot_rod(fr, x0, y0, x1, y1, T, k=1.0):
    c, e = fr.ctx, fr.ectx
    c.new_path()
    c.move_to(x0, y0)
    c.line_to(x1, y1)
    c.set_line_width(9)
    src(c, INK)
    c.stroke_preserve()
    c.set_line_width(5)
    src(c, hexc("8a8a96"))
    c.stroke()
    glow(e, x1, y1, 30, (1.0, 0.75, 0.4), a=0.9 * k)
    glow(e, x1, y1, 90, (1.0, 0.5, 0.2), a=0.4 * k)
    for q in range(6):
        ph = (T * 2.2 + rnd(q, 5)) % 1.0
        circle(e, x1 + (rnd(q, 6) - 0.5) * 60 * ph, y1 - 50 * ph + 30 * ph * ph, 2.2)
        e.set_source_rgba(1, 0.8, 0.4, (1 - ph) * k)
        e.fill()


def father_pose(T, x, y, s, lid=None, look=0.0, **kw):
    f = talk_face(T, lid, k=0.75, worry=0.85, brow_l=0.55, brow_r=0.55, pupil=0.8, **kw)
    p = Pose(x=x, y=y, s=s, turn=-0.55, head_turn=lerp(-0.5, 0.45, look), head_look=-0.05, t=T, light=0.45,
             light_flicker=0.8, face=f, seed=42)
    idle(p, T, 42, 0.6)
    return p


def s16(fr, t, T):
    cam = Cam(330, -640, 1.35)
    hall(fr, cam, T, crack=1.0, patch=0.8, beam=1.0)
    cam.apply(fr)
    look = smooth(remap(T, 70.0, 70.6))
    pf = father_pose(T, 400, -150, 1.0, "11", look=look, gaze_x=lerp(-0.6, 0.7, look), gaze_y=lerp(-0.2, 0.0, look),
                     tear=0.2)
    pf.lean = 0.1
    tip = (CRACK[0] + 10, CRACK[1] + 10)
    work = 1 - look
    pf.hand_r_target = ((tip[0] + 80 - pf.x) / pf.s, (tip[1] + 50 - pf.y) / pf.s)
    pf.hand_r = "grip"
    FATHER.draw(fr, pf)
    hx, hy = pf.x + pf.hand_r_target[0] * pf.s, pf.y + pf.hand_r_target[1] * pf.s
    hot_rod(fr, hx, hy, tip[0], tip[1], T, k=0.4 + 0.6 * work)
    # кандалы на щиколотке
    j = solve(pf, FATHER.dims)
    ax, ay = pf.x + j.an_n[0] * pf.s, pf.y + j.an_n[1] * pf.s
    chain_to(fr, (ax, ay), (180, -120), n=12)
    ident(fr)
    fr.add_light(-300, 300, 1300, (1.0, 0.6, 0.3), k=0.6)
    return dict(bloom=1.0)


# =========================================================================== #
# 17. «Чини, стеклодув. Это твоя клетка»
# =========================================================================== #
def s17(fr, t, T):
    cam = Cam(120, -600, 0.86 + 0.02 * t)
    hall(fr, cam, T, crack=1.0, patch=0.5, beam=1.0)
    cam.apply(fr)
    pf = father_pose(T, 420, -150, 1.0, None, look=0.0, gaze_x=-0.2, gaze_y=0.6, tear=0.4)
    pf.head_look = -0.3
    pf.head_turn = -0.2
    pf.arm_r = (0.2, 0.4)
    FATHER.draw(fr, pf)
    pg = Pose(x=-180, y=240, s=1.3, turn=0.55, head_turn=0.45, head_look=-0.1, t=T, seed=2)
    idle(pg, T, 2, 0.4)
    point = ease_io(remap(T, 76.6, 77.2))
    tip = (lerp(-20, CRACK[0] - 20, point), lerp(-700, CRACK[1] + 10, point))
    gas_holding_pole(fr, GAS[2], pg, tip, back_len=520)
    mask_breath(fr, GAS[2], pg, T, "12")
    ident(fr)
    fr.add_light(-100, 300, 1400, (1.0, 0.6, 0.3), k=0.55)
    return dict(bloom=1.0)


# =========================================================================== #
# 18. Яся: «Его клетка?..»
# =========================================================================== #
def s18(fr, t, T):
    night_backdrop(fr, top=hexc("1a0f0c"), bot=hexc("2a1810"))
    bokeh(fr, T, n=12, seed=88, k=0.8)
    f = Face(open_l=1.2, open_r=1.2, worry=0.85, brow_l=0.85, brow_r=0.85, pupil=0.65, mouth_open=0.1,
             mouth_wide=-0.4, tremble=0.7, gaze_x=-0.4, gaze_y=0.05, tear=0.5 + 0.3 * smooth(t / 2.6))
    face_blink(f, T, 29, 0.4)
    p = Pose(x=580, y=2950, s=4.4, turn=-0.3, head_turn=-0.32, head_look=0.0, t=T, fake=True, light=0.9,
             light_col=FAKE, light_flicker=1.0, face=f, seed=118, wind=0.0)
    idle(p, T, 118, 1.2)
    cam = Cam(540, 960, 1.0 + 0.04 * t)
    cam.apply(fr)
    YAS.draw(fr, p)
    ident(fr)
    c = fr.ctx
    c.new_path()
    c.rectangle(-20, -20, 170, H + 40)
    c.set_source(linear(0, 0, 170, 0, [(0, hexc("0c0a10")), (1, hexc("2a2232"))]))
    c.fill()
    fr.add_light(-200, 800, 1300, (1.0, 0.6, 0.3), k=0.6)
    return dict(bloom=0.95)


# =========================================================================== #
# 19. Отец: «Я выдул её. Тридцать лет назад»
# =========================================================================== #
def s19(fr, t, T):
    night_backdrop(fr, top=hexc("1a0f0c"), bot=hexc("24140e"))
    bokeh(fr, T, n=12, seed=89, k=0.9)
    lift = smooth(remap(T, 83.4, 84.2))
    f = talk_face(T, "14", k=0.8, worry=0.95, brow_l=0.6, brow_r=0.6, pupil=0.8, gaze_x=lerp(-0.2, 0.4, lift),
                  gaze_y=lerp(0.6, 0.05, lift), tear=0.5, smile=-0.3)
    p = Pose(x=560, y=2820, s=2.75, turn=-0.3, head_turn=lerp(-0.25, 0.2, lift), head_look=lerp(-0.3, -0.05, lift),
             t=T, light=0.45, light_flicker=0.9, face=f, seed=42)
    idle(p, T, 42)
    p.head_tilt -= 0.06
    cam = Cam(560, 1130 - 6 * t, 1.0 + 0.02 * t)
    cam.apply(fr)
    FATHER.draw(fr, p)
    ident(fr)
    fr.add_light(-200, 1000, 1400, (1.0, 0.58, 0.28), k=0.7)
    fr.add_light(1200, 600, 1000, (0.4, 0.5, 0.8), k=0.2)
    return dict(bloom=0.9)


# =========================================================================== #
# 20. Клеймо мастера на латунном поясе клетки
# =========================================================================== #
def s20(fr, t, T):
    cam = Cam(540, 960, 1.12 - 0.04 * t)
    cam.apply(fr)
    maker_plate(fr, T, glint=remap(t, 0.3, 2.4), reveal=1.0)
    ident(fr)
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
        light_chain(fr, [(W / 2, H * 0.34 + 125), (W / 2, H * 0.47)], T, k=0.5 * a0, link=18, width=0.5)
    fx.embers(c, e, T, W / 2, H * 0.75, n=40, spread=900, rise=900, seed=40, col=(1, 0.6, 0.3), k=0.8, life=5)
    a1 = smooth(remap(t, 0.6, 1.8))
    title_word(fr, "ПОСЛЕДНИЙ", W / 2, H * 0.52, 124, a1, spacing=16, col=(1.0, 0.84, 0.55), glow_k=1.6)
    title_word(fr, "СВЕТ", W / 2, H * 0.52 + 160, 190, a1, spacing=36, col=(1.0, 0.8, 0.5), glow_k=1.8)
    a2 = smooth(remap(t, 2.0, 2.8))
    title_word(fr, "ЧАСТЬ 4  ·  СЕРДЦЕ ЛАМПАДЫ", W / 2, H * 0.52 + 270, 46, a2, col=(0.95, 0.9, 0.85), spacing=5,
               glow_k=0.5)
    a3 = smooth(remap(t, 3.4, 4.2))
    title_word(fr, "продолжение следует…", W / 2, H * 0.88, 46, a3, col=(0.85, 0.8, 0.75), spacing=3, glow_k=0.4)
    fade = 1 - smooth(remap(t, 5.2, 5.8))
    return dict(bloom=1.0, fade=fade, vignette=True)


SHOTS = [
    Shot("01_wall", 0.0, 7.0, s01, ambient=(0.4, 0.42, 0.58), fade_in=0.4),
    Shot("02_enter", 7.0, 10.6, s02, ambient=(0.4, 0.42, 0.58)),
    Shot("03_tunnel", 10.6, 14.0, s03, ambient=(0.1, 0.11, 0.17)),
    Shot("04_city", 14.0, 18.6, s04, ambient=(0.2, 0.22, 0.36)),
    Shot("05_hide", 18.6, 21.8, s05, ambient=(0.2, 0.22, 0.36)),
    Shot("06_tower", 21.8, 25.0, s06, ambient=(0.26, 0.26, 0.4)),
    Shot("07_stairs", 25.0, 30.0, s07, ambient=(0.34, 0.32, 0.42)),
    Shot("08_hall", 30.0, 34.6, s08, ambient=(0.36, 0.3, 0.34)),
    Shot("09_moths", 34.6, 38.8, s09, ambient=(0.4, 0.32, 0.3)),
    Shot("10_chain", 38.8, 43.6, s10, ambient=(0.36, 0.3, 0.34)),
    Shot("11_sun", 43.6, 48.6, s11, ambient=(0.3, 0.3, 0.42)),
    Shot("12_feed", 48.6, 53.2, s12, ambient=(0.36, 0.3, 0.34)),
    Shot("13_shutter", 53.2, 60.2, s13, ambient=(0.36, 0.34, 0.4)),
    Shot("14_thread", 60.2, 64.4, s14, ambient=(0.34, 0.3, 0.34)),
    Shot("15_puppets", 64.4, 69.8, s15, ambient=(0.34, 0.3, 0.34)),
    Shot("16_father", 69.8, 73.6, s16, ambient=(0.36, 0.3, 0.32)),
    Shot("17_order", 73.6, 78.8, s17, ambient=(0.36, 0.3, 0.32)),
    Shot("18_yasya", 78.8, 81.4, s18, ambient=(0.26, 0.24, 0.3)),
    Shot("19_confess", 81.4, 86.4, s19, ambient=(0.24, 0.2, 0.24)),
    Shot("20_plate", 86.4, 89.2, s20, ambient=(0.4, 0.34, 0.34), fade_out=0.3),
    Shot("21_title", 89.2, 95.0, s21, ambient=(0.3, 0.3, 0.4)),
]


def shot_at(T):
    fr_t[0] = T
    for s in SHOTS:
        if s.t0 <= T < s.t1:
            return s
    return SHOTS[-1]
