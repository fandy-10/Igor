"""
Серия 2. «Папа дома».

Герой: Ваня, 10 лет: волосы торчком, круглые уши, пластырь на носу, оранжевая толстовка.
Наставник: папа Серёга: крупный, щетина, тельняшка, жилетка.
Монстр: Двойник — точная копия родного человека, но кожа бледно-голубая, иней на волосах и бровях,
        не моргает, слишком широкая улыбка, изо рта пар. Узнаваемый звук: три стука и треск инея.
Место: частный дом в посёлке, зимняя ночь. Тёплое — прихожая с лампочкой, холодное — заснеженная улица.
Укрытие: кладовка; рот заклеен пластырем («он запомнит голос»).
Ловушка: правило 3 «даже мне не открывай» ≠ правило 4 «назовёт „Пончик“ — открывай».
"""
from __future__ import annotations

import math
import os
import random

import cairo

import art
import scenes as sc
import ui
from art import hexc, shape, line, ell, rect, rrect

TITLE = "Папа дома — часть 1"
NARRATOR_VOICE = "8623fc746f89406ebc201ac1ab9c2e4a"   # голос диктора (fish.audio)


def fish(role: str, default: str = "auto", **auto):
    """Голос Fish Audio. Переопределяется переменной FISH_VOICE_<РОЛЬ> (в Actions: Variables)."""
    return {"engine": "fish", "voice": os.environ.get(f"FISH_VOICE_{role}") or default, **auto}


ROLES = {
    "narrator": {   # Ваня рассказывает
        "color": ui.WHITE,
        "voices": [
            fish("NARRATOR", NARRATOR_VOICE),
            {"engine": "silero", "voice": "eugene"},
            {"engine": "piper", "voice": "denis"},
            {"engine": "silent", "voice": "-", "cps": 14.5},
        ],
        "fx": "highpass=f=90,acompressor=threshold=-20dB:ratio=3:attack=5:release=80",
    },
    "papa": {
        "color": hexc("FFB347"),
        "voices": [
            fish("PAPA", tags=["male", "middle-aged"], slot="papa",
                 # не берём клоны голосов реальных людей (блогеры, политики) и «мемные» голоса
                 exclude_tags=["social-media", "entertainment", "character-voice", "meme", "celebrity",
                               "parody", "funny", "gaming"],
                 prefer_tags=["calm", "deep", "narration", "conversational", "warm"]),
            {"engine": "silero", "voice": "aidar"},
            {"engine": "piper", "voice": "dmitri"},
            {"engine": "silent", "voice": "-", "cps": 13},
        ],
        "fx": "highpass=f=70,acompressor=threshold=-20dB:ratio=3",
    },
    "double": {     # Двойник: голос папы, но «неправильный»
        "color": ui.BLUE,
        "same_as": "papa",
        "fx": "asetrate=48000*0.95,aresample=48000,atempo=0.97,"
              "chorus=0.6:0.85:35|50:0.35|0.3:0.3|0.45:1.5|1.1,aecho=0.8:0.55:80|160:0.3|0.18,"
              "lowpass=f=5500,volume=1.25",
    },
}

LINES = [
    dict(id=1, role="narrator", text="Папа заклеил мне рот пластырем. А через минуту в дверь постучал… папа.", pause=0.25),
    dict(id=2, role="double", text="Ванёк, открой. Это я.", pause=0.35),
    dict(id=3, role="narrator", text="В нашем посёлке его зовут *Двойник*. Он приходит в облике родных. "
                                     "Кто ему откроет — *пропадает*.", pause=0.25),
    dict(id=4, role="narrator", text="Звоню маме. *Нет сети*.", pause=0.3),
    dict(id=5, role="papa", text="Правила. Первое: *ни слова*, он запомнит голос.", pause=0.1),
    dict(id=6, role="papa", text="Второе: в окно не смотри.", pause=0.1),
    dict(id=7, role="papa", text="Третье: я выйду — дверь не открывай. *Даже мне*.", pause=0.1),
    dict(id=8, role="papa", text="Четвёртое: назовёт тебя «Пончик» — *открывай*. Так зову только я.", pause=0.3),
    dict(id=9, role="narrator", text="Потом папа взял фонарь и вышел к калитке.", pause=0.3),
    dict(id=10, role="narrator", text="Ровно в три *всё стихло*. Я слышал своё сердце.", pause=0.3),
    dict(id=11, role="narrator", text="На окне проступило *лицо* из инея. И снова — три стука.", pause=1.15),
    dict(id=12, role="double", text="Пончик, открывай. Это папа.", pause=0.35),
    dict(id=13, role="narrator", text="Он знает слово, которое знал *только папа*.", pause=0.3),
    dict(id=14, role="double", text="Пончик, я только что приехал. *Кто тогда был с тобой*?", pause=0.5),
    dict(id=15, role="narrator", text="Открою — нарушу *третье*. Не открою — *четвёртое*.", pause=0.3),
    dict(id=16, role="double", text="По-о-нчик.", pause=0.6),
    dict(id=17, role="narrator", text="Что мне делать?", pause=3.0),
]

RULES = [
    ("НИ СЛОВА.\nОН ЗАПОМНИТ ГОЛОС.", False),
    ("В ОКНО НЕ СМОТРИ.", False),
    ("Я ВЫЙДУ — ДВЕРЬ\nНЕ ОТКРЫВАЙ. ДАЖЕ МНЕ.", False),
    ("НАЗОВЁТ «ПОНЧИК» —\nОТКРЫВАЙ.", True),
]
RULES_SHORT = [("Ни слова", False), ("В окно не смотри", False), ("Дверь не открывай. Даже мне", False),
               ("Назовёт «Пончик» — открывай", False)]


# --------------------------------------------------------------------------- #
# Фоны
# --------------------------------------------------------------------------- #
WALLPAPER = hexc("b48a5a")
DOOR_RED = hexc("7a3a2e")


def snow(ctx, t, density=1.0, alpha=0.8, area=(0, 0, 720, 1280), speed=90, seed=0):
    x0, y0, w, h = area
    rnd = random.Random(seed)
    for i in range(int(110 * density)):
        rx, ry, rs = rnd.random(), rnd.random(), rnd.random()
        sp = speed * (0.6 + 0.8 * rs)
        y = y0 + (ry * h + t * sp) % h
        x = x0 + (rx * w + 18 * math.sin(t * 1.3 + i)) % w
        ctx.set_source_rgba(1, 1, 1, alpha * (0.4 + 0.6 * rs))
        ctx.arc(x, y, 1.6 + 2.6 * rs, 0, 2 * math.pi)
        ctx.fill()


def frost_ferns(ctx, x, y, w, h, amount=1.0, seed=3):
    """Морозные узоры по углам окна."""
    rnd = random.Random(seed)
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    for cx, cy, ax in ((x, y + h, -0.8), (x + w, y + h, -2.3), (x, y, 0.8), (x + w, y, 2.3)):
        for i in range(int(9 * amount)):
            ang = ax + rnd.uniform(-0.6, 0.6)
            ln = rnd.uniform(40, 120) * amount
            pts = [(cx, cy)]
            px, py = cx, cy
            for k in range(5):
                px += math.cos(ang) * ln / 5
                py -= math.sin(ang) * ln / 5 if cy > y else -math.sin(ang) * ln / 5
                pts.append((px + rnd.uniform(-4, 4), py))
            line(ctx, pts, (0.9, 0.96, 1.0, 0.75), 3, seed=950 + i, amp=0.6)
    ctx.restore()


def frost_window(ctx, x, y, w, h, t, face_k=0.0, frost=1.0):
    shape(ctx, rect(x - 18, y - 18, w + 36, h + 36), hexc("e9e4d8"), seed=960)       # белая рама
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgb(0, *hexc("0e1430"))
    g.add_color_stop_rgb(1, *hexc("2b3a6a"))
    ctx.set_source(g)
    ctx.paint()
    art.plain_rect(ctx, x, y + h * 0.7, w, h * 0.3, hexc("c9d4ee"))
    for i in range(6):
        shape(ctx, rect(x + 6 + i * w / 6, y + h * 0.58, 10, h * 0.16), hexc("1a2038"), None, seed=961 + i)
    snow(ctx, t, 0.25, 0.9, area=(x, y, w, h), seed=7)
    if face_k > 0:
        a = min(1.0, face_k)
        cx, cy = x + w / 2, y + h * 0.42
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(0.9, 0.9)
        shape(ctx, ell(0, 0, 70, 84), (0.85, 0.93, 1.0, 0.35 * a), (0.95, 0.98, 1, 0.9 * a), 4, seed=962, amp=1.6)
        for side in (-1, 1):
            shape(ctx, ell(side * 26, -12, 14, 16), (0.05, 0.08, 0.18, 0.9 * a), (0.95, 0.98, 1, a), 3, seed=963 + side)
        shape(ctx, [(-40, 30), (40, 30), (26, 48), (0, 54), (-26, 48)], (0.05, 0.08, 0.18, 0.85 * a),
              (0.95, 0.98, 1, a), 3, seed=965)
        ctx.restore()
    ctx.restore()
    frost_ferns(ctx, x, y, w, h, frost)
    shape(ctx, rect(x + w / 2 - 6, y, 12, h), hexc("e9e4d8"), seed=966, lw=4)
    shape(ctx, rect(x, y, w, h), None, seed=967)


def front_door(ctx, x, y, w, h, cold=0.0, chain=True):
    shape(ctx, rect(x - 16, y - 16, w + 32, h + 16), hexc("4a2f1c"), seed=970)
    shape(ctx, rect(x, y, w, h), DOOR_RED, seed=971)
    # дерматин с пуговками «ромбами»
    ctx.save()
    ctx.rectangle(x + 8, y + 8, w - 16, h - 16)
    ctx.clip()
    for i in range(-6, 10):
        line(ctx, [(x + i * 50, y), (x + i * 50 + h * 0.5, y + h)], hexc("5e2a21"), 2.5, seed=972 + i, amp=0.3)
        line(ctx, [(x + i * 50 + h * 0.5, y), (x + i * 50, y + h)], hexc("5e2a21"), 2.5, seed=990 + i, amp=0.3)
    ctx.restore()
    for r in range(1, 11):
        for c in range(1, 5):
            px, py = x + c * w / 5, y + r * h / 11
            ctx.set_source_rgb(*hexc("c9a646"))
            ctx.arc(px, py, 4, 0, 2 * math.pi)
            ctx.fill()
    shape(ctx, ell(x + w / 2, y + h * 0.28, 10, 10, n=14), hexc("1a1a22"), seed=1010, lw=3)   # глазок
    shape(ctx, rrect(x + w - 40, y + h * 0.5, 22, 50, 6), hexc("c9a646"), seed=1011, lw=3)     # ручка
    if chain:
        line(ctx, [(x + w - 20, y + h * 0.4), (x + w + 4, y + h * 0.44), (x + w + 14, y + h * 0.4)],
             hexc("9a9aa2"), 4, seed=1012)
    if cold > 0:
        art.plain_rect(ctx, x, y + h - 6, w, 8, (0.75, 0.86, 1.0, 0.9 * cold))
        art.radial_glow(ctx, x + w / 2, y + h, 300, hexc("9fc3ff"), 0.4 * cold)


def bulb(ctx, x, y, lit=1.0, t=0.0):
    line(ctx, [(x, -200), (x, y - 30)], hexc("1a1a1a"), 3, seed=1020)
    if lit > 0:
        fl = 1 + 0.04 * math.sin(t * 23)
        art.radial_glow(ctx, x, y, 420 * fl, hexc("ffd27a"), 0.28 * lit)
        art.radial_glow(ctx, x, y, 90, hexc("fff2c2"), 0.6 * lit)
    shape(ctx, rect(x - 12, y - 34, 24, 18), hexc("3a3a3a"), seed=1021, lw=3)
    shape(ctx, ell(x, y, 22, 26), (1, 0.95, 0.75) if lit > 0 else (0.6, 0.62, 0.66), seed=1022, lw=4)


def hall(ctx, t, lit=1.0, cold=0.0, face_k=0.0, frost=1.0, door_open=0.0, outside=None):
    """Прихожая частного дома: обои, дверь в дерматине, вешалка, окно с инеем, лампочка."""
    art.plain_rect(ctx, -300, -300, 1320, 1300, WALLPAPER)
    for i in range(-5, 18):
        art.plain_rect(ctx, i * 60, -300, 18, 1300, hexc("a67d4f"))
        for j in range(0, 14):
            ctx.set_source_rgba(*hexc("8f6a42"), 0.8)
            ctx.save()
            ctx.translate(i * 60 + 39, j * 80 + (40 if i % 2 else 0))
            ctx.rotate(math.pi / 4)
            ctx.rectangle(-5, -5, 10, 10)
            ctx.restore()
            ctx.fill()
    art.plain_rect(ctx, -300, 760, 1320, 230, hexc("6b4426"))
    line(ctx, [(-300, 760), (1020, 760)], art.OUT, 5, seed=1030)
    for i in range(-5, 18):
        line(ctx, [(i * 70, 766), (i * 70, 980)], hexc("553419"), 3, seed=1031 + i)
    if door_open > 0 and outside is not None:
        ctx.save()
        ctx.rectangle(250, 360, 220, 620)
        ctx.clip()
        outside(ctx)
        ctx.restore()
        ctx.save()
        ctx.translate(250, 0)
        ctx.scale(1 - 0.85 * door_open, 1)
        ctx.translate(-250, 0)
        front_door(ctx, 250, 360, 220, 620, 0)
        ctx.restore()
    else:
        front_door(ctx, 250, 360, 220, 620, cold)
    # вешалка с ватником и ушанкой
    shape(ctx, rect(20, 400, 180, 18), hexc("4a2f1c"), seed=1050)
    shape(ctx, [(60, 418), (150, 418), (176, 700), (34, 700)], hexc("3d4a30"), seed=1051)
    line(ctx, [(105, 430), (105, 700)], art.OUT, 3, seed=1052)
    shape(ctx, ell(150, 380, 46, 30), hexc("5a4436"), seed=1053)
    frost_window(ctx, 540, 300, 150, 230, t, face_k, frost)
    sc.floor(ctx, 980, 1500)
    shape(ctx, ell(360, 1080, 230, 70), hexc("8a3b2e"), seed=1060)
    shape(ctx, ell(360, 1080, 170, 50), hexc("b5683f"), seed=1061, lw=3)
    bulb(ctx, 380, 180, lit, t)


def village(ctx, t):
    """Зимний посёлок ночью: снег, дома с белыми крышами, фонарь, туман."""
    sc.sky(ctx, hexc("0a0f26"), hexc("25305c"))
    art.radial_glow(ctx, 560, 150, 160, hexc("c8d4ff"), 0.22)
    shape(ctx, ell(560, 150, 36, 36), hexc("e3e8f6"), None, seed=1070)
    for i, (x, y, w, h, lit) in enumerate(((-60, 600, 220, 170, True), (230, 560, 180, 140, False),
                                           (520, 590, 240, 180, True))):
        sc.house(ctx, x, y, w, h, lit, seed=i * 3)
        shape(ctx, [(x - 24, y + 4), (x + w / 2, y - h * 0.58), (x + w + 24, y + 4), (x + w / 2, y - h * 0.42)],
              hexc("e8eefc"), seed=1071 + i, lw=4)
    shape(ctx, [(-200, 760), (920, 740), (920, 1500), (-200, 1500)], hexc("c3cee8"), seed=1075)
    # дорога
    shape(ctx, [(300, 760), (420, 760), (700, 1500), (20, 1500)], hexc("aab6d4"), seed=1076)
    for i in range(16):                       # забор
        shape(ctx, rect(-60 + i * 30, 780, 14, 90), hexc("2a2436"), seed=1077 + i, lw=3)
    # фонарь
    line(ctx, [(600, 1050), (600, 700), (560, 690)], hexc("1b1b26"), 7, seed=1095)
    art.radial_glow(ctx, 560, 700, 240, hexc("ffd98a"), 0.3)
    shape(ctx, ell(560, 700, 14, 10), hexc("ffe6a8"), seed=1096, lw=3)
    for i in range(3):                        # туман
        y = 820 + i * 60
        ctx.set_source_rgba(0.85, 0.9, 1, 0.12)
        ctx.rectangle(-200, y + 10 * math.sin(t * 0.4 + i), 1120, 40)
        ctx.fill()
    snow(ctx, t, 1.0, 0.85)


def pantry_pov(ctx, t, inner, slit_w=160):
    """Вид из кладовки через щель приоткрытой двери."""
    ctx.save()
    pts = [(360 - slit_w / 2, -100), (360 + slit_w / 2, -100), (360 + slit_w / 2 + 6, 640),
           (360 + slit_w / 2, 1380), (360 - slit_w / 2, 1380), (360 - slit_w / 2 - 6, 640)]
    art.path_smooth(ctx, art._jitter(art._resample(pts, True), True, 7, 1.5), True)
    ctx.clip()
    inner(ctx)
    ctx.restore()
    for side in (-1, 1):
        xe = 360 + side * slit_w / 2
        shape(ctx, [(xe, -100), (xe + side * 6, 640), (xe, 1380), (xe + side * 900, 1380), (xe + side * 900, -100)],
              hexc("2a1a10"), art.OUT, 8, seed=1100 + side, amp=1.5)
        for j in range(1, 4):
            xx = xe + side * j * 110
            line(ctx, [(xx, -100), (xx, 1380)], hexc("1b100a"), 5, seed=1102 + j * side)
    # полка с банками в темноте слева
    for i in range(3):
        shape(ctx, rrect(40 + i * 70, 820, 56, 84, 10), (0.55, 0.3, 0.2, 0.55), seed=1110 + i, lw=4)


def full_papa(ctx, T, x, y, s, **st):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    art.legs(ctx, 370, felt=st.get("double", False))
    st.setdefault("t", T.t)
    st.setdefault("blink", 0.0 if st.get("double") else T.blink(0.8))
    art.papa(ctx, st)
    ctx.restore()


def vanya_at(ctx, T, x, y, s, **st):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    st.setdefault("t", T.t)
    st.setdefault("blink", T.blink(0.2))
    art.vanya(ctx, st)
    ctx.restore()


# --------------------------------------------------------------------------- #
# Кадры
# --------------------------------------------------------------------------- #
def shot_hook(ctx, T):
    sc.camera(ctx, T.k, 1.25, 1.1, (380, 620), (380, 600))
    hall(ctx, T.t)
    tape_k = 0 if T.lt < 0.35 else 1 if T.lt < 0.9 else 2
    vanya_at(ctx, T, 250, 640, 0.95, tape=tape_k, brows="worried", wide=1.15, look=(0.8, -0.3))
    full_papa(ctx, T, 520, 470, 0.95, brows="angry", mouth=0.1, look=(-1, 0.3), arms=False)
    # рука папы с пластырем у рта Вани
    reach = sc.ease(T.lt / 0.3)
    hx, hy = 520 - 140 * reach - 120, 690
    shape(ctx, [(520 - 160, 600), (520 - 120, 640), (hx + 30, hy + 18), (hx + 10, hy - 16)], art.STRIPE, seed=1200)
    shape(ctx, ell(hx, hy, 26, 22), art.SKIN_PAPA, seed=1201, lw=4)
    sc.grade(ctx, "warm", 0.8)
    sc.vignette(ctx, 0.6)


def shot_both_look_door(ctx, T):
    knocks = T.sfx_times("knock")
    sh = max([1.0 - (T.t - tm) / 0.25 for tm in knocks if 0 <= T.t - tm < 0.25] + [0])
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 640), (360, 620), shake=sh, t=T.t)
    sc.blurred(ctx, lambda c: hall(c, T.t))
    vanya_at(ctx, T, 230, 760, 1.45, tape=2, brows="worried", wide=1.2, look=(1, -0.2))
    ctx.save()
    ctx.translate(560, 560)
    ctx.scale(1.5, 1.5)
    art.papa(ctx, {"t": T.t, "shh": True, "brows": "worried", "look": (-1, -0.2), "blink": T.blink(0.6)})
    ctx.restore()
    for i, tm in enumerate(knocks[:3]):
        if 0 <= T.t - tm < 0.8:
            ui.sound_marks(ctx, 380, 300 + i * 70, (T.t - tm) / 0.8, "ТУК", 42)
    sc.grade(ctx, "warm", 0.7)
    sc.vignette(ctx, 0.65)


def shot_door_voice(ctx, T):
    sc.camera(ctx, T.k, 1.35, 1.6, (360, 640), (360, 620))
    hall(ctx, T.t, cold=0.8)
    # силуэт за глазком: тень ног под дверью
    for dx in (-40, 40):
        art.plain_rect(ctx, 360 + dx - 22, 974, 44, 6, (0.05, 0.07, 0.14, 0.9))
    sc.grade(ctx, "warm", 0.4)
    sc.grade(ctx, "night", 0.35)
    sc.vignette(ctx, 0.75)


def shot_village(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.2, (360, 700), (360, 760))
    village(ctx, T.t)
    walk = sc.ease(T.k)
    full_papa(ctx, T, 380 - 30 * walk, 700 + 150 * walk, 0.35 + 0.25 * walk, double=True, arms=True)
    snow(ctx, T.t + 2, 0.6, 0.9, seed=9)
    sc.grade(ctx, "cold", 0.55)
    sc.vignette(ctx, 0.8)


def shot_open_house(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.15, (360, 640), (360, 680))
    sc.sky(ctx, hexc("0a0f26"), hexc("25305c"))
    shape(ctx, [(-200, 980), (920, 960), (920, 1500), (-200, 1500)], hexc("c3cee8"), seed=1210)
    shape(ctx, rect(60, 420, 600, 560), hexc("2a2230"), seed=1211)
    shape(ctx, [(20, 430), (360, 160), (700, 430)], hexc("e8eefc"), seed=1212)
    # распахнутая дверь, внутри тёплый свет, никого
    shape(ctx, rect(270, 560, 180, 420), hexc("ffd27a"), seed=1213)
    art.radial_glow(ctx, 360, 900, 380, hexc("ffd27a"), 0.35)
    shape(ctx, [(360 - 10, 1500), (360 + 10, 1500), (450, 980), (270, 980)], (1, 0.85, 0.5, 0.25), None, seed=1214)
    sw = 0.85 + 0.05 * math.sin(T.t * 2)
    shape(ctx, [(270, 560), (270 - 130 * sw, 600), (270 - 130 * sw, 1010), (270, 980)], DOOR_RED, seed=1215)
    snow(ctx, T.t, 1.0, 0.85)
    sc.grade(ctx, "cold", 0.45)
    sc.vignette(ctx, 0.8)


def shot_phone(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.1, (360, 700), (360, 660))
    sc.blurred(ctx, lambda c: hall(c, T.t))
    ctx.save()
    ctx.translate(360, 740)
    ctx.scale(2.0, 2.0)
    art.vanya(ctx, {"t": T.t, "tape": 2, "brows": "worried", "blink": T.blink(0.4), "look": (0.6, 0.2), "arms": False})
    shape(ctx, rrect(104, -40, 46, 86, 8), hexc("26262e"), seed=1220)
    shape(ctx, ell(128, 60, 26, 30), art.SKIN_VANYA, seed=1221, lw=4)
    ctx.restore()
    sc.grade(ctx, "warm", 0.6)
    sc.vignette(ctx, 0.7)
    ui.no_signal(ctx, T.lt / 2.5, "Мама", "Новый Уренгой · 2 400 км")


def shot_papa_rules(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.06, (360, 640), (360, 610))
    sc.blurred(ctx, lambda c: hall(c, T.t))
    ctx.save()
    ctx.translate(360, 620)
    ctx.scale(2.0, 2.0)
    art.papa(ctx, {"t": T.t, "mouth": T.env("papa"), "brows": "angry", "blink": T.blink(0.7), "look": (-0.3, 0.3)})
    ctx.restore()
    sc.grade(ctx, "warm", 0.8)
    sc.vignette(ctx, 0.6)


def shot_rules(ctx, T):
    ui.rules_full(ctx, RULES, T.rules_shown, title="ПРАВИЛА ПАПЫ", k_last=T.rules_k, contradiction=(2, 3),
                  show_neq=T.neq)
    sc.vignette(ctx, 0.35)


def shot_papa_leaves(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.1, (360, 660), (360, 640))
    open_k = sc.ease(T.k / 0.15) * (1 - sc.ease((T.k - 0.8) / 0.18))

    def outside(c):
        sc.sky(c, hexc("0a0f26"), hexc("25305c"))
        art.plain_rect(c, 250, 860, 220, 140, hexc("c3cee8"))
        snow(c, T.t, 0.6, 0.9, area=(250, 360, 220, 620))
    hall(ctx, T.t, door_open=open_k, outside=outside)
    if T.k < 0.82:
        walk = sc.ease((T.k - 0.1) / 0.7)
        full_papa(ctx, T, 400 - 40 * walk, 560 - 20 * walk, 0.5 - 0.15 * walk, look=(-0.5, 0), brows="neutral")
        # фонарь
        art.radial_glow(ctx, 440 - 40 * walk, 760, 120, hexc("fff2c2"), 0.4)
    # Ваня выглядывает из кладовки слева
    ctx.save()
    ctx.rectangle(-100, 300, 150, 900)
    ctx.clip()
    vanya_at(ctx, T, 40, 720, 0.8, tape=2, brows="worried", look=(1, 0), body=True)
    ctx.restore()
    shape(ctx, rect(40, 300, 16, 700), hexc("3a2414"), seed=1230)
    sc.grade(ctx, "warm", 0.6)
    sc.grade(ctx, "night", 0.2)
    sc.vignette(ctx, 0.7)


def shot_silence(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.15, (360, 680), (360, 640))
    sc.blurred(ctx, lambda c: hall(c, T.t, lit=0.5))
    ctx.save()
    ctx.translate(360, 720)
    ctx.scale(2.1, 2.1)
    art.vanya(ctx, {"t": T.t, "tape": 2, "brows": "worried", "wide": 1.15, "blink": T.blink(0.9),
                    "look": (0.4 * math.sin(T.t * 1.5), -0.2), "sweat": True})
    ctx.restore()
    # стук сердца графикой
    beat = (T.t * 1.6) % 1.0
    if beat < 0.5:
        ui.sound_marks(ctx, 560, 1000, beat / 0.5, "тук", 30, ui.RED)
    sc.grade(ctx, "night", 0.75)
    sc.vignette(ctx, 0.85)


def shot_frost_face(ctx, T):
    sc.camera(ctx, T.k, 1.6, 2.1, (615, 420), (615, 410))
    hall(ctx, T.t, lit=0.4, face_k=sc.ease(T.k * 1.6), frost=1.0 + 0.6 * T.k)
    sc.grade(ctx, "night", 0.75)
    sc.vignette(ctx, 0.85)


def shot_knock(ctx, T):
    knocks = [tm for tm in T.sfx_times("knock") if tm > T.line_start(11)]
    sh = max([1.0 - (T.t - tm) / 0.25 for tm in knocks if 0 <= T.t - tm < 0.25] + [0])
    sc.camera(ctx, T.k, 1.3, 1.45, (360, 640), (360, 630), shake=sh * 1.5, t=T.t)
    hall(ctx, T.t, lit=0.4, cold=1.0)
    for i, tm in enumerate(knocks[:3]):
        if 0 <= T.t - tm < 0.8:
            ui.sound_marks(ctx, 360, 520 + i * 90, (T.t - tm) / 0.8, "ТУК", 42)
    sc.grade(ctx, "night", 0.8)
    sc.vignette(ctx, 0.85)


def shot_pov_door(closeness):
    def fn(ctx, T):
        def inner(c):
            sc.camera(c, T.k, 1.1 + 0.3 * closeness, 1.25 + 0.3 * closeness, (360, 650), (360, 640))
            hall(c, T.t, lit=0.35, cold=1.0)
            # иней ползёт от двери
            ctx_a = 0.25 + 0.5 * closeness
            for i in range(8):
                ang = -math.pi / 2 + (i - 3.5) * 0.35
                ln = 80 + 160 * closeness
                line(c, [(360, 980), (360 + math.cos(ang) * ln * 1.4, 980 + math.sin(ang) * ln * 0.3)],
                     (0.9, 0.96, 1, ctx_a), 3, seed=1240 + i)
            sc.grade(c, "night", 0.8)
        pantry_pov(ctx, T.t, inner, 180 + 120 * closeness)
        sc.vignette(ctx, 0.8)
    return fn


def shot_vanya_scared(red=0.0):
    def fn(ctx, T):
        sc.camera(ctx, T.k, 1.0, 1.12, (360, 660), (360, 620))
        sc.blurred(ctx, lambda c: hall(c, T.t, lit=0.35, cold=1.0))
        ctx.save()
        ctx.translate(360, 700)
        ctx.scale(2.15, 2.15)
        art.vanya(ctx, {"t": T.t, "tape": 2, "brows": "worried", "wide": 1.18, "blink": T.blink(0.9),
                        "look": (0.5 * math.sin(T.t * 1.7), -0.2), "sweat": True})
        ctx.restore()
        sc.grade(ctx, "night", 0.75)
        if red:
            sc.grade(ctx, "red", red * sc.ease(T.k * 2))
        sc.vignette(ctx, 0.85)
    return fn


def shot_mugs(ctx, T):
    """Макро: две кружки на кухонном столе. Кружка папы вся во льду и не парит."""
    sc.camera(ctx, T.k, 1.15, 1.0, (360, 700), (360, 680))
    art.plain_rect(ctx, -200, -200, 1120, 1700, hexc("3b2f2a"))
    art.radial_glow(ctx, 360, 600, 600, hexc("ffd27a"), 0.18)
    shape(ctx, [(-200, 760), (920, 760), (920, 1500), (-200, 1500)], hexc("8a5a34"), seed=1250)
    for i in range(6):
        line(ctx, [(-200, 820 + i * 90), (920, 820 + i * 90)], hexc("6b4426"), 3, seed=1251 + i)
    # кружка Вани — пар
    shape(ctx, rrect(110, 560, 170, 210, 20), hexc("3d8bff"), seed=1260)
    shape(ctx, ell(195, 560, 85, 18), hexc("2a2018"), seed=1261, lw=4)
    shape(ctx, ell(300, 660, 34, 46), None, seed=1262)
    for i in range(3):
        k = (T.t * 0.5 + i / 3) % 1.0
        ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - k))
        ctx.arc(195 + 20 * math.sin(T.t * 2 + i), 540 - 160 * k, 18 + 20 * k, 0, 2 * math.pi)
        ctx.fill()
    # кружка папы — во льду
    shape(ctx, rrect(430, 540, 190, 230, 20), hexc("e9edf5"), seed=1270)
    shape(ctx, ell(525, 540, 95, 20), hexc("b9c9d8"), seed=1271, lw=4)
    shape(ctx, ell(640, 650, 36, 50), None, seed=1272)
    ui.text_c(ctx, "ЛУЧШИЙ", 525, 630, hexc("c0392b"), 26, ui.FONT, shadow=False)
    ui.text_c(ctx, "ПАПА", 525, 666, hexc("c0392b"), 30, ui.FONT, shadow=False)
    frost_ferns(ctx, 430, 540, 190, 230, 1.4, seed=11)
    for i in range(10):
        ang = math.pi * (i / 9)
        line(ctx, [(525, 775), (525 + math.cos(ang) * 200 * sc.ease(T.k * 1.5), 775 + math.sin(ang) * 50)],
             (0.92, 0.97, 1, 0.8), 3, seed=1280 + i)
    sc.grade(ctx, "warm", 0.4)
    sc.vignette(ctx, 0.75)


def shot_dilemma(ctx, T):
    shot_vanya_scared(0.6)(ctx, T)
    ui.rules_panel(ctx, RULES_SHORT, highlight=(2, 3), title="ПРАВИЛА ПАПЫ", y=150, a=sc.ease(T.lt * 3))


def shot_double_face(ctx, T):
    def inner(c):
        sc.camera(c, T.k, 1.0, 1.25, (360, 640), (360, 600), shake=0.25, t=T.t)
        art.plain_rect(c, -200, -200, 1120, 1700, hexc("1a1424"))
        c.save()
        c.translate(360, 620)
        c.scale(3.1, 3.1)
        art.papa(c, {"t": T.t, "double": True, "body": False})
        c.restore()
        snow(c, T.t, 0.5, 0.8)
    pantry_pov(ctx, T.t, inner, 330)
    sc.grade(ctx, "red", 1.0)
    sc.vignette(ctx, 0.9)


def pic_open(ctx, w, h):
    art.plain_rect(ctx, 0, 0, w, h, hexc("1a2142"))
    shape(ctx, rect(w * 0.2, h * 0.12, w * 0.6, h * 0.9), hexc("ffd27a"), seed=1300)
    ctx.save()
    ctx.translate(w / 2, h * 0.45)
    ctx.scale(0.75, 0.75)
    art.papa(ctx, {"t": 0, "double": True})
    ctx.restore()


def pic_stay(ctx, w, h):
    art.plain_rect(ctx, 0, 0, w, h, hexc("2a1530"))
    ctx.save()
    ctx.translate(w / 2, h * 0.5)
    ctx.scale(0.95, 0.95)
    art.vanya(ctx, {"t": 0, "tape": 2, "brows": "worried", "wide": 1.15, "look": (-0.8, 0)})
    ctx.restore()
    frost_ferns(ctx, 0, 0, w, h, 1.6, seed=5)
    ctx.save()
    ctx.translate(w * 0.05, h * 0.3)
    ctx.rotate(0.4)
    for i in range(4):
        shape(ctx, rrect(i * 24, -70, 20, 80, 10), art.SKIN_DOUBLE, seed=1310 + i, lw=3.5)
    shape(ctx, ell(36, 20, 60, 40), art.SKIN_DOUBLE, seed=1315)
    ctx.restore()


def shot_final(ctx, T):
    ui.final_choice(ctx, T.lt / 2.5, pic_open, pic_stay, "ОТКРЫТЬ", "НЕ ОТКРЫВАТЬ",
                    "нарушить правило 3", "нарушить правило 4")


SHOTS = [
    (1, 0.0, shot_hook),
    (1, 0.55, shot_both_look_door),
    (2, 0.0, shot_door_voice),
    (3, 0.0, shot_village),
    (3, 0.64, shot_open_house),
    (4, 0.0, shot_phone),
    (5, 0.0, shot_papa_rules),
    (5, 0.2, shot_rules),
    (9, 0.0, shot_papa_leaves),
    (10, 0.0, shot_silence),
    (11, 0.0, shot_frost_face),
    (11, 1.0, shot_knock),
    (12, 0.0, shot_pov_door(0.0)),
    (13, 0.0, shot_vanya_scared(0.2)),
    (14, 0.0, shot_pov_door(0.5)),
    (14, 0.45, shot_mugs),
    (15, 0.0, shot_dilemma),
    (16, 0.0, shot_double_face),
    (17, 0.0, shot_vanya_scared(0.8)),
    (17, 1.0, shot_final),
]

SFX = [
    (1, 0.3, "tape", 0.9), (1, 0.85, "tape", 0.9),
    (1, "word:10", "knock", 1.0), (1, "word:10+0.3", "knock", 1.0), (1, "word:10+0.6", "knock", 1.0),
    (4, "word:2", "busy", 0.6),
    (5, "word:1", "whoosh", 0.5), (6, 0.0, "whoosh", 0.5), (7, 0.0, "whoosh", 0.5), (8, 0.0, "whoosh", 0.6),
    (9, 0.3, "thunder", 0.25),
    ("three", 0.0, "boom", 0.6),
    (11, 0.0, "frost", 0.8),
    (11, "end+0.15", "knock", 1.0), (11, "end+0.5", "knock", 1.0), (11, "end+0.85", "knock", 1.0),
    (14, "word:4", "boom", 0.7),
    (16, 0.0, "boom", 0.8),
    (17, "end", "boom", 0.6),
]

MARKS = {"three": (10, 0.0, 1.6)}     # 03:00:00 — на «всё стихло»

BEDS = {
    "wind": [(1, 0.35), (3, 1.0), (4, 0.35), (9, 0.9), (10, 0.03), (11, 0.15), (14, 0.25), (17, 0.2)],
    "drone": (10, 0.9),
    "heartbeat": (10, 0.8),
}


def clock(T):
    s10 = T.line_start(10)
    if T.t < s10:
        sec = 23 * 3600 + 47 * 60 + 10 + int(T.t)
        glitch = 0
    else:
        sec = 3 * 3600 + int(math.floor(T.t - T.mark("three")))
        glitch = 1 if T.t - s10 < 0.25 else 0
    sec %= 24 * 3600
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}", glitch


def overlays(ctx, T):
    if T.line_start(12) <= T.t < T.line_start(17):
        n = 1 if T.t < T.line_start(14) else 2 if T.t < T.line_start(16) else 3
        pulse = max(0.0, 1 - (T.t - T.line_start({1: 12, 2: 14, 3: 16}[n])) * 2)
        y = 365 if T.line_start(15) <= T.t < T.line_start(16) else 160
        ui.counter(ctx, n, "«ПОНЧИК…»", y=y, pulse=pulse)


def rules_state(T):
    shown, k = 0, 1.0
    for i, lid in enumerate((5, 6, 7, 8)):
        st = T.line_start(lid) + (0.2 * T.line_dur(lid) if lid == 5 else 0)
        if T.t >= st:
            shown = i + 1
            k = (T.t - st) / 0.5
    neq = T.t >= T.line_start(8) + 0.5 * T.line_dur(8)
    return shown, min(1.0, k), neq
