"""
Серия 1. «Почтальон с озера».

Героиня: Мила, 10 лет, городская девочка с рыжим каре, веснушки, жёлтый дождевик.
Наставник: тётя Валя, фельдшер посёлка: полная, седой пучок, круглые очки, белый халат, родинка.
Монстр: Почтальон-утопленник: бледно-синий, вытянутое лицо, белые глаза без зрачков,
        мокрая фуражка с тиной, с него всё время течёт вода; звук — велосипедный звонок.
Место: изба у озера, осенний ливень. Тёплое — изба с лампой, холодное — озеро и мостки.
Укрытие: бочка для дождевой воды. Защита: облить озёрной водой («мокрых он не видит»).
Ловушка: правило 2 «не отвечай» ≠ правило 4 «позовёт трижды — отзовись».
"""
from __future__ import annotations

import math

import art
import scenes as sc
import ui
from art import hexc

TITLE = "Почтальон с озера — часть 1"

# --------------------------------------------------------------------------- #
# Роли и голоса (первый сработавший закрепляется за ролью)
# --------------------------------------------------------------------------- #
ROLES = {
    "narrator": {  # Мила (рассказ от первого лица)
        "color": ui.WHITE,
        "voices": [
            {"engine": "silero", "voice": "xenia"},
            {"engine": "edge", "voice": "ru-RU-SvetlanaNeural", "pitch": "+25Hz", "rate": "+6%"},
            {"engine": "piper", "voice": "irina"},
            {"engine": "silent", "voice": "-", "cps": 14.5},
        ],
        "fx": "highpass=f=90,acompressor=threshold=-20dB:ratio=3:attack=5:release=80",
    },
    "valya": {  # тётя Валя
        "color": hexc("7FE3B5"),
        "voices": [
            {"engine": "edge", "voice": "ru-RU-SvetlanaNeural", "pitch": "-12Hz", "rate": "-4%"},
            {"engine": "silero", "voice": "baya"},
            {"engine": "piper", "voice": "irina", "length_scale": 1.05},
            {"engine": "silent", "voice": "-", "cps": 13.5},
        ],
        "fx": "highpass=f=80,acompressor=threshold=-20dB:ratio=3",
    },
    "postman": {  # почтальон: низко, глухо, с эхом
        "color": ui.BLUE,
        "voices": [
            {"engine": "silero", "voice": "aidar"},
            {"engine": "edge", "voice": "ru-RU-DmitryNeural", "rate": "-12%"},
            {"engine": "piper", "voice": "denis"},
            {"engine": "silero", "voice": "eugene"},
            {"engine": "edge", "voice": "ru-RU-SvetlanaNeural", "pitch": "-40Hz", "rate": "-15%"},
            {"engine": "silent", "voice": "-", "cps": 9},
        ],
        "fx": "asetrate=48000*0.82,aresample=48000,atempo=1.08,lowpass=f=3200,"
              "aecho=0.8:0.6:70|140:0.35|0.2,volume=1.4",
    },
    "postman_mom": {  # почтальон «маминым голосом»: женский голос, но неправильный
        "color": ui.BLUE,
        "voices": [
            {"engine": "silero", "voice": "kseniya"},
            {"engine": "edge", "voice": "ru-RU-SvetlanaNeural", "pitch": "-6Hz", "rate": "-10%"},
            {"engine": "piper", "voice": "irina"},
            {"engine": "silent", "voice": "-", "cps": 11},
        ],
        "fx": "asetrate=48000*0.94,aresample=48000,atempo=1.0,"
              "chorus=0.6:0.9:40|55:0.4|0.3:0.25|0.4:2|1.3,aecho=0.8:0.5:90:0.3,volume=1.2",
    },
}

# --------------------------------------------------------------------------- #
# Сценарий. *слово* — красное (опасное/ключевое).
# --------------------------------------------------------------------------- #
LINES = [
    dict(id=1, role="narrator", text="Тётя Валя облила меня *озёрной водой* и посадила в бочку.", pause=0.15),
    dict(id=2, role="valya", text="Мокрых он не видит. Сиди тихо.", pause=0.3),
    dict(id=3, role="narrator", text="По нашему озеру ночью ходит *почтальон*.", pause=0.1),
    dict(id=4, role="narrator", text="Утонул сорок лет назад, а письма разносит до сих пор.", pause=0.1),
    dict(id=5, role="narrator", text="Кому вручит письмо, того находят *в озере*.", pause=0.3),
    dict(id=6, role="narrator", text="Звоню маме. *Нет сети*.", pause=0.3),
    dict(id=9, role="valya", text="Первое. Из бочки не вылезай.", pause=0.1),
    dict(id=10, role="valya", text="Второе. Что бы он ни сказал, *не отвечай*.", pause=0.1),
    dict(id=11, role="valya", text="Третье. Воду не трогай.", pause=0.1),
    dict(id=12, role="valya", text="Четвёртое. Позовёт трижды, *отзовись*. Иначе *заберёт*.", pause=0.3),
    dict(id=13, role="narrator", text="Потом тётю Валю вызвали на тот берег.", pause=0.25),
    dict(id=14, role="narrator", text="Ровно в три *погас свет*.", pause=0.5),
    dict(id=15, role="narrator", text="На крыльце зашлёпали мокрые шаги.", pause=0.2),
    dict(id=16, role="narrator", text="Тук. Тук. Тук.", pause=0.3),
    dict(id=17, role="narrator", text="Под дверь потекла вода. *Прямо к бочке*.", pause=0.25),
    dict(id=18, role="postman", text="Заказное письмо. Для *Милы*.", pause=0.35),
    dict(id=19, role="narrator", text="Он знает моё имя.", pause=0.15),
    dict(id=20, role="postman", text="Мила.", pause=0.5),
    dict(id=21, role="narrator", text="Второй раз — маминым голосом.", pause=0.1),
    dict(id=22, role="postman_mom", text="Милочка, это я.", pause=0.4),
    dict(id=23, role="narrator", text="Отвечу — нарушу *второе*. Промолчу — *четвёртое*.", pause=0.25),
    dict(id=24, role="postman", text="Ми-и-ла.", pause=0.6),
    dict(id=25, role="narrator", text="Что мне делать?", pause=3.2),
]

RULES = [
    ("ИЗ БОЧКИ\nНЕ ВЫЛЕЗАЙ.", False),
    ("ЧТО БЫ ОН НИ СКАЗАЛ —\nНЕ ОТВЕЧАЙ.", False),
    ("ВОДУ НЕ ТРОГАЙ.", False),
    ("ПОЗОВЁТ ТРИЖДЫ —\nОТЗОВИСЬ.", True),
]
RULES_SHORT = [("Из бочки не вылезай", False), ("Не отвечай", False), ("Воду не трогай", False),
               ("Позовёт трижды — отзовись", False)]


# --------------------------------------------------------------------------- #
# Хелперы
# --------------------------------------------------------------------------- #
def mila_in_barrel(ctx, T, x, y, s=1.0, **st):
    """Мила по плечи в бочке. (x, y) — центр верхнего края бочки."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    st.setdefault("t", T.t)
    st.setdefault("blink", T.blink(0.3))
    ctx.save()
    ctx.translate(0, -150)
    art.mila(ctx, {"wet": True, **st})
    ctx.restore()
    art.barrel(ctx, 0, -10, 340, 380)
    ctx.restore()


def valya_full(ctx, T, x, y, s, **st):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    st.setdefault("t", T.t)
    st.setdefault("blink", T.blink(1.1))
    art.valya(ctx, st)
    # ноги
    for dx in (-60, 60):
        art.shape(ctx, art.rect(dx - 24, 360, 48, 120), hexc("3a3a48"), seed=700 + dx)
        art.shape(ctx, art.ell(dx, 486, 38, 16), hexc("2a2222"), seed=702 + dx)
    ctx.restore()


def postman_face_in_window(T, closeness=0.0):
    def f(ctx, k):
        ctx.save()
        ctx.translate(535, 360 + 20 * (1 - closeness))
        s = 0.55 + 0.3 * closeness
        ctx.scale(s, s)
        art.postman(ctx, {"t": T.t, "mouth": T.env("postman", "postman_mom") * 0.8, "body": True, "arms": False})
        ctx.restore()
        # ладонь на стекле
        if closeness > 0.3:
            ctx.save()
            ctx.translate(470, 440)
            art.shape(ctx, art.ell(0, 0, 34, 40), (*art.SKIN_POST, 0.9), seed=710)
            for i in range(4):
                art.shape(ctx, art.rect(-30 + i * 17, -80, 13, 50), (*art.SKIN_POST, 0.9), seed=711 + i, lw=3.5)
            ctx.restore()
    return f


# --------------------------------------------------------------------------- #
# Кадры. Каждый: fn(ctx, T). T.k — прогресс кадра 0..1, T.lt — локальное время.
# --------------------------------------------------------------------------- #
def shot_hook(ctx, T):
    sc.camera(ctx, T.k, 1.12, 1.0, (360, 700), (360, 640), shake=0.6 if T.lt < 0.6 else 0, t=T.t)
    sc.interior(ctx, T.t)
    mila_in_barrel(ctx, T, 330, 900, 0.9, mouth_kind="O", brows="worried", wide=1.15, look=(0.6, -0.6))
    # тётя Валя с ведром над головой Милы
    tilt = -0.2 - 1.5 * sc.ease(T.lt / 0.5)
    bx, by = 455, 330
    valya_full(ctx, T, 580, 560, 0.85, arms=False, brows="angry", mouth=0.1, look=(-1, -0.6))
    for sx, sy in ((580 - 136, 675), (580 + 136, 675)):
        hx, hy = bx + (40 if sx > 580 else -30), by + 20
        art.shape(ctx, [(sx - 26, sy), (sx + 26, sy + 10), (hx + 18, hy + 8), (hx - 14, hy - 8)],
                  art.COAT_VALYA, seed=715 + int(sx))
        art.shape(ctx, art.ell(hx, hy, 20, 20), art.SKIN_VALYA, seed=717 + int(sx), lw=4)
    art.bucket(ctx, bx, by, tilt)
    # струя воды
    if 0.35 < T.lt < 1.8:
        a = 1 - max(0, T.lt - 1.3) / 0.5
        pts = [(395, 330), (430, 345), (370, 560), (300, 600), (270, 560)]
        art.shape(ctx, pts, (0.55, 0.72, 0.95, 0.8 * a), (0.15, 0.25, 0.45, a), 4, seed=720 + int(T.t * 8) % 3, amp=2.0)
        art.drops(ctx, T.t, 330, 500, n=8, spread=140, speed=500, fall=300, seed=11, size=1.6)
    sc.grade(ctx, "warm", 0.9)
    sc.vignette(ctx, 0.6)


def shot_mila_wet(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.12, (360, 640), (360, 600))
    sc.blurred(ctx, lambda c: sc.interior(c, T.t))
    ctx.save()
    ctx.translate(360, 760)
    ctx.scale(2.1, 2.1)
    st = {"t": T.t, "wet": True, "mouth_kind": "O", "brows": "worried", "wide": 1.1,
          "blink": T.blink(0.2), "look": (-0.4, -0.2)}
    art.mila(ctx, st)
    ctx.restore()
    sc.grade(ctx, "warm", 0.8)
    sc.vignette(ctx, 0.65)


def shot_valya_talk(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.08, (360, 640), (360, 600))
    sc.blurred(ctx, lambda c: sc.interior(c, T.t))
    ctx.save()
    ctx.translate(360, 640)
    ctx.scale(2.0, 2.0)
    art.valya(ctx, {"t": T.t, "mouth": T.env("valya"), "brows": "angry", "blink": T.blink(0.7),
                    "look": (-0.2, 0.3), "finger_up": T.lt > 0.4})
    ctx.restore()
    sc.grade(ctx, "warm", 0.9)
    sc.vignette(ctx, 0.6)


def shot_ext_wide(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.25, (360, 640), (360, 620))
    sc.exterior(ctx, T.t, postman_at=(360, 560), postman_scale=0.16)
    sc.grade(ctx, "cold", 0.7)
    sc.vignette(ctx, 0.75)


def shot_ext_postman(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.1, (360, 640), (360, 560))
    sc.exterior(ctx, T.t)
    ctx.save()
    ctx.translate(380, 420)
    ctx.scale(0.95, 0.95)
    art.postman(ctx, {"t": T.t, "mouth": 0.0, "letter": T.k > 0.5})
    ctx.restore()
    sc.rain(ctx, T.t + 3, 0.6, 0.5)
    sc.grade(ctx, "cold", 0.75)
    sc.vignette(ctx, 0.8)


def shot_macro_letter(ctx, T):
    sc.camera(ctx, T.k, 1.15, 1.0, (360, 600), (360, 640))
    sc.sky(ctx, hexc("0c1128"), hexc("1d2747"))
    sc.ripples(ctx, T.t, 0, 1050, 720, 10, seed=4)
    ctx.save()
    ctx.translate(360, 560)
    ctx.rotate(-0.08)
    # бледная рука с письмом: рукав, ладонь за конвертом, пальцы поверх нижнего края
    art.shape(ctx, [(-70, 180), (70, 180), (100, 760), (-100, 760)], art.COAT_POST, seed=730)
    art.shape(ctx, art.ell(0, 150, 95, 75), art.SKIN_POST, seed=735)
    art.envelope(ctx, 0, 0, 380, 250, "Миле", True, T.t)
    for i in range(4):
        ctx.save()
        ctx.translate(-66 + i * 40, 112)
        ctx.rotate(0.08 * (i - 1.5))
        art.shape(ctx, art.rrect(-17, -40, 34, 74, 16), art.SKIN_POST, seed=731 + i, lw=4)
        art.line(ctx, [(-8, -24), (8, -24)], hexc("7d93ab"), 3, seed=740 + i)
        ctx.restore()
    art.shape(ctx, [(96, 150), (130, 70), (150, 80), (124, 170)], art.SKIN_POST, seed=736, lw=4)
    art.drops(ctx, T.t, 0, 130, n=5, spread=150, speed=260, fall=500, seed=12, size=1.5)
    ctx.restore()
    sc.rain(ctx, T.t, 0.6, 0.4)
    sc.grade(ctx, "cold", 0.65)
    sc.vignette(ctx, 0.8)


def shot_mila_phone(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.1, (360, 700), (360, 660))
    sc.blurred(ctx, lambda c: sc.interior(c, T.t))
    ctx.save()
    ctx.translate(360, 760)
    ctx.scale(1.9, 1.9)
    art.mila(ctx, {"t": T.t, "wet": True, "mouth_kind": "frown", "brows": "worried", "blink": T.blink(0.5),
                   "look": (0.6, 0.2), "arms": False})
    # телефон у уха
    art.shape(ctx, art.rrect(104, -40, 46, 86, 8), hexc("26262e"), seed=740)
    art.shape(ctx, art.ell(128, 60, 26, 30), art.SKIN_MILA, seed=741, lw=4)
    ctx.restore()
    sc.grade(ctx, "warm", 0.7)
    sc.vignette(ctx, 0.7)
    ui.no_signal(ctx, T.lt / 2.5)


def shot_valya_rules_intro(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.06, (360, 640), (360, 620))
    sc.interior(ctx, T.t)
    mila_in_barrel(ctx, T, 250, 960, 0.7, mouth_kind="line", brows="worried", look=(1, -0.5))
    valya_full(ctx, T, 500, 560, 0.95, finger_up=True, mouth=T.env("valya"), brows="angry", look=(-1, 0.4))
    sc.grade(ctx, "warm", 0.9)
    sc.vignette(ctx, 0.6)


def shot_rules(ctx, T):
    shown = T.rules_shown
    ui.rules_full(ctx, RULES, shown, k_last=T.rules_k, contradiction=(1, 3), show_neq=T.neq)
    sc.vignette(ctx, 0.35)


def shot_valya_leaves(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.1, (300, 640), (220, 640))
    open_k = sc.ease(T.k / 0.15) * (1 - sc.ease((T.k - 0.8) / 0.18))

    def outside(c):
        sc.sky(c, hexc("10173a"), hexc("26315e"))
        sc.rain(c, T.t, 0.8, 0.7, area=(40, 420, 210, 560))
    sc.interior(ctx, T.t, door_open=open_k, outside=outside)
    if T.k < 0.82:
        walk = sc.ease((T.k - 0.1) / 0.7)
        x = 330 - 200 * walk
        s = 0.55 - 0.12 * walk
        valya_full(ctx, T, x, 650 + 40 * walk, s, finger_up=False, look=(-1, 0), brows="neutral")
        # медицинская сумка
        art.shape(ctx, art.rrect(x + 70 * s, 650 + 150 * s, 90 * s, 70 * s, 10 * s), hexc("7a2a24"), seed=750)
    mila_in_barrel(ctx, T, 520, 960, 0.6, mouth_kind="O", brows="worried", look=(-1, -0.3))
    sc.grade(ctx, "warm", 0.6)
    sc.grade(ctx, "night", 0.25)
    sc.vignette(ctx, 0.7)


def shot_lights_out(ctx, T):
    off = T.t >= T.mark("lights_out")
    sc.camera(ctx, T.k, 1.0, 1.05, (360, 680), (360, 700), shake=0.4 if off and T.t - T.mark("lights_out") < 0.3 else 0, t=T.t)
    sc.interior(ctx, T.t, lit=not off, clock=(3, 0) if off else (2, 59))
    mila_in_barrel(ctx, T, 360, 980, 0.72, mouth_kind="O" if off else "line", brows="worried",
                   look=(0.8, -0.8), wide=1.15 if off else 1.0)
    if off:
        # дымок от лампы
        dt = T.t - T.mark("lights_out")
        for i in range(3):
            y = 630 - dt * 60 - i * 30
            ctx.set_source_rgba(0.8, 0.8, 0.85, max(0, 0.35 - dt * 0.15))
            ctx.arc(575 + 8 * math.sin(dt * 3 + i), y, 10 + i * 5 + dt * 6, 0, 2 * math.pi)
            ctx.fill()
        sc.grade(ctx, "night", 1.0)
        sc.vignette(ctx, 0.9)
    else:
        sc.grade(ctx, "warm", 0.8)
        sc.vignette(ctx, 0.6)


def shot_porch(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.12, (400, 720), (430, 760))
    sc.porch(ctx, T.t, steps_k=T.k * 1.1, legs_k=T.k)
    art.radial_glow(ctx, 470, 900, 420, hexc("9fb8ff"), 0.18)
    for i, tm in enumerate(T.sfx_times("step")):
        if 0 <= T.t - tm < 0.7:
            ui.sound_marks(ctx, 200 + i * 80, 760 - i * 40, (T.t - tm) / 0.7, "ШЛЁП", 34, ui.WHITE, -0.15)
    sc.grade(ctx, "cold", 0.45)
    sc.vignette(ctx, 0.85)


def shot_knock(ctx, T):
    knocks = T.sfx_times("knock")
    sh = max([1.0 - (T.t - tm) / 0.25 for tm in knocks if 0 <= T.t - tm < 0.25] + [0])
    sc.camera(ctx, T.k, 1.25, 1.4, (150, 700), (150, 690), shake=sh * 1.6, t=T.t)
    sc.interior(ctx, T.t, lit=False, clock=(3, 1))
    for i, tm in enumerate(knocks):
        if 0 <= T.t - tm < 0.8:
            ui.sound_marks(ctx, 145, 640 + i * 40, (T.t - tm) / 0.8, "ТУК", 40, ui.WHITE)
    sc.grade(ctx, "night", 1.0)
    sc.vignette(ctx, 0.9)


def shot_water(ctx, T):
    sc.camera(ctx, T.k, 1.0, 1.1, (360, 700), (400, 800))
    sc.under_door(ctx, T.t, water_k=sc.ease(T.k * 1.2))
    sc.grade(ctx, "night", 0.9)
    sc.vignette(ctx, 0.85)


def shot_pov_window(closeness):
    def fn(ctx, T):
        def inner(c):
            sc.camera(c, T.k, 2.2 + closeness * 0.5, 2.4 + closeness * 0.6, (535, 360), (535, 350))
            sc.interior(c, T.t, lit=False, clock=(3, 2), window_face=postman_face_in_window(T, closeness),
                        face_k=T.k)
            sc.grade(c, "night", 0.9)
        sc.barrel_pov(ctx, T.t, inner, slit_w=300 + closeness * 80)
        sc.vignette(ctx, 0.8)
    return fn


def shot_mila_scared(red=0.0, sweat=True):
    def fn(ctx, T):
        sc.camera(ctx, T.k, 1.0, 1.12, (360, 660), (360, 620))
        sc.blurred(ctx, lambda c: sc.interior(c, T.t, lit=False))
        ctx.save()
        ctx.translate(360, 700)
        ctx.scale(2.15, 2.15)
        art.mila(ctx, {"t": T.t, "wet": True, "mouth_kind": "O" if red else "frown", "brows": "worried", "wide": 1.15,
                       "blink": T.blink(0.9), "look": (0.5 * math.sin(T.t * 1.7), -0.2), "sweat": sweat})
        ctx.restore()
        # край бочки
        art.shape(ctx, [(-100, 1060), (820, 1060), (820, 1400), (-100, 1400)], hexc("5e3a20"), seed=760, lw=8)
        art.line(ctx, [(-100, 1060), (820, 1060)], art.OUT, 8, seed=761)
        sc.grade(ctx, "night", 0.8)
        if red:
            sc.grade(ctx, "red", red * sc.ease(T.k * 2))
        sc.vignette(ctx, 0.85)
    return fn


def shot_mila_dilemma(ctx, T):
    shot_mila_scared(0.6)(ctx, T)
    ui.rules_panel(ctx, RULES_SHORT, highlight=(1, 3), y=150, a=sc.ease(T.lt * 3))


def shot_monster_face(ctx, T):
    def inner(c):
        sc.camera(c, T.k, 1.0, 1.25, (360, 640), (360, 600), shake=0.25, t=T.t)
        sc.sky(c, hexc("1a1020"), hexc("2a1a24"))
        c.save()
        c.translate(360, 640)
        c.scale(3.3, 3.3)
        art.postman(c, {"t": T.t, "mouth": T.env("postman"), "body": False})
        c.restore()
    sc.barrel_pov(ctx, T.t, inner, slit_w=300)
    sc.grade(ctx, "red", 1.0)
    sc.vignette(ctx, 0.9)


def pic_answer(ctx, w, h):
    sc.sky(ctx, hexc("1a2142"), hexc("2a3768"))
    ctx.save()
    ctx.translate(w / 2, h * 0.5)
    ctx.scale(0.95, 0.95)
    art.mila(ctx, {"t": 0, "wet": True, "mouth": 1.0, "brows": "worried", "wide": 1.1, "look": (0.6, -0.4)})
    ctx.restore()
    ctx.save()
    ctx.translate(w * 0.88, h * 0.32)
    ctx.scale(0.45, 0.45)
    art.postman(ctx, {"t": 0, "mouth": 0.6, "body": False})
    ctx.restore()


def pic_silent(ctx, w, h):
    sc.sky(ctx, hexc("2a1530"), hexc("3a1a24"))
    ctx.save()
    ctx.translate(w / 2, h * 0.48)
    ctx.scale(0.95, 0.95)
    art.mila(ctx, {"t": 0, "wet": True, "mouth_kind": "line", "brows": "worried", "blink": 1.0, "arms": False})
    # ладони на рту
    art.shape(ctx, art.ell(-28, 62, 40, 34), art.SKIN_MILA, seed=770)
    art.shape(ctx, art.ell(28, 66, 40, 34), art.SKIN_MILA, seed=771)
    ctx.restore()
    # бледная рука тянется
    ctx.save()
    ctx.translate(w * 0.1, h * 0.75)
    ctx.rotate(-0.5)
    for i in range(4):
        art.shape(ctx, art.rrect(i * 24, -70, 20, 80, 10), art.SKIN_POST, seed=772 + i, lw=3.5)
    art.shape(ctx, art.ell(36, 20, 60, 40), art.SKIN_POST, seed=776)
    ctx.restore()


def shot_final(ctx, T):
    ui.final_choice(ctx, T.lt / 2.5, pic_answer, pic_silent, "ОТОЗВАТЬСЯ", "ПРОМОЛЧАТЬ",
                    "нарушить правило 2", "нарушить правило 4")


# (id реплики, доля длительности реплики, функция кадра) — кадр идёт до следующего
SHOTS = [
    (1, 0.0, shot_hook),
    (1, 0.62, shot_mila_wet),
    (2, 0.0, shot_valya_talk),
    (3, 0.0, shot_ext_wide),
    (4, 0.0, shot_ext_postman),
    (5, 0.0, shot_macro_letter),
    (6, 0.0, shot_mila_phone),
    (9, 0.0, shot_rules),
    (13, 0.0, shot_valya_leaves),
    (14, 0.0, shot_lights_out),
    (15, 0.0, shot_porch),
    (16, 0.0, shot_knock),
    (17, 0.0, shot_water),
    (18, 0.0, shot_pov_window(0.0)),
    (19, 0.0, shot_mila_scared(0.0)),
    (20, 0.0, shot_pov_window(0.5)),
    (21, 0.0, shot_mila_scared(0.25)),
    (22, 0.0, shot_pov_window(1.0)),
    (23, 0.0, shot_mila_dilemma),
    (24, 0.0, shot_monster_face),
    (25, 0.0, shot_mila_scared(0.8, sweat=True)),
    (25, 1.0, shot_final),
]

# Звуки: (id реплики, смещение в секундах от начала; "word:N" — к N-му слову; "end" — к концу), имя, громкость
SFX = [
    (1, 0.35, "splash", 0.9),
    (1, 0.0, "thunder", 0.5),
    (3, 0.4, "bell", 0.55),
    (5, "end", "drip", 0.6),
    (6, "word:2", "busy", 0.6),
    (9, 0.0, "whoosh", 0.5), (10, 0.0, "whoosh", 0.5), (11, 0.0, "whoosh", 0.5), (12, 0.0, "whoosh", 0.6),
    (13, 1.2, "thunder", 0.35),
    ("lights_out", 0.0, "lamp_out", 0.9),
    ("lights_out", 0.05, "boom", 0.7),
    (15, 0.0, "step", 0.8), (15, 0.55, "step", 0.8), (15, 1.1, "step", 0.8), (15, 1.65, "step", 0.8),
    (16, "word:0", "knock", 1.0), (16, "word:1", "knock", 1.0), (16, "word:2", "knock", 1.0),
    (17, 0.2, "drip", 0.5), (17, 0.9, "drip", 0.5),
    (18, -0.6, "bell", 0.6),
    (20, "end", "drip", 0.5),
    (24, 0.0, "boom", 0.8),
    (25, "end", "boom", 0.6),
]

# Метки времени: свет гаснет в конце реплики 14 (на 03:00:00)
MARKS = {"lights_out": (14, "end", -0.1)}

BEDS = {
    "rain": [(1, 0.55), (3, 0.9), (6, 0.5), (9, 0.35), (13, 0.6), (14, 0.5), (15, 0.9), (16, 0.45), (25, 0.3)],
    "drone": (14, 0.9),          # гул с реплики 14 до конца
    "heartbeat": (22, 0.9),      # сердцебиение с реплики 22
}


def clock(T):
    """Таймер: 23:41 вечера, скачок к 02:59:5x на реплике 14, к концу реплики — 03:00:00."""
    lo = T.mark("lights_out")
    s14 = T.line_start(14)
    if T.t < s14:
        sec = 23 * 3600 + 41 * 60 + 12 + int(T.t)
        glitch = 0
    else:
        sec = 3 * 3600 + int(round(T.t - lo))
        glitch = 1 if T.t - s14 < 0.25 else 0
    sec %= 24 * 3600
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}", glitch


def overlays(ctx, T):
    """Интерфейс поверх кадров (кроме таймера и субтитров)."""
    if T.line_start(20) <= T.t < T.line_start(25):
        n = 1 if T.t < T.line_start(22) else 2 if T.t < T.line_start(24) else 3
        pulse = max(0.0, 1 - (T.t - T.line_start({1: 20, 2: 22, 3: 24}[n])) * 2)
        y = 160 if not (T.line_start(23) <= T.t < T.line_start(24)) else 365
        ui.counter(ctx, n, "«МИЛА…»", y=y, pulse=pulse)


def rules_state(T):
    """Сколько правил показано на полноэкранном списке."""
    shown, k = 0, 1.0
    for i, lid in enumerate((9, 10, 11, 12)):
        if T.t >= T.line_start(lid):
            shown = i + 1
            k = (T.t - T.line_start(lid)) / 0.5
    neq = T.t >= T.line_start(12) + 0.6 * T.line_dur(12)
    return shown, min(1.0, k), neq
