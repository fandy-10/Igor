"""
«ПОСЛЕДНИЙ СВЕТ». Часть 1 — «Погасшая». Раскадровка (22 плана, ~95 с).
Каждый план: функция draw(fr, t, T) -> dict пост-эффектов. t — локальное время плана, T — глобальное.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cairo

import fx
from bg import CityPanorama, Cam, Street, dead_sun, ident, sky, ash_clouds
from bg2 import WallView, Workshop, bell_tower, gate
from core import shade as shade_
from core import (H, INK, TAU, W, alpha, circle, clamp, ease_io, ease_in, ease_out, ellipse, fbm1, glow, hexc, lerp,
                  linear, noise1, pulse, radial, remap, rnd, saved, smooth, smoother, src, text_path, win)
from parts import hand_skin
from people import Adult, Father, Gasitel, extinguished, townsfolk
from rig import Face, Pose, blink, idle, saccade, walk
from timeline import LINES, speak
from yasya import Yasya

YAS = Yasya()
FATHER = Father()
GAS = [Gasitel(seed=i) for i in range(3)]
CITY = CityPanorama()
STREET = Street(seed=3)
STREET2 = Street(seed=8, lit=0.38)
SHOP = Workshop()
WALL = WallView()

GOLD = (1.0, 0.78, 0.42)
EXT = [extinguished(i) for i in range(8)]
FAKE = (1.0, 0.52, 0.2)


@dataclass
class Shot:
    name: str
    t0: float
    t1: float
    draw: callable
    ambient: tuple = (0.24, 0.27, 0.42)
    fade_in: float = 0.0
    fade_out: float = 0.0


def wind(T):
    return fx.wind_at(T, base=0.3, gust=0.45)


def bokeh(fr, t, n=14, seed=1, k=1.0, cold=False):
    """Размытые огни окон вдали (боке) — экранные координаты."""
    e = fr.ectx
    for i in range(n):
        x = rnd(i, seed) * W
        y = rnd(i, seed + 1) * H * 0.85
        r = 40 + 90 * rnd(i, seed + 2)
        a = (0.10 + 0.12 * rnd(i, seed + 3)) * k * (0.8 + 0.2 * math.sin(t * 0.5 + i))
        col = (0.6, 0.7, 1.0) if cold and i % 3 == 0 else (1.0, 0.66, 0.32)
        e.set_source(radial(x, y, r, [(0, (col[0], col[1], col[2], a)), (0.8, (col[0], col[1], col[2], a * 0.8)),
                                      (1, (col[0], col[1], col[2], 0))]))
        circle(e, x, y, r)
        e.fill()


def night_backdrop(fr, top=hexc("0c0e1c"), bot=hexc("232238")):
    c = fr.ctx
    c.save()
    c.identity_matrix()
    c.set_source(linear(0, 0, 0, H, [(0, top), (1, bot)]))
    c.paint()
    c.restore()


def face_blink(f: Face, T, seed=0, k=1.0):
    b = blink(T, seed)
    f.open_l *= lerp(1.0, b, k)
    f.open_r *= lerp(1.0, b, k)
    return f


# =========================================================================== #
# 1. Хук: искра в груди гаснет
# =========================================================================== #
def s01(fr, t, T):
    night_backdrop(fr)
    bokeh(fr, T, n=16, seed=3)
    # свет: сердцебиение -> судорожное мерцание -> гаснет
    hb = 0.12 * (pulse(t % 0.85, 0.0, 0.04, 0.18) + 0.6 * pulse(t % 0.85, 0.2, 0.04, 0.15))
    die = 2.72
    if t < 1.0:
        L = 1.0 + hb
        fl = 0.1
    elif t < die:
        u = (t - 1.0) / (die - 1.0)
        L = (1.0 - 0.45 * u) * (0.55 + 0.45 * abs(math.sin(t * 31) * math.sin(t * 13.7))) + hb * (1 - u)
        if 2.45 < t < 2.6:
            L = 1.6  # последняя вспышка
        fl = 0.6 * u
    else:
        L = 0.0
        fl = 0.0
    dead = t >= die
    fear = smooth(remap(t, 0.9, 2.4))
    shock = smooth(remap(t, die - 0.05, die + 0.25))
    f = Face(open_l=lerp(1.0, 1.08, fear) + 0.14 * shock, open_r=lerp(1.0, 1.08, fear) + 0.14 * shock,
             gaze_y=lerp(0.35, 0.85, fear), gaze_x=0.05 * math.sin(T * 5) * fear, pupil=lerp(1.0, 0.65, fear),
             worry=lerp(0.2, 1.0, fear), brow_l=lerp(0.0, 0.7, fear) + 0.2 * shock, brow_r=lerp(0.0, 0.7, fear) + 0.2 * shock,
             mouth_open=0.05 + 0.3 * shock, mouth_wide=-0.4 * shock, tremble=0.6 * fear)
    face_blink(f, T, 1, 1 - fear)
    p = Pose(x=540, y=2620, s=5.2, turn=0.12, head_turn=0.1, head_look=-0.45, t=T, wind=wind(T) * 0.6, light=L,
             light_col=GOLD, light_flicker=fl, dead=dead, seed=1, face=f)
    idle(p, T, seed=1, amount=0.6)
    if t > 2.85:
        u = ease_out((t - 2.85) / 0.45)
        p.hand_r_target = (lerp(70, 34, u), lerp(-160, -300, u))
        p.hand_r = "open"
    cam = Cam(540, 1000 + 20 * math.sin(t * 0.7), 1.0 + 0.05 * t / 3.3, shake=0.35 if t > die else 0.1, t=T)
    cam.apply(fr)
    YAS.draw(fr, p)
    # дым и искры на месте погасшего огня
    cx, cy = YAS.chest_center(__import__("rig").solve(p, YAS.dims), p)
    wx, wy = p.x + cx * p.s, p.y + cy * p.s
    if t > die - 0.05:
        k = clamp(1 - (t - die) / 0.6)
        fx.embers(fr.ctx, fr.ectx, t - die, wx, wy - 20, n=18, spread=120, rise=420, seed=4, col=(1, 0.65, 0.3), k=k, life=0.8)
        for i in range(6):
            ph = (t - die) * 0.8 + i * 0.12
            if ph > 1.2:
                continue
            px = wx + 30 * math.sin(i * 2 + ph * 3)
            py = wy - 40 - ph * 380
            r = 50 + ph * 160
            fr.ctx.set_source(radial(px, py, r, [(0, (0.6, 0.6, 0.65, 0.35 * (1 - ph / 1.2))), (1, (0.6, 0.6, 0.65, 0))]))
            circle(fr.ctx, px, py, r)
            fr.ctx.fill()
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(1, 2), density=0.6)
    fr.add_light(200, 300, 1400, (0.35, 0.42, 0.65), k=0.35)
    flash = 0.18 * pulse(t, 2.45, 0.03, 0.12)
    return dict(flash=flash, bloom=1.0)


# =========================================================================== #
# 2. Лицо: «А я… всё ещё жива»
# =========================================================================== #
def s02(fr, t, T):
    night_backdrop(fr, top=hexc("0a0c18"), bot=hexc("1a1a2c"))
    bokeh(fr, T + 3, n=12, seed=9, k=0.9, cold=True)
    f = Face(open_l=1.15, open_r=1.15, pupil=0.62, brow_l=0.7, brow_r=0.7, worry=0.9, mouth_open=0.12,
             tremble=0.8, blush=0.35)
    # сначала смотрит вниз, на грудь, потом — на нас
    u = smooth((t - 0.9) / 0.5)
    f.gaze_y = lerp(0.75, 0.05, u)
    f.gaze_x = lerp(-0.1, 0.12, u) + 0.06 * math.sin(T * 7)
    face_blink(f, T, seed=4, k=0.8)
    p = Pose(x=560, y=2950, s=4.6, turn=0.15, head_turn=0.22, head_look=lerp(-0.55, 0.0, u), t=T,
             wind=wind(T) * 0.6, dead=True, face=f, seed=2)
    idle(p, T, seed=2, amount=1.4)
    p.head_tilt += 0.04 * math.sin(T * 9) * 0.3
    cam = Cam(540, 960, 1.0 + 0.04 * t, shake=0.25, t=T, seed=3)
    cam.apply(fr)
    YAS.draw(fr, p)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(0, 1, 2), density=0.7)
    # холодный свет города сбоку и контровой
    fr.add_light(-100, 600, 1500, (0.45, 0.52, 0.8), k=0.55)
    fr.add_light(1100, 1500, 1200, (0.35, 0.4, 0.65), k=0.35)
    return dict(bloom=0.8)


# =========================================================================== #
# 3. Мир: от мёртвого солнца к городу
# =========================================================================== #
def s03(fr, t, T):
    u = ease_io(remap(t, 0.4, 5.4))
    cam = Cam(1200 + 40 * u, lerp(420, 1880, u), lerp(1.0, 0.62, u))
    cam.apply(fr)
    sky(fr, -900, 1700, t=T, x0=-600, x1=3000)
    dead_sun(fr, 1200, 420, 230, T)
    ash_clouds(fr, T, 700, 1300, x0=-600, x1=3000)
    CITY.draw(fr, cam, T)
    ident(fr)
    hz = cam.to_screen(0, 1640)[1]
    fx.fog_band(fr.ctx, T, hz - 140, hz + 180, speed=22, col=(0.55, 0.58, 0.72), alpha_k=0.5)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.9)


# =========================================================================== #
# 4. Улица: у каждого в груди горит искра
# =========================================================================== #
WALKERS = [
    # (старт x, скорость, направление, seed, масштаб, y)
    (-420, 95, 1, 2, 0.98, 70),
    (900, 80, -1, 5, 1.02, 150),
    (260, 70, 1, 0, 0.95, 40),
    (1500, 110, -1, 4, 0.92, 110),
    (-900, 120, 1, 3, 1.0, 200),
]


def draw_walkers(fr, T, t, walkers, folk_offset=0, light_mul=1.0):
    order = sorted(walkers, key=lambda w: w[5])
    for (x0, v, d, sd, sc, y) in order:
        x = x0 + d * v * t
        p = Pose(x=x, y=y, s=sc, turn=0.75 * d, head_turn=0.55 * d, t=T, wind=wind(T), speed=v, seed=sd,
                 light=0.95 * light_mul, light_col=GOLD)
        walk(p, v * t + sd * 40, stride=118, dirn=d)
        p.face.open_l = p.face.open_r = blink(T, sd)
        townsfolk(sd + folk_offset).draw(fr, p)


def s04(fr, t, T):
    u = ease_io(remap(t, 0.2, 3.2))
    lead = WALKERS[0]
    lx = lead[0] + lead[1] * t
    cam = Cam(lerp(lx + 30, 380 + 30 * t, u), lerp(-330, -560, u), lerp(1.75, 0.8, u))
    STREET.draw_sky(fr, cam, T)
    STREET.draw_far(fr, cam, T)
    STREET.draw_main(fr, cam, T)
    STREET.draw_ground(fr, cam, T)
    cam.apply(fr)
    draw_walkers(fr, T, t, WALKERS)
    # ребёнок пробегает с ярким огоньком
    cx = -300 + 260 * t
    pc = Pose(x=cx, y=260, s=0.62, turn=0.8, head_turn=0.6, t=T, speed=260, seed=11, light=1.3, light_col=(1.0, 0.85, 0.5))
    walk(pc, 260 * t, stride=90, lift=30, arm_amp=0.7)
    YAS.draw(fr, pc) if False else townsfolk(7).draw(fr, pc)
    STREET.draw_fg(fr, cam, T)
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.95)


# =========================================================================== #
# 5. «Лампада»
# =========================================================================== #
def title_word(fr, txt, x, y, size, a, col=(1.0, 0.82, 0.5), spacing=18, font="Liberation Serif", glow_k=1.0):
    c, e = fr.ctx, fr.ectx
    c.save()
    c.identity_matrix()
    c.new_path()
    text_path(c, txt, x, y, size, font=font, spacing=spacing)
    c.set_source_rgba(0.05, 0.03, 0.03, 0.6 * a)
    c.set_line_width(size * 0.12)
    c.stroke_preserve()
    c.set_source_rgba(col[0], col[1], col[2], a)
    c.fill()
    c.restore()
    e.save()
    e.identity_matrix()
    e.new_path()
    text_path(e, txt, x, y, size, font=font, spacing=spacing)
    e.set_source_rgba(col[0] * 0.6, col[1] * 0.4, col[2] * 0.2, 0.55 * a * glow_k)
    e.fill()
    e.restore()


def s05(fr, t, T):
    u = ease_io(remap(t, 0.0, 3.4))
    cam = Cam(1248, lerp(1500, 1260, u), lerp(0.72, 0.95, u))
    cam.apply(fr)
    sky(fr, -900, 1700, t=T, x0=-600, x1=3000)
    dead_sun(fr, 1200, 420, 230, T)
    ash_clouds(fr, T, 700, 1300, x0=-600, x1=3000)
    CITY.draw(fr, cam, T)
    cam.apply(fr)
    bx, by = CITY.beacon if hasattr(CITY, "beacon") else (1248, 1010)
    fx.embers(fr.ctx, fr.ectx, T, bx, by + 300, n=30, spread=900, rise=700, seed=8, col=(1, 0.7, 0.35), k=0.8, life=4)
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    a = smooth(remap(T, 20.55, 21.4))
    if a > 0:
        c = fr.ctx
        c.save()
        c.identity_matrix()
        c.set_source(linear(0, H * 0.74, 0, H, [(0, (0, 0, 0, 0)), (0.5, (0.02, 0.02, 0.05, 0.55 * a)), (1, (0.02, 0.02, 0.05, 0.7 * a))]))
        c.paint()
        c.restore()
        title_word(fr, "ЛАМПАДА", W / 2, H * 0.86, 132, a, spacing=24, col=(1.0, 0.86, 0.6))
        title_word(fr, "последний город", W / 2, H * 0.86 + 76, 44, a * 0.9, col=(0.92, 0.88, 0.82), spacing=8,
                   font="Liberation Serif", glow_k=0.4)
    return dict(bloom=0.95)


# =========================================================================== #
# 6. Старик на крыльце: искра тускнеет. Приходят Гасители.
# =========================================================================== #
OLD = Adult(old=1.0, beard="full", beard_col=hexc("c8c4c0"), hair=hexc("b8b4b0"), hat="ushanka", hat_col=hexc("4a3a30"),
            coat=hexc("5a4a3c"), coat2=hexc("7a6a5a"), coat_style="sheep", cane=True, skin=hexc("d8a888"),
            eye_col=hexc("6a7a8a"))


def old_man_pose(T, x, y, s, light, look_up=0.0, sit=True, turn=0.6):
    f = Face(open_l=0.75, open_r=0.75, worry=0.6, brow_l=0.2, brow_r=0.2, smile=-0.3)
    face_blink(f, T, 5)
    p = Pose(x=x, y=y, s=s, turn=turn, head_turn=turn * 0.8, t=T, wind=wind(T), seed=21, light=light,
             light_col=(1.0, 0.7, 0.38), light_flicker=1.0, face=f)
    if sit:
        p.bob = 140
        p.foot_l = (95, 0)
        p.foot_r = (125, 0)
        p.lean = 0.28 - 0.2 * look_up
        p.arm_l = (0.9, 0.9)
        p.arm_r = (0.8, 1.0)
    p.head_look = -0.5 + 1.1 * look_up
    idle(p, T, seed=21, amount=1.0)
    return p


def s06(fr, t, T):
    cam = Cam(120 + 20 * t, -420 + 10 * t, 1.02 + 0.03 * t)
    STREET2.draw_sky(fr, cam, T, sun_xy=(0.25, 0.1))
    STREET2.draw_far(fr, cam, T)
    STREET2.draw_main(fr, cam, T)
    STREET2.draw_ground(fr, cam, T)
    cam.apply(fr)
    look = smooth(remap(t, 3.4, 4.2))
    p = old_man_pose(T, -40, -40, 1.0, light=0.42 - 0.12 * smooth(t / 5), look_up=look)
    OLD.draw(fr, p)
    # Гасители входят справа
    for k, (x_end, sd) in enumerate(((330, 0), (560, 1))):
        tt = t - 2.7 - 0.35 * k
        if tt < -1.5:
            continue
        x = lerp(x_end + 900, x_end, ease_out(clamp(tt / 1.9), 2))
        moving = tt < 1.9
        pg = Pose(x=x, y=60 + 40 * k, s=0.98, turn=-0.75, head_turn=-0.6 - 0.2 * look, t=T, wind=wind(T), seed=sd,
                  speed=200 if moving else 0)
        if moving:
            walk(pg, x, stride=150, dirn=-1, bob_amp=4)
        else:
            idle(pg, T, sd)
        pg.arm_r = (0.55, -0.5)
        pg.head_tilt = -0.08 * look
        GAS[sd].draw(fr, pg)
    STREET2.draw_fg(fr, cam, T)
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.9)


# =========================================================================== #
# 7. Ворота: уводят за Стену
# =========================================================================== #
def back_walk(p: Pose, t, v=1.0, ph0=0.0):
    ph = (t * 0.9 * v + ph0) % 1.0
    for side, off in ((-1, 0.0), (1, 0.5)):
        q = (ph + off) % 1.0
        lift = 22 * max(0.0, math.sin(TAU * q)) ** 1.3
        if side < 0:
            p.foot_l = (-16, lift)
        else:
            p.foot_r = (16, lift)
    p.bob = 4 * math.cos(4 * math.pi * ph)
    p.arm_l = (0.15 * math.sin(TAU * ph), 0.2)
    p.arm_r = (-0.15 * math.sin(TAU * ph), 0.2)
    p.head_tilt = 0.03 * math.sin(TAU * ph)


def s07(fr, t, T):
    cam = Cam(540, 1000 - 30 * t, 0.8 + 0.02 * t)
    gate(fr, cam, T, open_k=0.55 + 0.3 * smooth(t / 2.5))
    cam.apply(fr)
    gx, gbot = 540, 1700
    figs = []
    for k, (dx, kind) in enumerate(((-210, "g0"), (0, "old"), (210, "g1"))):
        u = clamp((t + 0.6 + 0.15 * abs(dx) / 210) / 6.0)
        y = lerp(2350, gbot + 30, ease_in(u, 1.2))
        sc = lerp(0.95, 0.5, ease_in(u, 1.2))
        x = gx + dx * sc
        figs.append((y, x, sc, kind, k))
    for (y, x, sc, kind, k) in sorted(figs):
        p = Pose(x=x, y=y, s=sc, turn=0.0, t=T, back=True, seed=30 + k, wind=wind(T))
        back_walk(p, t, ph0=0.3 * k)
        if kind == "old":
            p.light = 0.32
            p.light_col = (1.0, 0.7, 0.38)
            p.light_flicker = 1.0
            OLD.draw(fr, p)
            # свет старика падает вперёд, на ворота
            fr.lctx.save()
            glow(fr.lctx, x, y - 600 * sc, 1500 * sc, (1.0, 0.7, 0.38), a=0.55 * (0.7 + 0.3 * math.sin(T * 13)))
            glow(fr.ectx, x, y - 700 * sc, 500 * sc, (1.0, 0.62, 0.3), a=0.25 * (0.7 + 0.3 * math.sin(T * 13)))
            fr.lctx.restore()
        else:
            p.arm_r = (0.25, -0.3)
            GAS[int(kind[1])].draw(fr, p, pole_target=(x + 60 * sc, y - 1500 * sc))
    ident(fr)
    fx.fog_band(fr.ctx, T, 1100, 1750, speed=-14, col=(0.45, 0.5, 0.66), alpha_k=0.45)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.9)


# =========================================================================== #
# 8. За Стеной: Погасшие. «Оттуда не возвращаются»
# =========================================================================== #
def s08(fr, t, T):
    cam = Cam(700, lerp(1250, 1180, t / 3.8), lerp(0.62, 0.7, t / 3.8))
    WALL.draw_land(fr, cam, T, sun_xy=(250, -160), sun_r=200)
    # одинокий тёплый огонёк уходит во тьму и гаснет
    cam.apply(fr)
    u = clamp(t / 3.2)
    z = lerp(0.25, 0.6, u)
    ox = 900 + 120 * u
    oy = WALL.y_of(z) - 300 * WALL.scale_of(z)
    k = (1 - smooth((t - 1.6) / 1.4)) * (0.75 + 0.25 * math.sin(T * 11))
    if k > 0:
        glow(fr.ectx, ox, oy, 120, (1, 0.7, 0.35), a=0.8 * k)
        glow(fr.ectx, ox, oy, 26, (1, 0.9, 0.7), a=1.0 * k)
        fr.lctx.save()
        glow(fr.lctx, ox, oy + 80, 600, (1, 0.7, 0.4), a=0.5 * k)
        fr.lctx.restore()
    WALL.draw_crowd(fr, cam, T, amount=0.09, approach=0.0, look=0.3 + 0.7 * smooth(remap(t, 1.8, 3.2)))
    cam.apply(fr)
    for k, (zx, zz) in enumerate(((300, 0.16), (520, 0.2), (1180, 0.14), (1420, 0.22), (820, 0.27))):
        s_ = WALL.scale_of(zz) * 1.5
        y_ = WALL.y_of(zz)
        pe = Pose(x=zx, y=y_, s=s_, turn=0.1 * (k - 2), head_turn=0.15 * (k - 2), head_tilt=0.12 * math.sin(k * 2.3), t=T,
                  seed=90 + k, dead=True, face=Face(mouth_open=0.12, pupil=0.4 + 0.6 * smooth(remap(t, 1.6 + 0.2 * k, 2.6 + 0.2 * k))))
        idle(pe, T, 90 + k, 0.5)
        pe.arm_l = (0.04, 0.1)
        pe.arm_r = (0.04, 0.1)
        EXT[k].draw(fr, pe)
    ident(fr)
    fx.fog_band(fr.ctx, T, cam.to_screen(0, 900)[1] - 60, cam.to_screen(0, 1500)[1], speed=18, col=(0.45, 0.5, 0.66),
                alpha_k=0.55)
    WALL.draw_parapet(fr, cam, T, y=2380)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T) * 1.3)
    return dict(bloom=0.9)


# =========================================================================== #
# 9. Мастерская: отец видит погасшую грудь дочери
# =========================================================================== #
def father_face(T, talk_lid="06", worry=0.9):
    f = Face(open_l=1.0, open_r=1.0, worry=worry, brow_l=0.45, brow_r=0.45, pupil=0.8)
    m = speak(talk_lid, T)
    f.mouth_open = clamp(m * 0.75)
    f.mouth_wide = -0.2 + 0.4 * math.sin(T * 9)
    face_blink(f, T, 7)
    return f


def s09a(fr, t, T):
    cam = Cam(760, 1420, 0.8)
    SHOP.draw(fr, cam, T)
    cam.apply(fr)
    turn = lerp(-0.85, 0.55, ease_io(remap(t, 0.15, 0.85)))
    f = father_face(T, worry=lerp(0.0, 0.9, smooth(remap(t, 0.5, 1.0))))
    f.open_l = f.open_r = lerp(1.0, 1.15, smooth(remap(t, 0.5, 0.9)))
    pf = Pose(x=470, y=2000, s=1.18, turn=turn, head_turn=turn, t=T, light=0.55, light_flicker=0.5, face=f, seed=40)
    idle(pf, T, 40)
    pf.arm_l = (lerp(0.9, 0.3, smooth(t)), lerp(0.7, 0.3, smooth(t)))
    pf.arm_r = (lerp(0.6, 0.4, smooth(t)), 0.4)
    FATHER.draw(fr, pf)
    fy = Face(open_l=1.0, open_r=1.0, worry=0.9, brow_l=0.6, brow_r=0.6, pupil=0.7, tremble=0.5, gaze_x=-0.6)
    face_blink(fy, T, 3)
    py = Pose(x=1080, y=2050, s=1.18, turn=-0.5, head_turn=-0.55, t=T, dead=True, face=fy, seed=41)
    idle(py, T, 41)
    py.arm_l = (0.1, 0.4)
    py.arm_r = (0.3, 0.9)
    YAS.draw(fr, py)
    return dict(bloom=0.9)


def s09b(fr, t, T):
    cam = Cam(560, 1130 - 6 * t, 1.0 + 0.012 * t, shake=0.12, t=T)
    SHOP.draw(fr, Cam(cam.cx + 120, cam.cy + 380, 1.6), T)
    # задний план мастерской размыт — затемняющая вуаль
    c = fr.ctx
    c.save()
    c.identity_matrix()
    c.set_source_rgba(0.06, 0.04, 0.05, 0.45)
    c.paint()
    c.restore()
    cam.apply(fr)
    f = father_face(T)
    f.gaze_x = -0.25 + 0.05 * math.sin(T * 3)
    f.gaze_y = 0.15
    pf = Pose(x=600, y=3020, s=2.75, turn=-0.32, head_turn=-0.38, t=T, light=0.5, light_flicker=0.6, face=f, seed=42)
    idle(pf, T, 42)
    pf.head_tilt -= 0.06
    pf.lean = 0.08
    FATHER.draw(fr, pf)
    # тёплый свет печи слева и холодный из окна справа
    fr.add_light(-200, 1100, 1300, (1.0, 0.55, 0.25), k=0.7)
    fr.add_light(1200, 600, 1000, (0.4, 0.5, 0.8), k=0.35)
    return dict(bloom=0.85)


# =========================================================================== #
# 10. Ночь у печи: отец выдувает «фальшивое сердце»
# =========================================================================== #
def s10(fr, t, T):
    cam = Cam(500, 1500 - 10 * t, 1.22 + 0.03 * t)
    SHOP.draw(fr, cam, T, fire=1.15)
    cam.apply(fr)
    f = Face(open_l=0.55, open_r=0.55, worry=0.4, brow_l=-0.2, brow_r=-0.2, angry=0.3, mouth_open=0.0, gaze_x=-0.6,
             gaze_y=0.2)
    face_blink(f, T, 9, 0.5)
    pf = Pose(x=820, y=2000, s=1.22, turn=-0.95, head_turn=-0.95, t=T, light=0.5, light_flicker=0.5, face=f, seed=43,
              lean=0.12)
    idle(pf, T, 43)
    # руки держат трубку у губ
    j_tmp = __import__("rig").solve(pf, FATHER.dims)
    hx, hy = j_tmp.head
    mouth = (hx - 70, hy + 60)
    pf.hand_l_target = (mouth[0] - 140, mouth[1] + 40)
    pf.hand_r_target = (mouth[0] - 330, mouth[1] + 70)
    pf.hand_l = "grip"
    pf.hand_r = "grip"
    FATHER.draw(fr, pf)
    # выдувальная трубка и раскалённый пузырь стекла
    sx, sy = pf.x + mouth[0] * pf.s, pf.y + mouth[1] * pf.s
    ex, ey = sx - 430, sy + 210
    c, e = fr.ctx, fr.ectx
    c.new_path()
    c.move_to(sx, sy)
    c.line_to(ex, ey)
    c.set_line_width(14)
    src(c, INK)
    c.stroke_preserve()
    c.set_line_width(8)
    src(c, hexc("8a8a94"))
    c.stroke()
    grow = 0.4 + 0.6 * smooth(remap(t, 0.8, 3.8)) + 0.03 * math.sin(T * 5)
    r = 70 * grow
    bx, by = ex - r * 0.8, ey + r * 0.3
    c.new_path()
    ellipse(c, bx, by, r * 1.05, r)
    c.set_source(radial(bx - r * 0.2, by - r * 0.2, r * 1.2, [(0, (1, 1, 0.85, 1)), (0.5, (1, 0.75, 0.3, 1)), (1, (0.9, 0.35, 0.1, 1))]))
    c.fill()
    glow(e, bx, by, r * 4, (1, 0.6, 0.25), a=0.7)
    glow(e, bx, by, r * 1.2, (1, 0.95, 0.75), a=0.8)
    fr.lctx.save()
    glow(fr.lctx, bx, by, 900, (1, 0.6, 0.3), a=0.55)
    fr.lctx.restore()
    fx.embers(c, e, T, bx, by, n=10, spread=60, rise=260, seed=12, col=(1, 0.7, 0.3), k=0.9, life=1.6)
    # щёки надуваются в такт выдоху
    return dict(bloom=1.0)


# =========================================================================== #
# 11. Макро: ладони вставляют стеклянное сердце в окошко
# =========================================================================== #
def glass_heart(fr, x, y, r, T, lit=1.0):
    c, e = fr.ctx, fr.ectx
    c.new_path()
    circle(c, x, y, r)
    c.set_source(radial(x - r * 0.3, y - r * 0.3, r * 1.3, [(0, (0.95, 0.9, 0.8, 0.35)), (1, (0.6, 0.5, 0.4, 0.55))]))
    c.fill_preserve()
    c.set_source_rgba(0.1, 0.06, 0.05, 0.9)
    c.set_line_width(r * 0.05)
    c.stroke()
    # горлышко
    c.new_path()
    c.rectangle(x - r * 0.2, y - r * 1.2, r * 0.4, r * 0.3)
    c.set_source_rgba(0.8, 0.75, 0.6, 0.6)
    c.fill()
    # огонёк
    fl = 0.8 + 0.2 * math.sin(T * 19) * math.sin(T * 7)
    h = r * 0.9 * fl * lit
    c.new_path()
    c.move_to(x, y + r * 0.35)
    c.curve_to(x + r * 0.32, y + r * 0.1, x + r * 0.15, y - h * 0.4, x + r * 0.02 * math.sin(T * 9), y - h * 0.75)
    c.curve_to(x - r * 0.15, y - h * 0.4, x - r * 0.32, y + r * 0.1, x, y + r * 0.35)
    c.set_source(linear(0, y + r * 0.35, 0, y - h * 0.75, [(0, (1, 0.95, 0.75, lit)), (1, (1, 0.5, 0.15, lit))]))
    c.fill()
    glow(e, x, y, r * 3.2, FAKE, a=0.6 * lit * fl)
    glow(e, x, y, r * 0.9, (1, 0.9, 0.6), a=0.8 * lit)
    # блик на стекле
    ellipse(c, x - r * 0.45, y - r * 0.4, r * 0.18, r * 0.09, -0.7)
    c.set_source_rgba(1, 1, 1, 0.8)
    c.fill()
    ellipse(e, x - r * 0.45, y - r * 0.4, r * 0.18, r * 0.09, -0.7)
    e.set_source_rgba(1, 0.9, 0.8, 0.35)
    e.fill()
    fr.lctx.save()
    glow(fr.lctx, x, y, r * 14, FAKE, a=0.7 * lit * fl)
    fr.lctx.restore()


def s11(fr, t, T):
    night_backdrop(fr, top=hexc("120c0c"), bot=hexc("24160f"))
    click = 2.65
    inserted = t >= click
    after = smooth(remap(t, click, click + 0.4))
    f = Face(open_l=1.0 + 0.15 * after, open_r=1.0 + 0.15 * after, gaze_y=lerp(0.85, 0.25, after), gaze_x=0.05,
             worry=0.75, brow_l=0.3 + 0.4 * after, brow_r=0.3 + 0.4 * after, pupil=lerp(0.85, 0.7, after),
             mouth_open=0.06 + 0.12 * after, tremble=0.4)
    face_blink(f, T, 3)
    p = Pose(x=540, y=2850, s=4.6, turn=0.05, head_turn=0.0, head_look=lerp(-0.5, -0.15, after), t=T,
             dead=not inserted, fake=inserted, light=1.0 if inserted else 0.0, light_col=FAKE,
             light_flicker=1.0 if inserted else 0.0, seed=1, face=f)
    idle(p, T, 1, amount=0.6)
    cam = Cam(540, 1250 + 30 * smooth(t / 4.4), 1.0 + 0.04 * t, shake=0.2 if inserted and t < click + 0.3 else 0.05, t=T)
    cam.apply(fr)
    YAS.draw(fr, p)
    from rig import solve
    cx, cy = YAS.chest_center(solve(p, YAS.dims), p)
    wx, wy = p.x + cx * p.s, p.y + cy * p.s
    # ладони отца
    u = ease_io(remap(t, 0.2, click))
    hx = lerp(wx + 80, wx, u)
    hy = lerp(wy + 620, wy, u)
    if not inserted or t < click + 0.9:
        k = 1.0 if not inserted else 1 - smooth((t - click - 0.2) / 0.7)
        # стеклянный шар
        if not inserted:
            glass_heart(fr, hx, hy, 105, T, lit=1.0)
        # руки
        if k > 0:
            ox = (1 - k) * 500
            for sgn_, col_, sd_ in ((-1, hexc("d9a27c"), 5), (1, hexc("cf9873"), 6)):
                bx_, by_ = hx + sgn_ * (190 + ox), hy + 170 + ox * 0.5
                # предплечье с закатанным рукавом
                fr.ctx.new_path()
                from core import poly, tube, ink
                poly(fr.ctx, tube([(bx_ + sgn_ * 260, by_ + 520), (bx_ + sgn_ * 30, by_ + 40)], [230, 190], caps=True))
                ink(fr.ctx, shade_(col_, 0.92), lw=1.0, seed=sd_ + 20)
                poly(fr.ctx, tube([(bx_ + sgn_ * 340, by_ + 760), (bx_ + sgn_ * 250, by_ + 520)], [300, 280], caps=True))
                ink(fr.ctx, hexc("4e627c"), lw=1.0, seed=sd_ + 30)
                hand_skin(fr.ctx, bx_, by_, sgn_ * 2.67, 165, col_,
                          kind="pinch", seed=sd_, thumb_side=-sgn_, scars=sgn_ < 0)
    fr.add_light(wx - 700, wy - 400, 1400, (1.0, 0.5, 0.25), k=0.35)
    flash = 0.3 * pulse(t, click, 0.02, 0.2)
    return dict(bloom=1.05, flash=flash)


# =========================================================================== #
# 12. «За ложный свет — Стена. Для нас обоих»
# =========================================================================== #
def s12(fr, t, T):
    cam = Cam(560, 1180, 1.0 + 0.015 * t, shake=0.1, t=T)
    SHOP.draw(fr, Cam(cam.cx + 200, cam.cy + 300, 1.5), T, fire=0.7)
    c = fr.ctx
    c.save()
    c.identity_matrix()
    c.set_source_rgba(0.05, 0.03, 0.04, 0.5)
    c.paint()
    c.restore()
    cam.apply(fr)
    look_down = smooth(remap(t, 0.3, 0.9)) * (1 - smooth(remap(t, 2.0, 2.6)))
    f = Face(open_l=1.05, open_r=1.05, worry=1.0, brow_l=0.6, brow_r=0.6, pupil=0.7, tremble=0.6, mouth_open=0.05,
             gaze_y=lerp(0.0, 0.8, look_down), gaze_x=0.1)
    face_blink(f, T, 6)
    p = Pose(x=540, y=2620, s=3.0, turn=0.2, head_turn=0.25, head_look=-0.5 * look_down, t=T, fake=True, light=1.0,
             light_col=FAKE, light_flicker=1.0, face=f, seed=50)
    idle(p, T, 50, 1.2)
    YAS.draw(fr, p)
    # рука отца на плече
    from rig import solve
    j = solve(p, YAS.dims)
    sx, sy = p.x + j.sh_f[0] * p.s, p.y + j.sh_f[1] * p.s
    from core import poly, tube, ink
    fr.ctx.new_path()
    poly(fr.ctx, tube([(sx + 50, sy - 40), (sx + 300, sy - 260)], [84, 96], caps=True))
    ink(fr.ctx, hexc("9a6a52"), lw=1.0, seed=9)
    fr.ctx.set_source_rgba(0.3, 0.18, 0.14, 0.7)
    fr.ctx.set_line_width(2)
    for q in range(8):
        qx, qy = sx + 80 + q * 26, sy - 70 - q * 22
        fr.ctx.move_to(qx, qy)
        fr.ctx.line_to(qx + 8, qy + 10)
    fr.ctx.stroke()
    fr.ctx.new_path()
    poly(fr.ctx, tube([(sx + 280, sy - 240), (sx + 330, sy - 290)], [112, 116], caps=True))
    ink(fr.ctx, hexc("4e627c"), lw=1.0, seed=11)
    fr.ctx.new_path()
    poly(fr.ctx, tube([(sx + 320, sy - 280), (W + 300, sy - 720)], [150, 170], caps=True))
    ink(fr.ctx, hexc("2e3a4a"), lw=1.0, seed=10)
    hand_skin(fr.ctx, sx + 20, sy + 10, 2.2, 82, hexc("b8805e"), kind="relaxed", seed=8, thumb_side=1, scars=True)
    return dict(bloom=0.95)


# =========================================================================== #
# 13. Улица: настоящий свет ровный, а мой дрожал
# =========================================================================== #
WALK2 = [
    (-500, 100, 1, 1, 0.97, 230),
    (1300, 85, -1, 6, 1.0, 40),
    (2100, 95, -1, 2, 0.95, 160),
    (-1200, 90, 1, 4, 1.02, 30),
]


def yas_walk_pose(T, x, dist, y=120, s=1.0, speed=120, fake=True, face=None, stop=0.0):
    f = face or Face(open_l=1.0, open_r=1.0, worry=0.7, brow_l=0.3, brow_r=0.3, pupil=0.85)
    sx, sy = saccade(T, 5, 0.5)
    f.gaze_x = 0.4 + sx
    f.gaze_y = sy * 0.5
    face_blink(f, T, 5)
    p = Pose(x=x, y=y, s=s, turn=0.75, head_turn=0.55, t=T, wind=wind(T), speed=speed * (1 - stop), seed=60,
             fake=fake, light=1.0, light_col=FAKE, light_flicker=1.0, face=f)
    walk(p, dist, stride=112, weight=1 - stop)
    return p


def s13(fr, t, T):
    v = 120
    x = 100 + v * t
    cam = Cam(x + 140, -600, 0.78)
    STREET2.draw_sky(fr, cam, T, sun_xy=(0.8, 0.08))
    STREET2.draw_far(fr, cam, T)
    STREET2.draw_main(fr, cam, T)
    STREET2.draw_ground(fr, cam, T)
    cam.apply(fr)
    walkers = [w for w in WALK2]
    draw_walkers(fr, T, t, walkers[:2], folk_offset=3)
    p = yas_walk_pose(T, x, v * t)
    YAS.draw(fr, p)
    draw_walkers(fr, T, t, walkers[2:], folk_offset=3)
    # ребёнок замер и смотрит, тычет пальцем
    kx = 1150
    pk = Pose(x=kx, y=330, s=0.62, turn=-0.6, head_turn=-0.6 + 0.3 * smooth(remap(x, kx - 600, kx + 200)), t=T, seed=12,
              light=1.2, light_col=(1.0, 0.85, 0.5))
    pk.arm_r = (lerp(0.1, 1.6, smooth(remap(t, 2.4, 2.9))), 0.1)
    pk.hand_r = "open"
    idle(pk, T, 12)
    townsfolk(9).draw(fr, pk)
    STREET2.draw_fg(fr, cam, T)
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.95)


# =========================================================================== #
# 14. Шест с колпаком преграждает путь. «Стоять».
# =========================================================================== #
def s14(fr, t, T):
    v = 120
    stop_t = 0.25
    dist = v * min(t, stop_t) + v * 0.3 * (1 - math.exp(-(max(0, t - stop_t)) / 0.15)) * 0.4
    x = 1100 + dist
    stop = smooth(remap(t, stop_t, stop_t + 0.25))
    cam = Cam(x + 120, -560, 0.95 + 0.05 * t, shake=0.3 * pulse(t, 0.22, 0.02, 0.3), t=T)
    STREET2.draw_sky(fr, cam, T, sun_xy=(0.8, 0.08))
    STREET2.draw_far(fr, cam, T)
    STREET2.draw_main(fr, cam, T)
    STREET2.draw_ground(fr, cam, T)
    cam.apply(fr)
    f = Face(open_l=lerp(1.0, 1.2, stop), open_r=lerp(1.0, 1.2, stop), worry=1.0, brow_l=0.9, brow_r=0.9,
             pupil=lerp(0.85, 0.6, stop), mouth_open=0.25 * stop, tremble=0.5)
    p = yas_walk_pose(T, x, dist + 200, face=f, stop=stop)
    p.lean = lerp(0.07, -0.08, stop)
    p.head_look = 0.5 * stop
    p.face.gaze_x = 0.6
    p.face.gaze_y = -0.6 * stop
    YAS.draw(fr, p)
    # Гаситель справа, шест падает поперёк пути
    gx = x + 560
    pg = Pose(x=gx, y=40, s=1.02, turn=-0.7, head_turn=-0.6, t=T, seed=0)
    idle(pg, T, 0)
    pg.head_tilt = -0.12
    swing = ease_out(clamp(t / 0.3), 2)
    tip = (lerp(gx + 80, x + 60, swing), lerp(-1600, -720, swing))
    pg.arm_r = (lerp(0.3, 1.3, swing), lerp(-0.3, -0.1, swing))
    GAS[0].draw(fr, pg, pole_target=tip)
    ident(fr)
    fx.snow(fr.ctx, T, cam_x=cam.cx, cam_y=cam.cy, wind=wind(T))
    return dict(bloom=0.95)


# =========================================================================== #
# 15. Маска нюхает: «От тебя пахнет копотью»
# =========================================================================== #
def s15(fr, t, T):
    night_backdrop(fr, top=hexc("0a0a14"), bot=hexc("1a1622"))
    bokeh(fr, T, n=10, seed=21, k=0.7)
    sniff = smooth(remap(T, 61.6, 62.2)) * (1 - smooth(remap(T, 63.3, 63.9)))
    m = speak("10", T)
    pg = Pose(x=600, y=2700, s=2.85, turn=-0.25, head_turn=-0.22 + 0.15 * sniff, t=T, seed=1)
    idle(pg, T, 1, 0.5)
    pg.head_tilt = -0.18 - 0.12 * sniff + 0.03 * math.sin(T * 1.7)
    pg.lean = 0.18 + 0.06 * sniff
    cam = Cam(540, 960, 1.0 + 0.05 * t + 0.03 * sniff)
    cam.apply(fr)
    GAS[1].draw(fr, pg, pole=False)
    # пар из решётки в такт словам
    from rig import solve
    j = solve(pg, GAS[1].dims)
    hx, hy = j.head
    R = GAS[1].dims["head_r"]
    gx = pg.x + (hx + math.sin(pg.head_turn) * 0.35 * R) * pg.s
    gy = pg.y + (hy + 0.55 * R) * pg.s
    for i in range(4):
        ph = (T * 1.1 + i * 0.25) % 1.0
        a = (0.15 + 0.6 * m) * (1 - ph)
        r = 30 + ph * 140
        fr.ctx.set_source(radial(gx - ph * 60, gy + 30 - ph * 160, r, [(0, (0.85, 0.88, 0.95, 0.35 * a)), (1, (0.85, 0.88, 0.95, 0))]))
        circle(fr.ctx, gx - ph * 60, gy + 30 - ph * 160, r)
        fr.ctx.fill()
    # оранжевый «фальшивый» свет Яси снизу
    fl = 0.75 + 0.25 * math.sin(T * 21) * math.sin(T * 6.3)
    ident(fr)
    fr.add_light(520, 1900, 2000, FAKE, k=0.95 * fl)
    fr.add_light(1200, 200, 1100, (0.4, 0.5, 0.8), k=0.3)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(1, 2), density=0.6)
    return dict(bloom=0.9)


# =========================================================================== #
# 16. Колпак опускается к груди
# =========================================================================== #
def s16(fr, t, T):
    night_backdrop(fr)
    bokeh(fr, T, n=12, seed=31, k=0.8)
    hb = pulse((t % 0.55), 0.0, 0.03, 0.12)
    uu = ease_io(remap(t, 0.0, 3.6))
    f = Face(open_l=1.2, open_r=1.2, pupil=0.55, worry=1.0, brow_l=0.9, brow_r=0.9, mouth_open=0.16 + 0.06 * math.sin(T * 3),
             mouth_wide=-0.3, tremble=1.0, gaze_y=lerp(-0.7, 0.7, uu), gaze_x=0.08 * math.sin(T * 6))
    face_blink(f, T, 2, 0.3)
    p = Pose(x=540, y=2700, s=4.8, turn=0.1, head_turn=0.0, head_look=lerp(0.3, -0.35, uu), t=T, fake=True,
             light=1.0 + 0.1 * hb, light_col=FAKE, light_flicker=1.0, seed=1, face=f)
    idle(p, T, 1, 1.5)
    p.breathe = (t / 0.8) % 1.0
    cam = Cam(540, 1050, 1.0 + 0.07 * t, shake=0.1 + 0.1 * hb, t=T)
    cam.apply(fr)
    YAS.draw(fr, p)
    from rig import solve
    cx, cy = YAS.chest_center(solve(p, YAS.dims), p)
    wx, wy = p.x + cx * p.s, p.y + cy * p.s
    # колпак
    u = ease_io(remap(t, 0.0, 3.6))
    bx, by = wx + 30 * (1 - u), lerp(wy - 1250, wy + 60, u)
    c, e = fr.ctx, fr.ectx
    # тень колпака на куртке
    c.set_source(radial(bx, wy, 420 * (0.4 + 0.6 * u), [(0, (0, 0, 0, 0.55 * u)), (1, (0, 0, 0, 0))]))
    circle(c, bx, wy, 420)
    c.fill()
    # шест
    c.new_path()
    c.move_to(bx + 40, by - 1400)
    c.line_to(bx, by - 120)
    c.set_line_width(46)
    src(c, INK)
    c.stroke_preserve()
    c.set_line_width(30)
    src(c, hexc("5a4030"))
    c.stroke()
    with saved(c):
        c.translate(bx, by)
        c.scale(3.6, 3.6)
        c.translate(0, -100)
        c.new_path()
        c.move_to(0, 18)
        c.curve_to(-22, 26, -30, 70, -38, 92)
        c.curve_to(-14, 100, 14, 100, 38, 92)
        c.curve_to(30, 70, 22, 26, 0, 18)
        c.close_path()
        c.set_source(linear(-38, 0, 38, 0, [(0, hexc("5a4220")), (0.35, hexc("e0b060")), (1, hexc("4a3418"))]))
        c.fill_preserve()
        c.set_source_rgba(*INK)
        c.set_line_width(2)
        c.stroke()
        c.new_path()
        ellipse(c, 0, 93, 38, 8)
        src(c, hexc("0c0a0a"))
        c.fill()
    # отражение огонька во внутренности колпака
    glow(e, bx, by - 20, 160, FAKE, a=0.25 * u)
    fr.add_light(bx - 300, by - 400, 900, (0.4, 0.5, 0.8), k=0.25)
    return dict(bloom=1.0)


# =========================================================================== #
# 17. Колокол на Стене
# =========================================================================== #
STRIKE = 69.25


def s17(fr, t, T):
    ts = T - STRIKE
    amp = 0.12 + 0.3 * smooth(remap(T, 67.6, STRIKE))
    swing = amp * math.sin(TAU * (T - STRIKE) / 2.4 + math.pi / 2)
    sh = pulse(T, STRIKE, 0.02, 0.6)
    cam = Cam(540, 760, 0.92 + 0.02 * t, shake=1.6 * sh, t=T)
    bell_tower(fr, cam, T, swing=swing, strike=sh)
    cam.apply(fr)
    # снег осыпается с балки
    if ts > 0:
        for i in range(40):
            ph = ts * (0.8 + 0.6 * rnd(i, 3))
            x = 160 + 760 * rnd(i, 4)
            y = 330 + ph * 900 + 0.5 * 900 * ph * ph
            if y > 2000:
                continue
            r = 4 + 8 * rnd(i, 5)
            circle(fr.ctx, x, y, r)
            fr.ctx.set_source_rgba(0.9, 0.92, 0.98, 0.8)
            fr.ctx.fill()
    # звуковая волна — дрожащие кольца
    if 0 < ts < 1.2:
        for k in range(3):
            r = 200 + (ts - k * 0.15) * 1400
            if r < 200:
                continue
            a = clamp(1 - (ts - k * 0.15) / 1.0) * 0.25
            fr.ectx.new_path()
            fr.ectx.arc(540, 700, r, 0, TAU)
            fr.ectx.set_source_rgba(1, 0.85, 0.6, a)
            fr.ectx.set_line_width(14)
            fr.ectx.stroke()
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T) * 1.5)
    return dict(bloom=1.0, flash=0.08 * sh)


# =========================================================================== #
# 18. Погасшие пришли к Стене. Все.
# =========================================================================== #
def s18(fr, t, T):
    u = ease_io(remap(t, 0.3, 6.8))
    cam = Cam(700, lerp(2050, 1380, u), lerp(1.05, 0.42, u))
    WALL.draw_land(fr, cam, T, sun_xy=(700, -300), sun_r=300)
    look = 0.25 + 0.75 * smooth(remap(T, 77.6, 78.6))
    WALL.draw_crowd(fr, cam, T, amount=1.0, approach=1.0, look=look)
    ident(fr)
    fx.fog_band(fr.ctx, T, cam.to_screen(0, 880)[1] - 40, cam.to_screen(0, 1700)[1], speed=24,
                col=(0.42, 0.47, 0.62), alpha_k=0.45)
    WALL.draw_parapet(fr, cam, T, y=2520)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T) * 1.4)
    return dict(bloom=1.0)


# =========================================================================== #
# 19. Все до одного смотрели на меня
# =========================================================================== #
EXT_POS = [(-260, 1880, 1.0, 0), (300, 1900, 1.02, 1), (40, 2080, 1.12, 2), (-520, 2120, 1.1, 3), (620, 2140, 1.08, 4),
           (-120, 1720, 0.82, 5), (420, 1700, 0.8, 6), (-560, 1690, 0.78, 7)]


def s19(fr, t, T):
    night_backdrop(fr, top=hexc("06070e"), bot=hexc("141826"))
    cam = Cam(40, 1260 - 15 * t, 0.9 + 0.035 * t, shake=0.08, t=T)
    cam.apply(fr)
    # туман сзади
    ident(fr)
    fx.fog_band(fr.ctx, T, 400, 1400, speed=10, col=(0.4, 0.45, 0.6), alpha_k=0.4)
    cam.apply(fr)
    for (x, y, sc, i) in sorted(EXT_POS, key=lambda a: a[1]):
        delay = 0.25 + 0.16 * ((i * 3) % 8)
        k = ease_out(clamp((t - delay) / 0.35), 3)
        away = (0.95 if i % 2 else -0.95)
        f = Face(open_l=1.0, open_r=1.0, mouth_open=0.14, pupil=0.15 + 0.85 * k)
        p = Pose(x=x, y=y, s=sc, turn=lerp(away * 0.6, 0.0, k), head_turn=lerp(away, 0.0, k), t=T, seed=70 + i,
                 head_tilt=lerp(0.3 * away, 0.08 * math.sin(i), k), face=f, dead=True)
        idle(p, T, 70 + i, 0.6)
        p.arm_l = (0.05, 0.1)
        p.arm_r = (0.05, 0.1)
        EXT[i].draw(fr, p)
    ident(fr)
    fr.add_light(540, -200, 1500, (0.45, 0.55, 0.85), k=0.55)
    fr.add_light(540, 2300, 1100, (0.3, 0.4, 0.7), k=0.35)
    fx.snow(fr.ctx, T, wind=wind(T), density=0.8)
    return dict(bloom=1.0)


# =========================================================================== #
# 20. Яся поднимает глаза к небу
# =========================================================================== #
def s20(fr, t, T):
    c = fr.ctx
    cam = Cam(540, 900, 1.0 + 0.03 * t)
    cam.apply(fr)
    sky(fr, -600, 2400, top=hexc("070815"), mid=hexc("181530"), hor=hexc("2a2034"), stars=1.0, t=T, x0=-500, x1=1600)
    dead_sun(fr, 790, 330, 170, T, halo_k=1.2)
    look = smooth(remap(t, 0.0, 0.9))
    f = Face(open_l=1.15, open_r=1.15, pupil=0.7, worry=0.7, brow_l=0.8, brow_r=0.8, mouth_open=0.18,
             gaze_x=0.45, gaze_y=-0.8 * look)
    face_blink(f, T, 2, 0.5)
    p = Pose(x=440, y=3600, s=4.4, turn=0.3, head_turn=0.35, head_look=0.9 * look, head_tilt=-0.12 * look, t=T,
             fake=True, light=1.0, light_col=FAKE, light_flicker=1.0, face=f, seed=80, wind=wind(T))
    idle(p, T, 80, 0.8)
    YAS.draw(fr, p)
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(0, 1, 2), density=0.8)
    return dict(bloom=1.0)


# =========================================================================== #
# 21. Мёртвое солнце моргнуло
# =========================================================================== #
BLINK = 86.12


def s21(fr, t, T):
    b = clamp(pulse(T, BLINK, 0.12, 0.55))
    b2 = 0.25 * clamp(pulse(T, BLINK + 0.9, 0.3, 1.2))
    cam = Cam(540, 960, 1.0 + 0.03 * t, shake=1.2 * b, t=T, seed=9)
    cam.apply(fr)
    sky(fr, -400, 2300, top=hexc("05060e"), mid=hexc("120f20"), hor=hexc("2a1a26"), stars=1.0, t=T, x0=-500, x1=1600)
    ash_clouds(fr, T, 1300, 1900, x0=-500, x1=1600, k=0.8)
    dead_sun(fr, 540, 900, 430, T, blink=b + b2, crack_k=1.4)
    # ударная волна
    ts = T - BLINK
    if 0 < ts < 1.6:
        r = 430 + ts * 1500
        a = clamp(1 - ts / 1.4) * 0.5
        fr.ectx.new_path()
        fr.ectx.arc(540, 900, r, 0, TAU)
        fr.ectx.set_source_rgba(1, 0.92, 0.8, a)
        fr.ectx.set_line_width(30 * (1 - ts / 1.6) + 4)
        fr.ectx.stroke()
    ident(fr)
    fx.snow(fr.ctx, T, wind=wind(T), layers=(0, 1), density=0.6)
    return dict(bloom=1.1, flash=0.55 * b ** 1.5)


# =========================================================================== #
# 22. Титр
# =========================================================================== #
def s22(fr, t, T):
    c = fr.ctx
    c.set_source_rgb(0.02, 0.015, 0.02)
    c.paint()
    e = fr.ectx
    # маленькое мёртвое солнце над заголовком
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
    title_word(fr, "ЧАСТЬ 1  ·  ПОГАСШАЯ", W / 2, H * 0.52 + 270, 50, a2, col=(0.95, 0.9, 0.85), spacing=6, glow_k=0.5)
    a3 = smooth(remap(t, 3.6, 4.4))
    title_word(fr, "продолжение следует…", W / 2, H * 0.88, 46, a3, col=(0.85, 0.8, 0.75), spacing=3, glow_k=0.4)
    fade = 1 - smooth(remap(t, 6.2, 6.8))
    return dict(bloom=1.0, fade=fade, vignette=True)


SHOTS = [
    Shot("01_chest", 0.0, 3.30, s01, ambient=(0.2, 0.22, 0.36)),
    Shot("02_face", 3.30, 6.40, s02, ambient=(0.16, 0.18, 0.3)),
    Shot("03_world", 6.40, 12.10, s03, ambient=(0.55, 0.55, 0.72), fade_in=0.25),
    Shot("04_street", 12.10, 18.80, s04, ambient=(0.22, 0.24, 0.38)),
    Shot("05_lampada", 18.80, 22.20, s05, ambient=(0.55, 0.55, 0.72)),
    Shot("06_oldman", 22.20, 27.40, s06, ambient=(0.2, 0.22, 0.36)),
    Shot("07_gate", 27.40, 31.80, s07, ambient=(0.42, 0.44, 0.62)),
    Shot("08_beyond", 31.80, 35.60, s08, ambient=(0.45, 0.47, 0.66), fade_out=0.3),
    Shot("09a_shop", 35.60, 37.00, s09a, ambient=(0.18, 0.16, 0.22), fade_in=0.3),
    Shot("09b_father", 37.00, 41.40, s09b, ambient=(0.16, 0.15, 0.22)),
    Shot("10_blow", 41.40, 45.60, s10, ambient=(0.14, 0.13, 0.2)),
    Shot("11_heart", 45.60, 50.00, s11, ambient=(0.16, 0.14, 0.2)),
    Shot("12_false", 50.00, 54.00, s12, ambient=(0.16, 0.15, 0.22)),
    Shot("13_walk", 54.00, 59.40, s13, ambient=(0.2, 0.22, 0.36)),
    Shot("14_stop", 59.40, 61.20, s14, ambient=(0.2, 0.22, 0.36)),
    Shot("15_mask", 61.20, 64.00, s15, ambient=(0.18, 0.2, 0.32)),
    Shot("16_snuff", 64.00, 67.60, s16, ambient=(0.16, 0.18, 0.3)),
    Shot("17_bell", 67.60, 70.80, s17, ambient=(0.3, 0.32, 0.48)),
    Shot("18_crowd", 70.80, 79.10, s18, ambient=(0.32, 0.34, 0.5)),
    Shot("19_faces", 79.10, 82.30, s19, ambient=(0.22, 0.25, 0.4)),
    Shot("20_lookup", 82.30, 84.90, s20, ambient=(0.22, 0.24, 0.38)),
    Shot("21_blink", 84.90, 88.20, s21, ambient=(0.3, 0.3, 0.42), fade_out=0.25),
    Shot("22_title", 88.20, 95.00, s22, ambient=(0.3, 0.3, 0.4)),
]


def shot_at(T):
    for s in SHOTS:
        if s.t0 <= T < s.t1:
            return s
    return SHOTS[-1]
