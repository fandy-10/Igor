"""Сыч — главный герой. 17 лет, вор света из Копоти.

Изюминки: разные глаза (левый — янтарный и тлеет, правый — стальной), белая прядь в чёрных
вихрах, шрам поперёк переносицы и зарубка в брови, сколотый зуб в ухмылке, веснушки,
серебряное колечко в ухе. Одежда: длинный бирюзовый плащ с красной подкладкой и заплатами,
стоячий воротник, вязаный ржавый шарф, кожаная перевязь с флаконами краденого света,
митенки, латунные гогглы на лбу, высокие ботинки с пряжками.

Рисуется в локальных координатах скелета (rig.Joints), см. draw().
"""
from __future__ import annotations

import math

import skia

from core import (P, Light, add, inter, capsule, circle, clamp, cmix, cmul, col, diff, ellipse, glow, lerp, mixp, moved,
                  norm, path_spec, perp, poly, rad, rot, shaded, spline, sub, taper, length, vnoise, fbm, TAU)
from rig import Joints

BASE_PAL = dict(
    skin="#ecc3a7", skin_sh="#a8705f", blush="#d98c7a", lip="#b9675d", mouth="#3a1316", teeth="#f1e9dc",
    hair="#17161f", hair_hi="#55698f", streak="#efe9df",
    coat="#25443f", coat_dk="#15292a", coat_hi="#3d6862", lining="#7a241d", patch="#5d4733", stitch="#dcc79c",
    sweater="#3b3a48", sweater_dk="#2a2934", scarf="#b03d2c", scarf_dk="#7e2619", scarf_hi="#d8643f",
    pants="#2d2c35", pants_patch="#4c4339", boot="#553623", boot_dk="#2e1d13", sole="#18120e", brass="#d1a254",
    glove="#3e2c23", glove_hi="#6b4b38", strap="#62402a", glass="#a9cad6",
    iris_n="#ffb02e", iris_f="#8fa8bd", eye_white="#f0e6dc", lash="#141018", brow="#1b1820", scar="#f1b9aa",
    silver="#dfe6ee", lens="#e88b2a", vial_a="#ffb347", vial_b="#7fd6ff",
)

FACE = dict(open=1.0, look=(0.25, 0.0), bn=0.15, bf=0.55, angry=0.0, sad=0.0, mouth=0.0, smile=0.45, smirk=0.7,
            teeth=0.0, blink=0.0, squint=0.0, glow=1.0, jaw=0.0, o=0.0)

EXPR = {
    "smirk": dict(smile=0.45, smirk=0.8, bn=0.1, bf=0.6, squint=0.15),
    "grin": dict(smile=1.0, smirk=0.5, bn=0.3, bf=0.5, teeth=1.0, mouth=0.25, squint=0.3),
    "cocky": dict(smile=0.7, smirk=1.0, bn=-0.1, bf=0.8, squint=0.35, teeth=0.6, mouth=0.1),
    "shock": dict(smile=-0.2, smirk=0.0, bn=1.0, bf=1.0, open=1.25, mouth=0.55, o=1.0),
    "nervous": dict(smile=0.25, smirk=0.3, bn=0.7, bf=0.4, sad=0.6, teeth=1.0, mouth=0.15),
    "focus": dict(smile=0.0, smirk=0.2, bn=-0.2, bf=-0.1, angry=0.5, squint=0.3),
    "whisper": dict(smile=0.15, smirk=0.4, bn=0.25, bf=0.35, squint=0.1),
    "awe": dict(smile=0.0, smirk=0.0, bn=0.8, bf=0.9, open=1.15, mouth=0.25, o=0.6),
    "neutral": dict(smile=0.1, smirk=0.2, bn=0.0, bf=0.1),
}


def face(name="smirk", **kw):
    f = dict(FACE)
    f.update(EXPR.get(name, {}))
    f.update(kw)
    return f


def make_pal(tint=(1, 1, 1), shadow_mode=False, warm=0.0):
    if shadow_mode:
        return {k: "#040408" for k in BASE_PAL} | {"_shadow": True}
    out = {}
    for k, v in BASE_PAL.items():
        c = col(v)
        c = (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2])
        if warm:
            c = cmix(c, (c[0] * 1.25 + 0.04, c[1] * 1.05 + 0.02, c[2] * 0.8), warm)
        out[k] = c
    # глаз и свечение не гаснут в темноте полностью
    out["iris_n"] = cmix(out["iris_n"], col(BASE_PAL["iris_n"]), 0.75)
    out["vial_a"] = col(BASE_PAL["vial_a"])
    out["vial_b"] = col(BASE_PAL["vial_b"])
    out["_shadow"] = False
    return out


# --------------------------------------------------------------------------- #
# Кисти рук
# --------------------------------------------------------------------------- #
FINGERS = {  # (база x, длины фаланг)
    0: (-6.2, (9.5, 6.5, 5.5)),
    1: (-2.1, (10.5, 7.2, 6.0)),
    2: (2.0, (10.0, 7.0, 5.8)),
    3: (5.9, (8.2, 5.8, 5.0)),
}
CURLS = {
    "relax": [(0.35, 0.45, 0.3)] * 4,
    "open": [(-0.12, 0.05, 0.05), (-0.04, 0.04, 0.04), (0.04, 0.04, 0.04), (0.12, 0.06, 0.05)],
    "grip": [(1.0, 1.0, 0.8)] * 4,
    "fist": [(1.55, 1.75, 1.3)] * 4,
    "point": [(1.55, 1.75, 1.3), (1.55, 1.75, 1.3), (1.5, 1.7, 1.3), (0.0, 0.05, 0.0)],
    "salute": [(1.55, 1.75, 1.3), (1.55, 1.75, 1.3), (0.0, 0.02, 0.0), (0.0, 0.02, 0.0)],
    "claw": [(0.6, 0.9, 0.8)] * 4,
}


def draw_hand(cv, x, y, ang, shape, pal, L: Light, far=False, s=1.0):
    """Кисть в митенке. ang — поворот на экране (0 — пальцы вниз). Большой палец — со стороны +x."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cv.scale(s, s)
    shadow = pal["_shadow"]
    dk = 1.4 if far else 1.0
    curls = CURLS.get(shape, CURLS["relax"])
    palm = path_spec([(-8.5, -1), (8.5, -1), (10, 9), (9.2, 17.5), (-8.5, 18.5), (-9.8, 8)])
    order = [0, 1, 2, 3] if not far else [3, 2, 1, 0]
    # большой палец позади ладони при «grip» и «fist» рисуется после
    def finger(i):
        bx, lens = FINGERS[i]
        a = 0.0
        p0 = (bx, 17.0)
        rads = (3.7, 3.3, 2.9)
        for k in range(3):
            a += curls[i][k]
            d = (math.sin(a) * lens[k], math.cos(a) * lens[k])
            p1 = add(p0, d)
            c = pal["glove"] if k == 0 else pal["skin"]
            seg = capsule(p0, p1, rads[k], rads[k] * 0.92)
            if shadow:
                cv.drawPath(seg, P(c))
            else:
                shaded(cv, seg, c, L, depth=2.5, rim_w=1.4, soft=1.0, dark=dk)
                if k == 0:
                    cv.drawPath(seg, P("#000000", 0.25, stroke=0.8))
                if k == 2:
                    nail = circle(p1[0] - d[0] * 0.25, p1[1] - d[1] * 0.25, 1.4)
                    cv.drawPath(nail, P("#ffffff", 0.18))
            p0 = p1

    def thumb():
        tc = {"fist": (1.4, 0.9), "grip": (0.9, 0.7), "salute": (1.5, 1.0), "point": (1.2, 0.8),
              "open": (-0.6, 0.2), "relax": (-0.2, 0.4), "claw": (0.2, 0.7)}.get(shape, (0.0, 0.3))
        p0 = (8.5, 5.0)
        a = -0.75 + tc[0] * 0.8
        lens = (8.5, 7.0)
        for k in range(2):
            a += tc[1] if k else 0
            d = (math.sin(a) * lens[k], math.cos(a) * lens[k])
            p1 = add(p0, d)
            seg = capsule(p0, p1, 4.0 - k * 0.6, 3.4 - k * 0.6)
            c = pal["glove"] if k == 0 else pal["skin"]
            if shadow:
                cv.drawPath(seg, P(c))
            else:
                shaded(cv, seg, c, L, depth=2.5, rim_w=1.4, soft=1.0, dark=dk)
            p0 = p1

    if shape in ("fist", "salute", "point"):
        for i in order:
            finger(i)
        if shadow:
            cv.drawPath(palm, P(pal["glove"]))
        else:
            shaded(cv, palm, pal["glove"], L, depth=4, rim_w=1.6, soft=1.4, dark=dk)
        thumb()
    else:
        if shadow:
            cv.drawPath(palm, P(pal["glove"]))
        else:
            shaded(cv, palm, pal["glove"], L, depth=4, rim_w=1.6, soft=1.4, dark=dk)
        thumb()
        for i in order:
            finger(i)
    if not shadow:
        # шов и заклёпка митенки
        cv.drawPath(poly([(-8, 5), (8.5, 4)], closed=False), P(pal["stitch"], 0.45, stroke=0.9))
        cv.drawCircle(-5.5, 10, 1.2, P(pal["brass"], 0.8))
    cv.restore()


# --------------------------------------------------------------------------- #
# Ноги
# --------------------------------------------------------------------------- #
def draw_leg(cv, Hp, K, A, foot_rot, pal, L, far=False, t=0.0, detail=True):
    dk = 1.5 if far else 1.0
    shadow = pal["_shadow"]
    pants = pal["pants"]

    def fill(path, c, depth=7, rw=2.4):
        if shadow:
            cv.drawPath(path, P(c))
        else:
            shaded(cv, path, c, L, depth=depth, rim_w=rw, soft=2.0, dark=dk)

    thigh = capsule(Hp, K, 16.5, 12.5)
    shin_top = K
    fill(thigh, pants)
    shin = capsule(shin_top, A, 12.5, 9.5)
    fill(shin, pants)
    d = norm(sub(A, K))
    n = perp(d)
    if detail and not shadow:
        # складки на сгибе колена и у бедра
        kd = norm(sub(K, Hp))
        kn = perp(kd)
        for k in (-1, 1):
            q0 = add(K, kn, 9 * k)
            q1 = add(add(K, kd, -10), kn, 5 * k)
            cv.drawPath(poly([q0, q1], closed=False), P("#000000", 0.35, stroke=1.4))
        if not far:
            patch = spline([add(add(K, kd, -14), kn, -2), add(add(K, kd, -12), kn, 10),
                            add(add(K, d, 8), n, 10), add(add(K, d, 9), n, -3)], k=0.6)
            shaded(cv, patch, pal["pants_patch"], L, depth=4, rim_w=1.5, soft=1.5)
            cv.drawPath(patch, P(pal["stitch"], 0.55, stroke=1.0))
    # голенище
    b0 = add(K, sub(A, K), 0.30)
    shaft = capsule(b0, A, 13.6, 12.0)
    fill(shaft, pal["boot"], depth=6)
    if detail and not shadow:
        # отворот голенища
        cuff = capsule(add(b0, d, -2), add(b0, d, 9), 14.4, 14.0)
        fill(cuff, pal["boot_dk"], depth=5)
        cv.drawPath(poly([add(add(b0, d, 9), n, 13), add(add(b0, d, 9), n, -13)], closed=False),
                    P(pal["stitch"], 0.35, stroke=1.0))
        # ремешок с пряжкой
        m = add(b0, sub(A, b0), 0.55)
        band = poly([add(add(m, d, -3), n, 13), add(add(m, d, 3), n, 13), add(add(m, d, 3), n, -13),
                     add(add(m, d, -3), n, -13)])
        cv.drawPath(band, P(pal["boot_dk"]))
        bk = add(m, n, 7 if not far else -7)
        cv.drawPath(poly([add(add(bk, d, -4), n, -3), add(add(bk, d, 4), n, -3), add(add(bk, d, 4), n, 3),
                          add(add(bk, d, -4), n, 3)]), P(pal["brass"], 0.95, stroke=1.6))
    # стопа
    cv.save()
    cv.translate(A[0], A[1])
    cv.rotate(math.degrees(foot_rot))
    foot = path_spec([(-11, -10), (6, -10), (19, -3), (30, 3), (35, 9), (34, 14, "s"), (-13, 14, "s"), (-14, 2)])
    fill(foot, pal["boot"], depth=5)
    if not shadow:
        sole = path_spec([(-14, 12, "s"), (35, 12, "s"), (35, 15.5), (32, 18.5, "s"), (-1, 18.5, "s"),
                          (-1, 20.5, "s"), (-14, 20.5, "s")])
        cv.drawPath(sole, P(pal["sole"]))
        if detail:
            for i in range(4):
                x0 = 4 + i * 4.2
                cv.drawPath(poly([(x0, -7 + i * 2.1), (x0 + 5, -3 + i * 2.1)], closed=False),
                            P(pal["stitch"], 0.5, stroke=1.1))
            cv.drawPath(spline([(22, 4), (30, 5), (33, 10)], closed=False), P(pal["coat_hi"], 0.25, stroke=1.4))
    else:
        cv.drawPath(poly([(-14, 12), (35, 12), (33, 19), (-14, 20)]), P(pal["sole"]))
    cv.restore()


# --------------------------------------------------------------------------- #
# Руки (рукава)
# --------------------------------------------------------------------------- #
def draw_arm(cv, S, E, Wr, hand_rot, shape, pal, L, far=False, hold=None, detail=True):
    dk = 1.5 if far else 1.0
    shadow = pal["_shadow"]

    def fill(path, c, depth=7, rw=2.4):
        if shadow:
            cv.drawPath(path, P(c))
        else:
            shaded(cv, path, c, L, depth=depth, rim_w=rw, soft=2.0, dark=dk)

    d = norm(sub(Wr, E))
    n = perp(d)
    wr2 = add(Wr, d, -3)
    if hold is not None and hold.get("behind", False):
        hold["fn"](cv)
    upper = capsule(S, E, 15.0, 12.0)
    fill(upper, pal["coat"])
    fore = capsule(E, wr2, 12.0, 11.0)
    fill(fore, pal["coat"])
    if detail and not shadow:
        ud = norm(sub(E, S))
        un = perp(ud)
        # складки на локте
        for k, ln in ((1, 9), (-1, 7)):
            cv.drawPath(spline([add(add(E, ud, -8), un, 8 * k), add(E, un, 3 * k), add(add(E, d, 7), n, 7 * k)],
                               closed=False), P("#000000", 0.3, stroke=1.3))
        if not far:
            pt = ellipse(E[0] - un[0] * 3, E[1] - un[1] * 3, 8, 6, math.atan2(ud[1], ud[0]))
            shaded(cv, pt, pal["patch"], L, depth=3, rim_w=1.2, soft=1.2)
            cv.drawPath(pt, P(pal["stitch"], 0.6, stroke=0.9))
    # отворот манжеты с подкладкой
    c0, c1 = add(wr2, d, -15), add(wr2, d, -1)
    cuff = capsule(c0, c1, 13.2, 12.6)
    fill(cuff, pal["coat_dk"], depth=5)
    if not shadow:
        cv.drawPath(poly([add(c1, n, 12.5), add(c1, n, -12.5)], closed=False), P(pal["lining"], 0.9, stroke=2.2))
    draw_hand(cv, Wr[0], Wr[1], hand_rot, shape, pal, L, far=far)
    if hold is not None and not hold.get("behind", False):
        hold["fn"](cv)


# --------------------------------------------------------------------------- #
# Ткань: плащ и шарф
# --------------------------------------------------------------------------- #
def flow_vec(wind, vel, t, seed=0.0):
    """Куда тянет ткань: ветер + встречный поток от движения, с порывами."""
    gust = 0.75 + 0.35 * fbm(t * 0.8, seed)
    return (wind[0] * gust - vel[0] * 0.0022, wind[1] * gust - vel[1] * 0.0022)


def cloth_chain(start, n, seg, flow, t, seed=0.0, flutter=0.35, stiff=0.0, base_dir=(0.0, 1.0)):
    fx, fy = flow
    mag = min(1.6, math.hypot(fx, fy))
    pts = [start]
    p = start
    for i in range(n):
        k = (i + 1) / n
        g = norm((base_dir[0] * (1 - stiff) + fx * mag * 0.9, base_dir[1] * (1 - stiff) + fy * mag * 0.9 + 0.35))
        ang = math.atan2(g[1], g[0]) + flutter * mag * k * math.sin(t * 8.5 - i * 0.9 + seed) \
            + 0.12 * vnoise(t * 3 + i * 0.7, seed)
        p = (p[0] + math.cos(ang) * seg, p[1] + math.sin(ang) * seg)
        pts.append(p)
    return pts


def draw_scarf_tail(cv, pts, pal, L, w0=17, w1=12, shadow=False):
    n = len(pts)
    widths = [lerp(w0, w1, i / (n - 1)) for i in range(n)]
    path = taper(pts, widths)
    if shadow:
        cv.drawPath(path, P(pal["scarf"]))
        return
    shaded(cv, path, pal["scarf"], L, depth=6, rim_w=2.2, soft=2.0)
    cv.save()
    cv.clipPath(path, skia.ClipOp.kIntersect, True)
    # вязаные полосы и рубчик
    for i in range(1, n - 1):
        a, b = pts[i - 1], pts[i + 1]
        d = norm(sub(b, a))
        nn = perp(d)
        w = widths[i]
        if i % 3 == 0:
            q = pts[i]
            cv.drawPath(poly([add(q, nn, w), add(q, nn, -w)], closed=False), P(pal["scarf_dk"], 0.9, stroke=4.5))
        q = add(pts[i], d, 4)
        cv.drawPath(poly([add(q, nn, w * 0.5), add(q, nn, -w * 0.5)], closed=False), P("#000000", 0.18, stroke=1))
    cv.restore()
    # бахрома
    end, prev = pts[-1], pts[-2]
    d = norm(sub(end, prev))
    nn = perp(d)
    for k in range(-3, 4):
        b = add(end, nn, k * w1 / 7)
        e = add(add(b, d, 9 + 2 * math.sin(k * 1.7)), nn, k * 0.8)
        cv.drawPath(poly([b, e], closed=False), P(pal["scarf_dk"], 0.95, stroke=2.0))


# --------------------------------------------------------------------------- #
# Голова
# --------------------------------------------------------------------------- #
OUT_FRONT = [(0, -35), (20, -30), (29, -14), (30, 2), (27, 16), (19, 29), (0, 37), (-19, 29), (-27, 16), (-30, 2),
             (-29, -14), (-20, -30)]
OUT_TQ = [(4, -35), (23, -29), (31, -13), (31.5, 1), (30, 13), (24, 27), (13, 36), (-5, 31), (-18, 21), (-28, 6),
          (-30, -12), (-18, -30)]


def _lp(a, b, t):
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t))


def draw_eye(cv, c, w, h, f, pal, L, iris, glow_k=0.0, far=False, t=0.0):
    o = clamp(f["open"] * (1 - f["blink"]) * (1 - 0.45 * f["squint"]), 0, 1.3)
    hh = h * o
    lx, ly = f["look"]
    if hh < 1.2:
        # закрытый глаз — линия ресниц
        cv.drawPath(spline([(c[0] - w, c[1]), (c[0], c[1] + 2.2), (c[0] + w, c[1] - 0.5)], closed=False),
                    P(pal["lash"], 1, stroke=2.4))
        return
    inner, outer = (c[0] - w, c[1] + 0.5), (c[0] + w, c[1] - 1.2)
    top1, top2 = (c[0] - w * 0.35, c[1] - hh), (c[0] + w * 0.45, c[1] - hh * 0.92)
    bot1, bot2 = (c[0] + w * 0.45, c[1] + hh * 0.58), (c[0] - w * 0.4, c[1] + hh * 0.62)
    eye = path_spec([(inner[0], inner[1], "s"), top1, top2, (outer[0], outer[1], "s"), bot1, bot2])
    cv.drawPath(eye, P(pal["eye_white"]))
    cv.save()
    cv.clipPath(eye, skia.ClipOp.kIntersect, True)
    r = w * 0.56
    ic = (c[0] + lx * w * 0.38, c[1] + ly * hh * 0.35 + 0.6)
    cv.drawCircle(ic[0], ic[1], r, P(iris, shader=rad(ic, r, [(0, cmix(iris, "#ffffff", 0.35), 1),
                                                                 (0.65, iris, 1), (1, cmul(iris, 0.45), 1)])))
    # радужка: штрихи
    for k in range(10):
        a = k / 10 * TAU
        cv.drawPath(poly([add(ic, (math.cos(a) * r * 0.5, math.sin(a) * r * 0.5)),
                          add(ic, (math.cos(a) * r * 0.92, math.sin(a) * r * 0.92))], closed=False),
                    P(cmul(iris, 0.6), 0.35, stroke=0.7))
    cv.drawCircle(ic[0], ic[1], r * 0.44, P("#07060a"))
    cv.drawCircle(ic[0] + r * 0.35, ic[1] - r * 0.4, r * 0.26, P("#ffffff", 0.95))
    cv.drawCircle(ic[0] - r * 0.3, ic[1] + r * 0.35, r * 0.12, P("#ffffff", 0.6))
    # тень от века
    cv.drawPath(moved(eye, 0, -hh * 0.75), P(pal["skin_sh"], 0.55, blur=1.6, blend="mul"))
    cv.restore()
    if glow_k > 0:
        glow(cv, ic[0], ic[1], r * 4.5, iris, 0.35 * glow_k)
        glow(cv, ic[0], ic[1], r * 1.6, iris, 0.5 * glow_k)
    # линия ресниц (жирная) с хвостиком
    lash = path_spec([(inner[0], inner[1], "s"), top1, top2, (outer[0] + 2.5, outer[1] - 1.5, "s")], closed=False)
    cv.drawPath(lash, P(pal["lash"], 1, stroke=2.6))
    cv.drawPath(spline([(outer[0] - 1, outer[1] - 1), (outer[0] + 3.5, outer[1] - 3.5)], closed=False),
                P(pal["lash"], 1, stroke=1.8))
    cv.drawPath(spline([bot1, bot2, (inner[0] + 1, inner[1])], closed=False), P(pal["lash"], 0.45, stroke=1.0))
    # мешки под глазами (не выспался — он же вор)
    cv.drawPath(spline([(c[0] - w * 0.6, c[1] + hh * 0.9 + 3), (c[0] + w * 0.2, c[1] + hh * 0.95 + 4.5),
                        (c[0] + w * 0.8, c[1] + hh * 0.7 + 3)], closed=False), P(pal["skin_sh"], 0.45, stroke=1.1))


def draw_head(cv, j: Joints, f, pal, L: Light, t, wind=(-1, 0), detail=True):
    shadow = pal["_shadow"]
    tq = clamp(j.p.get("turn", 1.0))
    cv.save()
    cv.translate(j.Hd[0], j.Hd[1])
    cv.rotate(math.degrees(j.head_ang))
    out = [_lp(a, b, tq) for a, b in zip(OUT_FRONT, OUT_TQ)]
    skull = spline(out, k=1.0)
    wl = wind

    # --- волосы сзади ---
    back = []
    for k in range(13):
        a = math.radians(lerp(-170, 70, k / 12))
        rr = 37 + 5 * math.sin(k * 2.3)
        back.append((math.sin(a) * rr - 2, -math.cos(a) * rr - 1))
    back += [(-6, 14), (-24, 12)]
    hair_back = spline(back, k=1.0)
    if shadow:
        cv.drawPath(hair_back, P(pal["hair"]))
    else:
        shaded(cv, hair_back, pal["hair"], L, depth=9, rim_w=3, soft=3)
    # колючие пряди назад/вверх
    locks = [(-165, 26, 13, 0.35), (-140, 30, 14, 0.3), (-115, 27, 13, 0.25), (-90, 25, 12, 0.2),
             (-62, 28, 13, 0.1), (-35, 24, 12, 0.0), (-10, 22, 12, -0.15), (15, 20, 11, -0.25)]
    for i, (ad, ln, wd, bend) in enumerate(locks):
        a = math.radians(ad)
        root = (math.sin(a) * 30, -math.cos(a) * 30)
        dirv = (math.sin(a - 0.5) * 1.0, -math.cos(a - 0.5) * 1.0)
        sway = 0.6 + 0.4 * math.sin(t * 6.3 + i * 1.3)
        tip = add(add(root, dirv, ln), wl, 5 * sway)
        mid = add(mixp(root, tip, 0.5), perp(norm(sub(tip, root))), bend * ln * 0.5)
        lock = taper([root, mid, tip], [wd, wd * 0.6, 0.8])
        if shadow:
            cv.drawPath(lock, P(pal["hair"]))
        else:
            shaded(cv, lock, pal["hair"], L, depth=5, rim_w=2.2, soft=1.5)

    # --- ухо ---
    ear_c = _lp((-30, 5), (-15, 4), tq)
    ear = path_spec([(ear_c[0] + 3, ear_c[1] - 9), (ear_c[0] - 6, ear_c[1] - 7), (ear_c[0] - 7, ear_c[1] + 3),
                     (ear_c[0] - 2, ear_c[1] + 10), (ear_c[0] + 4, ear_c[1] + 7)])
    if shadow:
        cv.drawPath(ear, P(pal["skin"]))
    else:
        shaded(cv, skull, pal["skin"], L, depth=10, rim_w=3, soft=3.5)
        shaded(cv, ear, pal["skin"], L, depth=4, rim_w=2, soft=1.5)
        cv.drawPath(spline([(ear_c[0] - 3, ear_c[1] - 4), (ear_c[0] - 4, ear_c[1] + 2), (ear_c[0] - 1, ear_c[1] + 6)],
                           closed=False), P(pal["skin_sh"], 0.8, stroke=1.4))
        # серебряное колечко
        cv.drawCircle(ear_c[0] - 2, ear_c[1] + 11.5, 2.8, P(pal["silver"], 0.95, stroke=1.3))
        glow(cv, ear_c[0] - 3, ear_c[1] + 9.5, 4, "#ffffff", 0.25)
    if shadow:
        cv.drawPath(skull, P(pal["skin"]))

    # --- шапка волос поверх макушки (линия роста волос, висок, затылок) ---
    big = spline([(x * 1.07, y * 1.07 - 1.5) for x, y in out], k=1.0)
    cap_pts = [(-48, -70), (50, -70), (48, -12), (lerp(24, 33, tq), -13), (lerp(14, 24, tq), -20),
               (lerp(2, 12, tq), -23), (lerp(-8, 2, tq), -20), (lerp(-16, -6, tq), -13), (lerp(-24, -14, tq), -6),
               (lerp(-27, -22, tq), 3), (lerp(-31, -30, tq), 18), (-48, 22)]
    cap = inter(big, spline(cap_pts, k=0.6))
    if shadow:
        cv.drawPath(cap, P(pal["hair"]))
    else:
        shaded(cv, cap, pal["hair"], L, depth=8, rim_w=3, soft=3)
        cv.save()
        cv.clipPath(cap, skia.ClipOp.kIntersect, True)
        for k in range(7):
            a0 = math.radians(-150 + k * 26)
            p0 = (math.sin(a0) * 10, -math.cos(a0) * 10 - 14)
            p1 = (math.sin(a0) * 40, -math.cos(a0) * 40 - 6)
            cv.drawPath(spline([p0, mixp(p0, p1, 0.5), p1], closed=False), P(pal["hair_hi"], 0.4, stroke=1.6))
        # белая прядь — от макушки ко лбу
        cv.drawPath(taper([(lerp(-6, 4, tq), -36), (lerp(2, 12, tq), -28), (lerp(6, 16, tq), -21)], [9, 8, 7]),
                    P(pal["streak"], 0.95))
        cv.restore()

    if not shadow and detail:
        # --- черты лица ---
        eyeN = _lp((-12.5, 2.5), (5.5, 2.0), tq)
        eyeF = _lp((12.5, 2.5), (24.5, 1.0), tq)
        wN, wF = lerp(9.0, 9.0, tq), lerp(9.0, 5.8, tq)
        # тень под чёлкой и на скуле
        cv.save()
        cv.clipPath(skull, skia.ClipOp.kIntersect, True)
        cv.drawPath(ellipse(4, -26, 40, 14), P(pal["skin_sh"], 0.55, blur=6, blend="mul"))
        cv.drawPath(ellipse(_lp((-24, 18), (-12, 20), tq)[0], 20, 16, 12), P(pal["skin_sh"], 0.35, blur=7,
                                                                                    blend="mul"))
        # румянец и веснушки
        for cx in (_lp((-12, 13), (7, 13), tq), _lp((12, 13), (25, 12), tq)):
            cv.drawCircle(cx[0], cx[1], 6.5, P(pal["blush"], 0.22, blur=3.5))
        fr = [(-3, -2), (1, 1), (4, -1), (-1, 3), (7, 2), (-6, 1), (2, 5), (9, -1)]
        nose_x = lerp(0, 27, tq)
        for i, (dx, dy) in enumerate(fr):
            xx = nose_x - 6 + dx * lerp(1.4, 1.0, tq)
            cv.drawCircle(xx, 9 + dy, 0.9 + 0.3 * (i % 2), P(pal["skin_sh"], 0.55))
        cv.restore()

        draw_eye(cv, eyeF, wF, 6.2, f, pal, L, pal["iris_f"], 0.0, far=True, t=t)
        draw_eye(cv, eyeN, wN, 6.6, f, pal, L, pal["iris_n"], f.get("glow", 1.0), t=t)

        # брови
        def brow(c, w, raise_):
            ang = f["angry"] * 3.5 - f["sad"] * 3.0      # внутренний край вниз (злость) / вверх (грусть)
            y0 = c[1] - 10 - raise_ * 4.5
            pts = [(c[0] - w * 1.0, y0 + 1.5 + ang), (c[0], y0 - 1.6 - raise_ * 0.8), (c[0] + w * 1.1, y0 + 1.0)]
            return taper(pts, [3.6, 3.3, 1.4])

        bN = brow(eyeN, wN, f["bn"])
        bF = brow(eyeF, wF, f["bf"])
        cv.drawPath(bF, P(pal["brow"]))
        cv.drawPath(bN, P(pal["brow"]))
        # зарубка-шрам в дальней брови
        cv.drawPath(poly([(eyeF[0] + 1.5, eyeF[1] - 15 - f["bf"] * 4.5), (eyeF[0] + 3.5, eyeF[1] - 6 - f["bf"] * 4.5)],
                         closed=False), P(pal["skin"], 1, stroke=1.8))
        # нос
        tip = _lp((0, 15), (35.5, 13.5), tq)
        top = _lp((0, 1), (27, -1.5), tq)
        wing = _lp((5, 15.5), (26, 16), tq)
        nose = path_spec([(top[0] - 1.5, top[1]), (tip[0] - 1, tip[1] - 3), (tip[0], tip[1]),
                          (tip[0] - 3, tip[1] + 3.2), (wing[0], wing[1], "s"), (top[0] - 3.5, top[1] + 6)])
        if tq > 0.35:
            shaded(cv, nose, pal["skin"], L, depth=3, rim_w=1.6, soft=1.2)
        cv.drawPath(spline([(wing[0] - 1, wing[1] - 3), (wing[0] + 1.5, wing[1] - 0.5), (wing[0] + 4.5, wing[1] + 0.5)],
                           closed=False), P(pal["skin_sh"], 0.9, stroke=1.4))
        if tq < 0.5:
            for sx in (-1, 1):
                cv.drawCircle(tip[0] + sx * 3.2, tip[1] + 1, 1.3, P(pal["skin_sh"], 0.9 * (1 - tq * 2)))
        cv.drawCircle(tip[0] - 1.5, tip[1] - 2.5, 1.6, P("#ffffff", 0.35, blur=0.8))
        # шрам через переносицу
        sc0, sc1 = (top[0] - 8, top[1] + 9), (top[0] + 4, top[1] + 3)
        cv.drawPath(poly([sc0, sc1], closed=False), P(pal["skin_sh"], 0.7, stroke=2.6))
        cv.drawPath(poly([sc0, sc1], closed=False), P(pal["scar"], 0.95, stroke=1.3))
        for k in (0.3, 0.65):
            q = mixp(sc0, sc1, k)
            cv.drawPath(poly([(q[0] - 1, q[1] - 2.2), (q[0] + 1, q[1] + 2.2)], closed=False),
                        P(pal["scar"], 0.8, stroke=0.9))

        # рот
        m = _lp((0, 25.5), (21.5, 25.0), tq)
        mw = lerp(13.0, 10.5, tq)
        mo = clamp(f["mouth"], 0, 1.2)
        sm = f["smile"]
        sk = f["smirk"]
        lc = (m[0] - mw, m[1] - sm * 2.6 + sk * 0.6)
        rc = (m[0] + mw * lerp(1.0, 0.75, tq), m[1] - sm * 2.6 - sk * 4.2)
        rnd = f.get("o", 0.0)
        if rnd > 0:
            lc = (lerp(lc[0], m[0] - mw * 0.5, rnd), lc[1])
            rc = (lerp(rc[0], m[0] + mw * 0.45, rnd), rc[1])
        if mo < 0.06:
            lipline = spline([lc, (m[0] - mw * 0.3, m[1] + sm * 1.4), (m[0] + mw * 0.3, m[1] + sm * 1.2), rc],
                             closed=False)
            cv.drawPath(lipline, P(pal["mouth"], 0.95, stroke=2.0))
            if f.get("teeth", 0) > 0.5 and sm > 0.4:
                tooth = poly([(m[0] - 2, m[1] + 0.2), (m[0] + 5, m[1] - 0.4), (m[0] + 4, m[1] + 1.6), (m[0] - 1, m[1] + 1.8)])
                cv.drawPath(tooth, P(pal["teeth"], 0.9))
        else:
            ob = m[1] + 2 + mo * 13
            top_mid = (m[0], m[1] - 0.8 - mo * 1.5 + sm * 0.8)
            mouth = path_spec([(lc[0], lc[1], "s"), top_mid, (rc[0], rc[1], "s"),
                               (m[0] + mw * 0.45, lerp(rc[1], ob, 0.8)), (m[0] - mw * 0.1, ob),
                               (m[0] - mw * 0.6, lerp(lc[1], ob, 0.75))])
            cv.drawPath(mouth, P(pal["mouth"]))
            cv.save()
            cv.clipPath(mouth, skia.ClipOp.kIntersect, True)
            ty = top_mid[1] + 1
            teeth = poly([(lc[0], ty - 6), (rc[0], ty - 6), (rc[0], ty + 4.2), (lc[0], ty + 4.6)])
            cv.drawPath(teeth, P(pal["teeth"]))
            # сколотый зуб
            cx = m[0] + 2.5
            cv.drawPath(poly([(cx, ty + 4.5), (cx + 2.6, ty + 1.2), (cx + 4.8, ty + 4.5)]), P(pal["mouth"]))
            for k in range(-2, 3):
                xx = m[0] + k * 3.6
                cv.drawPath(poly([(xx, ty - 1), (xx, ty + 4)], closed=False), P("#000000", 0.18, stroke=0.6))
            cv.drawPath(ellipse(m[0] - 1, ob - 1, mw * 0.55, 4 + mo * 2), P("#b6545a", 0.85))
            cv.restore()
            cv.drawPath(mouth, P(pal["mouth"], 0.7, stroke=1.2))
        # нижняя губа и ямочка
        cv.drawPath(spline([(m[0] - mw * 0.45, m[1] + 4 + mo * 13), (m[0] + mw * 0.2, m[1] + 5 + mo * 13)],
                           closed=False), P(pal["lip"], 0.5, stroke=1.6))
        cv.drawPath(spline([(rc[0] + 1, rc[1] - 2), (rc[0] + 2.2, rc[1] + 1)], closed=False),
                    P(pal["skin_sh"], 0.7, stroke=1.1))

    # --- чёлка спереди (и белая прядь) ---
    fringe = [(55, 30, 13, 0.5, "hair"), (68, 31, 12, 0.45, "streak"), (80, 30, 12, 0.4, "hair"),
              (95, 26, 11, 0.35, "hair"), (40, 26, 12, 0.3, "hair"), (73, 24, 5, 0.55, "streak")]
    for i, (ad, ln, wd, bend, cname) in enumerate(fringe):
        a = math.radians(ad + (1 - tq) * -40)
        root = (math.sin(a) * 27 - (1 - tq) * 6, -math.cos(a) * 27 - 6)
        dirv = norm((0.55 + 0.3 * math.sin(i), 1.0))
        sway = 0.5 + 0.5 * math.sin(t * 5.7 + i * 2.1)
        tip = add(add(root, dirv, ln), wl, 3.5 * sway)
        mid = add(mixp(root, tip, 0.45), perp(norm(sub(tip, root))), -bend * ln * 0.45)
        lock = taper([root, mid, tip], [wd, wd * 0.65, 0.7])
        c = pal["streak"] if cname == "streak" else pal["hair"]
        if shadow:
            cv.drawPath(lock, P(c))
        else:
            shaded(cv, lock, c, L, depth=4, rim_w=2, soft=1.3)
            if cname == "hair":
                cv.drawPath(spline([root, mid], closed=False), P(pal["hair_hi"], 0.35, stroke=1.4))

    # --- гогглы на лбу ---
    if not shadow and detail:
        strap = spline([(-31, -12), (-12, -24), (8, -30), (26, -24)], closed=False)
        cv.drawPath(strap, P(pal["strap"], 1, stroke=6.5))
        cv.drawPath(strap, P(pal["stitch"], 0.3, stroke=1))
        lenses = ((lerp(-9, 6, tq), lerp(-31, -32, tq), 8.5), (lerp(9, 20, tq), lerp(-31, -29, tq), lerp(8.5, 6.5, tq)))
        for gx, gy, gr in lenses:
            ring = circle(gx, gy, gr)
            shaded(cv, ring, pal["brass"], L, depth=3, rim_w=1.5, soft=1)
            lensp = circle(gx, gy, gr * 0.7)
            cv.drawPath(lensp, P(pal["lens"], 1, shader=rad((gx - gr * 0.2, gy - gr * 0.2), gr,
                                                            [(0, "#ffd08a", 1), (0.6, pal["lens"], 1),
                                                             (1, cmul(pal["lens"], 0.4), 1)])))
            cv.drawPath(poly([(gx - gr * 0.4, gy + gr * 0.1), (gx + gr * 0.1, gy - gr * 0.45)], closed=False),
                        P("#ffffff", 0.7, stroke=1.6))
    cv.restore()


# --------------------------------------------------------------------------- #
# Персонаж целиком
# --------------------------------------------------------------------------- #
def draw(cv, j: Joints, f: dict, L: Light, t: float, pal=None, wind=(-1.0, 0.0), vel=(0.0, 0.0), hold=None,
         detail=True, coat_len=1.0, head_fn=None, scarf=True, gear=True):
    """Нарисовать Сыча. Холст уже переведён в локальные координаты персонажа (таз — 0,0).
    head_fn, scarf, gear — для других персонажей на том же скелете (свой головной убор, без шарфа/перевязи)."""
    pal = pal or make_pal()
    shadow = pal["_shadow"]
    p = j.p
    flow = flow_vec(wind, vel, t)
    T = j.T

    def fill(path, c, depth=8, rw=2.6, dk=1.0, soft=2.5):
        if shadow:
            cv.drawPath(path, P(c))
        else:
            shaded(cv, path, c, L, depth=depth, rim_w=rw, soft=soft, dark=dk)

    # 1. хвост шарфа (за спиной, по ветру)
    tail_start = T(-11, SP_NECK - 4)
    if scarf:
        tail = cloth_chain(tail_start, 8, 19, flow, t, seed=1.3, flutter=0.4, base_dir=(-0.25, 1.0))
        draw_scarf_tail(cv, tail, pal, L, 17, 12, shadow)

    # 2. задняя пола плаща
    sway = flow[0] * 34
    lift = -abs(flow[0]) * 10 - max(0.0, -flow[1]) * 30
    hem_y = 150 * coat_len
    hem = []
    for k in range(7):
        u = k / 6
        x = lerp(-34, 22, u) + sway * (1 - u * 0.6) + 5 * math.sin(t * 7.3 + u * 5) * min(1.2, abs(flow[0]) + 0.2)
        y = hem_y + lift * (1 - u * 0.5) + 6 * math.sin(t * 6.1 + u * 4.0) * min(1.0, abs(flow[0]))
        hem.append(add(j.P, (x, y)))
    back = [T(-24, 18), T(-25, 4)] + hem + [T(16, 2), T(14, 18)]
    back_path = spline(back, k=0.8)
    fill(back_path, cmul(pal["coat"], 0.78) if not shadow else pal["coat"], dk=1.3)
    if not shadow:
        cv.drawPath(spline(hem, closed=False), P(pal["lining"], 0.95, stroke=3.0))
        # шлица по центру спины
        mid = hem[2]
        cv.drawPath(spline([T(-14, -40), mixp(T(-14, -40), mid, 0.6), mid], closed=False),
                    P("#000000", 0.4, stroke=1.5))

    # 3. дальняя рука, 4. дальняя нога, 5. ближняя нога
    draw_arm(cv, j.Sf, j.Ef, j.Wf, j.hand_f_ang, p["hand_f"], pal, L, far=True, detail=detail)
    draw_leg(cv, j.Hf, j.Kf, j.Af, j.foot_f, pal, L, far=True, t=t, detail=detail)
    draw_leg(cv, j.Hn, j.Kn, j.An, j.foot_n, pal, L, far=False, t=t, detail=detail)

    # 6. туловище: свитер, плащ, лацканы, перевязь
    br = p.get("breathe", 0.0)
    sw = [T(-20, 14), T(-23, 58), T(-15, 79), T(4, 85), T(15, 77), T(21 + br, 54), T(17, 18), T(10, 6)]
    fill(spline(sw, k=0.9), pal["sweater"], depth=7)
    if not shadow and detail:
        for v in range(22, 76, 7):   # рубчик свитера
            cv.drawPath(poly([T(12, v), T(19 + br * 0.5, v + 1)], closed=False), P(pal["sweater_dk"], 0.6, stroke=1.5))
    coat = [T(-26, 2), T(-27, 40), T(-25, 66), T(-20, 79), T(-8, 86), T(6, 84), T(11, 74), T(9, 50), T(12, 24),
            T(14, 2)]
    coat_p = spline(coat, k=0.85)
    fill(coat_p, pal["coat"], depth=10, rw=3)
    if not shadow and detail:
        # заплата на боку со стежками
        pt = path_spec([T(-22, 28), T(-9, 31), T(-10, 46), T(-23, 43)])
        fill(pt, pal["patch"], depth=4, rw=1.5)
        stitches = skia.Paint(AntiAlias=True)
        stitches.setStyle(skia.Paint.kStroke_Style)
        stitches.setStrokeWidth(1.2)
        stitches.setColor4f(skia.Color4f(*pal["stitch"], 0.8))
        stitches.setPathEffect(skia.DashPathEffect.Make([3.0, 2.5], 0))
        cv.drawPath(pt, stitches)
        # швы: плечевой и боковой
        cv.drawPath(spline([T(-21, 77), T(-12, 72), T(2, 76)], closed=False), P("#000000", 0.35, stroke=1.4))
        cv.drawPath(spline([T(-18, 70), T(-21, 40), T(-19, 6)], closed=False), P("#000000", 0.25, stroke=1.2))
        # лацкан
        lap = path_spec([T(1, 86), T(13, 75, ), T(18, 60), (T(10, 46)[0], T(10, 46)[1], "s"), T(8, 62)])
        fill(lap, pal["coat_hi"], depth=5, rw=2)
        cv.drawPath(spline([T(9, 79), T(13, 60), T(10, 47)], closed=False), P(pal["lining"], 0.9, stroke=1.8))
        # пуговицы
        for v in (38, 24):
            b = T(10.5, v)
            cv.drawCircle(b[0], b[1], 3.3, P(pal["brass"]))
            cv.drawCircle(b[0] - 0.8, b[1] - 0.9, 1.1, P("#ffffff", 0.6))
    if not shadow and detail and gear:
        # перевязь с флаконами краденого света
        s0, s1 = T(9, 80), T(-21, 12)
        cv.drawPath(taper([s0, mixp(s0, s1, 0.5), s1], [8.5, 8.5, 8.5]), P(pal["strap"]))
        cv.drawPath(poly([s0, s1], closed=False), P(pal["stitch"], 0.35, stroke=0.9))
        dvec = norm(sub(s1, s0))
        nv = perp(dvec)
        for k, (pos, kind) in enumerate(((0.28, "a"), (0.44, "b"), (0.6, "a"), (0.76, "e"))):
            c = mixp(s0, s1, pos)
            a0 = add(c, nv, -8)
            a1 = add(c, nv, 7)
            vial = capsule(a0, a1, 3.6, 3.6)
            cv.drawPath(vial, P(pal["glass"], 0.5))
            if kind != "e":
                liquid = capsule(add(c, nv, -6), add(c, nv, 4), 2.6, 2.6)
                lc = pal["vial_a"] if kind == "a" else pal["vial_b"]
                fl = 0.75 + 0.25 * math.sin(t * 3.3 + k * 1.9)
                cv.drawPath(liquid, P(lc, 0.95))
                glow(cv, c[0], c[1], 22, lc, 0.32 * fl)
            cork = capsule(add(c, nv, 7.5), add(c, nv, 10), 3.0, 3.0)
            cv.drawPath(cork, P("#8a6a46"))
            cv.drawPath(poly([add(a0, dvec, -2), add(a1, dvec, -2)], closed=False), P("#ffffff", 0.35, stroke=0.9))

    # 7. передняя пола плаща поверх ближней ноги
    th = lerp(0.0, p["tn"], 0.55) + flow[0] * -0.25
    top_a, top_b = T(-10, 16), T(13, 14)
    dvec = (math.sin(th), math.cos(th))
    nv = (dvec[1], -dvec[0])
    L1 = 132 * coat_len
    fl = 6 * math.sin(t * 7.7 + 1) * min(1.2, abs(flow[0]) + 0.25)
    hem_f = add(add(j.Hn, dvec, L1), nv, 22 + fl)
    hem_b = add(add(j.Hn, dvec, L1 + 6), nv, -20 + fl * 0.5 + flow[0] * 18)
    hem_m = add(mixp(hem_f, hem_b, 0.5), dvec, 4 + 3 * math.sin(t * 5.3))
    front = path_spec([top_a, top_b, add(top_b, (6, 30)), hem_f, hem_m, hem_b, add(top_a, (-6, 40))])
    fill(front, pal["coat"], depth=9, rw=2.8)
    if not shadow and detail:
        cv.drawPath(spline([top_b, add(top_b, (6, 30)), hem_f], closed=False), P(pal["lining"], 0.9, stroke=2.6))
        cv.drawPath(spline([hem_f, hem_m, hem_b], closed=False), P(pal["coat_dk"], 0.9, stroke=2.2))
        # карман с клапаном
        pc = add(mixp(top_a, top_b, 0.4), dvec, 40)
        flap = poly([add(pc, nv, 11), add(pc, nv, -11), add(add(pc, nv, -10), dvec, 9), add(add(pc, nv, 10), dvec, 9)])
        fill(flap, pal["coat_dk"], depth=3, rw=1.4)
        cv.drawCircle(*add(pc, dvec, 6), 1.8, P(pal["brass"]))
        # складки
        for k in (-8, 6):
            q0 = add(mixp(top_a, top_b, 0.5), nv, k)
            q1 = add(add(q0, dvec, L1 * 0.85), nv, k * 0.6 + fl * 0.5)
            cv.drawPath(spline([q0, mixp(q0, q1, 0.5), q1], closed=False), P("#000000", 0.22, stroke=2.0))

    # 8. стоячий воротник (сзади)
    col_back = path_spec([T(-16, 76), T(-22, 98), (T(-14, 114)[0], T(-14, 114)[1], "s"), T(-2, 112), T(6, 96),
                          T(8, 84)])
    fill(col_back, pal["coat"], depth=6, rw=2.4, dk=1.2)
    if not shadow:
        inner = path_spec([T(-13, 82), T(-17, 98), T(-11, 109), T(-3, 106), T(3, 92)])
        cv.drawPath(inner, P(pal["lining"], 0.9))
        cv.drawPath(inner, P("#000000", 0.35, blur=3, blend="mul"))

    # 9. шея
    neck = capsule(j.N, add(j.Hd, rot((0, 16), j.head_ang)), 10.5, 10.0)
    fill(neck, pal["skin"], depth=6)
    if not shadow:
        # тень от подбородка на шее
        cv.save()
        cv.clipPath(neck, skia.ClipOp.kIntersect, True)
        cv.drawPath(circle(*add(j.Hd, rot((6, 30), j.head_ang)), 18), P(pal["skin_sh"], 0.6, blur=4, blend="mul"))
        cv.restore()

    # 10. шарф: намотка, узел и передний хвост
    if not scarf:
        (head_fn or draw_head)(cv, j, f, pal, L, t, wind=(flow[0], flow[1]), detail=detail)
        draw_arm(cv, j.Sn, j.En, j.Wn, j.hand_n_ang, p["hand_n"], pal, L, far=False, hold=hold, detail=detail)
        return
    front_tail = cloth_chain(T(11, 84), 5, 13, (flow[0] * 0.5, flow[1] * 0.5), t, seed=4.2, flutter=0.2,
                             base_dir=(0.15, 1.0))
    draw_scarf_tail(cv, front_tail, pal, L, 15, 12, shadow)
    wrap = spline([T(-14, 82), T(-13, 96), T(-1, 101), T(12, 98), T(15, 87), T(3, 80)], k=1.0)
    fill(wrap, pal["scarf"], depth=6, rw=2.4)
    if not shadow and detail:
        cv.save()
        cv.clipPath(wrap, skia.ClipOp.kIntersect, True)
        for u in range(-14, 16, 4):
            cv.drawPath(poly([T(u, 78), T(u + 2, 102)], closed=False), P(pal["scarf_dk"], 0.55, stroke=1.4))
        cv.drawPath(poly([T(-16, 91), T(16, 92)], closed=False), P(pal["scarf_dk"], 0.9, stroke=4))
        cv.restore()
        knot = circle(*T(12, 86), 7)
        fill(knot, pal["scarf"], depth=3, rw=1.6)

    # 11. голова
    (head_fn or draw_head)(cv, j, f, pal, L, t, wind=(flow[0], flow[1]), detail=detail)

    # 12. ближняя рука (с добычей)
    draw_arm(cv, j.Sn, j.En, j.Wn, j.hand_n_ang, p["hand_n"], pal, L, far=False, hold=hold, detail=detail)


SP_NECK = 86
