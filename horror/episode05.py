"""
Серия 5. «Подо льдом» — финал (по голосованию: назвать имя 60%, ждать 40%).

Федя кричит «СТЕПАН!» — рыбьи глаза Донного становятся человеческими, он узнаёт сына
(«Мишка?.. Сынок…»), разжимает руку, прадед падает на лёд живым. Отец и сын прощаются,
Донный уходит под лёд навсегда, на воде остаётся острога. Утром в тёплой избе Федя замечает
у деда перепонки между пальцами, дед просит холодную ванну, а его левый глаз моргает сбоку.
У озера будет новый Донный. Финал — «КОНЕЦ?».

Озвучка ElevenLabs (те же голоса). Реплики 14 и 15 — без голоса (закончились кредиты):
только текст на экране. Если положить voice/episode05/14.mp3 и 15.mp3, они подставятся сами.
"""
from __future__ import annotations

import math
import random

import cairo

import art
import art3 as A
import scenes as sc
import ui
from art import hexc, shape, line, ell, rect, rrect
import episode03 as E3
import episode04 as E4

TITLE = "Подо льдом — финал"

art.BOIL["every"] = 10
art.SHADE["on"] = True
XFADE = 0.3
MIX = {"bed": 0.3, "fx": 0.42, "duck": 0.75, "lufs": -14, "level_lines": True}
MAX_LEN = 62.5
TEMPO_CAP = 1.12

ROLES = {
    "narrator": dict(E3.ROLES["narrator"]),
    "ded": dict(E3.ROLES["ded"]),
    "donny": dict(E3.ROLES["donny"]),
}

LINES = [
    dict(id=1, role="narrator", text="Я набрал воздуха… и крикнул.", pause=0.15),
    dict(id=2, role="narrator", text="*СТЕПАН!*", pause=0.5),
    dict(id=3, role="narrator", text="Донный замер. Его рыбьи глаза вдруг стали… *человеческими*.", pause=0.3),
    dict(id=4, role="donny", text="Мишка?.. *Сынок*…", pause=0.35),
    dict(id=5, role="narrator", text="Огромная рука медленно *разжалась*.", pause=0.2),
    dict(id=6, role="narrator", text="Дед упал на лёд. *Живой*.", pause=0.35),
    dict(id=7, role="ded", text="Прости меня, папа. Я *не смог тебя вытащить*.", pause=0.35),
    dict(id=8, role="donny", text="Ты был маленький. *Береги внука*.", pause=0.4),
    dict(id=9, role="narrator", text="И он ушёл под лёд. *Навсегда*.", pause=0.3),
    dict(id=10, role="narrator", text="На воде осталась только *старая острога*.", pause=0.7),
    dict(id=11, role="narrator", text="Утром мы сидели у печки. Дед молчал.", pause=0.3),
    dict(id=12, role="narrator", text="Но я заметил: между пальцами у него появились… *перепонки*.", pause=0.3),
    dict(id=13, role="ded", text="Федя, налей-ка мне ванну. *Холодную*.", pause=0.5),
    dict(id=14, role="narrator", text="А его левый глаз… *моргнул сбоку*.", pause=0.6),
    dict(id=15, role="narrator", text="Кажется, у озера будет *новый Донный*.", pause=3.6),
]

POLL = (("НАЗВАТЬ ИМЯ", 60, hexc("3d8bff")), ("ЖДАТЬ", 40, hexc("ff8a1f")))

snow = E3.snow
world = E3.world
hole_ice = E3.hole_ice


def poll(ctx, k):
    E4.POLL, old = POLL, E4.POLL
    E4.poll(ctx, k)
    E4.POLL = old


# --------------------------------------------------------------------------- #
# Новые элементы
# --------------------------------------------------------------------------- #
def human_eyes(ctx, k, t, tears=True):
    """Поверх рыбьих глаз Донного — человеческие: белок, карая радужка, веки, слёзы (k 0..1)."""
    if k <= 0:
        return
    for side in (-1, 1):
        cx, cy = side * 150, -70
        ctx.save()
        ctx.arc(cx, cy, 79, 0, 2 * math.pi)
        ctx.clip()
        ctx.set_source_rgba(0.97, 0.95, 0.92, k)
        ctx.paint()
        ctx.set_source_rgba(*hexc("6b4a2e"), k)
        ctx.arc(cx, cy + 8, 32, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(0.05, 0.04, 0.04, k)
        ctx.arc(cx, cy + 8, 13, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.8 * k)
        ctx.arc(cx - 10, cy - 2, 7, 0, 2 * math.pi)
        ctx.fill()
        # тяжёлое верхнее веко (грусть)
        ctx.set_source_rgba(*A.DON_D, k)
        ctx.move_to(cx - 90, cy - 90)
        ctx.line_to(cx + 90, cy - 90)
        ctx.line_to(cx + 90, cy - 20 - side * 10)
        ctx.curve_to(cx + 40, cy - 30, cx - 40, cy - 34, cx - 90, cy - 20 + side * 10)
        ctx.close_path()
        ctx.fill()
        ctx.restore()
        line(ctx, [(cx - 78, cy - 22 + side * 8), (cx, cy - 34), (cx + 78, cy - 22 - side * 8)], (*art.OUT, k), 5,
             seed=5000 + side)
        if tears and k > 0.6:
            kk = (t * 0.6 + (0.5 if side > 0 else 0)) % 1.0
            shape(ctx, ell(cx + side * 20, cy + 70 + 120 * kk, 9, 14), (0.75, 0.9, 1, 0.9 * (1 - kk)), lw=2.5,
                  seed=5002 + side, amp=0.2)


def webbed_hand(ctx, t, k=1.0):
    """Рука прадеда крупно: старческая кожа, между пальцами — полупрозрачные перепонки, синеватые кончики."""
    skin = A.SKIN_D
    shape(ctx, [(-160, 520), (-130, 140), (130, 140), (170, 520)], A.TULUP, seed=5100)        # рукав
    shape(ctx, [(-170, 160), (170, 160), (176, 120), (-176, 120)], A.FUR, seed=5101, lw=4)
    shape(ctx, ell(0, 40, 160, 120), skin, seed=5102, lw=6)
    angs = (-0.55, -0.2, 0.0, 0.2, 0.55)
    xs = (-150, -76, 0, 76, 150)
    tips = []
    for i, (x, a) in enumerate(zip(xs, angs)):
        ctx.save()
        ctx.translate(x, -10)
        ctx.rotate(a + 0.04 * math.sin(t * 1.5 + i))
        ln = 200 if i not in (0, 4) else 160
        tips.append((x + math.sin(a) * ln, -10 - math.cos(a) * ln))
        ctx.restore()
    # перепонки (за пальцами)
    for i in range(4):
        a, b = tips[i], tips[i + 1]
        mid = ((xs[i] + xs[i + 1]) / 2, -40)
        shape(ctx, [(xs[i], -20), (a[0] * 0.55 + xs[i] * 0.45, a[1] * 0.6), mid, (b[0] * 0.55 + xs[i + 1] * 0.45, b[1] * 0.6),
                    (xs[i + 1], -20)], (0.5, 0.62, 0.78, 0.92 * k), (0.2, 0.28, 0.45, k), 4, seed=5110 + i, amp=0.8,
              shade=False)
        for j in range(3):
            line(ctx, [(mid[0], -30), (mid[0] + (j - 1) * 14, -80)], (0.4, 0.5, 0.65, 0.5 * k), 1.5, seed=5120 + i * 3 + j)
    for i, (x, a) in enumerate(zip(xs, angs)):
        ctx.save()
        ctx.translate(x, -10)
        ctx.rotate(a + 0.04 * math.sin(t * 1.5 + i))
        ln = 200 if i not in (0, 4) else 160
        shape(ctx, rrect(-22, -ln, 44, ln + 10, 20), skin, seed=5130 + i, lw=5)
        for kk in (0.35, 0.65):
            line(ctx, [(-12, -ln * kk), (12, -ln * kk)], A.SKIN_D_SH, 2.5, seed=5140 + i)
        shape(ctx, ell(0, -ln + 20, 16, 18), (0.65, 0.75, 0.85), seed=5150 + i, lw=3)       # синеватые ногти
        ctx.restore()
    for i in range(6):        # старческие пятна и вены
        r = random.Random(i)
        shape(ctx, ell(r.uniform(-120, 120), r.uniform(0, 120), r.uniform(6, 12), r.uniform(4, 9)),
              (0.7, 0.5, 0.4, 0.5), None, seed=5160 + i)
    line(ctx, [(-40, 140), (-30, 60), (-50, 0)], (0.45, 0.45, 0.65, 0.6), 3, seed=5170)
    line(ctx, [(40, 140), (50, 70), (36, 10)], (0.45, 0.45, 0.65, 0.6), 3, seed=5171)


def izba(ctx, t):
    """Тёплая изба утром: брёвна, русская печь с огнём, окно с рассветом, стол с самоваром, корыто."""
    sc.logs_wall(ctx, -300, 1020, -300, 1000)
    # окно: рассвет, озеро
    shape(ctx, rect(430, 180, 230, 300), hexc("4a2f1c"), seed=5200)
    g = cairo.LinearGradient(0, 196, 0, 464)
    g.add_color_stop_rgb(0, *hexc("6f7fc0"))
    g.add_color_stop_rgb(0.55, *hexc("f2a37a"))
    g.add_color_stop_rgb(1, *hexc("ffd59a"))
    ctx.set_source(g)
    ctx.rectangle(446, 196, 198, 268)
    ctx.fill()
    shape(ctx, [(446, 400), (520, 380), (600, 396), (644, 384), (644, 464), (446, 464)], hexc("d9def0"), None, seed=5201)
    shape(ctx, ell(560, 430, 26, 7), hexc("1a2040"), None, seed=5202)                    # прорубь вдали
    art.radial_glow(ctx, 560, 300, 160, hexc("ffd59a"), 0.3)
    shape(ctx, rect(538, 196, 12, 268), hexc("4a2f1c"), seed=5203, lw=3)
    shape(ctx, rect(446, 320, 198, 12), hexc("4a2f1c"), seed=5204, lw=3)
    # русская печь с огнём
    shape(ctx, [(-120, 1000), (-120, 360), (250, 360), (250, 1000)], hexc("efe6d6"), seed=5210)
    shape(ctx, [(-140, 360), (270, 360), (270, 320), (-140, 320)], hexc("e2d6c0"), seed=5211)
    for y in range(380, 1000, 60):
        line(ctx, [(-120, y), (250, y)], (0.75, 0.68, 0.58, 0.6), 2, seed=5212 + y)
    shape(ctx, [(20, 840), (20, 700), (60, 660), (150, 660), (190, 700), (190, 840)], hexc("2a1a12"), seed=5220)
    fl = 1 + 0.12 * math.sin(t * 9) + 0.08 * math.sin(t * 15)
    art.radial_glow(ctx, 105, 790, 300 * fl, hexc("ff9a3a"), 0.4)
    for i, (dx, h) in enumerate(((-40, 70), (-10, 100), (20, 80), (45, 60))):
        hh = h * (0.85 + 0.15 * math.sin(t * 11 + i))
        shape(ctx, [(105 + dx - 18, 840), (105 + dx + 18, 840), (105 + dx + 4 * math.sin(t * 7 + i), 840 - hh)],
              hexc("ffb43a"), hexc("c2410c"), 3, seed=5230 + i, amp=0.6)
    for i in range(4):
        shape(ctx, rect(40 + i * 34, 828, 30, 14), hexc("5a3a22"), seed=5240 + i, lw=3)
    # стол с самоваром и пол
    sc.floor(ctx, 1000, 1500)
    shape(ctx, rect(380, 700, 300, 26), hexc("6b4426"), seed=5250)
    shape(ctx, rect(400, 726, 22, 274), hexc("5a3a22"), seed=5251, lw=4)
    shape(ctx, rect(640, 726, 22, 274), hexc("5a3a22"), seed=5252, lw=4)
    shape(ctx, ell(560, 640, 56, 60), hexc("c9a646"), seed=5253)
    shape(ctx, rect(540, 560, 40, 30), hexc("b08a36"), seed=5254, lw=4)
    shape(ctx, [(530, 700), (590, 700), (580, 690), (540, 690)], hexc("8a6a2a"), seed=5255, lw=3)
    for i in range(3):
        k = (t * 0.5 + i / 3) % 1.0
        ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - k))
        ctx.arc(560 + 10 * math.sin(t + i), 556 - 90 * k, 8 + 12 * k, 0, 2 * math.pi)
        ctx.fill()
    # корыто с водой и ледышками
    shape(ctx, [(300, 1180), (700, 1180), (660, 1300), (340, 1300)], hexc("8e9aa3"), seed=5260)
    shape(ctx, ell(500, 1180, 200, 30), hexc("4a6a8a"), seed=5261, lw=4)
    for i in range(3):
        shape(ctx, [(420 + i * 70, 1176), (446 + i * 70, 1168), (452 + i * 70, 1184)], (0.9, 0.96, 1), seed=5262 + i, lw=2)
    art.radial_glow(ctx, 560, 300, 500, hexc("ffcf8a"), 0.12)


# --------------------------------------------------------------------------- #
# Кадры
# --------------------------------------------------------------------------- #
def shot_shore_shout_prep(ctx, T):
    """Федя стоит на берегу в полный рост, вдали в проруби светятся глаза. Плашка опроса."""
    sc.camera(ctx, T.k, 1.0, 1.12, (360, 700), (360, 680))
    world(ctx, T.t, horizon=520, k=T.k)
    hole_ice(ctx, T.t, 470, 700, 110, 34, ripple=True)
    for side in (-1, 1):
        art.radial_glow(ctx, 470 + side * 30, 690, 40, hexc("f4eec0"), 0.7)
    E4.reeds(ctx, T.t, -40, 1300, 8, 420, seed=3)
    ctx.save()
    ctx.translate(250, 720)
    ctx.scale(0.75, 0.75)
    A.fedya_stand(ctx, {"t": T.t, "brows": "worried", "mouth_kind": "line", "look": (1, -0.2), "arms": "down",
                        "blink": T.blink(0.3)})
    ctx.restore()
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.4)
    sc.vignette(ctx, 0.8)
    ctx.identity_matrix()
    end = T.line_start(2)
    if T.t < end:
        poll(ctx, T.t / end)


def shot_shout(ctx, T):
    sc.camera(ctx, T.k, 1.15, 1.25, (360, 640), (360, 620), shake=0.8 if T.lt < 0.6 else 0, t=T.t)
    sc.blurred(ctx, lambda c: E4.shore_near(c, T.t))
    ctx.save()
    ctx.translate(360, 600)
    ctx.scale(2.0, 2.0)
    A.fedya_body(ctx, {"t": T.t, "arms": "up"})
    A.fedya_head(ctx, {"t": T.t, "brows": "angry", "mouth": 1.0, "look": (0, -0.3), "breath": True})
    ctx.restore()
    ui.sound_marks(ctx, 360, 260, min(1.0, T.lt / 1.0), "!!!", 50, ui.RED)
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.3)
    sc.vignette(ctx, 0.75)


def shot_donny(human=0.0, rise=0.0, sink=0.0, red=0.2, hand=False, mouth_role="donny"):
    def fn(ctx, T):
        hk = human if isinstance(human, float) else human(T)
        sk = sink(T) if callable(sink) else sink
        sc.camera(ctx, T.k, 1.0, 1.1, (360, 740), (360, 720))
        world(ctx, T.t, k=T.k, props=False)
        hole_ice(ctx, T.t, 360, 1020, 300, 100, ripple=False)
        ctx.save()
        ctx.rectangle(-300, -300, 1320, 1020 + 300)
        ctx.clip()
        ctx.save()
        ctx.translate(360, 760 + 500 * sk)
        ctx.scale(0.95, 0.95)
        A.donny_face(ctx, {"t": T.t, "jaw": 0.1 + 0.35 * T.env(mouth_role), "look": 0.0})
        human_eyes(ctx, hk, T.t)
        ctx.restore()
        if hand:
            ctx.save()
            ctx.translate(620, 860)
            ctx.scale(0.5, 0.5)
            A.donny_hand(ctx, {"t": T.t})
            ctx.translate(0, -150)
            ctx.scale(0.36, 0.36)
            A.ded_body(ctx, {"t": T.t, "dangle": True})
            A.ded_head(ctx, {"t": T.t, "wet": True, "brows": "worried", "look": (-1, 0)})
            ctx.restore()
        ctx.restore()
        shape(ctx, [(60, 1010), (660, 1010), (650, 1080), (70, 1080)], hexc("070d1e"), None, seed=5300)
        sc.ripples(ctx, T.t, 160, 1030, 400, 6 + int(10 * sk), seed=4, color=(0.6, 0.7, 0.9))
        if sk > 0:
            for i in range(10):
                k = (T.t * 1.2 + i / 10) % 1.0
                ctx.set_source_rgba(0.85, 0.92, 1, 0.8 * (1 - k))
                ctx.set_line_width(2.5)
                ctx.arc(200 + i * 34, 1030 - 40 * k, 6 + 12 * k, 0, 2 * math.pi)
                ctx.stroke()
        snow(ctx, T.t, 0.6)
        sc.grade(ctx, "cold", 0.35)
        if red:
            sc.grade(ctx, "red", red)
        sc.vignette(ctx, 0.85)
    return fn


def shot_hand_open(ctx, T):
    """Рука медленно разжимается: пальцы расходятся, дед соскальзывает."""
    sc.camera(ctx, T.k, 1.0, 1.1, (360, 640), (360, 660))
    world(ctx, T.t, k=T.k, props=False)
    hole_ice(ctx, T.t, 360, 1050, 260, 90, ripple=True)
    o = sc.ease(T.k * 1.3)
    ctx.save()
    ctx.rectangle(-300, -300, 1320, 1050 + 300)
    ctx.clip()
    ctx.save()
    ctx.translate(360, 560)
    ctx.scale(1.25, 1.25)
    A.donny_hand(ctx, {"t": T.t})
    ctx.save()
    ctx.translate(0, -150 + 200 * o * o)
    ctx.rotate(0.4 * o)
    ctx.scale(0.36, 0.36)
    A.ded_body(ctx, {"t": T.t, "dangle": True, "arms": "up"})
    A.ded_head(ctx, {"t": T.t, "wet": True, "brows": "worried", "mouth_kind": "O", "look": (0, 1)})
    ctx.restore()
    for i, x in enumerate((-90, -30, 30, 90)):          # пальцы поднимаются и раскрываются
        ctx.save()
        ctx.translate(x, 60)
        ctx.rotate((i - 1.5) * 0.35 * o)
        ctx.translate(0, -100 * o)
        shape(ctx, rrect(-22, -100, 44, 120, 20), A.DON, seed=5310 + i, lw=5)
        shape(ctx, [(-12, -100), (12, -100), (0, -130)], hexc("2e333d"), seed=5315 + i, lw=3)
        ctx.restore()
    ctx.restore()
    ctx.restore()
    snow(ctx, T.t, 0.6)
    sc.grade(ctx, "cold", 0.4)
    sc.vignette(ctx, 0.85)


def shot_ded_fell(ctx, T):
    """Дед лежит на льду у проруби, мокрый, кашляет; Федя подползает."""
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 760), (360, 740))
    world(ctx, T.t, k=T.k)
    hole_ice(ctx, T.t, 520, 760, 170, 56)
    ctx.save()
    ctx.translate(330, 880)
    ctx.scale(0.6, 0.6)
    A.crawler(ctx, {"t": T.t, "crawl": 0.0, "brows": "worried", "mouth_kind": "O", "look": (0.4, -0.2), "wet": True,
                    "blink": T.blink(0.7)}, "ded")
    ctx.restore()
    ctx.save()
    ctx.translate(170, 1060)
    ctx.scale(0.55, 0.55)
    A.crawler(ctx, {"t": T.t, "phase": 1.0, "brows": "worried", "mouth_kind": "O", "tears": True, "look": (1, -0.4),
                    "blink": T.blink(0.3)}, "fedya")
    ctx.restore()
    art.drops(ctx, T.t, 360, 840, n=6, spread=120, speed=260, fall=80, seed=7)
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.4)
    sc.vignette(ctx, 0.8)


def shot_ded_close_wet(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 680), (360, 650))
    sc.blurred(ctx, lambda c: world(c, T.t))
    shape(ctx, [(-100, 920), (820, 900), (820, 1400), (-100, 1400)], E3.ICE_SNOW, seed=5320, lw=6)
    E3.prone_front(ctx, T, "ded", 360, 600, 1.9, mouth=T.env("ded"), brows="worried", look=(0.2, -0.6),
                   wet=True, blink=T.blink(0.8))
    for side in (-1, 1):          # слёзы
        kk = (T.t * 0.6 + (0.5 if side > 0 else 0)) % 1.0
        shape(ctx, ell(360 + side * 70, 610 + 120 * kk, 10, 14), (0.75, 0.9, 1, 0.9 * (1 - kk)), lw=2.5, seed=5325 + side)
    snow(ctx, T.t, 0.6)
    sc.grade(ctx, "cold", 0.35)
    sc.vignette(ctx, 0.75)


def shot_fork_floats(ctx, T):
    sc.camera(ctx, T.k, 1.2, 1.35, (360, 900), (360, 880))
    world(ctx, T.t, props=False)
    hole_ice(ctx, T.t, 360, 900, 280, 96)
    ctx.save()
    ctx.translate(360 + 20 * math.sin(T.t * 0.6), 900)
    ctx.rotate(0.2 + 0.08 * math.sin(T.t * 1.3))
    shape(ctx, rect(-200, -8, 360, 16), hexc("7a5a34"), seed=5330, lw=4)
    for kk in (-1, 0, 1):
        line(ctx, [(160, kk * 12), (210, kk * 18)], hexc("8d939b"), 6, seed=5331 + kk)
    ctx.restore()
    for i in range(3):
        k = (T.t * 0.5 + i / 3) % 1.0
        ctx.set_source_rgba(0.85, 0.92, 1, 0.6 * (1 - k))
        ctx.set_line_width(2)
        ctx.save()
        ctx.translate(360, 900)
        ctx.scale(1, 0.3)
        ctx.arc(0, 0, 60 + 220 * k, 0, 2 * math.pi)
        ctx.restore()
        ctx.stroke()
    # первый свет рассвета
    g = cairo.LinearGradient(0, 0, 0, 700)
    g.add_color_stop_rgba(0, 1, 0.7, 0.5, 0.0)
    g.add_color_stop_rgba(1, 1, 0.7, 0.5, 0.18 * T.k)
    ctx.set_source(g)
    ctx.rectangle(-300, -300, 1320, 1000)
    ctx.fill()
    snow(ctx, T.t, 0.5)
    sc.grade(ctx, "night", 0.35)
    sc.vignette(ctx, 0.85)


def shot_izba(ctx, T):
    """Утро в избе: дед у печки, укутан, Федя рядом с кружкой."""
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 680), (330, 680))
    izba(ctx, T.t)
    ctx.save()
    ctx.translate(250, 560)
    ctx.scale(0.62, 0.62)
    A.ded_stand(ctx, {"t": T.t, "brows": "neutral", "look": (0.4, 0.4), "blink": T.blink(0.8), "beard": 0.9})
    ctx.restore()
    ctx.save()
    ctx.translate(470, 760)
    ctx.scale(0.52, 0.52)
    A.fedya_stand(ctx, {"t": T.t, "brows": "worried", "look": (-1, 0), "blink": T.blink(0.3), "frost": 0.0})
    ctx.restore()
    sc.grade(ctx, "warm", 0.7)
    sc.vignette(ctx, 0.6)


def shot_hand_macro(ctx, T):
    sc.camera(ctx, T.k, 1.15, 1.0, (360, 640), (360, 620))
    sc.blurred(ctx, lambda c: izba(c, T.t))
    ctx.save()
    ctx.translate(360, 700)
    ctx.scale(1.3, 1.3)
    webbed_hand(ctx, T.t, sc.ease(T.k * 1.5))
    ctx.restore()
    sc.grade(ctx, "warm", 0.5)
    sc.vignette(ctx, 0.75)


def shot_ded_bath(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 660), (360, 640))
    sc.blurred(ctx, lambda c: izba(c, T.t))
    ctx.save()
    ctx.translate(360, 560)
    ctx.scale(1.8, 1.8)
    A.ded_body(ctx, {"t": T.t})
    A.ded_head(ctx, {"t": T.t, "mouth": T.env("ded"), "brows": "neutral", "look": (0, 0.2), "blink": T.blink(0.6),
                     "breath": False})
    ctx.restore()
    # жабры-щёлочки на шее — едва заметно
    for k in range(3):
        line(ctx, [(300 + k * 18, 790), (290 + k * 18, 820)], (0.5, 0.3, 0.4, 0.6), 3, seed=5350 + k)
    sc.grade(ctx, "warm", 0.5)
    sc.grade(ctx, "cold", 0.2)
    sc.vignette(ctx, 0.75)


def shot_eye_blink(ctx, T):
    """Сверхкрупно левый глаз деда (бельмо): мутная перепонка проезжает сбоку."""
    sc.camera(ctx, T.k, 1.0, 1.06, (360, 640), (360, 640))
    sc.blurred(ctx, lambda c: izba(c, T.t))
    ctx.save()
    ctx.translate(360 + 38 * 4.2, 600 + 6 * 4.2)
    ctx.scale(4.2, 4.2)
    A.ded_head(ctx, {"t": T.t, "brows": "neutral", "look": (0, 0), "blink": 0.0, "breath": False})
    # перепонка
    b = max(0.0, 1 - abs((T.k - 0.55) / 0.18))
    ctx.save()
    ctx.arc(-38, -6, 21, 0, 2 * math.pi)
    ctx.clip()
    w = 44 * b
    shape(ctx, rect(-38 + 22 - w, -30, w, 50), (0.75, 0.8, 0.86, 0.95), None, seed=5360)
    for k in range(3):
        line(ctx, [(-38 + 22 - w * (0.3 + 0.25 * k), -26), (-38 + 22 - w * (0.3 + 0.25 * k), 16)],
             (0.55, 0.62, 0.7, 0.7), 1.2, seed=5361 + k)
    ctx.restore()
    ctx.restore()
    sc.grade(ctx, "cold", 0.4)
    sc.grade(ctx, "red", 0.3 * b)
    sc.vignette(ctx, 0.85)


def shot_window_lake(ctx, T):
    """Из окна: утреннее озеро, прорубь затянулась льдом… и снизу в лёд — два светящихся глаза."""
    sc.camera(ctx, T.k, 1.0, 1.15, (360, 640), (360, 680))
    g = cairo.LinearGradient(0, -200, 0, 700)
    g.add_color_stop_rgb(0, *hexc("6f7fc0"))
    g.add_color_stop_rgb(0.6, *hexc("f2a37a"))
    g.add_color_stop_rgb(1, *hexc("ffd59a"))
    ctx.set_source(g)
    ctx.rectangle(-300, -300, 1320, 1000)
    ctx.fill()
    A.shore_alive(ctx, T.t, 560, warm=0.3)
    A.ice_alive(ctx, T.t, 580, moon_x=360)
    shape(ctx, ell(360, 900, 120, 36), (0.45, 0.55, 0.8, 0.6), None, seed=5370)
    for side in (-1, 1):
        a = sc.ease((T.k - 0.4) / 0.4)
        art.radial_glow(ctx, 360 + side * 30, 900, 40, hexc("f4eec0"), 0.7 * a)
        shape(ctx, ell(360 + side * 30, 900, 8, 8), (0.96, 0.94, 0.75, a), None, seed=5371 + side)
    # рама окна поверх
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.rectangle(-300, -300, 1320, 1900)
    ctx.rectangle(80, 120, 560, 1000)
    ctx.set_source_rgb(*hexc("4a2f1c"))
    ctx.fill()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    shape(ctx, rect(350, 120, 20, 1000), hexc("4a2f1c"), seed=5375, lw=4)
    shape(ctx, rect(80, 560, 560, 20), hexc("4a2f1c"), seed=5376, lw=4)
    sc.vignette(ctx, 0.8)


def shot_end(ctx, T):
    """Финальная карточка: «КОНЕЦ?» и вопрос в комментарии."""
    g = cairo.LinearGradient(0, 0, 0, 1280)
    g.add_color_stop_rgb(0, *hexc("0a0f26"))
    g.add_color_stop_rgb(1, *hexc("1c1030"))
    ctx.set_source(g)
    ctx.paint()
    a = sc.ease(T.lt * 1.5)
    for side in (-1, 1):
        art.radial_glow(ctx, 360 + side * 60, 360, 70, hexc("f4eec0"), 0.6 * a * (0.7 + 0.3 * math.sin(T.t * 2)))
        shape(ctx, ell(360 + side * 60, 360, 14, 14), (0.96, 0.94, 0.75, a), None, seed=5380 + side)
    ui.text_c(ctx, "КОНЕЦ?", 360, 520, ui.WHITE, 110, ui.FONT, outline=12, alpha=a)
    ui.text_c(ctx, "Что будет с дедом?", 360, 610, hexc("FFD36B"), 40, ui.FONT, outline=8, alpha=a)
    kb = sc.ease(T.lt * 1.5 - 0.6)
    ui.rounded(ctx, 360 - 250, 670, 500, 80, 40)
    ctx.set_source_rgba(*ui.RED, kb)
    ctx.fill()
    ui.text_c(ctx, "ПИШИ В КОММЕНТАРИЯХ", 360, 722, ui.WHITE, 30, ui.FONT, alpha=kb, shadow=False)
    snow(ctx, T.t, 0.5)


SHOTS = [
    (1, 0.0, shot_shore_shout_prep),
    (2, 0.0, shot_shout, "cut"),
    (3, 0.0, shot_donny(human=lambda T: sc.ease((T.t - T.line_start(3) - 0.5 * T.line_dur(3)) / (0.5 * T.line_dur(3))),
                        red=0.25)),
    (4, 0.0, shot_donny(human=1.0, red=0.0, hand=True)),
    (5, 0.0, shot_hand_open),
    (6, 0.0, shot_ded_fell),
    (7, 0.0, shot_ded_close_wet),
    (8, 0.0, shot_donny(human=1.0, red=0.0)),
    (9, 0.0, shot_donny(human=1.0, red=0.0, sink=lambda T: sc.ease(T.k))),
    (10, 0.0, shot_fork_floats),
    (11, 0.0, shot_izba),
    (12, 0.0, shot_izba),
    (12, 0.45, shot_hand_macro, "cut"),
    (13, 0.0, shot_ded_bath),
    (14, 0.0, shot_eye_blink, "cut"),
    (15, 0.0, shot_window_lake),
    (15, 1.0, shot_end),
]

SFX = [
    (2, 0.0, "boom", 0.7),
    (3, 0.3, "creak", 0.6),
    (5, 0.2, "creak", 0.5),
    (6, 0.1, "thud", 1.0), (6, 0.2, "crack", 0.6),
    (9, 0.3, "splash", 0.7),
    (10, 0.5, "drip", 0.5), (10, 1.5, "drip", 0.5),
    (12, "word:6", "boom", 0.5),
    (14, 0.2, "boom", 0.7),
    (15, "end", "boom", 0.6),
]

MARKS = {}

BEDS = {
    "wind": [(1, 0.6), (4, 0.4), (9, 0.5), (11, 0.08), (14, 0.15), (15, 0.35)],
    "drone": (12, 0.7),
    "heartbeat": (14, 0.8),
}


def clock(T):
    s11 = T.line_start(11)
    if T.t < s11:
        sec = 3 * 3600 + 60 + 38 + int(T.t)
        glitch = 0
    else:
        sec = 7 * 3600 + 14 * 60 + int(T.t - s11)
        glitch = 1 if T.t - s11 < 0.3 else 0
    sec %= 24 * 3600
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}", glitch


def overlays(ctx, T):
    pass
