"""
Серия 3. «Подо льдом» (сюжет и текст — автора канала).

Герой: Федя, 11 лет: пухлый, круглые очки, синяя вязаная шапка с помпоном, жёлтый шарф, зелёный пуховик.
Наставник: прадед-рыбак: длинная белая борода, тулуп с белым воротником, ушанка, красный нос.
Монстр: Донный — огромный бледный, рыбьи глаза без век (моргает мутной перепонкой), усы как у сома,
        пасть с сотнями зубов-игл, серые руки с перепонками. Идёт на звук шагов, стучит снизу в лёд.
Место: замёрзшее озеро ночью. Тёплое — огни деревни на далёком берегу, холодное — лёд и чёрная вода.
Озвучка: ElevenLabs (eleven_v4), файлы voice/episode03/NN.mp3:
  Федя — «Vladislav Pro» + [childlike voice] и лёгкое повышение тона,
  прадед — «Alexei – Gravelly, Measured», Донный — «Владимир – Низкий & Глубокий» + понижение и «бульканье».
"""
from __future__ import annotations

import math
import random

import cairo

import art
import scenes as sc
import ui
from art import hexc, shape, line, ell, rect, rrect

TITLE = "Подо льдом — часть 1"

ROLES = {
    "narrator": {
        "color": ui.WHITE,
        "voices": [{"engine": "silent", "voice": "-", "cps": 14}],
        "fx": "asetrate=44100*1.06,aresample=48000,atempo=0.95,highpass=f=100,"
              "acompressor=threshold=-20dB:ratio=3:attack=5:release=80",
    },
    "ded": {
        "color": hexc("F29AD0"),
        "voices": [{"engine": "silent", "voice": "-", "cps": 12}],
        "fx": "highpass=f=70,acompressor=threshold=-22dB:ratio=3",
    },
    "donny": {
        "color": ui.BLUE,
        "voices": [{"engine": "silent", "voice": "-", "cps": 9}],
        "fx": "asetrate=44100*0.8,aresample=48000,atempo=1.12,vibrato=f=7:d=0.25,"
              "aecho=0.8:0.7:90|180:0.4|0.25,lowpass=f=2800,volume=1.6",
    },
}

LINES = [
    dict(id=1, role="narrator", text="Прадед резко повалил меня на лёд.", pause=0.2),
    dict(id=2, role="ded", text="Замри. *Не топай*.", pause=0.3),
    dict(id=3, role="narrator", text="Что там?", pause=0.3),
    dict(id=4, role="narrator", text="Он смахнул снег. Подо льдом был *глаз*. Размером с колесо. И он *моргнул*.", pause=0.35),
    dict(id=5, role="ded", text="Это *Донный*. Слышит шаг — ломает лёд и *утаскивает*.", pause=1.15),
    dict(id=6, role="ded", text="Ползи. *Не вставай*. *Не кричи*.", pause=0.3),
    dict(id=7, role="narrator", text="До берега полкилометра.", pause=0.6),
    dict(id=8, role="narrator", text="Деда, он *плывёт за нами*!", pause=0.25),
    dict(id=9, role="ded", text="Не смотри *вниз*.", pause=0.5),
    dict(id=10, role="narrator", text="Я посмотрел.", pause=0.35),
    dict(id=11, role="narrator", text="Прямо подо мной раскрылась *пасть*. В ней сотни зубов, как *иглы*.", pause=0.6),
    dict(id=12, role="narrator", text="Трещина побежала *к деду*.", pause=0.2),
    dict(id=13, role="ded", text="А-а-а!", pause=0.7),
    dict(id=14, role="narrator", text="Тишина. В проруби качалась только *его шапка*.", pause=0.4),
    dict(id=15, role="narrator", text="Из воды высунулась огромная серая *рука*. Она держала деда.", pause=0.3),
    dict(id=16, role="donny", text="*То-о-опни*… Топни, и я *отпущу старика*.", pause=0.35),
    dict(id=17, role="ded", text="Не смей! *Ползи*!", pause=0.5),
    dict(id=18, role="narrator", text="*Топнуть* или *ползти*? Решай.", pause=3.0),
]

RULES = [
    ("НЕ ТОПАЙ.", False),
    ("НЕ ВСТАВАЙ — ПОЛЗИ.", False),
    ("НЕ КРИЧИ.", False),
    ("НЕ СМОТРИ ВНИЗ.", True),
]
RULES_SHORT = [("Не топай", False), ("Не вставай — ползи", False), ("Не кричи", False), ("Не смотри вниз", False)]


# --------------------------------------------------------------------------- #
# Графика: детальные герои, монстр и живая природа — в art3.py
# --------------------------------------------------------------------------- #
import art3 as A

art.BOIL["every"] = 10      # контур «дышит» спокойно, без дрожания
art.SHADE["on"] = True      # объём: тень и холодный лунный контровой свет на фигурах
XFADE = 0.3                 # плавный наплыв между кадрами
# сведение: голоса выровнены и громче, фон и эффекты тише, общая громкость -14 LUFS
MIX = {"bed": 0.3, "fx": 0.42, "duck": 0.75, "lufs": -14, "level_lines": True}

ICE_SNOW = hexc("d6dcef")
WATER = hexc("0b1630")


def snow(ctx, t, density=1.0, alpha=0.85, area=(0, 0, 720, 1280), speed=80, seed=0):
    A.snow_layers(ctx, t, density, area)


def world(ctx, t, horizon=560, k=0.0, props=True):
    """Общий фон с параллаксом: небо, берег с деревней, лёд с позёмкой, палатки и рыбаки."""
    ctx.save()
    ctx.translate(-18 * k, -6 * k)
    A.sky_alive(ctx, t)
    A.shooting_star(ctx, t)
    ctx.restore()
    ctx.save()
    ctx.translate(-10 * k, 0)
    A.shore_alive(ctx, t, horizon)
    ctx.restore()
    A.ice_alive(ctx, t, horizon + 20)
    if props:
        A.fishing_hut(ctx, 110, horizon + 70, 0.42, t, seed=1)
        A.fishing_hut(ctx, 640, horizon + 56, 0.32, t, seed=2, color=hexc("3f6e8c"))
        A.fisherman_far(ctx, 470, horizon + 52, 0.3, t)
        A.footprints(ctx, [(60 + i * 26, horizon + 600 - i * 36 + 6 * math.sin(i)) for i in range(14)], 0.9 + 0.0, 0.3)


def hole_ice(ctx, t, cx=360, cy=1000, rx=230, ry=80, ripple=True):
    """Прорубь: рваный край, толщина льда, чёрная вода с бликом."""
    pts = [(cx + rx * math.cos(a) * (1 + 0.12 * math.sin(a * 5)), cy + ry * math.sin(a) * (1 + 0.1 * math.cos(a * 4)))
           for a in [i / 36 * 2 * math.pi for i in range(36)]]
    shape(ctx, [(x, y + 18) for x, y in pts], hexc("8fb2dc"), None, seed=1679, amp=2.5)        # толща льда
    shape(ctx, pts, hexc("060b1a"), (0.85, 0.9, 1.0), 6, seed=1680, amp=2.5)
    g = cairo.LinearGradient(cx - rx, cy, cx + rx, cy)
    g.add_color_stop_rgba(0, 1, 1, 1, 0)
    g.add_color_stop_rgba(0.5, 0.7, 0.8, 1, 0.12)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry * 0.4)
    ctx.arc(0, 0, 0.8, 0, 2 * math.pi)
    ctx.restore()
    ctx.fill()
    for i in range(7):            # осколки льда по краю
        ang = i / 7 * 2 * math.pi + 0.3
        x, y = cx + rx * 1.05 * math.cos(ang), cy + ry * 1.1 * math.sin(ang)
        shape(ctx, [(x - 16, y), (x + 4, y - 10), (x + 18, y + 4), (x - 2, y + 10)], (0.85, 0.92, 1), seed=1690 + i, lw=3)
    if ripple:
        sc.ripples(ctx, t, cx - rx * 0.6, cy, rx * 1.2, 5, seed=8, color=(0.6, 0.7, 0.9))


def ice_top(ctx, t, under=None, snow_cover=1.0, clear=None, cracks=(), bubbles=True, tint=0.45):
    """Лёд сверху: вода, взвесь и лучи, затем толща льда с пузырьками, трещины, снег."""
    art.plain_rect(ctx, -300, -300, 1320, 1900, WATER)
    A.light_rays(ctx, t, 360, -200, 6, 1600, 0.08)
    if under:
        under(ctx)
    A.underwater_life(ctx, t, (-200, -200, 1120, 1700))
    ctx.set_source_rgba(0.62, 0.74, 0.92, tint)
    ctx.rectangle(-300, -300, 1320, 1900)
    ctx.fill()
    if bubbles:
        rnd = random.Random(5)
        for i in range(90):
            x, y, r = rnd.uniform(0, 720), rnd.uniform(0, 1280), rnd.uniform(2, 8)
            ctx.set_source_rgba(1, 1, 1, rnd.uniform(0.25, 0.6))
            ctx.arc(x, y, r, 0, 2 * math.pi)
            ctx.fill()
            ctx.set_source_rgba(0.4, 0.5, 0.7, 0.3)
            ctx.set_line_width(1)
            ctx.arc(x, y, r, 0, 2 * math.pi)
            ctx.stroke()
    for k in range(6):          # старые «белые» трещины во льду
        r = random.Random(k + 40)
        x0, y0 = r.uniform(0, 720), r.uniform(0, 1280)
        line(ctx, [(x0, y0), (x0 + r.uniform(-120, 120), y0 + r.uniform(-80, 80)),
                   (x0 + r.uniform(-200, 200), y0 + r.uniform(-140, 140))], (0.9, 0.95, 1, 0.35), 2, seed=1625 + k)
    for i, pts in enumerate(cracks):
        line(ctx, pts, (0.95, 0.98, 1.0, 0.95), 5, seed=1630 + i, amp=1.2)
        line(ctx, pts, (0.3, 0.4, 0.6, 0.5), 1.5, seed=1640 + i, amp=1.2)
        for j in range(1, len(pts) - 1):                  # ответвления
            x, y = pts[j]
            line(ctx, [(x, y), (x + 40 * math.cos(j * 2.3), y + 30 * math.sin(j * 1.7))], (0.95, 0.98, 1, 0.7), 2.5,
                 seed=1650 + i * 10 + j)
    if snow_cover > 0:
        ctx.save()
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        ctx.rectangle(-300, -300, 1320, 1900)
        if clear:
            cx, cy, r = clear
            pts = art._jitter(art._resample(ell(cx, cy, r, r * 0.9, n=40), True), True, 9, 6)
            art.path_smooth(ctx, pts, True)
        ctx.set_source_rgba(*ICE_SNOW, snow_cover)
        ctx.fill()
        ctx.restore()
        # фактура снега: тени-волны
        rnd = random.Random(12)
        for i in range(14):
            x, y = rnd.uniform(-50, 770), rnd.uniform(0, 1280)
            if clear and math.hypot(x - clear[0], y - clear[1]) < clear[2] + 40:
                continue
            line(ctx, [(x - 60, y), (x, y - 8), (x + 60, y)], (0.6, 0.65, 0.85, 0.35 * snow_cover), 4, seed=1660 + i)
        if clear:
            cx, cy, r = clear
            shape(ctx, ell(cx, cy, r, r * 0.9, n=40), None, (0.7, 0.76, 0.93), 8, seed=9, amp=6)


def cross_section(ctx, t, mon_x=360, mon_y=820, mon_s=1.0, figs=(250, 420), crack=0.0, crawl=1.0):
    """Разрез: живое небо, тонкий лёд с двумя ползущими, под ним — Донный в чёрной воде."""
    A.sky_alive(ctx, t)
    A.shore_alive(ctx, t, 330)
    g = cairo.LinearGradient(0, 380, 0, 1300)
    g.add_color_stop_rgb(0, *hexc("16305a"))
    g.add_color_stop_rgb(0.5, *hexc("0a1530"))
    g.add_color_stop_rgb(1, *hexc("03060d"))
    ctx.set_source(g)
    ctx.rectangle(-300, 380, 1320, 1200)
    ctx.fill()
    A.light_rays(ctx, t, figs[0] + 60, 390, 4, 600, 0.07)
    # водоросли со дна
    for i in range(9):
        x = -40 + i * 95
        sway = 18 * math.sin(t * 0.9 + i)
        line(ctx, [(x, 1300), (x + sway, 1180), (x - sway, 1060), (x + sway * 0.5, 980 + 20 * (i % 3))],
             hexc("1f3a2c"), 10, seed=1700 + i)
    A.underwater_life(ctx, t)
    ctx.save()
    ctx.translate(mon_x, mon_y)
    ctx.scale(mon_s, mon_s)
    A.donny_side(ctx, {"t": t})
    ctx.restore()
    # лёд: толща, снег сверху, сосульки снизу
    shape(ctx, rect(-200, 356, 1120, 40), (0.78, 0.86, 0.98, 0.85), seed=1656, lw=4)
    shape(ctx, rect(-200, 340, 1120, 20), ICE_SNOW, seed=1657, lw=3)
    for i in range(18):
        x = -180 + i * 62
        shape(ctx, [(x - 6, 396), (x + 6, 396), (x, 396 + 14 + 8 * (i % 3))], (0.8, 0.9, 1, 0.8), lw=2, seed=1710 + i, amp=0.2)
    if crack > 0:
        line(ctx, [(figs[0], 396), (figs[0] + (figs[1] - figs[0]) * crack * 0.5, 368),
                   (figs[0] + (figs[1] - figs[0]) * crack, 390)], (1, 1, 1), 4, seed=1658)
    for i, x in enumerate(figs):     # двое ползут по льду (сбоку, мелко)
        ctx.save()
        ctx.translate(x, 300)
        ctx.scale(0.17, 0.17)
        A.crawler(ctx, {"t": t, "phase": i * 1.5, "crawl": crawl, "brows": "worried", "breath": False},
                  "fedya" if i == 0 else "ded")
        ctx.restore()
    A.snow_layers(ctx, t, 0.6, (0, 0, 720, 360))


def prone_front(ctx, T, who, x, y, s, **st):
    """Лёжа на льду, камера низко впереди: голова, плечи, руки-варежки и спина в перспективе с ногами."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    kid = who == "fedya"
    coat = A.JACKET if kid else A.TULUP
    # спина и плечи горбом за головой (лежит на животе, камера у самого льда)
    shape(ctx, ell(0, 10, 190, 120), coat, seed=1722)
    if kid:
        for y0 in (-40, 0):
            line(ctx, [(-160, y0 + 20), (0, y0), (160, y0 + 20)], A.JACKET_D, 3.5, seed=1723 + y0)
    else:
        shape(ctx, ell(0, -60, 150, 40, a0=math.pi, a1=2 * math.pi, n=20), A.FUR, seed=1725, lw=3.5)
    st.setdefault("t", T.t)
    st.setdefault("blink", T.blink(0.4))
    for side in (-1, 1):
        shape(ctx, [(side * 100, 40), (side * 170, 70), (side * 170, 110), (side * 90, 100)], coat, seed=1726 + side)
        A.mitten(ctx, side * 190, 96, 1.0, side * 1.2, A.MITT_F if kid else A.MITT_D, pattern=kid, seed=90 + side)
    if kid:
        A.fedya_head(ctx, st)
    else:
        A.ded_head(ctx, {**st, "beard": 0.7})
    ctx.restore()


# --------------------------------------------------------------------------- #
# Кадры
# --------------------------------------------------------------------------- #
def shot_establish(ctx, T):
    """Стоят у лунки: Федя смотрит на поплавок, прадед вдруг бросается к нему."""
    sc.camera(ctx, T.k, 1.0, 1.12, (360, 700), (380, 720))
    world(ctx, T.t, k=T.k)
    A.sled(ctx, 600, 960, 0.8, T.t)
    fishing_gear(ctx, 420, 880, 0.9)
    lunge = sc.ease((T.k - 0.55) / 0.45)
    ctx.save()
    ctx.translate(250, 620)
    ctx.scale(0.62, 0.62)
    ctx.rotate(-0.35 * lunge)
    A.fedya_stand(ctx, {"t": T.t, "brows": "neutral" if lunge < 0.2 else "worried", "mouth_kind": "O" if lunge > 0.2 else "line",
                        "look": (1, 0.6), "arms": "fwd", "blink": T.blink(0.3)})
    ctx.restore()
    ctx.save()
    ctx.translate(540 - 160 * lunge, 560 + 40 * lunge)
    ctx.scale(0.62, 0.62)
    ctx.rotate(-0.6 * lunge)
    A.ded_stand(ctx, {"t": T.t, "brows": "angry", "look": (-1, 0.4), "arms": "up" if lunge > 0.1 else "down",
                      "mouth_kind": "O" if lunge > 0.1 else "line", "blink": T.blink(0.8)})
    ctx.restore()
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.4)
    sc.vignette(ctx, 0.7)


def shot_tackle(ctx, T):
    """Повалил на лёд: оба лежат, рука прадеда на спине Феди, взлетает снег."""
    sc.camera(ctx, T.k, 1.25, 1.1, (360, 760), (360, 740), shake=0.9 if T.lt < 0.45 else 0, t=T.t)
    world(ctx, T.t, k=T.k)
    A.sled(ctx, 140, 700, 0.6, T.t)
    fishing_gear(ctx, 600, 680, 0.7)
    ctx.save()
    ctx.translate(380, 800)
    ctx.scale(0.62, 0.62)
    A.crawler(ctx, {"t": T.t, "crawl": 0.0, "brows": "worried", "mouth_kind": "O", "wide": 1.15, "look": (0.4, -0.5),
                    "blink": T.blink(0.3)}, "fedya")
    ctx.restore()
    ctx.save()
    ctx.translate(520, 700)
    ctx.scale(0.55, 0.55)
    A.crawler(ctx, {"t": T.t, "crawl": 0.0, "brows": "angry", "look": (-1, 0.2), "blink": T.blink(0.8)}, "ded")
    ctx.restore()
    shape(ctx, [(420, 760), (390, 790), (330, 840), (350, 810)], A.TULUP, seed=1730)
    A.mitten(ctx, 330, 836, 0.7, 0.4, A.MITT_D, pattern=False, seed=95)
    k = min(1.0, T.lt / 0.9)
    rnd = random.Random(2)
    for i in range(30):          # взметнувшийся снег
        ang = rnd.uniform(-math.pi, 0)
        sp = rnd.uniform(60, 240)
        ctx.set_source_rgba(1, 1, 1, 0.8 * (1 - k))
        ctx.arc(380 + math.cos(ang) * sp * k, 860 + math.sin(ang) * sp * k + 140 * k * k, 4 + rnd.uniform(0, 5), 0, 2 * math.pi)
        ctx.fill()
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.4)
    sc.vignette(ctx, 0.75)


def fishing_gear(ctx, x, y, s=1.0):
    """Лунка, ящик рыбака, удочка с кивком, пешня."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    shape(ctx, ell(0, 0, 76, 24), hexc("6f88b8"), seed=1619)
    shape(ctx, ell(0, -4, 64, 18), hexc("0b1630"), seed=1620)
    shape(ctx, rrect(120, -100, 130, 100, 10), hexc("c8c3b4"), seed=1621)
    shape(ctx, rect(120, -112, 130, 18), hexc("8a8576"), seed=1622, lw=4)
    line(ctx, [(140, -112), (185, -150), (230, -112)], hexc("3a3a3a"), 4, seed=1623)          # ручка-ремень
    line(ctx, [(40, -10), (-30, -150)], hexc("2b2b2b"), 6, seed=1624)
    line(ctx, [(-30, -150), (-4, -4)], (0.9, 0.9, 0.95), 2, seed=1625)
    shape(ctx, ell(-30, -154, 8, 8, n=10), hexc("e0453a"), seed=1626, lw=2.5)
    line(ctx, [(-160, 40), (-120, -200)], hexc("6b4a2e"), 9, seed=1627)                       # пешня
    shape(ctx, [(-166, 40), (-150, 40), (-160, 80)], hexc("8d8f96"), seed=1628, lw=3)
    ctx.restore()


def shot_fedya_close(mood="O", red=0.0, look=(0.6, -0.3), tears=False):
    def fn(ctx, T):
        sc.camera(ctx, T.k, 1.0, 1.1, (360, 680), (360, 650))
        sc.blurred(ctx, lambda c: world(c, T.t))
        shape(ctx, [(-100, 900), (820, 880), (820, 1400), (-100, 1400)], ICE_SNOW, seed=1710, lw=6)
        A.drift(ctx, T.t, 900, 0.5)
        prone_front(ctx, T, "fedya", 360, 640, 2.0, mouth_kind=mood, brows="worried", wide=1.15, look=look,
                    frost=0.3, sweat=red > 0, tears=tears)
        snow(ctx, T.t, 0.6)
        sc.grade(ctx, "cold", 0.35)
        if red:
            sc.grade(ctx, "red", red * sc.ease(T.k * 2))
        sc.vignette(ctx, 0.8)
    return fn


def shot_ded_close(panel=False):
    def fn(ctx, T):
        sc.camera(ctx, T.k, 1.0, 1.08, (360, 680), (360, 650))
        sc.blurred(ctx, lambda c: world(c, T.t))
        shape(ctx, [(-100, 920), (820, 900), (820, 1400), (-100, 1400)], ICE_SNOW, seed=1720, lw=6)
        A.drift(ctx, T.t, 920, 0.5)
        prone_front(ctx, T, "ded", 360, 600, 1.9, mouth=T.env("ded"), brows="angry", blink=T.blink(0.8),
                    look=(0.2, 0.3), shh=T.lt < 1.2 and not panel)
        snow(ctx, T.t, 0.6)
        sc.grade(ctx, "cold", 0.35)
        sc.vignette(ctx, 0.75)
        if panel:
            ctx.identity_matrix()
            ui.rules_panel(ctx, RULES_SHORT, highlight=(3,), title="ПРАВИЛА ПРАДЕДА", y=150, a=sc.ease(T.lt * 3))
    return fn


def shot_sweep(ctx, T):
    """Варежка смахивает снег — открывается тёмный лёд с пузырьками."""
    r = 40 + 240 * sc.ease(T.k * 1.4)
    sc.camera(ctx, T.k, 1.0, 1.06, (360, 640), (360, 640))
    ice_top(ctx, T.t, snow_cover=1.0, clear=(360, 640, r))
    ang = T.t * 8
    hx, hy = 360 + r * 0.8 * math.cos(ang), 640 + r * 0.5 * math.sin(ang)
    shape(ctx, [(hx + 40, hy + 30), (hx + 300, hy + 520), (hx + 440, hy + 450), (hx + 90, hy - 10)], A.TULUP, seed=1730)
    shape(ctx, [(hx + 30, hy + 20), (hx + 100, hy - 16), (hx + 120, hy + 20), (hx + 50, hy + 60)], A.FUR, seed=1731, lw=4)
    A.mitten(ctx, hx, hy, 2.0, -0.6 + 0.3 * math.sin(ang), A.MITT_D, pattern=False, seed=96)
    for i in range(10):
        k = (T.t * 2 + i / 10) % 1.0
        ctx.set_source_rgba(1, 1, 1, 0.8 * (1 - k))
        ctx.arc(hx + 140 * k * math.cos(i), hy - 100 * k + 60 * k * k, 4 + 4 * (1 - k), 0, 2 * math.pi)
        ctx.fill()
    sc.grade(ctx, "cold", 0.3)
    sc.vignette(ctx, 0.8)


def shot_eye(ctx, T):
    """Сквозь лёд: глаз размером с колесо, моргает перепонкой на слове «моргнул»."""
    blink_t = T.tl.lines[4]["words"][12][0]
    b = max(0.0, 1 - abs(T.t - blink_t - 0.25) / 0.25)

    def under(c):
        c.save()
        c.translate(360 - 150 * 2.2, 600 + 70 * 2.2 + 8 * math.sin(T.t * 0.8))
        c.scale(2.2, 2.2)
        A.donny_face(c, {"t": T.t, "blink": b, "look": 0.3 * math.sin(T.t * 0.6)})
        c.restore()
    sc.camera(ctx, T.k, 1.0, 1.14, (360, 640), (360, 620))
    ice_top(ctx, T.t, under=under, snow_cover=1.0, clear=(360, 640, 330), tint=0.38)
    sc.grade(ctx, "cold", 0.25)
    sc.vignette(ctx, 0.85)


def shot_legend(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 640), (360, 620))
    cross_section(ctx, T.t, mon_x=240 + 160 * T.k, mon_y=820, mon_s=0.9, crawl=0.0)
    sc.grade(ctx, "cold", 0.3)
    sc.vignette(ctx, 0.75)


def shot_knock_below(ctx, T):
    knocks = [tm for tm in T.sfx_times("knock") if tm < T.line_start(6)]
    sh = max([1.0 - (T.t - tm) / 0.25 for tm in knocks if 0 <= T.t - tm < 0.25] + [0])
    sc.camera(ctx, T.k, 1.0, 1.06, (360, 640), (360, 640), shake=sh * 1.6, t=T.t)
    n = sum(1 for tm in knocks if T.t >= tm)
    cracks = [[(360, 640), (360 + 160 * math.cos(a), 640 + 160 * math.sin(a)),
               (360 + 280 * math.cos(a + 0.2), 640 + 280 * math.sin(a + 0.2))] for a in [i * 1.1 for i in range(min(6, n * 2))]]

    def under(c):
        art.radial_glow(c, 360, 640, 320, hexc("aebccb"), 0.3)
        c.save()
        c.translate(360, 700)
        c.scale(0.9, 0.9)
        for side in (-1, 1):     # костяшки пальцев упираются в лёд снизу
            for i in range(4):
                shape(c, ell(side * (40 + i * 46), -20 + abs(i - 1.5) * 10, 26, 34), (*A.DON, 0.8), seed=1740 + i + side * 5)
        c.restore()
    ice_top(ctx, T.t, under=under, snow_cover=0.6, clear=(360, 640, 270), cracks=cracks)
    for i, tm in enumerate(knocks):
        if 0 <= T.t - tm < 0.8:
            ui.sound_marks(ctx, 360, 560 + i * 60, (T.t - tm) / 0.8, "ТУК", 44)
    sc.grade(ctx, "cold", 0.3)
    sc.vignette(ctx, 0.85)


def shot_rules(ctx, T):
    ui.rules_full(ctx, RULES, T.rules_shown, title="ПРАВИЛА ПРАДЕДА", k_last=T.rules_k, show_neq=False)
    sc.vignette(ctx, 0.35)


def shore_card(ctx, k):
    a = sc.ease(k * 3)
    y = 190 - 40 * (1 - ui.back_out(min(1, k * 3)))
    w, h = 300, 112
    ui.rounded(ctx, 360 - w / 2, y, w, h, 22)
    ctx.set_source_rgba(0.08, 0.08, 0.11, 0.9 * a)
    ctx.fill()
    ui.text_c(ctx, "Берег", 360, y + 44, ui.WHITE, 32, ui.FONT, alpha=a, shadow=False)
    ui.text_c(ctx, "500 м · ползком", 360, y + 84, (0.75, 0.75, 0.8), 22, ui.FONT_MED, alpha=a, shadow=False)


def shot_crawl(ctx, T):
    """Ползут к берегу: сбоку, в полный рост, руки и ноги работают."""
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 760), (330, 740))
    world(ctx, T.t, k=T.k)
    ctx.save()
    ctx.translate(330 - 30 * T.k, 780)
    ctx.scale(0.55, 0.55)
    A.crawler(ctx, {"t": T.t, "phase": 1.3, "brows": "angry", "look": (0.6, 0), "blink": T.blink(0.8)}, "ded")
    ctx.restore()
    ctx.save()
    ctx.translate(400 - 30 * T.k, 960)
    ctx.scale(0.62, 0.62)
    A.crawler(ctx, {"t": T.t, "brows": "worried", "mouth_kind": "frown", "look": (-0.4, -0.4), "blink": T.blink(0.3)}, "fedya")
    ctx.restore()
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.4)
    sc.vignette(ctx, 0.75)
    ctx.identity_matrix()
    shore_card(ctx, T.lt / 2.0)


def shot_follow(ctx, T):
    sc.camera(ctx, T.k, 1.05, 1.15, (360, 640), (380, 640))
    cross_section(ctx, T.t, mon_x=80 + 260 * T.k, mon_y=700, mon_s=1.0)
    sc.grade(ctx, "cold", 0.3)
    sc.vignette(ctx, 0.8)


def shot_maw(ctx, T):
    jaw = sc.ease((T.k - 0.05) / 0.5)

    def under(c):
        c.save()
        c.translate(360, 640 - 80 * jaw)
        c.scale(1.7 + 0.5 * T.k, 1.7 + 0.5 * T.k)
        A.donny_face(c, {"t": T.t, "jaw": jaw, "look": 0})
        c.restore()
    sc.camera(ctx, T.k, 1.0, 1.15, (360, 640), (360, 680), shake=0.35 * jaw, t=T.t)
    ice_top(ctx, T.t, under=under, snow_cover=0.0, tint=0.28)
    sc.grade(ctx, "red", 0.8 * jaw)
    sc.vignette(ctx, 0.9)


def shot_crack_runs(ctx, T):
    k = sc.ease(T.k * 1.3)
    pts = [(360, 1150)]
    for i in range(1, 9):
        a = i / 8 * k
        pts.append((360 + 40 * math.sin(i * 2.1) * (1 if i % 2 else -1), 1150 - 860 * a))
    sc.camera(ctx, T.k, 1.0, 1.06, (360, 640), (360, 620))
    ice_top(ctx, T.t, snow_cover=0.75, cracks=[pts] if k > 0.02 else [], tint=0.5)
    for (x, y, who, ang) in ((360, 160, "ded", math.pi), (360, 1150, "fedya", 0.0)):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(ang)
        ctx.scale(0.55, 0.55)
        A.topdown(ctx, {"t": T.t, "crawl": 0.3}, who)
        ctx.restore()
    sc.grade(ctx, "cold", 0.3)
    sc.grade(ctx, "red", 0.4)
    sc.vignette(ctx, 0.85)


def shot_splash(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.1, (360, 760), (360, 760), shake=0.9 if T.lt < 0.6 else 0, t=T.t)
    world(ctx, T.t)
    hole_ice(ctx, T.t, 360, 900, 240, 80)
    k = T.lt / 1.2
    if k < 0.45:      # прадед проваливается: руки вверх, уходит под воду
        ctx.save()
        ctx.rectangle(-300, -300, 1320, 900 + 300)
        ctx.clip()
        ctx.save()
        ctx.translate(360, 640 + 600 * sc.ease(k / 0.45))
        ctx.scale(0.55, 0.55)
        A.ded_stand(ctx, {"t": T.t, "arms": "up", "mouth_kind": "O", "brows": "worried", "look": (0, -1)})
        ctx.restore()
        ctx.restore()
    if k < 1:
        rnd = random.Random(3)
        for i in range(34):
            ang = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05)
            sp = rnd.uniform(200, 560)
            x = 360 + math.cos(ang) * sp * k
            y = 890 + math.sin(ang) * sp * k + 500 * k * k
            if i % 3:
                ctx.set_source_rgba(0.75, 0.88, 1, 1 - k)
                ctx.arc(x, y, 6 + rnd.uniform(0, 8), 0, 2 * math.pi)
                ctx.fill()
            else:
                shape(ctx, [(x - 14, y), (x + 10, y - 10), (x + 16, y + 8)], (0.9, 0.95, 1, 1 - k * 0.6), seed=1750 + i)
    ui.sound_marks(ctx, 360, 600, min(1.0, T.lt / 1.0), "ПЛЮХ", 44)
    sc.grade(ctx, "cold", 0.35)
    sc.grade(ctx, "red", 0.35)
    sc.vignette(ctx, 0.85)


def shot_hat(ctx, T):
    sc.camera(ctx, T.k, 1.15, 1.35, (360, 900), (360, 880))
    world(ctx, T.t)
    hole_ice(ctx, T.t, 360, 900, 260, 90)
    rock = math.sin(T.t * 1.6) * 0.12
    ctx.save()
    ctx.translate(360 + 20 * math.sin(T.t * 0.8), 886)
    ctx.rotate(rock)
    ctx.scale(0.6, 0.6)
    shape(ctx, [(-122, -30), (-112, -112), (-62, -152), (0, -160), (62, -152), (112, -112), (122, -30),
                (90, -50), (0, -64), (-90, -50)], A.USH, seed=1770)
    shape(ctx, rrect(-128, -80, 256, 46, 20), A.USH_FUR, seed=1771, amp=2)
    shape(ctx, [(-10, -130), (16, -136), (6, -112)], hexc("c9a646"), seed=1772, lw=3)
    ctx.restore()
    for i in range(3):      # пузыри из-под воды
        k = (T.t * 0.7 + i / 3) % 1.0
        ctx.set_source_rgba(0.8, 0.9, 1, 0.7 * (1 - k))
        ctx.set_line_width(2)
        ctx.arc(300 + i * 50, 910 - 10 * k, 6 + 10 * k, 0, 2 * math.pi)
        ctx.stroke()
    snow(ctx, T.t, 0.6)
    sc.grade(ctx, "night", 0.55)
    sc.vignette(ctx, 0.85)


def shot_hand(close=0.0, ded_mouth=False):
    def fn(ctx, T):
        rise = sc.ease(T.k * 1.6) if close == 0 else 1.0
        sc.camera(ctx, T.k, 1.0 + 0.3 * close, 1.08 + 0.3 * close, (360, 700 - 140 * close), (360, 690 - 140 * close))
        world(ctx, T.t)
        hole_ice(ctx, T.t, 360, 1050, 260, 90, ripple=True)
        ctx.save()
        ctx.rectangle(-300, -300, 1320, 1050 + 300)
        ctx.clip()
        ctx.save()
        ctx.translate(360, 1050 - 540 * rise)
        ctx.scale(1.25, 1.25)
        A.donny_hand(ctx, {"t": T.t})
        # прадед в кулаке: в полный рост, ноги болтаются
        ctx.save()
        ctx.translate(0, -150)
        ctx.scale(0.36, 0.36)
        A.ded_body(ctx, {"t": T.t, "dangle": True, "arms": "up" if ded_mouth else "down"})
        A.ded_head(ctx, {"t": T.t, "wet": True, "brows": "worried", "mouth": T.env("ded") if ded_mouth else 0.0,
                         "mouth_kind": "O", "look": (0.3, 0.5)})
        ctx.restore()
        for i, x in enumerate((-90, -30, 30, 90)):      # пальцы поверх
            shape(ctx, rrect(x - 22, -40, 44, 120, 20), A.DON, seed=1780 + i, lw=5)
            shape(ctx, [(x - 12, -40), (x + 12, -40), (x, -70)], hexc("2e333d"), seed=1785 + i, lw=3)
        ctx.restore()
        ctx.restore()
        art.drops(ctx, T.t, 360, 1050 - 540 * rise + 220, n=8, spread=160, speed=300, fall=300, seed=17)
        snow(ctx, T.t, 0.7)
        sc.grade(ctx, "cold", 0.4)
        if close:
            sc.grade(ctx, "red", 0.5)
        sc.vignette(ctx, 0.85)
    return fn


def shot_monster_hole(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.12, (360, 760), (360, 740))
    world(ctx, T.t)
    hole_ice(ctx, T.t, 360, 1020, 300, 100, ripple=False)
    ctx.save()
    ctx.rectangle(-300, -300, 1320, 1020 + 300)
    ctx.clip()
    ctx.save()
    ctx.translate(360, 760 - 30 * sc.ease(T.k * 2))
    ctx.scale(0.9, 0.9)
    A.donny_face(ctx, {"t": T.t, "jaw": 0.25 + 0.5 * T.env("donny"), "look": 0.2})
    ctx.restore()
    ctx.restore()
    shape(ctx, [(60, 1010), (660, 1010), (650, 1080), (70, 1080)], hexc("070d1e"), None, seed=1790)
    sc.ripples(ctx, T.t, 160, 1030, 400, 6, seed=4, color=(0.6, 0.7, 0.9))
    art.drops(ctx, T.t, 360, 900, n=8, spread=260, speed=260, fall=150, seed=23)
    snow(ctx, T.t, 0.6)
    sc.grade(ctx, "cold", 0.35)
    sc.grade(ctx, "red", 0.45)
    sc.vignette(ctx, 0.9)


def pic_stomp(ctx, w, h):
    A.sky_alive(ctx, 1.0)
    art.plain_rect(ctx, -10, h * 0.78, w + 20, h, ICE_SNOW)
    ctx.save()
    ctx.translate(w / 2, h * 0.22)
    ctx.scale(0.46, 0.46)
    A.fedya_stand(ctx, {"t": 0.5, "brows": "angry", "mouth_kind": "O", "wide": 1.1, "arms": "up"})
    ctx.restore()
    ui.sound_marks(ctx, w / 2, h * 0.9, 0.3, "ТОП!", 34, ui.RED)
    for i in range(4):
        line(ctx, [(w / 2, h * 0.86), (w / 2 + (i - 1.5) * 60, h * 0.98)], (1, 1, 1), 3, seed=1795 + i)


def pic_crawl(ctx, w, h):
    art.plain_rect(ctx, 0, 0, w, h, hexc("2a1530"))
    art.plain_rect(ctx, -10, h * 0.7, w + 20, h, hexc("8a8fb8"))
    ctx.save()
    ctx.translate(w * 0.74, h * 0.36)
    ctx.scale(0.34, 0.34)
    A.donny_hand(ctx, {"t": 0})
    ctx.translate(0, -150)
    ctx.scale(0.4, 0.4)
    A.ded_body(ctx, {"t": 0, "dangle": True})
    A.ded_head(ctx, {"t": 0, "brows": "worried", "mouth_kind": "O", "wet": True})
    ctx.restore()
    ctx.save()
    ctx.translate(w * 0.5, h * 0.76)
    ctx.scale(0.32, 0.32)
    A.crawler(ctx, {"t": 0.4, "brows": "worried", "tears": True, "look": (-1, 0), "breath": False}, "fedya")
    ctx.restore()


def shot_final(ctx, T):
    ui.final_choice(ctx, T.lt / 2.5, pic_stomp, pic_crawl, "ТОПНУТЬ", "ПОЛЗТИ",
                    "лёд под тобой треснет", "дед останется подо льдом")


SHOTS = [
    (1, 0.0, shot_establish),
    (1, 0.4, shot_tackle, "cut"),
    (1, 0.72, shot_fedya_close("O")),
    (2, 0.0, shot_ded_close()),
    (3, 0.0, shot_fedya_close("O", look=(0, 0.8))),
    (4, 0.0, shot_sweep),
    (4, 0.36, shot_eye),
    (5, 0.0, shot_legend),
    (5, 1.0, shot_knock_below, "cut"),
    (6, 0.0, shot_rules),
    (7, 0.0, shot_crawl),
    (8, 0.0, shot_follow),
    (9, 0.0, shot_ded_close(panel=True)),
    (10, 0.0, shot_fedya_close("O", red=0.35, look=(0, 1))),
    (11, 0.0, shot_maw, "cut"),
    (12, 0.0, shot_crack_runs),
    (13, 0.0, shot_splash, "cut"),
    (14, 0.0, shot_hat),
    (15, 0.0, shot_hand(0.0)),
    (16, 0.0, shot_monster_hole),
    (17, 0.0, shot_hand(1.0, ded_mouth=True)),
    (18, 0.0, shot_fedya_close("O", red=0.8, look=(0, 1), tears=True)),
    (18, 1.0, shot_final),
]

SFX = [
    (1, 0.0, "creak", 0.9), (1, 0.4, "thud", 0.9),
    (4, "word:12", "drip", 0.5),
    (5, "end+0.1", "knock", 1.0), (5, "end+0.45", "knock", 1.0), (5, "end+0.8", "knock", 1.0),
    (6, 0.0, "whoosh", 0.4), (6, "word:1", "whoosh", 0.4), (6, "word:3", "whoosh", 0.4),
    (7, "end+0.15", "crack", 0.8),
    (8, 0.1, "creak", 0.7),
    (9, 0.0, "whoosh", 0.4),
    (11, "word:3", "boom", 0.7), (11, "end+0.05", "thud", 1.0), (11, "end+0.2", "crack", 1.0),
    (12, 0.0, "crack", 0.9),
    (13, 0.15, "splash", 1.0), (13, 0.0, "crack", 0.8),
    (14, 0.6, "drip", 0.5), (14, 1.6, "drip", 0.5),
    (15, 0.0, "splash", 0.6),
    (16, 0.0, "boom", 0.6),
    (17, "end+0.1", "crack", 1.0),
    (18, "end", "boom", 0.6),
]

MARKS = {}

BEDS = {
    "wind": [(1, 0.7), (5, 0.4), (10, 0.25), (14, 0.15), (15, 0.4), (18, 0.3)],
    "drone": (5, 0.8),
    "heartbeat": (10, 0.85),
}


def clock(T):
    sec = 2 * 3600 + 59 * 60 + 31 + int(T.t)
    sec %= 24 * 3600
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}", 0


def overlays(ctx, T):
    pass


def rules_state(T):
    if T.t < T.line_start(6):
        return 1, 1.0, False
    words = T.tl.lines[6]["words"]
    shown, k = 1, 1.0
    for n, wi in ((2, 0), (3, 3)):
        if T.t >= words[wi][0]:
            shown, k = n, (T.t - words[wi][0]) / 0.5
    return shown, min(1.0, k), False
