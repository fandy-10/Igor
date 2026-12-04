"""Мир «После Солнца»: небо с мёртвым солнцем, город Лампада и Маяк, крыши Копоти,
кирпичные переулки, пепельный снег, туман, угольки."""
from __future__ import annotations

import math
from functools import lru_cache

import skia

from core import (H, P, TAU, W, Rng, add, capsule, circle, clamp, cmix, cmul, col, ellipse, fbm, glow, hash1, lerp,
                  lin, light_pool, mixp, path_spec, poly, rad, smooth, spline, taper, vnoise)

# палитра ночи
SKY_TOP, SKY_MID, SKY_LOW, SKY_GLOW = "#05050c", "#100f22", "#2a1a33", "#5b2c22"
STONE, STONE_DK = "#2b2a33", "#17161d"


# --------------------------------------------------------------------------- #
# Небо и мёртвое солнце
# --------------------------------------------------------------------------- #
def sky(cv, t, glow_y=1500, warm=1.0, stars=1.0, top=SKY_TOP, mid=SKY_MID, low=SKY_LOW):
    cv.drawPaint(P(shader=lin((0, 0), (0, glow_y), [(0, top, 1), (0.45, mid, 1), (0.85, low, 1),
                                                     (1, cmix(low, SKY_GLOW, warm), 1)])))
    if stars > 0:
        r = Rng(11)
        for i in range(170):
            x, y = r.u(0, W), r.u(0, glow_y * 0.75)
            tw = 0.5 + 0.5 * math.sin(t * r.u(1, 3) + i)
            a = stars * r.u(0.15, 0.7) * tw * (1 - y / (glow_y * 0.8))
            cv.drawCircle(x, y, r.u(0.6, 1.7), P("#cfd8ff", clamp(a)))


def clouds(cv, t, y0, y1, n=7, seed=3, color="#1a1526", lit="#6a3326", alpha=0.85, speed=8.0):
    """Пепельные тучи: мягкие слои, подсвеченные снизу заревом."""
    r = Rng(seed)
    for i in range(n):
        y = lerp(y0, y1, r.u())
        w = r.u(380, 900)
        x = (r.u(-400, W + 400) + t * speed * r.u(0.5, 1.5)) % (W + 1000) - 500
        h = r.u(50, 130)
        c = cmix(color, lit, clamp((y - y0) / max(1, y1 - y0)) * 0.6)
        for k in range(4):
            cv.drawPath(ellipse(x + (k - 1.5) * w * 0.28, y + math.sin(k * 2.1 + i) * h * 0.25, w * 0.32, h * 0.6),
                        P(c, alpha * 0.45, blur=h * 0.45))


def dead_sun(cv, x, y, R, t, blink=0.0, flare=0.0, rays=1.0):
    """Чёрное солнце: тёмный диск, тонкая корона, длинные бледные лучи.
    blink 0..1 — на диске открывается светящийся вертикальный зрачок («моргание»)."""
    # лучи короны
    for k in range(36):
        a = k / 36 * TAU + t * 0.015 + 0.08 * math.sin(k * 7.3)
        ln = R * (0.35 + 0.9 * hash1(k * 3.1) ** 2) * (1 + 0.15 * math.sin(t * 0.7 + k)) * (1 + flare * 1.5)
        p0 = (x + math.cos(a) * R * 0.98, y + math.sin(a) * R * 0.98)
        p1 = (x + math.cos(a) * (R + ln), y + math.sin(a) * (R + ln))
        cv.drawPath(taper([p0, mixp(p0, p1, 0.5), p1], [R * 0.05, R * 0.025, 0.5]),
                    P("#ffe1b0", (0.10 + 0.1 * hash1(k)) * rays * (1 + flare), blur=3, blend="add"))
    glow(cv, x, y, R * 2.6, "#ff9b5a", 0.18 + 0.4 * flare)
    glow(cv, x, y, R * 1.45, "#ffd9a0", 0.30 + 0.5 * flare)
    # диск
    cv.drawCircle(x, y, R, P("#020104", shader=rad((x, y), R, [(0, "#020104", 1), (0.85, "#05030a", 1),
                                                                (1, "#140a10", 1)])))
    # «мёртвая» текстура: концентрические разводы
    for k in range(5):
        rr = R * (0.25 + k * 0.15)
        cv.drawCircle(x + 6 * math.sin(k * 2.0 + t * 0.1), y + 4 * math.cos(k * 1.3), rr,
                      P("#2a1620", 0.18, stroke=2.0 + k, blur=4))
    # корона — тонкое кольцо
    cv.drawCircle(x, y, R, P("#fff0cf", 0.85 + 0.15 * flare, stroke=2.4 + 3 * flare, blur=1.2))
    cv.drawCircle(x, y, R + 2, P("#ffb070", 0.5 + 0.4 * flare, stroke=8 + 10 * flare, blur=8))
    if blink > 0.001:
        o = smooth(blink)
        hh = R * 0.92 * o
        ww = R * 0.28 * (0.35 + 0.65 * o)
        slit = path_spec([(x, y - hh, "s"), (x + ww, y), (x, y + hh, "s"), (x - ww, y)])
        glow(cv, x, y, R * 5 * o, "#ffcf8a", 0.55 * o)
        cv.drawPath(slit, P("#fff8e6", 1.0, shader=rad((x, y), max(1.0, hh), [(0, "#ffffff", 1),
                                                                             (0.5, "#ffe7a6", 1),
                                                                             (1, "#ff9a3c", 1)])))
        # радужка-кольца внутри зрачка
        cv.save()
        cv.clipPath(slit, skia.ClipOp.kIntersect, True)
        for k in range(4):
            cv.drawCircle(x, y, R * (0.18 + 0.16 * k), P("#ff8a2a", 0.35, stroke=3))
        cv.drawPath(ellipse(x, y, ww * 0.25, hh * 0.85), P("#3b1205", 0.85))
        cv.restore()
        glow(cv, x, y, R * 1.2, "#ffffff", 0.6 * o)


# --------------------------------------------------------------------------- #
# Город: силуэты, окна, Маяк
# --------------------------------------------------------------------------- #
@lru_cache(maxsize=16)
def _skyline(seed, n, hmin, hmax, wmin, wmax):
    r = Rng(seed)
    out = []
    x = -200.0
    while x < W + 2400:
        w = r.u(wmin, wmax)
        h = r.u(hmin, hmax)
        roof = r.choice(["flat", "gable", "gable", "dome", "spire", "chimneys", "tower"])
        wins = []
        cols = max(1, int(w // 26))
        rows = max(1, int(h // 34))
        for cx in range(cols):
            for ry in range(rows):
                if r.u() < 0.22:
                    wins.append(((cx + 0.5) / cols, (ry + 0.6) / rows, r.u(0, 6.28), r.u()))
        out.append((x, w, h, roof, tuple(wins), r.u()))
        x += w + r.u(-8, 26)
    return tuple(out)


def skyline(cv, base_y, t, seed=1, hmin=120, hmax=360, wmin=70, wmax=170, color="#0d0c15", win="#ffb460",
            win_a=0.9, fog="#2a1d2c", fog_a=0.0, scroll=0.0, lit=1.0):
    bl = _skyline(seed, 0, hmin, hmax, wmin, wmax)
    c = col(color)
    for (x0, w, h, roof, wins, rnd) in bl:
        x = x0 - scroll
        if x > W + 50 or x + w < -50:
            continue
        top = base_y - h
        body = [(x, base_y + 400), (x, top), (x + w, top), (x + w, base_y + 400)]
        cv.drawPath(poly(body), P(c))
        if roof == "gable":
            cv.drawPath(poly([(x - 6, top + 1), (x + w / 2, top - w * 0.45), (x + w + 6, top + 1)]), P(c))
        elif roof == "dome":
            cv.drawPath(ellipse(x + w / 2, top, w * 0.42, w * 0.38), P(c))
            cv.drawPath(poly([(x + w / 2 - 2, top - w * 0.36), (x + w / 2, top - w * 0.36 - 40),
                              (x + w / 2 + 2, top - w * 0.36)]), P(c))
        elif roof == "spire":
            cv.drawPath(poly([(x + w * 0.2, top), (x + w / 2, top - w * 1.4), (x + w * 0.8, top)]), P(c))
        elif roof == "chimneys":
            for k in range(3):
                cx = x + w * (0.2 + 0.3 * k)
                cv.drawPath(poly([(cx, top), (cx, top - 26 - 10 * k), (cx + 10, top - 26 - 10 * k), (cx + 10, top)]),
                            P(c))
        elif roof == "tower":
            cv.drawPath(poly([(x + w * 0.3, top), (x + w * 0.3, top - 70), (x + w * 0.7, top - 70), (x + w * 0.7, top)]),
                        P(c))
            cv.drawPath(poly([(x + w * 0.25, top - 70), (x + w * 0.5, top - 110), (x + w * 0.75, top - 70)]), P(c))
        if win_a > 0 and lit > 0:
            for (u, v, ph, kind) in wins:
                fl = 0.75 + 0.25 * math.sin(t * (0.5 + kind) + ph)
                if kind > 0.92 and math.sin(t * 0.7 + ph * 3) > 0.6:
                    fl *= 0.2
                wx, wy = x + u * w, top + v * h
                wc = win if kind < 0.8 else "#ffd9a0"
                cv.drawRect(skia.Rect.MakeXYWH(wx - 4, wy - 6, 8, 11), P(wc, win_a * fl * lit))
                glow(cv, wx, wy, 18, wc, 0.25 * win_a * fl * lit)
    if fog_a > 0:
        cv.drawRect(skia.Rect.MakeLTRB(-50, base_y - hmax - 140, W + 50, base_y + 400),
                    P(shader=lin((0, base_y - hmax - 140), (0, base_y + 60), [(0, fog, 0.0), (1, fog, fog_a)])))


def mayak(cv, x, base_y, s, t, power=1.0, beam=1.0):
    """Маяк — огромная башня с живым огнём в центре Лампады."""
    cv.save()
    cv.translate(x, base_y)
    cv.scale(s, s)
    stone = "#1d1a22"
    hi = "#5a3b2a"
    tower = path_spec([(-70, 0, "s"), (-48, -520), (-36, -900), (-30, -1080, "s"), (30, -1080, "s"), (36, -900),
                       (48, -520), (70, 0, "s")])
    cv.drawPath(tower, P(stone))
    cv.save()
    cv.clipPath(tower, skia.ClipOp.kIntersect, True)
    cv.drawRect(skia.Rect.MakeLTRB(0, -1100, 80, 0),
                P(shader=lin((0, -1100), (80, 0), [(0, hi, 0.35 * power), (1, hi, 0.0)])))
    for k in range(14):
        y = -60 - k * 75
        cv.drawPath(poly([(-80, y), (80, y)], closed=False), P("#000000", 0.35, stroke=3))
        if k % 2 == 0:
            cv.drawRect(skia.Rect.MakeXYWH(-5, y - 40, 10, 18), P("#ffb35c", 0.85 * power))
    cv.restore()
    # балконы-кольца
    for yy, ww in ((-520, 66), (-900, 52)):
        cv.drawPath(poly([(-ww, yy), (ww, yy), (ww - 8, yy + 16), (-ww + 8, yy + 16)]), P("#141219"))
        cv.drawPath(poly([(-ww, yy), (ww, yy)], closed=False), P("#ffb35c", 0.6 * power, stroke=2))
    # корона и огонь
    crown = path_spec([(-46, -1080), (46, -1080), (60, -1120, "s"), (40, -1135), (-40, -1135), (-60, -1120, "s")])
    cv.drawPath(crown, P("#141219"))
    for k in range(7):
        xx = -40 + k * 13.3
        cv.drawPath(poly([(xx - 3, -1135), (xx + 3, -1135), (xx, -1175)]), P("#141219"))
    fl = power * (0.9 + 0.1 * fbm(t * 4, 2))
    fy = -1190
    glow(cv, 0, fy, 900, "#ff7a2a", 0.22 * fl)
    glow(cv, 0, fy, 380, "#ffa040", 0.45 * fl)
    for k in range(9):
        a = (k - 4) * 0.16 + 0.08 * math.sin(t * 3 + k)
        hgt = 120 + 50 * math.sin(t * 5 + k * 1.7) + 30 * (1 - abs(k - 4) / 4)
        p0 = (-30 + k * 7.5, -1150)
        tip = (p0[0] + math.sin(a) * hgt, p0[1] - hgt)
        cv.drawPath(taper([p0, mixp(p0, tip, 0.5), tip], [30, 18, 1]), P("#ffb347", 0.95 * fl, blur=3))
    cv.drawPath(ellipse(0, -1170, 34, 40), P("#fff3d0", fl, blur=6))
    glow(cv, 0, fy + 10, 120, "#fff2cf", 0.8 * fl)
    cv.restore()
    # луч прожектора
    if beam > 0:
        a = math.sin(t * 0.35) * 0.9
        bx, by = x, base_y - 1175 * s
        L = 2600
        p1 = (bx + math.cos(a - 0.05) * L, by + math.sin(a - 0.05) * L * 0.25 - 300)
        p2 = (bx + math.cos(a + 0.05) * L, by + math.sin(a + 0.05) * L * 0.25 - 200)
        sh = lin((bx, by), ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2), [(0, "#ffd9a0", 0.35 * beam * power),
                                                                        (1, "#ffd9a0", 0.0)])
        cv.drawPath(poly([(bx, by), p1, p2]), P("#ffffff", 1.0, shader=sh, blend="add", blur=10))
        a2 = a + math.pi
        p3 = (bx + math.cos(a2 - 0.05) * L, by + math.sin(a2 - 0.05) * L * 0.25 - 300)
        p4 = (bx + math.cos(a2 + 0.05) * L, by + math.sin(a2 + 0.05) * L * 0.25 - 200)
        sh2 = lin((bx, by), ((p3[0] + p4[0]) / 2, (p3[1] + p4[1]) / 2), [(0, "#ffd9a0", 0.25 * beam * power),
                                                                         (1, "#ffd9a0", 0.0)])
        cv.drawPath(poly([(bx, by), p3, p4]), P("#ffffff", 1.0, shader=sh2, blend="add", blur=10))


# --------------------------------------------------------------------------- #
# Погода: пепельный снег, угольки, туман
# --------------------------------------------------------------------------- #
def ash(cv, t, n=140, seed=5, wind=-40.0, fall=60.0, size=(1.2, 3.6), alpha=0.7, color="#a9a3ad", depth=1.0,
        cam=(0.0, 0.0), blur=0.0, area=None):
    """Хлопья пепла. depth влияет на скорость и параллакс (ближе — крупнее и быстрее)."""
    r = Rng(seed)
    x0, y0, x1, y1 = area or (-60, -60, W + 60, H + 60)
    w, h = x1 - x0, y1 - y0
    for i in range(n):
        bx, by = r.u(0, w), r.u(0, h)
        sp = r.u(0.6, 1.4) * depth
        sz = r.u(*size) * (0.6 + 0.6 * depth)
        ph = r.u(0, TAU)
        y = (by + t * fall * sp - cam[1] * depth) % h + y0
        x = (bx + t * wind * sp + 18 * math.sin(t * 0.9 * sp + ph) - cam[0] * depth) % w + x0
        a = alpha * r.u(0.4, 1.0)
        if sz > 3.2:
            ang = t * 1.5 + ph
            cv.drawPath(ellipse(x, y, sz, sz * (0.45 + 0.4 * abs(math.sin(ang))), ang), P(color, a, blur=blur))
        else:
            cv.drawCircle(x, y, sz, P(color, a, blur=blur))


def embers(cv, t, x, y, n=14, seed=9, spread=60, rise=120, color="#ffb14a", alpha=1.0, wind=10.0):
    """Искры/угольки, поднимающиеся от огня."""
    r = Rng(seed)
    for i in range(n):
        period = r.u(1.5, 3.2)
        ph = ((t + r.u(0, period)) % period) / period
        ex = x + r.u(-spread, spread) * 0.4 + math.sin(t * 3 + i) * 10 * ph + wind * ph * 3
        ey = y - ph * rise * r.u(0.7, 1.3)
        a = alpha * (1 - ph) * r.u(0.5, 1.0)
        cv.drawCircle(ex, ey, r.u(1.2, 2.6) * (1 - ph * 0.5), P(color, a))
        glow(cv, ex, ey, 10, color, 0.35 * a)


def fog_band(cv, y, h, t, color="#2b2433", alpha=0.5, speed=12.0, seed=2):
    r = Rng(seed)
    for k in range(6):
        x = (r.u(0, W) + t * speed * r.u(0.6, 1.4)) % (W + 800) - 400
        cv.drawPath(ellipse(x, y + r.u(-h * 0.3, h * 0.3), r.u(300, 600), h * r.u(0.4, 0.7)),
                    P(color, alpha * r.u(0.4, 0.8), blur=h * 0.4))


# --------------------------------------------------------------------------- #
# Крыши Копоти
# --------------------------------------------------------------------------- #
def roof(cv, x0, x1, ridge_y, t, depth_front=220, tint=(1, 1, 1), seed=0, light=None, slope=0.32):
    """Крыша сбоку: черепичный скат от конька (ridge_y) вниз-вперёд, фасад под ним."""
    def tc(c):
        c = col(c)
        return (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2])
    r = Rng(seed + 100)
    tile, tile_dk, wall = tc("#3a2f38"), tc("#201a22"), tc("#1c1a22")
    eave_y = ridge_y + depth_front
    # фасад
    cv.drawRect(skia.Rect.MakeLTRB(x0 + 10, eave_y, x1 - 10, eave_y + 1400), P(wall))
    # окна фасада
    for k in range(int((x1 - x0) // 120)):
        wx = x0 + 60 + k * 120 + r.u(-10, 10)
        for row in range(3):
            wy = eave_y + 90 + row * 190
            lit = r.u() < 0.35
            cv.drawRect(skia.Rect.MakeXYWH(wx, wy, 44, 70), P(tc("#0a0a10")))
            if lit:
                fl = 0.8 + 0.2 * math.sin(t * 2 + k + row)
                cv.drawRect(skia.Rect.MakeXYWH(wx + 4, wy + 4, 36, 62), P("#ffad55", 0.65 * fl))
                glow(cv, wx + 22, wy + 35, 70, "#ff9a40", 0.25 * fl)
            cv.drawPath(poly([(wx + 22, wy), (wx + 22, wy + 70)], closed=False), P(tc("#0d0b10"), 1, stroke=3))
    # скат
    slope_p = poly([(x0, eave_y), (x0 + 20, ridge_y), (x1 - 20, ridge_y), (x1, eave_y)])
    cv.drawPath(slope_p, P(tile))
    cv.save()
    cv.clipPath(slope_p, skia.ClipOp.kIntersect, True)
    rows = int(depth_front // 22) + 1
    for k in range(rows):
        y = ridge_y + k * 22
        off = (k % 2) * 14
        for xx in range(int(x0) - 28 + off, int(x1) + 28, 28):
            cv.drawPath(spline([(xx, y + 18), (xx + 14, y + 24), (xx + 28, y + 18)], closed=False),
                        P(tile_dk, 0.9, stroke=2.2))
        cv.drawPath(poly([(x0, y + 22), (x1, y + 22)], closed=False), P("#000000", 0.25, stroke=1.5))
    # пепел, налипший на черепицу
    for k in range(rows):
        y = ridge_y + k * 22 + 18
        for m in range(int((x1 - x0) // 90)):
            xx = x0 + m * 90 + r.u(0, 60)
            cv.drawPath(ellipse(xx, y, r.u(14, 30), 3.5), P(tc("#8d8791"), 0.35))
    cv.drawRect(skia.Rect.MakeLTRB(x0, ridge_y, x1, eave_y),
                P(shader=lin((0, ridge_y), (0, eave_y), [(0, "#000000", 0.0), (1, "#000000", 0.55)])))
    if light is not None:
        lx, ly, lr, lc, la = light
        light_pool(cv, lx, ly, lr, lc, la, sy=0.45)
    cv.restore()
    # конёк и водосток
    cv.drawPath(poly([(x0 + 14, ridge_y - 6), (x1 - 14, ridge_y - 6), (x1 - 18, ridge_y + 4), (x0 + 18, ridge_y + 4)]),
                P(tc("#4a3d47")))
    cv.drawPath(poly([(x0 + 18, ridge_y - 6), (x1 - 18, ridge_y - 6)], closed=False), P(tc("#9b8d99"), 0.35, stroke=2))
    cv.drawPath(poly([(x0 - 6, eave_y), (x1 + 6, eave_y), (x1 + 6, eave_y + 12), (x0 - 6, eave_y + 12)]),
                P(tc("#14121a")))


def chimney(cv, x, base_y, h, t, tint=(1, 1, 1), smoke=1.0, seed=0, w=56):
    def tc(c):
        c = col(c)
        return (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2])
    body = poly([(x - w / 2, base_y), (x - w / 2, base_y - h), (x + w / 2, base_y - h), (x + w / 2, base_y)])
    cv.drawPath(body, P(tc("#3b2724")))
    cv.save()
    cv.clipPath(body, skia.ClipOp.kIntersect, True)
    for k in range(int(h // 14)):
        y = base_y - k * 14
        cv.drawPath(poly([(x - w, y), (x + w, y)], closed=False), P("#000000", 0.4, stroke=1.5))
        off = (k % 2) * 14
        for xx in range(int(x - w / 2) + off, int(x + w / 2), 28):
            cv.drawPath(poly([(xx, y), (xx, y - 14)], closed=False), P("#000000", 0.35, stroke=1.3))
    cv.drawRect(skia.Rect.MakeLTRB(x, base_y - h, x + w / 2, base_y), P("#000000", 0.35))
    cv.restore()
    cv.drawPath(poly([(x - w / 2 - 8, base_y - h), (x + w / 2 + 8, base_y - h), (x + w / 2 + 8, base_y - h - 12),
                      (x - w / 2 - 8, base_y - h - 12)]), P(tc("#2a1e1c")))
    if smoke > 0:
        r = Rng(seed + 7)
        for i in range(10):
            ph = ((t * 0.25 + i / 10) % 1.0)
            sx = x + ph * 140 * (1 + 0.3 * r.u()) - 20 + 20 * math.sin(t + i)
            sy = base_y - h - 20 - ph * 260
            rr = 20 + ph * 70
            cv.drawCircle(sx, sy, rr, P(tc("#3a3340"), 0.35 * smoke * (1 - ph), blur=rr * 0.5))


def antenna(cv, x, base_y, h, tint=(1, 1, 1)):
    c = cmul("#14121a", 1.0)
    cv.drawPath(poly([(x, base_y), (x, base_y - h)], closed=False), P(c, 1, stroke=4))
    for k in range(3):
        y = base_y - h + 20 + k * 22
        w = 40 - k * 10
        cv.drawPath(poly([(x - w, y), (x + w, y)], closed=False), P(c, 1, stroke=3))


def clothesline(cv, x0, y0, x1, y1, t, wind=-1.0, seed=0, tint=(1, 1, 1)):
    sag = 40
    pts = [(lerp(x0, x1, u), lerp(y0, y1, u) + sag * math.sin(u * math.pi)) for u in [i / 10 for i in range(11)]]
    cv.drawPath(spline(pts, closed=False), P("#0d0b10", 1, stroke=2))
    r = Rng(seed)
    cols = ["#5a2a2a", "#3a4a5a", "#6a5a3a", "#4a3a5a"]
    for k in range(4):
        u = 0.15 + k * 0.22
        px = lerp(x0, x1, u)
        py = lerp(y0, y1, u) + sag * math.sin(u * math.pi)
        w = r.u(40, 70)
        h = r.u(60, 110)
        fl = math.sin(t * 4 + k * 1.3) * 12 + wind * 18
        cloth = path_spec([(px - w / 2, py, "s"), (px + w / 2, py, "s"), (px + w / 2 + fl, py + h),
                           (px + fl * 0.6, py + h + 8 * math.sin(t * 5 + k)), (px - w / 2 + fl, py + h)])
        c = col(cols[k])
        cv.drawPath(cloth, P((c[0] * tint[0], c[1] * tint[1], c[2] * tint[2])))
        cv.drawPath(cloth, P("#000000", 0.3, stroke=1.2))


# --------------------------------------------------------------------------- #
# Переулок и стены
# --------------------------------------------------------------------------- #
def brick_wall(cv, x0, y0, x1, y1, tint=(1, 1, 1), seed=0, bw=64, bh=26, base="#3a2a2a", mortar="#14101a"):
    def tc(c):
        c = col(c)
        return (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2])
    cv.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), P(tc(mortar)))
    r = Rng(seed + 31)
    rows = int((y1 - y0) // bh) + 1
    for k in range(rows):
        y = y0 + k * bh
        off = (k % 2) * bw / 2
        xx = x0 - off
        while xx < x1:
            v = r.u(0.75, 1.15)
            c = cmul(tc(base), v)
            cv.drawRect(skia.Rect.MakeXYWH(xx + 2, y + 2, bw - 4, bh - 4), P(c))
            if r.u() < 0.12:
                cv.drawRect(skia.Rect.MakeXYWH(xx + 2, y + 2, bw - 4, bh - 4), P("#000000", 0.35))
            cv.drawPath(poly([(xx + 3, y + 3), (xx + bw - 4, y + 3)], closed=False), P("#ffffff", 0.05, stroke=1.5))
            xx += bw
    # копоть и подтёки
    for k in range(9):
        x = r.u(x0, x1)
        cv.drawPath(taper([(x, y0 + r.u(0, 200)), (x + r.u(-10, 10), y0 + r.u(300, 700)),
                           (x + r.u(-10, 10), y1)], [r.u(20, 60), r.u(30, 80), 10]), P("#000000", 0.18, blur=12))


def cobbles(cv, x0, y0, x1, y1, tint=(1, 1, 1), seed=0, wet=0.4):
    def tc(c):
        c = col(c)
        return (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2])
    cv.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), P(tc("#121016")))
    r = Rng(seed + 51)
    y = y0
    row = 0
    while y < y1:
        h = 16 + row * 3.0
        x = x0 - r.u(0, 40)
        while x < x1:
            w = r.u(36, 60) * (1 + row * 0.12)
            st = ellipse(x + w / 2, y + h / 2, w / 2 - 2, h / 2 - 1.5)
            cv.drawPath(st, P(cmul(tc("#2c2832"), r.u(0.8, 1.2))))
            cv.drawPath(ellipse(x + w / 2, y + h * 0.35, w * 0.3, h * 0.15), P("#ffffff", 0.05 * wet * 2))
            x += w
        y += h
        row += 1


def wall_lamp(cv, x, y, t, power=1.0, flicker=0.0, tint=(1, 1, 1)):
    """Настенный фонарь на кронштейне. power 0..1, flicker — «чахнет»."""
    iron = "#0f0d12"
    cv.drawPath(spline([(x - 70, y - 30), (x - 40, y - 46), (x, y - 40)], closed=False), P(iron, 1, stroke=6))
    cv.drawPath(poly([(x - 72, y - 60), (x - 72, y + 4)], closed=False), P(iron, 1, stroke=10))
    cv.drawPath(poly([(x - 20, y - 40), (x + 20, y - 40), (x + 14, y + 30), (x - 14, y + 30)]), P("#ffcf7a", 0.15 + 0.6 * power))
    fl = power * (1 - flicker * (0.5 + 0.5 * math.sin(t * 37) * math.sin(t * 13.7)))
    fl = clamp(fl)
    cv.drawPath(ellipse(x, y + 2, 7, 13), P("#fff0c0", fl))
    cv.drawPath(poly([(x - 24, y - 40), (x + 24, y - 40), (x + 14, y - 56), (x - 14, y - 56)]), P(iron))
    for xx in (-17, 0, 17):
        cv.drawPath(poly([(x + xx, y - 40), (x + xx * 0.8, y + 30)], closed=False), P(iron, 1, stroke=3))
    cv.drawPath(poly([(x - 16, y + 30), (x + 16, y + 30), (x + 8, y + 40), (x - 8, y + 40)]), P(iron))
    if fl > 0.01:
        glow(cv, x, y, 520, "#ff9a3c", 0.28 * fl)
        glow(cv, x, y, 140, "#ffc070", 0.55 * fl)
    return fl


# --------------------------------------------------------------------------- #
# Реквизит
# --------------------------------------------------------------------------- #
def jar(cv, x, y, s, t, power=1.0, lid=0.0, tint=(1, 1, 1)):
    """Банка с Искрой: стекло, латунная крышка с ручкой, внутри — пульсирующий свет.
    (x, y) — центр банки; lid 0..1 — крышка откручена и поднята."""
    cv.save()
    cv.translate(x, y)
    cv.scale(s, s)
    pw = power * (0.85 + 0.15 * math.sin(t * 6.0) * math.sin(t * 2.3 + 1))
    glass = path_spec([(-20, -26, "s"), (20, -26, "s"), (24, -18), (25, 20), (20, 30), (-20, 30), (-25, 20), (-24, -18)])
    glow(cv, 0, 4, 160, "#ff9a2a", 0.35 * pw)
    cv.drawPath(glass, P("#2a1c10", 0.35))
    cv.drawPath(ellipse(0, 6, 14, 14), P("#fff1c2", pw, blur=6))
    glow(cv, 0, 6, 46, "#ffd27a", 0.8 * pw)
    cv.save()
    cv.clipPath(glass, skia.ClipOp.kIntersect, True)
    for k in range(3):
        a = t * (1.5 + k * 0.6) + k * 2
        cv.drawPath(spline([(math.cos(a) * 16, -10 + math.sin(a) * 6), (math.cos(a + 1) * 8, 6),
                            (math.cos(a + 2) * 16, 22 + math.sin(a) * 4)], closed=False),
                    P("#ffe8a8", 0.35 * pw, stroke=2, blur=1.5))
    cv.restore()
    cv.drawPath(glass, P("#ffffff", 0.35, stroke=1.6))
    cv.drawPath(spline([(-17, -14), (-19, 4), (-16, 20)], closed=False), P("#ffffff", 0.55, stroke=2.4))
    # крышка
    ly = -30 - lid * 26
    la = lid * 0.6
    cv.save()
    cv.translate(lid * 10, ly)
    cv.rotate(math.degrees(la))
    cv.drawPath(poly([(-23, -6), (23, -6), (22, 6), (-22, 6)]), P(cmul("#c99a4c", 0.95)))
    for xx in range(-20, 22, 5):
        cv.drawPath(poly([(xx, -6), (xx, 6)], closed=False), P("#5a3a18", 0.5, stroke=1.2))
    cv.drawPath(spline([(-14, -6), (-12, -22), (12, -22), (14, -6)], closed=False), P("#8a6a3a", 1, stroke=3))
    cv.restore()
    cv.restore()
    return pw


def lamp_post(cv, x, base_y, t, power=1.0, hour=1.0, s=1.0):
    """Общественный фонарь Копоти с часами «час света»: hour 1..0 — сколько осталось."""
    cv.save()
    cv.translate(x, base_y)
    cv.scale(s, s)
    iron = "#0e0c11"
    cv.drawPath(poly([(-8, 0), (8, 0), (5, -520), (-5, -520)]), P(iron))
    cv.drawPath(poly([(-30, 0), (30, 0), (20, -30), (-20, -30)]), P(iron))
    # часы
    cy = -330
    cv.drawCircle(0, cy, 46, P("#1a1612"))
    cv.drawCircle(0, cy, 40, P("#d8c9a8", 0.9 * max(0.25, power)))
    sweep = 360 * clamp(hour)
    oval = skia.Rect.MakeLTRB(-36, cy - 36, 36, cy + 36)
    cv.drawArc(oval, -90, sweep, True, P("#ff9a3c", 0.85 * max(0.3, power)))
    for k in range(12):
        a = k / 12 * TAU
        cv.drawPath(poly([(math.sin(a) * 33, cy - math.cos(a) * 33), (math.sin(a) * 39, cy - math.cos(a) * 39)],
                         closed=False), P("#1a1612", 1, stroke=2.4))
    ha = -math.pi / 2 + TAU * clamp(hour)
    cv.drawPath(poly([(0, cy), (math.cos(ha) * 30, cy + math.sin(ha) * 30)], closed=False), P("#1a1612", 1, stroke=3.5))
    cv.drawCircle(0, cy, 46, P(iron, 1, stroke=6))
    # плафон
    cv.drawPath(spline([(0, -520), (30, -560), (70, -548)], closed=False), P(iron, 1, stroke=8))
    lx, ly = 70, -520
    cv.drawPath(poly([(lx - 26, ly - 30), (lx + 26, ly - 30), (lx + 16, ly + 10), (lx - 16, ly + 10)]),
                P("#ffd27a", 0.2 + 0.7 * power))
    cv.drawPath(poly([(lx - 30, ly - 30), (lx + 30, ly - 30), (lx, ly - 52)]), P(iron))
    cv.restore()
    gx, gy = x + 70 * s, base_y - 510 * s
    if power > 0.01:
        glow(cv, gx, gy, 700 * s, "#ff9a3c", 0.25 * power)
        glow(cv, gx, gy, 160 * s, "#ffd27a", 0.6 * power)
        light_pool(cv, gx, base_y, 420 * s, "#ff9a3c", 0.4 * power, sy=0.22)
    return (gx, gy)


def crowd_figure(cv, x, base_y, s, t, seed=0, lit=1.0, light_x=None):
    """Силуэт жителя Копоти (греются у фонаря): закутанный, сгорбленный."""
    r = Rng(seed + 300)
    h = r.u(150, 190) * s
    hunch = r.u(0.05, 0.25)
    w = r.u(46, 60) * s
    sway = 2 * math.sin(t * r.u(0.8, 1.4) + seed)
    body = path_spec([(x - w * 0.5, base_y, "s"), (x - w * 0.45, base_y - h * 0.6), (x - w * 0.2 + sway, base_y - h * 0.86),
                      (x + w * 0.25 + sway + hunch * 30 * s, base_y - h * 0.8), (x + w * 0.5, base_y - h * 0.4),
                      (x + w * 0.45, base_y, "s")])
    c = cmix("#08070b", "#3a2418", lit * 0.6)
    cv.drawPath(body, P(c))
    hx = x + w * 0.05 + sway + hunch * 34 * s
    hy = base_y - h * 0.9
    cv.drawCircle(hx, hy, 15 * s, P(c))
    if light_x is not None and lit > 0.05:
        side = 1 if light_x > x else -1
        rim = path_spec([(x + side * w * 0.48, base_y - h * 0.4), (x + side * w * 0.3 + sway, base_y - h * 0.82),
                         (hx + side * 12 * s, hy)], closed=False)
        cv.drawPath(rim, P("#ffab55", 0.7 * lit, stroke=3 * s, blur=1.5))


def eyes_in_dark(cv, t, n, area, seed=0, appear=1.0, color="#dfe9ff"):
    """Пары глаз во тьме за стенами — оторвавшиеся тени."""
    r = Rng(seed + 400)
    x0, y0, x1, y1 = area
    for i in range(n):
        x, y = r.u(x0, x1), r.u(y0, y1)
        delay = r.u(0, 0.7)
        a = smooth((appear - delay) / 0.3)
        if a <= 0:
            continue
        b = 1.0
        ph = (t + r.u(0, 5)) % r.u(3, 6)
        if ph < 0.12:
            b = 1 - math.sin(ph / 0.12 * math.pi)
        sz = r.u(3, 7)
        for sx in (-1, 1):
            cv.drawPath(ellipse(x + sx * sz * 2.2, y, sz, sz * 0.45 * b + 0.3, 0.15 * sx), P(color, 0.9 * a))
            glow(cv, x + sx * sz * 2.2, y, sz * 6, color, 0.25 * a)


_ = (add, capsule, circle, vnoise, H)
