"""
Серия 4. «Подо льдом» — часть 2 (продолжение по итогам голосования: ползти 68%, топнуть 32%).

Федя ползёт к берегу, Донный утаскивает прадеда. В дедовом ящике — тетрадь 1956 года
«Правила Донного», написанная детским почерком прадеда. На последней странице: «Он забрал папу.
Я всадил в него острогу». Острога до сих пор торчит у монстра в голове. Папу звали Степан.
Новая тайна: Донный — это Степан. Дилемма: назвать имя (нарушить правило 2) или ждать рассвета (правило 3).
Озвучка: ElevenLabs, те же голоса, что в части 1. Файлы: voice/episode04/NN.mp3.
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
import episode03 as E3          # общие фоны и приёмы части 1 (мир, прорубь, лёд, лёжа на льду)

TITLE = "Подо льдом — часть 2"

art.BOIL["every"] = 10
art.SHADE["on"] = True
XFADE = 0.3
MIX = {"bed": 0.3, "fx": 0.42, "duck": 0.75, "lufs": -14, "level_lines": True}
MAX_LEN = 62.5
TEMPO_CAP = 1.18

ROLES = {
    "narrator": dict(E3.ROLES["narrator"]),
    "ded_mem": {   # голос прадеда «из тетради»: как воспоминание, с эхом
        "color": hexc("F29AD0"),
        "voices": [{"engine": "silent", "voice": "-", "cps": 12}],
        "fx": "highpass=f=120,lowpass=f=5000,aecho=0.8:0.6:60|120:0.35|0.2,acompressor=threshold=-22dB:ratio=3",
    },
    "donny": dict(E3.ROLES["donny"]),
}

LINES = [
    dict(id=1, role="narrator", text="Я пополз.", pause=0.15),
    dict(id=2, role="narrator", text="За спиной хрустнул лёд. Огромная рука утянула *деда под воду*.", pause=0.25),
    dict(id=3, role="narrator", text="Я полз, пока под варежками не оказалась *земля*.", pause=0.25),
    dict(id=4, role="donny", text="Ты *бросил* его… как он когда-то *бросил меня*.", pause=0.35),
    dict(id=5, role="narrator", text="Звоню маме. *Нет сети*.", pause=0.25),
    dict(id=6, role="narrator", text="В дедовом ящике лежала *тетрадь*. Пятьдесят шестой год.", pause=0.25),
    dict(id=8, role="ded_mem", text="Первое. После трёх *на лёд не ходи*.", pause=0.08),
    dict(id=9, role="ded_mem", text="Второе. *Имя его не называй*.", pause=0.08),
    dict(id=10, role="ded_mem", text="Третье. Забрал кого-то — *до рассвета не жди*.", pause=0.08),
    dict(id=11, role="ded_mem", text="Четвёртое. Назовёшь по имени — *одного отпустит*.", pause=0.3),
    dict(id=12, role="narrator", text="А на последней странице: «Он забрал папу. Я всадил в него *острогу*».", pause=0.25),
    dict(id=13, role="narrator", text="Та самая острога. До сих пор *торчит у него в голове*.", pause=0.25),
    dict(id=14, role="narrator", text="А внизу приписка: «Папу звали *Степан*».", pause=0.45),
    dict(id=15, role="donny", text="Фе-е-дя… Скажи *моё имя*.", pause=0.3),
    dict(id=16, role="narrator", text="Скажу — нарушу *второе*. Буду ждать — *третье*.", pause=0.25),
    dict(id=17, role="donny", text="Скажи… моё… имя. Старик *не доживёт до рассвета*.", pause=0.35),
    dict(id=18, role="narrator", text="Назвать имя… или ждать? *Решай*.", pause=2.6),
]

RULES = [
    ("После трёх на лёд не ходи.", False),
    ("Имя его не называй.", False),
    ("Забрал кого-то —\nдо рассвета не жди.", False),
    ("Назовёшь по имени —\nодного отпустит.", True),
]
RULES_SHORT = [("После трёх на лёд не ходи", False), ("Имя не называй", False), ("До рассвета не жди", False),
               ("Назовёшь имя — отпустит одного", False)]
POLL = (("ПОЛЗТИ", 68, hexc("3d8bff")), ("ТОПНУТЬ", 32, hexc("ff8a1f")))

ICE_SNOW = E3.ICE_SNOW
snow = E3.snow
world = E3.world
hole_ice = E3.hole_ice
prone_front = E3.prone_front

INK = hexc("2a3f8f")
PAPER = hexc("efe4c4")


# --------------------------------------------------------------------------- #
# Новые элементы
# --------------------------------------------------------------------------- #
def poll(ctx, k):
    """Плашка «ВЫ РЕШИЛИ» с реальными процентами, полоски заполняются."""
    a = sc.ease(k * 4) * (1 - sc.ease((k - 0.85) / 0.15))
    if a <= 0:
        return
    w, h = 560, 160
    x, y = 360 - w / 2, 150
    ui.rounded(ctx, x, y, w, h, 18)
    ctx.set_source_rgba(0.06, 0.07, 0.12, 0.88 * a)
    ctx.fill()
    ui.text_c(ctx, "ВЫ РЕШИЛИ", 360, y + 36, (0.85, 0.87, 0.95), 22, ui.FONT, alpha=a, shadow=False)
    for i, (name, pct, col) in enumerate(POLL):
        yy = y + 58 + i * 46
        ui.rounded(ctx, x + 22, yy, w - 44, 36, 10)
        ctx.set_source_rgba(1, 1, 1, 0.08 * a)
        ctx.fill()
        fill = (w - 44) * pct / 100 * sc.ease(k * 3 - 0.2)
        if fill > 4:
            ui.rounded(ctx, x + 22, yy, fill, 36, 10)
            ctx.set_source_rgba(*col, 0.95 * a)
            ctx.fill()
        ui.font(ctx, 20)
        ctx.set_source_rgba(1, 1, 1, a)
        ctx.move_to(x + 38, yy + 25)
        ctx.show_text(name + ("  ✓" if i == 0 else ""))
        ctx.move_to(x + w - 86, yy + 25)
        ctx.show_text(f"{pct}%")


def reeds(ctx, t, x0, y0, n=14, h=260, seed=0):
    """Сухой камыш с рогозом, качается на ветру, на макушках снег."""
    rnd = random.Random(seed)
    for i in range(n):
        x = x0 + i * rnd.uniform(18, 34)
        hh = h * rnd.uniform(0.6, 1.1)
        sway = 10 * math.sin(t * 1.4 + i * 0.7)
        line(ctx, [(x, y0), (x + sway * 0.4, y0 - hh * 0.5), (x + sway, y0 - hh)], hexc("8a7448"), 4, seed=4000 + seed + i)
        if i % 3 == 0:
            shape(ctx, rrect(x + sway - 7, y0 - hh - 4, 14, 40, 7), hexc("6b4a2a"), seed=4030 + seed + i, lw=3)
            shape(ctx, ell(x + sway, y0 - hh - 2, 8, 5), (0.95, 0.97, 1), None, seed=4060 + seed + i)
        else:
            line(ctx, [(x + sway, y0 - hh), (x + sway + 16, y0 - hh - 28)], hexc("a08a58"), 3, seed=4090 + seed + i)


def shore_near(ctx, t, k=0.0):
    """Берег крупно: мёрзлая земля с травой, сугробы, камыш, берёзы; позади озеро."""
    world(ctx, t, horizon=520, k=k, props=True)
    shape(ctx, [(-200, 900), (120, 860), (400, 880), (720, 840), (920, 860), (920, 1500), (-200, 1500)],
          hexc("e3e8f6"), seed=4100)
    shape(ctx, [(-200, 960), (200, 930), (520, 950), (920, 920), (920, 1500), (-200, 1500)], hexc("5a4a3a"), seed=4101)
    rnd = random.Random(4)
    for i in range(40):            # жухлая трава
        x, y = rnd.uniform(-50, 770), rnd.uniform(950, 1300)
        sway = 4 * math.sin(t * 2 + i)
        line(ctx, [(x, y), (x + 4 + sway, y - 26)], hexc("9a8a5a"), 3, seed=4110 + i)
    for i in range(8):             # камни в инее
        x, y = rnd.uniform(0, 720), rnd.uniform(980, 1260)
        shape(ctx, ell(x, y, 30, 18), hexc("6f7488"), seed=4160 + i)
        shape(ctx, ell(x - 4, y - 8, 20, 6), (0.92, 0.95, 1), None, seed=4170 + i)
    reeds(ctx, t, -40, 960, 10, 280, seed=1)
    reeds(ctx, t, 560, 950, 8, 240, seed=2)


def notebook_cover(ctx, t, k):
    """Старая тетрадь: картонная обложка в пятнах, детский почерк."""
    art.plain_rect(ctx, -200, -200, 1120, 1700, hexc("3b2a20"))
    for i in range(10):            # доски ящика
        line(ctx, [(-200, i * 140), (920, i * 140 + 10)], hexc("2a1c14"), 4, seed=4200 + i)
    ctx.save()
    ctx.translate(360, 640)
    ctx.rotate(-0.06 + 0.02 * math.sin(t * 0.5))
    shape(ctx, rrect(-250, -330, 500, 660, 14), hexc("5f7f6a"), seed=4210, lw=6)
    for i in range(14):            # потёртости и пятна
        r = random.Random(i)
        shape(ctx, ell(r.uniform(-220, 220), r.uniform(-300, 300), r.uniform(10, 40), r.uniform(8, 24)),
              (0.3, 0.35, 0.3, 0.3), None, seed=4220 + i)
    shape(ctx, rect(-250, -330, 40, 660), hexc("4a6655"), seed=4240, lw=4)
    shape(ctx, rrect(-170, -220, 360, 200, 8), hexc("e8dcc0"), seed=4241, lw=4)
    ui.font(ctx, 30)
    ctx.set_source_rgb(*INK)
    ctx.move_to(-150, -150)
    ctx.show_text("ПРАВИЛА")
    ctx.move_to(-150, -105)
    ctx.show_text("ДОННОГО")
    ui.font(ctx, 24, ui.FONT_MED)
    ctx.move_to(-150, -50)
    ctx.show_text("Миша, 1956 г.")
    # детская подпись «НЕ ОТКРЫВАТЬ» красным
    ui.font(ctx, 26)
    ctx.set_source_rgb(0.75, 0.15, 0.15)
    ctx.move_to(-150, 120)
    ctx.rotate(-0.1)
    ctx.show_text("НЕ ОТКРЫВАТЬ!")
    ctx.restore()
    # блесны и крючки вокруг
    for i, (x, y) in enumerate(((90, 220), (620, 300), (110, 1080), (600, 1120))):
        shape(ctx, ell(x, y, 22, 40), hexc("c9c9d0"), seed=4250 + i, lw=3.5)
        shape(ctx, [(x, y + 40), (x - 8, y + 60), (x + 8, y + 60)], hexc("d8473a"), seed=4255 + i, lw=2.5)
    art.radial_glow(ctx, 360, 560, 520, hexc("cfe0ff"), 0.15)


def notebook_page(ctx, t, rules, shown, k_last, neq):
    """Страница в линейку, пожелтевшая, правила синими чернилами, четвёртое — красным."""
    art.plain_rect(ctx, -200, -200, 1120, 1700, hexc("2a1c14"))
    ctx.save()
    ctx.translate(360, 640)
    ctx.rotate(0.03)
    shape(ctx, rect(-320, -560, 640, 1120), PAPER, seed=4300, lw=5)
    g = cairo.RadialGradient(0, 0, 200, 0, 0, 760)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0.45, 0.3, 0.1, 0.45)
    ctx.set_source(g)
    ctx.rectangle(-320, -560, 640, 1120)
    ctx.fill()
    for i in range(26):
        ctx.set_source_rgba(0.45, 0.6, 0.85, 0.35)
        ctx.set_line_width(1.5)
        ctx.move_to(-320, -470 + i * 40)
        ctx.line_to(320, -470 + i * 40)
        ctx.stroke()
    ctx.set_source_rgba(0.85, 0.3, 0.3, 0.5)
    ctx.move_to(-250, -560)
    ctx.line_to(-250, 560)
    ctx.stroke()
    for y in (-420, 0, 420):          # дырки на полях
        ctx.set_source_rgb(0.16, 0.11, 0.08)
        ctx.arc(-290, y, 12, 0, 2 * math.pi)
        ctx.fill()
    ui.font(ctx, 38)
    ctx.set_source_rgb(*INK)
    ctx.move_to(-200, -400)
    ctx.show_text("ПРАВИЛА ДОННОГО")
    line(ctx, [(-200, -385), (200, -380)], INK, 3, seed=4310)
    y = -300
    ys = []
    for i, (txt, danger) in enumerate(rules):
        lines = txt.split("\n")
        ys.append((y, y + 40 * (len(lines) - 1)))
        if i < shown:
            a = sc.ease(k_last * 2.5) if i == shown - 1 else 1.0
            col = (0.78, 0.12, 0.12) if danger else INK
            ui.font(ctx, 32)
            for j, ln in enumerate(lines):
                ctx.move_to(-200 + (1 - a) * 30, y + j * 40)
                ctx.set_source_rgba(*col, a)
                ctx.show_text((f"{i + 1}. " if j == 0 else "    ") + ln)
        y += 40 * len(lines) + 60
    if neq:
        y1, y2 = ys[1][0] - 12, ys[3][1] - 12
        ctx.set_source_rgb(0.78, 0.12, 0.12)
        ctx.set_line_width(4)
        ctx.move_to(255, y1)
        ctx.line_to(278, y1)
        ctx.line_to(278, y2)
        ctx.line_to(255, y2)
        ctx.stroke()
        ui.text_c(ctx, "≠", 292, (y1 + y2) / 2 + 14, (0.78, 0.12, 0.12), 46, "DejaVu Sans", shadow=False)
    # клякса и детские каракули на полях
    shape(ctx, ell(220, 380, 26, 18), (0.16, 0.24, 0.55, 0.8), None, seed=4320, amp=3)
    ctx.restore()


def child_drawing(ctx, t, k):
    """Последняя страница: детский рисунок цветными карандашами — Донный с острогой в голове."""
    art.plain_rect(ctx, -200, -200, 1120, 1700, hexc("2a1c14"))
    ctx.save()
    ctx.translate(360, 640)
    ctx.rotate(-0.02)
    shape(ctx, rect(-320, -560, 640, 1120), PAPER, seed=4400, lw=5)
    ui.font(ctx, 28, ui.FONT_MED)
    ctx.set_source_rgb(*INK)
    for j, s in enumerate(("Он забрал папу.", "Я всадил в него острогу.")):
        ctx.move_to(-240, -460 + j * 46)
        ctx.show_text(s)
    # рисунок: волны, огромная голова, глаза, острога
    for i in range(6):
        line(ctx, [(-260 + i * 90, 260), (-215 + i * 90, 240), (-170 + i * 90, 260)], (0.2, 0.4, 0.9), 5, seed=4410 + i,
             amp=2)
    shape(ctx, ell(0, 80, 200, 170), (0.65, 0.7, 0.8, 0.6), (0.2, 0.2, 0.3), 5, seed=4420, amp=4)
    for side in (-1, 1):
        shape(ctx, ell(side * 80, 40, 40, 40), (0.95, 0.9, 0.3, 0.8), (0.2, 0.2, 0.2), 4, seed=4421 + side, amp=3)
        ctx.set_source_rgb(0.1, 0.1, 0.1)
        ctx.arc(side * 80, 44, 9, 0, 2 * math.pi)
        ctx.fill()
    for i in range(10):
        x = -90 + i * 20
        line(ctx, [(x, 150), (x + 8, 180), (x + 16, 150)], (0.1, 0.1, 0.1), 3, seed=4430 + i, amp=1)
    reveal = sc.ease(k * 1.6)
    line(ctx, [(40, -60), (40 + 180 * reveal, -60 - 260 * reveal)], (0.45, 0.3, 0.15), 8, seed=4440, amp=2)
    for k2 in (-1, 0, 1):
        line(ctx, [(40 + k2 * 14, -60), (30 + k2 * 18, -20)], (0.5, 0.5, 0.55), 5, seed=4445 + k2)
    # маленький человечек с острогой
    line(ctx, [(-250, 300), (-250, 220)], (0.1, 0.1, 0.1), 4, seed=4450)
    shape(ctx, ell(-250, 200, 18, 18), None, (0.1, 0.1, 0.1), 4, seed=4451)
    ctx.restore()
    sc.vignette(ctx, 0.5)


def old_photo(ctx, t, k):
    """Старое фото: мужчина в ушанке с тёмной бородой и острогой. Подпись «Степан. 1955»."""
    art.plain_rect(ctx, -200, -200, 1120, 1700, hexc("2a1c14"))
    ctx.save()
    ctx.translate(360, 600)
    ctx.rotate(0.04)
    shape(ctx, rect(-260, -340, 520, 680), hexc("f2ead8"), seed=4500, lw=5)
    ctx.rectangle(-220, -300, 440, 540)
    ctx.save()
    ctx.clip()
    g = cairo.LinearGradient(0, -300, 0, 240)
    g.add_color_stop_rgb(0, *hexc("bfa57e"))
    g.add_color_stop_rgb(1, *hexc("7a6346"))
    ctx.set_source(g)
    ctx.paint()
    ctx.save()
    ctx.translate(0, -60)
    ctx.scale(0.95, 0.95)
    sepia_body = {"t": 0.0, "beard": 0.55, "brows": "neutral", "look": (0, 0), "blink": 0.0, "breath": False}
    old = dict(art.SHADE)
    art.SHADE["on"] = False
    A.ded_body(ctx, {"t": 0.0})
    A.ded_head(ctx, sepia_body)
    art.SHADE.update(old)
    ctx.restore()
    line(ctx, [(160, 240), (190, -260)], hexc("4a3a28"), 8, seed=4510)                 # острога
    for k2 in (-1, 0, 1):
        line(ctx, [(190 + k2 * 10, -260), (194 + k2 * 14, -300)], hexc("4a3a28"), 5, seed=4511 + k2)
    ctx.set_operator(cairo.OPERATOR_HSL_SATURATION)                                       # сепия: обесцветить
    ctx.set_source_rgb(0.5, 0.5, 0.5)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_MULTIPLY)
    ctx.set_source_rgba(0.9, 0.75, 0.5, 0.8)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    for i in range(14):                                                               # царапины
        r = random.Random(i)
        x = r.uniform(-220, 220)
        line(ctx, [(x, -300), (x + r.uniform(-20, 20), 240)], (1, 0.95, 0.85, 0.35), 1.5, seed=4520 + i)
    ctx.restore()
    ui.font(ctx, 30, ui.FONT_MED)
    ctx.set_source_rgb(*INK)
    ctx.move_to(-120, 300)
    ctx.rotate(-0.03)
    ctx.show_text("Папа. Степан. 1955")
    ctx.restore()
    sc.vignette(ctx, 0.6)


# --------------------------------------------------------------------------- #
# Кадры
# --------------------------------------------------------------------------- #
def shot_crawl_away(ctx, T):
    """Федя ползёт к берегу, позади — прорубь, рука тянет деда под воду."""
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 740), (340, 730))
    world(ctx, T.t, k=T.k)
    hole_ice(ctx, T.t, 520, 760, 170, 56)
    sink = sc.ease(T.k)
    ctx.save()
    ctx.rectangle(-300, -300, 1320, 760 + 300)
    ctx.clip()
    ctx.save()
    ctx.translate(520, 560 + 260 * sink)
    ctx.scale(0.42, 0.42)
    A.donny_hand(ctx, {"t": T.t})
    ctx.translate(0, -150)
    ctx.scale(0.4, 0.4)
    A.ded_body(ctx, {"t": T.t, "dangle": True, "arms": "up"})
    A.ded_head(ctx, {"t": T.t, "wet": True, "brows": "worried", "mouth_kind": "O", "look": (-1, 0.3)})
    ctx.restore()
    ctx.restore()
    ctx.save()
    ctx.translate(250 - 40 * T.k, 980)
    ctx.scale(0.62, 0.62)
    A.crawler(ctx, {"t": T.t, "brows": "worried", "mouth_kind": "O", "tears": True, "look": (-0.6, -0.4),
                    "blink": T.blink(0.3)}, "fedya")
    ctx.restore()
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.4)
    sc.vignette(ctx, 0.75)
    ctx.identity_matrix()
    if T.t < T.line_start(2) + 0.6 * T.line_dur(2):
        poll(ctx, T.t / (T.line_start(2) + 0.6 * T.line_dur(2)))


def shot_valenki_sink(ctx, T):
    """Крупно: валенки деда исчезают в чёрной воде, пузыри, лёд трескается."""
    sc.camera(ctx, T.k, 1.2, 1.35, (360, 760), (360, 780), shake=0.4 if T.lt < 0.4 else 0, t=T.t)
    world(ctx, T.t, props=False)
    hole_ice(ctx, T.t, 360, 900, 300, 100)
    d = sc.ease(T.k * 1.3)
    ctx.save()
    ctx.rectangle(-300, -300, 1320, 900 + 300)
    ctx.clip()
    for side in (-1, 1):
        ctx.save()
        ctx.translate(360 + side * 50, 880 + 220 * d)
        ctx.rotate(math.pi + side * 0.15)
        A.valenok(ctx, 0, 0, 1.0, color=A.VAL_D, galosh=False, side=side, seed=side + 70)
        ctx.restore()
    ctx.restore()
    for i in range(8):
        k = (T.t * 0.9 + i / 8) % 1.0
        ctx.set_source_rgba(0.85, 0.92, 1, 0.8 * (1 - k))
        ctx.set_line_width(2.5)
        ctx.arc(260 + i * 28, 900 - 30 * k, 6 + 10 * k, 0, 2 * math.pi)
        ctx.stroke()
    snow(ctx, T.t, 0.6)
    sc.grade(ctx, "cold", 0.35)
    sc.grade(ctx, "red", 0.3)
    sc.vignette(ctx, 0.85)


def shot_ground(ctx, T):
    """Варежка ложится на мёрзлую землю с травой — берег."""
    sc.camera(ctx, T.k, 1.15, 1.0, (360, 760), (360, 720))
    shore_near(ctx, T.t, T.k)
    A.mitten(ctx, 300, 1040 - 30 * (1 - sc.ease(T.k * 2)), 2.4, 0.3, A.MITT_F, seed=99)
    shape(ctx, [(160, 1180), (250, 1080), (340, 1100), (300, 1300), (150, 1300)], A.JACKET, seed=4600)
    snow(ctx, T.t, 0.7)
    sc.grade(ctx, "cold", 0.3)
    sc.vignette(ctx, 0.75)


def shot_far_eyes(ctx, T):
    """С берега: далеко на льду прорубь, в ней — светящиеся глаза Донного, туман."""
    sc.camera(ctx, T.k, 1.0, 1.25, (360, 640), (420, 620))
    world(ctx, T.t, horizon=520, k=T.k)
    hole_ice(ctx, T.t, 440, 700, 110, 34, ripple=True)
    for side in (-1, 1):
        art.radial_glow(ctx, 440 + side * 30, 690, 40, hexc("f4eec0"), 0.7)
        shape(ctx, ell(440 + side * 30, 690, 9, 9), hexc("f6f0c4"), None, seed=4610 + side)
    for i in range(8):
        a = 0.3 + 0.7 * max(0.0, math.sin(T.t * 3 - i * 0.5)) ** 2
        art.radial_glow(ctx, 380 + i * 17, 706, 10, hexc("7ff0ff"), 0.6 * a)
    A.horizon_fog(ctx, T.t, 700)
    reeds(ctx, T.t, -40, 1300, 14, 420, seed=3)
    reeds(ctx, T.t, 520, 1300, 10, 380, seed=4)
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.45)
    sc.vignette(ctx, 0.85)


def shot_phone(ctx, T):
    """Федя на берегу (стоит на коленях), телефон у уха, плашка «нет сети»."""
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 700), (360, 670))
    sc.blurred(ctx, lambda c: shore_near(c, T.t))
    ctx.save()
    ctx.translate(360, 560)
    ctx.scale(1.5, 1.5)
    A.fedya_body(ctx, {"t": T.t, "arms": "down", "pose": "stand"})
    A.fedya_head(ctx, {"t": T.t, "brows": "worried", "mouth_kind": "frown", "look": (0.5, 0.2), "tears": True,
                       "blink": T.blink(0.4)})
    shape(ctx, rrect(112, -50, 50, 92, 8), hexc("26262e"), seed=4620)
    A.mitten(ctx, 140, 60, 1.0, -1.2, A.MITT_F, seed=98)
    ctx.restore()
    snow(ctx, T.t)
    sc.grade(ctx, "cold", 0.3)
    sc.vignette(ctx, 0.75)
    ctx.identity_matrix()
    ui.no_signal(ctx, T.lt / 2.0, "Мама", "Самара · 1 900 км")


def shot_box(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.15, (360, 640), (360, 600))
    notebook_cover(ctx, T.t, T.k)
    sc.grade(ctx, "warm", 0.2)
    sc.vignette(ctx, 0.75)


def shot_rules(ctx, T):
    sc.camera(ctx, T.k, 1.05, 1.0, (360, 640), (360, 640))
    notebook_page(ctx, T.t, RULES, T.rules_shown, T.rules_k, T.neq)
    sc.vignette(ctx, 0.45)


def shot_drawing(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.12, (360, 600), (380, 640))
    child_drawing(ctx, T.t, T.k)


def shot_fork(ctx, T):
    """Донный в проруби крупно, камера наезжает на острогу в голове, блик на металле."""
    sc.camera(ctx, T.k, 1.0, 1.9, (360, 700), (400, 470), shake=0.15, t=T.t)
    world(ctx, T.t, props=False)
    hole_ice(ctx, T.t, 360, 1020, 300, 100, ripple=False)
    ctx.save()
    ctx.rectangle(-300, -300, 1320, 1020 + 300)
    ctx.clip()
    ctx.save()
    ctx.translate(360, 760)
    ctx.scale(0.9, 0.9)
    A.donny_face(ctx, {"t": T.t, "jaw": 0.15, "look": -0.2})
    ctx.restore()
    ctx.restore()
    gl = max(0.0, math.sin(T.t * 3)) ** 6
    art.radial_glow(ctx, 432, 430, 70, (1, 1, 1), 0.6 * gl)
    shape(ctx, [(60, 1010), (660, 1010), (650, 1080), (70, 1080)], hexc("070d1e"), None, seed=4630)
    snow(ctx, T.t, 0.5)
    sc.grade(ctx, "cold", 0.35)
    sc.grade(ctx, "red", 0.25)
    sc.vignette(ctx, 0.85)


def shot_photo(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.15, (360, 600), (360, 560))
    old_photo(ctx, T.t, T.k)


def shot_monster_rise(close=0.0):
    def fn(ctx, T):
        sc.camera(ctx, T.k, 1.0 + 0.25 * close, 1.1 + 0.3 * close, (360, 740 - 60 * close), (360, 720 - 60 * close))
        world(ctx, T.t, k=T.k, props=close < 0.5)
        hole_ice(ctx, T.t, 360, 1020, 300, 100, ripple=False)
        rise = sc.ease(T.k * 1.5)
        ctx.save()
        ctx.rectangle(-300, -300, 1320, 1020 + 300)
        ctx.clip()
        ctx.save()
        ctx.translate(360, 900 - 140 * rise - 60 * close)
        ctx.scale(0.9 + 0.25 * close, 0.9 + 0.25 * close)
        A.donny_face(ctx, {"t": T.t, "jaw": 0.2 + 0.6 * T.env("donny"), "look": 0.1})
        ctx.restore()
        ctx.restore()
        shape(ctx, [(60, 1010), (660, 1010), (650, 1080), (70, 1080)], hexc("070d1e"), None, seed=4640)
        sc.ripples(ctx, T.t, 160, 1030, 400, 6, seed=4, color=(0.6, 0.7, 0.9))
        art.drops(ctx, T.t, 360, 900, n=8, spread=260, speed=260, fall=150, seed=23)
        if close:
            # рука с дедом рядом с головой
            ctx.save()
            ctx.translate(600, 900)
            ctx.scale(0.5, 0.5)
            A.donny_hand(ctx, {"t": T.t})
            ctx.translate(0, -150)
            ctx.scale(0.36, 0.36)
            A.ded_body(ctx, {"t": T.t, "dangle": True})
            A.ded_head(ctx, {"t": T.t, "wet": True, "brows": "worried", "blink": 1.0 if (T.t % 3) < 1.5 else 0.0})
            ctx.restore()
        snow(ctx, T.t, 0.6)
        sc.grade(ctx, "cold", 0.35)
        sc.grade(ctx, "red", 0.35 + 0.5 * close)
        sc.vignette(ctx, 0.9)
    return fn


def shot_fedya(red=0.0, panel=False, tears=True):
    def fn(ctx, T):
        sc.camera(ctx, T.k, 1.0, 1.1, (360, 680), (360, 650))
        sc.blurred(ctx, lambda c: shore_near(c, T.t))
        ctx.save()
        ctx.translate(360, 600)
        ctx.scale(2.0, 2.0)
        A.fedya_body(ctx, {"t": T.t, "arms": "down"})
        A.fedya_head(ctx, {"t": T.t, "brows": "worried", "mouth_kind": "O", "wide": 1.15, "tears": tears,
                           "look": (0.4 * math.sin(T.t * 1.3), 0.2), "sweat": True, "blink": T.blink(0.6)})
        ctx.restore()
        snow(ctx, T.t, 0.6)
        sc.grade(ctx, "cold", 0.3)
        if red:
            sc.grade(ctx, "red", red * sc.ease(T.k * 2))
        sc.vignette(ctx, 0.8)
        if panel:
            ctx.identity_matrix()
            ui.rules_panel(ctx, RULES_SHORT, highlight=(1, 2), title="ПРАВИЛА ДОННОГО", y=150, a=sc.ease(T.lt * 3))
    return fn


def pic_name(ctx, w, h):
    A.sky_alive(ctx, 1.0)
    art.plain_rect(ctx, -10, h * 0.75, w + 20, h, ICE_SNOW)
    ctx.save()
    ctx.translate(w / 2, h * 0.24)
    ctx.scale(0.44, 0.44)
    A.fedya_stand(ctx, {"t": 0.4, "brows": "angry", "mouth": 1.0, "arms": "up"})
    ctx.restore()
    ui.text_c(ctx, "«СТЕПАН!»", w / 2, h * 0.16, ui.BLUE, 30, ui.FONT, outline=6)


def pic_wait(ctx, w, h):
    art.plain_rect(ctx, 0, 0, w, h, hexc("1a1230"))
    g = cairo.LinearGradient(0, h * 0.5, 0, h)
    g.add_color_stop_rgba(0, 1, 0.6, 0.3, 0)
    g.add_color_stop_rgba(1, 1, 0.6, 0.3, 0.5)
    ctx.set_source(g)
    ctx.paint()
    art.plain_rect(ctx, -10, h * 0.78, w + 20, h, hexc("8a8fb8"))
    ctx.save()
    ctx.translate(w / 2, h * 0.3)
    ctx.scale(0.42, 0.42)
    A.fedya_stand(ctx, {"t": 0.2, "brows": "worried", "mouth_kind": "frown", "tears": True})
    ctx.restore()
    for side in (-1, 1):
        art.radial_glow(ctx, w * 0.5 + side * 20, h * 0.86, 20, hexc("f4eec0"), 0.8)


def shot_final(ctx, T):
    ui.final_choice(ctx, T.lt / 2.5, pic_name, pic_wait, "НАЗВАТЬ ИМЯ", "ЖДАТЬ",
                    "нарушить правило 2", "нарушить правило 3")


SHOTS = [
    (1, 0.0, shot_crawl_away),
    (2, 0.45, shot_valenki_sink, "cut"),
    (3, 0.0, shot_ground),
    (4, 0.0, shot_far_eyes),
    (5, 0.0, shot_phone),
    (6, 0.0, shot_box),
    (8, 0.0, shot_rules),
    (12, 0.0, shot_drawing),
    (13, 0.0, shot_fork, "cut"),
    (14, 0.0, shot_photo),
    (15, 0.0, shot_monster_rise(0.0)),
    (16, 0.0, shot_fedya(0.4, panel=True)),
    (17, 0.0, shot_monster_rise(1.0), "cut"),
    (18, 0.0, shot_fedya(0.8)),
    (18, 1.0, shot_final),
]

SFX = [
    (1, 0.2, "creak", 0.7),
    (2, 0.0, "crack", 0.9), (2, "word:5", "splash", 0.9),
    (4, 0.0, "boom", 0.5),
    (5, "word:2", "busy", 0.6),
    (6, 0.2, "whoosh", 0.4),
    (8, 0.0, "whoosh", 0.4), (9, 0.0, "whoosh", 0.4), (10, 0.0, "whoosh", 0.4), (11, 0.0, "whoosh", 0.5),
    (12, "end", "drip", 0.5),
    (13, 0.0, "boom", 0.7),
    (14, "end", "thud", 0.6),
    (15, 0.0, "splash", 0.5),
    (17, 0.0, "boom", 0.8), (17, "end", "crack", 0.7),
    (18, "end", "boom", 0.6),
]

MARKS = {}

BEDS = {
    "wind": [(1, 0.6), (3, 0.5), (6, 0.25), (8, 0.15), (13, 0.35), (15, 0.4), (18, 0.3)],
    "drone": (1, 0.6),
    "heartbeat": (15, 0.85),
}


def clock(T):
    sec = 3 * 3600 + 34 + int(T.t)          # часть 1 закончилась около 03:00:31
    sec %= 24 * 3600
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}", 0


def overlays(ctx, T):
    if T.line_start(15) <= T.t < T.line_start(18):
        words17 = T.tl.lines[17]["words"]
        n = 1 if T.t < T.line_start(17) else (2 if T.t < words17[3][0] else 3)
        if not (T.line_start(16) <= T.t < T.line_start(17)):      # пока на экране правила — без счётчика
            ui.counter(ctx, n, "«СКАЖИ ИМЯ»", y=160, pulse=0.0)


def rules_state(T):
    shown, k = 0, 1.0
    for i, lid in enumerate((8, 9, 10, 11)):
        if T.t >= T.line_start(lid):
            shown, k = i + 1, (T.t - T.line_start(lid)) / 0.5
    neq = T.t >= T.line_start(11) + 0.6 * T.line_dur(11)
    return shown, min(1.0, k), neq
