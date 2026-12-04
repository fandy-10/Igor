"""
Сборка кадра (вид сбоку): декорация, персонажи на скелетах, газ, реквизит, эффекты,
камера со склейками и наездами, свет и интерфейс.
"""
from __future__ import annotations

import math

import cairo

import rig
import sets
import sfx
import ui
from gfx import *  # noqa: F401,F403
from rig import HUSB, WIFE, head_point, joints, to_world

W, H = 720, 1280


# --------------------------------------------------------------------------- #
# Позы с плавными переходами
# --------------------------------------------------------------------------- #
def pose_of(f, key, fn):
    t = f.t
    cur, st = f.d[key], f.since[key]
    pb = fn(cur, t - st)
    prev = f.prev[key]
    if prev is None or f.snap[key] or prev == cur:
        return pb, 1.0
    pair = (rig.pkey(prev), rig.pkey(cur))
    tr = rig.POSE_TR.get(pair, 0.45)
    k = (t - st) / tr
    if k >= 1:
        return pb, 1.0
    pa = fn(prev, t - f.psince[key])
    e = ease(k)
    p = rig.blend(pa, pb, e)
    p["y"] -= rig.ARC.get(pair, 0.0) * math.sin(math.pi * e)
    return p, e


class Actors:
    """Позы и ключевые точки персонажей в мировых координатах на текущий кадр."""

    def __init__(self, f):
        self.hp, self.hk = pose_of(f, "hp", rig.husband_pose)
        self.wp, _ = pose_of(f, "wp", rig.wife_pose)
        self.hJ = joints(self.hp, rig.HUSBAND)
        self.wJ = joints(self.wp, rig.WIFE_B)
        hp, wp, hJ, wJ = self.hp, self.wp, self.hJ, self.wJ
        self.h_head = to_world(hp, hJ["head"])
        self.h_mouth = head_point(hp, hJ, (38, 44))
        self.butt = to_world(hp, hJ["butt"])
        self.h_hip = (hp["x"], hp["y"])
        a1, a2 = to_world(hp, hJ["an_n"]), to_world(hp, hJ["an_f"])
        self.ankles = ((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2)
        self.w_head = to_world(wp, wJ["head"])
        self.w_nose = head_point(wp, wJ, (0, 12))
        self.w_mouth = head_point(wp, wJ, (0, 38))
        self.w_hand = to_world(wp, wJ["wr_n"])
        in_bed = f.d["hp"] in rig.H_BED_POSES
        was_bed = f.prev["hp"] in rig.H_BED_POSES if f.prev["hp"] else in_bed
        self.h_cover = (1.0 if in_bed else 0.0) if in_bed == was_bed else (self.hk if in_bed else 1 - self.hk)
        self.h_in_bed = self.h_cover > 0.5


# --------------------------------------------------------------------------- #
# Камера
# --------------------------------------------------------------------------- #
def cam_target(name, A: Actors):
    if name == "wide":
        return 820, 700, 0.47
    if name == "wbed":
        return 420, 770, 0.95
    if name == "hbed":
        return 1280, 770, 0.95
    if name == "kwide":
        return 500, 700, 1.0
    if name == "clock":
        return 905, 820, 2.4
    if name in ("wface", "kface"):
        x, y = A.w_head
        return x + 10, y + 70, 2.0
    if name in ("hface", "khface"):
        x, y = A.h_head
        return x, y + 70, 2.0
    if name == "two":
        (wx, wy), (hx, hy) = A.w_head, A.h_head
        span = abs(hx - wx) + 420
        z = clamp(720 / span, 0.55, 1.3)
        return (wx + hx) / 2, (wy + hy) / 2 + 150, z
    if name == "aim":
        (bx, by), (wx, wy) = A.butt, A.w_head
        return (bx + wx) / 2 + 70, (by + wy) / 2 + 20, 1.45
    if name == "feet":
        x, y = A.ankles
        return x, y - 130, 2.1
    if name == "follow":
        return A.h_hip[0], 790, 1.15
    raise KeyError(f"Неизвестный план камеры: {name}")


def parse_cam(v):
    if "~" in v:
        n, d = v.split("~")
        return n, float(d)
    return v, 0.0


def camera(f, A):
    name, move = parse_cam(f.d["cam"])
    tgt = cam_target(name, A)
    ls = f.t - f.since["cam"]
    if move > 0 and f.prev["cam"] and ls < move:
        pa = cam_target(parse_cam(f.prev["cam"])[0], A)
        e = ease(ls / move)
        tgt = tuple(lerp(a, b, e) for a, b in zip(pa, tgt))
    cx, cy, z = tgt
    z *= 1 + 0.014 * min(ls, 5.0)          # медленный «живой» наезд на каждом плане
    return cx, cy, z


# --------------------------------------------------------------------------- #
# Газ
# --------------------------------------------------------------------------- #
def inhale_k(f):
    k = 0.0
    for ev in f.events_of("inhale"):
        p = (f.t - ev["t"]) / ev["dur"]
        if 0 <= p <= 1.3:
            k = max(k, ease(min(1.0, p)))
    return k


def bez(a, c, b, s):
    u = 1 - s
    return (u * u * a[0] + 2 * u * s * c[0] + s * s * b[0], u * u * a[1] + 2 * u * s * c[1] + s * s * b[1])


def draw_gas(cr, f, A):
    ik = inhale_k(f)
    love = clamp((f.v["meter"] - 0.4) / 0.45)
    for j, ev in enumerate(f.events_of("fart")):
        p = f.t - ev["t"]
        kind = ev["kind"]
        d = sfx.FART_PRESETS[kind]["dur"]
        life = 4.6 if kind == "epic" else 3.4
        if p < 0 or p > d + life:
            continue
        heart = ev.get("heart", False)
        col = PINKGAS if heart else mixc(GAS, PINKGAS, love)
        cold = PINKGAS_D if heart else mixc(GAS_D, PINKGAS_D, love)
        src, dst = A.butt, A.w_nose
        big = {"classic": 1.0, "big": 1.35, "slow": 1.1, "squeak": 0.6, "long": 1.2, "epic": 1.8}[kind]
        n = int(12 + d * 16 * big)
        ctrl = ((src[0] + dst[0]) / 2, min(src[1], dst[1]) - 70)
        for i in range(n):
            a = p - d * i / n
            if a < 0 or a > life:
                continue
            r1, r2, r3, r4 = (hrand(i + 31 * j, k) for k in (1, 2, 3, 4))
            travel = ease_out(clamp(a / (1.0 + 0.6 * r1)))
            spread = 0.4 + travel
            tg = (dst[0] + (r2 - 0.5) * 140 * spread * big, dst[1] + (r3 - 0.5) * 110 * spread * big - 10)
            x, y = bez(src, (ctrl[0] + (r4 - 0.5) * 80, ctrl[1]), tg, travel)
            x += 9 * math.sin(a * 3.1 + i) * (1 + a)
            y -= 16 * a * (0.5 + r1)
            size = (9 + 30 * ease_out(a / 1.8)) * (0.7 + 0.6 * r2) * big
            al = clamp(a / 0.08) * (1 - clamp((a - life * 0.55) / (life * 0.45)))
            if ik > 0:
                pull = ik * (0.35 + 0.65 * r3)
                x, y = lerp(x, dst[0], pull), lerp(y, dst[1], pull)
                size *= 1 - 0.65 * pull
                al *= 1 - 0.7 * pull ** 2
            if al <= 0.01:
                continue
            if heart and i % 3 == 0:
                heart_path(cr, x, y, size * 1.5)
                paint(cr, alpha(col, 0.85 * al), alpha(cold, 0.8 * al), 3)
            else:
                ell(cr, x, y, size, size * 0.86)
                paint(cr, alpha(col, 0.62 * al), alpha(cold, 0.55 * al), 3)
                ell(cr, x - size * 0.3, y - size * 0.3, size * 0.28, size * 0.2)
                setc(cr, alpha(WHITE, 0.25 * al))
                cr.fill()
        # линии «выхлопа» и надпись
        if p < d + 0.2:
            for k in range(4):
                ang = math.atan2(dst[1] - src[1], dst[0] - src[0]) + (k - 1.5) * 0.35
                r0 = 30 + 40 * ((p * 3 + k * 0.25) % 1)
                cr.move_to(src[0] + math.cos(ang) * r0, src[1] + math.sin(ang) * r0)
                cr.line_to(src[0] + math.cos(ang) * (r0 + 28), src[1] + math.sin(ang) * (r0 + 28))
                stroke(cr, alpha(INK, 0.7), 4)
        k = back_out(p / 0.22) * (1 - clamp((p - max(1.0, d)) / 0.3))
        if k > 0:
            size = {"squeak": 34, "epic": 64, "big": 56}.get(kind, 48)
            ui.draw_burst(cr, ev["text"], src[0] - 20, src[1] - 120, size, k, rot=-0.1, seed=j,
                          col=hexc("#ffd6ec") if heart else YELLOW, txtc=PINKGAS_D if heart else RED)


# --------------------------------------------------------------------------- #
# Реквизит и эффекты
# --------------------------------------------------------------------------- #
def draw_pillow_fx(cr, f, A):
    for ev in f.events_of("pillow"):
        p = f.t - ev["t"]
        if 0.22 <= p < 0.5:
            s = (p - 0.22) / 0.28
            a = (A.w_head[0] + 70, A.w_head[1] - 60)
            b = A.h_head
            x, y = lerp(a[0], b[0], s), lerp(a[1], b[1], s) - 120 * math.sin(math.pi * s)
            rot = -0.4 + s * 4
        elif 0.5 <= p < 1.4:
            s = (p - 0.5) / 0.9
            b = A.h_head
            x, y = b[0] + 120 * s, b[1] + (sets.FLOOR - 40 - b[1]) * ease(s) - 80 * math.sin(math.pi * s)
            rot = 3.6 + s * 3
        elif p >= 1.4 and p < 6:
            x, y, rot = A.h_head[0] + 120, sets.FLOOR - 40, 6.6
        else:
            continue
        cr.save()
        cr.translate(x, y)
        cr.rotate(rot)
        rrect(cr, -70, -44, 140, 88, 32)
        paint(cr, hexc("#fbe9f2"), INK, 4)
        cr.move_to(-40, 0)
        cr.curve_to(-10, -14, 10, 14, 40, 0)
        stroke(cr, hexc("#f0b8d0"), 4)
        cr.restore()
        if 0.5 <= p < 1.0:
            k = back_out((p - 0.5) / 0.15) * (1 - clamp((p - 0.85) / 0.15))
            ui.draw_burst(cr, "БАЦ!", A.h_head[0] + 40, A.h_head[1] - 90, 46, k, rot=0.12, seed=7)


def draw_pin_fly(cr, f, A):
    for ev in f.events_of("pin_fly"):
        p = f.t - ev["t"]
        if 0 <= p < 1.6:
            x0, y0 = A.w_nose
            face_pin_rot = 9 * p
            x, y = x0 + 260 * p, y0 - 520 * p + 520 * p * p
            rig.draw_pin(cr, x, y, face_pin_rot)


def draw_hearts(cr, f, A):
    for ev in f.events_of("hearts"):
        p = f.t - ev["t"]
        n = ev.get("n", 6)
        if p < 0 or p > 3.6:
            continue
        hx, hy = A.w_head
        for i in range(n):
            a = p - i * 0.07
            if a < 0 or a > 2.6:
                continue
            r1, r2 = hrand(i, 41), hrand(i, 42)
            x = hx + (r1 - 0.5) * 260 + 22 * math.sin(a * 3 + i)
            y = hy - 60 - a * (110 + 80 * r2)
            s = (22 + 26 * r2) * back_out(a / 0.3)
            al = 1 - clamp((a - 1.8) / 0.8)
            heart_path(cr, x, y, s)
            paint(cr, alpha(hexc("#ff4f8b"), al), alpha(INK, al), 3)


def draw_bulb(cr, f, A):
    for ev in f.events_of("bulb"):
        p = f.t - ev["t"]
        if p < 0 or p > 1.6:
            continue
        k = back_out(p / 0.3) * (1 - clamp((p - 1.3) / 0.3))
        x, y = A.w_head[0] + 20, A.w_head[1] - 170
        cr.save()
        cr.translate(x, y)
        cr.scale(k, k)
        for i in range(10):
            a = i / 10 * TAU + p
            cr.move_to(math.cos(a) * 46, math.sin(a) * 46)
            cr.line_to(math.cos(a) * 66, math.sin(a) * 66)
        stroke(cr, YELLOW, 5)
        ell(cr, 0, 0, 32, 34)
        paint(cr, hexc("#fff59a"), INK, 4)
        rrect(cr, -14, 28, 28, 18, 4)
        paint(cr, hexc("#b8c2cc"), INK, 3)
        cr.restore()


def draw_head_fx(cr, f, A, wex, hex_, hname):
    t = f.t
    hx, hy = A.h_head
    if hex_.get("zzz") and A.h_in_bed:
        ui.draw_zzz(cr, hx + 10, hy - 70, t, 1.0)
    if wex.get("zzz"):
        ui.draw_zzz(cr, A.w_head[0] + 70, A.w_head[1] - 80, t, 1.1, big=wex["zzz"] > 1)
    if wex.get("stink"):
        ui.draw_stink(cr, f, A.w_head[0], A.w_head[1] - 110, 1.0, t)
    if hex_.get("stars"):
        for i in range(5):
            a = t * 4 + i / 5 * TAU
            sx, sy = hx + math.cos(a) * 70, hy - 70 + math.sin(a) * 20
            star_path(cr, sx, sy, 15, 6, 5, rot=t * 3)
            paint(cr, YELLOW, INK, 3)
    if hex_.get("notes"):
        mx, my = A.h_mouth
        for i in range(3):
            ph = (t * 0.7 + i / 3) % 1
            x = mx + 30 + ph * 80 + 10 * math.sin(ph * 9)
            y = my - 20 - ph * 120
            al = math.sin(math.pi * ph)
            ell(cr, x, y, 9, 7, -0.4)
            setc(cr, alpha(INK, al))
            cr.fill()
            cr.move_to(x + 8, y)
            cr.line_to(x + 8, y - 30)
            cr.line_to(x + 20, y - 22)
            stroke(cr, alpha(INK, al), 3.5)
    if wex.get("sparkle"):
        for i in range(4):
            ph = (t * 0.8 + i / 4) % 1
            a = i / 4 * TAU + 0.6
            x = A.w_head[0] + math.cos(a) * 130
            y = A.w_head[1] + math.sin(a) * 120 - ph * 30
            star_path(cr, x, y, 14 * math.sin(math.pi * ph), 4, 4)
            paint(cr, alpha(hexc("#fff3a0"), 1), None, 0)


# --------------------------------------------------------------------------- #
# Персонажи
# --------------------------------------------------------------------------- #
def wife_args(f, A):
    ex = WIFE[f.d["w"]]
    extras = dict(since=f.t - f.since["w"], blow=f.blow, pin=f.v["pin"], drool=f.v["drool"])
    props = ""
    if f.d["set"] == "kitchen":
        props = "spoon,pot"
    if f.d["wp"] == "throw" and f.t - f.since["wp"] < 0.22:
        props = "pillow"
    return ex, extras, props


def draw_bedroom(cr, f, A):
    t = f.t
    wex, wextras, wprops = wife_args(f, A)
    hex_ = HUSB[f.d["h"]]
    sets.bedroom_back(cr, f)
    sets.nightstand(cr, f)
    # жена
    sets.wife_bed_back(cr, f)
    rig.draw_wife(cr, A.wp, wex, f.talk["W"], t, wextras, props=wprops, part="under")
    sets.wife_blanket(cr, clamp((A.wp["th"] + 74) / 60))
    rig.draw_wife(cr, A.wp, wex, f.talk["W"], t, wextras, props=wprops, part="over")
    # муж
    sets.husband_bed_back(cr, f)
    kw = dict(belly=f.v["belly"], jig=f.jiggle)
    if A.h_in_bed:
        rig.draw_husband(cr, A.hp, hex_, f.talk["H"], t, part="under", **kw)
        sets.husband_blanket(cr, A.h_cover)
        rig.draw_husband(cr, A.hp, hex_, f.talk["H"], t, part="over", **kw)
    else:
        sets.husband_blanket(cr, A.h_cover)
        rig.draw_husband(cr, A.hp, hex_, f.talk["H"], t, **kw)
    return wex, hex_


def draw_kitchen(cr, f, A):
    t = f.t
    wex, wextras, wprops = wife_args(f, A)
    hex_ = HUSB[f.d["h"]]
    sets.kitchen_back(cr, f)
    sets.kitchen_table(cr, f)
    rig.draw_wife(cr, A.wp, wex, f.talk["W"], t, wextras, props=wprops)
    rig.draw_husband(cr, A.hp, hex_, f.talk["H"], t, belly=f.v["belly"], jig=f.jiggle)
    sets.kitchen_light(cr, f)
    return wex, hex_


# --------------------------------------------------------------------------- #
# Кадр
# --------------------------------------------------------------------------- #
def draw_frame(cr, f):
    A = Actors(f)
    cx, cy, z = camera(f, A)
    sx, sy = f.shake
    cr.save()
    cr.translate(W / 2 + sx, H / 2 + sy)
    cr.scale(z, z)
    cr.translate(-cx, -cy)
    if f.d["set"] == "kitchen":
        wex, hex_ = draw_kitchen(cr, f, A)
    else:
        wex, hex_ = draw_bedroom(cr, f, A)
    draw_gas(cr, f, A)
    draw_pin_fly(cr, f, A)
    draw_pillow_fx(cr, f, A)
    draw_head_fx(cr, f, A, wex, hex_, f.d["h"])
    draw_hearts(cr, f, A)
    draw_bulb(cr, f, A)
    cr.restore()

    # ночной свет: синяя тонировка и виньетка
    night = 0.0 if f.d["set"] == "kitchen" else 1.0
    if night:
        setc(cr, hexc("#1b2a6b", 0.16))
        cr.rectangle(0, 0, W, H)
        cr.fill()
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.28, W / 2, H * 0.48, H * 0.78)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0.03, 0.02, 0.08, 0.55 if night else 0.35)
    cr.set_source(g)
    cr.rectangle(0, 0, W, H)
    cr.fill()

    # интерфейс
    vis = clamp((f.t - 4.4) / 0.5)
    ui.draw_meter(cr, f, vis)
    for ev in f.events_of("title"):
        ui.draw_title(cr, f, ev)
    for ev in f.events_of("end"):
        ui.draw_end(cr, f, ev)
    ui.draw_subtitle(cr, f)
    if f.black > 0:
        setc(cr, (0, 0, 0, f.black))
        cr.rectangle(0, 0, W, H)
        cr.fill()
    for ev in f.events_of("card"):
        ui.draw_card(cr, f, ev)
