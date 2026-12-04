"""Эпизод: «Фатальная семейная бессонница. Каково это?»

Факты (сверено с медицинскими источниками):
- прионная болезнь, мутация гена PRNP (D178N + метионин в кодоне 129), наследуется доминантно:
  ребёнок носителя получает её с вероятностью 50 %;
- обычно начинается около 50 лет; прион разрушает таламус (прежде всего его передние и медиодорсальные ядра);
- нарастающая бессонница, панические атаки, тахикардия, потливость, лихорадка, суженные зрачки,
  затем галлюцинации и сноподобные состояния наяву (пациенты жестами повторяют бытовые действия),
  полная потеря сна, потеря веса, деменция, утрата речи;
- снотворные и седативные дают отключение, но не физиологический сон (на ЭЭГ нет фаз сна);
- смерть в среднем через ~18 месяцев (от 7 до 36); лечения нет;
- описана в итальянской семье из Венето; название — Лугарези и соавторы, Болонья, 1986;
  известна у нескольких десятков семей в мире.

Звёздочками *так* отмечены ключевые слова — они горят акцентом в субтитрах.
"""
from __future__ import annotations

import math

import art
import ui
from gfx import GREY, H, W, WHITE, clamp, font, lerp, ramp

THEME = "violet"            # мистика, сны (раздел 11 скилла)
SERIES = "ДИАГНОЗ #03"
VOICE_ID = "6RkJJz0pswOH4InYva25"   # Sergei — спокойный документальный голос (ElevenLabs, ru)
SPEED = 1.0
STABILITY = 0.55
LEAD_IN = 0.35
TAIL = 1.7
CAPTIONS_FROM = "Тебе пятьдесят"   # первая фраза — титульная карточка, без субтитров сверху

SCRIPT = """
*Фатальная* *семейная* *бессонница*. Каково *это*?
Тебе *пятьдесят* лет. Ты здоров. Но однажды ночью ты просто не можешь *уснуть*.
А ещё узнаешь, почему тебя не спасёт даже *снотворное*.
Виноват один *белок*. Сломанный ген достался тебе от *отца*. Шанс был *пятьдесят* на пятьдесят.
Этот белок сворачивается неправильно. Это *прион*. Он ломает соседние белки, а те — следующие. *Цепная* реакция.
Прион выедает *таламус* — ворота сна в самом центре мозга. И ворота больше *не* *закрываются*.
Первые месяцы ты спишь по *два* *часа*. Сердце *колотится*, тебя бросает в *пот*, зрачки сжимаются в *точку*.
Без причины накатывает *паника*.
Потом приходят *галлюцинации*. Ты видишь сны с *открытыми* глазами. Руки сами застёгивают *пуговицы*, которых нет.
Ты пьёшь снотворное. Тело отключается, но мозг *не* *спит*. Это не сон, а *отключка*. Отдыха *нет*.
Потом ты не спишь *совсем*. Ни минуты. Ты *худеешь*, путаешь слова, перестаёшь *говорить*.
Но внутри ты всё *понимаешь*.
В среднем через полтора года сердце просто *останавливается*.
Болезнь нашли в одной *итальянской* семье. Сегодня её знают лишь в нескольких *десятках* семей по всему миру.
*Лекарства* *нет*.
А сколько без сна продержался *ты*?
"""

# План: сцена из scenes.SCENES, якорь — первые слова фразы, с которой начинается план.
SHOTS = [
    dict(at=0, scene="hook", trans="cut"),
    dict(at="Тебе пятьдесят", scene="bedroom", p=dict(crane=True, awake="Но однажды", hours=1.2)),
    dict(at="А ещё узнаешь", scene="pills", trans="flash"),
    dict(at="Виноват один", scene="dna"),
    dict(at="Сломанный ген", scene="family", p=dict(chance="Шанс был"), trans="flash"),
    dict(at="Этот белок", scene="fold"),
    dict(at="Он ломает", scene="chain", trans="flash"),
    dict(at="Прион выедает", scene="brain"),
    dict(at="И ворота больше", scene="gates", trans="flash"),
    dict(at="Первые месяцы", scene="sleepring"),
    dict(at="Сердце колотится", scene="heart", p=dict(bpm=132), trans="flash"),
    dict(at="зрачки сжимаются", scene="eye", trans="flash"),
    dict(at="Без причины", scene="panic", trans="glitch"),
    dict(at="Потом приходят", scene="bedroom", p=dict(hallu=1.0, eyes_open=True, hours=3.6, spin_off=True),
         trans="black"),
    dict(at="Руки сами", scene="hands"),
    dict(at="Ты пьёшь", scene="eeg", p=dict(body_off="Тело отключается")),
    dict(at="Потом ты не спишь", scene="gaunt", trans="flash"),
    dict(at="Ты худеешь", scene="wasting"),
    dict(at="Но внутри", scene="trapped", trans="black"),
    dict(at="В среднем", scene="cold", p=dict(heart="сердце просто"), trans="cut"),
    dict(at="Болезнь нашли", scene="italy", trans="black"),
    dict(at="Сегодня её", scene="globe"),
    dict(at="Лекарства нет", scene="nocure", trans="flash"),
    dict(at="А сколько", scene="hook", p=dict(blinks=()), trans="cut"),
]

TABS = ["ДОСЬЕ", "МОЗГ", "СИМПТОМЫ", "СОН"]
TAB_BY_SHOT = {1: 0, 2: 0, 3: 0, 4: 0, 5: 1, 6: 1, 7: 1, 8: 1, 9: 3, 10: 2, 11: 2, 12: 2, 13: 3, 14: 2, 15: 3,
               16: 3, 17: 2, 18: 1, 20: 0, 21: 0, 22: 0}


# --------------------------------------------------------------------------- #
def heat(T, tl, total):
    """Тревога: красное (здесь фиолетовое) свечение нарастает к кульминации и гаснет в ч/б."""
    cold = tl.at("В среднем")
    if T < cold:
        return 0.1 + 0.8 * clamp(T / cold) ** 1.3
    if T < tl.at("Болезнь нашли"):
        return 0.0
    if T < tl.at("А сколько"):
        return 0.35
    return 0.12


def hits(tl, shots):
    out = []
    for sh in shots[1:]:
        amp = {"flash": 0.6, "glitch": 0.8, "black": 0.4, "scan": 0.25, "cut": 0.0}[sh.trans]
        if amp:
            out.append((sh.start, amp))
    for ph, a in (("колотится,", 0.5), ("паника.", 0.9), ("Лекарства нет", 1.0)):
        out.append((tl.at(ph), a))
    return out


def shot_index(g):
    return next(i for i, s in enumerate(g.shots) if s is g.shot)


def to_screen(g, x, y):
    c = getattr(g, "cam", {}) or {}
    z = c.get("zoom", 1.0)
    return ((x - c.get("cx", W / 2)) * z + W / 2 + c.get("dx", 0), (y - c.get("cy", H / 2)) * z + H / 2 + c.get("dy", 0))


def _days(g):
    tl = g.tl
    keys = [(tl.at("Первые месяцы"), 0), (tl.at("Сердце колотится"), 60), (tl.at("Без причины"), 120),
            (tl.at("Потом приходят"), 150), (tl.at("Ты пьёшь"), 230), (tl.at("Потом ты не спишь"), 290),
            (tl.at("Ты худеешь"), 420), (tl.at("Но внутри"), 470), (tl.at("сердце просто"), 540)]
    T = g.T
    if T <= keys[0][0]:
        return 0.0, 0.0
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if T < t1:
            k = (T - t0) / max(0.01, t1 - t0)
            return lerp(v0, v1, k), (v1 - v0) / max(0.1, t1 - t0)
    return 540.0, 0.0


def typed(lines, t, cps=26):
    """Печатная машинка по строкам."""
    out, budget = [], t * cps
    for s in lines:
        if budget <= 0:
            break
        out.append(s[: int(budget)])
        budget -= len(s) + 3
    return out


# --------------------------------------------------------------------------- #
def overlay(U, g):
    th, tl, T = g.theme, g.tl, g.T
    idx = shot_index(g)
    n = len(g.shots)
    sh = g.shake

    # ---- титульная карточка (обязательно первым: название, потом «Каково это?») ----
    if idx == 0:
        t_in = T - 0.15
        fade = 1 - clamp((T - (g.shots[1].start - 0.25)) / 0.25)
        band = fade * clamp(t_in / 0.4)
        for k in range(40):   # мягкая тёмная подложка под титром (без жёстких краёв)
            y0 = 560 + k * 24
            prof = math.sin(math.pi * (k + 0.5) / 40) ** 1.5
            U.d.rectangle((0, y0, W, y0 + 24), fill=(0, 0, 0, int(150 * band * prof)))
        ui.title_card(U, th, ["ФАТАЛЬНАЯ", "СЕМЕЙНАЯ", "БЕССОННИЦА"], t_in, cy=900,
                      sub="КАКОВО ЭТО?", sub_t=T - tl.at("Каково"), alpha=fade)

    # ---- постоянный HUD ----
    hud_on = 0 < idx < n - 1 and g.shot.scene != "cold"
    if hud_on:
        ui.hud_top(U, th, T, SERIES)
        if idx in TAB_BY_SHOT:
            ui.hud_tabs(U, th, TABS, TAB_BY_SHOT[idx])

    # ---- квест-трекер (открытая петля про снотворное) ----
    q0, q1 = tl.at("А ещё узнаешь"), tl.at("Отдыха нет")
    if q0 <= T < q1 + 2.5 and hud_on:
        done = clamp((T - q1) / 0.5)
        if g.shot.scene == "pills":
            ui.quest(U, th, T - q0, "ПОЧЕМУ НЕ СПАСЁТ\nСНОТВОРНОЕ", done=done, y=1300)
        else:
            col = th.cap if done > 0 else GREY
            U.d.rectangle((64, 386, 84, 406), outline=col + (255,), width=3)
            U.d.text((96, 396), "ЦЕЛЬ: ПОЧЕМУ НЕ СПАСЁТ СНОТВОРНОЕ", font=font("mono", 22), fill=GREY + (255,),
                     anchor="lm")

    # ---- «нервная» цифра: дни болезни ----
    d0, d1 = tl.at("Первые месяцы"), tl.at("В среднем") + 2.0
    if d0 <= T < d1 and g.shot.scene != "cold":
        days, speed = _days(g)
        big = g.shot.scene in ("sleepring", "trapped")
        ui.hud_counter(U, th, T, "ДЕНЬ БОЛЕЗНИ", days, "из ~540", shake=min(1.0, speed / 80), compact=not big)
    if g.shot.scene == "globe":
        k = clamp((T - g.shot.start) / max(0.1, (g.shot.end - g.shot.start) * 0.85))
        ui.hud_counter(U, th, T, "СЕМЕЙ В МИРЕ", int(36 * (1 - (1 - k) ** 3)), "известно")

    # ---- жизненные показатели ----
    vit = {9: (88, 37.4, 2.0, 0), 10: (132, 38.1, 2.0, 1), 11: (128, 38.3, 1.5, 1), 12: (151, 38.6, 1.0, 1),
           16: (104, 38.4, 0.0, 1)}
    if idx in vit:
        p, tc, s_h, al = vit[idx]
        jitter = math.sin(T * 13) * (3 if al else 1)
        ui.hud_vitals(U, th, T, p + jitter, tc + 0.05 * math.sin(T * 3), s_h, alarm=al)

    # ---- окна ----
    def win_place(win, cx, cy, start, end):
        win.place(U, cx, cy, T - start, end - T, shake=sh)

    # 1. Досье пациента
    a, b = tl.at("Ты здоров"), tl.at("А ещё узнаешь") - 0.1
    if a - 0.01 <= T < b + 0.25:
        w = ui.Window(th, 720, 380, "ДОСЬЕ // ПАЦИЕНТ", "i")
        w.frame(T)
        bad = T >= tl.at("Но однажды")
        y = w.body_y
        w.line(y, "ИМЯ ........ ТЫ")
        w.line(y + 52, "ВОЗРАСТ .... 50 ЛЕТ")
        w.line(y + 104, "СТАТУС ..... " + ("ЗДОРОВ?" if bad and int(T * 4) % 2 else "ЗДОРОВ"),
               th.cap if bad else WHITE)
        slept = 7.5 if T < tl.at("уснуть.") else 0.0
        w.line(y + 156, "СОН ........ " + f"{slept:.1f}".replace(".", ",") + " Ч", th.cap if slept == 0 else WHITE,
               glow=slept == 0)
        win_place(w, W / 2, 690, a, b)

    # 2. Анализ ДНК
    a, b = tl.at("Виноват один") + 0.6, tl.at("Сломанный ген") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 300, "АНАЛИЗ ДНК", "Д")
        w.frame(T)
        lines = typed(["ГЕН ........ PRNP", "МУТАЦИЯ .... D178N", "ТИП ........ НАСЛЕДСТВЕННЫЙ"], T - a)
        for k, s in enumerate(lines):
            w.line(w.body_y + k * 52, s, th.cap if k == 1 else WHITE)
        win_place(w, W / 2, 1320, a, b)

    # 3. Прицел на таламусе
    if g.shot.scene == "brain":
        spr = art.brain_sprite(th)
        tx, ty = spr.anchor("thalamus", W / 2 + 20, 1000, 1.0)
        sx, sy = to_screen(g, tx, ty)
        ui.reticle(U, th, T, sx, sy, 130, "ТАЛАМУС", "ПОВРЕЖДЁН", side=1, alpha=ramp(T - g.shot.start, 0.3, 0.6))

    # 4. Результаты скана
    a, b = tl.at("ворота сна") + 0.1, tl.at("Первые месяцы") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 720, 330, "СКАН // ТАЛАМУС", "+", critical=True)
        w.frame(T)
        k = clamp((T - a) / 0.8)
        w.bar(w.body_y, 0.23 * k + (1 - k), "НЕЙРОНЫ ТАЛАМУСА", f"{int(lerp(100, 23, k))} %")
        w.bar(w.body_y + 80, (1 - k) * 0.9, "ФИЛЬТР СИГНАЛОВ", f"{int(lerp(90, 0, k))} %")
        w.bar(w.body_y + 160, 0.0, "РЕЖИМ СНА", "НЕДОСТУПЕН")
        win_place(w, W / 2, 1300, a, b)

    # 5. Тосты симптомов
    for ph, txt, dur in (("Сердце колотится", "ПУЛЬС 132  ▲", 1.4), ("тебя бросает", "ПОТЛИВОСТЬ  ▲▲", 1.2),
                         ("Ты видишь сны", "СОН НАЯВУ: ДА", 1.6), ("Ни минуты", "СОН: 0 МИН", 1.5)):
        ui.toast(U, th, T - tl.at(ph), dur, txt, y=740 if "ПОТ" in txt else 620)

    # 6. Прицел на зрачке
    if g.shot.scene == "eye":
        sx, sy = to_screen(g, W / 2, 1020)
        k = clamp((T - g.shot.start - 0.25) / 0.95)
        ui.reticle(U, th, T, sx, sy, 120, "ЗРАЧОК", f"{lerp(5.0, 1.5, k):.1f} ММ".replace(".", ","), side=-1)

    # 7. Паника — критический алерт
    a, b = tl.at("Без причины") + 0.3, tl.at("Потом приходят") - 0.1
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 260, "СИСТЕМА // ТРЕВОГА", "!", critical=True)
        w.frame(T)
        w.line(w.body_y, "ПАНИКА", th.cap, 40, glow=True)
        w.line(w.body_y + 62, "ПРИЧИНА ..... НЕ НАЙДЕНА")
        win_place(w, W / 2, 1360, a, b)

    # 8. Терминал: снотворное
    a, b = tl.at("Тело отключается"), tl.at("Потом ты не спишь") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 840, 330, "ЛОГ // ЭЭГ", ">")
        w.frame(T)
        src = ["> СЕДАЦИЯ ........... OK", "> ТОНУС МЫШЦ ........ 0 %", "> ФАЗА СНА .......... НЕ НАЙДЕНА",
               "> ОТДЫХ МОЗГА ....... 0 %"]
        t2 = T - a
        if T < tl.at("Это не сон"):
            t2 = min(t2, len(src[0]) / 26 + len(src[1]) / 26 + 0.2)
        for k, s in enumerate(typed(src, t2, 30)):
            w.line(w.body_y + k * 50, s, th.cap if k >= 2 else WHITE, 28)
        if int(T * 3) % 2 == 0:
            w.line(w.body_y + 4 * 50, "▌", WHITE, 28)
        win_place(w, W / 2, 1310, a, b)

    # 9. Цель выполнена
    a = tl.at("Отдыха нет") + 0.3
    if a <= T < a + 1.8:
        w = ui.Window(th, 620, 150, "ЦЕЛЬ ВЫПОЛНЕНА", "+")
        w.frame(T)
        w.line(w.body_y - 6, "СНОТВОРНОЕ ≠ СОН", th.cap, 36, glow=True)
        win_place(w, W / 2, 760, a, a + 1.8)

    # 10. Жуткий факт
    a, b = tl.at("Но внутри") + 0.4, tl.at("В среднем") - 0.1
    if a <= T < b + 0.25:
        w = ui.Window(th, 660, 190, "ЖУТКИЙ ФАКТ #3", "*")
        w.frame(T)
        w.line(w.body_y, "СОЗНАНИЕ ..... ЯСНОЕ")
        w.line(w.body_y + 50, "ВЫХОД ........ НЕТ", th.cap)
        win_place(w, W / 2, 1380, a, b)

    # 11. Сигнал потерян
    a, b = tl.at("останавливается.") + 0.1, tl.at("Болезнь нашли") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 230, "МОНИТОР // СБОЙ", "!", critical=True)
        w.frame(T)
        w.line(w.body_y + 10, "СИГНАЛ ПОТЕРЯН", WHITE, 46, glow=True)
        win_place(w, W / 2, 520, a, b)

    # 12. История болезни
    a, b = tl.at("итальянской") + 0.2, tl.at("Сегодня её") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 720, 260, "АРХИВ // 1986", "i")
        w.frame(T)
        for k, s in enumerate(typed(["ОПИСАНА ...... БОЛОНЬЯ, 1986", "СЕМЬЯ ........ ВЕНЕТО", "ЛЕЧЕНИЕ ...... —"],
                                    T - a, 34)):
            w.line(w.body_y + k * 52, s)
        win_place(w, W / 2, 1380, a, b)

    # 13. Лечения нет
    a, b = tl.at("Лекарства нет") + 0.5, tl.at("А сколько") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 640, 190, "ПОИСК ЛЕЧЕНИЯ", "?", critical=True)
        w.frame(T)
        w.line(w.body_y, "РЕЗУЛЬТАТОВ: 0", th.cap, 40, glow=True)
        win_place(w, W / 2, 1380, a, b)

    # 14. Опрос (концовка) + курсор
    a, b = tl.at("А сколько") + 0.25, g.total - 0.45
    if a <= T < b + 0.25:
        w = ui.Window(th, 760, 330, "ОПРОС", "?")
        w.frame(T)
        w.line(w.body_y + 4, "А СКОЛЬКО ТЫ", WHITE, 40)
        w.line(w.body_y + 56, "ПРОДЕРЖАЛСЯ БЕЗ СНА?", WHITE, 40)
        click_t = T - (a + 1.3)
        p = w.pad
        bx = w.button(p + w.w - 30, p + w.h - 84, "48+ Ч", hover=clamp((T - a - 0.9) / 0.3))
        w.button(bx[0] - 20, p + w.h - 84, "СУТКИ")
        win_place(w, W / 2, 1300, a, b)
        if T - a > 0.3:
            k = clamp((T - a - 0.3) / 0.6)
            kk = k * k * (3 - 2 * k)
            tx = W / 2 - w.img.width / 2 + (bx[0] + bx[2]) / 2
            ty = 1300 - w.img.height / 2 + (bx[1] + bx[3]) / 2
            ui.cursor(U, lerp(W / 2 + 300, tx, kk), lerp(1600, ty, kk), click_t)


# --------------------------------------------------------------------------- #
def sound(mx, tl, shots, total):
    cold, cold_end = tl.at("В среднем"), tl.at("Болезнь нашли")

    def level(t):
        if t < cold - 0.4:
            return 0.35 + 0.65 * clamp(t / cold) ** 1.2
        if t < cold:
            return 0.0
        if t < cold_end:
            return 0.08
        if t < tl.at("А сколько"):
            return 0.45
        return 0.3

    mx.drone(total, level)
    mx.hit(0.0, 1.0)
    mx.riser(0.9, 0.9, 0.6)
    # смены планов
    for sh in shots[1:]:
        g = {"flash": 0.9, "glitch": 0.9, "black": 0.8, "scan": 0.45, "cut": 0.0}[sh.trans]
        if sh.trans == "scan":
            mx.whoosh(sh.start, 0.8)
        if sh.trans == "glitch":
            mx.glitch(sh.start, 0.2)
        if g and not (cold <= sh.start < cold_end):
            mx.hit(sh.start, g)
    # райзеры перед кульминациями (с обрывом)
    for ph in ("Прион выедает", "Без причины", "Потом приходят", "Лекарства нет"):
        mx.riser(tl.at(ph), 1.6)
    # часы
    for k in range(int(tl.at("Тебе пятьдесят"))):
        mx.tick(0.5 + k, 0.8, tock=k % 2 == 1)
    b0, b1 = tl.at("Тебе пятьдесят"), tl.at("А ещё узнаешь")
    t = b0
    while t < b1:
        mx.tick(t, 1.0, tock=int(t) % 2 == 1)
        t += 1.0 if t < tl.at("Но однажды") else 0.25
    # холодная пауза: часы замедляются, сердце, монитор, плоская линия
    hb = tl.at("сердце просто")
    tick_t, prev = cold, None
    while tick_t < hb:
        u = (tick_t - cold) / max(0.1, hb - cold)
        sec = math.floor(tick_t * (1 - 0.6 * u))
        if prev is not None and sec != prev:
            mx.tick(tick_t, 1.6, tock=sec % 2 == 1)
        prev = sec
        tick_t += 1 / 60
    t = hb
    while t < hb + 1.6:
        bpm = lerp(55, 28, clamp((t - hb) / 1.2))
        mx.heartbeat(t, 1.0)
        mx.monitor_beep(t + 0.05, 1.0)
        t += 60 / bpm
    flat = tl.at("останавливается.")
    mx.flatline(max(flat, hb + 1.6), 2.4)
    # сердцебиение: ускоряется к панике
    t = tl.at("Сердце колотится")
    end = tl.at("Ты пьёшь")
    while t < end:
        bpm = 132 if t < tl.at("Без причины") else 150 if t < tl.at("Потом приходят") else 104
        mx.heartbeat(t, 0.9)
        t += 60 / bpm
    t = tl.at("Но внутри")
    while t < cold - 0.4:
        mx.heartbeat(t, 0.7)
        t += 60 / 64
    # галлюцинации: шёпоты
    mx.whisper_pad(tl.at("Потом приходят"), tl.at("Ты пьёшь") - tl.at("Потом приходят"), 0.8)
    # интерфейс
    for ph, d in (("Ты здоров", 0), ("Виноват один", 0.6), ("ворота сна", 0.1), ("Без причины", 0.3),
                  ("Тело отключается", 0), ("Отдыха нет", 0.3), ("Но внутри", 0.4), ("итальянской", 0.2),
                  ("Лекарства нет", 0.5), ("А сколько", 0.25), ("Сердце колотится", 0), ("тебя бросает", 0),
                  ("Ты видишь сны", 0), ("Ни минуты", 0)):
        mx.blip(tl.at(ph) + d, 1.0)
    mx.buzz(tl.at("Без причины") + 0.3)
    mx.buzz(tl.at("ворота сна") + 0.1)
    mx.typing(tl.at("Виноват один") + 0.6, 2.0)
    mx.typing(tl.at("Тело отключается"), 3.0)
    mx.typing(tl.at("итальянской") + 0.2, 2.0)
    mx.glitch(tl.at("паника."), 0.25)
    mx.blip(tl.at("А сколько") + 1.55, 1.4, f=900)
