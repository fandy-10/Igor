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
# Фоны
# --------------------------------------------------------------------------- #
ICE_SNOW = hexc("d6dcef")
WATER = hexc("0b1630")


def snow(ctx, t, density=1.0, alpha=0.85, area=(0, 0, 720, 1280), speed=80, seed=0):
    x0, y0, w, h = area
    rnd = random.Random(seed)
    for i in range(int(110 * density)):
        rx, ry, rs = rnd.random(), rnd.random(), rnd.random()
        y = y0 + (ry * h + t * speed * (0.6 + 0.8 * rs)) % h
        x = x0 + (rx * w + 16 * math.sin(t * 1.2 + i)) % w
        ctx.set_source_rgba(1, 1, 1, alpha * (0.4 + 0.6 * rs))
        ctx.arc(x, y, 1.5 + 2.5 * rs, 0, 2 * math.pi)
        ctx.fill()


def night_sky(ctx):
    sc.sky(ctx, hexc("080c22"), hexc("2a2f5e"))
    art.radial_glow(ctx, 540, 170, 170, hexc("c9d2ff"), 0.22)
    shape(ctx, ell(540, 170, 34, 34), hexc("e6e9f6"), None, seed=1600)


def far_shore(ctx, y=560):
    pts = [(-200, y)]
    for i in range(26):
        x = -200 + i * 46
        pts += [(x + 23, y - 60 - (i % 3) * 18), (x + 46, y)]
    pts += [(980, y + 40), (-200, y + 40)]
    shape(ctx, pts, hexc("0e1228"), None, seed=1601, amp=0.6)
    for i, x in enumerate((60, 140, 520, 610, 660)):      # тёплые окна деревни — «безопасно»
        art.radial_glow(ctx, x, y - 8, 46, hexc("ffc96a"), 0.35)
        art.plain_rect(ctx, x - 6, y - 14, 12, 10, hexc("ffd88a"))


def ice_plain(ctx, t, y=580):
    g = cairo.LinearGradient(0, y, 0, 1500)
    g.add_color_stop_rgb(0, *hexc("8c95c6"))
    g.add_color_stop_rgb(1, *hexc("c9cfe8"))
    ctx.set_source(g)
    ctx.rectangle(-300, y, 1320, 1200)
    ctx.fill()
    rnd = random.Random(2)
    for i in range(9):          # сугробики и полосы позёмки
        x, yy = rnd.uniform(-100, 800), rnd.uniform(y + 30, 1300)
        s = 0.4 + (yy - y) / 700
        shape(ctx, ell(x, yy, 120 * s, 14 * s), (0.9, 0.92, 1.0, 0.8), None, seed=1610 + i)
    for i in range(4):
        yy = y + 60 + i * 140 + 20 * math.sin(t * 0.7 + i)
        ctx.set_source_rgba(1, 1, 1, 0.08)
        ctx.rectangle(-200, yy, 1120, 18)
        ctx.fill()


def fishing_gear(ctx, x, y, s=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    shape(ctx, ell(0, 0, 70, 22), hexc("0b1630"), seed=1620)                       # лунка
    shape(ctx, rrect(110, -90, 120, 90, 10), hexc("c8c3b4"), seed=1621)            # ящик рыбака
    shape(ctx, rect(110, -100, 120, 16), hexc("8a8576"), seed=1622, lw=4)
    line(ctx, [(30, -10), (-40, -150)], hexc("2b2b2b"), 5, seed=1623)              # удочка
    line(ctx, [(-40, -150), (-6, 0)], (0.9, 0.9, 0.95), 2, seed=1624)
    ctx.restore()


def ice_top(ctx, t, under=None, snow_cover=1.0, clear=None, cracks=(), bubbles=True, tint=0.45):
    """Лёд сверху: под ним вода (и что-то в ней), сверху снег. clear=(x, y, r) — расчищенный круг."""
    art.plain_rect(ctx, -300, -300, 1320, 1900, WATER)
    if under:
        under(ctx)
    ctx.set_source_rgba(0.62, 0.74, 0.92, tint)       # толща льда
    ctx.rectangle(-300, -300, 1320, 1900)
    ctx.fill()
    if bubbles:
        rnd = random.Random(5)
        for i in range(70):
            ctx.set_source_rgba(1, 1, 1, rnd.uniform(0.25, 0.6))
            ctx.arc(rnd.uniform(0, 720), rnd.uniform(0, 1280), rnd.uniform(2, 7), 0, 2 * math.pi)
            ctx.fill()
    for i, pts in enumerate(cracks):
        line(ctx, pts, (0.95, 0.98, 1.0, 0.95), 4, seed=1630 + i, amp=1.2)
        line(ctx, pts, (0.3, 0.4, 0.6, 0.5), 1.5, seed=1640 + i, amp=1.2)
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
        if clear:
            cx, cy, r = clear
            shape(ctx, ell(cx, cy, r, r * 0.9, n=40), None, (0.75, 0.8, 0.95), 6, seed=9, amp=6)


def cross_section(ctx, t, mon_x=360, mon_y=820, mon_s=1.0, figs=(250, 420), crack=0.0):
    """Разрез: тонкий лёд, на нём двое ползут, под ними в чёрной воде плывёт Донный."""
    night_sky(ctx)
    far_shore(ctx, 330)
    g = cairo.LinearGradient(0, 380, 0, 1300)
    g.add_color_stop_rgb(0, *hexc("13254a"))
    g.add_color_stop_rgb(1, *hexc("050912"))
    ctx.set_source(g)
    ctx.rectangle(-300, 380, 1320, 1200)
    ctx.fill()
    # Донный сбоку: огромное бледное тело, рыбий глаз, усы
    ctx.save()
    ctx.translate(mon_x, mon_y)
    ctx.scale(mon_s, mon_s)
    sway = math.sin(t * 1.2) * 12
    shape(ctx, [(-420, 40), (-300, -120), (0, -170), (260, -110), (360, 0), (260, 110), (0, 150), (-300, 100)],
          (*art.DONNY, 0.92), seed=1650, lw=6)
    shape(ctx, [(-420, 40), (-560, -60 + sway), (-540, 140 + sway)], (*art.DONNY_D, 0.9), seed=1651, lw=5)   # хвост
    shape(ctx, ell(230, -40, 34, 34), hexc("e9e2b8"), seed=1652, lw=5)
    ctx.set_source_rgb(0.05, 0.05, 0.06)
    ctx.arc(238, -38, 9, 0, 2 * math.pi)
    ctx.fill()
    art.radial_glow(ctx, 230, -40, 110, hexc("f4eec0"), 0.25)
    for i in range(2):
        line(ctx, [(330, 30 + i * 18), (420, 90 + i * 40 + sway), (470, 60 + i * 60)], art.DONNY_D, 7, seed=1653 + i)
    line(ctx, [(250, 70), (330, 60)], hexc("1a0f18"), 6, seed=1655)
    ctx.restore()
    # лёд
    shape(ctx, rect(-200, 360, 1120, 34), (0.78, 0.86, 0.98, 0.85), seed=1656, lw=4)
    shape(ctx, rect(-200, 346, 1120, 16), ICE_SNOW, seed=1657, lw=3)
    if crack > 0:
        line(ctx, [(figs[0], 394), (figs[0] + (figs[1] - figs[0]) * crack * 0.5, 372),
                   (figs[0] + (figs[1] - figs[0]) * crack, 390)], (1, 1, 1), 4, seed=1658)
    # двое ползут (маленькие, сбоку)
    for i, x in enumerate(figs):
        col = art.COAT_FEDYA if i == 0 else art.TULUP
        shape(ctx, ell(x, 334, 46, 14), col, seed=1660 + i, lw=3.5)
        shape(ctx, ell(x + 50, 326, 16, 16), art.SKIN_FEDYA if i == 0 else art.SKIN_DED, seed=1662 + i, lw=3.5)
        shape(ctx, ell(x + 50, 314, 18, 10), art.HAT_FEDYA if i == 0 else art.USHANKA, seed=1664 + i, lw=3)
    snow(ctx, t, 0.5, 0.8, area=(0, 0, 720, 360))


def prone(ctx, T, fn, x, y, s, coat, **st):
    """Фигура лёжа на льду, камера низко впереди: голова к нам, тело уходит назад."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    shape(ctx, ell(0, -120, 150, 70), coat, seed=1670)                        # спина в перспективе
    st.setdefault("t", T.t)
    st.setdefault("blink", T.blink(0.4))
    fn(ctx, {**st, "body": False})
    for side in (-1, 1):                                                       # руки-варежки на льду
        shape(ctx, ell(side * 150, 90, 46, 26), hexc("3d3d48"), seed=1672 + side)
    ctx.restore()


def hole_ice(ctx, t, cx=360, cy=1000, rx=230, ry=80, ripple=True):
    pts = [(cx + rx * math.cos(a) * (1 + 0.12 * math.sin(a * 5)), cy + ry * math.sin(a) * (1 + 0.1 * math.cos(a * 4)))
           for a in [i / 30 * 2 * math.pi for i in range(30)]]
    shape(ctx, pts, hexc("070d1e"), (0.85, 0.9, 1.0), 6, seed=1680, amp=2.5)
    if ripple:
        sc.ripples(ctx, t, cx - rx * 0.6, cy, rx * 1.2, 4, seed=8, color=(0.6, 0.7, 0.9))


# --------------------------------------------------------------------------- #
# Кадры
# --------------------------------------------------------------------------- #
def shot_hook(ctx, T):
    sc.camera(ctx, T.k, 1.25, 1.05, (380, 700), (380, 680), shake=0.8 if T.lt < 0.5 else 0, t=T.t)
    night_sky(ctx)
    far_shore(ctx)
    ice_plain(ctx, T.t)
    fishing_gear(ctx, 600, 640, 0.7)
    fall = sc.ease(T.lt / 0.45)
    prone(ctx, T, art.fedya, 300, 760 + 60 * (1 - fall), 0.85, art.COAT_FEDYA, mouth_kind="O", brows="worried",
          wide=1.15, look=(0.5, -0.4))
    prone(ctx, T, art.praded, 520, 720, 0.7, art.TULUP, brows="angry", look=(-1, 0.2))
    # рука прадеда прижимает Федю
    shape(ctx, [(470, 720), (430, 730), (330, 690), (350, 660)], art.TULUP, seed=1700)
    shape(ctx, ell(330, 678, 34, 22), hexc("3d3d48"), seed=1701)
    snow(ctx, T.t, 0.8)
    sc.grade(ctx, "cold", 0.45)
    sc.vignette(ctx, 0.75)


def shot_fedya_close(mood="O", red=0.0, look=(0.6, -0.3), tears=False):
    def fn(ctx, T):
        sc.camera(ctx, T.k, 1.0, 1.1, (360, 700), (360, 660))
        sc.blurred(ctx, lambda c: (night_sky(c), far_shore(c), ice_plain(c, T.t)))
        # лёд у самого лица
        shape(ctx, [(-100, 880), (820, 880), (820, 1400), (-100, 1400)], ICE_SNOW, seed=1710, lw=6)
        ctx.save()
        ctx.translate(360, 640)
        ctx.scale(2.1, 2.1)
        art.fedya(ctx, {"t": T.t, "body": False, "mouth_kind": mood, "brows": "worried", "wide": 1.15,
                        "blink": T.blink(0.3), "look": look, "frost": 0.3, "sweat": red > 0, "tears": tears})
        for side in (-1, 1):
            shape(ctx, ell(side * 150, 120, 50, 30), hexc("3d3d48"), seed=1711 + side)
        ctx.restore()
        snow(ctx, T.t, 0.5)
        sc.grade(ctx, "cold", 0.4)
        if red:
            sc.grade(ctx, "red", red * sc.ease(T.k * 2))
        sc.vignette(ctx, 0.8)
    return fn


def shot_ded_close(panel=False):
    def fn(ctx, T):
        sc.camera(ctx, T.k, 1.0, 1.08, (360, 700), (360, 670))
        sc.blurred(ctx, lambda c: (night_sky(c), far_shore(c), ice_plain(c, T.t)))
        shape(ctx, [(-100, 900), (820, 900), (820, 1400), (-100, 1400)], ICE_SNOW, seed=1720, lw=6)
        ctx.save()
        ctx.translate(360, 600)
        ctx.scale(2.0, 2.0)
        m = T.env("ded")
        art.praded(ctx, {"t": T.t, "body": False, "mouth": m, "brows": "angry", "blink": T.blink(0.8),
                         "look": (0.2, 0.3), "shh": T.lt < 1.2 and not panel, "beard": 0.7})
        ctx.restore()
        snow(ctx, T.t, 0.5)
        sc.grade(ctx, "cold", 0.4)
        sc.vignette(ctx, 0.75)
        if panel:
            ctx.identity_matrix()
            ui.rules_panel(ctx, RULES_SHORT, highlight=(3,), title="ПРАВИЛА ПРАДЕДА", y=150, a=sc.ease(T.lt * 3))
    return fn


def shot_sweep(ctx, T):
    """Варежка смахивает снег — открывается тёмный лёд."""
    r = 40 + 230 * sc.ease(T.k * 1.4)
    ice_top(ctx, T.t, snow_cover=1.0, clear=(360, 640, r))
    ang = T.t * 9
    hx, hy = 360 + r * 0.8 * math.cos(ang), 640 + r * 0.5 * math.sin(ang)
    shape(ctx, [(hx + 40, hy + 30), (hx + 300, hy + 500), (hx + 420, hy + 440), (hx + 90, hy - 10)], art.TULUP, seed=1730)
    shape(ctx, ell(hx, hy, 70, 50), hexc("3d3d48"), seed=1731)
    for i in range(6):
        k = (T.t * 2 + i / 6) % 1.0
        ctx.set_source_rgba(1, 1, 1, 0.7 * (1 - k))
        ctx.arc(hx + 120 * k * math.cos(i), hy - 80 * k, 5, 0, 2 * math.pi)
        ctx.fill()
    sc.grade(ctx, "cold", 0.35)
    sc.vignette(ctx, 0.8)


def shot_eye(ctx, T):
    """Сквозь лёд: глаз размером с колесо. Моргает перепонкой на слове «моргнул»."""
    blink_t = T.tl.lines[4]["words"][12][0]
    b = max(0.0, 1 - abs(T.t - blink_t - 0.25) / 0.25)

    def under(c):
        c.save()
        c.translate(360 - 150 * 2.2, 600 + 70 * 2.2)
        c.scale(2.2, 2.2)
        art.donny_face(c, {"t": T.t, "blink": b, "look": -0.3})
        c.restore()
    sc.camera(ctx, T.k, 1.0, 1.12, (360, 640), (360, 620))
    ice_top(ctx, T.t, under=under, snow_cover=1.0, clear=(360, 640, 330), tint=0.4)
    sc.grade(ctx, "cold", 0.3)
    sc.vignette(ctx, 0.85)


def shot_legend(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 640), (360, 620))
    cross_section(ctx, T.t, mon_x=300 + 120 * T.k, mon_y=820, mon_s=1.0)
    sc.grade(ctx, "cold", 0.35)
    sc.vignette(ctx, 0.75)


def shot_knock_below(ctx, T):
    knocks = [tm for tm in T.sfx_times("knock") if tm < T.line_start(6)]
    sh = max([1.0 - (T.t - tm) / 0.25 for tm in knocks if 0 <= T.t - tm < 0.25] + [0])
    sc.camera(ctx, T.k, 1.0, 1.05, (360, 640), (360, 640), shake=sh * 1.6, t=T.t)
    n = sum(1 for tm in knocks if T.t >= tm)
    cracks = [[(360, 640), (360 + 160 * math.cos(a), 640 + 160 * math.sin(a)), (360 + 260 * math.cos(a + 0.2),
               640 + 260 * math.sin(a + 0.2))] for a in [i * 1.1 for i in range(min(6, n * 2))]]

    def under(c):
        art.radial_glow(c, 360, 640, 300, hexc("aebccb"), 0.25)
    ice_top(ctx, T.t, under=under, snow_cover=0.6, clear=(360, 640, 260), cracks=cracks)
    for i, tm in enumerate(knocks):
        if 0 <= T.t - tm < 0.8:
            ui.sound_marks(ctx, 360, 560 + i * 60, (T.t - tm) / 0.8, "ТУК", 44)
    sc.grade(ctx, "cold", 0.35)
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
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 760), (360, 740))
    night_sky(ctx)
    far_shore(ctx)
    ice_plain(ctx, T.t)
    wob = math.sin(T.t * 4) * 8
    prone(ctx, T, art.praded, 220, 760 + wob, 0.75, art.TULUP, brows="angry", look=(0.5, 0))
    prone(ctx, T, art.fedya, 500, 790 - wob, 0.8, art.COAT_FEDYA, mouth_kind="frown", brows="worried", look=(-0.5, -0.5))
    snow(ctx, T.t, 0.8)
    sc.grade(ctx, "cold", 0.45)
    sc.vignette(ctx, 0.75)
    ctx.identity_matrix()
    shore_card(ctx, T.lt / 2.0)


def shot_follow(ctx, T):
    sc.camera(ctx, T.k, 1.05, 1.15, (360, 640), (380, 640))
    cross_section(ctx, T.t, mon_x=120 + 200 * T.k, mon_y=700, mon_s=1.1, crack=0.0)
    sc.grade(ctx, "cold", 0.35)
    sc.vignette(ctx, 0.8)


def shot_maw(ctx, T):
    jaw = sc.ease((T.k - 0.05) / 0.5)

    def under(c):
        c.save()
        c.translate(360, 660 - 80 * jaw)
        c.scale(1.9 + 0.5 * T.k, 1.9 + 0.5 * T.k)
        art.donny_face(c, {"t": T.t, "jaw": jaw})
        c.restore()
    sc.camera(ctx, T.k, 1.0, 1.15, (360, 640), (360, 680), shake=0.3 * jaw, t=T.t)
    ice_top(ctx, T.t, under=under, snow_cover=0.0, tint=0.3)
    sc.grade(ctx, "red", 0.8 * jaw)
    sc.vignette(ctx, 0.9)


def shot_crack_runs(ctx, T):
    k = sc.ease(T.k * 1.3)
    pts = [(360, 1180)]
    for i in range(1, 9):
        a = i / 8 * k
        pts.append((360 + 40 * math.sin(i * 2.1) * (1 if i % 2 else -1), 1180 - 900 * a))
    ice_top(ctx, T.t, snow_cover=0.75, cracks=[pts] if k > 0.02 else [], tint=0.5)
    # дед лежит наверху кадра, Федя — снизу (вид сверху, маленькие)
    for (x, y, fn, coat, s) in ((360, 230, art.praded, art.TULUP, 0.5), (360, 1170, art.fedya, art.COAT_FEDYA, 0.5)):
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(s, s)
        shape(ctx, ell(0, 150 if y < 600 else -150, 120, 170), coat, seed=1740 + y)
        fn(ctx, {"t": T.t, "body": False, "brows": "worried", "mouth_kind": "O", "look": (0, 1 if y < 600 else -1)})
        ctx.restore()
    sc.grade(ctx, "cold", 0.35)
    sc.grade(ctx, "red", 0.4)
    sc.vignette(ctx, 0.85)


def shot_splash(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.1, (360, 760), (360, 760), shake=0.9 if T.lt < 0.6 else 0, t=T.t)
    night_sky(ctx)
    far_shore(ctx)
    ice_plain(ctx, T.t)
    hole_ice(ctx, T.t, 360, 900, 240, 80)
    k = T.lt / 1.2
    if k < 1:
        rnd = random.Random(3)
        for i in range(26):     # брызги и осколки льда
            ang = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05)
            sp = rnd.uniform(200, 520)
            x = 360 + math.cos(ang) * sp * k
            y = 890 + math.sin(ang) * sp * k + 500 * k * k
            if i % 3:
                ctx.set_source_rgba(0.75, 0.88, 1, 1 - k)
                ctx.arc(x, y, 6 + rnd.uniform(0, 8), 0, 2 * math.pi)
                ctx.fill()
            else:
                shape(ctx, [(x - 14, y), (x + 10, y - 10), (x + 16, y + 8)], (0.9, 0.95, 1, 1 - k * 0.6), seed=1750 + i)
        if k < 0.4:   # шапка/рука деда исчезают в воде
            shape(ctx, ell(360, 880 + 80 * k, 60, 30), art.USHANKA, seed=1760)
    ui.sound_marks(ctx, 360, 640, min(1.0, T.lt / 1.0), "ПЛЮХ", 44)
    sc.grade(ctx, "cold", 0.4)
    sc.grade(ctx, "red", 0.35)
    sc.vignette(ctx, 0.85)


def shot_hat(ctx, T):
    sc.camera(ctx, T.k, 1.15, 1.35, (360, 900), (360, 880))
    night_sky(ctx)
    far_shore(ctx)
    ice_plain(ctx, T.t)
    hole_ice(ctx, T.t, 360, 900, 260, 90)
    rock = math.sin(T.t * 1.6) * 0.12
    ctx.save()
    ctx.translate(360 + 20 * math.sin(T.t * 0.8), 890)
    ctx.rotate(rock)
    shape(ctx, ell(0, 0, 80, 28), art.USHANKA, seed=1770)
    shape(ctx, ell(0, -14, 64, 26), hexc("7a5638"), seed=1771)
    ctx.restore()
    snow(ctx, T.t, 0.6)
    sc.grade(ctx, "night", 0.6)
    sc.vignette(ctx, 0.85)


def shot_hand(close=0.0, ded_mouth=False):
    def fn(ctx, T):
        rise = sc.ease(T.k * 1.6) if close == 0 else 1.0
        sc.camera(ctx, T.k, 1.0 + 0.3 * close, 1.08 + 0.3 * close, (360, 700 - 120 * close), (360, 690 - 120 * close))
        night_sky(ctx)
        far_shore(ctx)
        ice_plain(ctx, T.t)
        hole_ice(ctx, T.t, 360, 1050, 260, 90, ripple=True)
        ctx.save()
        ctx.rectangle(-300, -300, 1320, 1050 + 300)
        ctx.clip()
        ctx.save()
        ctx.translate(360, 1050 - 520 * rise)
        ctx.scale(1.25, 1.25)
        art.donny_hand(ctx, {})
        # дед в кулаке
        ctx.save()
        ctx.translate(0, -120)
        ctx.scale(0.42, 0.42)
        art.praded(ctx, {"t": T.t, "wet": True, "brows": "worried", "mouth": T.env("ded") if ded_mouth else 0.0,
                         "mouth_kind": "O", "look": (0.3, 0.5), "beard": 0.8})
        ctx.restore()
        # пальцы поверх деда
        for i, x in enumerate((-90, -30, 30, 90)):
            shape(ctx, rrect(x - 22, -60, 44, 110, 20), art.DONNY, seed=1780 + i, lw=5)
        ctx.restore()
        ctx.restore()
        art.drops(ctx, T.t, 360, 1050 - 520 * rise + 200, n=6, spread=150, speed=300, fall=300, seed=17)
        snow(ctx, T.t, 0.6)
        sc.grade(ctx, "cold", 0.45)
        if close:
            sc.grade(ctx, "red", 0.5)
        sc.vignette(ctx, 0.85)
    return fn


def shot_monster_hole(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.12, (360, 760), (360, 740))
    night_sky(ctx)
    far_shore(ctx)
    ice_plain(ctx, T.t)
    hole_ice(ctx, T.t, 360, 1020, 300, 100, ripple=False)
    ctx.save()
    ctx.rectangle(-300, -300, 1320, 1020 + 300)
    ctx.clip()
    ctx.save()
    ctx.translate(360, 760 - 30 * sc.ease(T.k * 2))
    ctx.scale(0.95, 0.95)
    art.donny_face(ctx, {"t": T.t, "jaw": 0.25 + 0.5 * T.env("donny")})
    ctx.restore()
    ctx.restore()
    # вода перед подбородком
    shape(ctx, [(60, 1010), (660, 1010), (650, 1080), (70, 1080)], hexc("070d1e"), None, seed=1790)
    sc.ripples(ctx, T.t, 160, 1030, 400, 5, seed=4, color=(0.6, 0.7, 0.9))
    sc.grade(ctx, "cold", 0.4)
    sc.grade(ctx, "red", 0.45)
    sc.vignette(ctx, 0.9)


def pic_stomp(ctx, w, h):
    art.plain_rect(ctx, 0, 0, w, h, hexc("1a2142"))
    ctx.save()
    ctx.translate(w / 2, h * 0.42)
    ctx.scale(0.85, 0.85)
    art.fedya(ctx, {"t": 0, "brows": "angry", "mouth_kind": "O", "wide": 1.1})
    ctx.restore()
    ui.sound_marks(ctx, w / 2, h * 0.86, 0.3, "ТОП!", 34, ui.RED)


def pic_crawl(ctx, w, h):
    art.plain_rect(ctx, 0, 0, w, h, hexc("2a1530"))
    ctx.save()
    ctx.translate(w * 0.72, h * 0.32)
    ctx.scale(0.42, 0.42)
    art.donny_hand(ctx, {})
    ctx.translate(0, -120)
    ctx.scale(0.42, 0.42)
    art.praded(ctx, {"t": 0, "brows": "worried", "mouth_kind": "O"})
    ctx.restore()
    ctx.save()
    ctx.translate(w * 0.4, h * 0.7)
    ctx.scale(0.6, 0.6)
    art.fedya(ctx, {"t": 0, "body": False, "brows": "worried", "tears": True, "look": (-1, 0)})
    ctx.restore()


def shot_final(ctx, T):
    ui.final_choice(ctx, T.lt / 2.5, pic_stomp, pic_crawl, "ТОПНУТЬ", "ПОЛЗТИ",
                    "лёд под тобой треснет", "дед останется подо льдом")


SHOTS = [
    (1, 0.0, shot_hook),
    (1, 0.62, shot_fedya_close("O")),
    (2, 0.0, shot_ded_close()),
    (3, 0.0, shot_fedya_close("O", look=(0, 0.8))),
    (4, 0.0, shot_sweep),
    (4, 0.36, shot_eye),
    (5, 0.0, shot_legend),
    (5, 1.0, shot_knock_below),
    (6, 0.0, shot_rules),
    (7, 0.0, shot_crawl),
    (8, 0.0, shot_follow),
    (9, 0.0, shot_ded_close(panel=True)),
    (10, 0.0, shot_fedya_close("O", red=0.35, look=(0, 1))),
    (11, 0.0, shot_maw),
    (12, 0.0, shot_crack_runs),
    (13, 0.0, shot_splash),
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
