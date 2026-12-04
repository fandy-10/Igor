"""
Скелетная анимация персонажей (вид сбоку).

Каждый персонаж — скелет: таз (корень), туловище, шея, голова, руки (плечо-локоть-кисть)
и ноги (бедро-колено-стопа). Позы задают положение таза, наклон туловища, поворот головы
и цели для кистей и стоп; локти и колени считаются обратной кинематикой (IK).
Позы плавно перетекают одна в другую; походка на цыпочках считается по пройденному пути,
поэтому стопы не «скользят» по полу.

Локальные координаты персонажа: смотрит в +x, y вниз; dir=-1 — отражение (смотрит влево).
"""
from __future__ import annotations

import math

from face import blink, draw_brow, draw_drop, draw_eye, draw_hand, draw_mouth, draw_pin  # noqa: F401
import face
from gfx import *  # noqa: F401,F403

FLOOR = 1000.0
KEYS = ("x", "y", "dir", "th", "hr", "ht", "nhx", "nhy", "fhx", "fhy", "nfx", "nfy", "ffx", "ffy", "nfa", "ffa")


def rad(d):
    return d * math.pi / 180


def ik(root, target, l1, l2, bend):
    """Двухзвенная IK. bend=+1: сустав по «левую руку» от вектора (колено вперёд), -1 — наоборот."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d0 = math.hypot(dx, dy) or 1e-3
    ux, uy = dx / d0, dy / d0
    d = min(max(d0, abs(l1 - l2) + 1), l1 + l2 - 0.5)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    px, py = uy, -ux
    joint = (root[0] + ux * a + px * h * bend, root[1] + uy * a + py * h * bend)
    end = (root[0] + ux * d, root[1] + uy * d)
    return joint, end


def P(**kw):
    p = dict(x=0.0, y=0.0, dir=1.0, th=0.0, hr=0.0, ht=1.0, nhx=20.0, nhy=110.0, fhx=10.0, fhy=110.0,
             nfx=8.0, nfy=180.0, ffx=-8.0, ffy=180.0, nfa=0.0, ffa=0.0)
    p.update({k: float(v) for k, v in kw.items()})
    return p


def blend(a, b, k):
    return {key: a[key] + (b[key] - a[key]) * k for key in KEYS}


# --------------------------------------------------------------------------- #
# Позы мужа
# --------------------------------------------------------------------------- #
WALK_X0, WALK_X1, WALK_DUR = 1065.0, 470.0, 3.3
STRIDE = 100.0


def walk_feet(d, k):
    u = (d / (2 * STRIDE) + k * 0.5) % 1
    if u < 0.5:
        return STRIDE / 2 - STRIDE * (u / 0.5), 182.0, 42.0
    v = (u - 0.5) / 0.5
    return -STRIDE / 2 + STRIDE * v, 182.0 - 58 * math.sin(math.pi * v), 42 + 25 * math.sin(math.pi * v)


def husband_pose(name, lt):
    s = math.sin
    if name in ("bed_sleep", "bed_awake"):
        br = 1.5 * s(lt * 1.6)
        return P(x=1300, y=815, dir=-1, th=-80 + br, hr=-62, nhx=60, nhy=-46 - br * 2, fhx=50, fhy=-40,
                 nfx=176, nfy=10, ffx=172, ffy=2, nfa=-80, ffa=-80)
    if name == "bed_sit":
        return P(x=1085, y=868, dir=-1, th=12, hr=4, nhx=52, nhy=108, fhx=44, fhy=104,
                 nfx=96, nfy=124, ffx=82, ffy=126, nfa=0, ffa=0)
    if name == "sneak_walk":
        k = min(1.0, max(0.0, lt / WALK_DUR))
        e = k * k * (3 - 2 * k)
        x = WALK_X0 + (WALK_X1 - WALK_X0) * e
        d = abs(x - WALK_X0)
        ph = 2 * math.pi * d / (2 * STRIDE)
        nf, ff = walk_feet(d, 0), walk_feet(d, 1)
        return P(x=x, y=816 - 7 * abs(s(ph)), dir=-1, th=20 + 3 * s(ph), hr=6 * s(ph * 0.5),
                 nhx=40 + 10 * s(ph), nhy=26 - 8 * math.cos(ph), fhx=30 - 10 * s(ph), fhy=24,
                 nfx=nf[0], nfy=nf[1], ffx=ff[0], ffy=ff[1], nfa=nf[2], ffa=ff[2])
    if name == "sneak_stand":
        return P(x=WALK_X1, y=814, dir=-1, th=14, hr=8, nhx=44, nhy=-50, fhx=30, fhy=30,
                 nfx=10, nfy=182, ffx=-10, ffy=182, nfa=40, ffa=40)
    if name == "turn":
        return P(x=WALK_X1, y=816, dir=1, th=10, hr=-6, ht=-1, nhx=-46, nhy=118, fhx=18, fhy=112,
                 nfx=8, nfy=182, ffx=-10, ffy=182, nfa=30, ffa=30)
    if name in ("fours", "fours_aim"):
        w = s(lt * 10) if name == "fours_aim" else 0.0
        br = s(lt * 1.7) * 1.5
        return P(x=322 + 5 * w, y=716 + br, dir=1, th=100 + 3 * w, hr=14, ht=-1, nhx=22, nhy=68, fhx=40, fhy=66,
                 nfx=-44, nfy=88, ffx=-30, ffy=90, nfa=172, ffa=172)
    if name == "floor":
        return P(x=575, y=968, dir=-1, th=-24, hr=-12, nhx=-44, nhy=138, fhx=-24, fhy=140,
                 nfx=150, nfy=18, ffx=136, ffy=24, nfa=-70, ffa=-70)
    if name == "stand_tired":
        sway = s(lt * 1.3) * 2
        return P(x=560, y=820, dir=-1, th=20 + sway, hr=18, nhx=14, nhy=132, fhx=2, fhy=130,
                 nfx=10, nfy=180, ffx=-12, ffy=180)
    if name == "chair":
        return P(x=565, y=842, dir=-1, th=-10 + s(lt * 1.4), hr=-4, nhx=80, nhy=58, fhx=70, fhy=70,
                 nfx=96, nfy=150, ffx=84, ffy=152)
    raise KeyError(f"Неизвестная поза мужа: {name}")


H_BED_POSES = ("bed_sleep", "bed_awake")
# дополнительная «дуга» таза при переходе (прыжок на кровать, падение)
ARC = {("turn", "fours"): 90.0, ("fours", "floor"): 70.0, ("sneak_stand", "turn"): 10.0,
       ("bed_sit", "sneak_walk"): 12.0, ("stand_tired", "turn"): 10.0, ("bed_awake", "bed_sit"): 20.0,
       ("fours", "sneak_stand"): 60.0}
# время перехода между позами (с)
POSE_TR = {("bed_awake", "bed_sit"): 0.6, ("bed_sit", "sneak_walk"): 0.35, ("turn", "fours"): 0.55,
           ("fours", "floor"): 0.45, ("fours", "sneak_stand"): 0.4, ("stand_tired", "turn"): 0.5,
           ("fours", "love"): 0.6}


def pkey(name):
    """fours_aim и fours — одна поза для таблиц переходов."""
    return "fours" if name == "fours_aim" else name


# --------------------------------------------------------------------------- #
# Позы жены
# --------------------------------------------------------------------------- #
W_HIP = (385.0, 812.0)


def wife_pose(name, lt):
    s = math.sin
    x, y = W_HIP
    if name == "lie":
        br = 1.2 * s(lt * 1.5)
        return P(x=x, y=y, dir=1, th=-74 + br, hr=-46, nhx=90, nhy=22, fhx=70, fhy=30,
                 nfx=165, nfy=8, ffx=160, ffy=14, nfa=-80, ffa=-80)
    if name == "sit":
        return P(x=x, y=y, dir=1, th=-4, hr=-4, nhx=80, nhy=104, fhx=64, fhy=108, nfx=160, nfy=6, ffx=150, ffy=10)
    if name == "scream_sit":
        sh = s(lt * 40) * 2
        return P(x=x, y=y - 4, dir=1, th=-2 + sh, hr=sh, nhx=-36, nhy=-58, fhx=56, fhy=-58,
                 nfx=160, nfy=6, ffx=150, ffy=10)
    if name == "angry_sit":
        sh = s(lt * 9) * 6
        return P(x=x, y=y, dir=1, th=-6, hr=-3, nhx=40 + sh, nhy=-30, fhx=-30 - sh, fhy=-26,
                 nfx=160, nfy=6, ffx=150, ffy=10)
    if name == "throw":
        k = min(1.0, max(0.0, lt / 0.32))
        e = k * k * (3 - 2 * k)
        return P(x=x, y=y, dir=1, th=-14 + 18 * e, hr=-6 + 8 * e, nhx=-55 + 165 * e, nhy=-100 + 90 * e,
                 fhx=50, fhy=60, nfx=160, nfy=6, ffx=150, ffy=10)
    if name == "prop":
        return P(x=x, y=y, dir=1, th=-48, hr=-30, nhx=48, nhy=70, fhx=10, fhy=40, nfx=165, nfy=8, ffx=160, ffy=12)
    if name == "sniff":
        return P(x=x, y=y, dir=1, th=-42, hr=-24, nhx=-22 + 16 * s(lt * 7), nhy=-44 + 9 * math.cos(lt * 7),
                 fhx=50, fhy=60, nfx=165, nfy=8, ffx=160, ffy=12)
    if name == "beg":
        tr = s(lt * 22) * 2
        return P(x=x, y=y, dir=1, th=-6, hr=-8, nhx=12 + tr, nhy=-34, fhx=24 + tr, fhy=-34,
                 nfx=160, nfy=6, ffx=150, ffy=10)
    if name == "ecstasy":
        bob = s(lt * 2.4)
        return P(x=x, y=y - 18 - 10 * bob, dir=1, th=-8 + 3 * bob, hr=10 * s(lt * 1.2), nhx=-70, nhy=-92,
                 fhx=66, fhy=-100, nfx=160, nfy=-4, ffx=150, ffy=0)
    if name == "love":
        return P(x=x, y=y, dir=1, th=-5, hr=6, nhx=30, nhy=22, fhx=44, fhy=26, nfx=160, nfy=6, ffx=150, ffy=10)
    if name in ("k_stand", "k_plane"):
        if name == "k_plane":
            hx, hy = 70 + 30 * math.cos(lt * 4.5), -36 + 26 * s(lt * 4.5)
        else:
            hx, hy = 76 + 4 * s(lt * 3), -4 + 3 * s(lt * 6)
        return P(x=360, y=822, dir=1, th=4, hr=4, nhx=hx, nhy=hy, fhx=28, fhy=82,
                 nfx=10, nfy=176, ffx=-10, ffy=176)
    raise KeyError(f"Неизвестная поза жены: {name}")


# --------------------------------------------------------------------------- #
# Суставы
# --------------------------------------------------------------------------- #
class Body:
    """Размеры персонажа."""

    def __init__(self, torso, shoulder, thigh, shin, upper, fore, head_r, neck):
        self.torso, self.shoulder = torso, shoulder
        self.thigh, self.shin, self.upper, self.fore = thigh, shin, upper, fore
        self.head_r, self.neck = head_r, neck


HUSBAND = Body(torso=140, shoulder=128, thigh=92, shin=92, upper=70, fore=66, head_r=60, neck=50)
WIFE_B = Body(torso=132, shoulder=120, thigh=80, shin=80, upper=60, fore=56, head_r=66, neck=54)


def joints(p, b: Body):
    th = rad(p["th"])
    u = (math.sin(th), -math.cos(th))
    n = (-u[1], u[0])                      # «перед» тела (живот)

    def lp(a, c):
        return (u[0] * a + n[0] * c, u[1] * a + n[1] * c)

    J = {"u": u, "n": n, "lp": lp}
    J["hip"] = (0.0, 0.0)
    J["neck"] = lp(b.torso, 0)
    sh = lp(b.shoulder, 0)
    J["sh_n"], J["sh_f"] = sh, (sh[0] - 6, sh[1] - 3)
    ha = th * 0.7
    J["head"] = (J["neck"][0] + b.neck * math.sin(ha), J["neck"][1] - b.neck * math.cos(ha))
    for side, key in (("n", "sh_n"), ("f", "sh_f")):
        root = J[key]
        tgt = (root[0] + p[side + "hx"], root[1] + p[side + "hy"])
        J["el_" + side], J["wr_" + side] = ik(root, tgt, b.upper, b.fore, -1)
    for side, off in (("n", (4, 6)), ("f", (-6, 2))):
        root = (off[0] * 0.3, off[1] * 0.3)
        J["hj_" + side] = root
        tgt = (p[side + "fx"], p[side + "fy"])
        J["kn_" + side], J["an_" + side] = ik(root, tgt, b.thigh, b.shin, 1)
    J["butt"] = lp(-6, -30)
    return J


def to_world(p, pt):
    sgn = 1.0 if p["dir"] >= 0 else -1.0
    return (p["x"] + sgn * pt[0], p["y"] + pt[1])


def head_point(p, J, local):
    """Точка в системе головы (с поворотом hr и разворотом ht) -> мировые координаты."""
    a = rad(p["hr"])
    hx = local[0] * (1 if p["ht"] >= 0 else -1)
    x = J["head"][0] + hx * math.cos(a) - local[1] * math.sin(a)
    y = J["head"][1] + hx * math.sin(a) + local[1] * math.cos(a)
    return to_world(p, (x, y))


# --------------------------------------------------------------------------- #
# Рисование частей тела
# --------------------------------------------------------------------------- #
def limb(cr, a, b, w, col, outline=INK):
    cr.move_to(*a)
    cr.line_to(*b)
    stroke(cr, outline, w + 7)
    cr.move_to(*a)
    cr.line_to(*b)
    stroke(cr, col, w)


def limb_stripes(cr, a, b, w, col):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d, dx / d
    for o in (-w * 0.28, w * 0.28):
        cr.move_to(a[0] + nx * o, a[1] + ny * o)
        cr.line_to(b[0] + nx * o, b[1] + ny * o)
    stroke(cr, col, 3.2)


def foot(cr, an, ang, length, col, h=22):
    cr.save()
    cr.translate(*an)
    cr.rotate(rad(ang))
    rrect(cr, -12, -h / 2, length + 12, h, h / 2)
    paint(cr, col, INK, 3.5)
    cr.move_to(length - 8, -h / 2 + 4)
    cr.line_to(length - 8, h / 2 - 4)
    stroke(cr, alpha(INK, 0.35), 2)
    cr.restore()


def hand_at(cr, el, wr, col, s=1.0):
    ang = math.atan2(wr[1] - el[1], wr[0] - el[0])
    hx, hy = wr[0] + math.cos(ang) * 10 * s, wr[1] + math.sin(ang) * 10 * s
    draw_hand(cr, hx, hy, s, ang + math.pi / 2, col)
    return hx, hy


def shade(c, k=0.82):
    return (c[0] * k, c[1] * k, c[2] * k, c[3])


# --------------------------------------------------------------------------- #
# Выражения лиц
# --------------------------------------------------------------------------- #
WIFE = {
    "sleep": dict(eyes="closed", brows=0.0, mouth="sleep", zzz=1),
    "sleep_smell": dict(eyes="squeeze", brows=-0.6, mouth="wavy", green=0.45, flare=0.6, stink=1),
    "shock": dict(eyes="wide", brows=1.0, mouth="o", green=0.35, sweat=1, frizz=0.6),
    "scream": dict(eyes="xx", brows=-1.0, mouth="scream", green=0.2, frizz=1.0),
    "angry": dict(eyes="angry", brows=-1.0, mouth="grit", red=0.35, vein=1),
    "smug": dict(eyes="closed", brows=0.5, mouth="smug"),
    "cough": dict(eyes="squeeze", brows=-0.4, mouth="cough", green=0.55, tears=1, stink=1),
    "sniff": dict(eyes="closed", brows=-0.3, mouth="flat", flare=1.0),
    "curious": dict(eyes="open", look=(-0.6, -0.7), brows=0.5, asym=1.0, mouth="hmm"),
    "smack": dict(eyes="happy", brows=0.6, mouth="smack", blush=0.55),
    "wait": dict(eyes="open", look=(1.0, 0.0), brows=0.1, mouth="flat", bags=1),
    "idea": dict(eyes="open", look=(0.0, -1.0), brows=0.8, mouth="grin"),
    "fakesleep": dict(eyes="peek", look=(1.0, 0.2), brows=0.3, mouth="sleep_big", zzz=2),
    "secret_sniff": dict(eyes="peek", look=(1.0, 0.0), brows=0.6, mouth="smile", flare=1.0, blush=0.5),
    "secret_smack": dict(eyes="peek", look=(1.0, 0.0), brows=0.6, mouth="smack", blush=0.6),
    "taste": dict(eyes="happy", brows=0.7, mouth="o_small", flare=0.8, blush=0.55),
    "bliss": dict(eyes="happy", brows=0.6, mouth="cat", blush=0.85, sparkle=1),
    "feed": dict(eyes="sparkle", look=(1.0, 0.1), brows=0.5, mouth="bigsmile", blush=0.4),
    "beg": dict(eyes="puppy", look=(0.7, -0.1), brows=0.4, worry=1.0, mouth="pout", blush=0.5),
    "ecstasy": dict(eyes="heart", brows=0.8, mouth="bigsmile", blush=1.0, frizz=0.4, sparkle=1),
    "love": dict(eyes="happy", brows=0.6, mouth="smile", blush=0.8, sparkle=1),
}

HUSB = {
    "sleep": dict(eyes="closed", mouth="snore", zzz=1),
    "awake": dict(eyes="open", look=(0.3, -0.3), mouth="flat"),
    "sneak": dict(eyes="sly", look=(1.0, 0.0), brows=0.5, asym=1.0, mouth="sly"),
    "innocent": dict(eyes="open", look=(0.6, -1.0), brows=0.8, mouth="whistle", notes=1),
    "dizzy": dict(eyes="spiral", mouth="wavy", stars=1),
    "strain": dict(eyes="squeeze", brows=-1.0, mouth="grit", red=0.6, sweat=1),
    "shocked": dict(eyes="wide", look=(1.0, 0.0), brows=1.0, mouth="o"),
    "scared": dict(eyes="wide", look=(1.0, 0.0), brows=0.6, worry=1.0, mouth="wobble", sweat=1),
    "stuffed": dict(eyes="half", look=(0.8, 0.2), brows=0.0, mouth="puff", cheeks=1),
    "exhausted": dict(eyes="half", look=(0.5, 0.3), brows=0.0, worry=0.6, mouth="down", bags=1, sweat=1),
}


# --------------------------------------------------------------------------- #
# Муж
# --------------------------------------------------------------------------- #
def draw_husband(cr, p, ex, talk, t, belly=0.0, jig=0.0, part="all"):
    b = HUSBAND
    J = joints(p, b)
    lp = J["lp"]
    bp = max(0.0, belly)
    bn = max(0.0, -belly)
    cr.save()
    cr.translate(p["x"], p["y"])
    sx = math.copysign(max(0.14, abs(p["dir"])), p["dir"] if p["dir"] != 0 else 1)
    cr.scale(sx, 1)
    far_pj = shade(PJ)

    if part != "over":
        # дальняя нога
        limb(cr, J["hj_f"], J["kn_f"], 32, far_pj)
        limb(cr, J["kn_f"], J["an_f"], 27, far_pj)
        foot(cr, J["an_f"], p["ffa"], 40, shade(hexc("#e2ddd4")))
        # дальняя рука
        limb(cr, J["sh_f"], J["el_f"], 22, far_pj)
        limb(cr, J["el_f"], J["wr_f"], 19, far_pj)
        hand_at(cr, J["el_f"], J["wr_f"], shade(SKIN_H))

        # таз и ягодицы
        jk = 1 + 0.08 * jig * math.sin(t * 44)
        bt = J["butt"]
        bt = (bt[0] - 5 * jig * math.sin(t * 37), bt[1])

        def pants():
            ell(cr, bt[0], bt[1], 50 * jk, 48 * jk)
            ell(cr, 0, 0, 52, 44, rad(p["th"]))
        pants()
        stroke(cr, INK, 9)
        pants()
        setc(cr, PJ)
        cr.fill()
        cr.save()
        pants()
        cr.clip()
        for i in range(-6, 7):
            a, c = lp(-70, i * 17), lp(60, i * 17)
            cr.move_to(*a)
            cr.line_to(*c)
        stroke(cr, PJ2, 6)
        # блик на ягодице
        ell(cr, bt[0] - J["n"][0] * 18 - J["u"][0] * 14, bt[1] - J["n"][1] * 18 - J["u"][1] * 14, 14, 8,
            math.atan2(J["u"][1], J["u"][0]))
        setc(cr, alpha(WHITE, 0.35))
        cr.fill()
        cr.restore()

        # рубашка
        bulge = 58 + 44 * bp - 22 * bn

        def shirt():
            cr.new_path()
            cr.move_to(*lp(14, -42))
            cr.curve_to(*lp(60, -50), *lp(110, -42), *lp(128, -32))
            cr.curve_to(*lp(152, -26), *lp(152, 26), *lp(128, 32))
            cr.curve_to(*lp(104, bulge - 6), *lp(46, bulge + 10), *lp(14, 46 + 10 * bp))
            cr.curve_to(*lp(4, 20), *lp(4, -20), *lp(14, -42))
            cr.close_path()
        shirt()
        paint(cr, PJ, INK, 4.5)
        cr.save()
        shirt()
        cr.clip()
        for i in range(-5, 9):
            a, c = lp(-20, i * 16), lp(180, i * 16)
            cr.move_to(*a)
            cr.line_to(*c)
        stroke(cr, PJ2, 6)
        cr.restore()
        shirt()
        paint(cr, None, INK, 4.5)
        # пуговицы и воротник
        for a in (44, 74, 104):
            c = lp(a, (bulge - 10) * math.sin(math.pi * a / 140) * 0.9 + 8)
            ell(cr, c[0], c[1], 5, 5)
            paint(cr, WHITE, INK, 2.2)
        cr.move_to(*lp(132, -14))
        cr.line_to(*lp(112, 14))
        cr.line_to(*lp(132, 30))
        stroke(cr, INK, 3.5)

        # ближняя нога
        limb(cr, J["hj_n"], J["kn_n"], 34, PJ)
        limb_stripes(cr, J["hj_n"], J["kn_n"], 34, PJ2)
        limb(cr, J["kn_n"], J["an_n"], 29, PJ)
        limb_stripes(cr, J["kn_n"], J["an_n"], 29, PJ2)
        ell(cr, J["kn_n"][0], J["kn_n"][1], 3, 3)
        setc(cr, alpha(INK, 0.5))
        cr.fill()
        foot(cr, J["an_n"], p["nfa"], 42, hexc("#e2ddd4"))

    if part != "under":
        # шея и голова
        limb(cr, J["neck"], J["head"], 24, SKIN_H)
        cr.save()
        cr.translate(*J["head"])
        cr.rotate(rad(p["hr"]))
        cr.scale(math.copysign(max(0.14, abs(p["ht"])), p["ht"] if p["ht"] != 0 else 1), 1)
        husband_head(cr, ex, talk, t)
        cr.restore()

        # ближняя рука
        limb(cr, J["sh_n"], J["el_n"], 25, PJ)
        limb_stripes(cr, J["sh_n"], J["el_n"], 25, PJ2)
        limb(cr, J["el_n"], J["wr_n"], 21, PJ)
        hand_at(cr, J["el_n"], J["wr_n"], SKIN_H, 1.05)
    cr.restore()
    return J


def husband_head(cr, ex, talk, t):
    cheeks = ex.get("cheeks", 0)
    # волосы на затылке
    ell(cr, -30, 8, 36, 42)
    paint(cr, hexc("#4a3022"), INK, 4)
    ell(cr, 0, 0, 58, 60)
    paint(cr, SKIN_H, INK, 4.5)
    cr.save()
    ell(cr, 0, 0, 56, 58)
    cr.clip()
    rd = ex.get("red", 0)
    if rd:
        setc(cr, hexc("#ff3b3b", rd * 0.5))
        cr.paint()
    ell(cr, -44, 6, 22, 40)
    setc(cr, hexc("#4a3022"))
    cr.fill()
    for i in range(34):
        x = -2 + 58 * hrand(i, 9)
        y = 16 + 34 * hrand(i, 10)
        if (x / 58) ** 2 + (y / 60) ** 2 < 0.92:
            ell(cr, x, y, 1.5, 1.5)
            setc(cr, hexc("#7d5d4e", 0.8))
            cr.fill()
    cr.restore()
    # ухо
    ell(cr, -20, 6, 12, 15)
    paint(cr, SKIN_H, INK, 3.4)
    cr.new_path()
    cr.arc(-20, 6, 6, -1.6, 1.6)
    stroke(cr, alpha(INK, 0.6), 2.2)
    # лысина
    ell(cr, -4, -38, 16, 8, -0.3)
    setc(cr, alpha(WHITE, 0.55))
    cr.fill()
    if cheeks:
        ell(cr, 30, 24, 22, 18)
        paint(cr, alpha(SKIN_H, 1), INK, 3)
        ell(cr, 30, 24, 14, 9)
        setc(cr, alpha(BLUSH, 0.45))
        cr.fill()
    if ex.get("bags"):
        for x in (4, 30):
            cr.new_path()
            cr.arc(x, -2, 10, 0.15 * math.pi, 0.85 * math.pi)
            stroke(cr, hexc("#9c6b74"), 2.6)
    face.f_lid_color[0] = SKIN_H
    look = ex.get("look", (0.0, 0.0))
    draw_eye(cr, ex["eyes"], 4, -14, 0.8, look, t, -1, seed=2.1)
    draw_eye(cr, ex["eyes"], 30, -12, 1.0, look, t, 1, seed=2.1)
    draw_brow(cr, 4, -38, 0.85, ex.get("brows", 0), -1, ex.get("worry", 0), 6.5, hexc("#3c2418"), ex.get("asym", 0))
    draw_brow(cr, 31, -37, 1.0, ex.get("brows", 0), 1, ex.get("worry", 0), 6.5, hexc("#3c2418"), ex.get("asym", 0))
    draw_mouth(cr, ex["mouth"], 38, 44, 0.9, talk, t)
    # нос-картошка
    ell(cr, 56, 10, 17, 15)
    paint(cr, hexc("#f29a86"), INK, 3.5)
    ell(cr, 51, 5, 4, 3)
    setc(cr, alpha(WHITE, 0.7))
    cr.fill()
    # усы
    cr.move_to(18, 32)
    cr.curve_to(26, 22, 48, 20, 66, 26)
    cr.curve_to(70, 34 + talk * 3, 60, 40, 48, 36)
    cr.curve_to(40, 40, 28, 40, 18, 32)
    cr.close_path()
    paint(cr, hexc("#4a3022"), INK, 3)
    if ex.get("sweat"):
        draw_drop(cr, -52, -30 + (t * 18) % 18, 1.0)


# --------------------------------------------------------------------------- #
# Жена
# --------------------------------------------------------------------------- #
def draw_wife(cr, p, ex, talk, t, extras, legs=True, props=None, part="all"):
    """extras: pin, drool, blow, since(выражения). props: 'spoon' | 'pot' (кухня), 'pillow' (в руке)."""
    b = WIFE_B
    J = joints(p, b)
    lp = J["lp"]
    props = props or ""
    cr.save()
    cr.translate(p["x"], p["y"])
    cr.scale(1 if p["dir"] >= 0 else -1, 1)
    far_g = shade(GOWN)
    if part != "over":
        if legs:
            for side, col in (("f", shade(SKIN_W)), ("n", SKIN_W)):
                limb(cr, J["hj_" + side], J["kn_" + side], 20, col)
                limb(cr, J["kn_" + side], J["an_" + side], 17, col)
                foot(cr, J["an_" + side], p[side + "fa"], 32, CURLER if side == "n" else shade(CURLER), 18)
            # подол ночнушки
            kn = J["kn_n"]
            cr.move_to(*lp(10, -44))
            cr.line_to(kn[0] - 40, kn[1] + 12)
            cr.line_to(kn[0] + 40, kn[1] + 12)
            cr.line_to(*lp(10, 44))
            cr.close_path()
            paint(cr, GOWN, INK, 4)
            for k in (-20, 0, 20):
                cr.move_to(*lp(0, k * 0.6))
                cr.line_to(kn[0] + k, kn[1] + 8)
            stroke(cr, hexc("#e88aa8"), 2.5)
        # дальняя рука
        limb(cr, J["sh_f"], J["el_f"], 18, far_g)
        limb(cr, J["el_f"], J["wr_f"], 14, shade(SKIN_W))
        fh = hand_at(cr, J["el_f"], J["wr_f"], shade(SKIN_W), 0.9)
        if "pot" in props:
            cr.save()
            cr.translate(fh[0] + 10, fh[1] + 6)
            rrect(cr, -36, -26, 72, 52, 12)
            paint(cr, hexc("#8a95a8"), INK, 4)
            ell(cr, 0, -26, 36, 9)
            paint(cr, hexc("#9b4524"), INK, 3)
            for i in range(5):
                ell(cr, -20 + i * 10, -27 + (i % 2) * 3, 5, 3)
                paint(cr, hexc("#6e2a17"), None, 0)
            cr.restore()
        # туловище (ночнушка)
        cr.new_path()
        cr.move_to(*lp(0, -40))
        cr.curve_to(*lp(60, -46), *lp(110, -36), *lp(124, -28))
        cr.curve_to(*lp(140, -18), *lp(140, 18), *lp(124, 28))
        cr.curve_to(*lp(100, 44), *lp(50, 44), *lp(0, 42))
        cr.curve_to(*lp(-14, 20), *lp(-14, -20), *lp(0, -40))
        cr.close_path()
        paint(cr, GOWN, INK, 4.5)
        for k in (-16, 16):
            cr.move_to(*lp(118, k))
            cr.line_to(*lp(20, k * 1.6))
        stroke(cr, hexc("#ffd1e0"), 4)
        cr.move_to(*lp(126, -14))
        cr.curve_to(*lp(112, -6), *lp(112, 6), *lp(126, 14))
        paint(cr, SKIN_W, INK, 3)
    if part != "under":
        # шея и голова
        limb(cr, J["neck"], J["head"], 22, SKIN_W)
        cr.save()
        cr.translate(*J["head"])
        cr.rotate(rad(p["hr"]))
        wife_head(cr, ex, talk, t, extras)
        cr.restore()
        # ближняя рука
        limb(cr, J["sh_n"], J["el_n"], 20, GOWN)
        limb(cr, J["el_n"], J["wr_n"], 15, SKIN_W)
        nh = hand_at(cr, J["el_n"], J["wr_n"], SKIN_W, 0.95)
        if "spoon" in props:
            cr.move_to(nh[0] - 8, nh[1] + 4)
            cr.line_to(nh[0] + 48, nh[1] - 6)
            stroke(cr, hexc("#c7ccd6"), 7)
            ell(cr, nh[0] + 60, nh[1] - 8, 15, 10, -0.15)
            paint(cr, hexc("#c7ccd6"), INK, 3)
            for i in range(3):
                ell(cr, nh[0] + 54 + i * 6, nh[1] - 10 + (i % 2) * 4, 5, 3.5, 0.4)
                paint(cr, hexc("#7a2e1a"), INK, 1.2)
            draw_hand(cr, nh[0], nh[1], 0.95, 1.2, SKIN_W)
        if "pillow" in props:
            cr.save()
            cr.translate(nh[0], nh[1] - 30)
            cr.rotate(-0.4)
            rrect(cr, -70, -44, 140, 88, 32)
            paint(cr, hexc("#fbe9f2"), INK, 4)
            cr.restore()
            draw_hand(cr, nh[0], nh[1], 0.95, 0, SKIN_W)
    cr.restore()
    return J


def wife_head(cr, ex, talk, t, extras):
    since = extras.get("since", 0.0)
    frizz = max(ex.get("frizz", 0), extras.get("blow", 0.0))
    curls = []
    for i in range(14):
        a = i / 14 * TAU + 0.1
        r = 80 + 8 * hrand(i, 2) + frizz * 14 * hrand(i, 3 + int(t * 8) % 3)
        rr = 40 + 6 * hrand(i, 1) + frizz * 6
        curls.append((math.cos(a) * r, math.sin(a) * r * 0.92 - 4, rr))
    for x, y, r in curls:
        ell(cr, x, y, r, r)
        stroke(cr, INK, 9)
    for x, y, r in curls:
        ell(cr, x, y, r, r)
        setc(cr, HAIR_W)
        cr.fill()
    for i, (x, y, r) in enumerate(curls):
        cr.new_path()
        cr.arc(x, y, r * 0.55, 0.9 * math.pi + i, 1.9 * math.pi + i)
        stroke(cr, HAIR_W2, 5)
    if frizz > 0.3:
        for i in range(10):
            a = i / 10 * TAU
            r0 = 112
            cr.move_to(math.cos(a) * r0, math.sin(a) * r0)
            cr.line_to(math.cos(a + 0.1) * (r0 + 22 * frizz), math.sin(a + 0.1) * (r0 + 22 * frizz))
            stroke(cr, INK, 3)
    for i, a in enumerate((-2.55, -2.0, -1.45, -0.9)):
        r = 98 + frizz * 10
        cr.save()
        cr.translate(math.cos(a) * r, math.sin(a) * r)
        cr.rotate(a + math.pi / 2 + frizz * 0.4 * math.sin(t * 20 + i))
        rrect(cr, -24, -13, 48, 26, 12)
        paint(cr, CURLER, INK, 3.5)
        for k in (-12, 0, 12):
            cr.move_to(k, -11)
            cr.line_to(k, 11)
            stroke(cr, hexc("#ffc2dc"), 3)
        cr.restore()
    # лицо
    ell(cr, 0, 0, 66, 68)
    paint(cr, SKIN_W, INK, 4.5)
    cr.save()
    ell(cr, 0, 0, 64, 66)
    cr.clip()
    g = max(ex.get("green", 0) * ease(since / 0.6), 0)
    if g:
        setc(cr, hexc("#8fd14f", g * 0.55))
        cr.paint()
    rd = ex.get("red", 0)
    if rd:
        setc(cr, hexc("#ff4d4d", rd * 0.45))
        cr.paint()
    for i in range(5):
        ell(cr, -44 + i * 22, -62, 20, 18)
        setc(cr, HAIR_W)
        cr.fill_preserve()
        stroke(cr, INK, 3)
    cr.restore()
    bl = ex.get("blush", 0)
    if bl:
        for sx in (-1, 1):
            ell(cr, sx * 38, 22, 15, 9)
            setc(cr, alpha(BLUSH, 0.55 * bl))
            cr.fill()
            if bl > 0.6:
                for k in range(3):
                    cr.move_to(sx * 38 - 9 + k * 7, 26)
                    cr.line_to(sx * 38 - 5 + k * 7, 18)
                    stroke(cr, alpha(hexc("#d8466c"), bl), 2)
    if ex.get("bags"):
        for sx in (-1, 1):
            cr.new_path()
            cr.arc(sx * 24, 8, 10, 0.2 * math.pi, 0.8 * math.pi)
            stroke(cr, hexc("#b98aa0"), 2.5)
    face.f_lid_color[0] = SKIN_W
    look = ex.get("look", (0.0, 0.0))
    for side in (-1, 1):
        draw_eye(cr, ex["eyes"], side * 25, -8, 1.0, look, t, side, lashes=True, seed=1.3)
        draw_brow(cr, side * 25, -34, 1.0, ex.get("brows", 0), side, ex.get("worry", 0), 3.6,
                  hexc("#a8401c"), ex.get("asym", 0))
    flare = ex.get("flare", 0)
    sn = 1 + flare * 0.18 * (0.5 + 0.5 * math.sin(t * 10))
    ell(cr, 0, 12, 9 * sn, 7 * sn)
    paint(cr, hexc("#f0ad8a"), INK, 2.6)
    for sx in (-1, 1):
        ell(cr, sx * 4 * sn, 15, 2 + 1.6 * flare, 1.6 + 1.2 * flare)
        setc(cr, INK)
        cr.fill()
    if extras.get("pin", 0) > 0.5:
        draw_pin(cr, 0, 12, 0)
    draw_mouth(cr, ex["mouth"], 0, 38, 1.0, talk, t)
    # слюна из уголка рта
    dr = extras.get("drool", 0.0)
    if dr > 0.02:
        ln = 14 + 34 * dr + 8 * math.sin(t * 3.1)
        x0, y0 = 16, 42
        cr.move_to(x0 - 3, y0)
        cr.curve_to(x0 + 2, y0 + ln * 0.4, x0 + 6, y0 + ln * 0.7, x0 + 4, y0 + ln)
        cr.line_to(x0 + 8, y0 + ln)
        cr.curve_to(x0 + 10, y0 + ln * 0.6, x0 + 6, y0 + ln * 0.3, x0 + 5, y0)
        cr.close_path()
        paint(cr, hexc("#cfeeff", 0.85), alpha(INK, 0.6), 1.8)
        r = 5 + 3 * dr
        ell(cr, x0 + 6, y0 + ln + r * 0.6, r * 0.8, r)
        paint(cr, hexc("#cfeeff", 0.9), alpha(INK, 0.6), 1.8)
        ell(cr, x0 + 4, y0 + ln + r * 0.3, 1.6, 2.2)
        setc(cr, WHITE)
        cr.fill()
    if ex.get("vein"):
        cr.save()
        cr.translate(44, -46)
        k = 1 + 0.15 * math.sin(t * 12)
        cr.scale(k, k)
        for a in range(4):
            cr.save()
            cr.rotate(a * math.pi / 2)
            cr.move_to(4, -12)
            cr.curve_to(4, -4, 4, -4, 12, -4)
            stroke(cr, RED, 4)
            cr.restore()
        cr.restore()
    if ex.get("sweat"):
        draw_drop(cr, 58, -28 + (since * 20) % 20, 1.0)
    if ex.get("tears"):
        for sx in (-1, 1):
            draw_drop(cr, sx * 40, 4 + (t * 30 + sx * 7) % 22, 0.7, hexc("#8fd8ff"))
