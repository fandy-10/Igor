"""
Скелет персонажа: поза, повороты 3/4, ИК ног и рук, цикл ходьбы, вторичная анимация.

Система координат персонажа: (0,0) — земля между стоп, ось y вниз (вверх — минус).
Поворот turn (рад): 0 — анфас, >0 — смотрит вправо по экрану (3/4), ~1.2 — профиль.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from core import TAU, clamp, ease_io, fbm1, ik2, lerp, noise1, smooth


@dataclass
class Face:
    open_l: float = 1.0        # открытость глаз (0..1.2)
    open_r: float = 1.0
    gaze_x: float = 0.0        # -1..1
    gaze_y: float = 0.0
    pupil: float = 1.0         # размер зрачка
    brow_l: float = 0.0        # подъём бровей (+вверх)
    brow_r: float = 0.0
    worry: float = 0.0         # «домик» бровей
    angry: float = 0.0
    mouth_open: float = 0.0    # 0..1
    mouth_wide: float = 0.0    # -1 (о) .. 1 (и)
    smile: float = 0.0         # -1 грусть .. 1 улыбка
    blush: float = 0.6
    tremble: float = 0.0       # дрожь губ
    tear: float = 0.0


@dataclass
class Pose:
    x: float = 0.0
    y: float = 0.0
    s: float = 1.0
    turn: float = 0.0          # поворот корпуса
    head_turn: float = 0.0     # поворот головы
    head_tilt: float = 0.0     # наклон головы (рад)
    head_look: float = 0.0     # кивок: >0 — смотрит вверх
    lean: float = 0.0          # наклон корпуса (рад, + вперёд)
    bob: float = 0.0           # смещение таза вниз
    breathe: float = 0.0       # фаза дыхания 0..1
    squash: float = 0.0
    # ноги: цели стоп относительно таза по x и подъём стопы (вверх +)
    foot_l: tuple = (-14.0, 0.0)   # (dx от центра, подъём)
    foot_r: tuple = (14.0, 0.0)
    toe_l: float = 0.0
    toe_r: float = 0.0
    # руки: углы (плечо, локоть) рад; 0 — вниз, + вперёд по направлению взгляда
    arm_l: tuple = (0.12, 0.2)
    arm_r: tuple = (0.12, 0.2)
    hand_l_target: tuple | None = None  # локальные координаты цели (перекрывают углы)
    hand_r_target: tuple | None = None
    hand_l: str = "mitt"
    hand_r: str = "mitt"
    face: Face = field(default_factory=Face)
    wind: float = 0.0          # ветер (+ вправо)
    speed: float = 0.0         # скорость движения (ед/с) для шарфа/волос
    t: float = 0.0             # время (для вторичной анимации)
    seed: int = 0
    light: float = 1.0         # яркость искры в груди (0..1.5)
    light_col: tuple = (1.0, 0.78, 0.40)
    light_flicker: float = 0.0  # 0 — ровный, 1 — дрожащий огонёк
    dead: bool = False         # искра погасла (чёрное окошко)
    fake: bool = False         # стеклянный фонарик вместо искры
    back: bool = False         # вид со спины
    sit: float = 0.0           # 0..1 сидит


def walk(p: Pose, dist: float, stride: float = 120.0, lift: float = 26.0, arm_amp: float = 0.42,
         bob_amp: float = 6.0, dirn: float = 1.0, weight: float = 1.0):
    """Цикл ходьбы без проскальзывания: dist — пройденное расстояние (ед. персонажа)."""
    D = stride * 2.0
    ph = (dist / D) % 1.0
    stance = 0.6
    reach = D * stance / 2

    def foot(q):
        q %= 1.0
        if q < stance:
            rel = reach - (q / stance) * 2 * reach
            up = 0.0
            toe = 0.0
            if q > stance - 0.12:
                toe = (q - (stance - 0.12)) / 0.12 * 0.5
        else:
            s = (q - stance) / (1 - stance)
            e = ease_io(s)
            rel = -reach + e * 2 * reach
            up = lift * math.sin(math.pi * s) ** 1.2
            toe = 0.5 * (1 - s) - 0.25 * math.sin(math.pi * s)
        return rel * dirn, up, toe

    fl = foot(ph)
    fr = foot(ph + 0.5)
    p.foot_l = (fl[0] - 8 * dirn, fl[1])
    p.foot_r = (fr[0] + 8 * dirn, fr[1])
    p.toe_l, p.toe_r = fl[2], fr[2]
    p.bob = bob_amp * math.cos(4 * math.pi * ph) * weight
    sw = math.sin(TAU * ph)
    p.arm_l = (arm_amp * sw + 0.08, 0.25 + 0.25 * max(0, sw))
    p.arm_r = (-arm_amp * sw + 0.08, 0.25 + 0.25 * max(0, -sw))
    p.lean = 0.07 * weight
    return ph


def idle(p: Pose, t: float, seed: int = 0, amount: float = 1.0):
    """Живость в покое: дыхание, покачивание, перенос веса."""
    p.breathe = (t / 3.4 + rnd_phase(seed)) % 1.0
    p.bob = 1.5 * math.sin(TAU * p.breathe) * amount
    p.head_tilt += 0.025 * fbm1(t * 0.3, seed + 3) * amount
    p.lean += 0.01 * fbm1(t * 0.25, seed + 5) * amount


def rnd_phase(seed):
    return (seed * 0.61803398875) % 1.0


def blink(t: float, seed: int = 0, period: float = 3.6) -> float:
    """Возвращает множитель открытости глаз (моргание с естественными интервалами)."""
    # детерминированная последовательность морганий
    k = math.floor(t / period)
    out = 1.0
    for j in (k - 1, k, k + 1):
        t0 = j * period + period * (0.15 + 0.7 * ((j * 7919 + seed * 31) % 97) / 97.0)
        d = t - t0
        if 0 <= d < 0.16:
            out = min(out, abs(d - 0.07) / 0.07)
        # двойное моргание иногда
        if ((j * 13 + seed) % 5) == 0:
            d2 = t - (t0 + 0.28)
            if 0 <= d2 < 0.14:
                out = min(out, abs(d2 - 0.06) / 0.06)
    return clamp(out)


def saccade(t: float, seed: int = 0, amp: float = 0.35):
    """Мелкие движения глаз: ступенчатые, как у живого человека."""
    k = math.floor(t * 1.3 + seed * 0.37)
    fx = noise1(k * 1.7, seed + 11) * amp
    fy = noise1(k * 2.3, seed + 23) * amp * 0.6
    return fx, fy


@dataclass
class Joints:
    hip: tuple
    neck: tuple
    head: tuple
    sh_n: tuple   # плечо ближнее
    sh_f: tuple   # плечо дальнее
    el_n: tuple
    el_f: tuple
    wr_n: tuple
    wr_f: tuple
    hp_n: tuple   # тазобедренные
    hp_f: tuple
    kn_n: tuple
    kn_f: tuple
    an_n: tuple   # лодыжки
    an_f: tuple
    toe_n: float
    toe_f: float
    hand_n: str
    hand_f: str
    near_is_l: bool
    dirn: float
    chest: tuple
    cos_t: float
    sin_t: float


def solve(p: Pose, dims: dict) -> Joints:
    """dims: leg (бедро+голень), thigh, shin, torso, sh_w, hip_w, upper, fore, head_r, neck."""
    th = p.turn
    c, s = math.cos(th), math.sin(th)
    dirn = 1.0 if th >= 0 else -1.0
    # дыхание приподнимает плечи
    br = math.sin(TAU * p.breathe)
    hip_y = -(dims["thigh"] + dims["shin"] + dims["ankle"]) + p.bob
    hip = (0.0, hip_y)
    lean = p.lean
    torso = dims["torso"] * (1 + 0.012 * br)
    neck = (hip[0] + math.sin(lean) * torso * dirn, hip_y - math.cos(lean) * torso)
    head = (neck[0] + math.sin(lean * 1.3) * dims["neck"] * dirn,
            neck[1] - dims["neck"] - dims["head_r"] * 0.85)
    # плечи в 3D: x = ±w*cos, z = ±w*sin. Правая рука персонажа (экранная левая) — ближняя при th>0
    shw = dims["sh_w"]
    sh_y = neck[1] + dims["sh_drop"] - 1.6 * br
    shl = (neck[0] - shw * c, sh_y)   # экранная левая
    shr = (neck[0] + shw * c, sh_y)
    near_is_l = th >= 0
    hw = dims["hip_w"]
    hpl = (hip[0] - hw * c, hip_y)
    hpr = (hip[0] + hw * c, hip_y)

    def arm(sh, ang, target, sign_side):
        u, f = dims["upper"], dims["fore"]
        if target is not None:
            el, wr = ik2(sh[0], sh[1], target[0], target[1], u, f, bend=-dirn)
            return el, wr
        a1, a2 = ang
        # 0 вниз, + вперёд по dirn; лёгкое отведение от корпуса
        spread = 0.24 * sign_side * (0.35 + 0.65 * c)
        ex = sh[0] + math.sin(a1 * dirn * max(abs(s), 0.35) + spread) * u
        ey = sh[1] + math.cos(a1) * u
        a = a1 + a2
        wx = ex + math.sin(a * dirn * max(abs(s), 0.35) + spread * 0.6) * f
        wy = ey + math.cos(a) * f
        return (ex, ey), (wx, wy)

    el_l, wr_l = arm(shl, p.arm_l, p.hand_l_target, -1)
    el_r, wr_r = arm(shr, p.arm_r, p.hand_r_target, 1)

    def leg(hp, foot, ):
        tx = hp[0] + foot[0]
        ty = -dims["ankle"] - foot[1]
        kn, an = ik2(hp[0], hp[1], tx, ty, dims["thigh"], dims["shin"], bend=dirn)
        return kn, an

    kn_l, an_l = leg(hpl, p.foot_l)
    kn_r, an_r = leg(hpr, p.foot_r)

    chest = (neck[0] + dims["chest_d"] * s, neck[1] + dims["chest_y"])
    if near_is_l:
        return Joints(hip, neck, head, shl, shr, el_l, el_r, wr_l, wr_r, hpl, hpr, kn_l, kn_r, an_l, an_r,
                      p.toe_l, p.toe_r, p.hand_l, p.hand_r, True, dirn, chest, c, s)
    return Joints(hip, neck, head, shr, shl, el_r, el_l, wr_r, wr_l, hpr, hpl, kn_r, kn_l, an_r, an_l,
                  p.toe_r, p.toe_l, p.hand_r, p.hand_l, False, dirn, chest, c, s)


def tail_points(ax, ay, length, n, t, base_ang, wind, speed, seed, stiff=0.6, wave=0.35, freq=1.6):
    """Точки «хвоста» (шарф, коса, прядь): угол растёт к концу, волна бежит вдоль."""
    pts = [(ax, ay)]
    x, y = ax, ay
    seg = length / (n - 1)
    gust = 0.5 + 0.5 * fbm1(t * 0.7, seed + 99)
    for i in range(1, n):
        u = i / (n - 1)
        flow = clamp(-speed * 0.004 + wind * (0.6 + 0.8 * gust), -1.4, 1.4)
        ang = base_ang + flow * (1 - stiff) * u * 1.2 + wave * u * math.sin(TAU * freq * t - u * 4.0 + seed) \
            + 0.15 * u * fbm1(t * 2.1 + u * 2, seed + 7)
        x += math.sin(ang) * seg
        y += math.cos(ang) * seg
        pts.append((x, y))
    return pts


def run(p: Pose, dist: float, stride: float = 165.0, lift: float = 46.0, dirn: float = 1.0, weight: float = 1.0):
    """Бег: фаза полёта, сильный наклон вперёд, руки работают согнутыми в локтях."""
    D = stride * 2.0
    ph = (dist / D) % 1.0
    stance = 0.36
    reach = D * stance / 2

    def foot(q):
        q %= 1.0
        if q < stance:
            rel = reach - (q / stance) * 2 * reach
            up = 0.0
            toe = 0.6 * max(0.0, (q - stance * 0.6) / (stance * 0.4))
        else:
            s = (q - stance) / (1 - stance)
            e = ease_io(s)
            rel = -reach * 1.3 + e * (reach * 2.3)
            up = lift * math.sin(math.pi * min(1.0, s * 1.1)) ** 0.9 + 18 * math.sin(math.pi * s) ** 4
            toe = 0.7 * (1 - s) - 0.35 * math.sin(math.pi * s)
        return rel * dirn, up, toe

    fl = foot(ph)
    fr = foot(ph + 0.5)
    p.foot_l = (fl[0] - 6 * dirn, fl[1])
    p.foot_r = (fr[0] + 6 * dirn, fr[1])
    p.toe_l, p.toe_r = fl[2], fr[2]
    p.bob = (-10 * abs(math.sin(TAU * ph)) + 6) * weight
    sw = math.sin(TAU * ph)
    p.arm_l = (0.75 * sw + 0.15, 1.35 - 0.3 * sw)
    p.arm_r = (-0.75 * sw + 0.15, 1.35 + 0.3 * sw)
    p.lean = 0.24 * weight
    return ph
