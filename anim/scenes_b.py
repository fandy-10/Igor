"""Эпизод 1, вторая половина: противостояние, прыжок во тьму, Тень, Искра, моргание солнца."""
from __future__ import annotations

import math

import skia

import cast
import rig
import stage as st
import sych
import world
from core import (H, P, TAU, W, Light, Rng, add, clamp, ease_in, ease_out, ellipse, glow, lerp, lin, path_spec, poly,
                  rad, shake, smooth, smoother, spline)
from scenes_a import _roof_row, _zoom


# =========================================================================== #
# 5. ПРОТИВОСТОЯНИЕ: Капитан и Сыч
# =========================================================================== #
def standoff(cv, c):
    t = c.t
    b0 = c.at("04", "Верни") - 0.12
    c0 = c.line("05")[0] - 0.15
    if t < b0:
        return _stand_wide(cv, c, t)
    if t < c0:
        return _stand_captain(cv, c, t - b0, c0 - b0)
    return _stand_sych(cv, c, t - c0, c.dur - c0)


def _rooftop_bg(cv, T, sun=(560, 430, 210), city_y=1450):
    st.night(cv, T, sun=sun)
    st.city(cv, T, base_y=city_y, scroll=0, mayak_x=300, mayak_s=0.75)
    world.fog_band(cv, city_y + 20, 200, T, color="#3a2230", alpha=0.5)


def _stand_wide(cv, c, t):
    T = c.T
    cv.save()
    _zoom(cv, 1.0 + 0.03 * t, 540, 1300)
    _rooftop_bg(cv, T)
    # плоская крыша с парапетом; справа — край и пропасть
    cv.drawRect(skia.Rect.MakeLTRB(-40, 1560, 930, H), P(shader=lin((0, 1560), (0, H), [(0, "#2a2532", 1),
                                                                                       (1, "#0e0c12", 1)])))
    cv.drawRect(skia.Rect.MakeLTRB(-40, 1548, 935, 1566), P("#3c3644"))
    cv.drawPath(poly([(-40, 1549), (935, 1549)], closed=False), P("#bfa5a0", 0.25, stroke=2))
    world.chimney(cv, 120, 1552, 120, T, seed=4)
    # Фонарщики полукругом
    tk = c.talk("captain")
    for k, (x, y, s) in enumerate(((330, 1600, 0.8), (90, 1590, 0.74), (210, 1650, 0.95), (470, 1690, 1.0))):
        cast.lamplighter(cv, x, y, s, T, st.L_LANTERN, facing=1, seed=k * 2.3, staff_fwd=0.3)
    cast.lamplighter(cv, 590, 1760, 1.18, T, st.L_LANTERN, facing=1, captain=True, talk=tk, seed=9.0,
                     point=0.6 * smooth(t / 0.6))
    # Сыч на краю
    p = rig.idle(T, seed=1.0)
    p = st.reach(p, near=(36, -10))
    p.update(hand_n="grip", hand_f="relax", lean=-0.04, turn=0.9)
    f = st.sface(c, "cocky", role=None, look=(0.6, 0.0))
    st.put_sych(cv, T, 860, 1558, 1.55, -1, p, f, st.L_LANTERN, wind=(-0.5, 0), hold=st.jar_hold(T, 1.0, off=18))
    st.ash_layers(cv, T, wind=-40, fall=55)
    cv.restore()
    return dict(bloom=0.75, bloom_thr=0.7, contrast=1.1)


def _stand_captain(cv, c, t, dur):
    T = c.T
    tk = c.talk("captain")
    cv.save()
    _zoom(cv, 1.0 + 0.08 * smooth(t / dur), 520, 760)
    pa = skia.Paint()
    pa.setImageFilter(skia.ImageFilters.Blur(10.0, 10.0))
    cv.saveLayer(None, pa)
    _rooftop_bg(cv, T, sun=(820, 360, 200), city_y=1300)
    for k, x in enumerate((70, 980)):
        cast.lamplighter(cv, x, 1750, 1.6, T, st.L_LANTERN, facing=1 if k == 0 else -1, seed=k + 4)
    cv.restore()
    cast.lamplighter(cv, 520, 760 + 360 * 5.2, 5.2, T, Light(key=(0.8, -0.2), key_col="#ffc47a", amb="#1d1428",
                                                              rim="#ffd9a8", rim_dir=(-0.7, -0.7), shade=0.55,
                                                              rim_amt=0.9, key_amt=0.6),
                     facing=1, captain=True, talk=tk, tilt=-0.05 + 0.04 * math.sin(T * 0.8), seed=9.0,
                     tint=(0.82, 0.8, 0.8))
    st.ash_layers(cv, T, wind=-40, fall=55, k=0.7)
    cv.restore()
    return dict(bloom=0.55, bloom_thr=0.78, contrast=1.1, sat=0.95)


def _stand_sych(cv, c, t, dur):
    T = c.T
    cv.save()
    _zoom(cv, 1.0 + 0.06 * smooth(t / dur), 560, 820)
    pa = skia.Paint()
    pa.setImageFilter(skia.ImageFilters.Blur(10.0, 10.0))
    cv.saveLayer(None, pa)
    _rooftop_bg(cv, T, sun=(260, 330, 220), city_y=1350)
    cv.restore()
    glow(cv, 0, 900, 700, "#ff9a3c", 0.3)        # свет фонарей слева
    eyes_q = c.at("05", "Глаза?")
    must = c.at("05", "должны.")
    smart = c.at("05", "умник.")
    p = rig.idle(T, seed=3.0)
    gest = smooth((c.t - (c.at("05", "Да") - 0.1)) / 0.3) * (1 - smooth((c.t - must - 0.6) / 0.4))
    p.update(rig.talk_arms(T, 0.6 + 0.6 * gest, seed=2.0))
    p = st.reach(p, near=(34, -14))
    p.update(hand_n="grip", turn=0.7, neck=0.03 + 0.05 * math.sin(T * 1.3), tilt=0.06 * math.sin(T * 0.9))
    if c.t > eyes_q - 0.05:
        p["tilt"] += 0.12 * (1 - smooth((c.t - eyes_q - 0.6) / 0.3))
    expr = "cocky"
    kw = {}
    if eyes_q - 0.1 < c.t < eyes_q + 0.7:
        expr = "smirk"
        kw = dict(bn=-0.2, bf=1.2)          # одна бровь вверх: «Глаза?»
    wink = c.t > smart - 0.05 and c.t < smart + 0.55
    f = st.sface(c, expr, look=(0.55, 0.0), **kw)
    if wink:
        f.update(sych.EXPR["grin"])
        f["blink"] = 0.0
        f["squint"] = 0.9
    L = Light(key=(0.85, -0.2), key_col="#ffc47a", amb="#1a1430", rim="#cfd9ff", rim_dir=(-0.8, -0.5), shade=0.55,
              rim_amt=0.85, key_amt=0.75)
    st.put_sych(cv, T, 600, 1500, 4.6, -1, p, f, L, wind=(-0.5, 0), ground=False, hold=st.jar_hold(T, 1.0, off=18))
    st.ash_layers(cv, T, wind=-40, fall=55, k=0.7)
    cv.restore()
    return dict(bloom=1.0, contrast=1.1)


# =========================================================================== #
# 6. ПАДЕНИЕ
# =========================================================================== #
def fall(cv, c):
    t = c.t
    t_cut = c.line("06")[0] - 0.05
    if t < t_cut:
        return _fall_edge(cv, c, t, t_cut)
    return _fall_pov(cv, c, t - t_cut, c.dur - t_cut)


def _fall_edge(cv, c, t, dur):
    T = c.T
    cv.save()
    _zoom(cv, 1.05, 540, 1100)
    _rooftop_bg(cv, T, sun=(720, 520, 260), city_y=1500)
    # край крыши справа, пропасть
    cv.drawRect(skia.Rect.MakeLTRB(-40, 1420, 700, H), P(shader=lin((0, 1420), (0, H), [(0, "#2a2532", 1),
                                                                                       (1, "#0e0c12", 1)])))
    cv.drawRect(skia.Rect.MakeLTRB(-40, 1408, 705, 1428), P("#3c3644"))
    cv.drawRect(skia.Rect.MakeLTRB(700, 1420, 1120, H), P(shader=lin((0, 1420), (0, H), [(0, "#0b0910", 1),
                                                                                        (1, "#000000", 1)])))
    glow(cv, -100, 1200, 800, "#ff9a3c", 0.35)
    u = clamp((t - 0.25) / 0.9)
    p = rig.fall_back(u)
    p["hand_n"] = "salute"
    p = st.reach(p, near=None)
    drop = ease_in(clamp((t - 0.75) / 0.8), 2.0)
    x = 600 + 260 * drop
    y = 1410 + 1100 * drop
    f = st.sface(c, "cocky" if u < 0.6 else "grin", role=None, look=(0.5, 0.0))
    # салют — держим жар у груди дальней рукой
    st.put_sych(cv, T, x, y, 1.6, -1, p, f, st.L_LANTERN, wind=(-0.4, -0.8 * drop), ground=True)
    st.ash_layers(cv, T, wind=-40, fall=55)
    cv.restore()
    return dict(bloom=1.0, contrast=1.1)


def _fall_pov(cv, c, t, dur):
    """Взгляд Сыча снизу во время падения: узкая щель неба между стенами, над краем — маски."""
    T = c.T
    k = ease_out(clamp(t / dur), 2.0)
    zz = lerp(1.05, 0.5, k)
    cx, cy = 540, 560
    cv.drawPaint(P("#020206"))
    cv.save()
    _zoom(cv, zz, cx, cy)
    cv.translate(cx, cy)
    cv.rotate(5 * math.sin(t * 0.7) + 3 * t)
    cv.translate(-cx, -cy)
    top, bot = 140, 900
    lx0, rx0 = 300, 780
    sky_p = poly([(lx0, top), (rx0, top), (rx0, bot), (lx0, bot)])
    cv.save()
    cv.clipPath(sky_p, skia.ClipOp.kIntersect, True)
    world.sky(cv, T, glow_y=1100, warm=0.5)
    world.dead_sun(cv, 560, 620, 150, T)
    st.ash_layers(cv, T, wind=0, fall=-40, k=0.5, front=False)
    cv.restore()
    # стены колодца: две плоскости, уходящие к краям кадра
    tint = (0.55, 0.5, 0.62)
    for side in (-1, 1):
        ex = lx0 if side < 0 else rx0
        far = -900 if side < 0 else 1980
        quad = poly([(ex, top - 40), (far, top - 900), (far, bot + 1400), (ex, bot + 40)])
        cv.save()
        cv.clipPath(quad, skia.ClipOp.kIntersect, True)
        world.brick_wall(cv, -900, -800, 1980, 2400, tint=tint, seed=7 + side, bw=80, bh=32)
        cv.drawPaint(P(shader=lin((ex, 0), (ex + side * 700, 0), [(0, "#000000", 0.25), (1, "#000000", 0.92)])))
        r = Rng(20 + side)
        for i in range(7):
            wx = ex + side * r.u(120, 650)
            wy = r.u(-300, 1700)
            cv.drawRect(skia.Rect.MakeXYWH(wx - 22, wy - 32, 44, 64), P("#ffb066", 0.55 * r.u(0.4, 1)))
            glow(cv, wx, wy, 90, "#ff9a40", 0.15)
        cv.restore()
        cv.drawPath(poly([(ex, top - 40), (ex, bot + 40)], closed=False), P("#000000", 0.9, stroke=10))
    # маски над краем крыши (головы свешиваются к нам)
    tk = c.talk("captain")
    for i, (x, s, cap) in enumerate(((400, 1.9, False), (540, 2.3, True), (690, 1.8, False))):
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(lx0 - 60, top, rx0 + 60, bot))
        cv.translate(x, top)
        cv.rotate(180 + (i - 1) * 12)
        cast.lamplighter(cv, 0, 315 * s, s, T, st.L_LANTERN,
                         facing=1 if i != 2 else -1, captain=cap, talk=tk if cap else 0.0,
                         tilt=0.15 * (1 - i), seed=i * 1.9, lantern_on=0.0)
        cv.restore()
    # край крыши — тёмная полоса
    cv.drawRect(skia.Rect.MakeLTRB(lx0 - 40, top - 30, rx0 + 40, top + 6), P("#0b0910"))
    cv.restore()
    # пепел летит навстречу
    r = Rng(31)
    for i in range(60):
        ph = (t * r.u(0.4, 0.9) + r.u()) % 1.0
        ang = r.u(0, TAU)
        rr = 40 + ph ** 2 * 1300
        x, y = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 1.2
        cv.drawCircle(x, y, 1 + ph * 6, P("#b4aeb8", 0.6 * ph, blur=ph * 3))
    # рука Сыча с банкой снизу кадра — единственный свет внизу
    pal = sych.make_pal()
    bx, by = 600 + 30 * math.sin(T * 3), 1700 + 20 * math.sin(T * 2.3)
    glow(cv, bx, by, 700, "#ff9a3c", 0.3)
    cv.drawPath(spline([(bx + 160, H + 80), (bx + 90, by + 160), (bx + 20, by + 60)], closed=False),
                P(pal["coat"], 1, stroke=130))
    world.jar(cv, bx, by, 4.0, T, 1.0)
    sych.draw_hand(cv, bx + 60, by + 70, math.pi * 0.75, "grip", pal, st.L_JAR, s=5.0)
    return dict(bloom=1.0, contrast=1.1)


# =========================================================================== #
# 7. ТЬМА: «Моя тень тоже оторвалась. Четыре года назад…»
# =========================================================================== #
def _alley_dark(cv, T, light=(560, 1250), power=1.0, wall_tint=(0.3, 0.3, 0.42)):
    cv.drawPaint(P("#020207"))
    world.brick_wall(cv, -40, 0, 1120, 1560, tint=wall_tint, seed=21)
    cv.drawRect(skia.Rect.MakeLTRB(-40, 1540, 1120, 1580), P("#07060b"))
    world.cobbles(cv, -40, 1560, 1120, H, tint=(0.5, 0.52, 0.66), seed=8, wet=0.7)
    # темнота с «окном» света вокруг источника
    lx, ly = light
    cv.drawPaint(P(shader=rad((lx, ly), 900 * (0.7 + 0.3 * power), [(0, "#000000", 0.0), (0.35, "#000000", 0.25),
                                                                       (1, "#000000", 0.92)])))
    glow(cv, lx, ly, 800, "#ff9a3c", 0.22 * power)
    # полоска неба сверху
    cv.drawRect(skia.Rect.MakeLTRB(-40, 0, 1120, 90), P(shader=lin((0, 0), (0, 90), [(0, "#1a1630", 0.8),
                                                                                    (1, "#000000", 0.0)])))


def dark(cv, c):
    t, T = c.t, c.T
    land = smooth(t / 0.35)
    t_my = c.at("07", "тень")
    t_torn = c.at("07", "оторвалась.")
    t_inst = c.at("07", "Только")
    t_eat = c.at("07", "сожрать")
    t_deal = c.at("07", "предложила")
    sx, sy = shake(T, 16 * (1 - land), 20)
    cv.save()
    cv.translate(sx, sy)
    _zoom(cv, 1.0 + 0.05 * smooth(t / c.dur), 500, 1200)
    p = rig.crouch(lerp(0.95, 0.6, land))
    p["tn"], p["kn"] = 1.25, 2.2             # опора на колено
    p["tf"], p["kf"] = 0.5, 1.7
    p["lean"] = 0.15
    p = st.reach(p, near=(70, 10))
    p.update(hand_n="grip", turn=0.65, neck=-0.05 + 0.04 * math.sin(T), hand_f="relax")
    p.update(rig.talk_arms(T, 0.35, seed=5.0))
    # Сыч
    jL = Light(key=(0.75, 0.55), key_col="#ffbd70", amb="#07061a", rim="#6f86d6", rim_dir=(-0.9, -0.3),
               shade=0.75, rim_amt=0.5, key_amt=1.0)
    j = rig.Joints(rig.clamp_pose(rig.Pose(p)))
    x0, g0 = 400, 1640
    s = 2.3
    pl = st.Place(x0, g0, s, 1, j.ground())
    jp = pl(st.jar_pos(j))
    _alley_dark(cv, T, light=jp, power=1.0)
    # тень Сыча на стене — проекция от банки (крупнее, выше)
    sp = rig.Pose(p)
    free = smooth((t - t_my) / 0.6)
    if free > 0:
        sp = rig.blend(sp, rig.pose(hip_y=-10, lean=0.05, neck=0.25, tilt=-0.15, tn=0.1, kn=0.15, tf=-0.1, kf=0.1,
                                    un=0.1, en=0.4, uf=-0.1, ef=0.5), free)
    reach_a = smooth((t - t_eat) / 0.5) * (1 - smooth((t - t_deal) / 0.4))
    offer = smooth((t - t_deal) / 0.5)
    if reach_a > 0:
        sp["un"], sp["en"], sp["hand_n"] = lerp(sp["un"], 1.3, reach_a), lerp(sp["en"], 0.6, reach_a), "claw"
    if offer > 0:
        sp["un"], sp["en"], sp["hand_n"] = lerp(sp["un"], 1.35, offer), lerp(sp["en"], 0.15, offer), "open"
    sj = rig.Joints(rig.clamp_pose(sp))
    spl = st.Place(x0 - 60, 1555, s * 1.55, 1, sj.ground())
    st.silhouette(cv, T, sj, spl, alpha=0.32, blur=16, color="#4a5a9a")
    st.silhouette(cv, T, sj, spl, alpha=0.92, blur=2.0)
    if t > t_torn - 0.2:
        spl.push(cv)
        cast.shadow_face(cv, sj, T, talk=c.talk("shadow"), grin=smooth((t - t_torn - 1.0) / 0.6),
                         eyes=smooth((t - t_torn + 0.15) / 0.25), look=(0.5, 0.5))
        cv.restore()
    # пыль от приземления
    if t < 1.2:
        world.embers(cv, T, x0, g0 - 5, n=18, seed=3, spread=200, rise=120 * (1 - t), color="#8a8696", alpha=1 - t)
    look_sh = smooth((t - t_torn - 0.3) / 0.3) * (1 - smooth((t - t_inst + 0.2) / 0.3))
    f = st.sface(c, "smirk", look=(lerp(0.6, -0.9, look_sh), lerp(0, -0.4, look_sh)))
    st.put_sych(cv, T, x0, g0, s, 1, p, f, jL, wind=(-0.2, 0.2), hold=st.jar_hold(T, 1.0))
    glow(cv, jp[0], jp[1], 260, "#ffc070", 0.3)
    st.ash_layers(cv, T, wind=-15, fall=35, k=0.4, color="#6a6880")
    cv.restore()
    return dict(bloom=1.0, contrast=1.12, gain=(0.95, 0.95, 1.05), lift=(0.01, 0.012, 0.03))


# =========================================================================== #
# 8. ПАРТНЁР: «Опаздываешь, партнёр. Покажи добычу.»
# =========================================================================== #
def partner(cv, c):
    t, T = c.t, c.T
    t_show = c.at("08", "Покажи")
    step = smooth(t / 0.8)
    cv.save()
    _zoom(cv, 1.0 + 0.04 * t / c.dur, 540, 1100)
    jx = 700
    _alley_dark(cv, T, light=(jx, 1250), power=1.0)
    # пустое место на стене, откуда тень ушла — холодный след
    glow(cv, 300, 1050, 380, "#4a5a9a", 0.12 * (1 - step))
    # Тень: руки скрещены, потом протягивает ладонь
    show = smooth((t - t_show) / 0.4)
    sp = rig.idle(T, seed=7.0)
    sp.update(lean=-0.06, neck=0.08, tilt=0.1, turn=0.8)
    sp.update(un=lerp(0.95, 1.3, show), en=lerp(1.95, 0.25, show), hand_n="open" if show > 0.5 else "relax",
              uf=0.9, ef=1.95, hand_f="relax")
    sxx = lerp(260, 360, step)
    st.put_shadow(cv, T, sxx, 1660, 2.5, 1, sp, talk=c.talk("shadow"), grin=1.0, eyes=1.0, look=(0.4, 0.1),
                  aura=1.0)
    # Сыч
    p = rig.idle(T, seed=1.5)
    p = st.reach(p, near=(40, -18))
    p.update(hand_n="grip", turn=0.8, lean=-0.05 + 0.08 * show)
    f = st.sface(c, "smirk", role=None, look=(0.6, 0.1))
    jL = Light(key=(0.4, 0.7), key_col="#ffbd70", amb="#07061a", rim="#6f86d6", rim_dir=(0.9, -0.3), shade=0.7,
               rim_amt=0.5, key_amt=1.0)
    j, pl = st.put_sych(cv, T, 760, 1650, 2.25, -1, p, f, jL, wind=(-0.2, 0), hold=st.jar_hold(T, 1.0))
    jp = pl(st.jar_pos(j))
    glow(cv, jp[0], jp[1], 300, "#ffc070", 0.3)
    st.ash_layers(cv, T, wind=-15, fall=35, k=0.4, color="#6a6880")
    cv.restore()
    return dict(bloom=1.0, contrast=1.12, gain=(0.95, 0.95, 1.05))


# =========================================================================== #
# 9. БАНКА: «Я думал, Искра — это просто очень дорогая лампочка.»
# =========================================================================== #
def jar_shot(cv, c):
    t, T = c.t, c.T
    t_twist = c.at("09", "просто")
    t_pop = c.at("09", "лампочка.") + 0.25
    twist = smooth((t - t_twist) / 0.5)
    pop = ease_out(clamp((t - t_pop) / 0.35))
    lid = 0.04 * twist * (0.5 + 0.5 * math.sin(T * 18)) + pop
    power = 1.0 + 0.4 * twist + 2.5 * pop
    cv.save()
    _zoom(cv, 1.0 + 0.06 * smooth(t / c.dur) + 0.04 * pop, 540, 1000)
    s = 4.2
    p = rig.idle(T, seed=2.2, energy=0.4)
    p.update(lean=0.12, neck=0.28, tilt=0.12, turn=0.75)
    jar_c = (92, -18)
    p = st.reach(p, near=(jar_c[0] - 4, jar_c[1] + 12), far=(jar_c[0] + 6 - 6 * twist * math.sin(T * 9),
                                                           jar_c[1] - 44))
    p.update(hand_n="grip", hand_f="grip", hn=-0.9, hf=-2.2)
    j = rig.Joints(rig.clamp_pose(rig.Pose(p)))
    pl = st.Place(390, 1480, s, 1, 0.0)
    jw = pl(jar_c)
    _alley_dark(cv, T, light=jw, power=min(1.6, power))
    f = st.sface(c, "smirk", look=(0.35, 0.75))
    if pop > 0.1:
        f.update(sych.EXPR["shock"])
        f["look"] = (0.3, 0.4)
    jL = Light(key=(0.55, 0.85), key_col="#ffc070", amb="#090818", rim="#6f86d6", rim_dir=(-0.9, -0.3),
               shade=0.72, rim_amt=0.55, key_amt=1.0 + pop)

    pal = sych.make_pal()

    def hold_fn(cv2):
        world.jar(cv2, jar_c[0], jar_c[1], 1.25, T, power, lid)
        # дальняя рука на крышке — поверх банки
        if pop < 0.5:
            sych.draw_hand(cv2, j.Wf[0], j.Wf[1], j.hand_f_ang, "grip", pal, jL, far=True)
    st.put_sych(cv, T, 390, 1480, s, 1, p, f, jL, wind=(-0.1, 0), ground=False,
                hold=dict(fn=hold_fn, behind=True))
    glow(cv, jw[0], jw[1], 500, "#ffc070", 0.25 * power)
    if pop > 0:
        glow(cv, jw[0], jw[1] - 200 * s / 4.2, 1200 * pop, "#fff0c0", 0.6 * pop)
    st.ash_layers(cv, T, wind=-15, fall=35, k=0.4, color="#6a6880")
    cv.restore()
    _ = j
    return dict(bloom=1.1, contrast=1.12, flash=0.5 * pop * (1 - smooth((t - t_pop - 0.3) / 0.3)))


# =========================================================================== #
# 10. ИСКРА: «Вы… не Фонарщики? Пожалуйста, не отдавайте меня им.»
# =========================================================================== #
def spark_shot(cv, c):
    t = c.t
    cut = c.at("10", "Пожалуйста,") - 0.15
    if t < cut:
        return _spark_wide(cv, c, t)
    return _spark_close(cv, c, t - cut, c.dur - cut)


def _spark_wide(cv, c, t):
    T = c.T
    rise = ease_out(clamp(t / 1.3))
    sxp, syp = 560, lerp(1260, 860, rise) + 10 * math.sin(T * 2.2)
    cv.save()
    _zoom(cv, 1.0 + 0.03 * t, 560, 1000)
    _alley_dark(cv, T, light=(sxp, syp), power=1.5, wall_tint=(0.42, 0.36, 0.38))
    # Тень отшатывается от света, закрывает глаза рукой
    recoil = smooth((t - 0.2) / 0.5)
    sp = rig.idle(T, seed=7.0)
    sp.update(lean=-0.25 * recoil, neck=-0.1 * recoil, tilt=-0.2 * recoil, turn=0.9,
              un=lerp(0.2, 2.6, recoil), en=lerp(0.4, 1.4, recoil), hand_n="open", uf=-0.3, ef=0.9)
    flick = 0.85 + 0.15 * math.sin(T * 23)
    st.put_shadow(cv, T, lerp(320, 210, recoil), 1660, 2.15, 1, sp, talk=0, grin=0.2, eyes=0.45 * flick,
                  look=(0.2, 0.0), alpha=0.95, aura=1.4)
    # Сыч держит открытую банку
    p = rig.idle(T, seed=1.5)
    p = st.reach(p, near=(42, -6), far=(52, -4))
    p.update(hand_n="grip", hand_f="grip", turn=0.85, neck=-0.12)
    f = st.sface(c, "awe", role=None, look=(0.6, -0.8))
    L = Light(key=(0.6, -0.6), key_col="#ffd9a0", amb="#110d1e", rim="#6f86d6", rim_dir=(0.9, -0.2), shade=0.55,
              rim_amt=0.4, key_amt=1.2)
    j, pl = st.put_sych(cv, T, 800, 1660, 2.15, -1, p, f, L, wind=(-0.2, 0), hold=st.jar_hold(T, 0.8, lid=1.0))
    cast.spark(cv, sxp, syp, 42, T, talk=c.talk("spark"), mood="scared", look=(0.9, 0.2),
               blink_v=rig.blink(T, 6.0))
    world.embers(cv, T, sxp, syp + 30, n=14, seed=12, spread=40, rise=160, color="#ffd27a")
    st.ash_layers(cv, T, wind=-15, fall=35, k=0.4, color="#8a8090")
    cv.restore()
    return dict(bloom=1.2, contrast=1.08, gain=(1.05, 0.98, 0.92))


def _spark_close(cv, c, t, dur):
    T = c.T
    t_burn = c.at("10", "сжигают")
    sad = smooth((c.t - t_burn) / 0.4)
    cv.save()
    _zoom(cv, 1.0 + 0.07 * smooth(t / dur), 540, 900)
    cv.drawPaint(P(shader=lin((0, 0), (0, H), [(0, "#0a0610", 1), (1, "#1c0e0c", 1)])))
    st.bokeh(cv, T, n=20, seed=9, r=(30, 110), alpha=0.25, colors=("#ff9a3c", "#ffd27a", "#6f86d6"))
    # край банки снизу в расфокусе
    pa = skia.Paint()
    pa.setImageFilter(skia.ImageFilters.Blur(8.0, 8.0))
    cv.saveLayer(None, pa)
    world.jar(cv, 540, 1720, 7.0, T, 0.8, lid=1.0)
    cv.restore()
    y = 880 + 14 * math.sin(T * 2.0)
    pw = lerp(1.0, 0.7, sad)
    cast.spark(cv, 540, y, 150, T, talk=c.talk("spark"), mood="sad" if sad > 0.5 else "scared",
               look=(0.0, 0.2), power=pw, blink_v=rig.blink(T, 6.0))
    # слёзы-капли света
    if sad > 0:
        for side in (-1, 1):
            ph = ((T * 0.8) + (0.5 if side > 0 else 0)) % 1.0
            tx, ty = 540 + side * 50, y + 40 + ph * 140
            cv.drawPath(ellipse(tx, ty, 6, 9), P("#fff3c4", sad * (1 - ph)))
            glow(cv, tx, ty, 30, "#ffd27a", 0.5 * sad * (1 - ph))
    world.embers(cv, T, 540, y + 120, n=18, seed=13, spread=80, rise=260, color="#ffd27a")
    cv.restore()
    return dict(bloom=1.25, contrast=1.06, gain=(1.05, 0.98, 0.92))


# =========================================================================== #
# 11. «Сыч… посмотри на небо.»
# =========================================================================== #
def look_up(cv, c):
    t, T = c.t, c.T
    point = smooth((t - c.at("11", "посмотри") + 0.2) / 0.5)
    cv.save()
    _zoom(cv, 1.0 + 0.07 * smooth(t / c.dur), 540, 800)
    _alley_dark(cv, T, light=(980, 1300), power=1.3, wall_tint=(0.36, 0.33, 0.42))
    # полоска неба над головой
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(0, 0, W, 260))
    world.sky(cv, T, glow_y=600, warm=0.4)
    world.dead_sun(cv, 820, 120, 140, T)
    cv.restore()
    cv.drawRect(skia.Rect.MakeLTRB(0, 240, W, 300), P(shader=lin((0, 240), (0, 300), [(0, "#000000", 0.0),
                                                                                     (1, "#020207", 1.0)])))
    sp = rig.idle(T, seed=8.0, energy=0.5)
    sp.update(neck=lerp(0.05, -0.45, point), tilt=lerp(0.0, -0.2, point), turn=0.55,
              un=lerp(0.2, 2.75, point), en=lerp(0.4, 0.2, point), hand_n="point" if point > 0.3 else "relax")
    st.put_shadow(cv, T, 470, 1650, 4.2, 1, sp, talk=c.talk("shadow"), grin=lerp(0.7, 0.25, point), eyes=1.0,
                  look=(0.3, lerp(0.0, -0.9, point)), ground=False, aura=1.1)
    glow(cv, 1100, 1300, 700, "#ff9a3c", 0.25)
    st.ash_layers(cv, T, wind=-15, fall=35, k=0.5, color="#8a8090")
    cv.restore()
    return dict(bloom=1.0, contrast=1.12)


# =========================================================================== #
# 12. МОРГАНИЕ: «И тогда мёртвое солнце впервые за двенадцать лет… моргнуло.»
# =========================================================================== #
def blink_shot(cv, c):
    t, T = c.t, c.T
    t_bl = c.at("12", "моргнуло.")
    b_open = smooth((t - t_bl + 0.05) / 0.55)
    flash = smooth((t - t_bl - 0.45) / 0.08) * (1 - smooth((t - t_bl - 0.55) / 0.9))
    eyes = smooth((t - t_bl - 0.9) / 1.2)
    sx, sy = shake(T, 12 * flash, 18)
    cv.save()
    cv.translate(sx, sy)
    _zoom(cv, 1.0 + 0.12 * smoother(clamp(t / (t_bl + 0.5))), 540, 720)
    st.night(cv, T, sun=(540, 700, 330), blink=b_open, flare=0.6 * b_open + 0.8 * flash, glow_y=1500)
    lit = 1.0 - 0.8 * flash * (0.5 + 0.5 * math.sin(T * 47))
    st.city(cv, T, base_y=1520, scroll=0, mayak_x=900, mayak_s=0.7, lit=lit, power=lit)
    # стены переулка по краям кадра (взгляд снизу)
    for side in (-1, 1):
        x0 = -60 if side < 0 else 860
        x1 = 220 if side < 0 else 1140
        cv.save()
        path = poly([(x0, -100), (x1, -100), (x1 - side * 40, H + 100), (x0, H + 100)]) if side < 0 else \
            poly([(x0 + 40, -100), (x1, -100), (x1, H + 100), (x0, H + 100)])
        cv.clipPath(path, skia.ClipOp.kIntersect, True)
        world.brick_wall(cv, x0 - 60, -100, x1 + 60, H + 100, tint=(0.25, 0.23, 0.3), seed=40 + side)
        cv.drawPath(path, P("#000000", 0.55))
        cv.restore()
    world.eyes_in_dark(cv, T, 26, (30, 900, 1050, 1800), seed=4, appear=eyes * 1.6)
    # силуэты героев снизу: Сыч, Искра, Тень смотрят вверх
    p = rig.idle(T, seed=1.0)
    p.update(neck=-0.45, tilt=-0.2)
    p = st.reach(p, near=(40, -10))
    p.update(hand_n="grip")
    sil = st.Place(640, 1960, 1.6, -1, 0.0)
    j = rig.Joints(rig.clamp_pose(rig.Pose(p)))
    sil = st.Place(640, 1960, 1.6, -1, j.ground())
    st.silhouette(cv, T, j, sil, alpha=1.0, color="#040308")
    sp = rig.idle(T, seed=5.0)
    sp.update(neck=-0.4)
    st.put_shadow(cv, T, 360, 1960, 1.55, 1, sp, grin=0.3, eyes=1.0, look=(0.2, -1.0), aura=0.8)
    cast.spark(cv, 520, 1500, 18, T, mood="happy", look=(0.0, -1.0), power=1.0 + flash)
    st.ash_layers(cv, T, wind=-25, fall=45, k=0.8)
    cv.restore()
    return dict(bloom=1.2, contrast=1.12, flash=0.8 * flash, flash_c="#fff3da",
                fade=smooth((t - (c.dur - 0.35)) / 0.35) * 0.0)


# =========================================================================== #
# 13. «Мама проснулась.»
# =========================================================================== #
def mama(cv, c):
    t, T = c.t, c.T
    joy = smooth((t - c.at("13", "Мама") + 0.3) / 0.6)
    cv.save()
    _zoom(cv, 1.0 + 0.06 * smooth(t / c.dur), 540, 880)
    cv.drawPaint(P(shader=lin((0, 0), (0, H), [(0, "#2a1a14", 1), (0.5, "#120a10", 1), (1, "#050308", 1)])))
    # отсвет «глаза» сверху — столб света
    cv.drawPath(poly([(380, -50), (700, -50), (860, H), (220, H)]),
                P(shader=lin((540, 0), (540, H), [(0, "#fff0c8", 0.28), (1, "#fff0c8", 0.0)]), blend="add"))
    st.bokeh(cv, T, n=18, seed=17, r=(30, 100), alpha=0.25, colors=("#ffd27a", "#ff9a3c"))
    cast.spark(cv, 540, 900 + 10 * math.sin(T * 1.8), 170, T, talk=c.talk("spark"),
               mood="happy" if joy > 0.5 else "scared", look=(0.0, -1.0), power=1.0 + 0.3 * joy,
               blink_v=rig.blink(T, 3.0))
    world.embers(cv, T, 540, 1060, n=24, seed=21, spread=120, rise=420, color="#ffe2a0")
    cv.restore()
    return dict(bloom=1.3, contrast=1.05, gain=(1.06, 1.0, 0.92))


# =========================================================================== #
# 14. «Ох… чёрт.»
# =========================================================================== #
def damn(cv, c):
    t, T = c.t, c.T
    t_oh = c.at("14", "Ох...")
    t_damn = c.at("14", "чёрт.")
    cv.save()
    _zoom(cv, 1.0 + 0.1 * smooth(t / c.dur), 540, 760)
    cv.drawPaint(P(shader=lin((0, 0), (0, H), [(0, "#3a2a24", 1), (0.4, "#120c14", 1), (1, "#030207", 1)])))
    world.eyes_in_dark(cv, T, 14, (40, 1150, 1040, 1850), seed=9, appear=1.5)
    cv.drawPath(poly([(200, -50), (900, -50), (1000, H), (100, H)]),
                P(shader=lin((540, 0), (540, H), [(0, "#fff0c8", 0.22), (1, "#fff0c8", 0.0)]), blend="add"))
    p = rig.idle(T, seed=4.0, energy=0.3)
    p.update(neck=-0.4, tilt=-0.15, turn=0.45, lean=-0.05)
    p = st.reach(p, near=(36, -6))
    p.update(hand_n="grip")
    expr = "awe"
    if t > t_oh - 0.1:
        expr = "nervous"
    f = st.sface(c, expr, look=(0.15, -1.0), glow=1.0 + 1.5 * smooth(t / 1.0))
    if t > t_damn - 0.05:
        f.update(teeth=1.0, smile=0.4, sad=0.7, bn=0.9, bf=0.7)
    st.put_sych(cv, T, 470, 1560, 5.0, 1, p, f, st.L_EYE, wind=(-0.2, -0.1), ground=False,
                hold=st.jar_hold(T, 0.6, lid=0.0))
    st.ash_layers(cv, T, wind=-15, fall=35, k=0.5, color="#c8c0c8")
    cv.restore()
    return dict(bloom=1.15, contrast=1.1)


# =========================================================================== #
# 15. ФИНАЛЬНАЯ КАРТОЧКА
# =========================================================================== #
def end_card(cv, c):
    t, T = c.t, c.T
    cv.drawPaint(P("#020104"))
    world.dead_sun(cv, 540, 560, 150, T, blink=1.0, flare=0.3)
    world.eyes_in_dark(cv, T, 10, (60, 1500, 1020, 1880), seed=12, appear=smooth(t / 1.5) * 1.6)
    a = smooth(t / 0.4)
    st.title_text(cv, "ПОСЛЕ СОЛНЦА", 540, 1000, 96, a=a, tracking=8, glow_c="#ff9a3c", glow_r=20, glow_a=0.5)
    a2 = smooth((t - 0.35) / 0.4)
    st.title_text(cv, "ЧАСТЬ 2 — СКОРО", 540, 1120, 70, c="#ffc070", a=a2, fontname="Oswald_700Bold.ttf", tracking=5,
                  glow_c="#ff8a2a", glow_r=14, glow_a=0.5)
    a3 = smooth((t - 0.8) / 0.4) * (0.75 + 0.25 * math.sin(T * 4))
    st.title_text(cv, "ПОДПИШИСЬ, ЧТОБЫ НЕ ПРОПУСТИТЬ", 540, 1260, 40, c="#e8ddd0", a=a3,
                  fontname="Oswald_600SemiBold.ttf", tracking=3)
    st.ash_layers(cv, T, wind=-25, fall=35, k=0.6)
    return dict(bloom=1.1, contrast=1.08, no_caps=True, fade=smooth((t - (c.dur - 0.4)) / 0.4))


_ = (add, path_spec, rad, spline, _roof_row)
