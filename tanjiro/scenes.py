"""26 планов ролика «Ты управляешь сердцем — как Дыхание Танджиро». Каждый план: draw(cv, t, lt).

Время событий — из build/words.json: w("СЛОВО", n) — старт n-го слова, wc(i, k) — k-е слово экрана i,
cap(i) — старт экрана субтитров.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import skia

import chars as C
import gfx as G
from gfx import (W, H, CYAN, GOLD, RED, ORANGE, GREEN, PINK, WHITE, paint, col, mix, glow, lin, ease_out, ease_io,
                 ease_in, pop, clamp, text, title, chip, ring, rings, bokeh, embers, path_poly, radial, linear,
                 bg_radial, comic, hud_card, bar, badge)

HERE = Path(__file__).resolve().parent
DATA = json.load(open(HERE / "build" / "words.json", encoding="utf-8"))
WORDS = DATA["words"]
CAPS = DATA["captions"]
T_END = round(DATA["duration"] + 0.33, 2)
LOOP_EV = T_END - 0.10
WATER = "#4fb6ff"
HEART = (580, 850)          # сердце парня в хуке (шов петли)


def w(word, n=1):
    k = 0
    for x in WORDS:
        if x["text"].upper().startswith(word.upper()):
            k += 1
            if k == n:
                return x["t"]
    raise KeyError(word)


def wc(i, k=0):
    return [x for x in WORDS if x["cap"] == i][k]["t"]


def cap(i):
    return CAPS[i]["t0"]


def cam(cv, sc, cx=540, cy=960):
    cv.translate(cx, cy)
    cv.scale(sc, sc)
    cv.translate(-cx, -cy)


def dark_overlay(cv, a):
    if a > 0:
        cv.drawRect(skia.Rect(0, 0, W, H), paint("#000000", a))


# ============================================================================ элементы
def heart_path(x, y, r):
    p = skia.Path()
    p.moveTo(x, y + r * 0.95)
    p.cubicTo(x - r * 1.7, y - r * 0.15, x - r * 0.95, y - r * 1.45, x, y - r * 0.55)
    p.cubicTo(x + r * 0.95, y - r * 1.45, x + r * 1.7, y - r * 0.15, x, y + r * 0.95)
    p.close()
    return p


def beat_k(phase):
    """пульс сердца по фазе удара (0..1): резкий толчок и спад"""
    u = phase % 1.0
    return math.exp(-((u - 0.05) / 0.06) ** 2) + 0.45 * math.exp(-((u - 0.3) / 0.07) ** 2)


def heart(cv, x, y, r, phase, c=RED, a=1.0):
    k = beat_k(phase)
    rr = r * (1 + 0.14 * k)
    glow(cv, x, y, rr * 2.6, c, (0.35 + 0.4 * k) * a)
    hp = heart_path(x, y, rr)
    cv.drawPath(hp, paint(shader=radial(x - rr * 0.3, y - rr * 0.4, rr * 1.6, [col(mix(c, "#ffffff", 0.45), a), col(c, a),
                                                                              col(mix(c, "#000000", 0.5), a)])))
    cv.drawPath(hp, paint("#0b0710", a, stroke=6))
    cv.drawOval(skia.Rect(x - rr * 0.75, y - rr * 0.85, x - rr * 0.35, y - rr * 0.6), paint("#ffffff", 0.5 * a))


def phase_of(t, bpm_fn):
    """интеграл частоты: фаза удара к моменту t"""
    n = max(1, int(t * 60))
    dt = t / n
    return sum(bpm_fn(i * dt) for i in range(n)) * dt / 60.0


def ecg(cv, x0, x1, y, t, bpm_fn, c=RED, amp=90, speed=320, a=1.0):
    ph = phase_of(t, bpm_fn)
    pts = []
    tt = t
    step = 4
    px = x1
    while px >= x0:
        u = ph % 1.0
        v = 0.0
        v += 0.12 * math.exp(-((u - 0.12) / 0.03) ** 2)
        v -= 0.18 * math.exp(-((u - 0.22) / 0.008) ** 2)
        v += 1.0 * math.exp(-((u - 0.24) / 0.012) ** 2)
        v -= 0.3 * math.exp(-((u - 0.265) / 0.01) ** 2)
        v += 0.22 * math.exp(-((u - 0.45) / 0.05) ** 2)
        pts.append((px, y - v * amp))
        dt = step / speed
        ph -= bpm_fn(max(0.0, tt)) / 60.0 * dt
        tt -= dt
        px -= step
    pth = path_poly(pts, close=False)
    cv.drawPath(pth, paint(c, 0.45 * a, stroke=14, blur=8, blend="screen"))
    cv.drawPath(pth, paint(c, a, stroke=5))
    glow(cv, pts[0][0], pts[0][1], 40, c, 0.8 * a)
    cv.drawCircle(pts[0][0], pts[0][1], 8, paint("#ffffff", a))


def lungs(cv, x, y, s, fill=0.5, c=CYAN, a=1.0):
    k = 1 + 0.08 * fill
    cv.drawLine(x, y - 190 * s, x, y - 70 * s, paint(c, a, stroke=12 * s))
    for sx in (-1, 1):
        cv.drawLine(x, y - 80 * s, x + sx * 50 * s, y - 40 * s, paint(c, a, stroke=9 * s))
        lobe = path_poly([(x + sx * 24 * s, y - 120 * s), (x + sx * 70 * s * k, y - 140 * s), (x + sx * 118 * s * k, y - 60 * s),
                          (x + sx * 130 * s * k, y + 80 * s * k), (x + sx * 100 * s * k, y + 130 * s * k),
                          (x + sx * 40 * s, y + 110 * s * k), (x + sx * 30 * s, y)], smooth=0.8)
        cv.drawPath(lobe, paint(c, (0.12 + 0.5 * fill) * a))
        cv.drawPath(lobe, paint(c, 0.6 * fill * a, stroke=22 * s, blur=14 * s, blend="screen"))
        cv.drawPath(lobe, paint(c, a, stroke=5 * s))
        for j in range(3):
            bx = x + sx * (50 + j * 22) * s
            cv.drawLine(x + sx * 50 * s, y - 40 * s, bx, y + (20 + j * 30) * s, paint(c, 0.5 * a, stroke=3 * s))


def breath(cv, x, y, t, dx=1.0, dy=0.3, k=1.0, c=CYAN, length=380, n=7, seed=1):
    """поток выдоха/вдоха: изогнутые струйки и частицы"""
    if k <= 0:
        return
    r_ = G.rnd(seed)
    for i in range(n):
        ph = (t * 1.6 + i / n) % 1.0
        L = length * ph * k
        wob = 30 * math.sin(t * 5 + i)
        px, py = x + dx * L, y + dy * L + wob * ph
        rad = 6 + 26 * ph
        cv.drawCircle(px, py, rad, paint(c, 0.35 * (1 - ph) * k, blur=rad * 0.5))
    for j in range(3):
        off = (j - 1) * 18
        pts = [(x + dx * L_ - dy * off, y + dy * L_ + dx * off + 16 * math.sin(L_ / 50 - t * 8 + j))
               for L_ in range(0, int(length * k), 20)]
        if len(pts) > 2:
            cv.drawPath(path_poly(pts, close=False, smooth=1), paint(c, 0.5 * k, stroke=4))


def water_swirl(cv, cx, cy, R, t, a=1.0, sp=1.4, c=WATER):
    """вода из «Дыхания воды»: синие ленты по кругу с белыми завитками пены"""
    for i, (rk, sweep, wd) in enumerate(((1.0, 230, 46), (0.78, 180, 32), (1.2, 150, 26))):
        r = R * rk
        a0 = math.degrees(t * sp * (1 if i != 1 else -1.3)) + i * 120
        rect = skia.Rect(cx - r, cy - r * 0.62, cx + r, cy + r * 0.62)
        cv.drawArc(rect, a0, sweep, False, paint(c, 0.45 * a, stroke=wd * 1.8, blur=18, blend="screen"))
        cv.drawArc(rect, a0, sweep, False, paint("#1a5adf", 0.9 * a, stroke=wd))
        cv.drawArc(rect, a0, sweep, False, paint("#8fd8ff", 0.95 * a, stroke=wd * 0.35))
        cv.drawArc(rect, a0 + sweep * 0.2, sweep * 0.6, False, paint("#ffffff", 0.8 * a, stroke=3))
        for j in range(4):
            ang = math.radians(a0 + sweep * (j + 0.5) / 4)
            fx, fy = cx + math.cos(ang) * (r + wd * 0.4), cy + math.sin(ang) * (r + wd * 0.4) * 0.62
            cv.drawArc(skia.Rect(fx - 14, fy - 14, fx + 14, fy + 14), math.degrees(ang) + 90 + t * 200, 260, False,
                       paint("#ffffff", 0.85 * a, stroke=4))


def water_slash(cv, x0, y0, x1, y1, k, a=1.0, bend=160):
    """дуга удара водой: k 0..1 — проход"""
    if k <= 0:
        return
    pts = []
    for i in range(31):
        q = i / 30 * k
        mx = x0 + (x1 - x0) * q
        my = y0 + (y1 - y0) * q - bend * 4 * q * (1 - q)
        pts.append((mx, my))
    pth = path_poly(pts, close=False, smooth=1)
    fade = 1 - lin(k, 0.85, 1.0) * 0
    cv.drawPath(pth, paint(WATER, 0.5 * a * fade, stroke=90, blur=20, blend="screen"))
    cv.drawPath(pth, paint("#1a5adf", a * fade, stroke=46))
    cv.drawPath(pth, paint("#bfe8ff", a * fade, stroke=14))
    for i in range(0, len(pts), 5):
        fx, fy = pts[i]
        cv.drawArc(skia.Rect(fx - 16, fy - 40, fx + 16, fy - 8), 180, 250, False, paint("#ffffff", 0.8 * a, stroke=4))


def stage(cv, t, lit=1.0):
    """сцена: занавес, прожектор, микрофон"""
    bg_radial(cv, 540, 760, 1300, mix("#1a0e2a", "#3a2050", lit), "#030205", mid="#120a1e")
    cone = path_poly([(470, -40), (610, -40), (980, 1300), (100, 1300)])
    cv.drawPath(cone, paint(shader=linear(0, 0, 0, 1300, [col("#fff1d6", 0.28 * lit), col("#fff1d6", 0.06 * lit)])))
    cv.drawRect(skia.Rect(0, 1240, W, H), paint(shader=linear(0, 1240, 0, H, [col("#24182e"), col("#060409")])))
    cv.drawOval(skia.Rect(150, 1190, 930, 1330), paint("#fff1d6", 0.18 * lit))
    for sx in (-1, 1):
        x0 = 0 if sx < 0 else W
        for k in range(5):
            xx = x0 - sx * (k * 40)
            cv.drawRect(skia.Rect(min(xx, xx - sx * 40), 0, max(xx, xx - sx * 40), 1300),
                        paint(mix("#5a0a18", "#8a1828", (k % 2) * 0.6)))
        cv.drawRect(skia.Rect(0 if sx < 0 else W - 200, 0, 200 if sx < 0 else W, 1300),
                    paint(shader=linear(x0, 0, x0 - sx * 200, 0, [col("#000000", 0.0), col("#000000", 0.55)])))
    cv.drawRect(skia.Rect(0, 0, W, 90), paint("#5a0a18"))
    cv.drawRect(skia.Rect(0, 80, W, 100), paint("#c8a040", 0.8))
    bokeh(cv, t, seed=3, n=10, colors=("#ffd27a", "#ff6fae", "#9b7bff"), a=0.12)


def forest(cv, t, moon_y=520, moon_r=180, tint="#16305a"):
    bg_radial(cv, 540, moon_y, 1400, tint, "#020308", mid="#081428")
    G.moon(cv, 540, moon_y, moon_r, c="#f2f6ff", halo="#8fc8ff")
    r_ = G.rnd(9)
    for layer, (y0, cc, n) in enumerate(((1050, "#0b1830", 7), (1150, "#060e1e", 6), (1260, "#02060e", 5))):
        for i in range(n):
            x = (i + 0.5) / n * W + r_.uniform(-60, 60)
            hgt = r_.uniform(500, 800) - layer * 60
            wd = r_.uniform(140, 220)
            cv.drawRect(skia.Rect(x - 14, y0 - hgt * 0.3, x + 14, H), paint(cc))
            for k in range(4):
                yy = y0 - hgt + k * hgt * 0.22
                cv.drawPath(path_poly([(x, yy), (x + wd * (0.4 + k * 0.17), yy + hgt * 0.32),
                                       (x - wd * (0.4 + k * 0.17), yy + hgt * 0.32)]), paint(cc))
        cv.drawRect(skia.Rect(0, y0 - 60, W, y0 + 120), paint(shader=linear(0, y0 - 60, 0, y0 + 120,
                                                                            [col("#9fc8ff", 0.0), col("#9fc8ff", 0.08),
                                                                             col("#9fc8ff", 0.0)])))
    cv.drawRect(skia.Rect(0, 1300, W, H), paint(shader=linear(0, 1300, 0, H, [col("#02060e"), col("#010205")])))


def demon(cv, x, y, s, t, a=1.0, hit=0.0):
    """силуэт демона: рога, когти, красные глаза"""
    c = mix("#0a0408", "#3a0a10", hit)
    body = path_poly([(x - 90 * s, y), (x + 90 * s, y), (x + 120 * s, y + 420 * s), (x - 120 * s, y + 420 * s)], smooth=0.3)
    cv.drawPath(body, paint(c, a))
    cv.drawCircle(x, y - 90 * s, 78 * s, paint(c, a))
    for sx in (-1, 1):
        horn = path_poly([(x + sx * 30 * s, y - 150 * s), (x + sx * 80 * s, y - 250 * s), (x + sx * 60 * s, y - 140 * s)])
        cv.drawPath(horn, paint(c, a))
        arm = C.limb([(x + sx * 90 * s, y + 30 * s), (x + sx * 190 * s, y + 160 * s), (x + sx * 230 * s, y + 40 * s)],
                     [60 * s, 50 * s, 40 * s])
        cv.drawPath(arm, paint(c, a))
        for k in range(3):
            cx_, cy_ = x + sx * 230 * s, y + 40 * s
            cv.drawLine(cx_, cy_, cx_ + sx * (30 + k * 6) * s, cy_ - (50 - k * 22) * s, paint(c, a, stroke=9 * s))
        leg = C.limb([(x + sx * 60 * s, y + 400 * s), (x + sx * 100 * s, y + 600 * s), (x + sx * 90 * s, y + 800 * s)],
                     [80 * s, 66 * s, 56 * s])
        cv.drawPath(leg, paint(c, a))
        ex = x + sx * 30 * s
        glow(cv, ex, y - 100 * s, 50 * s, "#ff2a2a", 0.8 * a)
        cv.drawPath(path_poly([(ex - 18 * s, y - 104 * s), (ex + 18 * s, y - 100 * s), (ex, y - 92 * s)]),
                    paint("#ff5a5a", a))
    for p in (body,):
        cv.drawPath(p, paint("#ff6a6a", 0.4 * a, stroke=4 * s))


def kanji_title(cv, t, t0, y=168, sub="ДЫХАНИЕ"):
    if t < t0:
        return
    k = ease_out(lin(t, t0, t0 + 0.14))
    text(cv, "全集中", 540, y, "jps", 150 * (1.2 - 0.2 * k), "#e6f4ff", k, "c", ca=4, glow_c=WATER, glow_r=18,
         blur=(1 - k) * 8)
    text(cv, sub, 540, y + 122, "osw", 56, WHITE, k, "c", tracking=8, ca=2.5, glow_c=WATER, glow_r=8)


def bpm_chip(cv, x, y, v, c, a=1.0, size=64):
    text(cv, f"{v:.0f}", x, y, "osw", size * 1.6, WHITE, a, "c", grad=("#ffffff", mix(c, "#ffffff", 0.5)), ca=3,
         glow_c=c, glow_r=12)
    text(cv, "УДАРОВ/МИН", x, y + size * 1.05, "osw", size * 0.45, c, a, "c", tracking=3, shadow=0.5)


def tips_badge(cv, t, n, label, c, t0):
    badge(cv, n, label, 90, 120, c, t=t, t0=t0)
    for i in range(3):
        on = i < n
        cv.drawCircle(830 + i * 56, 120, 18 if i == n - 1 else 14, paint([ORANGE, CYAN, GOLD][i] if on else "#3a4056", 1))
        if i == n - 1:
            cv.drawCircle(830 + i * 56, 120, 26, paint([ORANGE, CYAN, GOLD][i], 0.5, stroke=3))


def arrow(cv, x0, y0, x1, y1, c, a=1.0, wd=10):
    cv.drawLine(x0, y0, x1, y1, paint(c, a, stroke=wd))
    ang = math.atan2(y1 - y0, x1 - x0)
    hp = path_poly([(x1 + math.cos(ang) * wd * 2, y1 + math.sin(ang) * wd * 2),
                    (x1 + math.cos(ang + 2.4) * wd * 2.6, y1 + math.sin(ang + 2.4) * wd * 2.6),
                    (x1 + math.cos(ang - 2.4) * wd * 2.6, y1 + math.sin(ang - 2.4) * wd * 2.6)])
    cv.drawPath(hp, paint(c, a))


# ============================================================================ планы
def hook_bpm(t):
    return 124.0


def s_hook(cv, t, lt, end_mode=False):
    """A: сцена, сердце колотится."""
    cv.save()
    cam(cv, 1.0 + 0.015 * lt)
    stage(cv, t)
    cv.drawLine(380, 1240, 380, 960, paint("#202028", 1, stroke=10))
    cv.drawLine(380, 960, 420, 900, paint("#202028", 1, stroke=8))
    cv.drawRoundRect(skia.Rect(404, 850, 450, 920), 22, 22, paint("#2a2a34"))
    C.guy(cv, 560, 700, 0.95, t, pose="idle", mouth="flat", sweat=True, wide=0.6, look=(0.3, 0.2), rim="#ffd8a0",
          rim_a=0.5)
    cv.restore()
    ph = t * 124 / 60
    heart(cv, *HEART, 58, ph, RED)
    k = beat_k(ph)
    if k > 0.6:
        for i in range(2):
            ring(cv, *HEART, k, 0.6 + i * 0.1, dur=0.5, max_r=260, c=RED, width=3, a=0.6)
    chip(cv, "124 УДАРА/МИН", 800, 640, c=RED, size=38)


def s_exhale(cv, t, lt):
    """B: крупно — долгий выдох."""
    cv.save()
    cam(cv, 1.0 + 0.035 * lt, 540, 900)
    stage(cv, t, lit=0.8)
    t0 = w("ВЫДОХ")
    ex = ease_out(lin(t, t0 - 0.15, t0 + 0.2))
    C.guy_head(cv, 470, 1560, 2.6, t, mouth="open" if ex > 0.3 else "flat", sweat=ex < 0.5, eyes_closed=(ex > 0.5, ex > 0.5),
               rim="#ffd8a0")
    cv.restore()
    mx, my = 470 + 0 * 2.6, 960 + (1560 - 64 * 2.6 - 960) * (1.0 + 0.035 * lt)
    breath(cv, 520, my, t, dx=0.85, dy=0.2, k=ex, c=CYAN, length=520, n=9)
    a = ease_out(lin(t, t0, t0 + 0.2))
    chip(cv, "ДОЛГИЙ ВЫДОХ", 760, 520, c=CYAN, size=46, a=a, scale=pop(t, t0))


def calm_bpm(t):
    t0 = w("ЗАТИХЛО")
    return 124 - 56 * ease_io(lin(t, t0 - 0.2, t0 + 0.7))


def s_calm(cv, t, lt):
    """C: пульс падает 124 → 68, сердце остывает."""
    bg_radial(cv, 540, 820, 1200, "#141e3a", "#020308")
    bokeh(cv, t, seed=5, n=12, colors=("#5ec8ff", "#ff6fae"), a=0.13)
    k = ease_io(lin(t, w("ЗАТИХЛО") - 0.2, w("ЗАТИХЛО") + 0.7))
    c = mix(RED, CYAN, k)
    heart(cv, 540, 580, 120, phase_of(t, calm_bpm), c)
    bpm_chip(cv, 540, 860, calm_bpm(t), c, size=56)
    ecg(cv, 60, 1020, 1160, t, calm_bpm, c=c, amp=80)


def s_reveal(cv, t, lt):
    """D: «Дыхание Полного Сосредоточения Танджиро» — лес, луна, вода."""
    cv.save()
    cam(cv, 1.0 + 0.015 * lt)
    forest(cv, t, 560, 220)
    G.speed_lines(cv, 540, 860, t, n=60, c="#cfe8ff", a=0.18, r0=520)
    water_swirl(cv, 540, 1080, 470, t, a=0.55 + 0.45 * ease_out(lin(t, w("ДЫХАНИЕ"), w("ДЫХАНИЕ") + 0.3)))
    C.tanjiro(cv, 540, 700, 0.92, t, pose="sword", sword_glow=WATER, sword_k=0.8, eye_glow=0.4)
    embers(cv, t, seed=4, n=24, c="#8fd8ff", area=(0, 500, W, H))
    cv.restore()
    rings(cv, 540, 820, t, w("ДЫХАНИЕ"), c=WATER, max_r=980, n=2, width=5)
    kanji_title(cv, t, w("ДЫХАНИЕ"))
    a = ease_out(lin(t, w("ТАНДЖИРО") - 0.05, w("ТАНДЖИРО") + 0.15))
    chip(cv, "ТАНДЖИРО", 540, 1640, c=ORANGE, size=46, a=a, scale=pop(t, w("ТАНДЖИРО")))
    chip(cv, "DEMON SLAYER", 540, 1730, c="#8fd8ff", size=26, a=0.75 * a)


def s_face(cv, t, lt):
    """E: крупно Танджиро, пар дыхания."""
    cv.save()
    cam(cv, 1.0 + 0.03 * lt, 540, 900)
    forest(cv, t, 300, 150)
    blow = 0.5 + 0.5 * math.sin(t * 2.2)
    C.tanjiro_head(cv, 540, 1480, 3.6, t, mouth="blow" if blow > 0.4 else "flat", rim=WATER, rim_a=0.4,
                   eye_glow=0.5 * ease_out(lin(t, w("ОСВОИТЬ"), w("ОСВОИТЬ") + 0.3)), glow_c=WATER)
    cv.restore()
    cv.drawRect(skia.Rect(0, 0, W, H), paint(shader=linear(0, 0, 0, H, [col("#000000", 0.0), col("#000000", 0.0),
                                                                        col("#02040c", 0.7)], [0.0, 0.55, 0.8])))
    cv.drawRect(skia.Rect(0, 0, W, H), paint("#0a2a5a", 0.25, blend="mult"))
    breath(cv, 560, 1270, t, dx=0.6, dy=0.5, k=blow, c="#cfe8ff", length=360, n=8, seed=3)
    rings(cv, 540, 1000, t, w("ОСВОИТЬ"), c=WATER, max_r=900, n=2, width=4)


def s_fight(cv, t, lt):
    """F: бой с демоном — удар водой."""
    cv.save()
    cam(cv, 1.04 + 0.02 * lt)
    bg_radial(cv, 540, 700, 1300, "#3a0a18", "#020103", mid="#140308")
    G.moon(cv, 760, 360, 140, c="#ffe6e6", halo="#ff6a6a")
    th = w("ДЕМОНОМ")
    hit = ease_out(lin(t, th + 0.1, th + 0.25)) * (1 - lin(t, th + 0.5, th + 1.0))
    demon(cv, 290 - 30 * hit, 720, 0.95, t, hit=hit)
    C.tanjiro(cv, 790, 700, 0.85, t, pose="sword", sword_glow=WATER, sword_k=1.0)
    cv.restore()
    k = ease_out(lin(t, th - 0.1, th + 0.25))
    water_slash(cv, 900, 560, 80, 1150, k, a=1.0 - lin(t, th + 0.6, th + 1.1))
    comic(cv, "ВЖУХ!", 300, 470, t, th, size=110, c=WHITE, rot=-0.15, dur=0.9)
    ring(cv, 290, 900, t, th + 0.1, dur=0.45, max_r=600, c=WATER, width=5)


def s_control(cv, t, lt):
    """G: управляет телом через дыхание — светятся лёгкие."""
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    forest(cv, t, 480, 160)
    br = 0.5 + 0.5 * math.sin(t * 2.4)
    C.tanjiro(cv, 540, 640, 0.95, t, pose="chest", closed=True, breath=br, rim=WATER)
    cv.restore()
    Z = 1.0 + 0.02 * lt
    lungs(cv, 540, 960 + (880 - 960) * Z, 0.75 * Z, fill=br, c=CYAN, a=0.85)
    title(cv, "КОНТРОЛЬ", t, w("ТЕЛОМ"), y=200, size=150, tint=CYAN, glow_c=CYAN, grad=("#ffffff", "#b8e8ff"))


def s_you(cv, t, lt):
    """H: «и ты умеешь то же самое»."""
    cv.save()
    cam(cv, 1.0 + 0.018 * lt)
    bg_radial(cv, 540, 820, 1200, "#2c3e6e", "#03050c", mid="#121c38")
    bokeh(cv, t, seed=5, n=16, colors=("#5ec8ff", "#9b7bff", "#ffffff"), a=0.18)
    C.guy(cv, 540, 760, 0.95, t, pose="idle", mouth="smile", rim="#9fd3ff", rim_a=0.75)
    cv.restore()
    br = 0.5 + 0.5 * math.sin(t * 2.4)
    k = ease_out(lin(t, wc(15, 1), wc(15, 1) + 0.3))
    if k > 0:
        lungs(cv, 540, 980, 0.62, fill=br * k, c=CYAN, a=k)
    rings(cv, 540, 980, t, wc(15, 1), c=CYAN, max_r=600, n=2)
    title(cv, "У ТЕБЯ ТОЖЕ", t, wc(15, 1), y=210, size=130, grad=("#ffffff", "#b8dcff"), tint=CYAN)


def gas_bpm(t):
    return 66 + 18 * ease_io(lin(t, cap(17), cap(18) + 0.4))


def s_gas(cv, t, lt):
    """I: вдох — сердце ускоряется."""
    bg_radial(cv, 540, 820, 1200, "#3a1a0a", "#050201", mid="#180a04")
    k = ease_io(lin(t, cap(17), cap(18) + 0.4))
    lungs(cv, 300, 760, 0.7, fill=k, c=ORANGE)
    arrow(cv, 300, 440, 300, 540, ORANGE, a=0.9)
    text(cv, "ВДОХ", 300, 400, "osw", 46, ORANGE, 1, "c", shadow=0.5)
    heart(cv, 780, 760, 100, phase_of(t, gas_bpm), mix(RED, ORANGE, 0.4))
    ecg(cv, 60, 1020, 1120, t, gas_bpm, c=ORANGE, amp=90)
    text(cv, f"{gas_bpm(t):.0f} УД/МИН", 780, 960, "osw", 50, "#ffd0a0", 1, "c", shadow=0.5)
    title(cv, "ГАЗ", t, w("УСКОРЯЕТСЯ"), y=210, size=170, tint=ORANGE, glow_c=ORANGE, grad=("#ffffff", "#ffd0a0"))


def brake_bpm(t):
    return 84 - 20 * ease_io(lin(t, cap(19), cap(20) + 0.6))


def s_slow(cv, t, lt):
    """J: выдох — сердце замедляется."""
    bg_radial(cv, 540, 820, 1200, "#0a2a3a", "#010305", mid="#04121a")
    k = 1 - ease_io(lin(t, cap(19), cap(20) + 0.6))
    lungs(cv, 300, 760, 0.7, fill=k, c=CYAN)
    arrow(cv, 300, 540, 300, 440, CYAN, a=0.9)
    text(cv, "ВЫДОХ", 300, 400, "osw", 46, CYAN, 1, "c", shadow=0.5)
    heart(cv, 780, 760, 100, phase_of(t, brake_bpm), mix(RED, CYAN, 0.5))
    ecg(cv, 60, 1020, 1120, t, brake_bpm, c=CYAN, amp=90, speed=260)
    text(cv, f"{brake_bpm(t):.0f} УД/МИН", 780, 960, "osw", 50, "#bfe8ff", 1, "c", shadow=0.5)
    title(cv, "ВЫДОХ", t, w("ЗАМЕДЛЯЕТСЯ") - 0.3, y=210, size=170, tint=CYAN, glow_c=CYAN, grad=("#ffffff", "#b8e8ff"))


def s_vagus(cv, t, lt):
    """K: блуждающий нерв — от мозга к сердцу."""
    bg_radial(cv, 540, 900, 1200, "#141e3a", "#020308")
    bokeh(cv, t, seed=11, n=12, colors=("#5ec8ff", "#ffd27a"), a=0.12)
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    body = path_poly([(540, 300), (640, 330), (660, 440), (620, 520), (600, 560), (780, 620), (820, 900), (780, 1250),
                      (300, 1250), (260, 900), (300, 620), (480, 560), (460, 520), (420, 440), (440, 330)], smooth=0.6)
    cv.drawPath(body, paint("#1a2440", 0.9))
    cv.drawPath(body, paint("#8fb3ff", 0.6, stroke=5))
    cv.drawOval(skia.Rect(470, 340, 610, 450), paint("#c8b8ff", 0.25))
    cv.drawOval(skia.Rect(470, 340, 610, 450), paint("#c8b8ff", 0.8, stroke=4))
    heart(cv, 580, 820, 55, t * 70 / 60, RED, a=0.95)
    nerve = [(540, 450), (528, 560), (520, 680), (548, 790), (520, 920), (500, 1060), (520, 1200)]
    k = ease_out(lin(t, w("БЛУЖДАЮЩИЙ") - 0.2, w("БЛУЖДАЮЩИЙ") + 0.5))
    npath = path_poly(nerve[: max(2, int(2 + 5 * k))], close=False, smooth=1)
    cv.drawPath(npath, paint(GOLD, 0.5, stroke=22, blur=12, blend="screen"))
    cv.drawPath(npath, paint(GOLD, 1, stroke=7))
    if k >= 1:
        q = ((t - w("БЛУЖДАЮЩИЙ")) / 0.8) % 1.0
        seg = min(len(nerve) - 2, int(q * (len(nerve) - 1)))
        u = q * (len(nerve) - 1) - seg
        px = nerve[seg][0] + (nerve[seg + 1][0] - nerve[seg][0]) * u
        py = nerve[seg][1] + (nerve[seg + 1][1] - nerve[seg][1]) * u
        G.photon(cv, px, py, r=12, c="#ffd27a")
    cv.restore()
    chip(cv, "БЛУЖДАЮЩИЙ НЕРВ", 540, 210, c=GOLD, size=50, a=k, scale=pop(t, w("БЛУЖДАЮЩИЙ")))
    breath(cv, 560, 520, t, dx=1.0, dy=0.1, k=1 - lin(t, cap(22), cap(22) + 0.5), c=CYAN, length=300, n=6)


def s_pedal(cv, t, lt):
    """L: это тормоз для сердца."""
    bg_radial(cv, 540, 820, 1200, "#0a2a3a", "#010305", mid="#04121a")
    tb = w("ТОРМОЗ")
    k = ease_out(lin(t, tb - 0.1, tb + 0.2))
    bpm = 80 - 18 * ease_io(lin(t, tb, tb + 1.2))
    heart(cv, 540, 640, 130, t * bpm / 60, mix(RED, CYAN, 0.6 * k))
    # педаль тормоза
    cv.save()
    cv.translate(540, 1030)
    cv.rotate(-10 + 18 * k)
    cv.drawRoundRect(skia.Rect(-150, -40, 150, 40), 20, 20, paint("#2a2e3a"))
    for i in range(5):
        cv.drawLine(-120 + i * 60, -30, -120 + i * 60, 30, paint("#4a5060", 1, stroke=6))
    cv.drawRoundRect(skia.Rect(-150, -40, 150, 40), 20, 20, paint(CYAN if k > 0.5 else "#8fa0c8", 1, stroke=5))
    cv.restore()
    cv.drawLine(540, 1070, 540, 1160, paint("#2a2e3a", 1, stroke=24))
    ring(cv, 540, 1030, t, tb, dur=0.45, max_r=500, c=CYAN, width=5)
    text(cv, f"{bpm:.0f} УД/МИН", 540, 880, "osw", 50, "#bfe8ff", 1, "c", shadow=0.5)
    title(cv, "ТОРМОЗ", t, tb, y=230, size=170, tint=CYAN, glow_c=CYAN, grad=("#ffffff", "#b8e8ff"))


def s_stress(cv, t, lt):
    """M: под стрессом — частое поверхностное дыхание."""
    cv.save()
    sh = 3 * math.sin(t * 40)
    cv.translate(sh, 0)
    cam(cv, 1.04 + 0.03 * lt)
    bg_radial(cv, 540, 820, 1200, "#4a0a14", "#050102", mid="#1e0306")
    C.guy(cv, 540, 720, 0.95, t, pose="idle", mouth="open", sweat=True, wide=1.0, rim="#ff8a8a", rim_a=0.6)
    cv.restore()
    ph = (t * 3.2) % 1.0
    for i in range(3):
        q = (ph + i / 3) % 1.0
        breath(cv, 560, 560, q * 0.5, dx=0.9, dy=-0.2, k=0.5 * (1 - q), c="#ffb0b0", length=160, n=3, seed=i)
    lungs(cv, 540, 950, 0.5, fill=0.3 + 0.2 * math.sin(t * 20), c=RED, a=0.8)
    chip(cv, "20+ ВДОХОВ/МИН", 540, 300, c=RED, size=46, a=ease_out(lin(t, w("ЧАСТОЕ") - 0.1, w("ЧАСТОЕ") + 0.1)))
    chip(cv, "ТОЛЬКО ГРУДЬЮ", 540, 400, c=ORANGE, size=36,
         a=ease_out(lin(t, w("ПОВЕРХНОСТНОЕ") - 0.1, w("ПОВЕРХНОСТНОЕ") + 0.1)))


def s_alarm(cv, t, lt):
    """N: мозг думает, что опасность рядом."""
    bg_radial(cv, 540, 820, 1200, "#4a0a14", "#050102", mid="#1e0306")
    blink = 0.5 + 0.5 * math.sin(t * 14)
    p = path_poly([(390, 760), (380, 690), (430, 630), (510, 600), (600, 610), (680, 660), (700, 740), (660, 800),
                   (580, 810), (480, 820)], smooth=0.9)
    cv.drawPath(p, paint("#3a2450", 0.9))
    cv.drawPath(p, paint(RED, 0.4 + 0.5 * blink, stroke=22, blur=12, blend="screen"))
    cv.drawPath(p, paint("#ff9ab0", 1, stroke=6))
    tr = path_poly([(540, 880), (660, 1090), (420, 1090)])
    ta = ease_out(lin(t, w("ОПАСНОСТЬ") - 0.1, w("ОПАСНОСТЬ") + 0.1))
    cv.drawPath(tr, paint(RED, ta * (0.6 + 0.4 * blink)))
    cv.drawPath(tr, paint("#ffffff", ta, stroke=6))
    text(cv, "!", 540, 1060, "osw", 140, WHITE, ta, "c", shadow=0)
    for i in range(6):
        ang = i / 6 * 6.283 + t
        glow(cv, 540 + math.cos(ang) * 300, 720 + math.sin(ang) * 220, 60, RED, 0.3 * blink)
    title(cv, "ОПАСНОСТЬ", t, w("ОПАСНОСТЬ"), y=230, size=150, c="#ffd6de", grad=("#ffffff", "#ff9ab0"), tint=RED,
          glow_c="#ff5a7a", shake=5.0, extrude=6, ex_col="#5a0a1a")


def s_six(cv, t, lt):
    """O: около 6 вдохов в минуту — «всё под контролем»."""
    bg_radial(cv, 540, 820, 1200, "#0a2a22", "#010403", mid="#041610")
    bokeh(cv, t, seed=13, n=12, colors=("#7cffb0", "#5ec8ff"), a=0.13)
    k = ease_out(lin(t, w("ШЕСТИ") - 0.1, w("ШЕСТИ") + 0.3))
    # волна дыхания: 10 с на вдох-выдох
    pts = []
    for i in range(0, 1001, 10):
        x = 40 + i
        ph = (x / 1000) * 2.2 - t * 0.35
        pts.append((x, 860 - 200 * math.sin(ph * 6.283)))
    pth = path_poly(pts, close=False, smooth=1)
    cv.drawPath(pth, paint(GREEN, 0.4, stroke=26, blur=14, blend="screen"))
    cv.drawPath(pth, paint(GREEN, 1, stroke=7))
    for lab, yy in (("ВДОХ", 600), ("ВЫДОХ", 1120)):
        text(cv, lab, 60, yy, "osw", 36, "#c8ffe0", 0.8, "l", shadow=0.4)
    v = 6 if k >= 1 else 6 + 14 * (1 - k)
    text(cv, f"{v:.0f}", 540, 300, "osw", 200, WHITE, k, "c", grad=("#ffffff", "#c8ffe0"), ca=4, glow_c=GREEN, glow_r=16)
    text(cv, "ВДОХОВ В МИНУТУ", 540, 440, "osw", 44, GREEN, k, "c", tracking=4, shadow=0.5)
    tk = w("КОНТРОЛЕМ")
    if t > tk:
        G.check(cv, 900, 300, 1.8 * pop(t, tk), GREEN)
    rings(cv, 540, 300, t, tk, c=GREEN, max_r=600, n=2)


def s_stanford(cv, t, lt):
    """P: Стэнфорд — 5 минут в день."""
    bg_radial(cv, 540, 820, 1200, "#2a1a08", "#030201", mid="#120a04")
    bokeh(cv, t, seed=17, n=12, colors=("#ffd27a", "#ff8a5a"), a=0.13)
    a = ease_out(lin(t, cap(33), cap(33) + 0.25))
    hud_card(cv, 140, 300, 800, 240, a=a, c=GOLD, title_s="ИССЛЕДОВАНИЕ")
    text(cv, "СТЭНФОРД · 2023", 540, 440, "osw", 70, WHITE, a, "c", grad=("#ffffff", "#ffe3a0"), glow_c=GOLD, glow_r=8)
    text(cv, "МЕСЯЦ, КАЖДЫЙ ДЕНЬ", 540, 510, "osw", 34, "#ffe3a0", a * 0.85, "c", tracking=3, shadow=0)
    tp = w("ПЯТЬ")
    k = ease_io(lin(t, tp, tp + 1.0))
    sec = int(300 * k)
    R = 220
    cv.drawCircle(540, 940, R, paint("#1a1408"))
    cv.drawArc(skia.Rect(540 - R, 940 - R, 540 + R, 940 + R), -90, 360 * k, False, paint(GOLD, 1, stroke=26))
    cv.drawArc(skia.Rect(540 - R, 940 - R, 540 + R, 940 + R), -90, 360 * k, False,
               paint(GOLD, 0.5, stroke=46, blur=14, blend="screen"))
    text(cv, f"{sec // 60}:{sec % 60:02d}", 540, 980, "osw", 130, WHITE, ease_out(lin(t, tp - 0.1, tp + 0.1)), "c",
         grad=("#ffffff", "#ffe3a0"), ca=3)
    chip(cv, "В ДЕНЬ", 540, 1220, c=GOLD, size=44, a=ease_out(lin(t, tp + 0.4, tp + 0.6)))


def s_mood(cv, t, lt):
    """Q: настроение — дыхание сильнее медитации."""
    bg_radial(cv, 540, 820, 1200, "#0a2a22", "#010403", mid="#041610")
    x0 = 120
    rows = [("ДЫХАНИЕ", 0.92, GREEN, w("НАСТРОЕНИЕ")), ("МЕДИТАЦИЯ", 0.55, CYAN, w("МЕДИТАЦИЯ") - 0.2)]
    for i, (lab, L, c, ts) in enumerate(rows):
        y = 760 + i * 230
        k = ease_out(lin(t, ts, ts + 0.6))
        cv.drawRoundRect(skia.Rect(x0, y, x0 + 840, y + 70), 35, 35, paint("#12201c"))
        cv.drawRoundRect(skia.Rect(x0, y, x0 + 840 * L * k, y + 70), 35, 35, paint(c))
        cv.drawRoundRect(skia.Rect(x0, y, x0 + 840 * L * k, y + 70), 35, 35, paint(c, 0.4, stroke=18, blur=12, blend="screen"))
        text(cv, lab, x0, y - 40, "osw", 44, c, 1, "l", shadow=0.4)
    tw = w("СИЛЬНЕЕ")
    if t > tw:
        comic(cv, "СИЛЬНЕЕ!", 760, 620, t, tw, size=80, c=WHITE, rot=0.1, dur=1.2)
    title(cv, "НАСТРОЕНИЕ", t, w("НАСТРОЕНИЕ"), y=260, size=140, tint=GREEN, glow_c=GREEN, grad=("#ffffff", "#c8ffe0"))


def s_howto(cv, t, lt):
    """R: «Как освоить Дыхание?» — Танджиро и волна."""
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    forest(cv, t, 760, 260)
    G.speed_lines(cv, 540, 900, t, n=70, c="#cfe8ff", a=0.2, r0=560)
    water_swirl(cv, 540, 1060, 500, t * 1.6, a=1.0)
    C.tanjiro(cv, 540, 720, 0.9, t, pose="sword", sword_glow=WATER, sword_k=1.0, eye_glow=0.6, glow_c=WATER)
    embers(cv, t, seed=9, n=40, c="#8fd8ff", area=(0, 500, W, H))
    cv.restore()
    a1 = ease_out(lin(t, cap(39) + 0.05, cap(39) + 0.2))
    text(cv, "КАК ОСВОИТЬ", 540, 120, "osw", 50, "#d0e8f8", a1, "c", tracking=6, shadow=0.7)
    title(cv, "ДЫХАНИЕ", t, wc(40, 0), y=230, size=160, tint=WATER, glow_c=WATER, grad=("#ffffff", "#c8ecff"))
    rings(cv, 540, 800, t, wc(40, 0), c=WATER, max_r=950, n=2)


def s_tip1(cv, t, lt):
    """S: совет 1 — двойной вдох носом, длинный выдох ртом."""
    cv.save()
    cam(cv, 1.0 + 0.02 * lt, 540, 900)
    bg_radial(cv, 540, 820, 1200, "#3a1e0a", "#050201", mid="#180c04")
    bokeh(cv, t, seed=21, n=12, colors=("#ffb36a", "#5ec8ff"), a=0.13)
    tex = wc(42, 2)
    C.guy_head(cv, 540, 1520, 2.4, t, mouth="open" if t > tex else "flat", eyes_closed=(True, True), rim="#ffc890")
    cv.restore()
    t1, t2 = wc(41, 1), wc(41, 2) + 0.2
    for i, tt in enumerate((t1, t2)):
        k = ease_out(lin(t, tt, tt + 0.35))
        if 0 < k < 1:
            arrow(cv, 860 - 260 * k, 760 - 60 * k + i * 30, 640 - 230 * k * 0 + 0, 960, ORANGE, a=1 - k * 0.3)
        comic(cv, f"ВДОХ {i + 1}", 820, 560 + i * 120, t, tt, size=64, c=ORANGE, rot=0.08, dur=1.4)
    # шкала лёгких: два шага
    fill = 0.5 * ease_out(lin(t, t1, t1 + 0.3)) + 0.5 * ease_out(lin(t, t2, t2 + 0.3))
    fill *= 1 - ease_io(lin(t, tex, tex + 1.6))
    cv.drawRoundRect(skia.Rect(90, 500, 150, 1000), 30, 30, paint("#1a1208"))
    cv.drawRoundRect(skia.Rect(90, 1000 - 500 * fill, 150, 1000), 30, 30, paint(ORANGE if t < tex else CYAN))
    cv.drawLine(80, 750, 160, 750, paint(WHITE, 0.5, stroke=3))
    text(cv, "ЛЁГКИЕ", 120, 1050, "osw", 30, "#ffd0a0", 1, "c", shadow=0.4)
    breath(cv, 560, 1370, t, dx=0.9, dy=0.15, k=ease_out(lin(t, tex, tex + 0.3)), c=CYAN, length=480, n=8)
    if t > tex:
        chip(cv, "ДЛИННЫЙ ВЫДОХ", 760, 1180, c=CYAN, size=40, scale=pop(t, tex))
    tips_badge(cv, t, 1, "ДВОЙНОЙ ВДОХ", ORANGE, cap(41))


def s_tip1b(cv, t, lt):
    """T: этот способ победил в исследовании."""
    bg_radial(cv, 540, 820, 1200, "#2a1a08", "#030201", mid="#120a04")
    base = 1150
    cols = [("ВЗДОХ", 560, GOLD, 540), ("КВАДРАТ", 400, "#8fa0c8", 220), ("МЕДИТАЦИЯ", 280, "#6a7898", 860)]
    for i, (lab, hgt, c, x) in enumerate(cols):
        k = ease_out(lin(t, cap(43) + i * 0.12, cap(43) + 0.6 + i * 0.12))
        hh = hgt * k
        cv.drawRect(skia.Rect(x - 120, base - hh, x + 120, base), paint(c))
        cv.drawRect(skia.Rect(x - 120, base - hh, x + 120, base), paint("#000000", 0.6, stroke=5))
        text(cv, lab, x, base + 60, "osw", 40, c, 1, "c", shadow=0.4)
    tw = w("ПОБЕДИЛ")
    if t > tw:
        s = pop(t, tw, 0.18)
        crown = path_poly([(460, 560), (480, 470), (510, 520), (540, 450), (570, 520), (600, 470), (620, 560)])
        cv.save()
        cv.translate(540, 520)
        cv.scale(s, s)
        cv.translate(-540, -520)
        glow(cv, 540, 510, 200, GOLD, 0.5)
        cv.drawPath(crown, paint(GOLD))
        cv.drawPath(crown, paint("#3a2a04", 1, stroke=5))
        cv.restore()
    rings(cv, 540, 510, t, tw, c=GOLD, max_r=600, n=2)
    title(cv, "ПОБЕДИТЕЛЬ", t, tw, y=260, size=140, tint=GOLD, glow_c=GOLD, grad=("#ffffff", "#ffe3a0"))
    tips_badge(cv, t, 1, "ДВОЙНОЙ ВДОХ", ORANGE, -10)


BOX = (240, 520, 840, 1120)   # квадрат дыхания


def box_progress(t):
    """позиция точки на квадрате (0..4 стороны) по словам «вдох, пауза, выдох, пауза»"""
    ks = [wc(47, 0), wc(47, 1), wc(48, 0), wc(48, 1), cap(49)]
    if t < ks[0]:
        return max(0.0, (t - cap(45)) / max(0.1, ks[0] - cap(45))) * 0.0
    for i in range(4):
        if t < ks[i + 1]:
            return i + (t - ks[i]) / (ks[i + 1] - ks[i])
    return 4.0


def draw_box(cv, t, sc=1.0, active=True):
    x0, y0, x1, y1 = BOX
    labels = [("ВДОХ 4", ORANGE), ("ПАУЗА 4", WHITE), ("ВЫДОХ 4", CYAN), ("ПАУЗА 4", WHITE)]
    pr = box_progress(t) if active else 0.0
    corners = [(x0, y1), (x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        (ax, ay), (bx, by) = corners[i], corners[i + 1]
        on = pr > i
        c = labels[i][1] if on else "#3a4466"
        cv.drawLine(ax, ay, bx, by, paint(c, 1, stroke=12))
        if on:
            q = min(1.0, pr - i)
            cv.drawLine(ax, ay, ax + (bx - ax) * q, ay + (by - ay) * q, paint(c, 0.5, stroke=34, blur=14, blend="screen"))
        mx, my = (ax + bx) / 2, (ay + by) / 2
        off = {0: (-80, 0), 1: (0, -60), 2: (80, 0), 3: (0, 70)}[i]
        if i in (0, 2):
            cv.save()
            cv.translate(mx + off[0], my)
            cv.rotate(-90 if i == 0 else 90)
            text(cv, labels[i][0], 0, 14, "osw", 44, c, 1, "c", shadow=0.4)
            cv.restore()
        else:
            text(cv, labels[i][0], mx, my + off[1] + 14, "osw", 44, c, 1, "c", shadow=0.4)
    i = min(3, int(pr))
    q = pr - i
    (ax, ay), (bx, by) = corners[i], corners[i + 1]
    px, py = ax + (bx - ax) * q, ay + (by - ay) * q
    glow(cv, px, py, 90, WHITE, 0.6)
    cv.drawCircle(px, py, 22, paint(WHITE))
    return pr


def s_box(cv, t, lt):
    """U: совет 2 — дыши квадратом."""
    bg_radial(cv, 540, 820, 1200, "#0a1e3a", "#010206", mid="#040c1a")
    bokeh(cv, t, seed=23, n=12, colors=("#5ec8ff", "#9b7bff"), a=0.13)
    cv.save()
    k = ease_out(lin(t, w("КВАДРАТОМ") - 0.2, w("КВАДРАТОМ") + 0.3))
    cam(cv, 0.6 + 0.4 * k, 540, 820)
    draw_box(cv, t, active=False)
    cv.restore()
    t4 = wc(46, 1)
    if t > t4 - 0.05:
        text(cv, "4", 540, 900, "osw", 300, WHITE, ease_out(lin(t, t4 - 0.05, t4 + 0.1)), "c", grad=("#ffffff", "#b8e8ff"),
             ca=4, glow_c=CYAN, glow_r=16, scale=pop(t, t4, 0.15))
        text(cv, "СЧЁТА", 540, 990, "osw", 44, CYAN, 1, "c", tracking=4, shadow=0.4)
    tips_badge(cv, t, 2, "ДЫШИ КВАДРАТОМ", CYAN, cap(45))


def s_box2(cv, t, lt):
    """U2: точка обходит квадрат: вдох — пауза — выдох — пауза."""
    bg_radial(cv, 540, 820, 1200, "#0a1e3a", "#010206", mid="#040c1a")
    cv.save()
    cam(cv, 1.0 + 0.02 * lt, 540, 820)
    pr = draw_box(cv, t)
    cv.restore()
    n = int((pr % 1.0) * 4) + 1 if pr < 4 else 4
    side = min(3, int(pr))
    c = [ORANGE, WHITE, CYAN, WHITE][side]
    text(cv, str(n), 540, 900, "osw", 260, WHITE, 1, "c", grad=("#ffffff", mix(c, "#ffffff", 0.4)), ca=3, glow_c=c,
         glow_r=14)
    tips_badge(cv, t, 2, "ДЫШИ КВАДРАТОМ", CYAN, -10)


def s_seal(cv, t, lt):
    """W: так дышит спецназ."""
    cv.save()
    cam(cv, 1.0 + 0.03 * lt, 540, 900)
    bg_radial(cv, 540, 800, 1200, "#0e2a12", "#010401", mid="#051208")
    c = "#030805"
    body = path_poly([(260, 1300), (300, 1000), (420, 920), (660, 920), (780, 1000), (820, 1300)], smooth=0.4)
    cv.drawPath(body, paint(c))
    cv.drawCircle(540, 760, 150, paint(c))
    helmet = path_poly([(380, 760), (400, 620), (540, 570), (680, 620), (700, 760), (660, 700), (420, 700)], smooth=0.6)
    cv.drawPath(helmet, paint("#0c1a0e"))
    cv.drawPath(helmet, paint("#3aff6a", 0.35, stroke=4))
    for sx in (-1, 1):
        cv.drawRoundRect(skia.Rect(540 + sx * 40 - 26, 640, 540 + sx * 40 + 26, 720), 12, 12, paint("#101810"))
        glow(cv, 540 + sx * 40, 720, 50, "#3aff6a", 0.8)
        cv.drawCircle(540 + sx * 40, 720, 16, paint("#7aff9a"))
    cv.drawLine(200, 1250, 900, 980, paint("#0a140c", 1, stroke=40))
    cv.restore()
    for y in range(0, H, 6):
        cv.drawLine(0, y, W, y, paint("#000000", 0.18, stroke=2))
    ts = w("СПЕЦНАЗ")
    chip(cv, "СПЕЦНАЗ ВМС США", 540, 400, c="#7aff9a", size=44, a=ease_out(lin(t, ts - 0.1, ts + 0.1)))
    title(cv, "СПЕЦНАЗ", t, ts, y=230, size=160, tint="#7aff9a", glow_c="#3aff6a", grad=("#ffffff", "#c8ffd0"))
    tips_badge(cv, t, 2, "ДЫШИ КВАДРАТОМ", CYAN, -10)


def s_tip3(cv, t, lt):
    """X: совет 3 — дыши носом и животом."""
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    bg_radial(cv, 540, 820, 1200, "#2a2208", "#030201", mid="#120e04")
    bokeh(cv, t, seed=27, n=12, colors=("#ffd27a", "#7cffb0"), a=0.13)
    br = 0.5 + 0.5 * math.sin((t - cap(50)) * 2.0 - 1.57)
    C.guy(cv, 540, 640, 0.95, t, pose="idle", mouth="flat", eyes_closed=(True, True), rim="#ffd890", rim_a=0.6)
    cv.restore()
    Z = 1.0 + 0.02 * lt
    bx, by = 540, 960 + (640 + 330 * 0.95 - 960) * Z
    rad = (90 + 50 * br) * Z
    glow(cv, bx, by, rad * 2.2, GOLD, 0.45)
    cv.drawOval(skia.Rect(bx - rad, by - rad * 0.8, bx + rad, by + rad * 0.8), paint(GOLD, 0.9, stroke=6))
    C.hand(cv, bx + 20, by + 10, 1.15, ang=-0.3, skin=C.GUY["skin"], shade=C.GUY["skin_sh"], fist=False)
    hx, hy = 540, 960 + (640 - 112 * 0.95 - 960) * Z
    for i in range(3):
        q = ((t * 0.9 + i / 3) % 1.0)
        if br > 0.5:
            cv.drawCircle(hx + 120 - 100 * q, hy - 30 + 10 * q, 8 * (1 - q) + 3, paint(CYAN, 0.8 * (1 - q)))
    chip(cv, "НОС", hx + 170, hy - 50, c=CYAN, size=34, a=ease_out(lin(t, wc(50, 2), wc(50, 2) + 0.2)))
    chip(cv, "ЖИВОТ", bx + 220, by, c=GOLD, size=40, a=ease_out(lin(t, w("ЖИВОТОМ"), w("ЖИВОТОМ") + 0.2)))
    tips_badge(cv, t, 3, "НОСОМ И ЖИВОТОМ", GOLD, cap(50))


def s_diaphragm(cv, t, lt):
    """Y: диафрагма делает три четверти работы."""
    bg_radial(cv, 540, 820, 1200, "#2a2208", "#030201", mid="#120e04")
    br = 0.5 + 0.5 * math.sin((t - cap(52)) * 2.4 - 1.57)
    body = path_poly([(300, 1260), (270, 820), (340, 620), (440, 560), (640, 560), (740, 620), (810, 820), (780, 1260)],
                     smooth=0.6)
    cv.drawPath(body, paint("#1e1a10", 0.9))
    cv.drawPath(body, paint("#ffe3a0", 0.5, stroke=5))
    lungs(cv, 540, 820, 0.95, fill=br, c=CYAN, a=0.9)
    dy = 70 * br
    dome = path_poly([(300, 1030 + dy * 0.4), (420, 950 + dy), (540, 930 + dy), (660, 950 + dy), (780, 1030 + dy * 0.4)],
                     close=False, smooth=1)
    cv.drawPath(dome, paint(GOLD, 0.5, stroke=30, blur=14, blend="screen"))
    cv.drawPath(dome, paint(GOLD, 1, stroke=12))
    arrow(cv, 860, 960, 860, 960 + 40 + 60 * br, GOLD, a=0.9, wd=8)
    chip(cv, "ДИАФРАГМА", 540, 1150, c=GOLD, size=40, a=ease_out(lin(t, w("ДИАФРАГМА"), w("ДИАФРАГМА") + 0.2)))
    tq = w("ЧЕТВЕРТИ")
    k = ease_out(lin(t, tq - 0.2, tq + 0.5))
    R = 120
    cx, cy = 540, 330
    cv.drawCircle(cx, cy, R, paint("#1a1608"))
    cv.drawArc(skia.Rect(cx - R, cy - R, cx + R, cy + R), -90, 270 * k, True, paint(GOLD))
    cv.drawCircle(cx, cy, R, paint("#ffe3a0", 0.8, stroke=4))
    text(cv, f"{75 * k:.0f}%", cx, cy + 26, "osw", 72, WHITE, k, "c", ca=2, shadow=0.8)
    rings(cv, cx, cy, t, tq + 0.5, c=GOLD, max_r=500, n=1)
    tips_badge(cv, t, 3, "НОСОМ И ЖИВОТОМ", GOLD, -10)


# ============================================================================ таймлайн
SHOTS = [
    (0.0, lambda cv, t, lt: s_hook(cv, t, lt), "none"),
    (cap(2), s_exhale, "flash"),
    (cap(4), s_calm, "flash"),
    (cap(5), s_reveal, "impact"),
    (cap(7), s_face, "flash"),
    (cap(10), s_fight, "whip"),
    (cap(13), s_control, "flash"),
    (cap(15), s_you, "white"),
    (cap(17), s_gas, "dissolve"),
    (cap(19), s_slow, "flash"),
    (cap(21), s_vagus, "whip"),
    (cap(23), s_pedal, "flash"),
    (cap(25), s_stress, "white"),
    (cap(27), s_alarm, "flash"),
    (cap(29), s_six, "flash"),
    (cap(33), s_stanford, "whip"),
    (cap(36), s_mood, "flash"),
    (cap(39), s_howto, "white"),
    (cap(41), s_tip1, "whip"),
    (cap(43), s_tip1b, "flash"),
    (cap(45), s_box, "whip"),
    (cap(47), s_box2, "flash"),
    (cap(49), s_seal, "flash"),
    (cap(50), s_tip3, "whip"),
    (cap(52), s_diaphragm, "dissolve"),
    (cap(54), lambda cv, t, lt: s_hook(cv, t, lt, end_mode=True), "whip"),
]

EXTRA_WHITE = []
INVERT = [cap(5), w("ОПАСНОСТЬ")]


def shot_at(t):
    idx = 0
    for i, (st, _, _) in enumerate(SHOTS):
        if t >= st:
            idx = i
    return idx


def overlays(cv, t):
    hook = t < cap(5) or t >= w("КОГДА") - 0.25
    if hook:
        if t < cap(5):
            a, k = 1.0 - lin(t, cap(5) - 0.08, cap(5)), 1.0
        else:
            a, k = 1.0, ease_out(lin(t, w("КОГДА") - 0.25, w("КОГДА")))
        text(cv, "ДЫХАНИЕ", 540, 170, "osw", 132, WHITE, a * k, "c", tracking=4, ca=4, glow_c=WATER,
             glow_r=14, grad=("#ffffff", "#c8ecff"), scale=1.15 - 0.15 * k, blur=(1 - k) * 8)
        w_ = G.text_w("ТОРМОЗ ДЛЯ СЕРДЦА", "osw", 44, 2) + 50
        r = skia.RRect.MakeRectXY(skia.Rect(540 - w_ / 2, 258, 540 + w_ / 2, 322), 12, 12)
        cv.drawRRect(r, paint("#070a14", 0.6 * a * k))
        cv.drawRRect(r, paint("#dfe8f5", 0.9 * a * k, stroke=2.4))
        text(cv, "ТОРМОЗ ДЛЯ СЕРДЦА", 540, 290, "osw", 44, "#eef4ff", a * k, "c", tracking=2, shadow=0)
    age = t - LOOP_EV if t >= LOOP_EV - 0.001 else t + (T_END - LOOP_EV)
    if 0 <= age < 0.5:
        ring(cv, *HEART, age, 0.0, dur=0.5, max_r=760, c=WHITE, width=5)
    text(cv, "Igor", 540, 1640, "cav", 64, WHITE, 0.15, "c", shadow=0)


def captions(cv, t):
    ci = None
    for i, c in enumerate(CAPS):
        if c["t0"] - 0.02 <= t < c["t1"] - 0.02:
            ci = i
    if ci is None:
        return
    ws = [x for x in WORDS if x["cap"] == ci]
    size = 62
    gap = 18
    widths = [G.text_w(x["text"], "mont", size) for x in ws]
    total = sum(widths) + gap * (len(ws) - 1)
    sc = min(1.0, 980 / total) if total else 1.0
    x = 540 - total * sc / 2
    y = 1300
    for wd, wi in zip(ws, widths):
        if t >= wd["t"] - 0.02:
            k = lin(t, wd["t"] - 0.02, wd["t"] + 0.05)
            a = 0.35 + 0.65 * k
            c = G.KEY.get(wd["color"], WHITE)
            text(cv, wd["text"], x, y, "mont", size * sc * (1.08 - 0.08 * ease_out(k)), c, a, "l", shadow=0.85,
                 outline=size * 0.06 * sc, ocol="#05060a")
        elif wd["t"] - t < 0.35:
            text(cv, wd["text"], x, y, "mont", size * sc, "#9aa3b8", 0.22, "l", shadow=0.0)
        x += (wi + gap) * sc


# ============================================================================ звук
SFX = [(0.0, "whoosh", 0.4)]
SFX += [(k * 60 / 124, "hit", 0.22, 0.45) for k in range(int(cap(4) * 124 / 60))]       # сердцебиение
SFX += [
    (w("ВЫДОХ"), "whoosh", 0.5),
    (w("ДЕМОНОМ"), "whoosh", 0.8),
    (w("ДЕМОНОМ") + 0.12, "hit", 0.6, 0.8),
    (w("ОПАСНОСТЬ"), "boom", 0.4),
    (w("ПОБЕДИЛ"), "ding", 0.5),
    (w("КОНТРОЛЕМ"), "ding", 0.4),
]
for _t, _f in ((w("ДЫХАНИЕ"), 1760), (w("ТАНДЖИРО"), 2093), (w("ТЕЛОМ"), 1568), (wc(15, 1), 1760),
               (w("УСКОРЯЕТСЯ"), 1318), (w("БЛУЖДАЮЩИЙ"), 1568), (w("ТОРМОЗ"), 1760), (w("ШЕСТИ"), 2093),
               (w("НАСТРОЕНИЕ"), 1568), (wc(40, 0), 1760), (w("КВАДРАТОМ"), 2093), (w("СПЕЦНАЗ"), 1318),
               (w("ЧЕТВЕРТИ"), 1760)):
    SFX += [(_t, "shimmer", 1.0, _f), (_t, "hit", 0.25, 0.5)]
SFX += [(wc(41, 1), "pop", 0.4), (wc(41, 2) + 0.2, "pop", 0.4)]
SFX += [(x, "tick", 2.5) for x in (wc(47, 0), wc(47, 1), wc(48, 0), wc(48, 1))]
TICKS = [(w("ЗАТИХЛО") - 0.2, w("ЗАТИХЛО") + 0.7), (w("ПЯТЬ"), w("ПЯТЬ") + 1.0), (w("ЧЕТВЕРТИ") - 0.2, w("ЧЕТВЕРТИ") + 0.5)]
