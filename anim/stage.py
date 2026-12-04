"""Постановка: как поставить персонажа в кадр, свет-пресеты, общие фоны и эффекты кадра."""
from __future__ import annotations

import math

import skia

import cast
import rig
import sych
import world
from core import (H, P, TAU, W, Light, Rng, add, clamp, cmix, col, ellipse, fbm, glow, lerp, lin, poly, rad, smooth,
                  taper)

# --------------------------------------------------------------------------- #
# Свет
# --------------------------------------------------------------------------- #
# ночь на крышах: тёплый свет города снизу-спереди, холодный контур от короны мёртвого солнца сзади
L_ROOF = Light(key=(0.55, 0.25), key_col="#ffb877", amb="#1b1733", rim="#ffe2b8", rim_dir=(-0.75, -0.65),
               shade=0.55, rim_amt=0.95, key_amt=0.5)
# фонарь Фонарщиков спереди
L_LANTERN = Light(key=(0.8, -0.3), key_col="#ffc47a", amb="#241a2e", rim="#9fb7ff", rim_dir=(-0.8, -0.4),
                  shade=0.5, rim_amt=0.7, key_amt=0.7)
# свет банки снизу (тьма вокруг)
L_JAR = Light(key=(0.35, 0.95), key_col="#ffc070", amb="#0b0a18", rim="#6f86d6", rim_dir=(-0.9, -0.3),
              shade=0.72, rim_amt=0.55, key_amt=1.0)
# тёмный переулок (без фонаря)
L_DARK = Light(key=(0.3, -0.9), key_col="#7f8fc0", amb="#05050c", rim="#7f93d6", rim_dir=(-0.8, -0.5),
               shade=0.8, rim_amt=0.6, key_amt=0.0)
# настенный фонарь сверху-справа
L_LAMP = Light(key=(0.6, -0.8), key_col="#ffd09a", amb="#1c1424", rim="#ffbe7a", rim_dir=(0.7, -0.6),
               shade=0.6, rim_amt=0.6, key_amt=0.5)
# «глаз» солнца сверху — белое золото
L_EYE = Light(key=(0.1, -1.0), key_col="#fff1d0", amb="#1d1630", rim="#ffe9c0", rim_dir=(-0.3, -1.0),
              shade=0.5, rim_amt=1.0, key_amt=1.0)
L_FLAT = Light(shade=0.0, rim_amt=0.0, key_amt=0.0)


# --------------------------------------------------------------------------- #
# Постановка персонажей на скелете
# --------------------------------------------------------------------------- #
class Place:
    """Перевод локальных координат персонажа в экранные."""

    def __init__(self, x, y, s, facing, oy):
        self.x, self.y, self.s, self.f, self.oy = x, y, s, facing, oy

    def __call__(self, p):
        return (self.x + self.f * self.s * p[0], self.y + self.s * (p[1] - self.oy))

    def push(self, cv):
        cv.save()
        cv.translate(self.x, self.y)
        cv.scale(self.s * self.f, self.s)
        cv.translate(0, -self.oy)


def _setup(p, x, y, s, facing, ground):
    p = rig.clamp_pose(rig.Pose(p))
    j = rig.Joints(p)
    oy = j.ground() if ground else 0.0
    return j, Place(x, y, s, facing, oy)


def put_sych(cv, c_t, x, y, s, facing, p, f, L, wind=(-0.6, 0.0), speed=0.0, hold=None, pal=None, ground=True,
             detail=True, coat_len=1.0):
    """Сыч в кадре. ground=True: y — уровень земли под подошвами; False: y — таз (с учётом hip_y).
    hold — словарь сych.draw или функция(j) -> словарь. Возвращает (Joints, Place)."""
    j, pl = _setup(p, x, y, s, facing, ground)
    if callable(hold):
        hold = hold(j)
    pl.push(cv)
    Lc = L.flipped() if facing < 0 else L
    sych.draw(cv, j, f, Lc, c_t, pal=pal, wind=(wind[0] * facing, wind[1]), vel=(speed, 0.0), hold=hold,
              detail=detail, coat_len=coat_len)
    cv.restore()
    return j, pl


def put_worker(cv, t, x, y, s, facing, p, f, L, tint=(1, 1, 1), ground=True, wind=(-0.3, 0.0)):
    j, pl = _setup(p, x, y, s, facing, ground)
    pl.push(cv)
    Lc = L.flipped() if facing < 0 else L
    sych.draw(cv, j, f, Lc, t, pal=cast.worker_pal(tint), wind=(wind[0] * facing, wind[1]), head_fn=cast.worker_head,
              scarf=False, gear=False, coat_len=0.85)
    cv.restore()
    return j, pl


def put_shadow(cv, t, x, y, s, facing, p, talk=0.0, grin=1.0, eyes=1.0, look=(0.3, 0.0), aura=1.0, alpha=1.0,
               ground=True, wind=(-0.4, 0.0), face=True):
    """Тень Сыча — отдельный персонаж: силуэт с дымкой, глаза-полумесяцы и пилообразная ухмылка."""
    j, pl = _setup(p, x, y, s, facing, ground)
    pl.push(cv)
    cast.shadow_body(cv, j, t, L_FLAT, wind=(wind[0] * facing, wind[1]), aura=aura, alpha=alpha)
    if face:
        cast.shadow_face(cv, j, t, talk=talk, grin=grin, eyes=eyes, look=look, alpha=alpha)
    cv.restore()
    return j, pl


def silhouette(cv, t, j, pl, alpha=1.0, blur=0.0, head_fn=None, color=None, scarf=True):
    """Плоский силуэт персонажа (тень на стене)."""
    pa = skia.Paint()
    pa.setAlphaf(alpha)
    if blur > 0:
        pa.setImageFilter(skia.ImageFilters.Blur(blur, blur))
    cv.saveLayer(None, pa)
    pl.push(cv)
    pal = dict(cast.SHADOW_PAL)
    if color is not None:
        pal = {k: color for k in pal} | {"_shadow": True}
    sych.draw(cv, j, sych.face(), L_FLAT, t, pal=pal, wind=(-0.3, 0), detail=False, head_fn=head_fn, scarf=scarf,
              gear=False)
    cv.restore()
    cv.restore()


def jar_hold(t, power=1.0, lid=0.0, s=0.95, off=20.0, behind=True):
    """Банка с Искрой в ближней руке (рука в позе grip)."""
    def make(j):
        a = j.hand_n_ang
        d = (-math.sin(a), math.cos(a))
        c = (j.Wn[0] + d[0] * off, j.Wn[1] + d[1] * off)
        return dict(fn=lambda cv: world.jar(cv, c[0], c[1], s, t, power, lid), behind=behind, at=c)
    return make


def jar_pos(j, off=20.0):
    a = j.hand_n_ang
    return (j.Wn[0] - math.sin(a) * off, j.Wn[1] + math.cos(a) * off)


def sface(c, expr="smirk", role="sych", seed=1.0, talk_k=0.85, **kw):
    """Лицо Сыча с морганием и губами по громкости голоса."""
    f = sych.face(expr, **kw)
    tk = c.talk(role) if role else 0.0
    f["mouth"] = max(f["mouth"], clamp(tk * talk_k, 0, 1.1))
    if "blink" not in kw:
        f["blink"] = rig.blink(c.T, seed)
    return f


# --------------------------------------------------------------------------- #
# Общие фоны
# --------------------------------------------------------------------------- #
def night(cv, t, sun=(540, 560, 220), oy=0.0, ox=0.0, warm=1.0, stars=1.0, blink=0.0, flare=0.0, glow_y=1650,
          clouds=True):
    cv.save()
    cv.translate(ox * 0.1, oy * 0.1)
    world.sky(cv, t, glow_y=glow_y + oy * 0.1, warm=warm, stars=stars)
    cv.restore()
    if sun:
        world.dead_sun(cv, sun[0] + ox * 0.15, sun[1] + oy * 0.2, sun[2], t, blink=blink, flare=flare)
    if clouds:
        world.clouds(cv, t, 300 + oy * 0.3, 1100 + oy * 0.3, n=8, seed=3)


def city(cv, t, base_y=1500, scroll=0.0, mayak_x=760, mayak_s=0.9, lit=1.0, beam=1.0, fog=True, power=1.0):
    """Дальний город: три слоя силуэтов с окнами и Маяк."""
    world.skyline(cv, base_y - 150, t, seed=4, hmin=160, hmax=420, wmin=60, wmax=130, color="#141221",
                  win_a=0.45 * lit, fog="#3a2230", fog_a=0.55 if fog else 0, scroll=scroll * 0.25, lit=lit)
    if mayak_x is not None:
        world.mayak(cv, mayak_x - scroll * 0.3, base_y - 80, mayak_s, t, power=power, beam=beam)
    world.skyline(cv, base_y - 40, t, seed=7, hmin=120, hmax=330, wmin=80, wmax=170, color="#0d0b16",
                  win_a=0.75 * lit, fog="#2a1a26", fog_a=0.5 if fog else 0, scroll=scroll * 0.45, lit=lit)
    world.skyline(cv, base_y + 60, t, seed=11, hmin=90, hmax=240, wmin=100, wmax=200, color="#07060c",
                  win_a=0.9 * lit, scroll=scroll * 0.7, lit=lit)


def speed_lines(cv, t, n=26, seed=3, alpha=0.25, area=(0, 0, W, H), dir_=-1, speed=2600):
    r = Rng(seed)
    x0, y0, x1, y1 = area
    for i in range(n):
        y = r.u(y0, y1)
        ln = r.u(120, 420)
        x = (r.u(0, x1 - x0 + 600) + dir_ * t * speed * r.u(0.7, 1.3)) % (x1 - x0 + 600) + x0 - 300
        cv.drawPath(taper([(x, y), (x + ln * 0.5, y), (x + ln, y)], [0.5, 2.4, 0.5]),
                    P("#ffe2c0", alpha * r.u(0.3, 1.0), blur=1.2))


def bokeh(cv, t, n=18, seed=1, area=(0, 0, W, H), colors=("#ff9a3c", "#ffd27a", "#ff7040"), r=(20, 70), alpha=0.35,
          drift=8.0):
    rr = Rng(seed)
    x0, y0, x1, y1 = area
    for i in range(n):
        x = rr.u(x0, x1) + math.sin(t * 0.4 + i) * drift
        y = rr.u(y0, y1) + math.cos(t * 0.3 + i * 1.7) * drift
        rad_ = rr.u(*r)
        c = colors[i % len(colors)]
        a = alpha * rr.u(0.4, 1.0) * (0.8 + 0.2 * math.sin(t * 2 + i))
        cv.drawCircle(x, y, rad_, P(c, a * 0.5, blur=rad_ * 0.25))
        cv.drawCircle(x, y, rad_, P(c, a * 0.6, stroke=2, blur=2))


def dark_overlay(cv, a, c="#020208"):
    if a > 0.001:
        cv.drawPaint(P(c, clamp(a)))


def vignette_glow(cv, x, y, r, c, a):
    """Тёплое пятно света вокруг источника, умножающее темноту (имитация локального освещения)."""
    glow(cv, x, y, r, c, a)


def ash_layers(cv, t, wind=-40.0, fall=60.0, cam=(0.0, 0.0), k=1.0, front=True, color="#b4aeb8"):
    world.ash(cv, t, n=int(110 * k), seed=5, wind=wind * 0.6, fall=fall * 0.6, size=(0.8, 2.0), alpha=0.45,
              depth=0.5, cam=cam, color=color)
    world.ash(cv, t, n=int(70 * k), seed=8, wind=wind, fall=fall, size=(1.4, 3.2), alpha=0.65, depth=1.0, cam=cam,
              color=color)
    if front:
        world.ash(cv, t, n=int(16 * k), seed=13, wind=wind * 1.6, fall=fall * 1.5, size=(5, 9), alpha=0.5,
                  depth=1.8, cam=cam, blur=4, color=color)


def title_text(cv, s, x, y, size, c="#f6ead6", a=1.0, fontname="Montserrat_900Black.ttf", tracking=0.0,
               glow_c=None, glow_r=0.0, glow_a=0.0, stroke=0.0, stroke_c="#000000", shadow=0.0):
    from core import draw_text, font
    f = font(fontname, size)
    draw_text(cv, s, x, y, f, c=c, a=a, stroke=stroke, stroke_c=stroke_c, glow_c=glow_c, glow_r=glow_r,
              glow_a=glow_a, shadow=shadow, tracking=tracking)


_ = (H, TAU, add, cmix, col, ellipse, fbm, lerp, lin, poly, rad, smooth)


# --------------------------------------------------------------------------- #
# Кинематика: обратная задача для рук и шаг
# --------------------------------------------------------------------------- #
def ik(S, target, l1=rig.UPPER, l2=rig.FORE, bend=1.0):
    """Углы (плечо, локоть) в соглашении rig, чтобы кисть оказалась в target. bend=+1 — локоть вниз/назад."""
    dx, dy = target[0] - S[0], target[1] - S[1]
    d = clamp(math.hypot(dx, dy), abs(l1 - l2) + 1e-3, l1 + l2 - 1e-3)
    at = math.atan2(dx, dy)
    ca = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    u = at - bend * math.acos(ca)
    E = (S[0] + math.sin(u) * l1, S[1] + math.cos(u) * l1)
    w_ang = math.atan2(target[0] - E[0], target[1] - E[1])
    return u, w_ang - u


def reach(p, near=None, far=None, bend_n=1.0, bend_f=1.0):
    """Поставить кисти в точки (локальные координаты персонажа). Возвращает новую позу."""
    p = rig.Pose(p)
    j = rig.Joints(p)
    if near is not None:
        u, e = ik(j.Sn, near, bend=bend_n)
        p["un"], p["en"] = u, e
    if far is not None:
        u, e = ik(j.Sf, far, bend=bend_f)
        p["uf"], p["ef"] = u, e
    return p


def walk(t, cadence=0.95, amp=0.6):
    """Шаг (спокойная ходьба)."""
    ph = t * cadence * TAU
    out = {}
    for side, off in (("n", 0.0), ("f", math.pi)):
        q = ph + off
        out["t" + side] = 0.02 + amp * 0.62 * math.sin(q)
        out["k" + side] = 0.1 + 0.75 * amp * max(0.0, math.cos(q)) ** 1.6
        out["f" + side] = -0.2 * math.cos(q) * amp
    return rig.pose(hip_y=-3 * math.cos(2 * ph) * amp, lean=0.06, neck=0.02,
                    un=-0.35 * amp * math.sin(ph) + 0.02, en=0.3 + 0.15 * amp,
                    uf=0.35 * amp * math.sin(ph) + 0.05, ef=0.3 + 0.15 * amp, **out)
