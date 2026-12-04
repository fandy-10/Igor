"""Скелет персонажа, позы и процедурные циклы движения (бег, прыжок, падение, разговор).

Координаты персонажа: начало — центр таза, y вниз, +x — «вперёд» (куда смотрит персонаж).
Углы конечностей отсчитываются от вертикали вниз; положительный — вперёд.
"""
from __future__ import annotations

import math

from core import add, clamp, down, fbm, lerp, norm, smooth, up, vnoise

# пропорции (единицы — пиксели при масштабе 1; рост ≈ 370)
SPINE, NECK, HEADC = 80.0, 17.0, 30.0
THIGH, SHIN, ANKLE = 98.0, 94.0, 14.0
UPPER, FORE = 64.0, 60.0

BASE = dict(
    x=0.0, y=0.0, hip_y=0.0, lean=0.0, neck=0.0, tilt=0.0, turn=1.0, breathe=0.0, squash=1.0,
    # ноги: бедро, сгиб колена (+ — голень назад), стопа
    tn=0.04, kn=0.06, fn=0.0, tf=-0.06, kf=0.05, ff=0.0,
    # руки: плечо, локоть (+ — предплечье вперёд), кисть
    un=-0.05, en=0.25, hn=0.0, uf=0.08, ef=0.3, hf=0.0,
    hand_n="relax", hand_f="relax", sh_n=0.0, sh_f=0.0,   # sh — подъём плеча
)


class Pose(dict):
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k)

    def copy(self):
        return Pose(self)


def pose(**kw) -> Pose:
    p = Pose(BASE)
    p.update(kw)
    return p


def blend(a: dict, b: dict, t: float) -> Pose:
    out = Pose(a)
    for k, v in b.items():
        if isinstance(v, (int, float)) and isinstance(a.get(k), (int, float)):
            out[k] = lerp(a[k], v, t)
        else:
            out[k] = v if t >= 0.5 else a.get(k, v)
    return out


def with_(p: dict, **kw) -> Pose:
    q = Pose(p)
    q.update(kw)
    return q


# --------------------------------------------------------------------------- #
# Суставы
# --------------------------------------------------------------------------- #
class Joints:
    def __init__(self, p: Pose):
        self.p = p
        P = (p["x"], p["y"] + p["hip_y"])
        self.P = P
        lean = p["lean"]
        br = p.get("breathe", 0.0)
        sp = up(lean, SPINE * p.get("squash", 1.0))
        self.upv = norm(sp)
        self.fwd = (-self.upv[1], self.upv[0])
        self.Ch = add(P, sp)
        self.N = add(self.Ch, up(lean + p["neck"], NECK + br * 1.5))
        self.head_ang = lean + p["neck"] + p["tilt"]
        self.Hd = add(self.N, up(lean + p["neck"] + p["tilt"] * 0.4, HEADC))
        # плечи и тазобедренные суставы
        self.Sn = self.T(6, SPINE - 7 + p.get("sh_n", 0) + br * 1.2)
        self.Sf = self.T(-13, SPINE - 4 + p.get("sh_f", 0) + br * 1.2)
        self.Hn = self.T(5, 2)
        self.Hf = self.T(-6, 4)
        # ноги
        self.Kn = add(self.Hn, down(p["tn"], THIGH))
        self.An = add(self.Kn, down(p["tn"] - p["kn"], SHIN))
        self.Kf = add(self.Hf, down(p["tf"], THIGH))
        self.Af = add(self.Kf, down(p["tf"] - p["kf"], SHIN))
        # поворот стопы на экране (0 — горизонтально носком вперёд; + — носок вниз)
        self.foot_n = -(p["tn"] - p["kn"]) + p["fn"]
        self.foot_f = -(p["tf"] - p["kf"]) + p["ff"]
        # руки
        self.En = add(self.Sn, down(p["un"], UPPER))
        self.Wn = add(self.En, down(p["un"] + p["en"], FORE))
        self.Ef = add(self.Sf, down(p["uf"], UPPER))
        self.Wf = add(self.Ef, down(p["uf"] + p["ef"], FORE))
        # поворот кисти на экране (0 — пальцы вниз)
        self.hand_n_ang = -(p["un"] + p["en"] + p["hn"])
        self.hand_f_ang = -(p["uf"] + p["ef"] + p["hf"])

    def T(self, u, v):
        """Точка в системе туловища: u — вперёд, v — вверх от таза."""
        return (self.P[0] + self.fwd[0] * u + self.upv[0] * v, self.P[1] + self.fwd[1] * u + self.upv[1] * v)

    def ground(self):
        """Самая нижняя точка подошвы (для постановки на землю)."""
        return max(self.An[1], self.Af[1]) + ANKLE + 4


# --------------------------------------------------------------------------- #
# Циклы движения
# --------------------------------------------------------------------------- #
def leg_run(ph):
    """Угол бедра и сгиб колена для фазы ph (рад)."""
    th = 0.12 + 0.78 * math.sin(ph)
    kn = 0.25 + 1.45 * max(0.0, math.cos(ph - 0.35)) ** 1.3
    ft = 0.25 * math.sin(ph + 1.2)
    return th, kn, ft


def run(t, speed=1.0, carry=False, cadence=2.6) -> Pose:
    """Бег. cadence — шагов (циклов) в секунду; carry — ближняя рука прижимает добычу к груди."""
    ph = t * cadence * math.tau
    tn, kn, fn = leg_run(ph)
    tf, kf, ff = leg_run(ph + math.pi)
    bob = 7 * math.cos(2 * ph) - 3
    p = pose(
        lean=0.28 * speed + 0.03 * math.sin(2 * ph), hip_y=bob, neck=-0.12, tilt=-0.08 + 0.03 * math.sin(2 * ph),
        tn=tn, kn=kn, fn=fn, tf=tf, kf=kf, ff=ff,
        uf=0.9 * math.sin(ph) + 0.1, ef=1.45, hf=0.2, hand_f="fist",
        un=-0.9 * math.sin(ph) + 0.1, en=1.45, hn=0.2, hand_n="fist",
    )
    if carry:
        p.update(un=-0.25 + 0.08 * math.sin(ph), en=2.15 + 0.05 * math.sin(2 * ph), hn=-0.3, hand_n="grip")
    return p


def idle(t, seed=0.0, energy=1.0) -> Pose:
    """Стоит, дышит, переносит вес."""
    br = math.sin(t * 1.7 + seed) * 0.5 + 0.5
    sway = fbm(t * 0.35, seed) * energy
    return pose(
        hip_y=1.5 * br, lean=0.02 + 0.03 * sway, neck=0.02 * vnoise(t * 0.6, seed + 2), tilt=0.04 * sway,
        breathe=br, tn=0.1 + 0.04 * sway, kn=0.08, tf=-0.12 - 0.03 * sway, kf=0.1,
        un=-0.08 - 0.03 * br, en=0.3, uf=0.1 + 0.02 * br, ef=0.35,
    )


def crouch(u=1.0) -> Pose:
    """Присед (u=1 — глубокий)."""
    return pose(hip_y=lerp(0, 62, u), lean=lerp(0.02, 0.42, u), neck=lerp(0, -0.25, u),
                tn=lerp(0.1, 1.25, u), kn=lerp(0.1, 2.1, u), fn=lerp(0, 0.85, u),
                tf=lerp(-0.1, 0.55, u), kf=lerp(0.1, 1.9, u), ff=lerp(0, 0.95, u),
                un=lerp(-0.05, 0.5, u), en=lerp(0.3, 1.0, u), uf=lerp(0.1, 0.25, u), ef=lerp(0.3, 1.1, u))


def leap(u) -> Pose:
    """Прыжок через пролёт: u 0..1 — толчок, полёт, группировка, выход на приземление."""
    if u < 0.15:   # толчок
        k = smooth(u / 0.15)
        return blend(run(0.05, carry=True), pose(lean=0.35, hip_y=-6, tn=0.95, kn=0.5, tf=-0.55, kf=0.2, ff=0.5,
                                                 un=-0.35, en=2.1, hn=-0.3, hand_n="grip", uf=-1.4, ef=0.4,
                                                 hand_f="open", neck=-0.1), k)
    if u < 0.75:   # полёт, ноги «ножницами», свободная рука вверх
        k = smooth((u - 0.15) / 0.6)
        return pose(lean=lerp(0.3, 0.05, k), hip_y=0, neck=lerp(-0.15, 0.1, k), tilt=0.1,
                    tn=lerp(1.0, 1.3, k), kn=lerp(0.6, 1.6, k), fn=0.3,
                    tf=lerp(-0.6, 0.2, k), kf=lerp(0.4, 1.9, k), ff=0.6,
                    un=-0.35, en=2.1, hn=-0.3, hand_n="grip",
                    uf=lerp(-1.7, -2.4, k), ef=lerp(0.3, 0.6, k), hand_f="open")
    k = smooth((u - 0.75) / 0.25)  # выход к приземлению
    return blend(pose(lean=0.05, tn=1.3, kn=1.6, fn=0.3, tf=0.2, kf=1.9, ff=0.6, un=-0.35, en=2.1, hn=-0.3,
                      hand_n="grip", uf=-2.4, ef=0.6, hand_f="open", neck=0.1, tilt=0.1),
                 crouch(0.8) | {"un": -0.3, "en": 2.1, "hand_n": "grip", "uf": -0.8, "ef": 0.6}, k)


def fall_back(u) -> Pose:
    """Шаг назад с края и падение спиной вниз (u 0..1); ближняя рука — салют двумя пальцами."""
    k = smooth(u)
    return pose(lean=lerp(0.0, -1.2, k), neck=lerp(0.05, 0.35, k), tilt=0.15,
                tn=lerp(0.1, 0.9, k), kn=lerp(0.1, 0.5, k), tf=lerp(-0.2, 1.4, k), kf=lerp(0.1, 1.2, k),
                un=lerp(-0.2, -2.6, smooth(u * 1.6)), en=lerp(0.4, 0.5, k), hn=0.0, hand_n="salute",
                uf=lerp(0.2, -1.3, k), ef=lerp(0.3, 0.9, k), hand_f="open", fn=0.4, ff=0.5)


def talk_arms(t, amp=1.0, seed=0.0) -> dict:
    """Жестикуляция при разговоре: дальняя рука «объясняет», ближняя на поясе/с банкой."""
    g = fbm(t * 0.9, seed + 4.0)
    h = fbm(t * 1.3, seed + 8.0)
    return dict(uf=-0.15 + 0.5 * amp * max(0.0, g + 0.2), ef=1.1 + 0.6 * amp * h, hf=0.3 * h,
                hand_f="open" if g > 0.05 else "relax")


def blink(t, seed=0.0) -> float:
    """0 — глаза открыты, 1 — закрыты. Моргание каждые 2–5 с."""
    period = 3.1 + 1.3 * math.sin(seed * 3.1)
    ph = (t + seed * 1.7) % period
    if ph < 0.13:
        return math.sin(ph / 0.13 * math.pi)
    # редкое двойное моргание
    if (int((t + seed * 1.7) / period) % 4 == 2) and 0.22 < ph < 0.33:
        return math.sin((ph - 0.22) / 0.11 * math.pi)
    return 0.0


def clamp_pose(p: Pose) -> Pose:
    p["kn"] = clamp(p["kn"], 0.0, 2.6)
    p["kf"] = clamp(p["kf"], 0.0, 2.6)
    return p
