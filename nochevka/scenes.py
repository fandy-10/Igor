"""
Планы мультика. Каждый план — функция shot_<имя>(cr, f): f.t — время ролика, f.lt — время от начала
плана, f.dur — длительность плана, f.tl.at(id, доля) — момент внутри реплики, f.talk — громкость голоса.
"""
from __future__ import annotations

import math

import face as F
import props as P
from face import X
from gfx import *  # noqa: F401,F403


# --------------------------------------------------------------------------- #
# Общее
# --------------------------------------------------------------------------- #
def zoom(cr, k, cx=360, cy=640):
    cr.translate(cx, cy)
    cr.scale(k, k)
    cr.translate(-cx, -cy)


def prog(f, anchor, a=0.0, b=1.0):
    """Плавный прогресс 0..1 между долями a и b реплики anchor."""
    return ramp(f.t, f.tl.at(anchor, a), f.tl.at(anchor, b))


def after(f, anchor, frac=0.0, off=0.0):
    return f.t >= f.tl.at(anchor, frac) + off


def since(f, anchor, frac=0.0):
    return f.t - f.tl.at(anchor, frac)


def zzz(cr, x, y, t, s=1.0):
    for i in range(3):
        ph = ((t * 0.5) + i / 3) % 1
        a = math.sin(math.pi * ph)
        sz = (22 + 20 * ph) * s
        text(cr, "Z", x + ph * 50 * s + 8 * math.sin(ph * 7), y - ph * 120 * s, sz, alpha(hexc("#d6e6ff"), a),
             alpha(INK, a), sz * 0.18)


def excl(cr, x, y, k, s=1.0, c=RED):
    if k <= 0:
        return
    cr.save()
    cr.translate(x, y)
    cr.scale(k * s, k * s)
    cr.rotate(0.12 * math.sin(k * 6))
    wpoly(cr, [(-14, -70), (14, -70), (8, 10), (-8, 10)], seed=900, amp=0.6)
    paint(cr, c, INK, 5)
    wellipse(cr, 0, 34, 11, 11, seed=901, amp=0.5, n=12)
    paint(cr, c, INK, 5)
    cr.restore()


def rays(cr, cx, cy, t, c1, c2, n=16, speed=0.15):
    cr.save()
    setc(cr, c1)
    cr.paint()
    cr.translate(cx, cy)
    cr.rotate(t * speed)
    for i in range(n):
        a0 = TAU * i / n
        cr.move_to(0, 0)
        cr.arc(0, 0, 1600, a0, a0 + TAU / n / 2)
        cr.close_path()
    fill(cr, c2)
    cr.restore()


def soft_bg(cr, t, warm=0.0, lamp_x=620):
    """Размытый фон крупного плана: стена, окно и ночник без контуров."""
    setc(cr, mixc(WALL, hexc("#4a3a5e"), warm))
    cr.paint()
    for i in range(9):
        cr.rectangle(i * 90 + 30, 0, 26, H)
    fill(cr, alpha(WALL_D, 0.45))
    rrect(cr, 40, 120, 240, 300, 30)
    fill(cr, hexc("#1b2150", 0.55))
    glow(cr, 160, 220, 120, MOON, 0.18)
    glow(cr, lamp_x, 380, 380, LAMP, 0.22 + 0.2 * warm)


def bed_close(cr, f, who, ex, talk, y=560, s=1.8, warm=0.0, blanket_off=0.0):
    """Крупный план лежащего: подушка, голова, одеяло под подбородком."""
    soft_bg(cr, f.t, warm)
    P.pillow(cr, 360, y + 30, 660, 470, seed=70)
    F.head(cr, who, 360, y, s, ex, f.t, talk)
    P.blanket(cr, y + 108 * s + blanket_off, f.t, x0=-80, x1=800, y_bot=1400, seed=71)


def sit_close(cr, f, who, ex, talk, y=520, s=1.45, bg="soft", warm=0.0, blanket_y=1080):
    if bg == "soft":
        soft_bg(cr, f.t, warm)
    F.torso(cr, who, 360, y + 104 * s, s * 0.85, f.t, seed=80)
    F.head(cr, who, 360, y, s, ex, f.t, talk)
    if blanket_y < H:
        P.blanket(cr, blanket_y, f.t, x0=-80, x1=800, y_bot=1400, seed=81)


def bedroom(cr, f, push=1.0):
    P.room_bg(cr, f.t)
    P.nightstand(cr, f.t)
    P.headboard(cr)


# --------------------------------------------------------------------------- #
# Планы
# --------------------------------------------------------------------------- #
def shot_hook(cr, f):
    """Я просыпаюсь в ужасе — сразу действие в первой секунде."""
    k = ramp(f.lt, 0.2, 0.35)
    cr.save()
    zoom(cr, 1.0 + 0.06 * ease(f.lt / max(1, f.dur)), 360, 700)
    if k < 0.5:
        ex = X(eyes="closed", mouth="sleep", blush=0.3)
    else:
        ex = X(eyes="wide", brow=(1, 0.6), mouth="o", sweat=1.0, blush=0.6, look=(0, 0.6))
    bed_close(cr, f, "N", ex, f.talk["N"] * (1 if k > 0.5 else 0), y=745, s=1.45)
    cr.restore()
    excl(cr, 565, 660, back_out((f.lt - 0.3) / 0.25), 1.1)


def shot_wide_bed(cr, f):
    cr.save()
    zoom(cr, 1.0 + 0.08 * ease(f.lt / max(1, f.dur)), 360, 640)
    bedroom(cr, f)
    P.pillow(cr, 250, 640, 210, 110, seed=72)
    P.pillow(cr, 470, 640, 210, 110, seed=73)
    awake = after(f, "n02", 0.32)
    exn = X(eyes="open", look=(0, 0.7), brow=(0.4, 0.5), mouth="flat", sweat=0.6) if awake else \
        X(eyes="closed", mouth="sleep")
    F.head(cr, "N", 250, 610, 0.62, exn, f.t, 0.0)
    F.head(cr, "F", 470, 612, 0.62, X(eyes="closed", mouth="drool", blush=0.4), f.t, 0.0)
    P.blanket(cr, 680, f.t, seed=74)
    zzz(cr, 530, 520, f.t, 0.8)
    cr.restore()
    vignette(cr, 0.5)


def shot_warm_face(cr, f):
    """Подо мной — тепло: глаза вниз, румянец, пар из-под одеяла."""
    cr.save()
    zoom(cr, 1.0 + 0.1 * ease(f.lt / max(0.6, f.dur)), 360, 600)
    ex = X(eyes="open", look=(0, 1), brow=(0.6, 1), mouth="wavy", blush=1.0, sweat=1.0)
    bed_close(cr, f, "N", ex, f.talk["N"], y=540, s=1.8, warm=0.4)
    for i in range(4):     # тёплые волны из-под одеяла
        F.stink_lines(cr, 180 + i * 120, 1060, f.t + i * 0.3, 0.9, n=1, height=160, c=hexc("#ffb36b"), lw=7)
    cr.restore()


def shot_reveal(cr, f):
    """Откидываю одеяло — огромная куча."""
    edge = lerp(-60, 1400, ease_in(prog(f, "n03", 0.0, 0.45)))
    punch = ramp(f.t, f.tl.at("n03", 0.7), f.tl.at("n03", 0.78))
    cr.save()
    zoom(cr, 1.0 + 0.22 * punch + 0.04 * ease(f.lt / max(1, f.dur)), 360, 640)
    setc(cr, SHEET)
    cr.paint()
    for i in range(6):
        yy = 120 + i * 200
        cr.new_path()
        cr.move_to(40 + i * 20, yy)
        cr.curve_to(200, yy + 30, 420, yy - 20, 680, yy + 10)
        stroke(cr, alpha(SHEET_D, 0.8), 5)
    P.poo(cr, 360, 760, 1.6, f.t, stink=1.0, flies_n=3, seed=3)
    # одеяло уезжает вниз (к зрителю)
    if edge < 1380:
        P.blanket(cr, edge, f.t, x0=-60, x1=780, y_bot=edge + 1500, seed=75)
        for sx in (230, 490):
            F.hand(cr, sx, edge + 20, 1.5, math.pi, who="N", seed=sx)
    cr.restore()
    tint(cr, (0.8, 0.1, 0.05), 0.22 * punch)
    vignette(cr, 0.45 + 0.25 * punch)


def shot_friend_sleep(cr, f):
    ex = X(eyes="closed", mouth="drool", blush=0.45)
    cr.save()
    zoom(cr, 1.0 + 0.05 * ease(f.lt / max(1, f.dur)), 360, 560)
    bed_close(cr, f, "F", ex, 0.0, y=560, s=1.75)
    # пузырь из носа
    b = 0.5 + 0.5 * math.sin(f.t * 1.8)
    ell(cr, 360 + 30, 560 + 50, 14 + 26 * b, 14 + 26 * b)
    paint(cr, hexc("#d8f0ff", 0.55), hexc("#9fc8e8"), 3)
    ell(cr, 360 + 22 - 8 * b, 560 + 40 - 8 * b, 5 * b + 2, 4 * b + 2)
    fill(cr, hexc("#ffffff", 0.9))
    zzz(cr, 540, 360, f.t, 1.3)
    cr.restore()


def shot_phone(cr, f):
    """Если узнает — завтра узнает вся школа: чат класса взрывается."""
    soft_bg(cr, f.t)
    tint(cr, (0.05, 0.03, 0.12), 0.55)
    k = back_out(f.lt / 0.3)
    P.phone(cr, 360, 560, 1.12 * k, f.t, f.st + 0.15)
    vignette(cr, 0.6)


def shot_decide(cr, f):
    """Выход один: съесть. Решимость, драматичные лучи."""
    rays(cr, 360, 520, f.t, hexc("#2a1f4a"), hexc("#3b2a63"), 18, 0.25)
    punch = ramp(f.t, f.tl.at("n05", 0.72), f.tl.at("n05", 0.8))
    tint(cr, (0.75, 0.08, 0.06), 0.35 * punch)
    cr.save()
    zoom(cr, 1.0 + 0.05 * ease(f.lt / max(1, f.dur)) + 0.18 * punch, 360, 560)
    eyes = "tiny" if punch > 0.5 else "open"
    ex = X(eyes=eyes, brow=(-1, 0), mouth="frown", sweat=0.8, blush=0.2)
    sit_close(cr, f, "N", ex, f.talk["N"], y=520, s=1.5, bg=None, blanket_y=1120)
    cr.restore()
    vignette(cr, 0.6)


def shot_eat(cr, f):
    """Зажимаю нос и откусываю (+ пауза на чавканье)."""
    bite_t = f.tl.at("n06", "end") + 0.05
    up = ease(prog(f, "n06", 0.15, 1.0))
    bitten = f.t >= bite_t
    chewing = f.t >= bite_t + 0.15
    sick = 0.35 + 0.45 * ramp(f.t, bite_t, bite_t + 1.0)
    soft_bg(cr, f.t)
    cr.save()
    zoom(cr, 1.0 + 0.08 * ease(f.lt / max(1, f.dur)), 360, 560)
    hy, hs = 470, 1.4
    F.torso(cr, "N", 360, hy + 104 * hs, hs * 0.85, f.t, seed=82)
    if chewing:
        ex = X(eyes="squeeze", brow=(-0.6, 1), mouth="chew", cheeks=1.0, sick=sick, tears=0.8, sweat=1.0,
               smear=1.0, blush=0.0)
    elif up > 0.7:
        ex = X(eyes="squeeze", brow=(-0.4, 1), mouth="bite", sick=sick, sweat=1.0, blush=0.0)
    else:
        ex = X(eyes="open", look=(0.3, 1), brow=(0.3, 1), mouth="wavy", sick=sick, sweat=1.0)
    F.head(cr, "N", 360, hy, hs, ex, f.t, f.talk["N"])
    # левая рука зажимает нос
    nx, ny = 360 + 6 * hs, hy + 22 * hs
    F.arm(cr, 160, 980, nx - 60, ny + 50, who="N", s=1.3, bend=-40)
    F.hand(cr, nx - 20, ny + 6, 1.3, 0.6, who="N", sick=sick, pinch=True, seed=83)
    # правая рука с куском
    mx, my = 360, hy + 62 * hs
    cy = lerp(1150, my + 70, up) if not bitten else my + 120 + 30 * math.sin(f.t * 3)
    cx = lerp(560, mx + 40, up) if not bitten else mx + 150
    F.arm(cr, 640, 1300, cx + 40, cy + 40, who="N", s=1.3, bend=30)
    P.chunk(cr, cx, cy - 10, 1.3, f.t, bite=1.0 if bitten else 0.0, seed=5, rot=-0.3)
    F.hand(cr, cx + 30, cy + 30, 1.3, -0.4, who="N", sick=sick, seed=84)
    if bitten:
        P.crumbs(cr, mx + 20, my + 10, f.t, bite_t, n=8, seed=7)
    cr.restore()
    vignette(cr, 0.55)


def shot_chew(cr, f):
    """Жую. Глотаю. Только бы он не проснулся."""
    gulp = f.tl.at("n07", 0.33)
    look_side = after(f, "n07", 0.55)
    cheeks = 1.0 - ramp(f.t, gulp - 0.05, gulp + 0.2)
    soft_bg(cr, f.t)
    tint(cr, (0.3, 0.55, 0.1), 0.12)
    cr.save()
    zoom(cr, 1.0 + 0.06 * ease(f.lt / max(1, f.dur)), 360, 560)
    if f.t < gulp:
        ex = X(eyes="squeeze", brow=(-0.5, 1), mouth="chew", cheeks=cheeks, sick=0.85, tears=1.0, sweat=1.0,
               smear=1.0, blush=0.0)
    elif not look_side:
        ex = X(eyes="spiral", brow=(0.4, 1), mouth="wavy", sick=0.8, tears=0.6, sweat=1.0, smear=1.0, blush=0.0)
    else:
        ex = X(eyes="open", look=(1, 0), brow=(0.5, 1), mouth="wavy", sick=0.6, sweat=1.0, smear=1.0, blush=0.0)
    sit_close(cr, f, "N", ex, f.talk["N"], y=540, s=1.8, bg=None, blanket_y=1150)
    # глоток: комок едет по горлу
    p = (f.t - gulp) / 0.45
    if 0 <= p <= 1:
        ell(cr, 360, 540 + 120 * 1.8 + 10 + 60 * p, 22, 18)
        paint(cr, alpha(SKIN_N_D, 0.9), INK, 4)
        text(cr, "ГЛЫК!", 560, 760, 46, YELLOW, INK, 8, rot=-0.15)
    cr.restore()
    vignette(cr, 0.55)


def shot_friend_wake(cr, f):
    """Друг шевелит носом во сне: «Что за аппетитный запах?»."""
    half = after(f, "f01", 0.4)
    opened = after(f, "f01", 0.72)
    if opened:
        ex = X(eyes="open", look=(-0.8, 0.3), brow=(0.7, 0), mouth="smile", blush=0.6)
    elif half:
        ex = X(eyes="half", look=(-0.6, 0.2), brow=(0.4, 0), mouth="yum", blush=0.5)
    else:
        ex = X(eyes="closed", brow=(0.5, 0), mouth="drool", blush=0.5)
    cr.save()
    zoom(cr, 1.0 + 0.08 * ease(f.lt / max(1, f.dur)), 360, 560)
    bed_close(cr, f, "F", ex, f.talk["F"], y=560, s=1.75)
    # струйка запаха тянется от края кадра к носу
    for i in range(3):
        cr.new_path()
        for j in range(30):
            u = j / 29
            x = lerp(-20, 360 + 10, u)
            y = 560 + 40 + 60 * math.sin(u * 5 + f.t * 3 + i) * (1 - u) + (i - 1) * 18 * (1 - u)
            (cr.move_to if j == 0 else cr.line_to)(x, y)
        stroke(cr, alpha(STINK, 0.75), 7)
    cr.restore()


def two_shot(cr, f, exn, exf, talk_n, talk_f, eaten=0.15, chunk=True, push=0.0):
    cr.save()
    zoom(cr, 1.0 + push, 360, 700)
    bedroom(cr, f)
    P.pillow(cr, 250, 640, 210, 110, seed=72)
    P.pillow(cr, 470, 640, 210, 110, seed=73)
    s = 0.72
    F.torso(cr, "N", 210, 560 + 104 * s, s * 0.85, f.t, seed=85)
    F.torso(cr, "F", 510, 560 + 104 * s, s * 0.85, f.t, seed=86)
    F.head(cr, "N", 210, 560, s, exn, f.t, talk_n)
    F.head(cr, "F", 510, 560, s, exf, f.t, talk_f)
    # скомканное одеяло на коленях и простыня с кучей
    wpoly(cr, [(40, 860), (180, 800), (330, 850), (420, 805), (560, 845), (700, 800), (760, 980), (-40, 980)],
          seed=87, amp=1.4)
    paint(cr, BLANKET, INK, 6)
    P.sheet(cr, 950, 1300, seed=88)
    P.poo(cr, 360, 1150, 0.75, f.t, eaten=eaten, bite=1.0, stink=0.8, seed=4, flies_n=2)
    if chunk:
        P.chunk(cr, 300, 690, 0.7, f.t, bite=1.0, seed=6)
        F.hand(cr, 300, 720, 0.75, 0.0, who="N", seed=89)
    cr.restore()


def shot_two_saw(cr, f):
    saw = after(f, "n08", 0.72)
    exn = X(eyes="wide", look=(1, 0), brow=(0.8, 1), mouth="wavy", sweat=1.0, smear=1.0, blush=0.0)
    if saw:
        exf = X(eyes="wide", look=(-0.3, 1), brow=(1, 0.4), mouth="o", blush=0.2)
    else:
        exf = X(eyes="open", look=(-0.2, 0.5), brow=(0.3, 0), mouth="smile", blush=0.5)
    two_shot(cr, f, exn, exf, f.talk["N"] * 0, f.talk["F"], eaten=0.15,
             push=0.06 * ease(f.lt / max(1, f.dur)) + 0.1 * ramp(f.t, f.tl.at("n08", 0.72), f.tl.at("n08", 0.8)))
    if saw:
        excl(cr, 560, 420, back_out(since(f, "n08", 0.72) / 0.25), 0.9)
    vignette(cr, 0.5)


def shot_gag(cr, f):
    """Друга тошнит: «Буэ-э… Это что, говно?!» (и первая половина n09)."""
    speaking = f.t <= f.tl.at("f02", "end")
    shock = after(f, "f02", 0.55) and speaking
    gag_k = 0.5 + 0.5 * math.sin(f.t * 9)
    soft_bg(cr, f.t)
    tint(cr, (0.35, 0.6, 0.1), 0.2)
    cr.save()
    zoom(cr, 1.0 + 0.05 * ease(f.lt / max(1, f.dur)), 360, 540)
    if shock:
        ex = X(eyes="wide", look=(0, 1), brow=(1, 0.6), mouth="scream", sick=1.0, sweat=1.0, blush=0.0)
    elif speaking:
        ex = X(eyes="squeeze", brow=(-0.4, 1), mouth="gag", sick=1.0, cheeks=0.3 + 0.5 * gag_k, sweat=1.0,
               blush=0.0)
    else:
        ex = X(eyes="squeeze", brow=(-0.6, 1), mouth="gag", sick=1.0, cheeks=0.6 + 0.4 * gag_k, sweat=1.0,
               tears=0.7, blush=0.0)
    sit_close(cr, f, "F", ex, f.talk["F"], y=500, s=1.5, bg=None, blanket_y=1150)
    # рука у рта
    F.arm(cr, 640, 1250, 520, 720, who="F", s=1.3, bend=-30)
    F.hand(cr, 500, 690, 1.35, -0.5, who="F", sick=1.0, seed=90)
    # спиральки тошноты
    for i in range(3):
        a = f.t * 2 + i * TAU / 3
        x, y = 360 + 230 * math.cos(a), 420 + 70 * math.sin(a)
        cr.new_path()
        for j in range(24):
            r = j * 0.9
            aa = j * 0.5 + f.t * 6
            (cr.move_to if j == 0 else cr.line_to)(x + r * math.cos(aa), y + r * math.sin(aa))
        stroke(cr, alpha(hexc("#7fbf3a"), 0.9), 4)
    cr.restore()
    vignette(cr, 0.55)


def shot_dip(cr, f):
    """Макро: палец макается в кучу."""
    hit_t = f.tl.at("n09", 0.82)
    p_in = ramp(f.t, f.st, hit_t)
    p_out = ramp(f.t, hit_t + 0.35, hit_t + 1.0)
    soft_bg(cr, f.t)
    cr.save()
    zoom(cr, 1.0 + 0.06 * ease(f.lt / max(1, f.dur)), 360, 640)
    P.sheet(cr, 760, 1400, x0=-40, x1=760, seed=91)
    P.poo(cr, 360, 860, 2.0, f.t, eaten=0.15, bite=1.0, stink=0.9, seed=4, flies_n=3)
    target = (300, 640)
    tip = (lerp(560, target[0], ease(p_in)), lerp(80, target[1], ease(p_in)) - 120 * ease(p_out))
    d = (target[0] - 760, target[1] + 100)
    L = math.hypot(*d)
    dx, dy = d[0] / L, d[1] / L
    hs = 1.5
    wrist = (tip[0] - dx * 70 * hs, tip[1] - dy * 70 * hs)
    F.arm(cr, 800, -120, wrist[0] + dx * 10, wrist[1] + dy * 10, who="F", s=1.4, bend=20)
    F.hand(cr, wrist[0], wrist[1], hs, math.atan2(dx, -dy), who="F", point=True, seed=92)
    if f.t >= hit_t:
        ell(cr, tip[0] - dx * 6, tip[1] - dy * 6, 14, 14)
        paint(cr, POO, INK, 3)
        P.crumbs(cr, target[0], target[1], f.t, hit_t, n=7, seed=11, s=1.0)
    cr.restore()
    vignette(cr, 0.5)


def shot_taste(cr, f):
    """Хм… Солёненькое. С дымком."""
    fin = 1 - ramp(f.t, f.tl.at("f03", 0.3), f.tl.at("f03", 0.45))
    sick = 0.9 * (1 - prog(f, "f03", 0.0, 0.8))
    late = after(f, "f03", 0.7)
    soft_bg(cr, f.t, warm=0.3 * prog(f, "f03", 0.3, 1.0))
    cr.save()
    zoom(cr, 1.0 + 0.07 * ease(f.lt / max(1, f.dur)), 360, 560)
    if late:
        ex = X(eyes="happy", brow=(0.5, 0), mouth="yum", blush=0.9, sick=sick, smear=0.5)
    elif fin > 0.5:
        ex = X(eyes="closed", brow=(0.5, 0.2), mouth="o", blush=0.3, sick=sick)
    else:
        ex = X(eyes="half", look=(0.5, -0.4), brow=(0.7, 0), mouth="smack", blush=0.5, sick=sick, smear=0.3)
    sit_close(cr, f, "F", ex, f.talk["F"] * (0 if fin > 0.5 else 1), y=520, s=1.6, bg=None, blanket_y=1150)
    my = 520 + 64 * 1.6
    hx, hy = 360 + 6, my + 70 * 1.4 + 18 + 420 * (1 - fin)
    F.arm(cr, 600, 1300, hx + 20, hy + 30, who="F", s=1.3, bend=-40)
    F.hand(cr, hx, hy, 1.4, 0.0, who="F", point=True, sick=sick, seed=93)
    if fin < 1:
        for i in range(3):     # «…» размышления
            k = clamp((f.lt - 0.2 - i * 0.25) / 0.2) * fin
            ell(cr, 520 + i * 34, 330 - i * 26, 10 + i * 3, 10 + i * 3)
            paint(cr, alpha(WHITE, k), alpha(INK, k), 3)
    cr.restore()
    vignette(cr, 0.5)


def shot_yum(cr, f):
    """«А это достаточно вкусно!» — звёзды, сердечки, счастье."""
    wow = after(f, "f04", 0.68)
    rays(cr, 360, 560, f.t, hexc("#ffb347"), hexc("#ffd36b"), 20, 0.4)
    cr.save()
    zoom(cr, 1.0 + 0.06 * ease(f.lt / max(1, f.dur)) + 0.06 * ramp(f.t, f.tl.at("f04", 0.68), f.tl.at("f04", 0.75)),
         360, 560)
    ex = X(eyes="heart" if wow else "sparkle", brow=(0.8, 0), mouth="yum" if not wow else "grin", blush=1.0,
           smear=0.5)
    sit_close(cr, f, "F", ex, f.talk["F"], y=540, s=1.7, bg=None, blanket_y=1150)
    cr.restore()
    for i in range(10):
        ph = (f.t * 0.35 + hrand(i)) % 1.0
        x = 60 + hrand(i, 2) * 600 + 20 * math.sin(f.t * 2 + i)
        y = 1200 - ph * 1100
        a = math.sin(math.pi * ph)
        if i % 2:
            heart_path(cr, x, y, 40 + 20 * hrand(i, 3))
            paint(cr, alpha(hexc("#ff3d6e"), a), alpha(INK, a), 3)
        else:
            star_path(cr, x, y, 22, 10, 5, rot=f.t + i)
            paint(cr, alpha(WHITE, a), alpha(INK, a), 3)


def shot_devour(cr, f):
    """Он ест всё: обеими руками, крошки летят, я в шоке."""
    t0, t1 = f.tl.at("g_eat", 0.0), f.tl.at("n10", 0.85)
    eaten = 0.15 + 0.85 * clamp((f.t - t0) / (t1 - t0))
    cyc = (f.t * 2.6) % 1.0
    soft_bg(cr, f.t, warm=0.2)
    cr.save()
    zoom(cr, 1.0 + 0.05 * ease(f.lt / max(1, f.dur)), 360, 700)
    hy, hs = 600, 1.1
    F.torso(cr, "F", 360, hy + 104 * hs, hs * 0.85, f.t, seed=94)
    mouth = "bite" if cyc < 0.35 else "chew"
    ex = X(eyes="happy" if cyc > 0.5 else "sparkle", brow=(0.6, 0), mouth=mouth, cheeks=0.6, blush=1.0,
           smear=1.0)
    F.head(cr, "F", 360, hy, hs, ex, f.t, 0.0)
    P.sheet(cr, 980, 1400, x0=-40, x1=760, seed=95)
    P.poo(cr, 360, 1170, 1.15, f.t, eaten=eaten, bite=1.0, stink=0.9, seed=4, flies_n=2)
    my = hy + 64 * hs
    for side in (-1, 1):
        c = (cyc + (0.5 if side > 0 else 0)) % 1.0
        u = math.sin(math.pi * c)
        hx = 360 + side * lerp(130, 70, u)
        hy2 = lerp(1080, my + 40, u)
        F.arm(cr, 360 + side * 150, hy + 104 * hs + 60, hx, hy2 + 20, who="F", s=1.2, bend=side * 30)
        if u > 0.3 and eaten < 0.98:
            P.chunk(cr, hx, hy2 - 20, 0.6, f.t, seed=12 + side)
        F.hand(cr, hx, hy2, 1.2, side * 0.3, who="F", seed=96 + side)
    for k in range(6):
        P.crumbs(cr, 360, my, f.t, t0 + k * 0.45, n=6, seed=20 + k, s=0.9)
    # НЯМ!
    for k in range(5):
        st = t0 + 0.2 + k * 0.7
        p = f.t - st
        if 0 <= p < 0.6:
            kk = back_out(p / 0.2) * (1 - clamp((p - 0.4) / 0.2))
            x = 150 if k % 2 == 0 else 570
            cr.save()
            cr.translate(x, 330 + (k % 3) * 60)
            cr.scale(kk, kk)
            text(cr, "НЯМ!", 0, 0, 64, YELLOW, INK, 11, rot=-0.2 if k % 2 == 0 else 0.2)
            cr.restore()
    # я выглядываю сбоку в ужасе
    F.head(cr, "N", 40, 520, 0.7, X(eyes="wide", look=(1, 0.5), brow=(1, 1), mouth="o", sweat=1.0, smear=1.0,
                                    blush=0.0), f.t, f.talk["N"])
    cr.restore()
    vignette(cr, 0.5)


def shot_creepy(cr, f):
    """«А ещё есть? Дай ещё!» — жуткий крупный план."""
    yell = after(f, "f05", 0.6)
    setc(cr, hexc("#3a0d14"))
    cr.paint()
    glow(cr, 360, 560, 520, hexc("#c2242a"), 0.55)
    cr.save()
    zoom(cr, 1.0 + 0.15 * ease(f.lt / max(1, f.dur)) + 0.1 * ramp(f.t, f.tl.at("f05", 0.6), f.tl.at("f05", 0.66)),
         360, 560)
    ex = X(eyes="wide" if yell else "tiny", look=(0, 0), brow=(1, -0.6), mouth="creepy", smear=1.0, blush=0.0,
           tilt=0.08 * math.sin(f.t * 1.5))
    sit_close(cr, f, "F", ex, f.talk["F"], y=540, s=1.9, bg=None, blanket_y=H + 10)
    # ложка в руке
    F.arm(cr, 700, 1300, 560, 900, who="F", s=1.4, bend=-30)
    cr.save()
    cr.translate(560, 860)
    cr.rotate(0.25)
    wrect(cr, -9, -170, 18, 170, seed=97, amp=0.5, r=8)
    paint(cr, hexc("#cfd6e0"), INK, 5)
    wellipse(cr, 0, -200, 34, 46, seed=98, amp=0.6, n=18)
    paint(cr, hexc("#dfe5ee"), INK, 5)
    cr.restore()
    F.hand(cr, 560, 880, 1.4, 0.25, who="F", seed=99)
    cr.restore()
    vignette(cr, 0.75, (0.1, 0.0, 0.0))


def runner(cr, who, x, ground, s, t, ex, talk, reach=False, spoon=False, seed=0):
    """Бегущий персонаж (вид сбоку, голова анфас), бежит вправо."""
    ph = t * 9.5 + seed
    bob = abs(math.sin(ph)) * 16 * s
    hip = (x, ground - 170 * s - bob)
    sh = (x + 34 * s, ground - 350 * s - bob)
    pj, pjd = (PJ_N, PJ_N_D) if who == "N" else (PJ_F, PJ_F_D)
    lw = 5.0

    def leg(sign, col):
        a = math.sin(ph + (0 if sign > 0 else math.pi))
        knee = (hip[0] + 60 * a * s + 20 * s, hip[1] + 80 * s - 20 * max(0, a) * s)
        foot = (hip[0] + 110 * a * s, ground - 18 * s - 40 * max(0, -a) * s - bob * 0.3)
        cr.new_path()
        cr.move_to(*hip)
        cr.line_to(*knee)
        cr.line_to(*foot)
        stroke(cr, INK, 40 * s + lw * 2)
        cr.new_path()
        cr.move_to(*hip)
        cr.line_to(*knee)
        cr.line_to(*foot)
        stroke(cr, col, 40 * s)
        wellipse(cr, foot[0] + 18 * s, foot[1] + 6 * s, 34 * s, 16 * s, seed=seed + sign, amp=0.6, n=12)
        paint(cr, hexc("#5a87d8") if who == "N" else hexc("#e05d6f"), INK, lw)

    def arm_(sign, col):
        if reach:
            a = 0.15 * math.sin(ph * 2 + sign)
            el = (sh[0] + 80 * s, sh[1] + 20 * s + 20 * a * s)
            hd = (sh[0] + 170 * s, sh[1] + 10 * s + 30 * a * s + sign * 18 * s)
        else:
            a = math.sin(ph + (math.pi if sign > 0 else 0))
            el = (sh[0] + 50 * a * s, sh[1] + 80 * s)
            hd = (sh[0] + 90 * a * s + 30 * s, sh[1] + 120 * s - 40 * max(0, a) * s)
        cr.new_path()
        cr.move_to(*sh)
        cr.line_to(*el)
        cr.line_to(*hd)
        stroke(cr, INK, 30 * s + lw * 2)
        cr.new_path()
        cr.move_to(*sh)
        cr.line_to(*el)
        cr.line_to(*hd)
        stroke(cr, col, 30 * s)
        if spoon and sign > 0:
            cr.save()
            cr.translate(*hd)
            cr.rotate(-0.6)
            wrect(cr, -6, -110 * s, 12, 110 * s, seed=seed + 5, amp=0.5, r=5)
            paint(cr, hexc("#cfd6e0"), INK, 4)
            wellipse(cr, 0, -130 * s, 22 * s, 30 * s, seed=seed + 6, amp=0.5, n=14)
            paint(cr, hexc("#dfe5ee"), INK, 4)
            cr.restore()
        F.hand(cr, hd[0], hd[1], 0.9 * s / 0.75, 1.6 if reach else 0.0, who=who, seed=seed + 7 + sign)

    leg(-1, pjd)
    arm_(-1, pjd)
    wpoly(cr, [(hip[0] - 50 * s, hip[1] + 20 * s), (hip[0] - 40 * s, sh[1] - 10 * s), (sh[0] + 50 * s, sh[1] - 20 * s),
               (hip[0] + 60 * s, hip[1] + 20 * s)], seed=seed + 2, amp=1.0)
    paint(cr, pj, INK, lw)
    leg(1, pj)
    F.head(cr, who, sh[0] + 20 * s, sh[1] - 120 * s, 0.95 * s, ex, t, talk, seed=seed)
    arm_(1, pj)


def chase(cr, f, gain, zoomk, red=0.0):
    scroll = f.t * 950
    cr.save()
    zoom(cr, zoomk, lerp(360, 300, gain), 760)
    P.hallway(cr, scroll, f.t, red)
    for i in range(10):    # линии скорости
        y = 200 + hrand(i, 4) * 900
        x = (W - (f.t * 1800 + hrand(i) * 900) % (W + 400)) + 200
        cr.new_path()
        cr.move_to(x, y)
        cr.line_to(x + 160, y)
        stroke(cr, hexc("#ffffff", 0.35), 4)
    exn = X(eyes="wide", look=(-1, 0), brow=(1, 1), mouth="scream", sweat=1.0, tears=0.8, smear=1.0, blush=0.0)
    exf = X(eyes="sparkle", look=(1, 0), brow=(0.9, -0.3), mouth="creepy", smear=1.0, blush=0.8)
    runner(cr, "F", lerp(170, 290, gain), 1010, 0.75, f.t, exf, f.talk["F"], reach=True, spoon=True, seed=1.7)
    runner(cr, "N", 500, 1010, 0.75, f.t, exn, max(f.talk["N"], 0.3), seed=0.0)
    cr.restore()
    vignette(cr, 0.55)


def shot_chase(cr, f):
    chase(cr, f, ease(f.lt / max(1, f.dur)) * 0.4, 1.0)


def shot_chase2(cr, f):
    chase(cr, f, 0.4 + 0.5 * ease(f.lt / max(1, f.dur)), 1.0 + 0.15 * ease(f.lt / 0.6),
          red=0.12 + 0.08 * math.sin(f.t * 8))


def shot_choice(cr, f):
    """Финал: «ЧТО МНЕ ДЕЛАТЬ?» — два плохих варианта и голосование."""
    import story
    P.room_bg(cr, f.t)
    tint(cr, (0.04, 0.02, 0.1), 0.7)
    k0 = back_out(f.lt / 0.35)
    cr.save()
    cr.translate(360, 250)
    cr.scale(k0, k0)
    text(cr, "ЧТО МНЕ ДЕЛАТЬ?", 0, 0, 66, YELLOW, INK, 12)
    cr.restore()
    cols = ((hexc("#3d8bff"), 40), (hexc("#ff8a1f"), 370))
    for i, ((c, x), (l1, l2, price)) in enumerate(zip(cols, story.CHOICES)):
        k = back_out((f.lt - 0.25 - 0.2 * i) / 0.35)
        if k <= 0:
            continue
        cr.save()
        cr.translate(x + 155, 590)
        cr.scale(k, k)
        cr.translate(-155, -230)
        wrect(cr, 0, 0, 310, 460, seed=300 + i, amp=1.2, r=24)
        paint(cr, hexc("#1b1526"), c, 7)
        rrect(cr, 18, 18, 274, 240, 18)
        fill(cr, alpha(c, 0.35))
        if i == 0:     # тарелка с кучей и вилкой
            wellipse(cr, 155, 200, 120, 40, seed=310, amp=1.0)
            paint(cr, hexc("#f4f4f4"), INK, 5)
            P.poo(cr, 155, 196, 0.62, f.t, stink=0.8, seed=8, flies_n=1)
            wrect(cr, 262, 90, 10, 120, seed=311, amp=0.5, r=4)
            paint(cr, hexc("#cfd6e0"), INK, 4)
            for j in range(3):
                wrect(cr, 255 + j * 8, 66, 6, 30, seed=312 + j, amp=0.4, r=3)
                paint(cr, hexc("#cfd6e0"), INK, 3)
        else:          # телефон: звонок маме
            wrect(cr, 95, 40, 120, 210, seed=320, amp=1.0, r=18)
            paint(cr, hexc("#1d1b26"), INK, 5)
            rrect(cr, 105, 56, 100, 176, 10)
            fill(cr, hexc("#eef1f8"))
            text(cr, "МАМА", 155, 110, 26, INK, None)
            text(cr, "вызов...", 155, 140, 15, hexc("#555a6a"), None, bold=False)
            ring = 1 + 0.12 * math.sin(f.t * 14)
            ell(cr, 155, 195, 22 * ring, 22 * ring)
            paint(cr, hexc("#34c759"), INK, 3)
            for j in range(2):
                cr.new_path()
                cr.arc(155, 150, 85 + j * 18 + 4 * math.sin(f.t * 10), -0.9, -0.3)
                stroke(cr, alpha(c, 0.9), 5)
        ell(cr, 40, 40, 30, 30)
        paint(cr, c, INK, 5)
        text(cr, str(i + 1), 40, 40, 34, WHITE, INK, 5)
        text(cr, l1, 155, 300, 34, WHITE, INK, 6)
        text(cr, l2, 155, 345, 34, WHITE, INK, 6)
        text(cr, price, 155, 405, 20, RED, INK, 4)
        cr.restore()
    k = back_out((f.lt - 0.8) / 0.35)
    if k > 0:
        pul = 1 + 0.04 * math.sin(f.t * 7)
        cr.save()
        cr.translate(360, 1075)
        cr.scale(k * pul, k * pul)
        rrect(cr, -280, -46, 560, 92, 46)
        paint(cr, RED, INK, 6)
        text(cr, "ГОЛОСУЙ В КОММЕНТАРИЯХ", 0, 0, 32, WHITE, INK, 6)
        cr.restore()
    vignette(cr, 0.5)


def draw(cr, f):
    fn = globals().get(f"shot_{f.shot}")
    if fn is None:
        raise KeyError(f"Нет плана: {f.shot}")
    fn(cr, f)
