"""Эпизод: «Инфаркт. Каково это?» — крик в первую секунду, затем хук и механизм.

Озвучка — своя (voice/infarct.mp3, сделана пользователем в ElevenLabs), пословные тайминги —
расшифровка ElevenLabs Scribe (neon/episodes/infarct.words.json). Крик в начале —
звуковой эффект ElevenLabs (voice/infarct_scream.mp3).

Факты (ВОЗ, ESC, AHA):
- инфаркт миокарда чаще всего начинается с разрыва нестабильной атеросклеротической бляшки
  в коронарной артерии; на разрыв налипают тромбоциты, нити фибрина — тромб перекрывает просвет;
- без кровотока клетки сердечной мышцы начинают необратимо гибнуть примерно через 20–30 минут,
  некроз идёт волной от внутреннего слоя стенки наружу; погибшие кардиомиоциты не восстанавливаются,
  на их месте остаётся рубец;
- типичная боль: давящая, сжимающая за грудиной, отдаёт в левую руку, челюсть, спину, между лопаток;
  холодный пот, страх смерти, одышка; часто её принимают за изжогу;
- «время — мышца» (time is muscle): чем раньше открыта артерия, тем больше мышцы спасено;
- в России скорая — 103 (единый номер 112).
"""
from __future__ import annotations

import math

import ui
from gfx import GREY, H, W, WHITE, clamp, font, lerp, ramp

THEME = "red"
SERIES = "ДИАГНОЗ #05"
VOICE_ID = ""                        # озвучка своя, синтез не нужен
SPEED = 1.0
LEAD_IN = 2.05                       # сначала крик (~2 с), потом голос
TAIL = 1.8
CAPTIONS_HIDE = [("Инфаркт", "Всё начинается")]
SAMPLES = [("voice/infarct_scream.mp3", 0.0, 1.0)]

SCRIPT = """
Тебе кажется, что это просто *изжога*. Но через *двадцать* *минут* часть твоего сердца начнёт *умирать*.
*Инфаркт*. Каково *это*? Всё начинается тихо: в сосуде лопается *бляшка*.
На разрыв тут же слетаются *тромбоциты*, и тромб наглухо *перекрывает* сосуд.
Грудь *сдавливает*, будто на неё сел *слон*. Боль уходит в *левую* *руку*, *челюсть*, *спину*.
Холодный *пот*. Страх *смерти*. Без кислорода клетки сердца *гибнут*, и погибшие уже не *восстановятся*.
Врачи говорят: *время* — это *мышца*. Каждая минута ожидания — мёртвая *ткань*.
Почувствовал такое — не *терпи*. Звони в *скорую*. *Сейчас*.
"""

SHOTS = [
    dict(at=0, scene="face", p=dict(keys=[(0, "agony"), (1.55, "pain")], scream=True, red=1.0, seed=3), trans="cut"),
    dict(at="Тебе кажется", scene="burn", p=dict(keys=[(0, "uneasy"), ("изжога", "discomfort")]), trans="flash"),
    dict(at="Но через", scene="timer", trans="glitch"),
    dict(at="Инфаркт", scene="face", p=dict(keys=[(0, "fear"), ("Каково", "gasp")], red=0.6, z0=1.0, z1=1.08),
         trans="flash"),
    dict(at="Всё начинается", scene="artery", trans="black"),
    dict(at="На разрыв", scene="clot", trans="flash"),
    dict(at="Грудь", scene="press", p=dict(keys=[(0, "discomfort"), (0.5, "pain")]), trans="glitch"),
    dict(at="Боль уходит", scene="radiate", trans="flash"),
    dict(at="Холодный", scene="face", p=dict(keys=[(0, "pain"), ("Страх смерти", "terror")], sweat=True, pale=0.7,
                                              red=0.4, z0=1.04, z1=1.16, hand=0.25), trans="flash"),
    dict(at="Без кислорода", scene="cells", trans="black"),
    dict(at="Врачи", scene="clock", trans="flash"),
    dict(at="Каждая минута", scene="necro", trans="scan"),
    dict(at="Почувствовал", scene="face", p=dict(keys=[(0, "urgent"), ("не терпи", "grim")], z0=1.06, z1=1.14,
                                                  seed=5), trans="black"),
    dict(at="Звони", scene="call", trans="flash"),
]

TABS = ["СИМПТОМ", "МЕХАНИЗМ", "БОЛЬ", "ВРЕМЯ"]
TAB_BY_SHOT = {1: 0, 2: 0, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 3, 10: 3, 11: 3}


# --------------------------------------------------------------------------- #
def heat(T, tl, total):
    if T < tl.at("Тебе кажется"):
        return 1.0
    return 0.25 + 0.75 * clamp((T - tl.at("Тебе кажется")) / (tl.at("Почувствовал") - tl.at("Тебе кажется"))) ** 1.2


def hits(tl, shots):
    out = [(0.02, 1.0)]
    for sh in shots[1:]:
        amp = {"flash": 0.6, "glitch": 0.8, "black": 0.4, "scan": 0.25, "cut": 0.0}[sh.trans]
        if amp:
            out.append((sh.start, amp))
    for ph, a in (("умирать.", 0.7), ("лопается", 0.8), ("перекрывает", 0.7), ("слон.", 0.9), ("сейчас.", 0.9)):
        out.append((tl.at(ph), a))
    return out


def shot_index(g):
    return next(i for i, s in enumerate(g.shots) if s is g.shot)


def to_screen(g, x, y):
    c = getattr(g, "cam", {}) or {}
    z = c.get("zoom", 1.0)
    return ((x - c.get("cx", W / 2)) * z + W / 2 + c.get("dx", 0), (y - c.get("cy", H / 2)) * z + H / 2 + c.get("dy", 0))


def typed(lines, t, cps=28):
    out, budget = [], t * cps
    for s in lines:
        if budget <= 0:
            break
        out.append(s[: int(budget)])
        budget -= len(s) + 3
    return out


def ecg(t, st=0.0, bpm=100):
    """Отведение II: P-QRS-T; st — подъём сегмента ST («надгробие» при инфаркте)."""
    ph = (t * bpm / 60) % 1.0
    v = 0.12 * math.exp(-((ph - 0.12) / 0.035) ** 2)                       # P
    v += -0.15 * math.exp(-((ph - 0.27) / 0.012) ** 2)                     # Q
    v += 1.0 * math.exp(-((ph - 0.30) / 0.014) ** 2)                       # R
    v += -0.25 * math.exp(-((ph - 0.33) / 0.014) ** 2)                     # S
    v += st * 0.45 * (1 / (1 + math.exp(-(ph - 0.34) * 120))) * (1 / (1 + math.exp((ph - 0.56) * 40)))  # ST
    v += (0.3 + 0.25 * st) * math.exp(-((ph - 0.5) / 0.06) ** 2)          # T
    return v


def _minutes(g):
    tl, T = g.tl, g.T
    keys = [(tl.at("перекрывает"), 0), (tl.at("Грудь"), 3), (tl.at("Холодный"), 12), (tl.at("Без кислорода"), 20),
            (tl.at("гибнут"), 30), (tl.at("Врачи"), 40), (tl.at("Каждая минута"), 60), (tl.at("Почувствовал"), 90)]
    if T < keys[0][0] or T >= keys[-1][0]:
        return None
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if T < t1:
            k = (T - t0) / max(0.01, t1 - t0)
            return lerp(v0, v1, k), (v1 - v0) / max(0.1, t1 - t0)
    return None


# --------------------------------------------------------------------------- #
def overlay(U, g):
    th, tl, T = g.theme, g.tl, g.T
    idx = shot_index(g)
    n = len(g.shots)
    sh = g.shake

    def wy(win):
        return 1500 + win.h / 2

    def win_place(win, cx, cy, start, end):
        win.place(U, cx, cy, T - start, end - T, shake=sh)

    # ---- титул ----
    if idx == 3:
        t_in = T - g.shot.start - 0.05
        fade = 1 - clamp((T - (g.shots[4].start - 0.25)) / 0.25)
        band = fade * clamp(t_in / 0.4)
        for k in range(40):
            y0 = 560 + k * 24
            prof = math.sin(math.pi * (k + 0.5) / 40) ** 1.5
            U.d.rectangle((0, y0, W, y0 + 24), fill=(0, 0, 0, int(150 * band * prof)))
        ui.title_card(U, th, ["ИНФАРКТ"], t_in, cy=900, sub="КАКОВО ЭТО?", sub_t=T - tl.at("Каково"), alpha=fade)

    # ---- HUD ----
    hud = 0 < idx < n - 1 and idx != 3
    if hud:
        ui.hud_top(U, th, T, SERIES)
        if idx in TAB_BY_SHOT:
            ui.hud_tabs(U, th, TABS, TAB_BY_SHOT[idx])
    mn = _minutes(g)
    if mn and hud:
        v, speed = mn
        big = g.shot.scene in ("cells", "necro")
        ui.hud_counter(U, th, T, "МИН. БЕЗ КРОВОТОКА", v, "мышца гибнет", shake=min(1.0, speed / 8), compact=not big)

    # 1. «Изжога?»
    ui.toast(U, th, T - tl.at("изжога."), 1.4, "ИЗЖОГА?", y=620)

    # 2. Отсчёт 20 минут
    if g.shot.scene == "timer":
        t0, t1 = g.shot.start, tl.at("умирать.")
        k = clamp((T - t0) / max(0.1, t1 - t0))
        sec = int(round(20 * 60 * (1 - k)))
        txt = f"{sec // 60:02d}:{sec % 60:02d}"
        crit = k >= 1
        U.d.text((W / 2, 1560), txt, font=font("mono", 120), fill=(th.cap if crit else WHITE) + (255,), anchor="mm")
        U.g.text((W / 2, 1560), txt, font=font("mono", 120), fill=th.neon + (220,), anchor="mm", stroke_width=4,
                 stroke_fill=th.neon + (220,))
        U.d.text((W / 2, 1650), "ДО НЕОБРАТИМОЙ ГИБЕЛИ КЛЕТОК", font=font("mono", 30), fill=GREY + (255,), anchor="mm")

    # 3. Артерия: бляшка нестабильна -> разрыв
    a, b = tl.at("в сосуде"), tl.at("На разрыв") - 0.05
    if a <= T < b + 0.25:
        bad = T >= tl.at("лопается")
        w = ui.Window(th, 700, 230, "КОРОНАРНАЯ АРТЕРИЯ", "!" if bad else "i", critical=bad)
        w.frame(T)
        w.line(w.body_y, "БЛЯШКА ..... НЕСТАБИЛЬНА")
        if bad:
            w.line(w.body_y + 56, "ПОКРЫШКА ... РАЗРЫВ", th.cap, glow=True)
        win_place(w, W / 2, wy(w), a, b)

    # 4. ЭКГ: подъём ST после закупорки
    a, b = tl.at("и тромб"), tl.at("Боль уходит") - 0.05
    if a <= T < b + 0.25:
        st = clamp((T - tl.at("перекрывает")) / 1.2)
        w = ui.Window(th, 760, 270, "ЭКГ // ОТВЕДЕНИЕ II", "!" if st > 0.3 else "+", critical=st > 0.3)
        w.frame(T)
        p = w.pad
        x0, x1, ymid = p + 20, p + w.w - 20, p + 175
        pts = []
        for i in range(160):
            u = i / 159
            tt = T - (1 - u) * 2.4
            st_i = clamp((tt - tl.at("перекрывает")) / 1.2)
            pts.append((lerp(x0, x1, u), ymid - ecg(tt, st_i) * 80))
        w.d.line(pts, fill=(255, 255, 255, 255), width=3)
        w.g.line(pts, fill=th.neon + (255,), width=9)
        if st > 0.3:
            w.d.text((x1, p + 82), "ПОДЪЁМ ST", font=font("mono", 28), fill=th.cap + (255,), anchor="ra")
        win_place(w, W / 2, wy(w), a, b)

    # 5. Давление на грудь
    if g.shot.scene == "press":
        sx, sy = to_screen(g, W / 2 + 60, 1330)
        ui.reticle(U, th, T, sx, sy, 150, "ДАВЛЕНИЕ", "▲▲▲" if T > tl.at("будто") else "▲", side=-1,
                   alpha=ramp(T - g.shot.start, 0.3, 0.6))

    # 6. Иррадиация + симптомы
    for ph, txt, dur, y in (("левую руку", "БОЛЬ → ЛЕВАЯ РУКА", 1.2, 620), ("челюсть", "БОЛЬ → ЧЕЛЮСТЬ", 1.0, 700),
                            ("спину", "БОЛЬ → СПИНА", 1.1, 780), ("Холодный", "ХОЛОДНЫЙ ПОТ", 1.5, 620),
                            ("Страх смерти", "СТРАХ СМЕРТИ", 1.6, 740), ("не восстановятся", "ВОССТАНОВЛЕНИЕ: НЕТ", 1.4, 620)):
        ui.toast(U, th, T - tl.at(ph), dur, txt, y=y)

    # 7. Кислород в клетках
    a, b = tl.at("Без кислорода") + 0.2, tl.at("Врачи") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 200, "КАРДИОМИОЦИТЫ", "!", critical=True)
        w.frame(T)
        k = clamp((T - a) / (b - a))
        w.bar(w.body_y, 1 - k * 0.9, "КИСЛОРОД", f"{int(lerp(100, 10, k))} %")
        win_place(w, W / 2, wy(w) + 60, a, b)

    # 8. Время = мышца
    if g.shot.scene == "clock":
        k = clamp((T - tl.at("мышца.")) / 0.3)
        if k > 0:
            U.d.text((W / 2, 1600), "ВРЕМЯ = МЫШЦА", font=font("cap", 96), fill=WHITE + (int(255 * k),), anchor="mm")
            U.g.text((W / 2, 1600), "ВРЕМЯ = МЫШЦА", font=font("cap", 96), fill=th.neon + (int(220 * k),), anchor="mm",
                     stroke_width=5, stroke_fill=th.neon + (int(220 * k),))

    # 9. Зона некроза
    a, b = tl.at("Каждая минута") + 0.2, tl.at("Почувствовал") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 200, "ЛЕВЫЙ ЖЕЛУДОЧЕК", "!", critical=True)
        w.frame(T)
        k = clamp((T - a) / (b - a))
        w.bar(w.body_y, k * 0.45, "ЗОНА НЕКРОЗА", f"{int(45 * k)} %")
        win_place(w, W / 2, wy(w) + 60, a, b)


# --------------------------------------------------------------------------- #
def sound(mx, tl, shots, total):
    def level(t):
        if t < 2.0:
            return 0.15
        return 0.35 + 0.6 * clamp((t - 2) / (tl.at("Почувствовал") - 2)) ** 1.1 if t < tl.at("Звони") else 0.3

    mx.drone(total, level)
    mx.hit(0.02, 1.2)
    mx.glitch(0.05, 0.3)
    for sh in shots[1:]:
        g = {"flash": 0.9, "glitch": 0.9, "black": 0.7, "scan": 0.45, "cut": 0.0}[sh.trans]
        if sh.trans == "scan":
            mx.whoosh(sh.start, 0.8)
        if sh.trans == "glitch":
            mx.glitch(sh.start, 0.2)
        if g:
            mx.hit(sh.start, g)
    for ph in ("Инфаркт", "Грудь", "Холодный", "Почувствовал"):
        mx.riser(tl.at(ph), 1.5)
    mx.glitch(tl.at("лопается"), 0.25)
    mx.hit(tl.at("лопается"), 0.8)
    mx.hit(tl.at("перекрывает"), 0.7)
    mx.hit(tl.at("слон."), 1.1)
    mx.buzz(tl.at("слон."), 0.4)
    # сердце: учащается от изжоги к страху смерти
    t, bpm = tl.at("Тебе кажется"), 84
    while t < tl.at("Без кислорода"):
        mx.heartbeat(t, 0.75 + 0.3 * clamp((t - 2) / 30))
        bpm = 84 + 40 * clamp((t - tl.at("Тебе кажется")) / (tl.at("Страх смерти") - tl.at("Тебе кажется")))
        t += 60 / bpm
    # монитор ЭКГ во время закупорки
    t = tl.at("и тромб")
    while t < tl.at("Боль уходит"):
        mx.monitor_beep(t, 0.6)
        t += 0.6
    # разряды боли
    for ph in ("левую руку", "челюсть", "спину"):
        mx.glitch(tl.at(ph), 0.14, 1.3)
        mx.buzz(tl.at(ph), 0.25, 1.1)
    # часы
    t = tl.at("Врачи")
    while t < tl.at("Каждая минута"):
        mx.tick(t, 1.0, tock=int(t * 2) % 2 == 1)
        t += 0.5
    # интерфейс
    for ph, d in (("изжога.", 0), ("в сосуде", 0), ("лопается", 0), ("и тромб", 0), ("левую руку", 0),
                  ("Холодный", 0), ("Без кислорода", 0.2), ("Каждая минута", 0.2), ("Звони", 0)):
        mx.blip(tl.at(ph) + d, 1.0)
    mx.buzz(tl.at("лопается"))
    mx.typing(tl.at("в сосуде"), 1.0)
    # финал: набор номера и удар на «Сейчас»
    st = tl.at("Звони")
    for k in range(3):
        mx.blip(st + 0.05 + k * 0.3, 1.0, f=900 + k * 220)
    mx.hit(tl.at("сейчас."), 1.1)
