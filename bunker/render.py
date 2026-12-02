#!/usr/bin/env python3
"""
Серия «Ваня строит бункер» — вертикальный мультик 1080x1920, 30 fps.

  python bunker/render.py                       # полный рендер в output/bunker.mp4
  python bunker/render.py --stills 5,12.8,60    # отдельные кадры для проверки

Озвучка: voice/bunker/voice.mp3 (ElevenLabs), тайминги слов: bunker/words.json.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import cairo
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import audio  # noqa: E402
import gfx as g  # noqa: E402
import world as wd  # noqa: E402
from gfx import (OUT, ORANGE, RAD, WHITE, YEL, back_out, callout, caption, clamp, ease, ease_out, hexc, lerp,  # noqa: E402
                 person, pop_word)

W, H, FPS = 720, 1280, 30
SS = 1.5                                       # 720x1280 -> 1080x1920
VOICE = ROOT / "voice" / "bunker" / "voice.mp3"
WORDS = json.loads((HERE / "words.json").read_text(encoding="utf-8"))
TAIL = 1.6
TOTAL = WORDS[-1]["e"] + TAIL


def norm(w):
    return re.sub(r"[^\wё]", "", w.lower())


NORM = [norm(w["w"]) for w in WORDS]
IDX = [i for i, n in enumerate(NORM) if n]


def at(phrase, after=0.0):
    toks = [norm(x) for x in phrase.split()]
    for j in range(len(IDX)):
        i = IDX[j]
        if WORDS[i]["s"] < after - 0.02:
            continue
        if [NORM[IDX[j + k]] for k in range(len(toks)) if j + k < len(IDX)] == toks:
            return WORDS[i]["s"]
    raise KeyError(phrase)


# --------------------------------------------------------------------------- #
# Ключевые моменты стройки (глобальное время)
# --------------------------------------------------------------------------- #
T = dict(
    siren=at("завыла"), lie=at("лёг"), congr=at("поздравляю"), jump=at("запрыгнул"), blast1=at("ударная волна"),
    collapse=at("обрушивает"), kedy=at("из земли торчат"), trench=at("поэтому ты закапываешь"),
    rings=at("бетонные"), fill=at("засыпаешь"), mush=at("но взрыв"), fall=at("падает обратно"),
    glow=at("теперь светится"), zz=at("делаешь вход"), vent=at("выводишь"), blast2=at("следующая ударная"),
    flyfan=at("сдувает"), valve=at("противовзрывной"), slam=at("он захлопывается"), doorblow=at("выбивает дверь"),
    hermo=at("новая дверь"), debris=at("заваливает"), exit=at("копаешь второй"), coop=at("вылез первым"),
    dosi=at("вешаешь дозиметр"), cans=at("сорок банок"), nary=at("нары"), voda=at("воду"), radio=at("радио"),
    domino=at("домино"), final=at("поздравляю", 100), out=at("через две недели все"), night=at("а ваня остаётся"),
)


def vanya_glow(t):
    if t < T["glow"]:
        return 0.0
    return clamp((t - T["glow"]) / 0.8) * (0.55 + 0.12 * math.sin(t * 3.1))


# --------------------------------------------------------------------------- #
# Субтитры: короткие слова приклеиваются к следующему, числа — цифрами
# --------------------------------------------------------------------------- #
NUM = {"девять": "9", "десять": "10", "тысячу": "1000", "семь": "7", "сто": "100", "сорок": "40", "две": "2",
       "двое": "2"}
KEY = set("""ядерный бункер сирена батоном кеды бетонные кольца эй облако радиоактивные осадки снеговика сантиметров
половинного ослабления тысячу безопаснее вход ночник поворотами землю холодильник бане гороховый суп фильтром
вентилятором фильтровентиляция противовзрывной клапан секунды чихнуть санках наружу гермодверь обломками люку
аварийный курятник дозиметр частицы остановки десять сто недели сгущёнки открывалки домино настоящий ночником
кеды дыру""".split())


def build_captions():
    groups, cur = [], []
    real = [i for i in range(len(WORDS)) if NORM[i]]
    for n, i in enumerate(real):
        cur.append(i)
        w = WORDS[i]["w"]
        end_sent = bool(re.search(r"[.!?»]$", w))
        short = len(NORM[i]) <= 2 or NORM[i] in NUM
        if short and not end_sent and n + 1 < len(real):
            continue
        groups.append(cur)
        cur = []
    caps = []
    for gi, grp in enumerate(groups):
        parts = []
        for i in grp:
            nw = NORM[i]
            if nw == "сантиметров":
                parts.append("см")
                continue
            parts.append(NUM.get(nw, re.sub(r"[«»,.:;!?]", "", WORDS[i]["w"])))
        s = " ".join(parts)
        s = s[0].upper() + s[1:]
        st = WORDS[grp[0]]["s"]
        nxt = WORDS[groups[gi + 1][0]]["s"] if gi + 1 < len(groups) else WORDS[grp[-1]]["e"] + 0.6
        en = min(nxt, WORDS[grp[-1]]["e"] + 0.45)
        caps.append((st, en, s, any(NORM[i] in KEY for i in grp)))
    return caps


CAPS = build_captions()

# --------------------------------------------------------------------------- #
# Камера, тряска, вспышки
# --------------------------------------------------------------------------- #
SHAKES = [(T["blast1"] + 0.1, 16, 1.0), (T["collapse"], 12, 0.9), (T["mush"] + 0.1, 7, 1.4), (T["blast2"] + 0.1, 9, 0.6),
          (T["flyfan"] + 0.5, 9, 0.4), (T["slam"] + 0.4, 12, 0.35), (T["doorblow"] - 0.2, 13, 0.6),
          (at("дальний угол"), 9, 0.4), (at("волна только") + 0.2, 7, 0.5), (T["debris"], 9, 0.9),
          (at("трещит") + 0.1, 3, 1.4)]
FLASHES = [(T["blast1"] + 0.05, (1, 1, 1), 0.5), (T["mush"] + 0.05, hexc("FFB347"), 0.8),
           (T["blast2"] + 0.1, (1, 1, 1), 0.4), (T["slam"] + 0.25, (1, 1, 1), 0.25), (T["doorblow"] - 0.25, (1, 1, 1), 0.4)]


def shake(t):
    dx = dy = 0.0
    for t0, amp, dur in SHAKES:
        k = t - t0
        if 0 <= k < dur:
            a = amp * (1 - k / dur) ** 2
            dx += math.sin(k * 61) * a
            dy += math.cos(k * 47) * a
    return dx, dy


class F:
    """Контекст кадра: время, сцена, камера."""

    def __init__(self, t, t0, t1, cam0, cam1):
        self.t, self.t0, self.t1 = t, t0, t1
        self.lt = t - t0
        self.dur = t1 - t0
        self.k = clamp(self.lt / max(self.dur, 1e-3))
        kk = ease(self.k)
        self.cx, self.cy, self.z = (lerp(a, b, kk) for a, b in zip(cam0, cam1))
        sx, sy = shake(t)
        self.cx += sx / self.z
        self.cy += sy / self.z

    def s(self, phrase):
        """Сколько секунд прошло с начала фразы (может быть отрицательным)."""
        try:
            return self.t - at(phrase, self.t0 - 0.3)
        except KeyError:
            return 99.0

    def sx(self, x, y):
        return (x - self.cx) * self.z + W / 2, (y - self.cy) * self.z + H / 2

    def cam_on(self, ctx):
        ctx.save()
        ctx.translate(W / 2, H / 2)
        ctx.scale(self.z, self.z)
        ctx.translate(-self.cx, -self.cy)

    @staticmethod
    def cam_off(ctx):
        ctx.restore()


# --------------------------------------------------------------------------- #
# Мир в момент t
# --------------------------------------------------------------------------- #
def mood(t):
    if t < T["siren"]:
        return {"day": 1}
    if t < T["blast1"]:
        k = clamp((t - T["siren"]) / 0.6)
        return {"day": 1 - k, "siren": k}
    if t < T["trench"]:
        k = math.exp(-(t - T["blast1"]) / 1.2)
        return {"blast": k, "siren": (1 - k) * 0.5, "day": (1 - k) * 0.5}
    if t < T["mush"]:
        return {"day": 1}
    if t < T["mush"] + 4:
        k = clamp((t - T["mush"]) / 1.5)
        return {"day": 1 - k, "blast": k * 0.5, "fall": k * 0.5}
    if t < T["out"]:
        return {"fall": 0.6, "day": 0.4}
    if t < T["night"]:
        return {"day": 1}
    return {"night": 1}


def earth_rect(ctx, x0, y0, x1, y1, a=1.0):
    gr = cairo.LinearGradient(0, 0, 0, 900)
    gr.add_color_stop_rgba(0, *g.P["earth1"], a)
    gr.add_color_stop_rgba(0.45, *g.P["earth2"], a)
    gr.add_color_stop_rgba(1, *g.P["earth3"], a)
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.set_source(gr)
    ctx.fill()


def siren_pole(ctx, x, t, on):
    g.line(ctx, [(x, 0), (x, -210)], OUT, 8)
    g.line(ctx, [(x, 0), (x, -210)], hexc("8C8F94"), 4)
    for d in (-1, 1):
        g.poly(ctx, [(x, -200), (x + d * 34, -222), (x + d * 34, -186)], hexc("C8CDD2"), 2.4)
    if on > 0:
        for i in range(3):
            ph = (t * 1.7 + i / 3) % 1
            for d in (-1, 1):
                ctx.new_path()
                a0 = -0.6 if d > 0 else math.pi - 0.6
                ctx.arc(x + d * 34, -204, 20 + ph * 90, a0, a0 + 1.2)
                ctx.set_source_rgba(*hexc("FF4D4D"), on * (1 - ph))
                ctx.set_line_width(5)
                ctx.stroke()


def draw_world(ctx, f, sky_mood=None, behind=None, dark=0.0, fall_a=None, door_override=None, fan_on=True,
               valve_closed=0.0, hide_debris=False):
    t = f.t
    wd.sky(ctx, W, H, sky_mood or mood(t))
    if behind:
        behind(ctx)
    f.cam_on(ctx)
    m = sky_mood or mood(t)
    ctx.save()
    ctx.translate(f.cx * 0.55, 0)
    wd.hills(ctx, 0)
    ctx.restore()
    wd.clouds(ctx, t, f.cx, tint=(1, 1, 1) if "fall" not in m else hexc("D9D6B0"), a=0.85)
    wd.house(ctx, -640, 0, 1.0)
    wd.tree(ctx, -390, 0, 1.0, sway=math.sin(t * 1.3) * 0.02)
    wd.coop(ctx, chick_t=t, panic=0.0)
    siren_pole(ctx, -205, t, 1.0 if T["siren"] <= t < T["blast1"] else 0.0)
    wd.ground(ctx)

    gaps = []
    if t < T["trench"]:
        # эра ямы
        d = clamp(t / 1.9)
        if t < T["collapse"]:
            depth = 105 * d
            wd.hole(ctx, -150 + 10, 0, 150 - 10, depth)
            g.poly(ctx, [(-150, 0), (150, 0), (140, depth), (-140, depth)], None, 2.4)
            gaps.append((-150, 150))
        else:
            kc = ease((t - T["collapse"]) / 0.7)
            depth = 105 * (1 - kc)
            if depth > 2:
                wd.hole(ctx, -140, 0, 140, depth)
            gaps.append((-150, 150))
            # бугор насыпанной земли
            ctx.save()
            ctx.translate(0, 0)
            g.ellipse(ctx, 0, 2, 170, 34 * kc + 4, g.P["earth1"], 2.6)
            ctx.restore()
        # куча вынутой земли справа
        g.ellipse(ctx, 210, 2, 70 * (0.3 + 0.7 * d), 34 * d * (1 - 0.6 * clamp((t - T["collapse"]) / 0.7)) + 2,
                  g.P["earth2"], 2.4)
    else:
        kt = clamp((t - T["trench"]) / 1.2)
        kf = clamp((t - T["fill"]) / 1.4)
        trench_open = t < T["fill"] + 1.4
        if trench_open:
            wd.hole(ctx, -240, 0, 240, 360 * ease(kt))
        # прямой вход (до ломаного)
        kzz = clamp((t - T["zz"]) / 1.6)
        if t >= T["fill"]:
            sd = 350 * ease(clamp((t - T["fill"]) / 1.2))
            wd.hole(ctx, wd.SHAFT_A[0], 0, wd.SHAFT_A[1], sd, g.P["hole"])
            if t < T["zz"]:
                gaps.append(wd.SHAFT_A)
        # ломаный вход
        if kzz > 0:
            a1 = clamp(kzz * 3)
            a2 = clamp(kzz * 3 - 1)
            wd.hole(ctx, wd.ZZ_V1[0], 0, wd.ZZ_V1[1], 130 * ease(a1))
            if a2 > 0:
                wd.hole(ctx, wd.ZZ_V1[0], wd.ZZ_H[0], lerp(wd.ZZ_V1[0], wd.ZZ_V2[1], ease(a2)), wd.ZZ_H[1])
            earth_rect(ctx, wd.SHAFT_A[0] - 1, -2, wd.SHAFT_A[1] + 1, wd.ZZ_H[0], ease(clamp(kzz * 2)))
            gaps.append(wd.ZZ_V1)
            if kzz < 0.5:
                gaps.append(wd.SHAFT_A)
        # аварийный выход
        kex = clamp((t - T["exit"]) / 1.4)
        if kex > 0:
            top = 330 - 330 * ease(kex)
            wd.hole(ctx, wd.EXIT_X[0], top, wd.EXIT_X[1], 330)
            wd.hole(ctx, wd.TUBE[2] - 2, 200, wd.EXIT_X[0] + 2, 330)
        # обломки
        if not hide_debris and t >= T["debris"]:
            kd = clamp((t - T["debris"]) / 1.6)
            wd.debris(ctx, kd, wd.ZZ_V2[0], wd.ZZ_V2[1], wd.ZZ_H[0], 350, seed=4)
            wd.debris(ctx, kd, wd.ZZ_V1[0], wd.ZZ_V1[1], 0, 130, seed=9)
        # лестницы
        if t >= T["fill"] + 1.0:
            if t < T["zz"]:
                wd.ladder(ctx, sum(wd.SHAFT_A) / 2, -10, 345)
            else:
                wd.ladder(ctx, sum(wd.ZZ_V1) / 2, -10, 128)
                wd.ladder(ctx, sum(wd.ZZ_V2) / 2, wd.ZZ_H[0] + 4, 345)
        if kex >= 1:
            wd.ladder(ctx, sum(wd.EXIT_X) / 2, -10, 330)
        # труба
        n_in = 8 * clamp((t - T["rings"]) / 1.5)
        if n_in >= 8:
            wd.tube(ctx, lamp=1.0, dark=dark)
        elif n_in > 0:
            pass
        wd.rings(ctx, n_in)
        if n_in >= 8:
            wd.tube_ends(ctx, left_open=t >= T["fill"], right_open=kex > 0.9)
        # засыпка
        if trench_open and kf > 0:
            fill_top = 170 * (1 - ease(kf))
            earth_rect(ctx, -240, fill_top, 240, 170)
            earth_rect(ctx, -240, 170, wd.TUBE[0], 350)
            earth_rect(ctx, wd.TUBE[2], 170, 240, 350)
            earth_rect(ctx, -240, 350, 240, 362)
            if t >= T["fill"]:
                sd = 350 * ease(clamp((t - T["fill"]) / 1.2))
                wd.hole(ctx, wd.SHAFT_A[0], fill_top, wd.SHAFT_A[1], max(fill_top, sd))
        if trench_open and kf < 1:
            gaps.append((-240, 240))
        # оборудование
        if t >= T["vent"]:
            wd.vent(ctx, clamp((t - T["vent"]) / 1.4), valve=clamp((t - T["valve"]) / 0.6) if t >= T["valve"] else 0,
                    valve_closed=valve_closed, fan_ang=t * 9, fan_on=fan_on)
        if door_override is not None:
            door_override(ctx)
        elif T["zz"] + 1.0 <= t < T["doorblow"]:
            wd.door(ctx, "wood", 0.0)
        elif t >= T["hermo"]:
            wd.door(ctx, "steel", 0.0)
        if t >= T["dosi"]:
            wd.dosimeter(ctx, -130, 236, needle=0.15 + 0.05 * math.sin(t * 5))
        if t >= T["nary"]:
            items_on(ctx, t)
        if t >= T["cans"]:
            cans_pile(ctx, t)
        if kex > 0.6:
            wd.hatch(ctx, 0.0)
    wd.grass(ctx, gaps=gaps)
    # осадки над землёй
    if T["fall"] <= t < T["out"]:
        a = 0.85 if fall_a is None else fall_a
        if a > 0:
            wd.fallout(ctx, t, f.cx - 500, f.cx + 500, f.cy - 1000, 0, n=170, a=a * clamp((t - T["fall"]) / 0.8),
                       ground_y=-2)
    return gaps


def items_on(ctx, t):
    def pk(t0):
        return back_out(clamp((t - t0) / 0.3))

    for t0, fn in ((T["nary"], lambda: wd.bunk(ctx, -150)), (T["voda"], lambda: wd.water(ctx, -84)),
                   (T["radio"], lambda: wd.radio(ctx, -10, wd.FLOOR_Y)), (T["domino"], lambda: wd.table_domino(ctx, 60))):
        if t >= t0:
            k = pk(t0)
            ctx.save()
            ctx.translate(0, (1 - k) * -30)
            fn()
            ctx.restore()


def cans_pile(ctx, t):
    rnd = random.Random(40)
    for i in range(40):
        row = 0
        n = i
        per = 9
        while n >= per:
            n -= per
            per = max(1, per - 1)
            row += 1
        tx = 154 + n * 6.2 + row * 3.1
        ty = wd.FLOOR_Y - row * 15
        t0 = T["cans"] + i * 0.03
        k = clamp((t - t0) / 0.35)
        if k <= 0:
            continue
        y = lerp(wd.TUBE[1] + 10, ty, k * k)
        g.can(ctx, tx, y, 0.55, (1 - k) * rnd.uniform(-2, 2))


# --------------------------------------------------------------------------- #
# Персонажи-хелперы
# --------------------------------------------------------------------------- #
def vanya(ctx, f, x, y, s=1.0, face=1, **pose):
    pose.setdefault("glow", vanya_glow(f.t))
    return person(ctx, x, y, s, face, "vanya", pose)


def hero(ctx, x, y, s=1.0, face=1, **pose):
    return person(ctx, x, y, s, face, "hero", pose)


def blink(t, seed=0):
    return (t * 0.7 + seed * 0.37) % 3.0 < 0.12


def speed_lines(ctx, f, x0, x1, y0, y1, a=1.0, n=14, seed=1):
    rnd = random.Random(seed)
    for i in range(n):
        y = rnd.uniform(y0, y1)
        L = rnd.uniform(60, 160)
        x = x0 + ((rnd.uniform(0, 1) * (x1 - x0) + f.t * 900) % (x1 - x0))
        g.line(ctx, [(x - L, y), (x, y)], WHITE, 4, alpha=a * 0.8)


def thumb(ctx, x, y, s=1.0):
    g.box(ctx, x - 9 * s, y - 6 * s, 18 * s, 16 * s, g.SKIN, 5 * s, 2.4)
    g.box(ctx, x - 4 * s, y - 22 * s, 8 * s, 18 * s, g.SKIN, 4 * s, 2.4)


def qmark(ctx, x, y, k, size=46):
    pop_word(ctx, "?", x, y, k, size, YEL)


# --------------------------------------------------------------------------- #
# Сцены
# --------------------------------------------------------------------------- #
def sc_dig(ctx, f):
    draw_world(ctx, f)
    t = f.t
    if t < T["lie"]:
        sw = math.sin(t * 7.5)
        hero(ctx, -60, 0 + max(0, (t - 0.3)) * 0, 1.0, 1, la=0.9 + sw * 0.5, ra=0.7 + sw * 0.5, lean=0.25 + sw * 0.1,
             mouth="smile", eyes="closed" if blink(t) else "open")
        g.shovel(ctx, -18 + sw * 10, -34, 0.6 + sw * 0.5)
        # комья земли
        for i in range(5):
            ph = (t * 1.6 + i * 0.2) % 1
            x = lerp(-10, 200, ph)
            y = -10 - math.sin(ph * math.pi) * 120
            g.circle(ctx, x, y, 7 + i % 3 * 2, g.P["earth1"], 2)
    else:
        k = ease((t - T["lie"]) / 0.35)
        hero(ctx, lerp(-60, 50, k), lerp(0, 88, k), 1.0, 1, tilt=-1.45 * k, la=-0.3, ra=0.2,
             mouth="smile" if t < T["siren"] else "open", eyes="wide" if t >= T["siren"] else "open")
    f.cam_off(ctx)


def sc_congrats(ctx, f):
    draw_world(ctx, f)
    hero(ctx, 50, 88, 1.0, 1, tilt=-1.45, la=-2.6, ra=0.2, mouth="grin")
    f.cam_off(ctx)
    ax, ay = f.sx(0, 40)
    g.confetti(ctx, W / 2, H * 0.52, f.lt, n=90, spread=420)
    callout(ctx, "Ядерный бункер", ax, ay, ax + 40, ay - 230, f.s("ты построил") / 0.5, "white", 28)


def sc_jump(ctx, f):
    draw_world(ctx, f)
    t = f.t
    hero(ctx, 50, 88, 1.0, 1, tilt=-1.45, la=0.3, ra=0.2, mouth="o" if t > T["jump"] + 1.2 else "smile",
         eyes="x" if t > T["jump"] + 1.25 else "open")
    j0 = T["jump"] + 0.25
    if t < j0 + 0.5:
        k = clamp((t - T["jump"] + 0.05) / 0.75)
        x = lerp(-380, -190, k)
        vanya(ctx, f, x, 0, 1.0, 1, **walk_pose_(t, 14))
        hx, hy = x + 30, -50
    else:
        k = clamp((t - j0 - 0.5) / 0.55)
        x = lerp(-190, -10, k)
        y = lerp(0, 70, k) - math.sin(k * math.pi) * 150
        vanya(ctx, f, x, y, 1.0, 1, la=-2.6, ra=-2.4, ll=0.6, rl=-0.5, mouth="open", eyes="wide", tilt=k * 0.5)
        hx, hy = x + 20, y - 130
    g.baton(ctx, hx, hy, -0.6)
    f.cam_off(ctx)
    if t > j0 + 1.05:
        x, y = f.sx(10, -40)
        pop_word(ctx, "БУХ!", x, y, (t - j0 - 1.05) / 0.6, 74, YEL, rot=-0.12)


def walk_pose_(t, speed):
    a = math.sin(t * speed) * 0.6
    return dict(ll=a, rl=-a, la=-a, ra=a, mouth="grin")


def sc_collapse(ctx, f):
    t = f.t
    draw_world(ctx, f)
    kc = clamp((t - T["collapse"]) / 0.7)
    if kc < 0.5:
        hero(ctx, 50, 88, 1.0, 1, tilt=-1.45, mouth="open", eyes="wide")
        vanya(ctx, f, -10, 70, 1.0, 1, tilt=0.5, mouth="open", eyes="wide", la=-2.6, ra=-2.4)
        g.baton(ctx, 50, -60, -0.6)
    # летящая земля
    if T["blast1"] < t < T["collapse"] + 1.2:
        rnd = random.Random(3)
        for i in range(26):
            k = clamp((t - T["blast1"] - i * 0.03) / 1.4)
            if k <= 0 or k >= 1:
                continue
            x = lerp(-420, 300, k) + rnd.uniform(-40, 40)
            y = -40 - rnd.uniform(0, 240) + k * k * 200
            g.circle(ctx, x, y, rnd.uniform(5, 12), g.P["earth1"], 2)
    # кеды из бугра
    if kc >= 0.6:
        wig = math.sin(t * 16) * 0.25 * clamp((t - T["kedy"]) / 0.3)
        for i, dx in enumerate((-14, 18)):
            ctx.save()
            ctx.translate(dx, -26)
            ctx.rotate(math.pi + wig * (1 if i else -1) + (0.15 if i else -0.15))
            g.limb(ctx, 0, 0, 0, 36, 15, g.VANYA["pants"])
            ctx.translate(0, 40)
            g.rrect(ctx, -9, -6, 24, 11, 5)
            g.fill_stroke(ctx, WHITE)
            g.rrect(ctx, 8, -6, 8, 11, 4)
            g.fill_stroke(ctx, g.VANYA["toe"], 2)
            ctx.restore()
        g.baton(ctx, 92, -20, 0.9)
    if t < T["collapse"] + 0.6:
        speed_lines(ctx, f, f.cx - 400, f.cx + 400, -420, -20, a=clamp((t - T["blast1"]) / 0.2), n=22, seed=3)
    f.cam_off(ctx)


def sc_rings(ctx, f):
    t = f.t
    draw_world(ctx, f)
    sw = math.sin(t * 7)
    hero(ctx, -380, 0, 1.0, 1, la=0.9 + sw * 0.4, ra=0.6, lean=0.2, mouth="smile")
    g.shovel(ctx, -335 + sw * 8, -36, 0.7 + sw * 0.4)
    if t > T["fill"]:
        for i in range(14):
            ph = (t * 1.4 + i * 0.07) % 1
            x = lerp(-330, lerp(-220, 220, (i * 0.37) % 1), ph)
            y = -40 - math.sin(ph * math.pi) * 150 + ph * 60
            if t < T["fill"] + 1.4:
                g.circle(ctx, x, y, 8, g.P["earth1"], 2)
    f.cam_off(ctx)
    ax, ay = f.sx(-27, 260)
    callout(ctx, "Бетонные кольца", ax, ay, ax + 60, ay + 200, f.s("бетонные кольца") / 0.5, "white", 26)


def sc_echo(ctx, f):
    t = f.t
    draw_world(ctx, f)
    s1 = f.s("эй")
    s2 = f.s("сам эй")
    vanya(ctx, f, -330, 0, 1.0, 1, lean=0.45, la=-1.2, ra=-1.6, mouth="open" if s1 > 0 and s2 < 0 else ("sad" if s2 > 0 else "smile"),
          eyes="wide" if s2 > 0 else "open")
    hero(ctx, -150, wd.FLOOR_Y, 0.95, -1, mouth="smile", la=0.3, ra=-0.3)
    f.cam_off(ctx)
    x, y = f.sx(-265, -70)
    if 0 < s1 < 2.2:
        pop_word(ctx, "ЭЙ!", x + 150, y - 150, s1 / 0.5, 84, WHITE, rot=-0.1)
        for i in range(3):
            kk = (s1 - 0.4 - i * 0.35)
            if kk > 0:
                xx, yy = f.sx(-265, 60 + i * 80)
                pop_word(ctx, "эй", xx, yy, kk / 0.5, 40 - i * 7, WHITE, alpha=clamp(1 - kk / 1.6) * 0.8)
    if s2 > 0:
        xx, yy = f.sx(-200, 250)
        pop_word(ctx, "САМ ЭЙ!", xx + 40, yy, s2 / 0.5, 62, YEL, rot=0.08)


def mushroom(ctx, k, x=520, base=860):
    if k <= 0:
        return
    e = ease_out(k)
    h = 470 * e
    g.glow(ctx, x, base - h, 330 * e, hexc("FFD27A"), 0.55)
    col, dk, lt = hexc("E7A45C"), hexc("C77B3A"), hexc("F7CD8E")
    # ножка — расширяется к земле
    g.poly(ctx, [(x - 70 * e, base), (x + 70 * e, base), (x + 26 * e, base - h + 30), (x - 26 * e, base - h + 30)], dk, 3)
    for i in range(5):
        yy = base - h * (0.2 + i * 0.16)
        g.circle(ctx, x + math.sin(i * 2.1) * 8, yy, (24 + i * 2) * e, (*col, 0.9), 0)
    # «юбка» у основания
    for dx in (-1, -0.5, 0, 0.5, 1):
        g.circle(ctx, x + dx * 150 * e, base - 10, (46 - abs(dx) * 14) * e, dk, 3)
    # шляпка — много клубов
    rnd = random.Random(7)
    for i in range(16):
        a = i / 16 * 2 * math.pi
        rx, ry = 150 * e, 80 * e
        cx, cy = x + math.cos(a) * rx * 0.8, base - h + math.sin(a) * ry * 0.7
        g.circle(ctx, cx, cy, rnd.uniform(48, 66) * e, col if math.sin(a) < 0.2 else dk, 3)
    for i in range(6):
        g.circle(ctx, x + (i - 2.5) * 40 * e, base - h - 30 * e + abs(i - 2.5) * 10 * e, 34 * e, lt, 0)


def mix_c(c, k):
    return g.mix(c, hexc("F2C27E"), 0.3 * k)


def sc_mush(ctx, f):
    t = f.t
    km = clamp((t - T["mush"]) / 3.0)

    def behind(c):
        mushroom(c, km, 540, 880)

    draw_world(ctx, f, behind=behind)
    vanya(ctx, f, -140, 0, 1.0, 1, la=-2.4, ra=-2.2, mouth="o", eyes="wide", look=1)
    hero(ctx, 20, 0, 1.0, 1, la=0.3, ra=-0.2, mouth="o", eyes="wide")
    f.cam_off(ctx)


def sc_fallout(ctx, f):
    draw_world(ctx, f)
    vanya(ctx, f, -150, 0, 1.0, 1, la=-1.4, ra=-1.2, mouth="grin", look=1, pupil=-1)
    f.cam_off(ctx)
    ax, ay = f.sx(-60, -260)
    callout(ctx, "Радиоактивные осадки", ax, ay, W / 2, ay - 170, f.s("радиоактивные осадки") / 0.5, "orange", 26)


def sc_snowman(ctx, f):
    draw_world(ctx, f)
    s = f.s("слепил")
    k = clamp(s / 0.6)
    g.snowman(ctx, 80, 0, 0.3 + 0.7 * ease_out(k), 1.0)
    vanya(ctx, f, -20, 0, 1.0, 1, la=-0.6 + math.sin(f.t * 6) * 0.2, ra=-0.4, mouth="grin", cheeks=1)
    f.cam_off(ctx)


def rays_down(ctx, f, xs, y_from, y_to, a=1.0):
    for i, x in enumerate(xs):
        wd.ray(ctx, x, y_from, y_to, f.t, a, 5, seed=i)


def sc_layers(ctx, f, phase):
    t = f.t
    draw_world(ctx, f)
    # лучи сверху, ослабевающие слоями
    n_layers = 1 if phase < 2 else min(10, int(1 + max(0, f.s("десять таких")) / 0.12))
    for i, x in enumerate(range(-200, 220, 40)):
        lam = 1.0
        yend = 168
        wd.ray(ctx, x, -260, 8, t, 0.95, 5, seed=i)
        for L in range(10 if phase == 2 else 1):
            y0 = 8 + 16 * L
            a = 0.95 * (0.5 ** (L + 1))
            if L < n_layers:
                wd.ray(ctx, x, y0, y0 + 16, t, max(a * 2, 0.06), 5, seed=i)
    hl = 0 if phase in (0, 1) else -1
    wd.earth_layers(ctx, n_layers if phase == 2 else 1, k_last=1.0, hl=hl)
    hero(ctx, 40, wd.FLOOR_Y, 1.0, 1, la=0.2, ra=-0.3, mouth="smile")
    f.cam_off(ctx)
    ax, ay = f.sx(200, 16)
    if phase == 0:
        callout(ctx, "9 см", ax - 300, ay, ax - 330, ay - 200, f.s("девять") / 0.5, "orange", 34)
        meter(ctx, f, 1.0 if f.s("вдвое") < 0 else lerp(1.0, 0.5, ease(f.s("вдвое") / 0.4)))
    elif phase == 1:
        callout(ctx, "Слой половинного ослабления", ax - 160, ay, W / 2, ay - 200, f.lt / 0.5, "white", 24)
        meter(ctx, f, 0.5)
    else:
        nl = n_layers
        v = 0.5 ** nl
        meter(ctx, f, v)
        s = f.s("в тысячу")
        if s > 0:
            pop_word(ctx, "×1000", W / 2, H * 0.30, s / 0.5, 110, YEL, rot=-0.06)


def meter(ctx, f, v):
    x, y, w, h = 610, 300, 56, 300
    g.box(ctx, x, y, w, h, (1, 1, 1, 0.9), 12, 3)
    hh = (h - 12) * v
    g.box(ctx, x + 6, y + h - 6 - hh, w - 12, max(hh, 2), RAD, 8, 2)
    g.radiation_sign(ctx, x + w / 2, y - 34, 22)
    pct = v * 100
    s = f"{pct:.0f}%" if pct >= 1 else f"{pct:.1f}%"
    g.text(ctx, s, x + w / 2, y + h + 30, 26, WHITE, outline=6, face=g.FONT_B)


def sc_door_open(ctx, f):
    draw_world(ctx, f)
    hero(ctx, -100, wd.FLOOR_Y, 1.0, -1, mouth="smile", la=0.4, ra=-0.3)
    f.cam_off(ctx)
    ax, ay = f.sx(-265, -6)
    callout(ctx, "Вход", ax, ay, ax + 150, ay - 160, f.lt / 0.5, "white", 28)
    s = f.s("забыл")
    if s > 0:
        pop_word(ctx, "!", ax - 40, ay - 130, s / 0.5, 110, hexc("FF4D4D"))


def sc_rays_shaft(ctx, f):
    t = f.t
    draw_world(ctx, f)
    k = ease(clamp(f.s("радиация летит") / 0.9))
    for i, x in enumerate((-288, -272, -256, -242)):
        wd.ray(ctx, x, -300, lerp(-300, 330, k), t, 0.95, 5, seed=i)
    hero(ctx, -100, wd.FLOOR_Y, 1.0, -1, mouth="o", eyes="wide")
    f.cam_off(ctx)


def sc_glow(ctx, f):
    t = f.t
    dk = ease(clamp(f.s("как ночник") / 0.4)) * 0.75
    draw_world(ctx, f, dark=dk)
    for i, x in enumerate((-288, -272, -256, -242)):
        wd.ray(ctx, x, -300, 250, t, 0.95, 5, seed=i)
    vanya(ctx, f, -265, 345, 1.0, 1, la=-0.5, ra=-0.3, mouth="o" if f.s("светится") < 0 else "grin", eyes="wide",
          look=1)
    f.cam_off(ctx)
    if dk > 0:
        ctx.set_source_rgba(0.03, 0.03, 0.08, dk * 0.7)
        ctx.paint()
        x, y = f.sx(-265, 270)
        g.glow(ctx, x, y, 330, RAD, 0.8 * dk)
        ctx.save()
        f.cam_on(ctx)
        vanya(ctx, f, -265, 345, 1.0, 1, la=-0.5, ra=-0.3, mouth="grin", eyes="open", glow=1.0)
        f.cam_off(ctx)
        ctx.restore()


def sc_zigzag(ctx, f):
    draw_world(ctx, f)
    hero(ctx, -120, wd.FLOOR_Y, 1.0, -1, mouth="smile", la=1.0 + math.sin(f.t * 7) * 0.4, ra=0.5)
    f.cam_off(ctx)
    s = f.s("поворотами")
    for i, (x, y) in enumerate(((-460, 105), (-270, 105))):
        ax, ay = f.sx(x, y)
        callout(ctx, "Поворот", ax, ay, ax + (-10 if i == 0 else 60), ay - 200 - i * 70, (s - i * 0.25) / 0.5, "white", 24)


def sc_blocked(ctx, f):
    t = f.t
    draw_world(ctx, f)
    k = ease(clamp(f.lt / 0.6))
    for i, x in enumerate((-480, -466, -452, -438)):
        wd.ray(ctx, x, -300, lerp(-300, 128, k), t, 0.95, 5, seed=i)
    hero(ctx, -120, wd.FLOOR_Y, 1.0, -1, mouth="grin", la=-2.6, ra=0.3)
    f.cam_off(ctx)
    if k >= 1:
        for i, x in enumerate((-470, -446)):
            xx, yy = f.sx(x, 122)
            g.cross(ctx, xx, yy - 10, (f.lt - 0.6 - i * 0.1) / 0.4, 16)


def sc_fridge(ctx, f):
    t = f.t
    draw_world(ctx, f)
    jig = math.sin(t * 22) * 3
    g.fridge(ctx, -330 + jig, 128, 0.9 + math.sin(t * 9) * 0.04)
    vanya(ctx, f, -410, 128, 0.82, 1, lean=0.5, la=-1.6, ra=-1.5, mouth="open", eyes="closed", sweat=t, cheeks=1,
          ll=0.5, rl=-0.4)
    f.cam_off(ctx)
    pop_word(ctx, "ЫЫЫ!", W * 0.32, H * 0.27, f.s("пытается") / 0.5, 80, WHITE, rot=-0.1)
    # часы
    s = f.s("полчаса")
    if s > 0:
        k = back_out(s / 0.4)
        cx, cy = 560, 230
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(k, k)
        g.circle(ctx, 0, 0, 52, WHITE, 3.4)
        a = -math.pi / 2 + s * 4
        g.line(ctx, [(0, 0), (math.cos(a) * 38, math.sin(a) * 38)], OUT, 4)
        g.line(ctx, [(0, 0), (math.cos(a / 12) * 24, math.sin(a / 12) * 24)], OUT, 5)
        g.text(ctx, "30 мин", 0, 84, 26, WHITE, outline=6, face=g.FONT_B)
        ctx.restore()


CROWD_X = [-180, -140, -100, -62, -24, 14, 52, 90, 128, 168]


def sc_crowd(ctx, f, fart=False):
    t = f.t
    draw_world(ctx, f)
    sf = f.s("съел") if fart else -1
    for i, x in enumerate(CROWD_X):
        if i == 5:
            continue
        bob = math.sin(t * 5 + i) * 2
        pose = dict(sweat=t + i * 0.3, mouth="open" if i % 3 == 0 else "flat", la=0.2, ra=-0.2,
                    eyes="closed" if blink(t, i) else "open")
        if fart and sf > 0.9:
            pose.update(la=-2.2, ra=-2.0, mouth="o", eyes="x" if i % 2 else "closed")
        person(ctx, x, wd.FLOOR_Y + bob * 0, 0.9, 1 if i % 2 else -1, "npc", pose, npc=i)
    vanya(ctx, f, 14, wd.FLOOR_Y, 0.9, 1, sweat=t, mouth="grin" if fart else "open", cheeks=1 if fart else 0)
    if fart and sf > 1.0:
        k = clamp((sf - 1.0) / 0.9)
        for j in range(6):
            a = j * 1.05 + t * 0.6
            g.circle(ctx, 0 + math.cos(a) * 60 * k, 290 + math.sin(a) * 30 * k, 40 * k + 8,
                     (*hexc("9ACD32"), 0.45 * (1 - 0.3 * k)), 0)
    # пар
    for j in range(8):
        ph = (t * 0.5 + j * 0.13) % 1
        x = -180 + j * 50 + math.sin(t + j) * 10
        g.circle(ctx, x, 300 - ph * 120, 14 + ph * 18, (1, 1, 1, 0.25 * (1 - ph)), 0)
    f.cam_off(ctx)
    if not fart:
        thermo(ctx, f, clamp(f.s("надышат") / 1.0) if f.s("надышат") > -5 else 0)
    else:
        pop_word(ctx, "ПФФ!", W * 0.62, H * 0.34, (sf - 1.0) / 0.5, 74, hexc("B5E550"), rot=0.1)


def thermo(ctx, f, k):
    x, y = 600, 240
    a = clamp(f.lt / 0.4)
    g.box(ctx, x - 16, y, 32, 200, (1, 1, 1, a), 16, 3, alpha=a)
    g.circle(ctx, x, y + 214, 26, hexc("E2463F"), 3, alpha=a)
    hh = 40 + 140 * ease(k)
    g.box(ctx, x - 8, y + 196 - hh, 16, hh + 10, hexc("E2463F"), 8, 0, alpha=a)
    g.text(ctx, f"{20 + int(18 * ease(k))}°", x, y - 30, 30, WHITE, outline=6, face=g.FONT_B, alpha=a)


def sc_vent_build(ctx, f):
    draw_world(ctx, f)
    sw = math.sin(f.t * 8)
    hero(ctx, 40, wd.FLOOR_Y, 0.95, 1, la=-2.2 + sw * 0.3, ra=-2.0, mouth="smile")
    f.cam_off(ctx)
    ax, ay = f.sx(140, 205)
    callout(ctx, "Фильтр от пыли", ax, ay, ax - 140, ay - 360, f.s("фильтром") / 0.5, "white", 24)
    bx, by = f.sx(124, 250)
    callout(ctx, "Ручной вентилятор", bx, by, bx - 120, by + 240, f.s("ручным") / 0.5, "white", 24)


def sc_fvu(ctx, f):
    t = f.t
    draw_world(ctx, f)
    # воздух
    for i in range(8):
        ph = (t * 0.7 + i / 8) % 1
        y = lerp(-140, 300, ph)
        x = 124 if y < 250 else 124 + (y - 250) * 2
        g.text(ctx, "›", x, y, 34, hexc("8FD3FF"), outline=4, alpha=0.9)
    hero(ctx, -40, wd.FLOOR_Y, 0.95, 1, mouth="grin", la=-2.6)
    f.cam_off(ctx)
    ax, ay = f.sx(124, -40)
    callout(ctx, "Фильтровентиляция", ax, ay, ax - 150, ay - 160, f.lt / 0.5, "orange", 26)


def sc_crank(ctx, f):
    t = f.t
    draw_world(ctx, f)
    a = t * 14
    vanya(ctx, f, 70, wd.FLOOR_Y, 1.0, 1, la=-1.8 + math.sin(a) * 0.5, ra=-1.6 + math.cos(a) * 0.5, sweat=t * 1.5,
          mouth="open", cheeks=1)
    f.cam_off(ctx)


def sc_fly(ctx, f):
    t = f.t
    sfan = f.s("сдувает")
    draw_world(ctx, f, fan_on=sfan < 0)
    # волна вниз по трубе
    k = clamp(f.s("залетает") / 1.2)
    if 0 < k:
        yy = lerp(-150, 230, ease(k))
        g.poly(ctx, [(100, yy - 40), (148, yy - 40), (148, yy), (162, yy), (124, yy + 34), (86, yy), (100, yy)],
               hexc("FF5A3C"), 3)
    if sfan < 0:
        a = t * 14
        vanya(ctx, f, 70, wd.FLOOR_Y, 1.0, 1, la=-1.8 + math.sin(a) * 0.5, ra=-1.6 + math.cos(a) * 0.5, sweat=t)
    else:
        kk = ease_out(clamp(sfan / 0.6))
        x = lerp(70, 186, kk)
        vanya(ctx, f, x, wd.FLOOR_Y - math.sin(kk * math.pi) * 60, 1.0, -1, tilt=0.6 * kk, la=-2.5, ra=-2.3,
              mouth="open", eyes="x" if kk >= 1 else "wide")
        wd.fan(ctx, lerp(124, 196, kk), lerp(248, 300, kk), t * 30)
        if kk < 1:
            speed_lines(ctx, f, -100, 200, 200, 330, a=1 - kk, n=10, seed=5)
    f.cam_off(ctx)
    if sfan > 0.6:
        x, y = f.sx(180, 200)
        pop_word(ctx, "БАХ!", x - 30, y - 60, (sfan - 0.6) / 0.5, 80, YEL, rot=0.1)


def sc_valve(ctx, f):
    draw_world(ctx, f)
    f.cam_off(ctx)
    ax, ay = f.sx(124, -140)
    callout(ctx, "Противовзрывной клапан", ax, ay, W / 2, ay - 250, f.s("противовзрывной") / 0.5, "orange", 26)


def sc_slam(ctx, f):
    t = f.t
    s = f.lt
    closed = ease(clamp((s - 0.45) / 0.08))
    draw_world(ctx, f, valve_closed=closed)
    # ударная волна дугами слева
    for i in range(3):
        k = (s - i * 0.12) / 0.6
        if 0 < k < 1.4:
            ctx.new_path()
            ctx.arc(-260, -160, 60 + k * 330, -0.9, 0.9)
            ctx.set_source_rgba(*hexc("FF7A3D"), clamp(1.4 - k))
            ctx.set_line_width(8)
            ctx.stroke()
    f.cam_off(ctx)
    if closed > 0:
        x, y = f.sx(124, -200)
        pop_word(ctx, "КЛАЦ!", x + 70, y - 50, (s - 0.5) / 0.5, 84, WHITE, rot=-0.08)
    st = f.s("тысячные")
    if st > 0:
        k = back_out(st / 0.4)
        ctx.save()
        ctx.translate(W / 2, H * 0.22)
        ctx.scale(k, k)
        g.box(ctx, -150, -46, 300, 92, hexc("1D1B26"), 18, 4)
        g.text(ctx, "0,001 с", 0, 2, 54, hexc("7CFF6B"), face="JetBrains Mono ExtraBold")
        ctx.restore()


def sc_sneeze(ctx, f):
    draw_world(ctx, f)
    vanya(ctx, f, 70, wd.FLOOR_Y, 1.0, 1, la=-0.4, ra=-0.6, mouth="open", eyes="closed", tilt=-0.15, cheeks=1)
    f.cam_off(ctx)
    x, y = f.sx(110, 180)
    s = f.lt
    word = "А-" * min(3, 1 + int(s / 0.35)) + ".."
    pop_word(ctx, word, x, y - 60, s / 0.4, 60, WHITE)


def sc_doorblow(ctx, f):
    t = f.t
    sd = f.s("выбивает")
    sv = f.s("ваня уезжает")
    kx = ease(clamp(sv / 2.0))
    if sd < 0:
        door_fn = lambda c: wd.door(c, "wood", 0)
    else:
        def door_fn(c):
            c.save()
            x = lerp(-200, 170, kx)
            g.box(c, x - 52, wd.FLOOR_Y - 14, 104, 14, hexc("B07A45"), 3, 2.6)
            c.restore()
    draw_world(ctx, f, door_override=door_fn)
    if sd < 0:
        vanya(ctx, f, -170, wd.FLOOR_Y, 1.0, -1, mouth="smile", la=0.3)
    else:
        x = lerp(-200, 170, kx)
        vanya(ctx, f, x - 10, wd.FLOOR_Y - 14, 1.0, 1, crouch=0.8, la=-2.6, ra=-2.4, mouth="open", eyes="wide",
              tilt=-0.15)
        if kx < 1:
            speed_lines(ctx, f, -220, 200, 200, 330, a=1 - kx, n=12, seed=9)
    f.cam_off(ctx)
    if sd > 0:
        x, y = f.sx(-120, 200)
        pop_word(ctx, "ВЖУХ!", x, y - 80, sd / 0.5, 80, WHITE, rot=-0.1)


def sc_hermo(ctx, f, name=False):
    t = f.t
    so = f.s("открывается наружу") if not name else 99
    if not name and 0 < so < 1.2:
        ang = -0.9 * math.sin(clamp(so / 1.2) * math.pi)
    else:
        ang = 0.0
    draw_world(ctx, f, door_override=lambda c: wd.door(c, "steel", ang))
    hero(ctx, -150, wd.FLOOR_Y, 1.0, -1, mouth="smile", la=0.3)
    # стрелки волны
    sw = f.s("волна только") if not name else -1
    if sw > 0:
        for i in range(3):
            x = lerp(-300, -240, clamp((sw - i * 0.1) / 0.5))
            y = 250 + i * 34
            g.poly(ctx, [(x - 40, y - 7), (x - 12, y - 7), (x - 12, y - 16), (x + 4, y), (x - 12, y + 16), (x - 12, y + 7),
                         (x - 40, y + 7)], hexc("FF5A3C"), 2.4)
    f.cam_off(ctx)
    ax, ay = f.sx(-220, 260)
    if not name:
        callout(ctx, "Открывается наружу", ax, ay, ax + 120, ay - 330, f.s("открывается") / 0.5, "white", 24)
    else:
        callout(ctx, "Гермодверь", ax, ay, ax + 140, ay - 300, f.lt / 0.4, "orange", 32)


def sc_debris(ctx, f):
    t = f.t
    draw_world(ctx, f)
    s = f.s("выйти уже")
    push = math.sin(t * 20) * 3 if s > -0.4 else 0
    hero(ctx, -190 + push, wd.FLOOR_Y, 1.0, -1, lean=0.4, la=-1.5, ra=-1.4, mouth="open" if s > 0 else "o", sweat=t)
    f.cam_off(ctx)
    if s > 0:
        x, y = f.sx(-230, 260)
        g.cross(ctx, x, y - 120, s / 0.4, 40)


def sc_exit(ctx, f):
    draw_world(ctx, f)
    sw = math.sin(f.t * 8)
    kex = clamp((f.t - T["exit"]) / 1.4)
    hero(ctx, 258, 330 - 300 * ease(kex), 0.9, 1, la=-2.6 + sw * 0.3, ra=-2.3 - sw * 0.3, mouth="smile")
    f.cam_off(ctx)
    ax, ay = f.sx(258, -10)
    callout(ctx, "Аварийный выход", ax, ay, ax - 140, ay - 220, f.s("аварийный") / 0.5, "orange", 26)


def sc_coop(ctx, f):
    t = f.t
    s = f.lt
    draw_world(ctx, f)
    up = ease_out(clamp((s - 0.3) / 0.5))
    # курятник с паникой — перерисовываем поверх
    wd.coop(ctx, chick_t=t, panic=clamp((s - 0.4) / 0.3))
    wd.hatch(ctx, clamp((s - 0.1) / 0.3))
    vanya(ctx, f, 258, lerp(130, 0, up), 1.0, 1, mouth="open" if s < 2 else "sad", eyes="wide", la=-2.4, ra=-2.2)
    # курица на голове
    if s > 2.0:
        hk = ease(clamp((s - 2.0) / 0.4))
        g.chicken(ctx, lerp(330, 262, hk), lerp(-160, -150, hk) - math.sin(hk * math.pi) * 60, 0.75, -1)
    # перья
    rnd = random.Random(2)
    for i in range(18):
        k = s - 0.4 - i * 0.04
        if k <= 0:
            continue
        x = 258 + rnd.uniform(-160, 160) + math.sin(t * 3 + i) * 15
        y = -120 + rnd.uniform(-60, 40) + k * 30
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(t * 2 + i)
        g.ellipse(ctx, 0, 0, 10, 4, (1, 1, 1, clamp(2.5 - k)), 1.4)
        ctx.restore()
    f.cam_off(ctx)
    pop_word(ctx, "КО-КО-КО!", W / 2, H * 0.24, (s - 0.5) / 0.5, 70, WHITE, rot=0.06)


def sc_invisible(ctx, f):
    t = f.t
    sq = f.s("когда выходить")
    draw_world(ctx, f, fall_a=0.12)
    hero(ctx, 258, 70, 0.9, 1, la=-2.6, ra=-2.4, mouth="o", eyes="open", look=1)
    f.cam_off(ctx)
    for i, (dx, dy) in enumerate(((-120, -330), (90, -380), (10, -460))):
        x, y = f.sx(258 + dx * 0.6, dy * 0.5)
        qmark(ctx, x, y, (sq - i * 0.15) / 0.4, 70 - i * 8)


def sc_dosi(ctx, f, phase):
    t = f.t
    draw_world(ctx, f)
    if phase == 0:
        hero(ctx, -60, wd.FLOOR_Y, 1.0, -1, la=-1.6, ra=-0.3, mouth="smile")
    elif phase == 1:
        hero(ctx, -40, wd.FLOOR_Y, 1.0, -1, la=0.2, ra=-0.2, mouth="o", eyes="wide")
        for i in range(4):
            k = (f.lt - 0.2 - i * 0.5) / 0.5
            if 0 < k < 1:
                x = lerp(-260, -130, k)
                y = lerp(180, 236, k)
                g.circle(ctx, x, y, 5, RAD, 1.6)
    else:
        sv = f.s("возле вани")
        kx = ease(clamp(sv / 0.8))
        vanya(ctx, f, lerp(60, -70, kx), wd.FLOOR_Y, 1.0, -1, **walk_pose_(t, 12 * (1 - kx) + 0.01), cheeks=1)
        hero(ctx, -180, wd.FLOOR_Y, 1.0, 1, la=-2.4, ra=-2.2, mouth="open", eyes="wide")
    f.cam_off(ctx)
    ax, ay = f.sx(-130, 236)
    if phase == 0:
        callout(ctx, "Дозиметр", ax, ay, ax + 100, ay - 250, f.s("дозиметр") / 0.5, "orange", 30)
    elif phase == 1:
        for i in range(4):
            s = f.lt - 0.7 - i * 0.5
            if 0 < s < 0.45:
                pop_word(ctx, "щёлк", ax + (i % 2 * 2 - 1) * 90, ay - 110 - i * 12, s / 0.25, 44, WHITE, rot=(i % 2 - 0.5) * 0.3)
    else:
        s = f.s("трещит")
        if s > 0:
            pop_word(ctx, "ТРРРРР!", ax + 40 + math.sin(t * 50) * 4, ay - 150, s / 0.4, 76, YEL, rot=-0.06)


def card(ctx, k, w=600, h=640, y=520):
    sc = back_out(k / 0.35)
    ctx.save()
    ctx.translate(W / 2, y)
    ctx.scale(sc, sc)
    g.box(ctx, -w / 2 + 6, -h / 2 + 10, w, h, (0, 0, 0, 0.3), 34, 0)
    g.box(ctx, -w / 2, -h / 2, w, h, hexc("FFF8EA"), 34, 4)
    return ctx


def sc_decay(ctx, f):
    t = f.t
    draw_world(ctx, f)
    hero(ctx, -40, wd.FLOOR_Y, 1.0, 1, mouth="smile")
    vanya(ctx, f, 60, wd.FLOOR_Y, 1.0, -1, mouth="grin")
    f.cam_off(ctx)
    ctx.set_source_rgba(0.05, 0.04, 0.1, 0.45 * clamp(f.lt / 0.3))
    ctx.paint()
    card(ctx, f.lt)
    g.text(ctx, "Правило 7–10", 0, -262, 40, OUT, face=g.FONT_B)
    # график
    x0, y0, x1, y1 = -240, -200, 250, 200
    g.line(ctx, [(x0, y0), (x0, y1), (x1, y1)], OUT, 4)
    kk = clamp((f.lt - 0.3) / 1.6)
    pts = []
    for i in range(0, 101):
        u = i / 100
        if u > kk:
            break
        v = (1 + u * 30) ** -1.2
        pts.append((x0 + u * (x1 - x0), y1 - v * (y1 - y0) * 0.95))
    if len(pts) > 1:
        g.line(ctx, pts, hexc("E2463F"), 7)
    g.radiation_sign(ctx, x0 + 40, y0 + 10, 20)

    def mark(u, lab, val, s):
        if s <= 0:
            return
        v = (1 + u * 30) ** -1.2
        x, y = x0 + u * (x1 - x0), y1 - v * (y1 - y0) * 0.95
        a = clamp(s / 0.3)
        g.line(ctx, [(x, y), (x, y1)], OUT, 2, alpha=a, dash=[8, 8])
        g.circle(ctx, x, y, 10 * back_out(s / 0.3), YEL, 3)
        g.text(ctx, lab, x, y1 + 36, 28, OUT, face=g.FONT_B, alpha=a)
        ctx.save()
        ctx.translate(x + 10, y - 56)
        sc = back_out(s / 0.35)
        ctx.scale(sc, sc)
        g.box(ctx, -60, -26, 120, 52, ORANGE, 26, 3)
        g.text(ctx, val, 0, 1, 30, WHITE, face=g.FONT_B)
        ctx.restore()

    mark(0.25, "7 часов", "÷10", f.s("семь часов"))
    mark(0.78, "2 суток", "÷100", f.s("двое суток"))
    ctx.restore()


def sc_weeks(ctx, f):
    draw_world(ctx, f)
    hero(ctx, -40, wd.FLOOR_Y, 1.0, 1, mouth="o")
    f.cam_off(ctx)
    ctx.set_source_rgba(0.05, 0.04, 0.1, 0.45)
    ctx.paint()
    card(ctx, f.lt, 560, 520)
    g.box(ctx, -280, -260, 560, 90, hexc("E2463F"), 34, 4)
    g.box(ctx, -280, -200, 560, 30, hexc("E2463F"), 0, 0)
    g.text(ctx, "14 дней", 0, -214, 46, WHITE, face=g.FONT_B)
    for i in range(14):
        r, c = divmod(i, 7)
        x = -240 + c * 70
        y = -130 + r * 110
        g.box(ctx, x - 4, y, 62, 80, WHITE, 10, 3)
        g.text(ctx, str(i + 1), x + 27, y + 40, 30, OUT, face=g.FONT_B)
        k = clamp((f.lt - 0.2 - i * 0.09) / 0.2)
        if k > 0:
            g.line(ctx, [(x + 8, y + 14), (x + 8 + 40 * k, y + 14 + 52 * k)], hexc("E2463F"), 6)
    ctx.restore()


def sc_cans(ctx, f, phase):
    t = f.t
    draw_world(ctx, f)
    if phase == 0:
        vanya(ctx, f, 100, wd.FLOOR_Y, 1.0, 1, la=-2.6, ra=-0.3, mouth="grin", cheeks=1)
        hero(ctx, -60, wd.FLOOR_Y, 1.0, 1, mouth="o", eyes="wide")
        f.cam_off(ctx)
        s = f.s("сорок")
        if s > 0:
            pop_word(ctx, "×40", W * 0.72, H * 0.30, s / 0.4, 96, YEL, rot=0.08)
    else:
        bite = abs(math.sin(t * 9))
        hx, hy = vanya(ctx, f, 100, wd.FLOOR_Y, 1.0, -1, la=-2.0, ra=-1.8, mouth="open" if bite > 0.5 else "grin",
                       eyes="closed", cheeks=1)
        g.can(ctx, 80, wd.FLOOR_Y - 104 + bite * 4, 1.0, 0.3)
        hero(ctx, -60, wd.FLOOR_Y, 1.0, 1, la=-2.8, ra=0.2, mouth="sad", eyes="closed")
        f.cam_off(ctx)
        s = f.s("открывалки")
        pop_word(ctx, "СКРЫЖ!", W * 0.66, H * 0.30, f.lt / 0.4, 70, WHITE, rot=-0.1)


def sc_items(ctx, f):
    draw_world(ctx, f)
    hero(ctx, 128, wd.FLOOR_Y, 0.95, -1, mouth="smile", la=0.3)
    f.cam_off(ctx)
    for name, ph, wx, wy, px, py in (("Нары", "нары", -150, 220, 130, 300), ("Вода", "воду", -66, 300, 260, 410),
                                     ("Радио", "радио", -10, 300, 420, 330), ("Домино", "домино", 60, 280, 590, 420)):
        ax, ay = f.sx(wx, wy)
        callout(ctx, name, ax, ay, px, py, f.s(ph) / 0.4, "white", 26)


def sc_final(ctx, f):
    t = f.t
    draw_world(ctx, f)
    for i, x in enumerate((-40, 0, 100)):
        person(ctx, x, wd.FLOOR_Y, 0.85, 1 if i % 2 else -1, "npc", dict(mouth="grin", la=-2.5, ra=-2.3), npc=i + 2)
    hero(ctx, -100, wd.FLOOR_Y, 0.95, 1, mouth="grin", la=-2.6, ra=0.3)
    vanya(ctx, f, 140, wd.FLOOR_Y, 0.95, -1, mouth="grin", la=-2.4, ra=-2.6)
    f.cam_off(ctx)
    g.confetti(ctx, W / 2, H * 0.45, f.s("поздравляю"), n=120, spread=520, seed=9)
    ax, ay = f.sx(0, 170)
    callout(ctx, "Настоящий бункер", ax, ay, W / 2, H * 0.23, f.s("настоящий") / 0.5, "orange", 34)


def sc_out(ctx, f):
    t = f.t
    draw_world(ctx, f)
    wd.coop(ctx, chick_t=t, panic=0.0)
    wd.hatch(ctx, 1.0)
    for i in range(5):
        s = f.lt - i * 0.35
        if s < 0:
            continue
        up = ease(clamp(s / 0.5))
        walk = max(0, s - 0.5)
        x = 258 + walk * 110
        y = lerp(120, 0, up)
        who = "hero" if i == 0 else "npc"
        person(ctx, x, y, 0.9, 1, who, walk_pose(t + i, 9, 0.5, mouth="grin"), npc=i + 3)
    # солнце
    f.cam_off(ctx)
    g.glow(ctx, 600, 160, 160, hexc("FFE9A0"), 0.8)
    g.circle(ctx, 600, 160, 54, hexc("FFD23F"), 3)


def walk_pose(t, speed=6.0, amp=0.55, **kw):
    return g.walk_pose(t, speed, amp, **kw)


def sc_night(ctx, f):
    t = f.t
    draw_world(ctx, f, dark=1.0, sky_mood={"night": 1})
    f.cam_off(ctx)
    ctx.set_source_rgba(0.02, 0.02, 0.06, 0.72)
    ctx.paint()
    x, y = f.sx(-120, 260)
    g.glow(ctx, x, y, 420, RAD, 0.75)
    f.cam_on(ctx)
    wd.bunk(ctx, -150)
    vanya(ctx, f, -120, wd.FLOOR_Y - 34, 1.0, 1, glow=1.0, mouth="grin", crouch=1, la=-0.4, ra=-0.3,
          eyes="closed" if blink(t) else "open")
    f.cam_off(ctx)
    end_k = clamp((t - (TOTAL - 0.6)) / 0.6)
    if end_k > 0:
        ctx.set_source_rgba(0, 0, 0, end_k)
        ctx.paint()


# Сцены: (начало, функция, камера в начале, камера в конце)
def build_scenes():
    L = [
        (0.0, sc_dig, (0, -70, 1.55), (0, -50, 1.7)),
        (at("поздравляю"), sc_congrats, (0, -10, 1.9), (0, 0, 2.05)),
        (at("а ваня запрыгнул"), sc_jump, (-90, -80, 1.45), (-60, -70, 1.5)),
        (at("но ударная волна"), sc_collapse, (0, -60, 1.45), (20, -10, 2.0)),
        (T["trench"], sc_rings, (-40, 120, 0.95), (-20, 130, 1.0)),
        (at("ваня кричит"), sc_echo, (-245, 90, 1.35), (-245, 100, 1.45)),
        (T["mush"], sc_mush, (0, -330, 0.8), (0, -300, 0.88)),
        (at("это радиоактивные"), sc_fallout, (-120, -120, 1.5), (-120, -110, 1.62)),
        (at("а ваня вышел"), sc_snowman, (40, -90, 1.75), (40, -80, 1.9)),
        (at("к счастью"), lambda c, f: sc_layers(c, f, 0), (0, 100, 1.25), (0, 90, 1.35)),
        (at("это слой"), lambda c, f: sc_layers(c, f, 1), (0, 90, 1.35), (0, 90, 1.4)),
        (at("десять таких"), lambda c, f: sc_layers(c, f, 2), (0, 140, 1.1), (0, 130, 1.2)),
        (at("но ты забыл"), sc_door_open, (-200, 150, 1.1), (-210, 140, 1.2)),
        (at("радиация летит"), sc_rays_shaft, (-220, 120, 1.0), (-220, 140, 1.1)),
        (at("а ваня стоял"), sc_glow, (-260, 250, 1.6), (-262, 262, 1.85)),
        (at("поэтому ты делаешь"), sc_zigzag, (-300, 150, 0.95), (-300, 150, 1.02)),
        (at("лучи упираются"), sc_blocked, (-330, 120, 1.05), (-330, 120, 1.15)),
        (at("а ваня полчаса"), sc_fridge, (-370, 70, 1.85), (-370, 70, 2.0)),
        (at("но десять человек"), lambda c, f: sc_crowd(c, f, False), (0, 250, 1.55), (0, 255, 1.65)),
        (at("а ваня ещё"), lambda c, f: sc_crowd(c, f, True), (10, 260, 1.8), (10, 260, 1.95)),
        (at("поэтому ты выводишь"), sc_vent_build, (100, 40, 1.05), (100, 50, 1.12)),
        (at("это фильтровентиляция"), sc_fvu, (110, 60, 1.1), (110, 70, 1.18)),
        (at("крутит её"), sc_crank, (100, 270, 2.0), (100, 270, 2.15)),
        (at("но следующая"), sc_fly, (110, 60, 1.0), (110, 90, 1.08)),
        (at("поэтому ты ставишь"), sc_valve, (124, -110, 1.9), (124, -110, 2.05)),
        (at("он захлопывается"), sc_slam, (90, -150, 1.6), (90, -150, 1.7)),
        (at("ваня даже"), sc_sneeze, (100, 260, 2.3), (100, 255, 2.6)),
        (at("но взрывная"), sc_doorblow, (-40, 250, 1.25), (0, 250, 1.3)),
        (at("поэтому новая"), lambda c, f: sc_hermo(c, f, False), (-230, 270, 1.8), (-230, 270, 1.9)),
        (at("это гермодверь"), lambda c, f: sc_hermo(c, f, True), (-225, 270, 2.0), (-225, 270, 2.2)),
        (at("но сверху"), sc_debris, (-280, 160, 1.05), (-280, 170, 1.12)),
        (at("поэтому ты копаешь"), sc_exit, (200, 110, 1.1), (210, 100, 1.15)),
        (at("ваня вылез"), sc_coop, (300, -90, 1.6), (300, -90, 1.72)),
        (at("но радиацию"), sc_invisible, (260, -60, 1.3), (260, -60, 1.38)),
        (at("поэтому ты вешаешь"), lambda c, f: sc_dosi(c, f, 0), (-110, 250, 2.0), (-110, 250, 2.1)),
        (at("он щёлкает"), lambda c, f: sc_dosi(c, f, 1), (-140, 240, 1.8), (-140, 240, 1.9)),
        (at("а возле"), lambda c, f: sc_dosi(c, f, 2), (-110, 240, 1.6), (-110, 240, 1.8)),
        (at("хорошая новость"), sc_decay, (0, 250, 1.3), (0, 250, 1.3)),
        (at("так что запасов"), sc_weeks, (0, 250, 1.3), (0, 250, 1.3)),
        (at("ваня притащил"), lambda c, f: sc_cans(c, f, 0), (60, 260, 1.65), (60, 260, 1.75)),
        (at("и ни одной"), lambda c, f: sc_cans(c, f, 1), (80, 250, 2.0), (80, 250, 2.1)),
        (at("добавь"), sc_items, (-20, 250, 1.4), (-20, 250, 1.45)),
        (at("и поздравляю"), sc_final, (-40, 110, 0.82), (-40, 120, 0.9)),
        (T["out"], sc_out, (260, -100, 1.3), (270, -100, 1.38)),
        (T["night"], sc_night, (-110, 250, 1.6), (-115, 255, 1.9)),
    ]
    out = []
    for i, (t0, fn, c0, c1) in enumerate(L):
        t1 = L[i + 1][0] if i + 1 < len(L) else TOTAL
        out.append((t0, t1, fn, c0, c1))
    return out


SCENES = build_scenes()

# --------------------------------------------------------------------------- #
# Кадр целиком
# --------------------------------------------------------------------------- #
_GRAIN = None
_KEEP = []


def grain_surface():
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(1)
        w, h = int(W * SS), int(H * SS)
        n = rng.integers(0, 255, (h, w), dtype=np.uint8)
        a = np.full((h, w), 20, np.uint8)
        arr = np.dstack([n * 20 // 255, n * 20 // 255, n * 20 // 255, a]).astype(np.uint8)  # premultiplied
        arr = np.ascontiguousarray(arr)
        _GRAIN = cairo.ImageSurface.create_for_data(memoryview(arr), cairo.FORMAT_ARGB32, w, h, w * 4)
        _KEEP.append(arr)
    return _GRAIN


def draw_frame(ctx, t):
    ctx.save()
    ctx.scale(SS, SS)
    ctx.set_operator(cairo.OPERATOR_OVER)
    for t0, t1, fn, c0, c1 in SCENES:
        if t0 <= t < t1 or (t >= t1 and t1 == SCENES[-1][1]):
            f = F(t, t0, t1, c0, c1)
            fn(ctx, f)
            break
    # вспышки
    for t0, col, dur in FLASHES:
        k = t - t0
        if 0 <= k < dur:
            ctx.set_source_rgba(*col, (1 - k / dur) ** 2 * 0.85)
            ctx.paint()
    # виньетка
    vg = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.75)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(1, 0, 0, 0, 0.32)
    ctx.set_source(vg)
    ctx.paint()
    # субтитр
    for st, en, s, yel in CAPS:
        if st <= t < en:
            caption(ctx, s, t - st, yel)
            break
    ctx.restore()
    # зерно «бумаги»
    ctx.set_source_surface(grain_surface(), 0, 0)
    ctx.paint()


# --------------------------------------------------------------------------- #
# Звук
# --------------------------------------------------------------------------- #
def sfx_events():
    E = []
    a = E.append
    for k in (0.1, 0.55, 1.0, 1.45):
        a((k, "dig", 0.7))
    a((T["siren"], "siren", 0.55))
    a((T["congr"] + 0.1, "party", 0.8))
    a((T["jump"] + 0.7, "whoosh_up", 0.6))
    a((T["jump"] + 1.3, "thud", 0.9))
    a((T["blast1"] + 0.05, "boom", 1.0))
    a((T["collapse"], "rumble", 0.8))
    a((T["kedy"] + 0.4, "blip", 0.5))
    for i in range(8):
        a((T["rings"] + i * 1.5 / 8 + 0.15, "thud", 0.45))
    a((T["fill"], "rumble", 0.4))
    a((T["mush"] + 0.05, "boom", 0.8))
    a((T["mush"] + 0.4, "rumble", 0.6))
    a((T["fall"], "crackle", 0.18))
    a((at("слепил") + 0.3, "ding", 0.5))
    a((at("десять таких"), "ding", 0.2))
    for i in range(10):
        a((at("десять таких") + i * 0.12, "blip", 0.25))
    a((at("в тысячу") + 0.1, "party", 0.4))
    a((at("забыл") + 0.2, "blip", 0.5))
    a((at("радиация летит"), "crackle", 0.35))
    a((T["glow"], "whoosh_up", 0.4))
    a((at("ночник") + 0.1, "ding", 0.6))
    for k in (0.0, 0.4, 0.8):
        a((T["zz"] + k, "dig", 0.6))
    a((at("лучи упираются") + 0.6, "clank", 0.4))
    a((at("пытается"), "slide", 0.6))
    a((at("холодильник"), "thud", 0.6))
    a((at("съел") + 1.0, "fart", 0.8))
    a((T["vent"] + 0.2, "clank", 0.35))
    a((at("крутит"), "fan", 0.7))
    a((T["blast2"] + 0.1, "boom", 0.8))
    a((at("залетает"), "whoosh", 0.8))
    a((T["flyfan"] + 0.6, "thud", 0.9))
    a((T["valve"] + 0.5, "clank", 0.5))
    a((T["slam"] + 0.1, "boom", 0.6))
    a((T["slam"] + 0.47, "clank", 1.0))
    a((T["doorblow"] - 0.3, "boom", 0.9))
    a((at("ваня уезжает"), "slide", 0.8))
    a((at("дальний угол") + 0.1, "thud", 0.9))
    a((at("открывается наружу") + 0.1, "clank", 0.4))
    a((at("волна только"), "whoosh", 0.7))
    a((at("волна только") + 0.35, "thud", 0.7))
    a((T["debris"], "rumble", 0.8))
    a((at("выйти уже"), "sad", 0.6))
    for k in (0.0, 0.45, 0.9):
        a((T["exit"] + k, "dig", 0.6))
    a((T["coop"] + 0.1, "clank", 0.5))
    a((T["coop"] + 0.4, "cluck", 0.8))
    a((T["coop"] + 0.5, "flutter", 0.6))
    a((T["coop"] + 1.9, "cluck", 0.6))
    a((at("когда выходить") + 0.1, "blip", 0.3))
    a((T["dosi"] + 0.6, "pop", 0.5))
    t0 = at("он щёлкает")
    for i in range(4):
        a((t0 + 0.7 + i * 0.5, "click", 0.9))
    a((at("трещит"), "crackle", 0.9))
    a((at("семь часов"), "blip", 0.5))
    a((at("двое суток"), "blip", 0.5))
    a((at("так что запасов") + 0.2, "blip", 0.3))
    a((T["cans"], "cans", 0.8))
    a((at("и ни одной"), "chew", 0.8))
    a((at("открывалки") + 0.2, "sad", 0.5))
    for k in ("nary", "voda", "radio", "domino"):
        a((T[k], "pop", 0.7))
    a((T["final"] + 0.1, "party", 0.9))
    a((T["out"] + 0.2, "clank", 0.3))
    a((at("ночником") + 0.2, "ding", 0.5))
    return E


def mix_audio(out_wav):
    SR = audio.SR
    n = int(TOTAL * SR)
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(VOICE), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    voice = np.frombuffer(p.stdout, np.float32).copy()[:n]
    voice = np.pad(voice, (0, n - len(voice)))
    voice /= (np.max(np.abs(voice)) or 1) / 0.9
    hop = 1200
    env = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, "same"))
    duck = 1 - 0.55 * np.clip(env / (np.percentile(env[env > 0], 75) + 1e-9), 0, 1)
    duck = np.convolve(duck, np.ones(6000) / 6000, "same").astype(np.float32)
    mus = audio.music(TOTAL)[:n]
    mus = np.pad(mus, (0, n - len(mus)))
    fade = np.ones(n, np.float32)
    fe = int(1.2 * SR)
    fade[-fe:] = np.linspace(1, 0, fe)
    # тише во время «ночника»
    fx = np.zeros(n, np.float32)
    for tm, name, gain in sfx_events():
        s = audio.LIB[name]()
        s = s / (np.max(np.abs(s)) or 1) * 0.8
        i = max(0, int(tm * SR))
        s = s[: n - i]
        fx[i:i + len(s)] += s * gain
    mix = voice + mus * 0.55 * duck * fade + fx * 0.55
    mix /= max(1.0, np.max(np.abs(mix)) / 0.97)
    st = np.stack([mix, mix], 1)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "output" / "bunker.mp4"))
    ap.add_argument("--stills", default="")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=19)
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    w, h = int(W * SS), int(H * SS)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    if args.stills:
        d = out.parent / "bunker_stills"
        d.mkdir(exist_ok=True)
        for s in args.stills.split(","):
            tt = float(s)
            ctx.set_source_rgb(0, 0, 0)
            ctx.paint()
            draw_frame(ctx, tt)
            p = d / f"still_{tt:06.2f}.png"
            surf.write_to_png(str(p))
            print(p)
        return
    wav = out.parent / "bunker_mix.wav"
    print("[bunker] сведение звука ...", flush=True)
    mix_audio(wav)
    end = args.end or TOTAL
    n0, n1 = int(args.start * FPS), int(end * FPS)
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(FPS),
           "-i", "-", "-ss", f"{args.start:.3f}", "-t", f"{(n1 - n0) / FPS:.3f}", "-i", str(wav), "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf), "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.0:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-shortest", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(n0, n1):
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        draw_frame(ctx, i / FPS)
        surf.flush()
        proc.stdin.write(bytes(surf.get_data()))
        if (i - n0) % 300 == 0:
            print(f"[bunker] кадр {i - n0}/{n1 - n0} ({time.time() - t0:.0f} c)", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg error")
    # srt
    def ts(x):
        ms = int(x * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    lines = []
    for i, (st, en, s, _) in enumerate(CAPS, 1):
        lines += [str(i), f"{ts(st)} --> {ts(en)}", s, ""]
    out.with_suffix(".srt").write_text("\n".join(lines), encoding="utf-8")
    print(f"[bunker] готово: {out} ({out.stat().st_size / 1e6:.1f} МБ)")


if __name__ == "__main__":
    main()
