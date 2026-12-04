"""Эпизод: «Сифилис. Каково это?» — с хуком в первые секунды.

Факты (сверено с ВОЗ, CDC и учебниками по дерматовенерологии):
- возбудитель — бледная трепонема (Treponema pallidum), спиральная бактерия (спирохета) 6–15 мкм;
  передаётся в основном половым путём, проникает через микротравмы кожи и слизистых и уходит в кровь;
- первичный сифилис: в среднем через ~3 недели (10–90 дней) на месте заражения — твёрдый шанкр:
  плотная, ровная, обычно безболезненная язва; заживает сама за 3–6 недель;
- вторичный: через несколько недель–месяцев — сыпь, в том числе на ладонях и подошвах, лихорадка,
  увеличенные лимфоузлы, очаговое выпадение волос; тоже проходит без лечения;
- скрытый (латентный) период без симптомов — годы и десятилетия;
- третичный — примерно у трети нелеченых, через 10–30 лет: поражение аорты (аневризма), нервной
  системы (зрачки Аргайла Робертсона — не реагируют на свет; спинная сухотка со стреляющими болями
  в ногах), прогрессивный паралич (изменение личности, бред величия, деменция). В начале XX века
  такие больные составляли заметную долю (по разным оценкам до ~20 %) пациентов психиатрических больниц;
- эпидемия в Европе с 1494–1495 гг. (осада Неаполя); итальянцы называли болезнь «французской»,
  французы — «неаполитанской»; веками лечили ртутью, которая отравляла больных;
- с 1943 года — пенициллин; ранний сифилис излечивается одной инъекцией бензатин-пенициллина;
- ВОЗ: в 2022 году ~8 млн новых случаев среди взрослых 15–49 лет.

Звёздочками *так* отмечены ключевые слова — они горят акцентом в субтитрах.
"""
from __future__ import annotations

import math

import art
import ui
from gfx import GREY, H, W, WHITE, clamp, font, lerp, ramp

THEME = "red"
SERIES = "ДИАГНОЗ #04"
VOICE_ID = "gMIlPNegT3C1SdNBp6rW"   # Maxim — глубокий мужской голос рассказчика (ElevenLabs, ru)
SPEED = 1.0
STABILITY = 0.5
LEAD_IN = 0.35
TAIL = 1.8
CAPTIONS_HIDE = [("Сифилис. Каково", "Одна ночь")]   # там титульная карточка

SCRIPT = """
Она *не* *болит*. Совсем. Именно поэтому она может забрать твой *разум*. *Сифилис*. Каково *это*?
Одна ночь. Один *контакт*. В тебя проникает бактерия-штопор — бледная *трепонема*.
Она ввинчивается в кожу и уходит в *кровь*.
Через три недели появляется *язва*. Твёрдая, ровная и совершенно *безболезненная*.
Через месяц она исчезает сама. Ты думаешь — *пронесло*. Но это только *начало*.
Ещё через пару месяцев — *сыпь*. Даже на *ладонях* и ступнях. *Жар*, волосы выпадают *клочьями*.
И снова всё проходит *само*.
Теперь болезнь *молчит*. Годами. Ты выглядишь здоровым, а бактерии тихо живут в твоих *сосудах*.
Через десять, двадцать, *тридцать* лет у каждого *третьего* без лечения она *возвращается*.
Стенка *аорты* истончается и раздувается, как *пузырь*. Зрачки перестают реагировать на *свет*.
В ноги бьют внезапные боли, как удар *током*.
А потом бактерии добираются до *мозга*. Меняется *характер*. Ты путаешь слова, видишь *заговоры*,
считаешь себя *королём*. Это прогрессивный *паралич*. Когда-то им были забиты *психбольницы*.
Пятьсот лет назад эта болезнь пронеслась по *Европе*. Итальянцы звали её *французской*,
французы — *неаполитанской*. Лечили *ртутью* и травили людей вместо бактерий.
Сегодня ранний сифилис лечит один *укол* пенициллина. Но за год им заражаются *восемь* *миллионов* человек.
И многие даже не знают. Ведь язва не *болит*.
А ты бы *заметил*?
"""

SHOTS = [
    dict(at=0, scene="sore", p=dict(z1=1.3), trans="cut"),
    dict(at="Именно поэтому", scene="xhead", p=dict(xray="разум"), trans="glitch"),
    dict(at="Сифилис. Каково", scene="hook", p=dict(blinks=()), trans="flash"),
    dict(at="Одна ночь", scene="contact", p=dict(spark="Один контакт"), trans="black"),
    dict(at="В тебя проникает", scene="micro", trans="flash"),
    dict(at="Она ввинчивается", scene="drill", trans="scan"),
    dict(at="Через три недели", scene="sore", p=dict(grow=True, heal="исчезает"), trans="flash"),
    dict(at="Ты думаешь", scene="hook", p=dict(blinks=(0.5,)), trans="cut"),
    dict(at="Ещё через пару", scene="palms", trans="flash"),
    dict(at="Жар", scene="fever", p=dict(calm="И снова"), trans="flash"),
    dict(at="Теперь болезнь", scene="latent", trans="black"),
    dict(at="Через десять", scene="gaunt", trans="flash"),
    dict(at="у каждого третьего", scene="third", trans="cut"),
    dict(at="Стенка аорты", scene="aorta", trans="flash"),
    dict(at="Зрачки перестают", scene="pupil", p=dict(light="свет"), trans="flash"),
    dict(at="В ноги", scene="legs", trans="glitch"),
    dict(at="А потом бактерии", scene="mind", trans="black"),
    dict(at="Меняется характер", scene="paresis", p=dict(board="видишь заговоры", crown="королём"), trans="glitch"),
    dict(at="Это прогрессивный", scene="ward", trans="flash"),
    dict(at="Пятьсот лет", scene="naples", trans="black"),
    dict(at="Лечили ртутью", scene="mercury", trans="flash"),
    dict(at="Сегодня ранний", scene="syringe", trans="flash"),
    dict(at="Но за год", scene="worldwide", trans="scan"),
    dict(at="И многие", scene="sore", p=dict(desat=1.0, z1=1.12), trans="cut"),
    dict(at="А ты бы", scene="hook", p=dict(blinks=()), trans="cut"),
]

TABS = ["ЗАРАЖЕНИЕ", "СТАДИИ", "МОЗГ", "ИСТОРИЯ"]
TAB_BY_SHOT = {3: 0, 4: 0, 5: 0, 6: 1, 7: 1, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1, 13: 1, 14: 2, 15: 2, 16: 2, 17: 2,
               18: 2, 19: 3, 20: 3, 21: 3, 22: 3}
STAGES = [("Через три недели", "I · ПЕРВИЧНАЯ"), ("Ещё через пару", "II · ВТОРИЧНАЯ"),
          ("Теперь болезнь", "СКРЫТАЯ"), ("у каждого третьего", "III · ТРЕТИЧНАЯ")]


# --------------------------------------------------------------------------- #
def heat(T, tl, total):
    cold, cold_end = tl.at("И многие"), tl.at("А ты бы")
    if T < cold:
        return 0.15 + 0.85 * clamp(T / tl.at("Это прогрессивный")) ** 1.2 if T < tl.at("Пятьсот лет") else 0.45
    if T < cold_end:
        return 0.0
    return 0.2


def hits(tl, shots):
    out = []
    for sh in shots[1:]:
        amp = {"flash": 0.6, "glitch": 0.8, "black": 0.4, "scan": 0.25, "cut": 0.0}[sh.trans]
        if amp:
            out.append((sh.start, amp))
    for ph, a in (("разум.", 0.9), ("начало.", 0.7), ("возвращается.", 0.8), ("королём.", 0.7), ("болит.", 0.0)):
        if a:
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


def _counter(g):
    """«Нервная» цифра: дни после заражения, затем годы."""
    tl, T = g.tl, g.T
    days = [(tl.at("Через три недели"), 21), (tl.at("Через месяц"), 40), (tl.at("Ещё через пару"), 70),
            (tl.at("Жар"), 95), (tl.at("Теперь болезнь"), 130)]
    years = [(tl.at("Теперь болезнь"), 0.4), (tl.at("Через десять"), 3), (tl.at("двадцать,"), 20),
             (tl.at("тридцать"), 30)]
    if T < days[0][0] or T >= tl.at("у каждого третьего"):
        return None
    keys, label, unit = (days, "ДЕНЬ ЗАРАЖЕНИЯ", "после контакта") if T < years[0][0] else \
        (years, "ЛЕТ С ЗАРАЖЕНИЯ", "без симптомов")
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if T < t1:
            k = (T - t0) / max(0.01, t1 - t0)
            return label, lerp(v0, v1, k), unit, (v1 - v0) / max(0.1, t1 - t0)
    return label, keys[-1][1], unit, 0.0


def stage_bar(U, th, T, tl):
    cur = -1
    for i, (ph, _) in enumerate(STAGES):
        if T >= tl.at(ph):
            cur = i
    if cur < 0 or T >= tl.at("Пятьсот лет"):
        return
    x, y = 52, 386
    U.d.rounded_rectangle((x, y - 20, x + 470, y + 22), 6, fill=(0, 0, 0, 150), outline=(255, 255, 255, 80), width=2)
    U.d.text((x + 14, y), "СТАДИЯ", font=font("mono", 22), fill=GREY + (255,), anchor="lm")
    U.d.text((x + 120, y), STAGES[cur][1], font=font("mono", 24), fill=th.cap + (255,), anchor="lm")
    U.g.text((x + 120, y), STAGES[cur][1], font=font("mono", 24), fill=th.neon + (200,), anchor="lm")
    for i in range(4):
        cx = x + 400 + i * 16
        U.d.ellipse((cx - 5, y - 5, cx + 5, y + 5), fill=(th.cap if i <= cur else GREY) + (255,))


def big_number(U, th, T, label, value, unit, y=430):
    """Счётчик на миллионы: как ui.hud_counter, но шире и мельче, чтобы «8 000 000» влезло в рамку."""
    x1 = W - 64
    box = (x1 - 420, y - 14, x1 + 10, y + 150)
    U.d.rounded_rectangle(box, 8, fill=(0, 0, 0, 150), outline=(255, 255, 255, 90), width=2)
    ui.brackets(U.d, box, th.neon + (255,), ln=22, wd=4)
    txt = f"{value:,.0f}".replace(",", " ")
    U.d.text((x1 - 10, y + 4), label, font=font("mono", 24), fill=GREY + (255,), anchor="ra")
    U.d.text((x1 - 10, y + 46), txt, font=font("mono", 58), fill=WHITE + (255,), anchor="ra")
    U.g.text((x1 - 10, y + 46), txt, font=font("mono", 58), fill=th.neon + (220,), anchor="ra",
             stroke_width=4, stroke_fill=th.neon + (220,))
    U.d.text((x1 - 10, y + 118), unit, font=font("mono", 24), fill=th.cap + (255,), anchor="ra")


# --------------------------------------------------------------------------- #
def overlay(U, g):
    th, tl, T = g.theme, g.tl, g.T
    idx = shot_index(g)
    n = len(g.shots)
    sh = g.shake

    def wy(win):   # окна — под вкладками HUD (y≈1452), чтобы не перекрывать их
        return 1500 + win.h / 2

    def win_place(win, cx, cy, start, end):
        win.place(U, cx, cy, T - start, end - T, shake=sh)

    # ---- хук: прицел на язве, «БОЛЬ 0 %» ----
    if g.shot.scene == "sore":
        sx, sy = to_screen(g, 540, 1000)
        k = ramp(T - g.shot.start, 0.25, 0.55)
        if idx == 6:
            k *= clamp((tl.at("исчезает") + 1.0 - T) / 0.4)
        ui.reticle(U, th, T, sx, sy, 190, "БОЛЬ: 0 %", "", side=1, alpha=k)

    # ---- титул: название, потом «Каково это?» ----
    if idx == 2:
        t_in = T - g.shot.start - 0.05
        fade = 1 - clamp((T - (g.shots[3].start - 0.25)) / 0.25)
        band = fade * clamp(t_in / 0.4)
        for k in range(40):
            y0 = 560 + k * 24
            prof = math.sin(math.pi * (k + 0.5) / 40) ** 1.5
            U.d.rectangle((0, y0, W, y0 + 24), fill=(0, 0, 0, int(150 * band * prof)))
        ui.title_card(U, th, ["СИФИЛИС"], t_in, cy=900, sub="КАКОВО ЭТО?", sub_t=T - tl.at("Каково"), alpha=fade)

    # ---- постоянный HUD ----
    if 2 < idx < n - 2:
        ui.hud_top(U, th, T, SERIES)
        if idx in TAB_BY_SHOT:
            ui.hud_tabs(U, th, TABS, TAB_BY_SHOT[idx])
        stage_bar(U, th, T, tl)
    cnt = _counter(g)
    if cnt and 2 < idx < n - 2:
        label, v, unit, speed = cnt
        big = g.shot.scene in ("latent", "gaunt")
        ui.hud_counter(U, th, T, label, v, unit, shake=min(1.0, abs(speed) / 15), compact=not big)
    if g.shot.scene == "worldwide":
        k = clamp((T - g.shot.start) / max(0.1, (g.shot.end - g.shot.start) * 0.8))
        big_number(U, th, T, "НОВЫХ СЛУЧАЕВ / ГОД", 8_000_000 * (1 - (1 - k) ** 3), "по данным ВОЗ")

    # 1. Возбудитель
    a, b = tl.at("бактерия-штопор"), tl.at("Она ввинчивается") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 720, 300, "ВОЗБУДИТЕЛЬ", "+")
        w.frame(T)
        lines = typed(["TREPONEMA PALLIDUM", "ФОРМА ...... СПИРАЛЬ", "ДЛИНА ...... 6–15 МКМ"], T - a)
        for k, s in enumerate(lines):
            w.line(w.body_y + k * 52, s, th.cap if k == 0 else WHITE)
        win_place(w, W / 2, wy(w), a, b)

    # 2. Тосты симптомов
    for ph, txt, dur, y in (("безболезненная.", "БОЛЕВЫХ ОЩУЩЕНИЙ: НЕТ", 1.3, 620), ("исчезает", "ЯЗВА: ЗАЖИЛА", 1.3, 620),
                            ("сыпь.", "СЫПЬ: ЛАДОНИ, СТОПЫ", 1.6, 620), ("Жар", "ТЕМП. 38,9 °C  ▲", 1.2, 620),
                            ("волосы", "ВОЛОСЫ: ВЫПАДАЮТ", 1.4, 740), ("И снова", "СИМПТОМЫ: ИСЧЕЗЛИ", 1.4, 620),
                            ("током.", "ПРОСТРЕЛЫ В НОГАХ", 1.2, 620)):
        ui.toast(U, th, T - tl.at(ph), dur, txt, y=y)

    # 3. «Пронесло?» -> «Это только начало»
    a, b = tl.at("Ты думаешь") + 0.1, tl.at("Ещё через пару") - 0.05
    if a <= T < b + 0.25:
        bad = T >= tl.at("начало.")
        w = ui.Window(th, 660, 200, "СТАТУС // ПАЦИЕНТ", "!" if bad else "i", critical=bad)
        w.frame(T)
        w.line(w.body_y, "ЗДОРОВ?" if not bad else "СТАДИЯ 1 ИЗ 4", th.cap if bad else WHITE, 40, glow=bad)
        win_place(w, W / 2, wy(w), a, b)

    # 4. Скрытая стадия
    a, b = tl.at("Ты выглядишь"), tl.at("Через десять") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 250, "АНАЛИЗ КРОВИ", "+")
        w.frame(T)
        for k, s in enumerate(typed(["СИМПТОМЫ ...... НЕТ", "ТРЕПОНЕМЫ ..... ЕСТЬ"], T - a, 30)):
            w.line(w.body_y + k * 56, s, th.cap if k == 1 else WHITE, glow=k == 1)
        win_place(w, W / 2, wy(w), a, b)

    # 5. Прогноз без лечения
    a, b = tl.at("у каждого третьего") + 0.3, tl.at("Стенка аорты") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 220, "ПРОГНОЗ БЕЗ ЛЕЧЕНИЯ", "!", critical=True)
        w.frame(T)
        w.line(w.body_y, "ТРЕТИЧНЫЙ СИФИЛИС", WHITE, 34)
        w.line(w.body_y + 54, "1 ИЗ 3", th.cap, 44, glow=True)
        win_place(w, W / 2, wy(w), a, b)

    # 6. Аорта
    a, b = tl.at("истончается") , tl.at("Зрачки перестают") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 230, "СКАН // АОРТА", "!", critical=True)
        w.frame(T)
        k = clamp((T - a) / 1.6)
        w.bar(w.body_y, 1 - 0.8 * k, "ТОЛЩИНА СТЕНКИ", f"{int(lerp(100, 20, k))} %")
        w.line(w.body_y + 90, "АНЕВРИЗМА", th.cap, 36, glow=True)
        win_place(w, W / 2, wy(w), a, b)

    # 7. Зрачок
    if g.shot.scene == "pupil":
        sx, sy = to_screen(g, W / 2, 1020)
        ok = T >= tl.at("свет")
        ui.reticle(U, th, T, sx, sy, 120, "НА СВЕТ: НЕТ" if ok else "НА СВЕТ: ...", "", side=-1,
                   alpha=ramp(T - g.shot.start, 0.2, 0.5))

    # 8. Нейросифилис
    if g.shot.scene == "mind":
        spr = art.brain_sprite(th)
        bx, by = spr.anchor("brain", W / 2 + 20, 1000, 1.0)
        sx, sy = to_screen(g, bx, by)
        ui.reticle(U, th, T, sx, sy, 170, "НЕЙРОСИФИЛИС", "", side=1, alpha=ramp(T - g.shot.start, 0.4, 0.7))

    # 9. Архив психбольницы
    a, b = tl.at("Когда-то им") , tl.at("Пятьсот лет") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 720, 250, "АРХИВ // 1910", "i")
        w.frame(T)
        for k, s in enumerate(typed(["ДИАГНОЗ .... ПРОГР. ПАРАЛИЧ", "ПАЦИЕНТОВ .. ДО 20 %"], T - a, 32)):
            w.line(w.body_y + k * 56, s, th.cap if k == 1 else WHITE)
        win_place(w, W / 2, wy(w), a, b)

    # 10. Имена болезни
    a, b = tl.at("Итальянцы звали"), tl.at("Лечили ртутью") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 760, 250, "ИМЕНА БОЛЕЗНИ // 1495", "?")
        w.frame(T)
        src = ["ИТАЛИЯ .... «ФРАНЦУЗСКАЯ»", "ФРАНЦИЯ ... «НЕАПОЛИТАНСКАЯ»"]
        t2 = T - a if T >= tl.at("французы") else min(T - a, len(src[0]) / 30)
        for k, s in enumerate(typed(src, t2, 30)):
            w.line(w.body_y + k * 56, s)
        win_place(w, W / 2, wy(w), a, b)

    # 11. Ртуть
    a, b = tl.at("Лечили ртутью") + 0.2, tl.at("Сегодня ранний") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 230, "ЛЕЧЕНИЕ // XVI–XIX ВВ.", "!", critical=True)
        w.frame(T)
        w.line(w.body_y, "ПРЕПАРАТ .... РТУТЬ (Hg)")
        w.line(w.body_y + 56, "ЭФФЕКТ ...... ОТРАВЛЕНИЕ", th.cap, glow=True)
        win_place(w, W / 2, wy(w), a, b)

    # 12. Пенициллин
    a, b = tl.at("укол") + 0.1, tl.at("Но за год") - 0.05
    if a <= T < b + 0.25:
        w = ui.Window(th, 700, 230, "ЛЕЧЕНИЕ // С 1943", "+")
        w.frame(T)
        w.line(w.body_y, "ПЕНИЦИЛЛИН ... 1 УКОЛ")
        w.line(w.body_y + 56, "РАННЯЯ СТАДИЯ . ИЗЛЕЧИМА", th.cap, glow=True)
        win_place(w, W / 2, wy(w), a, b)

    # 13. Опрос + курсор (финал, петля к хуку)
    a, b = tl.at("А ты бы") + 0.25, g.total - 0.45
    if a <= T < b + 0.25:
        w = ui.Window(th, 760, 300, "ОПРОС", "?")
        w.frame(T)
        w.line(w.body_y + 10, "А ТЫ БЫ ЗАМЕТИЛ?", WHITE, 46)
        p = w.pad
        bx = w.button(p + w.w - 30, p + w.h - 84, "НЕТ", hover=clamp((T - a - 0.9) / 0.3))
        w.button(bx[0] - 20, p + w.h - 84, "ДА")
        win_place(w, W / 2, 1300, a, b)
        if T - a > 0.3:
            k = clamp((T - a - 0.3) / 0.6)
            kk = k * k * (3 - 2 * k)
            tx = W / 2 - w.img.width / 2 + (bx[0] + bx[2]) / 2
            ty = 1300 - w.img.height / 2 + (bx[1] + bx[3]) / 2
            ui.cursor(U, lerp(W / 2 + 300, tx, kk), lerp(1600, ty, kk), T - (a + 1.3))


# --------------------------------------------------------------------------- #
def sound(mx, tl, shots, total):
    cold, cold_end = tl.at("И многие"), tl.at("А ты бы")

    def level(t):
        if t < 0.15:
            return 0.0
        if t < cold - 0.3:
            return 0.4 + 0.6 * clamp(t / tl.at("Пятьсот лет")) ** 1.1 if t < tl.at("Пятьсот лет") else 0.5
        if t < cold:
            return 0.0
        if t < cold_end:
            return 0.06
        return 0.3

    mx.drone(total, level)
    # хук: удар сразу, глитч и удар на «разум»
    mx.hit(0.02, 1.1)
    mx.riser(tl.at("разум."), 1.4, 0.8)
    mx.glitch(tl.at("разум."), 0.3)
    mx.hit(tl.at("Сифилис. Каково"), 1.2)
    for sh in shots[1:]:
        g = {"flash": 0.9, "glitch": 0.9, "black": 0.8, "scan": 0.45, "cut": 0.0}[sh.trans]
        if sh.trans == "scan":
            mx.whoosh(sh.start, 0.8)
        if sh.trans == "glitch":
            mx.glitch(sh.start, 0.2)
        if g and not (cold <= sh.start < cold_end):
            mx.hit(sh.start, g)
    for ph in ("Но это только", "Через десять", "А потом бактерии", "Лечили ртутью"):
        mx.riser(tl.at(ph), 1.5)
    # контакт: сердце чаще
    t = tl.at("Одна ночь")
    while t < tl.at("В тебя проникает"):
        mx.heartbeat(t, 0.8)
        t += 60 / 96
    # аорта: тяжёлое сердце
    t = tl.at("Стенка аорты")
    while t < tl.at("Зрачки перестают"):
        mx.heartbeat(t, 1.0)
        t += 60 / 84
    # молнии боли в ногах
    st = tl.at("В ноги")
    for k in range(6):
        from gfx import hash01
        t0 = st + 0.15 + k * 0.55 + hash01(k, 3) * 0.2
        if t0 < tl.at("А потом бактерии"):
            mx.glitch(t0, 0.14, 1.4)
            mx.buzz(t0, 0.25, 1.2)
    # бред: шёпоты
    mx.whisper_pad(tl.at("Меняется характер"), tl.at("Это прогрессивный") - tl.at("Меняется характер"), 0.9)
    # годы: тиканье ускоряется
    t, step = tl.at("Через десять"), 0.5
    while t < tl.at("у каждого третьего"):
        mx.tick(t, 1.0, tock=int(t * 4) % 2 == 1)
        t += step
        step = max(0.12, step * 0.85)
    # холодная пауза: редкие удары сердца
    t = cold + 0.2
    while t < cold_end - 0.3:
        mx.heartbeat(t, 0.7)
        t += 1.1
    # интерфейс
    for ph, d in (("бактерия-штопор", 0), ("безболезненная.", 0), ("исчезает", 0), ("Ты думаешь", 0.1),
                  ("начало.", 0), ("сыпь.", 0), ("Жар", 0), ("волосы", 0), ("И снова", 0), ("Ты выглядишь", 0),
                  ("у каждого третьего", 0.3), ("истончается", 0), ("током.", 0), ("Когда-то им", 0),
                  ("Итальянцы звали", 0), ("Лечили ртутью", 0.2), ("укол", 0.1), ("А ты бы", 0.25)):
        mx.blip(tl.at(ph) + d, 1.0)
    mx.buzz(tl.at("начало."))
    mx.buzz(tl.at("истончается"))
    mx.typing(tl.at("бактерия-штопор"), 1.8)
    mx.typing(tl.at("Ты выглядишь"), 1.2)
    mx.typing(tl.at("Когда-то им"), 1.4)
    mx.typing(tl.at("Итальянцы звали"), 2.0)
