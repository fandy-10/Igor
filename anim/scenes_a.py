"""Эпизод 1, первая половина: хук на крышах, титр, Лампада, правило тьмы."""
from __future__ import annotations

import math

import skia

import cast
import rig
import stage as st
import sych
import world
from core import (H, P, TAU, W, Light, Rng, add, clamp, cmix, ease_in, ease_out, ellipse, fbm, glow, lerp, lin,
                  light_pool, path_spec, poly, rad, shake, smooth, smoother, spline, taper)


def _zoom(cv, z, cx=W / 2, cy=H / 2):
    cv.translate(cx, cy)
    cv.scale(z, z)
    cv.translate(-cx, -cy)


# =========================================================================== #
# 1. ХУК: «Солнце погасло двенадцать лет назад. А я только что спёр последний его кусок.»
# =========================================================================== #
HOOK_B, HOOK_C = 3.05, 5.75


def hook(cv, c):
    if c.t < HOOK_B:
        return _hook_run(cv, c, c.t)
    if c.t < HOOK_C:
        return _hook_close(cv, c, c.t - HOOK_B)
    return _hook_leap(cv, c, c.t - HOOK_C)


def _roof_row(cv, t, scroll, ridge, seg=820, depth=300, tint=(1, 1, 1), chimneys=True, seed=0, lights=None):
    k0 = int(scroll // seg) - 1
    for k in range(k0, k0 + 4):
        x0 = k * seg - scroll
        if x0 > W + 50 or x0 + seg < -50:
            continue
        kk = (k + seed) % 7
        if chimneys:
            world.chimney(cv, x0 + 520 + 60 * (kk % 3), ridge + 8, 120 + 30 * (kk % 2), t, tint=tint, seed=kk)
            if kk % 2 == 0:
                world.antenna(cv, x0 + 170, ridge + 4, 150 + 20 * (kk % 3), tint=tint)
        world.roof(cv, x0, x0 + seg - 24, ridge, t, depth_front=depth, tint=tint, seed=kk)


def _hook_run(cv, c, t):
    T = c.T
    z = 1.0 + 0.07 * smooth(t / HOOK_B)
    sx, sy = shake(T, 4.0, 9)
    cv.save()
    cv.translate(sx, sy)
    _zoom(cv, z, 470, 1100)
    st.night(cv, T, sun=(600, 560, 250), oy=0)
    st.city(cv, T, base_y=1340, scroll=t * 70, mayak_x=900, mayak_s=0.72)
    st.ash_layers(cv, T, wind=-60, fall=50, front=False)
    # дальний ряд крыш с погоней
    _roof_row(cv, T, t * 330 + 200, 1150, seg=640, depth=200, tint=(0.55, 0.55, 0.65), chimneys=True, seed=3)
    for k, (x0, ph) in enumerate(((40, 0.0), (175, 0.4))):
        cast.lamplighter(cv, x0 + 10 * math.sin(T * 2 + k), 1152, 0.36, T, st.L_LANTERN, facing=1,
                         walk=T * 1.9 + ph, seed=k * 3.1, staff_fwd=0.6)
    # основной ряд
    scroll = t * 640
    _roof_row(cv, T, scroll, 1330, seed=0)
    # Сыч
    p = rig.run(T, 1.0, carry=True, cadence=2.7)
    f = st.sface(c, "focus" if t < 0.5 else "cocky", look=(0.4, 0.0))
    j, pl = st.put_sych(cv, T, 470, 1330, 1.5, 1, p, f, st.L_ROOF, wind=(-0.5, 0), speed=420,
                        hold=st.jar_hold(T, 1.0))
    jp = pl(st.jar_pos(j))
    glow(cv, jp[0], jp[1], 340, "#ff9a3c", 0.22)
    # пыль из-под ног
    for side in (j.An, j.Af):
        q = pl(side)
        if q[1] > 1300:
            world.embers(cv, T, q[0], 1328, n=4, seed=int(T * 3) % 7, spread=30, rise=40, color="#8d8791",
                         alpha=0.4, wind=-60)
    # передний план: трубы, пролетающие мимо
    for k in range(3):
        x = (k * 900 + 300 - t * 1500) % 2700 - 300
        cv.drawPath(poly([(x, H), (x, 1560), (x + 70, 1560), (x + 70, H)]), P("#050408", 1.0, blur=6))
        cv.drawPath(poly([(x - 20, 1560), (x + 90, 1560), (x + 80, 1530), (x - 10, 1530)]), P("#050408", 1, blur=6))
    st.ash_layers(cv, T, wind=-420, fall=70, k=0.6)
    st.speed_lines(cv, T, n=14, alpha=0.12)
    cv.restore()
    return dict(bloom=0.9, contrast=1.1, sat=1.05, vignette=1.1)


def _hook_close(cv, c, t):
    T = c.T
    # фон с размытием (глубина резкости)
    pa = skia.Paint()
    pa.setImageFilter(skia.ImageFilters.Blur(9.0, 9.0))
    cv.saveLayer(None, pa)
    st.night(cv, T, sun=(260, 420, 300))
    st.city(cv, T, base_y=1500, scroll=(HOOK_B + t) * 900, mayak_x=1600, mayak_s=0.9)
    _roof_row(cv, T, (HOOK_B + t) * 1300, 1700, seed=2)
    cv.restore()
    st.speed_lines(cv, T, n=30, alpha=0.22)
    sx, sy = shake(T, 5.0, 8)
    cv.translate(sx, sy)
    # смех: голова назад
    lt = c.at("01", "кусок.") + 0.45
    laugh = smooth((c.t - lt) / 0.25) * (1 - smooth((c.t - lt - 0.9) / 0.3))
    p = rig.run(T, 0.8, carry=True, cadence=2.7)
    p.update(neck=-0.12 - 0.3 * laugh + 0.04 * math.sin(T * 30) * laugh, tilt=-0.05 - 0.12 * laugh, turn=0.55)
    stolen = c.t >= c.at("01", "спёр")
    f = st.sface(c, "grin" if (stolen or laugh > 0.2) else "cocky", look=(0.05, -0.05 + 0.2 * laugh))
    if laugh > 0.3:
        f.update(squint=0.85, mouth=max(f["mouth"], 0.6), teeth=1.0, smile=1.1)
    jar_l = Light(key=(0.55, 0.85), key_col="#ffc070", amb="#191431", rim="#ffe3bd", rim_dir=(-0.8, -0.6),
                  shade=0.55, rim_amt=1.0, key_amt=0.9)
    j, pl = st.put_sych(cv, T, 420, 1480, 4.4, 1, p, f, jar_l, wind=(-0.8, 0), speed=520, ground=False,
                        hold=st.jar_hold(T, 1.1))
    jp = pl(st.jar_pos(j))
    glow(cv, jp[0], jp[1], 620, "#ff9a3c", 0.25)
    glow(cv, jp[0], jp[1], 160, "#fff0c0", 0.25)
    world.embers(cv, T, jp[0], jp[1], n=16, seed=4, spread=120, rise=260, wind=-90)
    st.ash_layers(cv, T, wind=-700, fall=80, k=0.7)
    return dict(bloom=1.0, contrast=1.1, vignette=1.15)


def _leap_u(tc):
    if tc < 0.32:
        return 0.15 * tc / 0.32, 1.0
    if tc < 2.25:
        return 0.15 + 0.6 * (tc - 0.32) / 1.93, 0.3
    return min(1.0, 0.75 + 0.25 * (tc - 2.25) / 0.4), 1.0


def _hook_leap(cv, c, tc):
    T = c.T
    u, rate = _leap_u(tc)
    # «замедленное» время для ткани, пепла и огня
    tw = HOOK_C + (tc if tc < 0.32 else (0.32 + (min(tc, 2.25) - 0.32) * 0.3 + max(0.0, tc - 2.25)))
    z = 1.0 + 0.05 * smooth(tc / 3)
    cv.save()
    _zoom(cv, z, 540, 900)
    st.night(cv, tw, sun=(540, 760, 370), flare=0.25 * math.sin(clamp(tc / 2.3) * math.pi))
    st.city(cv, tw, base_y=1600, scroll=40, mayak_x=170, mayak_s=0.62, fog=True)
    # пропасть переулка между домами
    cv.drawRect(skia.Rect.MakeLTRB(300, 1380, 800, H), P(shader=lin((0, 1380), (0, H), [(0, "#120d18", 1),
                                                                                       (1, "#010103", 1)])))
    r = Rng(4)
    for i in range(12):
        x, y = r.u(330, 770), r.u(1500, 1900)
        cv.drawRect(skia.Rect.MakeXYWH(x, y, 10, 14), P("#ffb460", 0.5 * r.u(0.3, 1)))
    world.roof(cv, -220, 330, 1380, tw, depth_front=320, seed=5)
    world.chimney(cv, 40, 1388, 150, tw, seed=2)
    world.roof(cv, 760, 1320, 1450, tw, depth_front=320, seed=6)
    world.antenna(cv, 1010, 1454, 170)
    # Фонарщики выходят на край
    app = smooth((tc - 1.75) / 0.6)
    if app > 0:
        lon = smooth((tc - 1.95) / 0.3)
        for k, (xx, sc) in enumerate(((150, 0.62), (40, 0.56), (265, 0.5))):
            x = lerp(-160 - k * 60, xx, app)
            cast.lamplighter(cv, x, 1384, sc, tw, st.L_LANTERN, facing=1, walk=tw * 1.4 * (1 - app) + k,
                             lantern_on=lon, seed=k * 1.7, staff_fwd=0.4, point=0.0 if k else 0.6 * lon)
    # Сыч в прыжке
    k = clamp((u - 0.15) / 0.6)
    ke = smoother(k)
    s = 1.3
    stand = 1380 - 205 * s
    land = 1450 - 205 * s
    if u < 0.15:
        x = lerp(150, 265, u / 0.15)
        y = stand
    elif u < 0.75:
        x = lerp(265, 880, ke)
        y = lerp(stand, land, ke) - 470 * math.sin(math.pi * k)
    else:
        x = 880 + 20 * smooth((u - 0.75) / 0.25)
        y = land
    p = rig.leap(u)
    # после приземления — оглянуться на погоню
    look_back = smooth((tc - 2.5) / 0.3)
    p["neck"] = lerp(p["neck"], -0.15, look_back)
    f = st.sface(c, "grin" if u < 0.75 else "cocky", look=(lerp(0.3, -1.0, look_back), -0.2))
    rim_l = Light(key=(0.3, 0.6), key_col="#ff9a5a", amb="#120f22", rim="#fff1d6", rim_dir=(-0.4, -0.9),
                  shade=0.65, rim_amt=1.2, key_amt=0.35)
    j, pl = st.put_sych(cv, tw, x, y, s, 1, p, f, rim_l, wind=(-0.6, 0.6 if 0.15 < u < 0.75 else 0), speed=380,
                        ground=False, hold=st.jar_hold(tw, 1.1))
    jp = pl(st.jar_pos(j))
    glow(cv, jp[0], jp[1], 300, "#ff9a3c", 0.25)
    world.embers(cv, tw, jp[0], jp[1], n=10, seed=6, spread=40, rise=120, wind=-40)
    st.ash_layers(cv, tw, wind=-50, fall=60)
    cv.restore()
    g = dict(bloom=1.05, contrast=1.12, vignette=1.1)
    if 0.32 < tc < 2.25:
        g["sat"] = 0.85
    return g


# =========================================================================== #
# 2. ТИТР
# =========================================================================== #
def title(cv, c):
    t, T = c.t, c.T
    z = 1.0 + 0.04 * t
    cv.save()
    _zoom(cv, z, 540, 760)
    cv.drawPaint(P("#020104"))
    world.dead_sun(cv, 540, 700, 250, T, flare=lerp(1.2, 0.2, smooth(t / 1.2)))
    st.ash_layers(cv, T, wind=-30, fall=40, k=0.8)
    cv.restore()
    a = smooth(t / 0.35)
    sc = lerp(1.18, 1.0, ease_out(clamp(t / 0.5)))
    cv.save()
    _zoom(cv, sc, 540, 1250)
    st.title_text(cv, "ПОСЛЕ", 540, 1200, 168, a=a, tracking=14, glow_c="#ff9a3c", glow_r=30, glow_a=0.6,
                  shadow=16)
    st.title_text(cv, "СОЛНЦА", 540, 1370, 168, a=a, tracking=14, glow_c="#ff9a3c", glow_r=30, glow_a=0.6,
                  shadow=16)
    cv.restore()
    a2 = smooth((t - 0.45) / 0.4)
    cv.drawPath(poly([(330, 1440), (750, 1440)], closed=False), P("#ffb35c", a2 * 0.8, stroke=2))
    st.title_text(cv, "ЧАСТЬ 1  ·  ВОР СВЕТА", 540, 1520, 62, c="#ffc070", a=a2, fontname="Oswald_600SemiBold.ttf",
                  tracking=6, glow_c="#ff8a2a", glow_r=14, glow_a=0.5)
    return dict(bloom=1.1, contrast=1.1, no_caps=True, fade=smooth((t - (c.dur - 0.25)) / 0.25))


# =========================================================================== #
# 3. ЛАМПАДА: «Это Лампада — последний город, где ещё горит огонь…»
# =========================================================================== #
def city_shot(cv, c):
    t = c.t
    a_end = c.at("02", "Свет") - 0.1
    b_end = c.at("02", "Богатые") - 0.1
    c_end = c.at("02", "а") - 0.1
    if t < a_end:
        return _city_vista(cv, c, t, a_end)
    if t < b_end:
        return _city_vial(cv, c, t - a_end, b_end - a_end)
    if t < c_end:
        return _city_rich(cv, c, t - b_end, c_end - b_end)
    return _city_kopot(cv, c, t - c_end, c.dur - c_end)


def _city_vista(cv, c, t, dur):
    T = c.T
    k = smoother(clamp(t / (dur * 0.85)))
    oy = lerp(700, 0, k)
    cv.save()
    _zoom(cv, lerp(1.12, 1.0, k), 540, 900)
    st.night(cv, T, sun=(290, 300 + oy * 0.9, 175), clouds=True)
    cv.save()
    cv.translate(0, oy)
    st.city(cv, T, base_y=1650, scroll=0, mayak_x=650, mayak_s=1.0, beam=1.0)
    world.embers(cv, T, 650, 1650 - 80 - 1190, n=26, seed=2, spread=120, rise=340, wind=-20)
    world.fog_band(cv, 1600, 260, T, color="#3a2230", alpha=0.6)
    cv.restore()
    st.ash_layers(cv, T, wind=-30, fall=50)
    cv.restore()
    return dict(bloom=1.0, contrast=1.08)


def _vial(cv, x, y, ang, s, T, c="#ffb347"):
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cv.scale(s, s)
    glow(cv, 0, 0, 140, c, 0.35)
    body = path_spec([(-9, -22, "s"), (9, -22, "s"), (11, 26), (6, 32), (-6, 32), (-11, 26)])
    cv.drawPath(body, P("#c9e4ea", 0.35))
    liq = path_spec([(-9, -2, "s"), (9, 2, "s"), (10, 25), (5, 30), (-5, 30), (-10, 25)])
    cv.drawPath(liq, P(c, 0.95, shader=rad((0, 14), 22, [(0, "#fff5d0", 1), (1, c, 1)])))
    cv.drawPath(poly([(-6, -22), (6, -22), (6, -32), (-6, -32)]), P("#8a6a46"))
    cv.drawPath(spline([(-7, -16), (-8, 6), (-6, 22)], closed=False), P("#ffffff", 0.6, stroke=2))
    glow(cv, 0, 14, 40, "#fff0c0", 0.5)
    cv.restore()


def _city_vial(cv, c, t, dur):
    T = c.T
    cv.drawPaint(P(shader=lin((0, 0), (0, H), [(0, "#120a10", 1), (1, "#2a1410", 1)])))
    st.bokeh(cv, T, n=26, seed=5, r=(30, 90), alpha=0.45)
    # прилавок с флаконами (не в фокусе)
    pa = skia.Paint()
    pa.setImageFilter(skia.ImageFilters.Blur(7.0, 7.0))
    cv.saveLayer(None, pa)
    cv.drawRect(skia.Rect.MakeLTRB(0, 1320, W, H), P("#1a0f0c"))
    for i in range(9):
        _vial(cv, 80 + i * 115, 1260 + 8 * math.sin(i), 0.0, 2.0, T, "#ffb347" if i % 3 else "#7fd6ff")
    cv.restore()
    # рука в митенке подбрасывает флакон
    pal = sych.make_pal()
    ph = clamp(t / dur)
    toss = math.sin(math.pi * clamp(ph * 1.15))
    hx, hy = 470, 1180 + 40 * (1 - toss)
    shape = "open" if 0.08 < ph < 0.8 else "grip"
    cv.drawPath(taper([(hx - 120, H + 40), (hx - 60, 1500), (hx - 4, hy + 30)], [150, 135, 118]), P(pal["coat"]))
    cv.drawPath(taper([(hx - 40, 1330), (hx - 10, hy + 40)], [128, 122]), P(pal["coat_dk"]))
    cv.drawPath(poly([(hx - 62, hy + 50), (hx + 50, hy + 30)], closed=False), P(pal["lining"], 1, stroke=10))
    sych.draw_hand(cv, hx, hy, math.pi * 0.92, shape, pal, st.L_LAMP, s=6.0)
    vy = hy - 80 - 520 * toss
    _vial(cv, hx + 40, vy, T * 7.0, 3.4, T)
    glow(cv, hx + 40, vy, 400, "#ff9a3c", 0.25)
    return dict(bloom=1.1, contrast=1.1)


def _city_rich(cv, c, t, dur):
    T = c.T
    cv.save()
    _zoom(cv, 1.0 + 0.05 * t / dur, 540, 1100)
    cv.drawPaint(P(shader=lin((0, 0), (0, H), [(0, "#1a0d10", 1), (0.6, "#6a3a1c", 1), (1, "#2a160c", 1)])))
    world.dead_sun(cv, 860, 260, 120, T, rays=0.6)
    world.skyline(cv, 1250, T, seed=21, hmin=200, hmax=520, wmin=110, wmax=200, color="#2a170e", win="#ffd27a",
                  win_a=1.0)
    # золотые купола
    for i, (x, r) in enumerate(((180, 150), (520, 210), (880, 130))):
        y = 1180 - r * 0.2
        dome = path_spec([(x - r, y + r * 0.6, "s"), (x - r * 0.95, y), (x - r * 0.5, y - r * 0.75), (x, y - r * 0.95, "s"),
                          (x + r * 0.5, y - r * 0.75), (x + r * 0.95, y), (x + r, y + r * 0.6, "s")])
        cv.drawPath(dome, P(shader=lin((x - r, y - r), (x + r, y + r), [(0, "#f3cf7e", 1), (0.45, "#b07a2a", 1),
                                                                         (1, "#3a1e0a", 1)])))
        cv.drawPath(poly([(x - 4, y - r * 0.95), (x, y - r * 1.5), (x + 4, y - r * 0.95)]), P("#e8b858"))
        glow(cv, x - r * 0.3, y - r * 0.5, r * 0.8, "#fff0c0", 0.25)
        cv.drawRect(skia.Rect.MakeLTRB(x - r, y + r * 0.6, x + r, 1500), P("#2a170e"))
        for m in range(4):
            wx = x - r * 0.75 + m * r * 0.5
            cv.drawPath(spline([(wx - 14, 1360), (wx - 14, 1290), (wx, 1272), (wx + 14, 1290), (wx + 14, 1360)]),
                        P("#ffcf7a", 0.9))
    # огромная жаровня у подножия Маяка
    cv.drawRect(skia.Rect.MakeLTRB(0, 1480, W, H), P("#1a0d08"))
    bx, by = 540, 1560
    cv.drawPath(path_spec([(bx - 190, by - 40, "s"), (bx + 190, by - 40, "s"), (bx + 120, by + 60), (bx - 120, by + 60)]),
                P("#3a2412"))
    for kk in range(12):
        a = (kk - 5.5) * 0.12 + 0.1 * math.sin(T * 3 + kk)
        hgt = 140 + 60 * math.sin(T * 5 + kk * 1.3)
        p0 = (bx - 165 + kk * 30, by - 40)
        tip = (p0[0] + math.sin(a) * hgt, p0[1] - hgt)
        cv.drawPath(taper([p0, ((p0[0] + tip[0]) / 2, (p0[1] + tip[1]) / 2), tip], [40, 26, 1]), P("#ffb347", 0.95, blur=3))
    glow(cv, bx, by - 100, 700, "#ff9a3c", 0.45)
    glow(cv, bx, by - 90, 220, "#fff0c0", 0.6)
    world.embers(cv, T, bx, by - 120, n=30, seed=7, spread=240, rise=420, wind=10)
    # богачи греются (силуэты в меховых воротниках и цилиндрах)
    for i, x in enumerate((150, 280, 800, 930)):
        side = 1 if x < bx else -1
        y0 = 1700 + 20 * (i % 2)
        hh = 330
        body = path_spec([(x - 70, y0, "s"), (x - 60, y0 - hh * 0.55), (x - 46, y0 - hh * 0.8), (x + 46, y0 - hh * 0.8),
                          (x + 60, y0 - hh * 0.55), (x + 70, y0, "s")])
        cv.drawPath(body, P("#0e0806"))
        cv.drawPath(ellipse(x, y0 - hh * 0.8, 70, 26), P("#1d120c"))
        cv.drawCircle(x, y0 - hh * 0.92, 30, P("#0e0806"))
        cv.drawRect(skia.Rect.MakeLTRB(x - 26, y0 - hh * 1.22, x + 26, y0 - hh * 0.98), P("#0e0806"))
        cv.drawRect(skia.Rect.MakeLTRB(x - 40, y0 - hh * 0.99, x + 40, y0 - hh * 0.96), P("#0e0806"))
        rim = [(x + side * 66, y0 - 20), (x + side * 58, y0 - hh * 0.55), (x + side * 60, y0 - hh * 0.8),
               (x + side * 28, y0 - hh * 0.95), (x + side * 26, y0 - hh * 1.2)]
        cv.drawPath(spline(rim, closed=False), P("#ffbf6a", 0.8, stroke=4, blur=2))
        # руки к огню
        hx = x + side * 120
        cv.drawPath(taper([(x + side * 40, y0 - hh * 0.65), (hx, y0 - hh * 0.6 + 6 * math.sin(T * 2 + i))], [26, 18]),
                    P("#0e0806"))
    # стражник-Фонарщик у входа
    cast.lamplighter(cv, 60, 1720, 0.9, T, st.L_LANTERN, facing=1, seed=2.0)
    st.ash_layers(cv, T, wind=-20, fall=40, k=0.6, color="#d8b89a")
    cv.restore()
    return dict(bloom=0.8, bloom_thr=0.72, contrast=1.06, gain=(1.05, 0.97, 0.88), sat=1.08)


def _city_kopot(cv, c, t, dur):
    T = c.T
    hour = clamp(1.0 - 0.75 * t / dur - 0.2)
    end = c.word_end("02", -1)
    fl = smooth((c.t - (end - 0.9)) / 0.5)
    power = clamp(1.0 - 0.6 * fl * (0.5 + 0.5 * math.sin(T * 31) * math.sin(T * 13)))
    cv.save()
    _zoom(cv, 1.0 + 0.08 * smooth(t / dur), 560, 1150)
    cv.drawPaint(P("#05050b"))
    world.sky(cv, T, glow_y=700, warm=0.2, stars=0.5)
    world.dead_sun(cv, 540, 220, 110, T, rays=0.5)
    tint = (0.45, 0.48, 0.62)
    world.brick_wall(cv, -40, 360, 360, 1520, tint=tint, seed=3)
    world.brick_wall(cv, 760, 300, 1120, 1520, tint=tint, seed=5)
    world.skyline(cv, 900, T, seed=31, hmin=200, hmax=520, wmin=120, wmax=220, color="#0b0a12", win_a=0.25)
    world.clothesline(cv, 340, 560, 780, 520, T, wind=-0.6, tint=(0.5, 0.5, 0.6))
    world.cobbles(cv, -40, 1500, 1120, H, tint=(0.7, 0.72, 0.85), seed=2, wet=0.6)
    gx, gy = world.lamp_post(cv, 560, 1560, T, power=power, hour=hour, s=1.25)
    # толпа жмётся к свету
    r = Rng(9)
    for i in range(11):
        ang = (i / 11) * TAU
        x = 560 + math.cos(ang) * r.u(140, 300) + 60
        y = 1600 + math.sin(ang) * 50 + r.u(-10, 30)
        if 1540 < y:
            world.crowd_figure(cv, x, y, r.u(1.0, 1.35), T, seed=i, lit=min(1.0, power * 1.4), light_x=gx)
    glow(cv, gx, gy, 900, "#ff9a3c", 0.18 * power)
    world.fog_band(cv, 1540, 220, T, color="#1c1b2a", alpha=0.6)
    st.ash_layers(cv, T, wind=-35, fall=55, color="#9a98aa")
    cv.restore()
    return dict(bloom=0.95, contrast=1.08, gain=(0.88, 0.95, 1.1), sat=0.9)


# =========================================================================== #
# 4. ПРАВИЛО ТЬМЫ: «В темноте твоя тень отрывается от тебя. И она всегда голодная.»
# =========================================================================== #
def rule(cv, c):
    t, T = c.t, c.T
    t_flick = c.at("03", "Потому") - 0.4
    t_dark = c.at("03", "темноте") + 0.1
    t_free = c.at("03", "отрывается")
    t_eyes = c.at("03", "тебя.")
    t_peel = c.at("03", "И")
    t_hungry = c.at("03", "голодная.")
    t_black = t_hungry + 0.75
    if t >= t_black:
        # тьма; только глаза и улыбка тают
        cv.drawPaint(P("#000000"))
        k = 1 - smooth((t - t_black) / 0.5)
        if k > 0:
            j = rig.Joints(rig.pose(neck=0.1))
            cv.save()
            cv.translate(540, 1050)
            cv.scale(9, 9)
            cv.translate(-j.Hd[0], -j.Hd[1])
            cast.shadow_face(cv, j, T, talk=0.6, grin=1.0, eyes=1.0, alpha=k)
            cv.restore()
        return dict(bloom=1.2, no_caps=False)
    # фонарь: мигает, гаснет
    flick = smooth((t - t_flick) / 0.4)
    dead = smooth((t - t_dark) / 0.15)
    power = clamp((1 - dead) * (1 - 0.7 * flick * (0.5 + 0.5 * math.sin(T * 41) * math.sin(T * 17.3))))
    lamp = (820, 470)
    peel = smooth((t - t_peel) / 0.9)
    lunge = ease_in(clamp((t - t_hungry - 0.1) / 0.65), 2.2)
    cv.save()
    sx, sy = shake(T, 10 * lunge, 14)
    cv.translate(sx, sy)
    _zoom(cv, 1.0 + 0.06 * smooth(t / 6) + 0.25 * lunge, 520, 1100)
    # стена и мостовая
    cv.drawPaint(P("#040409"))
    wl = lerp(0.18, 1.0, power)
    tint = (wl * 1.0, wl * 0.85, wl * 0.78)
    if power < 0.99:
        tint = (lerp(0.3, tint[0], power), lerp(0.34, tint[1], power), lerp(0.52, tint[2], power))
    world.brick_wall(cv, -40, 0, 1120, 1480, tint=tint, seed=11)
    cv.drawRect(skia.Rect.MakeLTRB(-40, 1460, 1120, 1490), P("#0b0a10"))
    world.cobbles(cv, -40, 1480, 1120, H, tint=(tint[0] * 0.9, tint[1] * 0.9, tint[2]), seed=4, wet=0.5)
    if power > 0.02:
        light_pool(cv, lamp[0] - 100, 900, 900, "#ffb066", 0.35 * power, sy=1.0)
        light_pool(cv, 620, 1600, 520, "#ffb066", 0.35 * power, sy=0.3)
    # рабочий
    arrive = 2.1
    if t < arrive:
        wx = lerp(-140, 520, t / arrive)
        p = st.walk(t, cadence=0.95, amp=0.6)
    else:
        wx = 520
        p = rig.idle(t, seed=2.0, energy=0.6)
        look_up = smooth((t - t_flick) / 0.4) * (1 - smooth((t - t_dark - 0.3) / 0.4))
        p["neck"] = -0.3 * look_up
        scared = smooth((t - t_free) / 0.4)
        p["lean"] = p["lean"] - 0.15 * scared
        p["un"], p["en"], p["hand_n"] = lerp(p["un"], 0.4, scared), lerp(p["en"], 1.6, scared), "open"
        p["uf"], p["ef"] = lerp(p["uf"], 0.3, scared), lerp(p["ef"], 1.5, scared)
    look_back = smooth((t - t_eyes + 0.3) / 0.35)
    facing = -1 if look_back > 0.5 else 1
    wf = sych.face("neutral", look=(0.4, -0.6 if t_flick < t < t_dark else 0.0), blink=rig.blink(T, 4.0))
    if t > t_dark:
        wf.update(sych.EXPR["shock"])
        wf["look"] = (0.6, 0.0)
    WL = Light(key=(0.4, -0.9), key_col="#ffc590", amb="#1b1426", rim="#ffbe7a", rim_dir=(0.7, -0.7),
               shade=0.55, rim_amt=0.8 * power + 0.2, key_amt=0.6 * power)
    jw = rig.Joints(rig.clamp_pose(rig.Pose(p)))
    # тень рабочего на стене (до отрыва — повторяет его позу)
    sp = rig.Pose(p)
    if t > t_free:
        k = smooth((t - t_free) / 0.6)
        sp = rig.blend(sp, rig.pose(lean=0.25, neck=0.35, tilt=0.25, un=0.6, en=1.2, uf=0.4, ef=1.3, hand_n="claw",
                                    hand_f="claw", tn=0.2, kn=0.4, tf=-0.1, kf=0.3, hip_y=10), k)
    sj = rig.Joints(rig.clamp_pose(sp))
    sfac = 1 if t < t_free else -1
    sx0 = wx - 150 if t < t_free else wx - 190
    spl = st.Place(sx0, 1470, 2.5, sfac, sj.ground())
    wall_a = 1 - peel
    if wall_a > 0.01:
        cv.save()
        cv.translate(sx0, 1470)
        cv.skew(0.32, 0)
        cv.translate(-sx0, -1470)
        if t > t_dark:
            st.silhouette(cv, T, sj, spl, alpha=0.5 * wall_a, blur=14, head_fn=cast.worker_head, color="#5566aa",
                          scarf=False)
        st.silhouette(cv, T, sj, spl, alpha=(0.75 + 0.25 * dead) * wall_a, blur=2.5, head_fn=cast.worker_head,
                      scarf=False)
        if t > t_eyes - 0.1:
            spl.push(cv)
            cast.shadow_face(cv, sj, T, talk=0.0, grin=smooth((t - t_eyes - 0.4) / 0.5) * 0.7,
                             eyes=smooth((t - t_eyes + 0.1) / 0.25), alpha=wall_a, look=(0.4, 0.3))
            cv.restore()
        cv.restore()
    # отрыв: тень выходит из стены
    if peel > 0.01:
        sxx = lerp(sx0 + 60, wx - 120, peel) + 260 * lunge
        syy = lerp(1470, 1590, peel) + 260 * lunge
        ss = lerp(2.4, 2.1, peel) * (1 + 1.6 * lunge)
        st.put_shadow(cv, T, sxx, syy, ss, 1, rig.blend(sp, rig.pose(lean=0.5, neck=0.2, un=1.4, en=0.6,
                                                                       uf=1.2, ef=0.5, hand_n="claw",
                                                                       hand_f="claw", tn=0.6, kn=0.8,
                                                                       tf=-0.3, kf=0.4), lunge),
                      talk=smooth((t - t_hungry) / 0.2) * 0.8, grin=1.0, eyes=1.0, alpha=peel, look=(0.6, 0.2),
                      aura=1.2)
    # сам рабочий
    wt = (lerp(0.5, 1.0, power), lerp(0.55, 1.0, power), lerp(0.75, 1.0, power))
    st.put_worker(cv, T, wx, 1600, 2.1, facing, p, wf, WL, tint=wt)
    world.wall_lamp(cv, lamp[0], lamp[1], T, power=power, flicker=flick * (1 - dead))
    if dead > 0:
        st.dark_overlay(cv, 0.15 * dead + 0.4 * lunge, "#02020a")
    st.ash_layers(cv, T, wind=-25, fall=45, k=0.5, color="#8a8696")
    cv.restore()
    _ = jw
    return dict(bloom=0.95, contrast=1.1, gain=(1.0, 0.97, 0.94) if power > 0.5 else (0.8, 0.88, 1.12),
                sat=lerp(0.75, 1.0, power), fade=0.6 * smooth((t - t_black + 0.25) / 0.25))


_ = (H, add, cmix, ease_out, fbm, rad, taper)
