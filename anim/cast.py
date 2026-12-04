"""Остальные персонажи: Фонарщики (и их Капитан), Тень Сыча, рабочий из Копоти, Искра."""
from __future__ import annotations

import math

import skia

import sych
from core import (P, Light, TAU, add, capsule, circle, clamp, cmix, cmul, col, ellipse, fbm, glow, lerp, lin,
                  mixp, norm, path_spec, perp, poly, rad, shaded, smooth, spline, sub, taper, vnoise)
from rig import Joints


# --------------------------------------------------------------------------- #
# Фонарь (у Фонарщиков на посохе, висит на крюке)
# --------------------------------------------------------------------------- #
def lantern(cv, x, y, s, t, power=1.0, L: Light | None = None, swing=0.0, seed=0.0, tint=(1, 1, 1)):
    """Латунный фонарь с живым огнём. (x, y) — точка подвеса."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(swing))
    cv.scale(s, s)
    brass = cmul(cmix("#c79a4d", "#ffffff", 0.0), 1.0)
    brass = (brass[0] * tint[0], brass[1] * tint[1], brass[2] * tint[2])
    dark = cmul(brass, 0.35)
    fl = power * (0.85 + 0.15 * fbm(t * 9 + seed, seed) + 0.08 * math.sin(t * 23 + seed))
    # кольцо и крышка
    cv.drawCircle(0, 4, 5, P(brass, stroke=2.2))
    roof = path_spec([(-4, 9), (4, 9), (16, 22, "s"), (-16, 22, "s")])
    cv.drawPath(roof, P(brass))
    cv.drawPath(poly([(-18, 22), (18, 22), (18, 27), (-18, 27)]), P(dark))
    # стекло с огнём
    glass = poly([(-14, 27), (14, 27), (12, 62), (-12, 62)])
    cv.drawPath(glass, P("#ffcf7a", 0.18 + 0.25 * fl))
    cv.save()
    cv.clipPath(glass, skia.ClipOp.kIntersect, True)
    # пламя
    fh = 22 + 4 * math.sin(t * 13 + seed) + 3 * vnoise(t * 7, seed)
    sway = 2.5 * math.sin(t * 5.3 + seed)
    flame = path_spec([(0, 56, "s"), (-5.5, 49), (-3 + sway * 0.4, 42), (sway, 56 - fh, "s"), (3 + sway * 0.4, 42),
                       (5.5, 49)])
    cv.drawPath(flame, P("#ffb347", 0.95 * fl, blur=1.5))
    cv.drawPath(path_spec([(0, 56, "s"), (-2.8, 51), (sway * 0.6, 56 - fh * 0.6, "s"), (2.8, 51)]),
                P("#fff6d8", fl))
    cv.restore()
    # рёбра каркаса
    for xx in (-14, 0, 14):
        x2 = xx * 12 / 14
        cv.drawPath(poly([(xx, 27), (x2, 62)], closed=False), P(dark if xx == 0 else brass, 1, stroke=2.4))
    cv.drawPath(poly([(-15, 63), (15, 63), (11, 70), (-11, 70)]), P(brass))
    cv.drawCircle(0, 73, 3, P(dark))
    cv.restore()
    # свечение (вне поворота — в мировых координатах родителя)
    gx, gy = x + math.sin(-swing) * -45 * s, y + math.cos(swing) * 45 * s
    glow(cv, gx, gy, 260 * s * fl, "#ff9a3c", 0.32 * fl)
    glow(cv, gx, gy, 90 * s * fl, "#ffc070", 0.55 * fl)
    glow(cv, gx, gy, 26 * s * fl, "#fff2cf", 0.9 * fl)
    return (gx, gy)


# --------------------------------------------------------------------------- #
# Фонарщик: высокий, в белом балахоне, фарфоровая маска с золотыми лучами
# --------------------------------------------------------------------------- #
def lamplighter(cv, x, y, s, t, L: Light, facing=1, captain=False, walk=0.0, talk=0.0, lantern_on=1.0,
                tilt=0.0, seed=0.0, tint=(1, 1, 1), staff_fwd=0.0, point=0.0):
    """(x, y) — точка на земле между ступнями. Рост ≈ 430·s."""
    cv.save()
    cv.translate(x, y)
    cv.scale(s * facing, s)
    if facing < 0:
        L = L.flipped()

    def tc(c):
        c = col(c)
        return (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2])

    robe, robe_dk, soot = tc("#ddd3bf"), tc("#9d9483"), tc("#2e2925")
    red, gold, glove = tc("#8d1e1c"), tc("#d9a441"), tc("#1d1a1c")
    ph = walk * TAU
    bob = 4 * abs(math.sin(ph)) if walk else 1.5 * math.sin(t * 1.6 + seed)
    sway = 6 * math.sin(ph) if walk else 2 * math.sin(t * 0.9 + seed)
    top_y = -400 + bob
    # плащ Капитана за спиной
    if captain:
        cape = path_spec([(-34, top_y + 92), (30, top_y + 92), (52, -6 + sway * 0.5), (8, 4, "s"), (-70, -2 + sway),
                          (-62, top_y + 200)])
        shaded(cv, cape, red, L, depth=12, rim_w=3, soft=3, dark=1.3)
    # балахон
    hem = []
    for k in range(9):
        u = k / 8
        hem.append((lerp(-66, 60, u) + sway * (1 - abs(u - 0.5)), -4 + 7 * math.sin(u * 9 + t * 2.2 + seed)))
    body = [(-24, top_y + 88), (22, top_y + 88), (36, top_y + 150), (44, top_y + 260)] + hem[::-1] + \
        [(-48, top_y + 260), (-40, top_y + 150)]
    body_p = spline(body, k=0.8)
    shaded(cv, body_p, robe, L, depth=16, rim_w=4, soft=5)
    cv.save()
    cv.clipPath(body_p, skia.ClipOp.kIntersect, True)
    cv.drawPaint(P(soot, 1.0, shader=lin((0, -120), (0, 0), [(0, soot, 0.0), (1, soot, 0.85)])))
    for k, xx in enumerate((-30, -10, 12, 30)):
        x2 = xx * 1.5 + sway * 0.6
        cv.drawPath(spline([(xx * 0.6, top_y + 150), (xx * 1.1, top_y + 260), (x2, -8)], closed=False),
                    P(robe_dk, 0.55, stroke=2.4))
    cv.restore()
    # пояс-кушак
    sash_y = top_y + 178
    sash = poly([(-42, sash_y), (38, sash_y - 3), (39, sash_y + 15), (-43, sash_y + 18)])
    shaded(cv, sash, red, L, depth=5, rim_w=2, soft=2)
    for k in (0, 1):
        end = taper([(18 + k * 8, sash_y + 14), (22 + k * 8 + sway * 0.4, sash_y + 60), (20 + k * 9 + sway, sash_y + 96)],
                    [12, 10, 8])
        shaded(cv, end, red, L, depth=5, rim_w=2, soft=2)
    cv.drawCircle(-6, sash_y + 8, 6, P(gold))
    # накидка-пелерина
    mantle = path_spec([(-30, top_y + 84), (26, top_y + 84), (50, top_y + 150, "s"), (10, top_y + 166),
                        (-34, top_y + 160), (-56, top_y + 140, "s")])
    shaded(cv, mantle, cmix(robe, "#ffffff", 0.08), L, depth=10, rim_w=3, soft=4)
    cv.drawPath(spline([(-50, top_y + 140), (-12, top_y + 162), (44, top_y + 148)], closed=False),
                P(gold, 0.9, stroke=3))
    # цепочка-застёжка
    for k in range(5):
        cv.drawCircle(-8 + k * 6, top_y + 104 + math.sin(k) * 2, 2.2, P(gold, 1, stroke=1.3))
    # рука с посохом (широкий рукав)
    S = (16, top_y + 104)
    Hn = (34 + staff_fwd * 20, top_y + 200)
    if point > 0:
        Hn = (lerp(Hn[0], 120, point), lerp(Hn[1], top_y + 120, point))
    E = (34, top_y + 160)
    sleeve = path_spec([(S[0] - 12, S[1]), (S[0] + 16, S[1] + 6), (E[0] + 20, E[1]), (Hn[0] + 16, Hn[1] - 8),
                        (Hn[0] - 14, Hn[1] + 4), (E[0] - 18, E[1] + 6)])
    # посох
    staff_top = (Hn[0] + 6 + staff_fwd * 30, top_y - 40)
    staff_bot = (Hn[0] - 4, -2)
    if point > 0:
        staff_top = (lerp(staff_top[0], Hn[0] + 150, point), lerp(staff_top[1], top_y - 60, point))
        staff_bot = (lerp(staff_bot[0], Hn[0] - 60, point), lerp(staff_bot[1], top_y + 260, point))
    cv.drawPath(taper([staff_bot, mixp(staff_bot, staff_top, 0.5), staff_top], [7, 7, 6]), P(tc("#2a1d16")))
    for u in (0.35, 0.62, 0.95):
        q = mixp(staff_bot, staff_top, u)
        cv.drawCircle(q[0], q[1], 5.2, P(gold))
    # крюк и фонарь
    d = norm(sub(staff_top, staff_bot))
    hook = add(staff_top, perp(d), -26)
    cv.drawPath(spline([staff_top, add(staff_top, (-6, -14)), add(hook, (0, -12)), hook], closed=False),
                P(gold, 1, stroke=3.5))
    shaded(cv, sleeve, robe, L, depth=9, rim_w=3, soft=3)
    cv.drawPath(spline([(Hn[0] + 16, Hn[1] - 8), (Hn[0] - 14, Hn[1] + 4)], closed=False), P(gold, 0.9, stroke=3))
    hand = ellipse(Hn[0] + 2, Hn[1] + 2, 11, 9)
    cv.drawPath(hand, P(glove))
    swing = 0.08 * math.sin(t * 2.1 + seed) + (0.12 * math.sin(ph) if walk else 0)
    cv.restore()
    # фонарь рисуем в мировых координатах (свечение не зеркалится и не масштабируется криво)
    hx = x + hook[0] * s * facing
    hy = y + hook[1] * s
    lp = lantern(cv, hx, hy, s * (1.25 if captain else 1.0), t, power=lantern_on * (1 + 0.6 * talk),
                 swing=swing * facing, seed=seed)
    cv.save()
    cv.translate(x, y)
    cv.scale(s * facing, s)
    # голова: капюшон и маска
    hx0, hy0 = 0, top_y + 40
    cv.save()
    cv.translate(hx0, hy0)
    cv.rotate(math.degrees(tilt + 0.04 * math.sin(t * 1.1 + seed)) + talk * 4 * math.sin(t * 17))
    hood = path_spec([(-10, -62), (24, -52), (42, -10), (40, 34), (26, 58, "s"), (-30, 58, "s"), (-46, 20), (-40, -36)])
    shaded(cv, hood, robe, L, depth=12, rim_w=3.5, soft=4)
    cave = path_spec([(-14, -44), (22, -38), (34, -2), (30, 40), (-22, 44), (-30, 8), (-28, -26)])
    cv.drawPath(cave, P("#050405"))
    mask = path_spec([(4, -36), (24, -28), (30, -4), (27, 20), (16, 38, "s"), (2, 41), (-8, 30), (-10, 2), (-6, -24)])
    porcelain = tc("#f3efe6")
    shaded(cv, mask, porcelain, L, depth=6, rim_w=2.4, soft=3)
    cv.drawPath(mask, P("#ffffff", 1.0, shader=lin((-10, -30), (30, 30), [(0, "#ffffff", 0.25), (1, "#000000", 0.0)])))
    # глазные прорези с тлеющим отсветом
    for ex, ew in ((4, 9), (21, 7)):
        slit = path_spec([(ex - ew, -4, "s"), (ex, -7), (ex + ew, -5, "s"), (ex, -2.5)])
        cv.drawPath(slit, P("#000000"))
        glow(cv, ex, -4.5, 7, "#ff7a2a", 0.35 * (0.6 + 0.4 * math.sin(t * 3 + ex)))
    # золотые лучи на лбу
    for k in range(9):
        a = math.radians(-70 + k * 17.5)
        r0, r1 = 14, 20 + (5 if k % 2 == 0 else 0)
        c0 = (10 + math.sin(a) * r0, -14 - math.cos(a) * r0)
        c1 = (10 + math.sin(a) * r1, -14 - math.cos(a) * r1)
        cv.drawPath(poly([c0, c1], closed=False), P(gold, 0.95, stroke=2.0))
    cv.drawCircle(10, -14, 5, P(gold, 0.95, stroke=1.6))
    # красная «слеза»
    cv.drawPath(taper([(4, 2), (3, 12), (4, 22)], [2.6, 2.0, 0.6]), P(red, 0.9))
    if captain:
        crack = [(26, -30), (20, -18), (24, -10), (15, 0), (18, 9), (8, 18), (11, 30), (5, 40)]
        cv.drawPath(poly(crack, closed=False), P(gold, 1, stroke=2.6))
        cv.drawPath(poly(crack, closed=False), P("#ffe9a8", 0.8, stroke=1.0))
        glow(cv, 15, 4, 30, "#ffcc55", 0.2)
    cv.restore()
    cv.restore()
    return lp


# --------------------------------------------------------------------------- #
# Тень Сыча: силуэт, дымка по краям, белые глаза-полумесяцы и зубастая ухмылка
# --------------------------------------------------------------------------- #
SHADOW_PAL = sych.make_pal(shadow_mode=True)


def shadow_body(cv, j: Joints, t, L, wind=(0.0, 0.0), aura=1.0, alpha=1.0):
    if alpha <= 0.01:
        return
    # мягкая дымная аура
    # холодный ореол — чтобы тьма читалась на тёмном фоне
    halo = {k: "#3c4f9a" for k in SHADOW_PAL} | {"_shadow": True}
    pa = skia.Paint()
    pa.setImageFilter(skia.ImageFilters.Blur(16.0, 16.0))
    pa.setAlphaf(clamp(0.75 * aura * alpha))
    cv.saveLayer(None, pa)
    sych.draw(cv, j, sych.face(), L, t, pal=halo, wind=wind, detail=False)
    cv.restore()
    pa = skia.Paint()
    pa.setImageFilter(skia.ImageFilters.Blur(5.0, 5.0))
    pa.setAlphaf(clamp(0.6 * alpha))
    cv.saveLayer(None, pa)
    sych.draw(cv, j, sych.face(), L, t, pal={k: "#7d90d8" for k in SHADOW_PAL} | {"_shadow": True}, wind=wind,
              detail=False)
    cv.restore()
    pa2 = skia.Paint()
    pa2.setAlphaf(alpha)
    cv.saveLayer(None, pa2)
    sych.draw(cv, j, sych.face(), L, t, pal=SHADOW_PAL, wind=wind, detail=False)
    cv.restore()
    # дымные языки вверх с плеч и головы
    for k in range(9):
        base = mixp(j.Sf, j.Sn, k / 8) if k < 6 else add(j.Hd, ((k - 7) * 14, -28))
        ph = (t * 0.6 + k * 0.37) % 1.0
        hgt = 60 + 40 * (k % 3)
        pts = []
        for m in range(5):
            u = m / 4
            pts.append((base[0] + 14 * math.sin(t * 2.2 + k + u * 4) * u + wind[0] * 30 * u,
                        base[1] - hgt * u * (0.5 + ph)))
        cv.drawPath(taper(pts, [16, 12, 8, 4, 0.5]), P("#05050a", 0.55 * alpha * (1 - ph * 0.6), blur=4))


def shadow_face(cv, j: Joints, t, talk=0.0, grin=1.0, eyes=1.0, look=(0.3, 0.0), alpha=1.0, s=1.0):
    """Глаза и улыбка Тени поверх головы силуэта (в тех же локальных координатах)."""
    if alpha <= 0.01:
        return
    cv.save()
    cv.translate(j.Hd[0], j.Hd[1])
    cv.rotate(math.degrees(j.head_ang))
    o = eyes
    for ex, ew in ((2 + look[0] * 3, 11), (24 + look[0] * 3, 8)):
        ey = 0 + look[1] * 2
        h = 6.5 * o
        crescent = path_spec([(ex - ew, ey + 1, "s"), (ex - ew * 0.2, ey - h), (ex + ew, ey - 2, "s"),
                              (ex + ew * 0.1, ey - h * 0.25)])
        glow(cv, ex, ey - 2, 26, "#cfe3ff", 0.35 * alpha * o)
        cv.drawPath(crescent, P("#f4f8ff", alpha * clamp(o * 1.5)))
    # ухмылка
    if grin > 0.02:
        open_ = 4 + talk * 10
        w0, w1 = -6, 34
        top = [(lerp(w0, w1, u), 22 - 8 * math.sin(u * math.pi) * 0.25 - (u ** 2) * 9 * grin) for u in
               [i / 10 for i in range(11)]]
        bot = [(lerp(w1, w0, u), 22 + open_ * math.sin(u * math.pi) - ((1 - u) ** 2) * 9 * grin + 3) for u in
               [i / 10 for i in range(11)]]
        mouth = spline(top + bot, k=0.7)
        glow(cv, 14, 22, 40, "#cfe3ff", 0.22 * alpha * grin)
        cv.drawPath(mouth, P("#eef4ff", alpha * grin))
        cv.save()
        cv.clipPath(mouth, skia.ClipOp.kIntersect, True)
        # зубы-пилы: тёмные треугольники
        for k in range(9):
            xx = lerp(w0 + 2, w1 - 2, k / 8)
            cv.drawPath(poly([(xx - 2.6, 40), (xx + 2.6, 40), (xx, 22 + (2 if k % 2 else -1))]), P("#05050a", alpha))
            cv.drawPath(poly([(xx + 1, 0), (xx + 4.6, 0), (xx + 2.8, 21 + open_ * 0.3)]), P("#05050a", alpha))
        cv.restore()
    cv.restore()


# --------------------------------------------------------------------------- #
# Рабочий из Копоти (на скелете Сыча: свой плащ, кепка, щетина)
# --------------------------------------------------------------------------- #
WORKER_BASE = dict(sych.BASE_PAL)
WORKER_BASE.update(coat="#4b3a2c", coat_dk="#2c2119", coat_hi="#6c5642", lining="#3b2f28", patch="#3a3d44",
                   sweater="#5b5446", sweater_dk="#3f3a31", pants="#3a3632", boot="#3a2a1e", skin="#d9ad90",
                   hair="#3b322c", streak="#3b322c")


def worker_pal(tint):
    pal = {}
    for k, v in WORKER_BASE.items():
        c = col(v)
        pal[k] = (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2])
    pal["iris_n"] = pal["iris_f"]
    pal["vial_a"] = pal["vial_b"] = (0, 0, 0)
    pal["_shadow"] = False
    return pal


def worker_head(cv, j: Joints, f, pal, L, t, wind=(0, 0), detail=True):
    cv.save()
    cv.translate(j.Hd[0], j.Hd[1])
    cv.rotate(math.degrees(j.head_ang))
    skull = spline([(2, -32), (22, -27), (30, -10), (31, 6), (29, 18), (22, 31), (8, 37), (-8, 31), (-20, 20),
                    (-29, 4), (-29, -14), (-16, -28)])
    shaded(cv, skull, pal["skin"], L, depth=10, rim_w=3, soft=3.5)
    # щетина
    cv.save()
    cv.clipPath(skull, skia.ClipOp.kIntersect, True)
    cv.drawPath(spline([(-14, 14), (6, 20), (30, 16), (28, 40), (-10, 40)]), P("#3a2f2a", 0.45, blur=2))
    cv.restore()
    ear = ellipse(-15, 4, 6, 9)
    shaded(cv, ear, pal["skin"], L, depth=3, rim_w=1.5, soft=1.5)
    # глаза — усталые, испуганные
    o = clamp(f["open"] * (1 - f["blink"]))
    for (ex, ey, w) in ((6, 2, 7.5), (24, 1, 5)):
        eye = ellipse(ex, ey, w, 4.6 * o + 0.4)
        cv.drawPath(eye, P(pal["eye_white"]))
        cv.drawCircle(ex + 2 + f["look"][0] * 2, ey, 2.8 * min(1, o + 0.2), P("#1a1410"))
        cv.drawPath(spline([(ex - w, ey - 1), (ex, ey - 6 * o - 1), (ex + w, ey - 2)], closed=False),
                    P(pal["lash"], 1, stroke=2))
        cv.drawPath(spline([(ex - w, ey - 10 - 3 * f["bn"]), (ex + w * 0.3, ey - 13 - 4 * f["bn"]),
                            (ex + w, ey - 9 - 3 * f["bn"])], closed=False), P("#2a221e", 1, stroke=3))
        cv.drawPath(spline([(ex - w * 0.6, ey + 6), (ex + w * 0.6, ey + 7)], closed=False),
                    P(pal["skin_sh"], 0.6, stroke=1.2))
    # нос картошкой и рот
    nose = path_spec([(27, -2), (36, 12), (31, 18), (24, 15)])
    shaded(cv, nose, pal["skin"], L, depth=3, rim_w=1.5, soft=1.2)
    mo = f["mouth"]
    cv.drawPath(ellipse(20, 26 + mo * 3, 6, 1.2 + mo * 6), P(pal["mouth"]))
    # кепка
    cap = path_spec([(-30, -8), (-26, -30), (2, -42), (26, -32), (34, -16), (-28, -6)])
    shaded(cv, cap, cmul(pal["coat"], 0.9), L, depth=6, rim_w=2, soft=2)
    visor = path_spec([(18, -18, "s"), (50, -14), (46, -8, "s"), (16, -10)])
    shaded(cv, visor, cmul(pal["coat_dk"], 1.0), L, depth=3, rim_w=1.4, soft=1)
    cv.drawPath(spline([(-26, -14), (4, -20), (30, -17)], closed=False), P("#000000", 0.3, stroke=1.5))
    cv.restore()


# --------------------------------------------------------------------------- #
# Искра: крохотный кусочек солнца с детским лицом
# --------------------------------------------------------------------------- #
def spark(cv, x, y, r, t, talk=0.0, mood="scared", look=(0.0, 0.0), power=1.0, blink_v=0.0):
    pw = power * (0.92 + 0.08 * math.sin(t * 7.0))
    # ореол и лучи
    glow(cv, x, y, r * 16, "#ff8a2a", 0.28 * pw)
    glow(cv, x, y, r * 7, "#ffb04a", 0.5 * pw)
    # тонкие лучи короны (много, мягкие, медленно вращаются)
    for k in range(28):
        a = k / 28 * TAU + t * 0.12 + 0.06 * math.sin(t * 1.3 + k)
        ln = r * (0.7 + 0.9 * (0.5 + 0.5 * math.sin(t * 2.1 + k * 2.7)) * (1.0 if k % 2 else 0.55))
        p0 = (x + math.cos(a) * r * 1.02, y + math.sin(a) * r * 1.02)
        p1 = (x + math.cos(a) * (r + ln), y + math.sin(a) * (r + ln))
        cv.drawPath(taper([p0, mixp(p0, p1, 0.5), p1], [r * 0.09, r * 0.05, 0.3]),
                    P("#ffe2a0", 0.22 * pw, blend="add", blur=max(1.0, r * 0.03)))
    # языки пламени-«чуб»: изогнутые, двухцветные
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * 0.32 + 0.08 * math.sin(t * 3.3 + k)
        ln = r * (0.45 + 0.35 * (1 - abs(k - 3) / 3)) * (0.85 + 0.15 * math.sin(t * 8 + k * 1.7))
        p0 = (x + math.cos(a) * r * 0.82, y + math.sin(a) * r * 0.82)
        bend = r * 0.18 * math.sin(t * 5 + k * 1.3)
        mid = (x + math.cos(a) * (r + ln * 0.45) - math.sin(a) * bend, y + math.sin(a) * (r + ln * 0.45))
        tip = (x + math.cos(a) * (r + ln) + bend * 1.4, y + math.sin(a) * (r + ln))
        cv.drawPath(taper([p0, mid, tip], [r * 0.34, r * 0.2, 0.4]), P("#ffb347", 0.85 * pw, blur=max(1.0, r * 0.02)))
        cv.drawPath(taper([p0, mid, tip], [r * 0.16, r * 0.08, 0.2]), P("#fff3c4", 0.9 * pw))
    body = circle(x, y, r)
    cv.drawPath(body, P("#ffffff", shader=rad((x - r * 0.25, y - r * 0.3), r * 1.2,
                                              [(0, "#fffef5", 1), (0.55, "#ffe39a", 1), (1, "#ffad3d", 1)])))
    glow(cv, x, y, r * 2.2, "#fff4cf", 0.6 * pw)
    # лицо
    o = clamp(1 - blink_v)
    for sx in (-1, 1):
        ex, ey = x + sx * r * 0.34 + look[0] * r * 0.08, y - r * 0.02 + look[1] * r * 0.06
        eh = r * 0.27 * (1.15 if mood == "scared" else 1.0) * o + 0.6
        cv.drawPath(ellipse(ex, ey, r * 0.17, eh), P("#3b1606"))
        if o > 0.3:
            cv.drawCircle(ex + r * 0.06, ey - eh * 0.45, r * 0.07, P("#ffffff", 0.95))
            cv.drawCircle(ex - r * 0.05, ey + eh * 0.35, r * 0.035, P("#ffffff", 0.7))
        # бровки домиком
        if mood in ("scared", "sad"):
            cv.drawPath(poly([(ex - sx * r * 0.16, ey - eh - r * 0.2), (ex + sx * r * 0.16, ey - eh - r * 0.1)],
                             closed=False), P("#7a3410", 0.9, stroke=max(1.0, r * 0.06)))
    # щёчки
    for sx in (-1, 1):
        cv.drawCircle(x + sx * r * 0.55, y + r * 0.3, r * 0.16, P("#ff8a5c", 0.45, blur=r * 0.08))
    mo = clamp(talk)
    if mo > 0.05:
        cv.drawPath(ellipse(x, y + r * 0.42, r * 0.11 + mo * r * 0.05, r * 0.04 + mo * r * 0.14), P("#7a2a08"))
    else:
        my = r * (0.40 if mood == "sad" else 0.52)
        cv.drawPath(spline([(x - r * 0.12, y + r * 0.45), (x, y + my), (x + r * 0.12, y + r * 0.45)],
                           closed=False), P("#7a2a08", 1, stroke=max(1.0, r * 0.05)))
    _ = smooth
