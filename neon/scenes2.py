"""Сцены второй серии (сифилис): микроскоп, кожа, ладони, сосуды, аорта, ноги, мозг, палата, ртуть, укол.

Словарь SCENES2 объединяется с scenes.SCENES в render.py. Общие помощники (фон, камера, пыль,
боке, сердце, человечки) берутся из scenes.py.
"""
from __future__ import annotations

import math

import numpy as np

import art
from gfx import GREY, W, WHITE, Layers, catmull, clamp, ease_io, ease_out, ease_out_back, font, hash01, lerp, \
    noise1, pulse, ramp
from scenes import (_geo, ITALY, SARDINIA, SICILY, background, beat_env, bokeh, cam, draw_heart, dust,
                    eyes_on_face, person_icon, veins)

SKIN_RED = (176, 70, 64)


# =========================================================================== #
# Помощники
# =========================================================================== #
def spirochete(L: Layers, c, x, y, ang, ln, ph, s=1.0, col=WHITE, alpha=255, coils=7, glow=True):
    """Бактерия-штопор: тугая спираль с сужением к концам, белый контур + неон."""
    pts = []
    n = 48
    ca, sa = math.cos(ang), math.sin(ang)
    for i in range(n + 1):
        u = i / n
        along = (u - 0.5) * ln
        amp = 7 * s * math.sin(math.pi * u) ** 0.35
        off = amp * math.sin(u * coils * 2 * math.pi + ph)
        pts.append((x + ca * along - sa * off, y + sa * along + ca * off))
    L.line(pts, col, max(2, int(3 * s)), glow=c.theme.neon if glow else None, gw=int(11 * s), ga=alpha * 0.9,
           alpha=alpha)


def blood_cell(L: Layers, x, y, r, a=255, tilt=0.0):
    ry = r * (0.55 + 0.45 * abs(math.cos(tilt)))
    L.d.ellipse((x - r, y - ry, x + r, y + ry), fill=(120, 18, 30, int(a * 0.9)), outline=(220, 90, 100, a), width=2)
    L.d.ellipse((x - r * 0.5, y - ry * 0.45, x + r * 0.5, y + ry * 0.45), fill=(80, 10, 20, int(a * 0.7)))


def chancre(L: Layers, c, x, y, r, k=1.0):
    """Твёрдая безболезненная язва: валик, гладкое «лаковое» дно, лёгкое покраснение вокруг."""
    if k <= 0.01 or r <= 1:
        return
    for i in range(6, 0, -1):     # покраснение
        rr = r * (1 + i * 0.22)
        L.d.ellipse((x - rr, y - rr * 0.82, x + rr, y + rr * 0.82), fill=(200, 60, 60, int(14 * k)))
    L.d.ellipse((x - r, y - r * 0.8, x + r, y + r * 0.8), fill=(186, 92, 92, int(235 * k)))       # валик
    L.d.ellipse((x - r * 0.98, y - r * 0.78, x + r * 0.9, y + r * 0.5), fill=(214, 130, 126, int(120 * k)))
    ri = r * 0.68
    L.d.ellipse((x - ri, y - ri * 0.75, x + ri, y + ri * 0.75), fill=(150, 50, 58, int(250 * k)))  # дно
    L.d.ellipse((x - ri * 0.6, y - ri * 0.5, x - ri * 0.05, y - ri * 0.1), fill=(255, 225, 225, int(90 * k)))
    L.g.ellipse((x - r * 1.3, y - r, x + r * 1.3, y + r), fill=c.theme.neon + (int(50 * k),))


def macules(L: Layers, c, cx, cy, rx, ry, n, k, seed=1, size=1.0):
    """Сыпь: медно-красные пятнышки, появляются по одному."""
    for i in range(n):
        if hash01(i, seed) > k:
            continue
        a = hash01(i, seed + 1) * 2 * math.pi
        d = math.sqrt(hash01(i, seed + 2))
        x, y = cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d
        r = (7 + 11 * hash01(i, seed + 3)) * size
        L.d.ellipse((x - r * 1.6, y - r * 1.4, x + r * 1.6, y + r * 1.4), fill=(190, 70, 60, 40))
        L.d.ellipse((x - r, y - r * 0.85, x + r, y + r * 0.85), fill=SKIN_RED + (190,))
        L.g.ellipse((x - r, y - r, x + r, y + r), fill=c.theme.neon + (40,))


def brain_front(L: Layers, c, cx, cy, s, infect=0.0, seed=4, alpha=1.0):
    """Мозг анфас (рентген): два полушария с извилинами; infect — красные очаги."""
    th = c.theme
    a = int(255 * alpha)
    r = np.random.default_rng(seed)
    for sx in (-1, 1):
        pts = catmull([(cx + sx * 8 * s, cy - 150 * s), (cx + sx * 120 * s, cy - 140 * s), (cx + sx * 175 * s, cy - 40 * s),
                       (cx + sx * 165 * s, cy + 80 * s), (cx + sx * 100 * s, cy + 140 * s), (cx + sx * 10 * s, cy + 120 * s)],
                      8)
        L.d.polygon(pts, fill=(40, 10, 18, int(170 * alpha)))
        L.line(pts + [pts[0]], WHITE, 3, alpha=a, glow=th.neon, gw=12, ga=a)
        for _ in range(16):
            x, y = cx + sx * r.uniform(25, 150) * s, cy + r.uniform(-120, 110) * s
            ang = r.uniform(0, 2 * math.pi)
            p = [(x, y)]
            for _k in range(6):
                ang += r.uniform(-1.4, 1.4)
                x2 = p[-1][0] + math.cos(ang) * 16 * s
                y2 = p[-1][1] + math.sin(ang) * 16 * s
                p.append((x2, y2))
            L.d.line(catmull(p, 3, closed=False), fill=(255, 190, 200, int(110 * alpha)), width=2)
    for i in range(14):
        if hash01(i, 77) > infect:
            continue
        x = cx + (hash01(i, 78) - 0.5) * 280 * s
        y = cy + (hash01(i, 79) - 0.5) * 220 * s
        rr = (16 + 26 * hash01(i, 80)) * s * min(1.0, infect * 1.5)
        L.d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(200, 30, 40, int(120 * alpha)))
        L.g.ellipse((x - rr * 1.6, y - rr * 1.6, x + rr * 1.6, y + rr * 1.6), fill=th.neon + (int(110 * alpha),))


def lightning(L: Layers, c, x0, y0, x1, y1, seed, a=1.0, w=5):
    r = np.random.default_rng(seed)
    pts = [(x0, y0)]
    n = 9
    for k in range(1, n):
        u = k / n
        pts.append((lerp(x0, x1, u) + r.uniform(-34, 34), lerp(y0, y1, u) + r.uniform(-10, 10)))
    pts.append((x1, y1))
    L.line(pts, WHITE, w, alpha=255 * a, glow=c.theme.elec, gw=w * 6, ga=255 * a)


# =========================================================================== #
# Сцены
# =========================================================================== #
def s_sore(L: Layers, c):
    """Кожа крупно: твёрдая язва, которая не болит. p: grow, heal (фраза), desat."""
    background(L, c)
    th = c.theme
    sk = art.skin_closeup(th)
    sk.paste_into(L, W / 2, 1000, 1.0)
    p = c.p
    grow = ease_out_back(ramp(c.t, 0.1, 0.9)) if p.get("grow") else 1.0
    vis = 1.0
    if p.get("heal"):
        vis = 1 - ease_io(clamp(c.since(p["heal"]) / 1.4))
    if vis < 1:   # бледный след
        L.d.ellipse((540 - 70, 1000 - 50, 540 + 70, 1000 + 50), fill=(220, 180, 170, int(60 * (1 - vis))))
    chancre(L, c, 540, 1000, 118 * grow, vis)
    dust(L, c, 20, (0, 400, W, 1600), seed=21, k=0.6)
    z1 = p.get("z1", 1.18)
    return cam(c, 1.0, z1, cy=1000, hand=0.12, desat=p.get("desat", 0.0), glow=0.8)


def s_xhead(L: Layers, c):
    """Лицо; на «разум» — рентген головы: в мозге шевелятся спирохеты."""
    background(L, c)
    th = c.theme
    sx, sy = W / 2, 960 + (art.FACE_H - 1200) / 2
    spr = art.face_sprite(th, "tired", True)
    spr.paste_into(L, sx, sy, 1.0)
    eyes_on_face(L, c, sx, sy, 1.0, wide=0.6, pupil=0.34, look_amp=0.6)
    xr = ease_out(clamp(c.since(c.p.get("xray", "разум")) / 0.35)) if c.p.get("xray", "разум") else 0
    if xr > 0:
        L.d.ellipse((540 - 300, 140, 540 + 300, 560), fill=(0, 0, 0, int(200 * xr)))
        brain_front(L, c, 540, 360, 1.25, infect=0.6 * xr, alpha=xr)
        for i in range(12):
            a = c.T * (0.6 + hash01(i, 3)) + i
            x = 540 + math.cos(a) * (60 + 130 * hash01(i, 4))
            y = 360 + math.sin(a * 1.3) * (40 + 90 * hash01(i, 5))
            spirochete(L, c, x, y, a * 2, 70, c.T * 14 + i, 0.9, alpha=255 * xr)
    g = 0.9 * pulse(c.since(c.p.get("xray", "разум")), 0, 0.02, 0.25) if xr > 0 else 0
    return cam(c, 1.0, 1.12, cy=lerp(1000, 640, ease_io(c.u)), glitch=g, hand=0.1)


def s_contact(L: Layers, c):
    """Двое в темноте; между ними пробегает искра — контакт."""
    background(L, c, room=True)
    th = c.theme
    k = ease_out(ramp(c.t, 0.0, 0.8))
    x0, x1 = lerp(250, 380, k), lerp(830, 700, k)
    person_icon(L, c, x0, 1120, 2.1, fill=(16, 12, 18))
    person_icon(L, c, x1, 1120, 2.1, fill=(16, 12, 18))
    sp = c.since(c.p.get("spark", "Один контакт"))
    if sp >= 0:
        u = clamp(sp / 0.5)
        mx = lerp(x0 + 120, x1 - 120, u)
        L.line([(x0 + 120, 1060), (mx, 1060)], th.cap, 4, glow=th.neon, gw=24)
        L.circle((mx, 1060), 14, fill=WHITE, outline=WHITE, width=2, glow=th.neon, gw=60)
        if u >= 1:
            L.circle((x1, 1130), 24 * (1 + 0.2 * math.sin(c.T * 12)), fill=th.neon, outline=WHITE, width=3,
                     glow=th.neon, gw=60)
    # луна в окне и полосы света
    for kk in range(3):
        y = 700 + kk * 130
        L.d.polygon([(0, y), (W, y - 200), (W, y - 160), (0, y + 40)], fill=(255, 210, 210, 10))
    dust(L, c, 30, seed=23)
    bokeh(L, c, 8, k=0.7)
    return cam(c, 1.0, 1.08, cy=1060)


def s_micro(L: Layers, c):
    """Микроскоп: в круге поля зрения плывут эритроциты и спирохеты."""
    background(L, c)
    th = c.theme
    cx, cy, R = W / 2, 1000, 470
    L.circle((cx, cy), R, fill=(30, 6, 12), outline=WHITE, width=5, glow=th.neon, gw=26)
    for i in range(22):
        x = cx + (hash01(i, 1) - 0.5) * 2 * R + math.sin(c.T * 0.4 + i) * 20
        y = cy + (hash01(i, 2) - 0.5) * 2 * R + c.T * 18 % 60
        if math.hypot(x - cx, y - cy) < R - 40:
            blood_cell(L, x, y, 34 + 10 * hash01(i, 3), 200, tilt=c.T * 0.5 + i)
    for i in range(7):
        ang = hash01(i, 5) * math.pi + math.sin(c.T * 0.8 + i) * 0.3
        x = cx + (hash01(i, 6) - 0.5) * 1.3 * R + math.cos(ang) * c.t * 30
        y = cy + (hash01(i, 7) - 0.5) * 1.3 * R + math.sin(ang) * c.t * 30
        if math.hypot(x - cx, y - cy) < R - 80:
            spirochete(L, c, x, y, ang, 150, -c.T * 16 + i, 1.4)
    # затемнение вне круга
    for k in range(8):
        rr = R + 10 + k * 30
        L.d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(0, 0, 0, 150), width=32)
    L.d.line((cx - R - 30, cy, cx - R + 30, cy), fill=WHITE + (160,), width=3)
    L.d.line((cx + R - 30, cy, cx + R + 30, cy), fill=WHITE + (160,), width=3)
    L.text((cx, cy + R + 60), "× 1000", font("mono", 34), GREY, anchor="mm")
    return cam(c, 1.0, 1.1, cy=cy, blur=6 * (1 - ease_out(c.t / 0.5)))


def s_drill(L: Layers, c):
    """Разрез кожи: спирохета ввинчивается через слои в сосуд."""
    background(L, c)
    th = c.theme
    layers = [(600, (190, 140, 130), "ЭПИДЕРМИС"), (760, (150, 90, 90), "ДЕРМА"), (1180, (90, 40, 50), "")]
    y_prev = 520
    for y, col, name in layers:
        L.d.rectangle((0, y_prev, W, y), fill=col + (255,))
        L.d.line((0, y_prev, W, y_prev), fill=WHITE + (200,), width=3)
        L.g.line((0, y_prev, W, y_prev), fill=th.neon + (160,), width=10)
        if name:
            L.text((40, y_prev + 22), name, font("mono", 26), (40, 20, 24))
        y_prev = y
    # сосуд
    vy = 1000
    L.d.rounded_rectangle((-20, vy - 90, W + 20, vy + 90), 80, fill=(70, 6, 16, 255), outline=WHITE + (255,), width=4)
    L.g.rounded_rectangle((-20, vy - 90, W + 20, vy + 90), 80, outline=th.neon + (220,), width=14)
    for i in range(9):
        x = ((hash01(i, 9) * W + c.T * 160) % (W + 120)) - 60
        blood_cell(L, x, vy + (hash01(i, 10) - 0.5) * 90, 30, 220, tilt=c.T + i)
    k = ease_io(ramp(c.t, 0.1, c.dur * 0.85))
    x = 540 + math.sin(c.T * 3) * 6
    y = lerp(470, vy, k)
    spirochete(L, c, x, y, math.pi / 2, 190, -c.T * 26, 1.6, col=WHITE)
    if k > 0.05:
        L.d.line((540, 520, 540, y - 80), fill=(40, 10, 14, int(160 * k)), width=6)
    dust(L, c, 14, seed=25, k=0.5)
    return cam(c, 1.0, 1.15, cy=lerp(800, vy, k), hand=0.1)


def s_palms(L: Layers, c):
    """Ладони: проступает сыпь — медно-красные пятна."""
    background(L, c)
    th = c.theme
    lp, rp = art.palm_sprite(th, -1), art.palm_sprite(th, 1)
    sc = 0.62
    for spr, x in ((lp, 300), (rp, 780)):
        spr.paste_into(L, x, 1050, sc)
        px, py = spr.anchor("palm", x, 1050, sc)
        macules(L, c, px, py + 10, 120, 150, 26, ease_out(ramp(c.t, 0.3, c.dur * 0.8)), seed=int(x), size=0.9)
    dust(L, c, 20, seed=27, k=0.6)
    return cam(c, 1.0, 1.08, cy=1050, hand=0.15)


def s_fever(L: Layers, c):
    """Жар: лицо в поту, сыпь на коже, волосы осыпаются. p: calm (фраза) — всё проходит."""
    background(L, c)
    th = c.theme
    calm = clamp(c.since(c.p["calm"]) / 1.2) if c.p.get("calm") else 0.0
    sx, sy = W / 2, 960 + (art.FACE_H - 1200) / 2
    spr = art.face_sprite(th, "tired", True)
    spr.paste_into(L, sx, sy, 1.0)
    eyes_on_face(L, c, sx, sy, 1.0, wide=0.3, pupil=0.4, look_amp=0.4, mood_open=0.8)
    heat_k = 1 - calm
    art.draw_sweat(L, [(380, 640), (560, 620), (470, 600), (640, 700), (300, 760), (700, 560)], 1.0, c.T, heat_k)
    macules(L, c, 540, 880, 220, 260, 22, ease_out(ramp(c.t, 0.2, 1.2)) * heat_k, seed=5, size=0.7)
    for i in range(16):   # выпадающие волосы
        t0 = hash01(i, 31) * c.dur
        u = (c.t - t0) / 1.6
        if 0 <= u <= 1 and heat_k > 0.3:
            x = 300 + hash01(i, 32) * 480 + math.sin(u * 6 + i) * 30
            y = 300 + u * 1200
            a = hash01(i, 33) * 3
            L.d.line([(x, y), (x + math.cos(a) * 30, y + math.sin(a) * 30 + 10)], fill=(20, 16, 18, 230), width=3)
    L.d.rectangle((0, 0, W, 1920), fill=th.neon + (int(26 * heat_k),))
    return cam(c, 1.0, 1.08, cy=900, warp=0.5 * heat_k, hand=0.1)


def s_latent(L: Layers, c):
    """Рентген: человек выглядит здоровым, но в сосудах тихо светятся бактерии."""
    background(L, c, room=True)
    th = c.theme
    torso = art.torso_sprite(th, False)
    tx, ty = W / 2, 1420
    torso.paste_into(L, tx, ty, 1.0)
    face = art.face_sprite(th, "calm", False)
    fsc = 0.62
    fx, fy = art.face_on_torso(torso, tx, ty, 1.0, fsc)
    face.paste_into(L, fx, fy, fsc)
    eyes_on_face(L, c, fx, fy, fsc, wide=0.2, pupil=0.4, look_amp=0.3)
    xr = ramp(c.t, 0.4, 1.0)
    hx, hy = torso.anchor("heart", tx, ty)
    veins(L, c, hx, hy + 20, 2.2, alpha=0.6 * xr, seed=7, n=16)
    veins(L, c, fx, fy - 40, 1.2, alpha=0.4 * xr, seed=9, n=8)
    r = np.random.default_rng(12)
    for i in range(18):
        x, y = r.uniform(240, 840), r.uniform(560, 1700)
        a = r.uniform(0, math.pi)
        tw = 0.5 + 0.5 * math.sin(c.T * 1.5 + i)
        spirochete(L, c, x, y, a, 46, c.T * 3 + i, 0.7, col=(255, 200, 200), alpha=int(200 * xr * tw))
    return cam(c, 1.0, 1.05, cy=1000, breath=0.004)


def s_third(L: Layers, c):
    """Трое — у одного болезнь возвращается."""
    background(L, c)
    for i, x in enumerate((240, 540, 840)):
        k = ease_out_back(ramp(c.t, 0.1 + i * 0.12, 0.5 + i * 0.12))
        if k <= 0:
            continue
        hot = i == 1 and c.t > 0.9
        person_icon(L, c, x, 1060, 1.5 * k, fill=(60, 8, 16) if hot else (20, 16, 22), glow=hot,
                    col=WHITE if hot else (150, 150, 150), core=1.0 if hot else 0.0)
    return cam(c, 1.0, 1.06, cy=1060, glitch=0.6 * pulse(c.t, 0.9, 0.02, 0.15))


def s_aorta(L: Layers, c):
    """Рентген груди: дуга аорты раздувается пузырём (аневризма)."""
    background(L, c, room=True)
    th = c.theme
    torso = art.torso_sprite(th, False)
    tx, ty = W / 2, 1420
    torso.paste_into(L, tx, ty, 1.0)
    L.d.rectangle((0, 0, W, 1920), fill=(0, 0, 0, 120))
    hx, hy = torso.anchor("heart", tx, ty)
    beat = beat_env(c.T, 84)
    draw_heart(L, c, hx, hy + 60, 4.6, beat)
    bulge = ease_in_out_soft(ramp(c.t, 0.2, c.dur * 0.9))
    # дуга аорты
    path = catmull([(hx - 20, hy - 20), (hx - 10, hy - 150), (hx - 90, hy - 260), (hx - 210, hy - 230),
                    (hx - 240, hy - 120), (hx - 230, hy + 200)], 10, closed=False)
    L.line(path, (255, 200, 205), 40, glow=th.neon, gw=70, ga=160)
    L.line(path, (120, 20, 30), 26)
    bx, by = hx - 70, hy - 230
    br = 30 + 90 * bulge * (1 + 0.06 * beat)
    wall = max(2, int(10 * (1 - bulge)))
    L.d.ellipse((bx - br, by - br * 0.9, bx + br, by + br * 0.9), fill=(150, 20, 34, 235), outline=WHITE + (255,),
                width=wall)
    L.g.ellipse((bx - br - 10, by - br - 10, bx + br + 10, by + br + 10), outline=th.neon + (230,), width=16)
    if bulge > 0.6:
        L.g.ellipse((bx - br * 1.6, by - br * 1.6, bx + br * 1.6, by + br * 1.6),
                    fill=th.neon + (int(80 * (0.5 + 0.5 * math.sin(c.T * 10))),))
    return cam(c, 1.0, 1.0 + 0.3 * ease_io(c.u), cx=lerp(W / 2, bx, c.u), cy=lerp(1000, by, c.u), hand=0.2,
               dx=beat * 4)


def ease_in_out_soft(x):
    return x * x * (3 - 2 * x)


def s_pupil(L: Layers, c):
    """Сверхкрупно глаз: фонарик светит, а зрачок не реагирует."""
    background(L, c)
    th = c.theme
    sk = art.eye_ecu_skin(th)
    sk.paste_into(L, W / 2, 1000, 1.0)
    ex, ey = sk.anchor("eye", W / 2, 1000)
    light = clamp(c.since(c.p.get("light", "свет.")) / 0.2) if c.p.get("light") else ramp(c.t, 0.6, 0.8)
    art.draw_eye(L, th, ex, ey, 6.6, c.T, pupil=0.2, open_=1.0, wide=0.3, look=(0.0, 0.0), veins=0.6, side=1)
    if light > 0:
        a = light * (0.75 + 0.25 * math.sin(c.T * 30))
        L.d.polygon([(W + 60, 300), (W + 60, 560), (ex + 40, ey + 30), (ex + 20, ey - 30)],
                    fill=(255, 250, 230, int(70 * a)))
        L.g.ellipse((ex - 260, ey - 200, ex + 260, ey + 200), fill=(255, 240, 220, int(90 * a)))
    return cam(c, 1.0, 1.1, cx=ex, cy=ey, breath=0.003)


def s_legs(L: Layers, c):
    """Рентген ног: по нервам бьют молнии боли, колени подгибаются."""
    background(L, c)
    th = c.theme
    wob = noise1(c.T, 61, 2) * 18 * ramp(c.t, 0.5, 1.5)
    for sx in (-1, 1):
        hx = W / 2 + sx * 120
        pts = catmull([(hx - 95, 420), (hx + 95, 420), (hx + 80 + wob, 980), (hx + 64, 1500), (hx + 70 + sx * 60, 1660),
                       (hx - 60, 1660), (hx - 56, 1500), (hx - 70 + wob, 980)], 8)
        L.d.polygon(pts, fill=(30, 8, 14, 230))
        L.line(pts + [pts[0]], WHITE, 4, glow=th.neon, gw=16)
        L.line([(hx, 450), (hx + wob, 960)], (230, 220, 225), 22)
        L.line([(hx + wob, 1000), (hx + 4, 1480)], (230, 220, 225), 18)
        L.circle((hx + wob, 980), 26, fill=(220, 210, 215), outline=WHITE, width=2)
        L.line([(hx + sx * 30, 440), (hx + sx * 34 + wob, 980), (hx + sx * 26, 1500)], th.elec, 2, glow=th.elec,
               gw=8, ga=120)
    period = 0.55
    for k in range(6):
        t0 = 0.15 + k * period + hash01(k, 3) * 0.2
        a = 1 - clamp((c.t - t0) / 0.18) if c.t >= t0 else 0
        if a > 0:
            sx = -1 if k % 2 else 1
            hx = W / 2 + sx * 120
            lightning(L, c, hx + sx * 30, 470 + hash01(k, 4) * 200, hx + sx * 24, 1450 - hash01(k, 5) * 300, k, a, 6)
            L.g.rectangle((0, 0, W, 1920), fill=th.elec + (int(40 * a),))
    fl = max((1 - clamp((c.t - (0.15 + k * period)) / 0.12)) if c.t >= 0.15 + k * period else 0 for k in range(6))
    return cam(c, 1.0, 1.05, cy=1040, hand=0.3, flash=0.25 * fl, dx=fl * 10)


def s_mind(L: Layers, c):
    """Мозг в профиль: спирохеты расползаются, очаги воспаления, извилины гаснут."""
    background(L, c)
    th = c.theme
    spr = art.brain_sprite(th)
    sx, sy = W / 2 + 20, 1000
    spr.paste_into(L, sx, sy, 1.0)
    bx, by = spr.anchor("brain", sx, sy)
    k = ease_out(ramp(c.t, 0.1, c.dur))
    for i in range(26):
        if hash01(i, 41) > k:
            continue
        a = hash01(i, 42) * 2 * math.pi
        d = 60 + 210 * hash01(i, 43)
        x = bx + math.cos(a) * d * 1.2 + math.sin(c.T + i) * 10
        y = by + math.sin(a) * d * 0.75
        rr = 20 + 26 * hash01(i, 44)
        L.d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(160, 20, 30, 110))
        L.g.ellipse((x - rr * 1.5, y - rr * 1.5, x + rr * 1.5, y + rr * 1.5), fill=th.neon + (70,))
        spirochete(L, c, x, y, a + c.T, 60, c.T * 12 + i, 0.9)
    return cam(c, 1.0, 1.15, cx=bx, cy=lerp(1000, by, 0.5), warp=0.3 * k)


def s_paresis(L: Layers, c):
    """Меняется характер: лицо, доска заговоров с красными нитями; на «королём» — корона."""
    background(L, c, room=True)
    th = c.theme
    notes = [(190, 560, "ОНИ СЛЕДЯТ"), (870, 520, "ВРАЧИ ЛГУТ"), (160, 1360, "ЗАГОВОР"), (900, 1330, "Я ИЗБРАН"),
             (880, 780, "ПРОВОДА?")]
    k = ease_out(ramp(c.since(c.p.get("board", "видишь")), 0, 1.0)) if c.p.get("board") else 0
    for i, (x, y, s) in enumerate(notes):
        if hash01(i, 51) > k * 1.2:
            continue
        L.line([(x, y), (540, 900)], (230, 40, 50), 3, glow=th.neon, gw=10, ga=150)
    sx, sy = W / 2, 960 + (art.FACE_H - 1200) / 2
    spr = art.face_sprite(th, "gaunt", True)
    spr.paste_into(L, sx, sy, 1.0)
    eyes_on_face(L, c, sx, sy, 1.0, wide=1.0, pupil=0.2, look_amp=2.5)
    for i, (x, y, s) in enumerate(notes):
        if hash01(i, 51) > k * 1.2:
            continue
        L.d.rectangle((x - 140, y - 50, x + 140, y + 50), fill=(235, 225, 190, 245))
        L.d.text((x, y), s, font=font("cap2", 40), fill=(30, 20, 20, 255), anchor="mm")
        L.circle((x, y - 44), 9, fill=(220, 30, 40), outline=WHITE, width=2)
    kc = ease_out_back(clamp(c.since(c.p.get("crown", "королём")) / 0.5)) if c.p.get("crown") else 0
    if kc > 0.01:   # ease_out_back(0) даёт ~1e-16, без порога корона висела бы вверху всю сцену
        cx, cy = 540, 330 + (1 - kc) * -260
        pts = [(cx - 190, cy + 90), (cx - 210, cy - 60), (cx - 110, cy + 10), (cx, cy - 100), (cx + 110, cy + 10),
               (cx + 210, cy - 60), (cx + 190, cy + 90)]
        L.poly(pts, fill=(250, 200, 60, 235), outline=WHITE, width=5, glow=(255, 200, 60), gw=40)
        for x_ in (cx - 210, cx, cx + 210):
            L.circle((x_, cy - 60 if x_ != cx else cy - 100), 16, fill=th.cap, outline=WHITE, width=2, glow=th.neon,
                     gw=30)
    g = 0.5 * pulse(c.t, 0.6, 0.02, 0.2) + 0.4 * pulse(c.t, 2.0, 0.02, 0.2)
    return cam(c, 1.0, 1.1, cy=lerp(880, 700, c.u), glitch=g, hand=0.25, rot=noise1(c.T, 71, 1) * 2)


def s_ward(L: Layers, c):
    """Психбольница начала XX века: ряды коек уходят в темноту."""
    background(L, c, room=True)
    th = c.theme
    vx, vy = W / 2, 760
    for row in range(7):
        z = 1 / (1 + row * 0.55)
        y = vy + 900 * z
        for side in (-1, 1):
            x = vx + side * 420 * z
            bw, bh = 330 * z, 90 * z
            L.d.rectangle((x - bw / 2, y - bh, x + bw / 2, y), fill=(30, 26, 34, 255), outline=WHITE + (int(200 * z),),
                          width=max(1, int(4 * z)))
            L.circle((x - bw / 2 + 50 * z, y - bh - 14 * z), 30 * z, fill=(20, 16, 22), outline=WHITE,
                     width=max(1, int(3 * z)), glow=th.neon if hash01(row, side + 3) > 0.35 else None, gw=12)
            if hash01(row, side + 3) > 0.35:
                L.text((x + bw / 2 - 20 * z, y - bh - 30 * z), "П.П.", font("mono", max(10, int(26 * z))), th.cap,
                       anchor="rm")
    L.line([(vx - 600, 1900), (vx, vy), (vx + 600, 1900)], WHITE, 2, glow=th.neon, gw=8, ga=120)
    for k in range(4):
        x = vx + (k - 1.5) * 220
        L.d.line((x, 300, x, 600), fill=(120, 110, 120, 200), width=3)
        L.d.ellipse((x - 26, 600, x + 26, 630), fill=(255, 235, 215, 230))
        L.g.ellipse((x - 60, 580, x + 60, 650), fill=(255, 220, 200, 70))
    dust(L, c, 40, seed=29)
    return cam(c, 1.0, 1.12, cy=lerp(1100, 900, c.u), desat=0.4)


def s_naples(L: Layers, c):
    """Карта Италии: метка Неаполь, 1495; красная волна расходится по Европе."""
    background(L, c)
    th = c.theme
    draw_k = ease_out(c.t / 0.8)
    for shape in (ITALY, SICILY, SARDINIA):
        pts = catmull([_geo(*p) for p in shape], 4)
        n = max(2, int(len(pts) * draw_k))
        L.d.polygon(pts, fill=(26, 10, 14, int(200 * draw_k)))
        L.line(pts[:n] + ([pts[0]] if draw_k >= 1 else []), WHITE, 4, glow=th.neon, gw=14)
    nx, ny = _geo(14.27, 40.85)
    for k in range(5):
        rr = ((c.t * 260 + k * 160) % 900)
        L.g.ellipse((nx - rr, ny - rr, nx + rr, ny + rr), outline=th.neon + (int(170 * (1 - rr / 900)),), width=6)
    L.line([(nx, ny), (nx, ny - 90)], WHITE, 4, glow=th.neon, gw=12)
    L.circle((nx, ny - 90), 22, fill=th.neon, outline=WHITE, width=3, glow=th.neon, gw=30)
    L.text((nx + 40, ny - 130), "НЕАПОЛЬ", font("mono", 40), WHITE, glow=th.neon, ga=120)
    L.text((nx + 40, ny - 84), "1495", font("mono", 30), GREY)
    return cam(c, 1.0, 1.08, cy=1000)


def s_mercury(L: Layers, c):
    """Колба со ртутью: тяжёлые серебряные капли, знак яда."""
    background(L, c)
    th = c.theme
    cx = 540
    neck = [(cx - 60, 560), (cx + 60, 560), (cx + 60, 760)]
    body = catmull([(cx + 60, 760), (cx + 250, 900), (cx + 290, 1120), (cx + 180, 1330), (cx, 1380),
                    (cx - 180, 1330), (cx - 290, 1120), (cx - 250, 900), (cx - 60, 760)], 8, closed=False)
    outline = [(cx - 60, 560)] + neck[1:] + body + [(cx - 60, 760), (cx - 60, 560)]
    L.d.polygon(outline, fill=(20, 18, 26, 200))
    lvl = 1180
    for i in range(30):   # ртуть: плотная масса шариков
        x = cx + (hash01(i, 61) - 0.5) * 460
        y = lvl + 30 + hash01(i, 62) * 150 + math.sin(c.T * 3 + i) * 3
        r = 30 + 30 * hash01(i, 63)
        if abs(x - cx) > 270 - (y - 1180) * 0.5:
            continue
        L.d.ellipse((x - r, y - r * 0.8, x + r, y + r * 0.8), fill=(150, 156, 170, 255))
        L.d.ellipse((x - r * 0.6, y - r * 0.6, x - r * 0.1, y - r * 0.25), fill=(250, 252, 255, 230))
    L.line(outline, WHITE, 5, glow=th.neon, gw=18)
    for k in range(3):   # падающие капли
        u = ((c.t * 0.9 + k * 0.33) % 1)
        y = lerp(420, lvl, u * u)
        L.circle((cx + (k - 1) * 14, y), 14, fill=(200, 204, 214), outline=WHITE, width=2)
    L.text((cx, 1000), "Hg", font("cap", 120), WHITE, anchor="mm", glow=th.neon, ga=200)
    sk = ease_out_back(ramp(c.t, 0.6, 1.0))
    if sk > 0.01:
        x, y, s = 860, 560, 1.1 * sk
        L.circle((x, y - 10 * s), 70 * s, fill=(20, 10, 12), outline=WHITE, width=4, glow=th.neon, gw=20)
        for ex in (-26, 26):
            L.circle((x + ex * s, y - 16 * s), 16 * s, fill=th.cap, outline=th.cap, width=1)
        L.d.rectangle((x - 30 * s, y + 40 * s, x + 30 * s, y + 70 * s), fill=(20, 10, 12, 255), outline=WHITE + (255,),
                      width=3)
    return cam(c, 1.0, 1.08, cy=1000)


def s_syringe(L: Layers, c):
    """Один укол пенициллина: поршень идёт вниз, спирохеты в капле крови распадаются."""
    background(L, c)
    th = c.theme
    push = ease_io(ramp(c.t, 0.3, 1.4))
    ang = math.radians(-35)
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):
        return 540 + ca * u - sa * v, 640 + sa * u + ca * v

    body = [P(-300, -55), P(200, -55), P(200, 55), P(-300, 55)]
    L.poly(body, fill=(30, 40, 60, 140), outline=WHITE, width=4, glow=(120, 200, 255), gw=16)
    liq0 = lerp(-260, 180, push)
    L.d.polygon([P(liq0, -46), P(196, -46), P(196, 46), P(liq0, 46)], fill=(255, 240, 160, 170))
    L.line([P(liq0 - 10, -60), P(liq0 - 10, 60)], WHITE, 10)
    L.line([P(liq0 - 10, 0), P(liq0 - 260, 0)], WHITE, 8)
    L.line([P(liq0 - 260, -70), P(liq0 - 260, 70)], WHITE, 10)
    L.line([P(200, 0), P(420, 0)], (230, 230, 240), 6, glow=(120, 200, 255), gw=16)
    for k in range(9):
        L.line([P(-240 + k * 50, -55), P(-240 + k * 50, -30)], WHITE, 2)
    # поле крови внизу
    cx, cy, R = 540, 1280, 330
    L.circle((cx, cy), R, fill=(40, 6, 12), outline=WHITE, width=4, glow=th.neon, gw=20)
    kill = ease_io(ramp(c.t, 1.0, 2.2))
    for i in range(10):
        x = cx + (hash01(i, 71) - 0.5) * 1.3 * R
        y = cy + (hash01(i, 72) - 0.5) * 1.3 * R
        if math.hypot(x - cx, y - cy) > R - 70:
            continue
        a = hash01(i, 73) * math.pi
        if kill < 1:
            spirochete(L, c, x, y, a, 120 * (1 - 0.4 * kill), -c.T * 14 + i, 1.2, alpha=int(255 * (1 - kill)),
                       coils=7 if kill < 0.3 else 3)
        for j in range(5):   # обломки
            if kill > 0.2:
                fx = x + (hash01(i * 7 + j, 74) - 0.5) * 120 * kill
                fy = y + (hash01(i * 7 + j, 75) - 0.5) * 120 * kill
                L.d.line([(fx, fy), (fx + 10, fy + 6)], fill=(255, 220, 220, int(200 * (1 - kill * 0.7))), width=3)
    return cam(c, 1.0, 1.06, cy=1000)


def s_worldwide(L: Layers, c):
    """Глобус: вспыхивает множество точек — миллионы случаев в год."""
    background(L, c)
    th = c.theme
    cx, cy, R = W / 2, 1000, 400
    rot = c.T * 0.35
    L.circle((cx, cy), R, fill=(16, 6, 10), outline=WHITE, width=4, glow=th.neon, gw=20)
    for lat in range(-60, 90, 30):
        pts = []
        for lo in range(0, 361, 8):
            la, lo_ = math.radians(lat), math.radians(lo) + rot
            x, y, z = math.cos(la) * math.sin(lo_), -math.sin(la), math.cos(la) * math.cos(lo_)
            if z > 0:
                pts.append((cx + x * R, cy + y * R))
            elif len(pts) > 1:
                L.d.line(pts, fill=(255, 255, 255, 45), width=2)
                pts = []
        if len(pts) > 1:
            L.d.line(pts, fill=(255, 255, 255, 45), width=2)
    k = ease_out(ramp(c.t, 0.1, c.dur * 0.9))
    for i in range(220):
        if hash01(i, 81) > k:
            continue
        la = math.asin(hash01(i, 82) * 1.6 - 0.75)
        lo = hash01(i, 83) * 2 * math.pi + rot
        x, y, z = math.cos(la) * math.sin(lo), -math.sin(la), math.cos(la) * math.cos(lo)
        if z <= 0:
            continue
        px, py = cx + x * R, cy + y * R
        r = 4 + 3 * hash01(i, 84)
        L.d.ellipse((px - r, py - r, px + r, py + r), fill=th.cap + (230,))
        L.g.ellipse((px - r * 3, py - r * 3, px + r * 3, py + r * 3), fill=th.neon + (90,))
    return cam(c, 1.0, 1.06, cy=1000)


SCENES2 = {name[2:]: fn for name, fn in list(globals().items()) if name.startswith("s_") and callable(fn)}
