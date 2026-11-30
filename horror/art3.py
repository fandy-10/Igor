"""
Детальная графика серии «Подо льдом»: герои в полный рост (стоя, ползком, лёжа, сверху),
лица с особыми приметами, проработанный Донный и «живая» зимняя природа.
Стиль тот же: плоская заливка, толстый неровный контур, крупные головы, глаза-точки.
"""
from __future__ import annotations

import math
import random

import cairo

import art
from art import shape, line, ell, rect, rrect, hexc, OUT, plain_rect, radial_glow

# --------------------------------------------------------------------------- #
# Палитра
# --------------------------------------------------------------------------- #
SKIN_F = hexc("f3b995")
SKIN_F_SH = hexc("e29b78")
HAT = hexc("2f6fb5")
HAT_D = hexc("24578f")
SCARF = hexc("f2c230")
SCARF_D = hexc("d9a21f")
JACKET = hexc("3f8a52")
JACKET_D = hexc("2f6b3e")
PANTS = hexc("4f5d7a")
MITT_F = hexc("d8473a")
VALENKI = hexc("6f5844")
GALOSH = hexc("26262b")

SKIN_D = hexc("e2a58a")
SKIN_D_SH = hexc("c98a70")
BEARD = hexc("eef0f4")
BEARD_SH = hexc("c9d0de")
TULUP = hexc("8a5a34")
TULUP_D = hexc("6b4426")
FUR = hexc("f1ebde")
USH = hexc("5b3b26")
USH_FUR = hexc("8a6a4c")
SASH = hexc("b8322a")
PANTS_D = hexc("33323a")
VAL_D = hexc("8d8a86")
MITT_D = hexc("3d3d48")

DON = hexc("aebccb")
DON_D = hexc("7e91a6")
DON_DD = hexc("5c6f86")
VEIN = (0.38, 0.33, 0.55, 0.55)
GUM = hexc("4a1f33")


def breath(ctx, t, x, y, s=1.0, d=1, phase=0.0, a=0.45):
    """Пар изо рта: клубы, которые растут и тают."""
    for i in range(3):
        k = ((t + phase) * 0.55 + i / 3) % 1.0
        ctx.set_source_rgba(1, 1, 1, a * (1 - k) * min(1, k * 5))
        ctx.arc(x + d * 70 * k * s, y - 50 * k * s, (10 + 26 * k) * s, 0, 2 * math.pi)
        ctx.fill()


def mitten(ctx, x, y, s=1.0, ang=0.0, color=MITT_F, pattern=True, seed=0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(s, s)
    shape(ctx, [(-26, 10), (-28, -26), (-10, -40), (18, -36), (28, -10), (24, 18), (-20, 22)], color, seed=2000 + seed)
    shape(ctx, ell(-28, -4, 12, 16), color, seed=2001 + seed, lw=4)                     # большой палец
    shape(ctx, rrect(-26, 12, 50, 14, 5), (0.95, 0.95, 0.95), seed=2002 + seed, lw=3.5)  # манжета
    if pattern:
        for px in (-12, 2, 16):
            ctx.set_source_rgba(1, 1, 1, 0.85)
            ctx.arc(px, -14, 3.2, 0, 2 * math.pi)
            ctx.fill()
    ctx.restore()


def valenok(ctx, x, y, s=1.0, color=VALENKI, galosh=True, side=1, seed=0):
    """Валенок: (x, y) — верх голенища."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s * side, s)
    shape(ctx, [(-30, 0), (30, 0), (32, 96), (70, 104), (74, 132), (-34, 132)], color, seed=2010 + seed)
    line(ctx, [(-26, 18), (26, 18)], (0, 0, 0, 0.25), 3, seed=2011 + seed)
    if galosh:
        shape(ctx, [(-36, 108), (72, 108), (78, 134), (-36, 138)], GALOSH, seed=2012 + seed, lw=4)
    ctx.restore()


# --------------------------------------------------------------------------- #
# Федя
# --------------------------------------------------------------------------- #
def fedya_head(ctx, st):
    """Пухлое лицо, очки с изолентой и трещиной, вязаная шапка с узором, обмороженный нос, два передних зуба."""
    t = st.get("t", 0.0)
    breathe = 1 + 0.012 * math.sin(t * 2.4)
    ctx.save()
    ctx.scale(1, breathe)
    # шарф сзади
    shape(ctx, ell(0, 92, 118, 36), SCARF_D, seed=2100)
    # лицо со щеками
    shape(ctx, ell(0, 8, 114, 106, n=56), SKIN_F, seed=2101)
    for side in (-1, 1):                                                           # пухлые щёки
        a0, a1 = (0.3, 1.25) if side > 0 else (math.pi - 1.25, math.pi - 0.3)
        shape(ctx, ell(side * 70, 46, 36, 30, a0=a0, a1=a1, n=12), None, SKIN_F_SH, 3, closed=False, seed=2099 + side)
    line(ctx, [(-40, 104), (0, 112), (40, 104)], SKIN_F_SH, 3, seed=2102)               # второй подбородок
    # веснушки
    ctx.set_source_rgba(*hexc("c47a52"), 0.8)
    for x, y in ((-74, 38), (-62, 50), (-84, 52), (74, 38), (62, 50), (84, 52), (-14, 40), (12, 42)):
        ctx.arc(x, y, 3, 0, 2 * math.pi)
        ctx.fill()
    art.blush(ctx, 72, 44, color=(0.95, 0.42, 0.45), a=0.55)                         # мороз на щеках
    # глаза за очками
    art.eyes(ctx, st, dx=42, y=6, r=24, seed=2103)
    for side in (-1, 1):
        ctx.set_source_rgba(1, 1, 1, 0.8)
        ctx.arc(side * 42 - 8, -2, 5, 0, 2 * math.pi)
        ctx.fill()
    frost = st.get("frost", 0.0)
    for side in (-1, 1):
        shape(ctx, ell(side * 42, 6, 37, 35), (0.85, 0.93, 1.0, 0.12 + 0.4 * frost), hexc("2a2a30"), 6, seed=2104 + side)
        ctx.set_source_rgba(1, 1, 1, 0.5)                                                # блик на стекле
        ctx.set_line_width(4)
        ctx.arc(side * 42, 6, 26, math.radians(200), math.radians(250))
        ctx.stroke()
    # трещина на левом стекле
    line(ctx, [(-60, -14), (-46, 4), (-52, 18), (-38, 30)], (1, 1, 1, 0.9), 2.2, seed=2106, amp=0.3)
    # перемычка, обмотанная изолентой
    shape(ctx, rrect(-12, -2, 24, 16, 4), (0.96, 0.96, 0.92), seed=2107, lw=3.5)
    line(ctx, [(-6, 0), (-6, 12)], (0.7, 0.7, 0.7), 2, seed=2108)
    line(ctx, [(4, 0), (4, 12)], (0.7, 0.7, 0.7), 2, seed=2109)
    art.brows(ctx, st.get("brows", "neutral"), dx=42, y=-36, w=22, color=hexc("6a4a2e"), lw=7)
    # нос с красным обмороженным кончиком и сосулькой-соплёй
    line(ctx, [(0, 24), (14, 46), (-4, 52)], OUT, 4.5, seed=2110)
    ctx.set_source_rgba(0.9, 0.3, 0.3, 0.55)
    ctx.arc(6, 46, 10, 0, 2 * math.pi)
    ctx.fill()
    if st.get("drip", True):
        k = (t * 0.3) % 1.0
        shape(ctx, [(0, 54), (6, 54), (3, 60 + 10 * k)], (0.8, 0.92, 1, 0.9), (0.4, 0.5, 0.7), 2, seed=2111, amp=0.1)
    # рот
    m = st.get("mouth", 0.0)
    kind = st.get("mouth_kind", "line")
    if m > 0.12 or kind == "O":
        h = 12 + 26 * max(m, 0.45 if kind == "O" else 0)
        shape(ctx, ell(0, 80 + h * 0.3, 16 + 6 * m, h), hexc("5a1e22"), seed=2112, lw=4)
        shape(ctx, rrect(-11, 80 + h * 0.3 - h + 2, 10, 12, 2), (1, 1, 1), seed=2113, lw=2.5)     # два зуба
        shape(ctx, rrect(1, 80 + h * 0.3 - h + 2, 10, 12, 2), (1, 1, 1), seed=2114, lw=2.5)
    elif kind == "frown":
        line(ctx, [(-20, 84), (0, 76), (20, 84)], OUT, 4.5, seed=2115)
    else:
        line(ctx, [(-16, 80), (0, 82), (16, 80)], OUT, 4.5, seed=2116)
    if st.get("tears"):
        for side in (-1, 1):
            k = (t * 0.8 + (0.5 if side > 0 else 0)) % 1.0
            shape(ctx, ell(side * 56, 40 + 60 * k, 6, 9), (0.7, 0.88, 1, 0.9 * (1 - k)), lw=2.5, seed=2117 + side, amp=0.2)
    if st.get("sweat"):
        art.sweat(ctx, 104, -20 + 6 * math.sin(t * 3))
    # шапка: отворот с резинкой, узор-снежинки, пушистый помпон
    sway = 4 * math.sin(t * 1.7)
    for i in range(10):
        a = i / 10 * 2 * math.pi
        shape(ctx, ell(sway + 14 * math.cos(a), -158 + 14 * math.sin(a), 18, 18), (0.97, 0.97, 0.99), None, seed=2120 + i)
    shape(ctx, ell(sway, -158, 30, 28), (0.97, 0.97, 0.99), seed=2130, amp=2.2)
    shape(ctx, [(-110, -40), (-102, -104), (-62, -142), (0, -152), (62, -142), (102, -104), (110, -40)], HAT, seed=2131)
    for x in (-60, 0, 60):          # снежинки
        for a in range(3):
            ang = a * math.pi / 3
            line(ctx, [(x - 12 * math.cos(ang), -100 - 12 * math.sin(ang)), (x + 12 * math.cos(ang), -100 + 12 * math.sin(ang))],
                 (0.95, 0.95, 1), 3, seed=2132 + a, amp=0.2)
    for row in range(3):          # вязка «косичкой»
        for x in range(-90, 100, 20):
            y = -136 + row * 22
            if abs(x) > 96 - row * 8:
                continue
            line(ctx, [(x - 6, y), (x, y + 8), (x + 6, y)], hexc("27609f"), 2.2, seed=2160 + row * 20 + x, amp=0.2)
    shape(ctx, [(-70, -138), (-40, -150), (0, -154), (40, -150), (70, -138), (40, -132), (-40, -132)],
          (0.95, 0.97, 1.0), None, seed=2170)                                       # снег на макушке
    shape(ctx, rrect(-118, -64, 236, 42, 16), HAT_D, seed=2140)
    for x in range(-100, 110, 16):
        line(ctx, [(x, -60), (x, -26)], hexc("1c4677"), 3, seed=2141 + x, amp=0.3)
    # шарф спереди: полоски и бахрома
    shape(ctx, [(-100, 76), (100, 76), (108, 114), (0, 130), (-108, 114)], SCARF, seed=2150)
    for x in (-60, 0, 60):
        line(ctx, [(x - 6, 80), (x + 6, 124)], SCARF_D, 6, seed=2151 + x)
    if st.get("scarf_tail", True):
        fl = 14 * math.sin(t * 3.1) + 8 * math.sin(t * 5.3)          # треплет ветром
        shape(ctx, [(40, 104), (76, 104), (84 + fl * 0.5, 140), (92 + fl, 180), (56 + fl, 184), (48 + fl * 0.4, 140)],
              SCARF, seed=2155)
        for i in range(5):
            line(ctx, [(58 + fl + i * 7, 182), (60 + fl * 1.2 + i * 7, 198)], SCARF_D, 3, seed=2156 + i)
    ctx.restore()
    if st.get("breath", True):
        breath(ctx, t, 14, 70, 1.0, 1, 0.0)


def fedya_body(ctx, st):
    """Пуховик со стёжкой и молнией, руки, штаны, валенки. Голова — (0, 0)."""
    t = st.get("t", 0.0)
    pose = st.get("pose", "stand")
    # ноги
    if pose != "sit":
        for side in (-1, 1):
            shape(ctx, [(side * 14, 300), (side * 76, 300), (side * 70, 430), (side * 18, 430)], PANTS, seed=2200 + side)
            line(ctx, [(side * 44, 320), (side * 44, 420)], (0, 0, 0, 0.18), 3, seed=2202 + side)
            valenok(ctx, side * 46, 420, 0.75, side=side, seed=side + 3)
    # руки (за туловищем)
    arms = st.get("arms", "down")
    for side in (-1, 1):
        if arms == "up":
            pts = [(side * 110, 140), (side * 190, 40), (side * 214, 58), (side * 140, 170)]
            mx, my, ma = side * 206, 36, side * -0.6
        elif arms == "fwd":
            pts = [(side * 110, 140), (side * 150, 250), (side * 122, 262), (side * 94, 180)]
            mx, my, ma = side * 136, 270, 0
        else:
            sw = 0.06 * math.sin(t * 2 + side)
            pts = [(side * 112, 140), (side * (150 + 20 * sw), 290), (side * (122 + 20 * sw), 300), (side * 92, 180)]
            mx, my, ma = side * (136 + 20 * sw), 306, 0
        shape(ctx, pts, JACKET, seed=2210 + side)
        for k in (0.35, 0.65):
            a, b = pts[0], pts[1]
            line(ctx, [(a[0] + (b[0] - a[0]) * k - 18 * side, a[1] + (b[1] - a[1]) * k),
                       (a[0] + (b[0] - a[0]) * k + 14 * side, a[1] + (b[1] - a[1]) * k + 4)], JACKET_D, 3, seed=2212 + side)
        mitten(ctx, mx, my, 0.85, ma, seed=10 + side)
        # варежки на резинке через рукава
        if arms == "down":
            line(ctx, [(side * 130, 300), (side * 96, 330), (side * 60, 320)], (0.95, 0.95, 0.95), 2.2, seed=2214 + side, amp=0.2)
    # туловище-пуховик
    shape(ctx, [(-128, 312), (-120, 130), (-70, 96), (70, 96), (120, 130), (128, 312)], JACKET, seed=2220)
    for side in (-1, 1):
        shape(ctx, [(side * 120, 132), (side * 96, 112), (side * 74, 104), (side * 92, 126)], (0.95, 0.97, 1.0), None,
              seed=2230 + side)                                                                # снег на плечах
    for y in (150, 200, 250, 296):
        line(ctx, [(-124, y), (0, y + 8), (124, y)], JACKET_D, 3.5, seed=2221 + y)
    line(ctx, [(0, 120), (0, 312)], hexc("e8e8e8"), 4, seed=2225)                    # молния
    shape(ctx, rrect(-6, 140, 12, 22, 4), hexc("c9c9c9"), seed=2226, lw=3)
    shape(ctx, rrect(-104, 236, 50, 40, 8), JACKET_D, seed=2227, lw=3.5)              # карманы
    shape(ctx, rrect(54, 236, 50, 40, 8), JACKET_D, seed=2228, lw=3.5)
    shape(ctx, rect(-128, 268, 256, 10), (0.85, 0.9, 0.95, 0.9), None, seed=2229)      # светоотражающая полоска


def fedya_stand(ctx, st):
    fedya_body(ctx, st)
    fedya_head(ctx, st)


# --------------------------------------------------------------------------- #
# Прадед
# --------------------------------------------------------------------------- #
def ded_head(ctx, st):
    """Морщины, бельмо на левом глазу, шрам через бровь, нос-картошка с прожилками,
    золотой зуб, сосульки в бороде, ушанка с мехом."""
    t = st.get("t", 0.0)
    breathe = 1 + 0.01 * math.sin(t * 2.0 + 1)
    ctx.save()
    ctx.scale(1, breathe)
    beard_len = st.get("beard", 1.0)
    sway = 6 * math.sin(t * 1.3)
    # борода сзади (длинная, слоями)
    shape(ctx, [(-96, 0), (-90, 100), (-56, 150 * beard_len + 40), (sway, 210 * beard_len + 30),
                (56, 150 * beard_len + 40), (90, 100), (96, 0)], BEARD_SH, seed=2300)
    shape(ctx, ell(0, 0, 100, 106), SKIN_D, seed=2301)
    # морщины: лоб, «гусиные лапки», носогубные
    for y in (-58, -48, -38):
        line(ctx, [(-44, y), (0, y - 5), (44, y)], SKIN_D_SH, 2.6, seed=2302 + y, amp=0.6)
    for side in (-1, 1):
        for k in (-1, 0, 1):
            line(ctx, [(side * 66, -8 + k * 8), (side * 84, -12 + k * 12)], SKIN_D_SH, 2.4, seed=2306 + side * 3 + k)
        line(ctx, [(side * 24, 26), (side * 40, 10)], SKIN_D_SH, 2.4, seed=2312 + side)           # мешки под глазами
    # глаза: правый обычный, левый — мутное бельмо
    art.eyes(ctx, {**st, "look": st.get("look", (0, 0))}, dx=38, y=-6, r=21, seed=2315)
    if st.get("blink", 0) < 0.5:
        shape(ctx, ell(-38, -6, 21, 22), (0.86, 0.88, 0.9), seed=2316, lw=5)
        ctx.set_source_rgba(0.7, 0.75, 0.8, 0.8)
        ctx.arc(-36, -4, 10, 0, 2 * math.pi)
        ctx.fill()
    # брови-кусты, шрам через правую бровь
    art.brows(ctx, st.get("brows", "angry"), dx=40, y=-36, w=28, color=(0.97, 0.97, 1.0), lw=12)
    line(ctx, [(30, -54), (44, -30), (50, -12)], hexc("a8605a"), 3.5, seed=2318)
    for y in (-46, -36, -26):
        line(ctx, [(34, y), (46, y + 2)], hexc("a8605a"), 2, seed=2319 + y)
    # нос-картошка с прожилками
    shape(ctx, ell(4, 24, 22, 18), hexc("e0675a"), seed=2322, lw=4)
    line(ctx, [(-6, 18), (2, 26), (-2, 32)], (0.6, 0.15, 0.2, 0.6), 1.6, seed=2323, amp=0.2)
    line(ctx, [(14, 18), (10, 28)], (0.6, 0.15, 0.2, 0.6), 1.6, seed=2324, amp=0.2)
    # борода спереди: пряди и сосульки
    shape(ctx, [(-92, 10), (-80, 90), (-40, 150 * beard_len + 40), (sway, 196 * beard_len + 26), (40, 150 * beard_len + 40),
                (80, 90), (92, 10), (50, 42), (0, 50), (-50, 42)], BEARD, seed=2325)
    for x in (-50, -20, 12, 44):
        line(ctx, [(x, 70), (x + sway * 0.3, 70 + 100 * beard_len)], BEARD_SH, 2.5, seed=2326 + x, amp=0.6)
    for i, x in enumerate((-44, -8, 30)):
        y0 = 120 * beard_len + 30
        shape(ctx, [(x - 6, y0), (x + 6, y0), (x, y0 + 26)], (0.8, 0.92, 1, 0.95), (0.45, 0.55, 0.75), 2.2, seed=2330 + i, amp=0.1)
    # рот с золотым зубом и усы
    m = st.get("mouth", 0.0)
    kind = st.get("mouth_kind", "line")
    if m > 0.12 or kind == "O":
        h = 10 + 22 * max(m, 0.45 if kind == "O" else 0)
        shape(ctx, ell(0, 58, 18, h), hexc("5a1e22"), seed=2334, lw=4)
        shape(ctx, rrect(4, 58 - h + 2, 9, 11, 2), hexc("f2c14a"), seed=2335, lw=2.5)
    shape(ctx, [(-74, 46), (-30, 32), (0, 40), (30, 32), (74, 46), (40, 58), (0, 52), (-40, 58)], (0.98, 0.98, 1), seed=2336)
    # ушанка с мехом и подвязанными ушами
    shape(ctx, [(-122, -30), (-112, -112), (-62, -152), (0, -160), (62, -152), (112, -112), (122, -30),
                (90, -50), (0, -64), (-90, -50)], USH, seed=2337)
    shape(ctx, rrect(-128, -80, 256, 46, 20), USH_FUR, seed=2338, amp=2.0)
    for i in range(14):
        x = -118 + i * 18
        line(ctx, [(x, -78), (x + 6, -86)], hexc("6a4e36"), 2.5, seed=2339 + i)
    shape(ctx, rrect(-128, -136, 46, 62, 18), USH_FUR, seed=2355, amp=1.8)
    shape(ctx, rrect(82, -136, 46, 62, 18), USH_FUR, seed=2356, amp=1.8)
    line(ctx, [(-104, -136), (0, -158), (104, -136)], hexc("3a2a1c"), 3, seed=2357)        # завязки
    shape(ctx, [(-80, -146), (-30, -162), (30, -162), (80, -146), (40, -140), (-40, -140)], (0.95, 0.97, 1.0), None,
          seed=2359)                                                                        # снег на ушанке
    shape(ctx, [(-10, -130), (16, -136), (6, -112)], hexc("c9a646"), seed=2358, lw=3)      # кокарда-звёздочка
    if st.get("shh"):
        mitten(ctx, -10, 56, 1.1, -0.2, MITT_D, pattern=False, seed=30)
    if st.get("wet"):
        art.drops(ctx, t, 0, 140, n=6, spread=90, speed=280, fall=220, seed=41)
        art.drops(ctx, t + 0.3, -110, -30, n=3, spread=10, speed=280, fall=200, seed=42)
    ctx.restore()
    if st.get("breath", True) and not st.get("wet"):
        breath(ctx, t, 10, 60, 1.0, -1, 0.4)


def ded_body(ctx, st):
    """Длинный тулуп до колен с меховой оторочкой, красный кушак, заплата, штаны, валенки."""
    t = st.get("t", 0.0)
    for side in (-1, 1):
        if not st.get("dangle"):
            shape(ctx, [(side * 18, 430), (side * 80, 430), (side * 74, 560), (side * 22, 560)], PANTS_D, seed=2400 + side)
            valenok(ctx, side * 50, 550, 0.8, color=VAL_D, galosh=False, side=side, seed=40 + side)
        else:   # болтающиеся ноги
            sw = 18 * math.sin(t * 3 + side)
            shape(ctx, [(side * 18, 430), (side * 80, 430), (side * 74 + sw, 560), (side * 22 + sw, 560)], PANTS_D, seed=2400 + side)
            valenok(ctx, side * 50 + sw, 550, 0.8, color=VAL_D, galosh=False, side=side, seed=40 + side)
    arms = st.get("arms", "down")
    for side in (-1, 1):
        if arms == "up":
            pts = [(side * 140, 150), (side * 230, 40), (side * 256, 62), (side * 168, 186)]
            mx, my = side * 248, 36
        else:
            sw = 0.05 * math.sin(t * 1.8 + side)
            pts = [(side * 142, 150), (side * (196 + 20 * sw), 330), (side * (166 + 20 * sw), 342), (side * 118, 190)]
            mx, my = side * (180 + 20 * sw), 350
        shape(ctx, pts, TULUP, seed=2410 + side)
        a, b = pts[1], pts[2]
        shape(ctx, [(a[0], a[1] - 18), (b[0], b[1] - 18), (b[0], b[1] + 4), (a[0], a[1] + 4)], FUR, seed=2412 + side, lw=3.5)
        mitten(ctx, mx, my, 0.95, 0, MITT_D, pattern=False, seed=50 + side)
    shape(ctx, [(-160, 450), (-150, 140), (-90, 96), (90, 96), (150, 140), (160, 450)], TULUP, seed=2420)
    shape(ctx, [(-160, 432), (160, 432), (162, 456), (-162, 456)], FUR, seed=2421, lw=4)       # оторочка подола
    shape(ctx, [(-124, 106), (0, 156), (124, 106), (96, 86), (-96, 86)], FUR, seed=2422)     # воротник
    for i in range(16):                                                                        # мех воротника
        x = -110 + i * 14
        line(ctx, [(x, 100 + abs(x) * 0.1), (x + 4, 92 + abs(x) * 0.1)], (0.8, 0.76, 0.66), 2, seed=2440 + i, amp=0.2)
    for side in (-1, 1):                                                                       # снег на плечах
        shape(ctx, [(side * 150, 140), (side * 120, 120), (side * 96, 112), (side * 110, 132)], (0.95, 0.97, 1.0),
              None, seed=2446 + side)
    for y in range(170, 430, 50):                                                              # складки тулупа
        line(ctx, [(-130, y), (-110, y + 20)], TULUP_D, 2.5, seed=2450 + y)
        line(ctx, [(130, y + 10), (112, y + 30)], TULUP_D, 2.5, seed=2460 + y)
    line(ctx, [(0, 156), (0, 432)], TULUP_D, 4, seed=2423)
    shape(ctx, rect(-156, 280, 312, 30), SASH, seed=2424, lw=4)                                # кушак
    shape(ctx, [(30, 306), (46, 380), (60, 376), (52, 306)], SASH, seed=2425, lw=3.5)
    shape(ctx, rrect(-110, 330, 50, 50, 8), hexc("6b4a7a"), seed=2426, lw=3.5)                 # заплата
    for x, y in ((-104, 336), (-66, 336), (-104, 374), (-66, 374)):
        line(ctx, [(x, y), (x + 4, y + 4)], (0.9, 0.9, 0.9), 2, seed=2427 + x + y)
    for y in (200, 250, 360, 400):
        shape(ctx, ell(-14, y, 7, 7, n=12), hexc("3a2a1c"), seed=2430 + y, lw=2.5)


def ded_stand(ctx, st):
    ded_body(ctx, st)
    ded_head(ctx, st)


# --------------------------------------------------------------------------- #
# Ползком (вид сбоку): голова повернута к зрителю, тело и ноги тянутся назад
# --------------------------------------------------------------------------- #
def crawler(ctx, st, who="fedya"):
    t = st.get("t", 0.0)
    ph = st.get("phase", 0.0)
    crawl = st.get("crawl", 1.0)          # 0 — лежит, 1 — ползёт
    c = math.sin(t * 3.2 + ph) * crawl
    kid = who == "fedya"
    coat, coat_d = (JACKET, JACKET_D) if kid else (TULUP, TULUP_D)
    legs_c = PANTS if kid else PANTS_D
    boots = VALENKI if kid else VAL_D
    L = 1.0 if kid else 1.25
    # ноги назад (влево), колени попеременно
    for i, side in enumerate((1, -1)):
        kn = 30 * max(0, c * side)
        y0 = 210 + i * 14
        shape(ctx, [(-240 * L, y0 - 30), (-380 * L, y0 - 34 - kn), (-470 * L, y0 - 10), (-470 * L, y0 + 22),
                    (-370 * L, y0 + 6 - kn * 0.5), (-240 * L, y0 + 10)], legs_c, seed=2500 + i)
        ctx.save()
        ctx.translate(-490 * L, y0 + 4)
        ctx.rotate(math.pi / 2)
        valenok(ctx, 0, -40, 0.7, color=boots, galosh=kid, side=1, seed=60 + i)
        ctx.restore()
    # туловище (горизонтально)
    shape(ctx, [(-260 * L, 150), (-60, 110), (40, 120), (70, 200), (-60, 232), (-260 * L, 236)], coat, seed=2510)
    if kid:
        for x in (-200, -140, -80):
            line(ctx, [(x, 122), (x - 4, 230)], coat_d, 3.5, seed=2511 + x)
    else:
        shape(ctx, [(-150, 140), (-120, 140), (-110, 236), (-140, 236)], SASH, seed=2514, lw=3.5)
        shape(ctx, [(-270 * L, 160), (-250 * L, 156), (-250 * L, 240), (-272 * L, 240)], FUR, seed=2515, lw=3)
    # руки вперёд (вправо), попеременно тянутся
    for i, side in enumerate((1, -1)):
        reach = 40 * max(0, -c * side)
        y0 = 190 + i * 30
        shape(ctx, [(10, y0 - 40), (150 + reach, y0 - 6), (150 + reach, y0 + 22), (10, y0 + 10)], coat, seed=2520 + i)
        mitten(ctx, 176 + reach, y0 + 8, 0.9, math.pi / 2, MITT_F if kid else MITT_D, pattern=kid, seed=70 + i)
    # голова — к зрителю, чуть выше плеч
    ctx.save()
    ctx.translate(30, 40 + 4 * c)
    ctx.scale(0.82, 0.82)
    if kid:
        fedya_head(ctx, {**st, "scarf_tail": False})
    else:
        ded_head(ctx, {**st, "beard": 0.6})
    ctx.restore()


def topdown(ctx, st, who="fedya"):
    """Вид сверху на лежащего: шапка, спина, руки вперёд, ноги в стороны."""
    kid = who == "fedya"
    coat = JACKET if kid else TULUP
    t = st.get("t", 0.0)
    c = math.sin(t * 3 + st.get("phase", 0)) * st.get("crawl", 0.0)
    for side in (-1, 1):
        shape(ctx, [(side * 30, 150), (side * 80, 300 + 20 * c * side), (side * 50, 310), (side * 10, 160)],
              PANTS if kid else PANTS_D, seed=2600 + side)
        shape(ctx, ell(side * 66, 320 + 20 * c * side, 26, 34), VALENKI if kid else VAL_D, seed=2602 + side)
        shape(ctx, [(side * 60, -10), (side * 110, -120 - 20 * c * side), (side * 86, -130), (side * 40, -20)], coat,
              seed=2604 + side)
        mitten(ctx, side * 100, -140 - 20 * c * side, 0.8, 0, MITT_F if kid else MITT_D, pattern=kid, seed=80 + side)
    shape(ctx, ell(0, 60, 90, 130), coat, seed=2610)
    if kid:
        for y in (20, 60, 100, 140):
            line(ctx, [(-84, y), (84, y)], JACKET_D, 3, seed=2611 + y)
        shape(ctx, ell(0, -50, 58, 52), HAT, seed=2615)
        shape(ctx, ell(0, -64, 22, 20), (0.97, 0.97, 0.99), seed=2616, amp=2)
        shape(ctx, rect(-50, -10, 100, 22), SCARF, seed=2617)
    else:
        shape(ctx, rect(-88, 70, 176, 22), SASH, seed=2618)
        shape(ctx, ell(0, -50, 62, 54), USH, seed=2619)
        shape(ctx, rrect(-66, -40, 132, 30, 12), USH_FUR, seed=2620)


# --------------------------------------------------------------------------- #
# Донный
# --------------------------------------------------------------------------- #
def _hook(ctx, x, y, s=1.0, ang=0.0, seed=0):
    """Рыболовный крючок с обрывком лески, торчащий из губы."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(s, s)
    ctx.set_source_rgb(0.55, 0.58, 0.62)
    ctx.set_line_width(5)
    ctx.arc(0, 0, 14, 0, math.pi * 1.2)
    ctx.stroke()
    ctx.move_to(14, 0)
    ctx.line_to(14, -26)
    ctx.stroke()
    line(ctx, [(14, -26), (30, -70), (20, -110)], (0.85, 0.88, 0.9, 0.8), 1.8, seed=2700 + seed, amp=0.6)
    ctx.restore()


def _barnacles(ctx, x, y, n=5, seed=0):
    rnd = random.Random(seed)
    for i in range(n):
        bx, by = x + rnd.uniform(-34, 34), y + rnd.uniform(-22, 22)
        r = rnd.uniform(7, 13)
        shape(ctx, ell(bx, by, r, r * 0.85, n=14), hexc("c9c2b0"), hexc("4a4a4a"), 2.5, seed=2710 + seed + i, amp=0.4)
        ctx.set_source_rgb(0.25, 0.25, 0.28)
        ctx.arc(bx, by, r * 0.35, 0, 2 * math.pi)
        ctx.fill()


# --------------------------------------------------------------------------- #
# Раны и трофеи Донного: обгорелая кожа, рваные лоскуты, жабры, копья, гарпун
# --------------------------------------------------------------------------- #
CHAR = hexc("2a1d1b")
CHAR_EDGE = hexc("5b3a2c")
EMBER = hexc("ff7a2a")
FLESH = hexc("3a2338")


def burn_patch(ctx, x, y, r, t, seed=0):
    """Обгорелый участок: рваный край с подпалиной, обугленная корка, тлеющие трещины."""
    rnd = random.Random(seed)
    pts = [(x + r * (0.75 + 0.35 * rnd.random()) * math.cos(a), y + r * 0.8 * (0.75 + 0.35 * rnd.random()) * math.sin(a))
           for a in [i / 18 * 2 * math.pi for i in range(18)]]
    shape(ctx, [(x + (px - x) * 1.18, y + (py - y) * 1.18) for px, py in pts], CHAR_EDGE, None, seed=3700 + seed,
          amp=2.5, shade=False)
    shape(ctx, pts, CHAR, hexc("120c0b"), 3, seed=3701 + seed, amp=2.5, shade=False)
    glow = 0.55 + 0.45 * math.sin(t * 2.6 + seed)
    for k in range(6):            # тлеющие трещины
        a = rnd.uniform(0, 2 * math.pi)
        p0 = (x + r * 0.1 * math.cos(a), y + r * 0.1 * math.sin(a))
        p1 = (x + r * 0.45 * math.cos(a + 0.3), y + r * 0.4 * math.sin(a + 0.3))
        p2 = (x + r * 0.75 * math.cos(a - 0.2), y + r * 0.6 * math.sin(a - 0.2))
        line(ctx, [p0, p1, p2], (*EMBER, 0.85 * glow), 3, seed=3710 + seed * 10 + k, amp=0.6)
        radial_glow(ctx, p1[0], p1[1], r * 0.3, EMBER, 0.12 * glow)
    for k in range(10):           # хлопья пепла и пузыри ожога
        bx, by = x + rnd.uniform(-r, r) * 0.7, y + rnd.uniform(-r, r) * 0.55
        ctx.set_source_rgba(0.45, 0.33, 0.28, 0.9)
        ctx.arc(bx, by, rnd.uniform(2, 6), 0, 2 * math.pi)
        ctx.fill()


def torn_flap(ctx, x, y, s, t, seed=0, ang=0.0):
    """Рваная кожа: дыра с тёмной изнанкой и мышечными волокнами, сверху висит отслоившийся лоскут."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(s, s)
    hole = [(-60, -20), (-30, -44), (10, -40), (50, -50), (64, -10), (40, 20), (54, 50), (10, 40), (-30, 56), (-56, 20)]
    shape(ctx, hole, FLESH, hexc("120a12"), 4, seed=3720 + seed, amp=2.2, shade=False)
    for k in range(6):
        line(ctx, [(-44 + k * 16, -30), (-40 + k * 16, 0), (-46 + k * 16, 38)], (0.55, 0.3, 0.45, 0.7), 2.5,
             seed=3730 + seed + k)
    sway = 6 * math.sin(t * 1.4 + seed)
    flap = [(-58, -22), (-30, -46), (12, -42), (50, -52), (44, -20), (60 + sway, 30), (30 + sway, 70), (4 + sway, 52),
            (-20 + sway, 84), (-36, 40), (-62, 10)]
    shape(ctx, flap, hexc("c3cfdc"), OUT, 4.5, seed=3740 + seed, amp=1.8)
    for k in range(3):            # зубчатый край
        line(ctx, [(-20 + k * 22 + sway, 60 - k * 8), (-12 + k * 22 + sway, 74 - k * 8)], OUT, 3, seed=3745 + seed + k)
    ctx.restore()


def gill_set(ctx, x, y, s, side, t, n=4):
    """Жабры: щели с крышкой, которая открывается, внутри — алые лепестки-филаменты."""
    open_k = 0.5 + 0.5 * math.sin(t * 2.2)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s * side, s)
    for k in range(n):
        yy = k * 34
        w = 70 - k * 6
        inner = [(0, yy), (-w * 0.5, yy - 8 - 10 * open_k), (-w, yy + 2), (-w * 0.5, yy + 12 + 6 * open_k)]
        shape(ctx, inner, hexc("8f2f4e"), hexc("2a0d18"), 3, seed=3760 + k, amp=0.6, shade=False)
        for f in range(6):        # филаменты
            fx = -w * (0.15 + 0.13 * f)
            line(ctx, [(fx, yy - 2 - 6 * open_k), (fx + 3, yy + 8 + 4 * open_k)], hexc("d9587c"), 2, seed=3770 + k * 10 + f)
        flap = [(4, yy - 14 - 4 * open_k), (-w * 0.6, yy - 20 - 16 * open_k), (-w - 6, yy - 4 - 4 * open_k),
                (-w * 0.6, yy - 6)]
        shape(ctx, flap, DON_D, OUT, 3.5, seed=3790 + k, amp=0.8)
    ctx.restore()


def spear(ctx, x, y, ang, length=420, kind="spear", t=0.0, seed=0, depth=60):
    """Торчащее оружие: (x, y) — точка входа, ang — направление древка наружу.
    kind: spear (копьё с лентой), harpoon (гарпун с цепью), arrow (обломок стрелы), fork (острога-трезубец)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    # потемневшая кожа и трещины вокруг раны
    shape(ctx, ell(0, 0, 26, 20), (0.25, 0.18, 0.26, 0.85), None, seed=3800 + seed, shade=False)
    for k in range(5):
        a = k / 5 * 2 * math.pi + 0.3
        line(ctx, [(16 * math.cos(a), 12 * math.sin(a)), (40 * math.cos(a + 0.2), 30 * math.sin(a + 0.2))],
             (0.3, 0.2, 0.3, 0.8), 2.5, seed=3805 + seed + k)
    sway = 0.02 * math.sin(t * 1.3 + seed)
    ctx.rotate(sway)
    if kind == "arrow":
        shape(ctx, rect(0, -5, length * 0.45, 10), hexc("8a6a3c"), seed=3810 + seed, lw=3.5)
        line(ctx, [(length * 0.45, -8), (length * 0.45 + 10, 4), (length * 0.45 - 4, 9)], hexc("5a4020"), 3, seed=3811 + seed)
        for k in range(2):
            shape(ctx, [(length * 0.3 + k * 20, -5), (length * 0.36 + k * 20, -26), (length * 0.4 + k * 20, -5)],
                  hexc("d9d2c0"), seed=3812 + seed + k, lw=2.5)
    else:
        shaft = hexc("7a5a34") if kind != "harpoon" else hexc("5d6470")
        shape(ctx, rect(0, -9, length, 18), shaft, seed=3820 + seed, lw=4)
        for k in range(6):                       # волокна дерева / блики металла
            line(ctx, [(30 + k * length / 7, -4), (60 + k * length / 7, -3)], (0, 0, 0, 0.25), 2, seed=3821 + seed + k)
        shape(ctx, [(-depth * 0.2, -12), (14, -14), (14, 14), (-depth * 0.2, 12)], hexc("8d939b"), seed=3828 + seed, lw=3.5)
        if kind == "spear":                      # обмотка и обрывок ленты
            for k in range(4):
                line(ctx, [(30 + k * 9, -11), (36 + k * 9, 11)], hexc("3a2a1c"), 3, seed=3830 + seed + k)
            fl = 18 * math.sin(t * 3 + seed)
            shape(ctx, [(70, -6), (150, -30 + fl), (190, -14 + fl), (110, 6)], hexc("b8322a"), seed=3835 + seed, lw=3)
        elif kind == "harpoon":                  # цепь болтается
            for k in range(7):
                cx = length * 0.55 + k * 4
                cy = 20 + k * 18 + 6 * math.sin(t * 1.6 + k * 0.5)
                ctx.save()
                ctx.translate(cx, cy)
                ctx.rotate(0.6 if k % 2 else -0.2)
                shape(ctx, ell(0, 0, 9, 13, n=14), None, hexc("4a4f58"), 4, seed=3840 + seed + k, amp=0.2)
                ctx.restore()
            for k in range(3):
                line(ctx, [(length - 20 - k * 10, -9), (length - 10 - k * 10, -20)], hexc("4a4f58"), 3, seed=3850 + k)
        elif kind == "fork":                     # острога: зубья частично снаружи
            for k in (-1, 0, 1):
                line(ctx, [(0, k * 14), (-16, k * 18)], hexc("8d939b"), 5, seed=3860 + seed + k)
    ctx.restore()


def donny_face(ctx, st):
    """Бледная полупрозрачная голова: рыбьи глаза с радужкой + две лишние маленькие пары глаз,
    жабры, вены, ракушки, рваный гребень, крючки с леской в губе, усы сома,
    пасть с дёснами и несколькими рядами игл."""
    t = st.get("t", 0.0)
    jaw = st.get("jaw", 0.0)
    blink = st.get("blink", 0.0)
    look = st.get("look", 0.0)
    pulse = 0.5 + 0.5 * math.sin(t * 2.2)
    # рваный гребень/плавник на макушке
    pts = [(-240, -180)]
    for i in range(12):
        x = -220 + i * 40
        pts += [(x, -250 - 60 * math.sin(i * 1.7) ** 2 - 10 * math.sin(t * 2 + i)), (x + 20, -220)]
    pts += [(240, -180)]
    shape(ctx, pts, (*DON_D, 0.95), seed=2800, lw=5)
    for i in range(12):
        line(ctx, [(-220 + i * 40, -200), (-220 + i * 40, -250 - 50 * math.sin(i * 1.7) ** 2)], DON_DD, 3, seed=2801 + i)
    # голова
    shape(ctx, [(-330, -40), (-300, -190), (-170, -270), (0, -290), (170, -270), (300, -190), (330, -40),
                (300, 140), (180, 260), (0, 300), (-180, 260), (-300, 140)], DON, seed=2820, lw=7)
    # тень и пятна
    ctx.save()
    ctx.arc(0, 0, 330, 0, 2 * math.pi)
    ctx.clip()
    ctx.set_source_rgba(*DON_DD, 0.35)
    ctx.arc(-60, 220, 300, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()
    for x, y, r in ((-200, -150, 26), (160, -170, 20), (-250, 30, 18), (230, 70, 24), (-60, -230, 16), (90, -220, 12)):
        shape(ctx, ell(x, y, r, r * 0.8), DON_D, None, seed=2830 + x)
    # вены
    for i, (x0, y0) in enumerate(((-120, -250), (110, -250), (-280, -60), (280, -40))):
        rnd = random.Random(i)
        pts = [(x0, y0)]
        for k in range(5):
            pts.append((pts[-1][0] + rnd.uniform(-30, 30), pts[-1][1] + rnd.uniform(20, 40)))
        line(ctx, pts, VEIN, 3, seed=2840 + i)
        line(ctx, [pts[2], (pts[2][0] + rnd.uniform(-40, 40), pts[2][1] + 30)], VEIN, 2, seed=2850 + i)
    # чешуя на щеках и лбу (внутри контура головы)
    ctx.save()
    art.path_smooth(ctx, art._resample(ell(0, 10, 318, 284), True), True)
    ctx.clip()
    for row in range(-6, 8):
        y = row * 34
        for col in range(-11, 12):
            x = col * 34 + (17 if row % 2 else 0)
            if abs(x) < 230 and -150 < y < 40:      # лицо без чешуи
                continue
            ctx.set_source_rgba(0.3, 0.36, 0.5, 0.28)
            ctx.set_line_width(2)
            ctx.arc(x, y, 16, 0.15 * math.pi, 0.85 * math.pi)
            ctx.stroke()
    ctx.restore()
    # шрамы
    line(ctx, [(160, -250), (210, -200), (230, -150)], hexc("8a6f86"), 4, seed=2855)
    for k in range(4):
        line(ctx, [(170 + k * 18, -236 + k * 26), (186 + k * 18, -222 + k * 26)], hexc("8a6f86"), 2.5, seed=2856 + k)
    # большие жабры по бокам
    gill_set(ctx, -275, 30, 1.0, 1, t)
    gill_set(ctx, 275, 30, 1.0, -1, t)
    # обгорелая кожа на лбу справа, рваная кожа на левой скуле
    burn_patch(ctx, 150, -205, 70, t, seed=1)
    burn_patch(ctx, -110, 215, 46, t, seed=2)
    torn_flap(ctx, -205, -170, 0.9, t, seed=1, ang=-0.3)
    torn_flap(ctx, 200, 200, 0.7, t, seed=2, ang=0.5)
    # ракушки
    _barnacles(ctx, -250, -110, 6, seed=1)
    _barnacles(ctx, 230, 150, 5, seed=2)
    # минога-паразит присосалась к щеке
    ctx.save()
    ctx.translate(-250, 110)
    segs = [(0, 0)]
    for k in range(1, 9):
        segs.append((segs[-1][0] - 18 + 6 * math.sin(t * 2 + k), segs[-1][1] + 14 + 4 * math.cos(t * 2 + k * 0.7)))
    for k, (x, y) in enumerate(reversed(segs)):
        shape(ctx, ell(x, y, 16 - k * 0.6, 16 - k * 0.6, n=14), hexc("4b4a5c"), hexc("1c1a24"), 3, seed=3010 + k, amp=0.3)
    shape(ctx, ell(8, -6, 20, 20, n=16), hexc("5d4a62"), seed=3020, lw=3.5)
    for a in range(10):
        ang = a / 10 * 2 * math.pi
        ctx.set_source_rgb(0.95, 0.93, 0.85)
        ctx.arc(8 + 12 * math.cos(ang), -6 + 12 * math.sin(ang), 2.2, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()
    # две пары маленьких лишних глаз
    for side in (-1, 1):
        for k, (dx, dy, r) in enumerate(((70, -190, 16), (230, -130, 12))):
            shape(ctx, ell(side * dx, dy, r, r), hexc("e9e2b8"), seed=2870 + k + side * 3, lw=3.5)
            ctx.set_source_rgb(0.05, 0.05, 0.06)
            ctx.arc(side * dx + look * 4, dy + 1, r * 0.35, 0, 2 * math.pi)
            ctx.fill()
    # главные рыбьи глаза: тёмный ободок, жёлто-зелёная радужка, маленький зрачок, без век
    for side in (-1, 1):
        cx, cy = side * 150, -70
        shape(ctx, ell(cx, cy, 92, 92), hexc("2c3442"), seed=2880 + side, lw=6)
        g = cairo.RadialGradient(cx, cy, 10, cx, cy, 78)
        g.add_color_stop_rgb(0, *hexc("f6f0c4"))
        g.add_color_stop_rgb(0.65, *hexc("d6cf8e"))
        g.add_color_stop_rgb(1, *hexc("8f9a5c"))
        ctx.set_source(g)
        ctx.arc(cx, cy, 78, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_line_width(4)
        ctx.set_source_rgb(*OUT)
        ctx.arc(cx, cy, 78, 0, 2 * math.pi)
        ctx.stroke()
        for a in range(12):          # прожилки радужки
            ang = a / 12 * 2 * math.pi
            ctx.set_source_rgba(0.45, 0.45, 0.25, 0.5)
            ctx.set_line_width(2)
            ctx.move_to(cx + 24 * math.cos(ang), cy + 24 * math.sin(ang))
            ctx.line_to(cx + 70 * math.cos(ang), cy + 70 * math.sin(ang))
            ctx.stroke()
        ctx.set_source_rgb(0.04, 0.04, 0.05)
        ctx.arc(cx + side * 6 + look * 24, cy + 4, 15, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.75)
        ctx.arc(cx - 26, cy - 30, 11, 0, 2 * math.pi)
        ctx.fill()
        if blink > 0:
            ctx.save()
            ctx.arc(cx, cy, 78, 0, 2 * math.pi)
            ctx.clip()
            w = 160 * blink
            x0 = cx - 80 if side < 0 else cx + 80 - w
            shape(ctx, rect(x0, cy - 82, w, 164), (0.8, 0.84, 0.88, 0.96), None, seed=2884 + side)
            for k in range(4):
                line(ctx, [(x0 + w * (0.2 + 0.2 * k), cy - 70), (x0 + w * (0.2 + 0.2 * k), cy + 70)],
                     (0.65, 0.7, 0.75, 0.6), 2, seed=2886 + k)
            ctx.restore()
    # глаза светятся отражённым светом (как у кошки/рыбы в темноте)
    for side in (-1, 1):
        radial_glow(ctx, side * 150, -70, 150, hexc("e8f5a0"), 0.12 + 0.06 * pulse)
    # светящиеся точки-фотофоры по контуру головы, мигают волной
    for i in range(16):
        ang = math.pi * (1.1 + 0.8 * i / 15)
        x, y = 300 * math.cos(ang), 250 * math.sin(ang) + 10
        a = 0.35 + 0.65 * max(0.0, math.sin(t * 3 - i * 0.5)) ** 2
        radial_glow(ctx, x, y, 26, hexc("7ff0ff"), 0.45 * a)
        ctx.set_source_rgba(0.75, 1, 1, a)
        ctx.arc(x, y, 5, 0, 2 * math.pi)
        ctx.fill()
    # ноздри-щели
    for side in (-1, 1):
        line(ctx, [(side * 22, 40), (side * 34, 56)], hexc("3a3346"), 6, seed=2890 + side)
    # усы сома
    for side in (-1, 1):
        for i, ln in enumerate((300, 230, 170)):
            sway = 22 * math.sin(t * 1.4 + i + side)
            line(ctx, [(side * 90, 110 + i * 22), (side * (90 + ln * 0.5), 170 + i * 30 + sway),
                       (side * (90 + ln), 130 + i * 56 - sway)], DON_D, 11 - i * 3, seed=2892 + i * 2 + side)
    # пасть
    mw, mh = 240, 34 + 240 * jaw
    my = 130 + mh * 0.3
    shape(ctx, ell(0, my, mw + 14, mh * 0.5 + 22), GUM, seed=2900, lw=7)                # дёсны
    shape(ctx, ell(0, my, mw - 6, mh * 0.5 + 6), hexc("12080f"), None, seed=2901)
    if jaw > 0.05:
        rnd = random.Random(7)
        for row, (yy, d) in enumerate(((my - (mh * 0.5 + 10), 1), (my + (mh * 0.5 + 10), -1))):
            n = 22
            for i in range(n):
                x = -mw * 0.9 + i * (mw * 1.8 / (n - 1))
                k = 1 - abs(x) / mw
                h = (24 + 46 * k * rnd.uniform(0.7, 1.2)) * (0.4 + jaw)
                lean = rnd.uniform(-6, 6)
                y0 = yy + d * 10 * (1 - k)
                shape(ctx, [(x - 6, y0), (x + 6, y0), (x + lean, y0 + d * h)], (0.97, 0.96, 0.9), (0.15, 0.1, 0.12), 2.2,
                      seed=2910 + i + row * 40, amp=0.3)
        for r2 in range(2):          # ещё два ряда в глубине глотки
            for i in range(14 - r2 * 4):
                x = -mw * (0.6 - r2 * 0.15) + i * (mw * (1.2 - r2 * 0.3) / (13 - r2 * 4))
                y0 = my - (mh * 0.5) * (0.5 - r2 * 0.2)
                shape(ctx, [(x - 4, y0), (x + 4, y0), (x, y0 + (26 - r2 * 6) * jaw)], (0.85, 0.84, 0.78), lw=1.8,
                      seed=2960 + i + r2 * 20, amp=0.2)
        # слизь-ниточки между челюстями
        for i, x in enumerate((-120, -30, 70, 150)):
            y1, y2 = my - mh * 0.45, my + mh * 0.45
            sag = 30 * math.sin(t * 2 + i)
            line(ctx, [(x, y1), (x + 6, (y1 + y2) / 2 + sag), (x - 4, y2)], (0.85, 0.9, 0.95, 0.45), 2, seed=2990 + i)
    # слюна капает с челюсти
    if jaw > 0.2:
        art.drops(ctx, t, -60, my + mh * 0.5 + 10, n=4, spread=120, speed=200, fall=260, seed=77,
                  color=(0.85, 0.9, 0.95), size=1.4)
    # крючки с леской в нижней губе
    _hook(ctx, -150, my + mh * 0.5 + 18, 1.1, 0.3, seed=1)
    _hook(ctx, 110, my + mh * 0.5 + 22, 0.9, -0.4, seed=2)
    # оружие торчит из головы: копьё, гарпун с цепью, острога, обломок стрелы
    spear(ctx, -170, -240, math.radians(-130), 380, "spear", t, seed=1)
    spear(ctx, 250, -150, math.radians(-25), 420, "harpoon", t, seed=2)
    spear(ctx, 60, -270, math.radians(-80), 300, "fork", t, seed=3)
    spear(ctx, -300, 90, math.radians(180), 200, "arrow", t, seed=4)
    # тина свисает
    for i, x in enumerate((-260, -200, 210, 270)):
        sway = 14 * math.sin(t * 1.2 + i)
        line(ctx, [(x, 150), (x + sway, 230), (x - sway * 0.5, 320)], hexc("4f7a4a"), 7, seed=3000 + i)


def donny_hand(ctx, st):
    """Огромная серая рука: перепонки, вены, ракушки, длинные когти, тина."""
    t = st.get("t", 0.0)
    shape(ctx, [(-130, 420), (-120, 60), (120, 60), (130, 420)], DON_D, seed=3100, lw=6)
    for i in range(3):
        line(ctx, [(-60 + i * 50, 400), (-50 + i * 50, 250), (-60 + i * 50, 120)], VEIN, 3, seed=3101 + i)
    _barnacles(ctx, 60, 300, 5, seed=5)
    burn_patch(ctx, -50, 330, 55, t, seed=7)
    torn_flap(ctx, 70, 180, 0.6, t, seed=4, ang=0.2)
    spear(ctx, -110, 230, math.radians(200), 220, "arrow", t, seed=8)
    shape(ctx, ell(0, 30, 176, 116), DON, seed=3110, lw=6)
    shape(ctx, [(-156, -10), (-96, -112), (0, -134), (96, -112), (156, -10)], (0.72, 0.8, 0.86, 0.75), seed=3111, lw=3)
    for i, (x, ang) in enumerate(((-146, -0.5), (-74, -0.18), (0, 0.0), (74, 0.18), (146, 0.5))):
        ctx.save()
        ctx.translate(x, -10)
        ctx.rotate(ang + 0.03 * math.sin(t * 2 + i))
        shape(ctx, rrect(-22, -196, 44, 206, 20), DON, seed=3112 + i, lw=5)
        for k in (-140, -80):
            line(ctx, [(-14, k), (14, k)], DON_DD, 2.5, seed=3120 + i + k)          # суставы
        shape(ctx, [(-14, -192), (14, -192), (2, -250)], hexc("2e333d"), seed=3130 + i, lw=3)   # когти
        ctx.restore()
    for i, x in enumerate((-100, 90)):
        sway = 12 * math.sin(t * 1.5 + i)
        line(ctx, [(x, 60), (x + sway, 160), (x - sway, 260)], hexc("4f7a4a"), 7, seed=3140 + i)


def donny_side(ctx, st):
    """Донный сбоку (под водой): длинное бледное тело, гребень, светящийся глаз, руки-плети, пузыри."""
    t = st.get("t", 0.0)
    sway = math.sin(t * 1.2) * 14
    # тело с хвостом
    shape(ctx, [(-480, 40), (-360, -110), (-120, -170), (120, -160), (300, -110), (400, 0), (300, 110),
                (60, 160), (-200, 130), (-380, 100)], (*DON, 0.95), seed=3200, lw=6)
    shape(ctx, [(-480, 40), (-640, -80 + sway), (-600, 40), (-650, 170 + sway)], (*DON_D, 0.95), seed=3201, lw=5)
    # гребень по спине
    pts = [(-380, -100)]
    for i in range(14):
        x = -360 + i * 50
        pts += [(x, -170 - 40 * math.sin(i * 1.3 + t) ** 2 - (20 if -200 < x < 200 else 0)), (x + 25, -140)]
    pts += [(340, -100)]
    shape(ctx, pts, (*DON_D, 0.9), seed=3202, lw=4)
    # рука-плеть
    for i, (bx, by) in enumerate(((60, 140), (-100, 120))):
        s2 = math.sin(t * 1.6 + i) * 20
        shape(ctx, [(bx, by), (bx - 40, by + 140 + s2), (bx - 10, by + 220 + s2), (bx + 20, by + 220 + s2),
                    (bx + 30, by + 140)], DON_D, seed=3210 + i, lw=4)
        for f in range(4):
            line(ctx, [(bx - 10 + f * 10, by + 220 + s2), (bx - 20 + f * 14, by + 270 + s2)], DON_DD, 5, seed=3215 + f + i * 5)
    # чешуя и светящаяся боковая линия
    ctx.save()
    art.path_smooth(ctx, art._resample([(-470, 40), (-360, -105), (-120, -165), (120, -155), (295, -105), (390, 0),
                                       (295, 105), (60, 155), (-200, 125), (-375, 95)], True), True)
    ctx.clip()
    for row in range(-5, 5):
        for col in range(-14, 12):
            x, y = col * 34 + (17 if row % 2 else 0), row * 30
            ctx.set_source_rgba(0.3, 0.36, 0.5, 0.25)
            ctx.set_line_width(2)
            ctx.arc(x, y, 15, 0.15 * math.pi, 0.85 * math.pi)
            ctx.stroke()
    ctx.restore()
    for i in range(14):
        x = -380 + i * 48
        a = 0.3 + 0.7 * max(0.0, math.sin(t * 3 - i * 0.6)) ** 2
        radial_glow(ctx, x, 10, 24, hexc("7ff0ff"), 0.5 * a)
        ctx.set_source_rgba(0.75, 1, 1, a)
        ctx.arc(x, 10, 4.5, 0, 2 * math.pi)
        ctx.fill()
    # вены и ракушки
    for i in range(4):
        line(ctx, [(-300 + i * 140, -90), (-260 + i * 140, -20), (-290 + i * 140, 60)], VEIN, 2.5, seed=3220 + i)
    _barnacles(ctx, -220, 40, 5, seed=9)
    # жабры за головой, ожог на боку, рваная кожа
    gill_set(ctx, 200, -40, 0.7, -1, t, n=4)
    burn_patch(ctx, -80, 40, 70, t, seed=5)
    torn_flap(ctx, -290, -20, 0.8, t, seed=3, ang=0.2)
    # копья и гарпун в спине
    spear(ctx, -150, -150, math.radians(-110), 300, "spear", t, seed=5)
    spear(ctx, 60, -155, math.radians(-70), 340, "harpoon", t, seed=6)
    spear(ctx, -300, -90, math.radians(-140), 220, "arrow", t, seed=7)
    # голова-морда
    shape(ctx, ell(280, -40, 44, 44), hexc("f2ecbe"), seed=3230, lw=5)
    ctx.set_source_rgb(0.04, 0.04, 0.05)
    ctx.arc(290, -38, 11, 0, 2 * math.pi)
    ctx.fill()
    radial_glow(ctx, 280, -40, 150, hexc("f4eec0"), 0.3)
    shape(ctx, [(300, 60), (400, 20), (390, 70), (300, 90)], GUM, seed=3231, lw=4)
    for k in range(6):
        x = 310 + k * 14
        shape(ctx, [(x - 4, 62 - k * 6), (x + 4, 62 - k * 6), (x, 80 - k * 6)], (0.95, 0.95, 0.9), lw=1.5, seed=3232 + k, amp=0.2)
    for i in range(3):
        line(ctx, [(380, 30 + i * 18), (470, 90 + i * 40 + sway), (540, 60 + i * 60)], DON_D, 8 - i * 2, seed=3240 + i)
    _hook(ctx, 340, 100, 0.8, 0.2, seed=3)


# --------------------------------------------------------------------------- #
# Живая природа
# --------------------------------------------------------------------------- #
_STARS = [(random.Random(i).uniform(-100, 820), random.Random(i * 3 + 1).uniform(-100, 560),
           random.Random(i * 7 + 2).uniform(1, 2.6), random.Random(i * 11 + 3).random()) for i in range(140)]


def sky_alive(ctx, t, moon=(540, 170)):
    g = cairo.LinearGradient(0, -200, 0, 700)
    g.add_color_stop_rgb(0, *hexc("05081c"))
    g.add_color_stop_rgb(0.6, *hexc("1b2150"))
    g.add_color_stop_rgb(1, *hexc("3a3b74"))
    ctx.set_source(g)
    ctx.rectangle(-300, -300, 1320, 1100)
    ctx.fill()
    # северное сияние: волнистые ленты
    # Млечный Путь: диагональная светлая полоса из множества мелких звёзд
    ctx.save()
    ctx.translate(360, 220)
    ctx.rotate(-0.5)
    g = cairo.LinearGradient(0, -90, 0, 90)
    g.add_color_stop_rgba(0, 0.7, 0.75, 1, 0)
    g.add_color_stop_rgba(0.5, 0.75, 0.78, 1, 0.13)
    g.add_color_stop_rgba(1, 0.7, 0.75, 1, 0)
    ctx.set_source(g)
    ctx.rectangle(-700, -90, 1400, 180)
    ctx.fill()
    rnd = random.Random(77)
    for i in range(260):
        x, y = rnd.uniform(-700, 700), rnd.gauss(0, 34)
        ctx.set_source_rgba(1, 1, 1, rnd.uniform(0.15, 0.6))
        ctx.arc(x, y, rnd.uniform(0.6, 1.4), 0, 2 * math.pi)
        ctx.fill()
    for i in range(5):            # тёмные пылевые прожилки
        x = -500 + i * 230
        ctx.set_source_rgba(0.03, 0.04, 0.12, 0.25)
        ctx.save()
        ctx.translate(x, rnd.uniform(-10, 10))
        ctx.scale(3.5, 0.6)
        ctx.arc(0, 0, 30, 0, 2 * math.pi)
        ctx.restore()
        ctx.fill()
    ctx.restore()
    for band, (col, a, y0) in enumerate(((hexc("5ef2b0"), 0.24, 150), (hexc("c07bff"), 0.16, 205),
                                         (hexc("ff7bb5"), 0.08, 120))):
        ctx.save()
        for x in range(-200, 920, 6):
            yy = y0 + 40 * math.sin(x * 0.008 + t * 0.35 + band) + 18 * math.sin(x * 0.02 - t * 0.6)
            h = 120 + 50 * math.sin(x * 0.013 + t * 0.4 + band * 2)
            g2 = cairo.LinearGradient(0, yy - h, 0, yy)
            g2.add_color_stop_rgba(0, *col, 0)
            g2.add_color_stop_rgba(1, *col, a * (0.6 + 0.4 * math.sin(x * 0.03 + t)))
            ctx.set_source(g2)
            ctx.rectangle(x, yy - h, 7, h)
            ctx.fill()
        ctx.restore()
    # лучи-шторы сияния: тонкие вертикальные пряди, бегут вдоль ленты
    for i in range(70):
        x = -100 + i * 13 + 6 * math.sin(t * 0.8 + i)
        yy = 150 + 40 * math.sin(x * 0.008 + t * 0.35) + 18 * math.sin(x * 0.02 - t * 0.6)
        br = max(0.0, math.sin(i * 0.9 + t * 1.7)) ** 3
        if br < 0.05:
            continue
        g2 = cairo.LinearGradient(0, yy - 190, 0, yy + 10)
        g2.add_color_stop_rgba(0, 0.9, 0.6, 1, 0)
        g2.add_color_stop_rgba(0.6, 0.55, 1, 0.8, 0.22 * br)
        g2.add_color_stop_rgba(1, 0.6, 1, 0.8, 0)
        ctx.set_source(g2)
        ctx.rectangle(x, yy - 190, 3, 200)
        ctx.fill()
    # мерцающие звёзды
    for x, y, r, ph in _STARS:
        a = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * (1.5 + ph * 3) + ph * 10))
        ctx.set_source_rgba(1, 1, 1, a)
        ctx.arc(x, y, r * (0.7 + 0.3 * a), 0, 2 * math.pi)
        ctx.fill()
    # луна с кратерами и ореолом
    mx, my = moon
    radial_glow(ctx, mx, my, 220, hexc("c9d2ff"), 0.25)
    for r, a in ((120, 0.1), (126, 0.06)):          # ледяное гало
        ctx.set_source_rgba(0.85, 0.9, 1, a)
        ctx.set_line_width(5)
        ctx.arc(mx, my, r, 0, 2 * math.pi)
        ctx.stroke()
    shape(ctx, ell(mx, my, 40, 40), hexc("eef0f8"), (0.6, 0.62, 0.75), 3, seed=3300)
    for dx, dy, r in ((-12, -8, 8), (10, 12, 6), (14, -14, 4)):
        ctx.set_source_rgba(0.75, 0.78, 0.88, 0.8)
        ctx.arc(mx + dx, my + dy, r, 0, 2 * math.pi)
        ctx.fill()
    # облака плывут, наползают на луну
    for i, (y, w, sp, a) in enumerate(((150, 260, 9, 0.85), (230, 200, 14, 0.7), (90, 320, 6, 0.6))):
        x = (i * 330 + t * sp) % 1200 - 300
        shape(ctx, [(x, y), (x + w * 0.2, y - 26), (x + w * 0.45, y - 34), (x + w * 0.7, y - 22), (x + w, y),
                    (x + w * 0.8, y + 14), (x + w * 0.2, y + 14)], (*hexc("1c2148"), a), None, seed=3310 + i, amp=2)


def shore_alive(ctx, t, y=560, warm=1.0):
    """Дальний берег: горы в дымке, ели качаются, берёзы, дома с тёплыми окнами, дым из труб, туман."""
    for layer, (col, hh, seed, snowy) in enumerate(((hexc("2c3466"), 170, 1, True), (hexc("1d2350"), 120, 2, True))):
        rnd = random.Random(seed)
        pts = [(-300, y)]
        x = -300
        peaks = []
        while x < 1020:
            x += rnd.uniform(90, 170)
            py = y - hh * rnd.uniform(0.55, 1.0)
            pts += [(x - rnd.uniform(30, 60), y - hh * 0.35), (x, py)]
            peaks.append((x, py))
        pts += [(1020, y), (1020, y + 40), (-300, y + 40)]
        shape(ctx, pts, col, None, seed=3450 + layer, amp=1.2)
        if snowy:
            for px, py in peaks:   # снежные шапки
                shape(ctx, [(px - 34, py + 30), (px, py), (px + 30, py + 26), (px + 12, py + 22), (px - 6, py + 34),
                            (px - 18, py + 24)], (0.85, 0.88, 0.98, 0.85 - layer * 0.15), None, seed=3460 + int(px), amp=0.8)
        g = cairo.LinearGradient(0, y - hh, 0, y)         # дымка
        g.add_color_stop_rgba(0, 0.6, 0.65, 0.9, 0)
        g.add_color_stop_rgba(1, 0.55, 0.6, 0.9, 0.18)
        ctx.set_source(g)
        ctx.rectangle(-300, y - hh, 1320, hh)
        ctx.fill()
    # дальний лес
    pts = [(-200, y)]
    for i in range(30):
        x = -200 + i * 40
        pts += [(x + 20, y - 50 - (i % 3) * 16), (x + 40, y)]
    pts += [(980, y + 40), (-200, y + 40)]
    shape(ctx, pts, hexc("0c1026"), None, seed=3400, amp=0.6)
    # ближние ели с качанием
    for i, x in enumerate((-40, 230, 300, 470, 780)):
        sway = 4 * math.sin(t * 1.1 + i)
        h = 120 + (i % 2) * 30
        tree = [(x - 40, y + 10)]
        for k in range(4):
            yy = y + 10 - (k + 1) * h / 4
            w = 40 - k * 9
            tree += [(x - w + sway * (k / 4), yy + 6), (x - w * 0.4 + sway * (k / 4), yy + 10)]
        tree += [(x + sway, y + 10 - h - 10)]
        for k in reversed(range(4)):
            yy = y + 10 - (k + 1) * h / 4
            w = 40 - k * 9
            tree += [(x + w * 0.4 + sway * (k / 4), yy + 10), (x + w + sway * (k / 4), yy + 6)]
        tree += [(x + 40, y + 10)]
        shape(ctx, tree, hexc("0f1631"), (0.03, 0.03, 0.08), 3, seed=3410 + i, amp=0.6)
        # снег на лапах
        line(ctx, [(x - 30 + sway * 0.3, y - h * 0.22), (x - 8 + sway * 0.4, y - h * 0.26)], (0.85, 0.9, 1, 0.8), 4, seed=3420 + i)
    # берёзы: белые стволы с чёрными чёрточками, голые ветви
    for i, x in enumerate((180, 400, 700)):
        sway = 3 * math.sin(t * 1.3 + i)
        shape(ctx, [(x - 5, y + 10), (x + 5, y + 10), (x + 3 + sway, y - 120), (x - 3 + sway, y - 120)], (0.93, 0.93, 0.9),
              (0.1, 0.1, 0.15), 2.5, seed=3470 + i, amp=0.3)
        for k in range(5):
            yy = y - 10 - k * 22
            line(ctx, [(x - 4 + sway * k / 5, yy), (x + 1 + sway * k / 5, yy)], (0.1, 0.1, 0.12), 3, seed=3475 + i * 5 + k)
        for k, (dx, dy) in enumerate(((-30, -150), (26, -140), (-20, -100), (22, -90))):
            line(ctx, [(x + sway, y - 70 - k * 14), (x + dx + sway * 1.5, y + dy * 0.9)], (0.12, 0.12, 0.18), 2, seed=3480 + i * 4 + k)
    # дома
    for i, x in enumerate((40, 120, 560, 640)):
        w, h = 60, 40
        shape(ctx, rect(x, y - h, w, h), hexc("1a1830"), seed=3430 + i, lw=3)
        shape(ctx, [(x - 6, y - h), (x + w / 2, y - h - 26), (x + w + 6, y - h)], hexc("dfe6f8"), seed=3434 + i, lw=3)
        fl = 0.85 + 0.15 * math.sin(t * 5 + i * 2)
        radial_glow(ctx, x + w / 2, y - h / 2, 56, hexc("ffc96a"), 0.32 * warm * fl)
        plain_rect(ctx, x + w / 2 - 8, y - h / 2 - 6, 16, 12, (1, 0.85 * fl, 0.5))
        # дым из трубы
        cx = x + w * 0.75
        plain_rect(ctx, cx - 4, y - h - 24, 8, 14, hexc("1a1830"))
        for k in range(5):
            p = (t * 0.25 + k / 5) % 1.0
            ctx.set_source_rgba(0.75, 0.78, 0.9, 0.35 * (1 - p))
            ctx.arc(cx + 30 * p + 8 * math.sin(t + k), y - h - 30 - 120 * p, 5 + 14 * p, 0, 2 * math.pi)
            ctx.fill()


def horizon_fog(ctx, t, y):
    for k in range(3):
        yy = y - 10 + k * 22 + 6 * math.sin(t * 0.3 + k)
        g = cairo.LinearGradient(0, yy - 30, 0, yy + 30)
        g.add_color_stop_rgba(0, 0.7, 0.75, 0.95, 0)
        g.add_color_stop_rgba(0.5, 0.75, 0.8, 1, 0.16)
        g.add_color_stop_rgba(1, 0.7, 0.75, 0.95, 0)
        ctx.set_source(g)
        ctx.rectangle(-300, yy - 30, 1320, 60)
        ctx.fill()


def ice_alive(ctx, t, y=580, moon_x=540):
    """Лёд: лунная дорожка, блёстки, сугробы, позёмка."""
    g = cairo.LinearGradient(0, y, 0, 1500)
    g.add_color_stop_rgb(0, *hexc("7f88c0"))
    g.add_color_stop_rgb(0.5, *hexc("aab2db"))
    g.add_color_stop_rgb(1, *hexc("cfd5ee"))
    ctx.set_source(g)
    ctx.rectangle(-300, y, 1320, 1200)
    ctx.fill()
    # отражение сияния на льду у горизонта
    g = cairo.LinearGradient(0, y, 0, y + 260)
    g.add_color_stop_rgba(0, 0.4, 0.95, 0.75, 0.22 + 0.06 * math.sin(t * 0.5))
    g.add_color_stop_rgba(0.5, 0.75, 0.5, 1.0, 0.1)
    g.add_color_stop_rgba(1, 0.6, 0.6, 1.0, 0)
    ctx.set_source(g)
    ctx.rectangle(-300, y, 1320, 260)
    ctx.fill()
    # тёплые отражения окон деревни — вертикальные дрожащие полоски
    for i, x in enumerate((70, 150, 590, 670)):
        for k in range(5):
            yy = y + 8 + k * 9
            w = 10 + 4 * math.sin(t * 4 + k + i)
            ctx.set_source_rgba(1, 0.8, 0.45, 0.28 - k * 0.05)
            ctx.rectangle(x - w / 2, yy, w, 4)
            ctx.fill()
    # лунная дорожка
    g = cairo.LinearGradient(moon_x - 120, 0, moon_x + 120, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, 0)
    g.add_color_stop_rgba(0.5, 0.95, 0.97, 1, 0.22)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g)
    ctx.move_to(moon_x - 30, y)
    ctx.line_to(moon_x + 30, y)
    ctx.line_to(moon_x + 200, 1400)
    ctx.line_to(moon_x - 200, 1400)
    ctx.close_path()
    ctx.fill()
    # тёмные проталины «чистого льда» с трещинками
    rnd = random.Random(4)
    for i in range(5):
        x, yy = rnd.uniform(-50, 770), rnd.uniform(y + 60, 1250)
        s = 0.4 + (yy - y) / 600
        shape(ctx, ell(x, yy, 90 * s, 14 * s), (0.35, 0.42, 0.65, 0.35), None, seed=3500 + i)
        line(ctx, [(x - 60 * s, yy), (x, yy - 4 * s), (x + 50 * s, yy + 3 * s)], (0.9, 0.95, 1, 0.6), 2, seed=3505 + i)
    # сугробы с тенью
    for i in range(9):
        x, yy = rnd.uniform(-100, 820), rnd.uniform(y + 30, 1300)
        s = 0.4 + (yy - y) / 700
        shape(ctx, ell(x + 10 * s, yy + 6 * s, 130 * s, 16 * s), (0.45, 0.5, 0.75, 0.35), None, seed=3510 + i)
        shape(ctx, ell(x, yy, 130 * s, 16 * s), (0.92, 0.94, 1.0, 0.95), None, seed=3520 + i)
    # блёстки
    for i in range(60):
        r = random.Random(i + 99)
        x, yy = r.uniform(0, 720), r.uniform(y + 20, 1280)
        a = max(0.0, math.sin(t * (2 + r.random() * 3) + i)) ** 6
        if a > 0.05:
            ctx.set_source_rgba(1, 1, 1, a)
            ctx.set_line_width(2)
            ctx.move_to(x - 6, yy)
            ctx.line_to(x + 6, yy)
            ctx.move_to(x, yy - 6)
            ctx.line_to(x, yy + 6)
            ctx.stroke()
    horizon_fog(ctx, t, y)
    drift(ctx, t, y)


def drift(ctx, t, y=580, a=0.35):
    """Позёмка: снежные струи несутся над льдом."""
    for i in range(16):
        r = random.Random(i * 13)
        yy = y + 30 + r.random() * 800
        sp = 260 + r.random() * 200
        x = (r.random() * 1200 + t * sp) % 1400 - 300
        ln = 80 + r.random() * 160
        g = cairo.LinearGradient(x, 0, x + ln, 0)
        g.add_color_stop_rgba(0, 1, 1, 1, 0)
        g.add_color_stop_rgba(0.6, 1, 1, 1, a)
        g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g)
        ctx.set_line_width(3 + r.random() * 4)
        ctx.move_to(x, yy)
        ctx.curve_to(x + ln * 0.3, yy - 8, x + ln * 0.6, yy + 6, x + ln, yy - 4)
        ctx.stroke()


def snow_layers(ctx, t, density=1.0, area=(0, 0, 720, 1280), wind=40):
    """Снег в два слоя: дальний мелкий и медленный, ближний крупный и размытый."""
    x0, y0, w, h = area
    for layer, (n, rr, sp, a, blur) in enumerate(((90, 1.6, 50, 0.7, False), (26, 5.5, 140, 0.55, True))):
        rnd = random.Random(10 + layer)
        for i in range(int(n * density)):
            rx, ry, rs = rnd.random(), rnd.random(), rnd.random()
            y = y0 + (ry * h + t * sp * (0.7 + 0.6 * rs)) % h
            x = x0 + (rx * w + t * wind * (0.5 + layer) + 22 * math.sin(t * 1.1 + i)) % w
            r = rr * (0.6 + 0.8 * rs)
            if blur:
                radial_glow(ctx, x, y, r * 2.2, (1, 1, 1), a)
            else:
                ctx.set_source_rgba(1, 1, 1, a * (0.5 + 0.5 * rs))
                ctx.arc(x, y, r, 0, 2 * math.pi)
                ctx.fill()


def underwater_life(ctx, t, area=(-200, 380, 1120, 1200)):
    """Под водой: всплывающие пузыри и взвесь."""
    x0, y0, w, h = area
    for i in range(40):
        r = random.Random(i + 7)
        x = x0 + r.random() * w + 10 * math.sin(t * 2 + i)
        y = y0 + h - ((r.random() * h + t * (30 + 50 * r.random())) % h)
        rr = 2 + r.random() * 6
        ctx.set_source_rgba(0.8, 0.9, 1, 0.35)
        ctx.set_line_width(1.5)
        ctx.arc(x, y, rr, 0, 2 * math.pi)
        ctx.stroke()
    for i in range(60):
        r = random.Random(i + 300)
        x = x0 + (r.random() * w + t * 6) % w
        y = y0 + (r.random() * h + t * 10) % h
        ctx.set_source_rgba(0.7, 0.8, 0.9, 0.2)
        ctx.arc(x, y, 1.5, 0, 2 * math.pi)
        ctx.fill()


def light_rays(ctx, t, x0, y0, n=5, length=700, a=0.12):
    for i in range(n):
        ang = math.pi / 2 + (i - n / 2) * 0.12 + 0.03 * math.sin(t * 0.7 + i)
        w = 30 + 20 * math.sin(t * 0.9 + i * 2)
        g = cairo.LinearGradient(x0, y0, x0 + math.cos(ang) * length, y0 + math.sin(ang) * length)
        g.add_color_stop_rgba(0, 0.8, 0.9, 1, a)
        g.add_color_stop_rgba(1, 0.8, 0.9, 1, 0)
        ctx.set_source(g)
        ctx.move_to(x0 - w / 2, y0)
        ctx.line_to(x0 + w / 2, y0)
        ctx.line_to(x0 + math.cos(ang) * length + w * 2, y0 + math.sin(ang) * length)
        ctx.line_to(x0 + math.cos(ang) * length - w * 2, y0 + math.sin(ang) * length)
        ctx.close_path()
        ctx.fill()



# --------------------------------------------------------------------------- #
# Предметы и жизнь на льду
# --------------------------------------------------------------------------- #
def fishing_hut(ctx, x, y, s, t, seed=0, color=hexc("b5452f")):
    """Рыбацкая палатка с горящим фонарём внутри (тёплое пятно на холодном льду)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    fl = 0.85 + 0.15 * math.sin(t * 6 + seed)
    radial_glow(ctx, 0, -40, 160, hexc("ffc96a"), 0.28 * fl)
    shape(ctx, [(-80, 0), (0, -110), (80, 0)], color, seed=3600 + seed)
    shape(ctx, [(-20, 0), (0, -60), (20, 0)], (1, 0.82 * fl, 0.45), seed=3601 + seed, lw=3)
    line(ctx, [(-80, 0), (0, -110), (80, 0)], (0.95, 0.97, 1.0), 4, seed=3602 + seed)       # снег на скатах
    for k in range(4):
        p = (t * 0.3 + k / 4) % 1.0
        ctx.set_source_rgba(0.8, 0.82, 0.92, 0.3 * (1 - p))
        ctx.arc(6 + 20 * p, -114 - 80 * p, 4 + 10 * p, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


def fisherman_far(ctx, x, y, s, t):
    """Далёкий рыбак сидит на ящике у лунки, подёргивает удочку."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    c = (0.08, 0.09, 0.18)
    shape(ctx, rrect(-30, -40, 60, 40, 6), c, None, seed=3610)
    shape(ctx, [(-24, -40), (-30, -120), (26, -120), (24, -40)], c, None, seed=3611)
    shape(ctx, ell(0, -140, 24, 24), c, None, seed=3612)
    jig = 6 * max(0.0, math.sin(t * 2.5)) ** 8
    line(ctx, [(20, -90), (90, -120 - jig)], c, 4, seed=3613)
    line(ctx, [(90, -120 - jig), (96, 0)], (0.6, 0.62, 0.75, 0.6), 1.5, seed=3614)
    shape(ctx, ell(96, 4, 22, 7), (0.05, 0.08, 0.16), None, seed=3615)
    ctx.restore()


def footprints(ctx, pts, s=1.0, a=0.35):
    for i, (x, y) in enumerate(pts):
        side = 1 if i % 2 else -1
        ctx.save()
        ctx.translate(x + side * 8 * s, y)
        ctx.scale(s, s * 0.5)
        ctx.set_source_rgba(0.35, 0.4, 0.65, a)
        ctx.arc(0, 0, 10, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()


def sled(ctx, x, y, s, t):
    """Санки с ведром улова; одна рыбка бьёт хвостом."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    line(ctx, [(-120, 20), (110, 20), (140, -10)], hexc("8d8f96"), 6, seed=3620)
    for xx in (-90, -10, 70):
        line(ctx, [(xx, 20), (xx, -10)], hexc("8d8f96"), 5, seed=3621 + xx)
    shape(ctx, rect(-110, -24, 210, 16), hexc("b5452f"), seed=3625, lw=4)
    shape(ctx, [(-50, -24), (50, -24), (40, -100), (-40, -100)], hexc("8e9aa3"), seed=3626)
    shape(ctx, ell(0, -100, 42, 10), hexc("4a5560"), seed=3627, lw=3.5)
    flop = 0.5 * math.sin(t * 9) * max(0.0, math.sin(t * 0.9)) ** 4
    for i, (fx, fy, ang) in enumerate(((-14, -108, -0.6), (14, -112, 0.5 + flop))):
        ctx.save()
        ctx.translate(fx, fy)
        ctx.rotate(ang)
        shape(ctx, ell(0, -20, 10, 26), hexc("9fb3c4"), seed=3630 + i, lw=3)
        shape(ctx, [(0, -44), (-12, -60), (12, -60)], hexc("7e91a6"), seed=3632 + i, lw=2.5)
        ctx.set_source_rgb(0.05, 0.05, 0.06)
        ctx.arc(-3, -2, 2.5, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()
    ctx.restore()


def shooting_star(ctx, t, period=9.0):
    k = (t % period) / 0.9
    if k > 1:
        return
    x0, y0 = 80 + 60 * math.floor(t / period) % 400, 60
    x, y = x0 + 420 * k, y0 + 160 * k
    g = cairo.LinearGradient(x - 120, y - 46, x, y)
    g.add_color_stop_rgba(0, 1, 1, 1, 0)
    g.add_color_stop_rgba(1, 1, 1, 1, 0.9 * (1 - k))
    ctx.set_source(g)
    ctx.set_line_width(3)
    ctx.move_to(x - 120, y - 46)
    ctx.line_to(x, y)
    ctx.stroke()
