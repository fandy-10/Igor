"""
Общие детали персонажей: глаза, рот, нос, руки-варежки, кисти, сапоги, конечности-рукава.
"""
from __future__ import annotations

import math

import cairo

from core import (INK, TAU, alpha, catmull, circle, clamp, clipped, ellipse, glow, hexc, ink, lerp, mix, noise1,
                  poly, radial, rnd, saved, shade, spline, src, stroke, tube, resample_widths, ctx_scale, line_px)

SKIN_SH = 0.82


# --------------------------------------------------------------------------- #
# Глаза
# --------------------------------------------------------------------------- #
def eye(ctx, ectx, x, y, rx, ry, op, gx, gy, iris, skin, side=1, pupil=1.0, lashes=2, look_up=0.0,
        white=(0.97, 0.96, 0.93, 1), iris_r=0.6, glass=False, hl=1.0, dead=False, lid_line=1.0, seed=0):
    """side: +1 — правый глаз на экране (наружный угол справа)."""
    op = clamp(op, 0.0, 1.25)
    sq = 0.28 + 0.72 * min(op, 1.0)
    ry2 = ry * (sq if op < 1 else (1 + (op - 1) * 0.35))
    cy = y + (1 - sq) * ry * 0.35

    def sclera(c):
        # чуть миндалевидная форма: внешний угол выше
        pts = []
        for k in range(28):
            a = TAU * k / 28
            px = math.cos(a)
            py = math.sin(a)
            tilt = -0.10 * px * side * (1 if py < 0 else 0.4)
            pts.append((x + px * rx, cy + py * ry2 + tilt * ry2))
        poly(c, pts)

    if op < 0.09:
        # закрытый глаз: дуга вниз + ресницы
        ctx.new_path()
        ctx.move_to(x - rx * 1.05, cy - ry * 0.05)
        ctx.curve_to(x - rx * 0.5, cy + ry * 0.45, x + rx * 0.5, cy + ry * 0.45, x + rx * 1.05, cy - ry * 0.05)
        stroke(ctx, lw=1.25, seed=seed)
        ox = x + rx * 0.95 * side
        for k in range(lashes):
            ctx.move_to(ox - side * k * rx * 0.25, cy + ry * 0.05 + k * 2)
            ctx.line_to(ox + side * rx * 0.22 - side * k * rx * 0.25, cy + ry * 0.32 + k * 3)
            stroke(ctx, lw=0.8, seed=seed + k)
        return

    # белок
    ctx.new_path()
    sclera(ctx)
    src(ctx, white)
    ctx.fill()
    with clipped(ctx, sclera):
        # тень от века
        ctx.set_source(radial(x, cy - ry2 * 1.1, ry2 * 1.6, [(0, alpha(shade(white, 0.55), 0.0)),
                                                            (0.55, alpha(shade(white, 0.55), 0.0)),
                                                            (1.0, alpha(shade(white, 0.6), 0.0))]))
        ctx.paint()
        ctx.rectangle(x - rx * 2, cy - ry2 * 1.2, rx * 4, ry2 * 0.55)
        src(ctx, (0.55, 0.55, 0.62, 0.35))
        ctx.fill()
        # радужка
        ir = rx * iris_r
        ix = x + gx * (rx - ir) * 0.85
        iy = cy + gy * (ry2 - ir) * 0.7 - look_up * ry2 * 0.25
        if glass:
            ctx.set_source(radial(ix - ir * 0.2, iy - ir * 0.2, ir * 1.1, [(0, shade(iris, 1.5)), (0.7, iris),
                                                                            (1, shade(iris, 0.6))]))
            circle(ctx, ix, iy, ir)
            ctx.fill()
            # завиток внутри стеклянного глаза
            ctx.new_path()
            for k in range(40):
                a = k * 0.32
                r = ir * 0.08 + k * ir * 0.018
                px, py = ix + math.cos(a) * r, iy + math.sin(a) * r
                (ctx.move_to if k == 0 else ctx.line_to)(px, py)
            src(ctx, (1, 1, 1, 0.55))
            ctx.set_line_width(ir * 0.07)
            ctx.stroke()
            circle(ctx, ix, iy, ir * 0.22)
            src(ctx, (0.1, 0.12, 0.2, 0.9))
            ctx.fill()
        else:
            ctx.set_source(radial(ix, iy + ir * 0.25, ir, [(0, shade(iris, 1.35)), (0.55, iris), (0.92, shade(iris, 0.55)),
                                                          (1, shade(iris, 0.35))]))
            circle(ctx, ix, iy, ir)
            ctx.fill()
            # лучики радужки
            ctx.set_line_width(max(ir * 0.05, 0.3))
            for k in range(14):
                a = TAU * k / 14 + 0.2
                ctx.move_to(ix + math.cos(a) * ir * 0.42, iy + math.sin(a) * ir * 0.42)
                ctx.line_to(ix + math.cos(a) * ir * 0.85, iy + math.sin(a) * ir * 0.85)
            src(ctx, alpha(shade(iris, 0.6), 0.5))
            ctx.stroke()
            if not dead:
                pr = ir * 0.46 * pupil
                circle(ctx, ix, iy, pr)
                src(ctx, (0.05, 0.03, 0.04, 1))
                ctx.fill()
            circle(ctx, ix, iy, ir)
            ctx.set_line_width(max(ir * 0.1, 0.5))
            src(ctx, alpha(INK, 0.7))
            ctx.stroke()
        # блики (и в эмиссию, чтобы глаза «жили» в темноте)
        if hl > 0:
            for c, k in ((ctx, 1.0), (ectx, 0.55 * hl)):
                if c is None:
                    continue
                circle(c, ix - ir * 0.38, iy - ir * 0.36, ir * 0.27)
                c.set_source_rgba(1, 1, 1, 0.95 * k)
                c.fill()
                circle(c, ix + ir * 0.34, iy + ir * 0.3, ir * 0.11)
                c.set_source_rgba(1, 1, 1, 0.8 * k)
                c.fill()
        # веко
        if op < 0.999:
            lid_bottom = cy - ry2 + (1 - min(op, 1)) * ry2 * 1.75
            ctx.new_path()
            ctx.move_to(x - rx * 1.3, cy - ry2 * 1.5)
            ctx.line_to(x + rx * 1.3, cy - ry2 * 1.5)
            ctx.line_to(x + rx * 1.3, lid_bottom - ry2 * 0.15)
            ctx.curve_to(x + rx * 0.5, lid_bottom + ry2 * 0.15, x - rx * 0.5, lid_bottom + ry2 * 0.15,
                         x - rx * 1.3, lid_bottom - ry2 * 0.15)
            ctx.close_path()
            src(ctx, skin)
            ctx.fill()
    # нижний контур — тонкий, только к внешнему углу
    ctx.new_path()
    a0, a1 = (0.12 * math.pi, 0.75 * math.pi) if side < 0 else (0.25 * math.pi, 0.88 * math.pi)
    for k in range(12):
        a = a0 + (a1 - a0) * k / 11
        px, py = x + math.cos(a) * rx, cy + math.sin(a) * ry2 * 1.0
        (ctx.move_to if k == 0 else ctx.line_to)(px, py)
    stroke(ctx, lw=0.45 * lid_line, col=alpha(INK, 0.6), wob=0.4, seed=seed)
    # складка века
    if op > 0.3:
        ctx.new_path()
        lb = cy - ry2 * 1.32
        ctx.move_to(x - side * rx * 0.1, lb + ry2 * 0.02)
        ctx.curve_to(x + side * rx * 0.35, lb - ry2 * 0.12, x + side * rx * 0.75, lb - ry2 * 0.02, x + side * rx * 1.0, lb + ry2 * 0.25)
        stroke(ctx, lw=0.4 * lid_line, col=alpha(INK, 0.45), wob=0.3, seed=seed + 9)
    # верхнее веко — жирная линия
    lid_bottom = cy - ry2 + (1 - min(op, 1)) * ry2 * 1.75
    ctx.new_path()
    if op >= 0.999:
        ctx.arc(x, cy, 1, 0, 0)
        ctx.new_path()
        pts = []
        for k in range(15):
            a = math.pi + math.pi * k / 14
            pts.append((x + math.cos(a) * rx * 1.04, cy + math.sin(a) * ry2 * 1.02 - 0.10 * math.cos(a) * side * ry2))
        poly(ctx, pts, closed=False)
    else:
        ctx.move_to(x - rx * 1.02, lid_bottom - ry2 * 0.05)
        ctx.curve_to(x - rx * 0.5, lid_bottom + ry2 * 0.14, x + rx * 0.5, lid_bottom + ry2 * 0.14,
                     x + rx * 1.02, lid_bottom - ry2 * 0.05)
    stroke(ctx, lw=1.45 * lid_line, seed=seed + 3)
    # ресницы во внешнем углу
    ox = x + rx * 0.98 * side
    oy = (cy - ry2 * 0.25) if op >= 0.999 else lid_bottom
    for k in range(lashes):
        ctx.move_to(ox - side * k * rx * 0.22, oy - k * ry2 * 0.12)
        ctx.line_to(ox + side * rx * 0.30 - side * k * rx * 0.2, oy - ry2 * 0.28 - k * ry2 * 0.14)
        stroke(ctx, lw=0.9 * lid_line, seed=seed + 5 + k)


def brow(ctx, x, y, w, th, raise_, worry, angry, side, scar=False, col=INK, seed=0):
    """Бровь: утолщённый мазок. side +1 — правая на экране."""
    inner = x - side * w * 0.5
    outer = x + side * w * 0.5
    yi = y - raise_ * 9 + worry * (-10) + angry * 10
    yo = y - raise_ * 7 + worry * 5 - angry * 3
    mid = ((inner + outer) / 2, (yi + yo) / 2 - 6 - raise_ * 2)
    pts = catmull([(inner, yi), mid, (outer, yo)], 6)
    ws = [th * 0.9] + [th * (1.05 - 0.6 * (i / (len(pts) - 1)) ** 1.5) for i in range(1, len(pts))]
    if scar:
        # разрыв брови шрамом
        k = len(pts) // 2
        a, b = pts[:k], pts[k + 1:]
        for seg, wsg in ((a, ws[:k]), (b, ws[k + 1:])):
            if len(seg) >= 2:
                ctx.new_path()
                poly(ctx, tube(seg, wsg))
                ink(ctx, col, lw=0, wob=0.5, seed=seed)
    else:
        ctx.new_path()
        poly(ctx, tube(pts, ws))
        ink(ctx, col, lw=0, wob=0.5, seed=seed)


def mouth(ctx, x, y, w, op, wide, smile, tremble, t, inner=hexc("4a1b22"), lip=None, teeth_gap=False, seed=0,
          lw=1.0):
    tr = tremble * (1.2 * math.sin(t * 47) + 0.8 * math.sin(t * 31 + 1))
    hw = w * 0.5 * (1 + 0.35 * wide - 0.35 * max(0, -wide) * op)
    sm = smile * w * 0.18
    if op < 0.06:
        ctx.new_path()
        ctx.move_to(x - hw, y - sm + tr * 0.4)
        ctx.curve_to(x - hw * 0.4, y + sm * 0.6 + tr, x + hw * 0.4, y + sm * 0.6 - tr, x + hw, y - sm - tr * 0.4)
        stroke(ctx, lw=1.0 * lw, seed=seed)
        # уголки
        for sx in (-1, 1):
            ctx.move_to(x + sx * hw, y - sm)
            ctx.line_to(x + sx * (hw + w * 0.06), y - sm + w * 0.04)
            stroke(ctx, lw=0.55 * lw, col=alpha(INK, 0.6), seed=seed + 2)
        return
    h = w * 0.62 * op
    top = y - h * 0.18 - sm * 0.3
    bot = y + h * 0.82 + tr

    def shape(c):
        c.move_to(x - hw, y - sm)
        c.curve_to(x - hw * 0.5, top - h * 0.05, x + hw * 0.5, top - h * 0.05, x + hw, y - sm)
        c.curve_to(x + hw * 0.6, bot + h * 0.05, x - hw * 0.6, bot + h * 0.05, x - hw, y - sm)
        c.close_path()

    ctx.new_path()
    shape(ctx)
    src(ctx, inner)
    ctx.fill()
    with clipped(ctx, shape):
        # язык
        ellipse(ctx, x + hw * 0.1, bot + h * 0.05, hw * 0.65, h * 0.38)
        src(ctx, hexc("c55a62"))
        ctx.fill()
        # верхние зубы
        tw = hw * 0.9
        ty = top + h * 0.02
        if teeth_gap:
            for sx in (-1, 1):
                rr_x = x + sx * (w * 0.035)
                ctx.rectangle(min(rr_x, rr_x + sx * tw * 0.55), ty - 4, tw * 0.55, h * 0.26 + 4)
            src(ctx, (0.96, 0.94, 0.88, 1))
            ctx.fill()
        else:
            ctx.rectangle(x - tw, ty - 4, tw * 2, h * 0.24 + 4)
            src(ctx, (0.96, 0.94, 0.88, 1))
            ctx.fill()
    ctx.new_path()
    shape(ctx)
    stroke(ctx, lw=1.0 * lw, seed=seed)


def nose_button(ctx, x, y, r, tr, skin, tip=hexc("e07f72"), seed=0):
    """Носик-кнопка с покрасневшим кончиком."""
    side = 1 if tr >= 0 else -1
    ctx.set_source(radial(x + tr * r * 0.2, y + r * 0.1, r * 1.4, [(0, alpha(tip, 0.75)), (1, alpha(tip, 0.0))]))
    circle(ctx, x, y, r * 1.4)
    ctx.fill()
    # крыло носа
    ctx.new_path()
    ctx.move_to(x - side * r * 0.2 - tr * r * 0.3, y - r * 1.7)
    ctx.curve_to(x + side * r * 0.35, y - r * 1.0, x + side * r * 1.05, y - r * 0.1, x + side * r * 0.55, y + r * 0.55)
    stroke(ctx, lw=0.75, seed=seed)
    # ноздря
    ctx.new_path()
    ctx.move_to(x - side * r * 0.55, y + r * 0.45)
    ctx.curve_to(x - side * r * 0.2, y + r * 0.75, x + side * r * 0.25, y + r * 0.75, x + side * r * 0.5, y + r * 0.5)
    stroke(ctx, lw=0.6, col=alpha(INK, 0.7), seed=seed + 1)
    # блик на кончике
    circle(ctx, x + side * r * 0.15, y - r * 0.15, r * 0.22)
    ctx.set_source_rgba(1, 1, 1, 0.45)
    ctx.fill()


# --------------------------------------------------------------------------- #
# Конечности
# --------------------------------------------------------------------------- #
def limb(ctx, pts, widths, fill, n=6, lw=1.0, seed=0, shade_col=None, shade_side=1, quilt=None, wob=1.1):
    """Рука/нога-«шланг»: сглаженная трубка через суставы."""
    P = catmull(pts, n, False) if len(pts) > 2 else pts
    ws = resample_widths(widths, len(P))
    outline = tube(P, ws, caps=True)

    def path(c):
        poly(c, outline)

    ctx.new_path()
    path(ctx)
    src(ctx, fill)
    ctx.fill()
    if shade_col is not None or quilt:
        with clipped(ctx, path):
            if shade_col is not None:
                ctx.new_path()
                sh = tube(P, [w * 0.55 for w in ws])
                off = [(x + shade_side * w * 0.35, y) for (x, y), w in zip(P, ws)]
                poly(ctx, tube(off, [w * 0.6 for w in ws]))
                src(ctx, shade_col)
                ctx.fill()
            if quilt:
                col, step = quilt
                total = 0
                ctx.set_dash([4, 4])
                for i in range(1, len(P)):
                    x0, y0 = P[i - 1]
                    x1, y1 = P[i]
                    seg = math.hypot(x1 - x0, y1 - y0)
                    total += seg
                    if total > step:
                        total = 0
                        dx, dy = (x1 - x0) / (seg or 1), (y1 - y0) / (seg or 1)
                        w = ws[i] * 0.6
                        ctx.move_to(x1 - dy * w, y1 + dx * w)
                        ctx.curve_to(x1 - dy * w * 0.3 + dx * 3, y1 + dx * w * 0.3 + dy * 3,
                                     x1 + dy * w * 0.3 + dx * 3, y1 - dx * w * 0.3 + dy * 3,
                                     x1 + dy * w, y1 - dx * w)
                src(ctx, col)
                ctx.set_line_width(1.3)
                ctx.stroke()
                ctx.set_dash([])
    ctx.new_path()
    path(ctx)
    stroke(ctx, lw=lw, seed=seed, wob=wob)
    return P, ws


def mitten(ctx, wx, wy, ang, size, col, cuff_col=None, kind="mitt", skin=None, seed=0, thumb_side=1):
    """Варежка с открытыми кончиками пальцев (митенка) / раскрытая кисть."""
    with saved(ctx):
        ctx.translate(wx, wy)
        ctx.rotate(ang)
        r = size
        if kind == "open":
            # кисть раскрыта: пальцы
            for k in range(4):
                a = -0.45 + k * 0.3
                fx, fy = math.sin(a) * r * 0.9, math.cos(a) * r * 1.55
                ctx.new_path()
                poly(ctx, tube([(math.sin(a) * r * 0.5, math.cos(a) * r * 0.6), (fx, fy)], [r * 0.42, r * 0.3]))
                ink(ctx, skin or col, lw=0.8, seed=seed + k, wob=0.5)
            ctx.new_path()
            poly(ctx, tube([(thumb_side * r * 0.5, r * 0.2), (thumb_side * r * 1.05, r * 0.75)], [r * 0.45, r * 0.32]))
            ink(ctx, skin or col, lw=0.8, seed=seed + 9, wob=0.5)
            ctx.new_path()
            ellipse(ctx, 0, r * 0.45, r * 0.72, r * 0.62)
            ink(ctx, col, lw=0.9, seed=seed, wob=0.6)
        else:
            # большой палец
            ctx.new_path()
            ellipse(ctx, thumb_side * r * 0.62, r * 0.55, r * 0.33, r * 0.45, thumb_side * -0.5)
            ink(ctx, shade(col, 0.88), lw=0.85, seed=seed + 1, wob=0.6)
            # основная часть
            ctx.new_path()
            ctx.move_to(-r * 0.62, 0)
            ctx.curve_to(-r * 0.75, r * 0.7, -r * 0.55, r * 1.35, 0, r * 1.38)
            ctx.curve_to(r * 0.55, r * 1.35, r * 0.75, r * 0.7, r * 0.62, 0)
            ctx.close_path()
            ink(ctx, col, lw=0.9, seed=seed, wob=0.6)
            if skin is not None:
                # кончики пальцев из митенки
                for k in range(3):
                    fx = -r * 0.32 + k * r * 0.32
                    ctx.new_path()
                    ellipse(ctx, fx, r * 1.34, r * 0.17, r * 0.16)
                    ink(ctx, skin, lw=0.6, seed=seed + 4 + k, wob=0.3)
            # вязка
            ctx.set_line_width(max(r * 0.05, 0.6))
            src(ctx, alpha(shade(col, 0.7), 0.7))
            for k in range(4):
                yy = r * 0.15 + k * r * 0.12
                ctx.move_to(-r * 0.55, yy)
                ctx.line_to(r * 0.55, yy)
            ctx.stroke()
        if cuff_col is not None:
            ctx.new_path()
            rr = r * 0.75
            ctx.move_to(-rr, -r * 0.25)
            ctx.line_to(rr, -r * 0.25)
            ctx.line_to(rr * 0.95, r * 0.12)
            ctx.line_to(-rr * 0.95, r * 0.12)
            ctx.close_path()
            ink(ctx, cuff_col, lw=0.8, seed=seed + 7, wob=0.5)


def hand_skin(ctx, wx, wy, ang, size, skin, kind="relaxed", seed=0, thumb_side=1, glove=None, scars=False):
    """Голая кисть (у отца): ладонь + пальцы, вариант pinch — держит мелкий предмет."""
    with saved(ctx):
        ctx.translate(wx, wy)
        ctx.rotate(ang)
        r = size
        fing = []
        if kind == "pinch":
            fing = [(-0.25, 1.35, 0.25), (0.05, 1.45, 0.05), (0.32, 1.38, -0.15), (0.55, 1.15, -0.35)]
        elif kind == "grip":
            fing = [(-0.3, 1.05, 0.5), (-0.05, 1.12, 0.4), (0.2, 1.08, 0.3), (0.42, 0.95, 0.2)]
        else:
            fing = [(-0.32, 1.5, 0.12), (-0.08, 1.62, 0.02), (0.17, 1.58, -0.06), (0.4, 1.38, -0.15)]
        for k, (fx, fl, fa) in enumerate(fing):
            bx, by = fx * r, r * 0.55
            ex, ey = bx + math.sin(fa) * r * (fl - 0.55), r * fl
            mx, my = (bx + ex) / 2 + math.sin(fa) * r * 0.08, (by + ey) / 2
            ctx.new_path()
            poly(ctx, tube(catmull([(bx, by), (mx, my), (ex, ey)], 4), resample_widths([r * 0.3, r * 0.27, r * 0.22], 9)))
            ink(ctx, skin, lw=0.7, seed=seed + k, wob=0.4)
            # ноготь
            ctx.new_path()
            ellipse(ctx, ex, ey - r * 0.08, r * 0.07, r * 0.09)
            src(ctx, alpha(shade(skin, 1.25), 0.9))
            ctx.fill()
        # ладонь
        ctx.new_path()
        ctx.move_to(-r * 0.5, -r * 0.1)
        ctx.curve_to(-r * 0.62, r * 0.4, -r * 0.5, r * 0.75, -r * 0.1, r * 0.78)
        ctx.curve_to(r * 0.35, r * 0.8, r * 0.62, r * 0.55, r * 0.55, -r * 0.1)
        ctx.close_path()
        ink(ctx, glove if glove is not None else skin, lw=0.8, seed=seed + 11, wob=0.5)
        # большой палец
        ctx.new_path()
        tx = thumb_side
        poly(ctx, tube(catmull([(tx * r * 0.45, r * 0.15), (tx * r * 0.75, r * 0.55), (tx * r * 0.62, r * 0.95)], 4),
                       resample_widths([r * 0.34, r * 0.3, r * 0.24], 9)))
        ink(ctx, skin, lw=0.7, seed=seed + 12, wob=0.4)
        if scars:
            ctx.new_path()
            ctx.move_to(-r * 0.3, r * 0.2)
            ctx.curve_to(-r * 0.1, r * 0.3, r * 0.1, r * 0.25, r * 0.3, r * 0.4)
            src(ctx, alpha(hexc("b06a5a"), 0.8))
            ctx.set_line_width(r * 0.06)
            ctx.stroke()


def felt_boot(ctx, an, kn, toe, dirn, col, sole, band=None, size=1.0, seed=0, speck=True):
    """Валенок с калошей: голенище от середины голени до стопы."""
    ax, ay = an
    kx, ky = kn
    dx, dy = kx - ax, ky - ay
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    top = (ax + ux * 46 * size, ay + uy * 46 * size)
    w_top, w_an = 30 * size, 25 * size
    nx, ny = -uy, ux
    # стопа
    fl = 40 * size
    ta = toe * 0.9
    fx = math.cos(ta) * fl * dirn
    fy = -math.sin(ta) * fl * 0.6
    heel = (ax - dirn * 12 * size, ay + 12 * size)
    toe_pt = (ax + fx, ay + 12 * size + fy)

    def boot(c):
        c.move_to(top[0] + nx * w_top / 2, top[1] + ny * w_top / 2)
        c.line_to(ax + nx * w_an / 2, ay + ny * w_an / 2)
        if dirn > 0:
            c.curve_to(heel[0] - 6 * size, heel[1] - 6 * size, heel[0] - 4 * size, heel[1] + 3 * size, heel[0] + 6 * size, heel[1] + 3 * size)
            c.line_to(toe_pt[0] - 6 * size, toe_pt[1] + 3 * size)
            c.curve_to(toe_pt[0] + 8 * size, toe_pt[1] + 3 * size, toe_pt[0] + 9 * size, toe_pt[1] - 14 * size, toe_pt[0] - 4 * size, toe_pt[1] - 16 * size)
        else:
            c.curve_to(toe_pt[0] + 4 * size, toe_pt[1] - 16 * size, toe_pt[0] - 9 * size, toe_pt[1] - 14 * size, toe_pt[0] - 8 * size, toe_pt[1] + 3 * size)
            c.line_to(heel[0] - 6 * size, heel[1] + 3 * size)
            c.curve_to(heel[0] + 4 * size, heel[1] + 3 * size, heel[0] + 6 * size, heel[1] - 6 * size, ax - nx * w_an / 2, ay - ny * w_an / 2)
        c.line_to(ax - nx * w_an / 2, ay - ny * w_an / 2)
        c.line_to(top[0] - nx * w_top / 2, top[1] - ny * w_top / 2)
        c.close_path()

    ctx.new_path()
    boot(ctx)
    src(ctx, col)
    ctx.fill()
    with clipped(ctx, boot):
        # калоша
        ctx.rectangle(min(heel[0], toe_pt[0]) - 30 * size, ay + 1 * size, abs(toe_pt[0] - heel[0]) + 60 * size, 40 * size)
        src(ctx, sole)
        ctx.fill()
        ctx.move_to(min(heel[0], toe_pt[0]) - 30 * size, ay + 1 * size)
        ctx.line_to(max(heel[0], toe_pt[0]) + 30 * size, ay + 1 * size)
        src(ctx, alpha(INK, 0.8))
        ctx.set_line_width(1.2 * size)
        ctx.stroke()
        if speck:
            src(ctx, alpha(shade(col, 1.25), 0.7))
            for k in range(14):
                px = lerp(top[0], ax, rnd(k, seed)) + nx * w_an * (rnd(k, seed + 1) - 0.5)
                py = lerp(top[1], ay, rnd(k, seed)) + ny * w_an * (rnd(k, seed + 1) - 0.5)
                circle(ctx, px, py, 0.9 * size)
                ctx.fill()
        if band is not None:
            # красная шерстяная строчка по верху голенища
            bx, by = top[0] - ux * 7 * size, top[1] - uy * 7 * size
            ctx.set_dash([3 * size, 3 * size])
            ctx.move_to(bx + nx * w_top * 0.6, by + ny * w_top * 0.6)
            ctx.line_to(bx - nx * w_top * 0.6, by - ny * w_top * 0.6)
            src(ctx, band)
            ctx.set_line_width(2.4 * size)
            ctx.stroke()
            ctx.set_dash([])
        # тень с внутренней стороны
        ctx.move_to(top[0] - nx * w_top * 0.2, top[1] - ny * w_top * 0.2)
        ctx.line_to(ax - nx * w_an * 0.15, ay - ny * w_an * 0.15)
        src(ctx, alpha(shade(col, 0.6), 0.5))
        ctx.set_line_width(w_an * 0.45)
        ctx.stroke()
    ctx.new_path()
    boot(ctx)
    stroke(ctx, lw=1.0, seed=seed)
    return top


def breath_puffs(ctx, x, y, t, period=3.1, seed=0, dirn=1, size=1.0, wind=0.0, k=1.0, offset=0.0):
    """Пар изо рта на морозе."""
    for j in range(2):
        tt = t + offset - j * period
        cyc = math.floor(tt / period)
        ph = tt - cyc * period
        if ph < 0 or ph > 2.2:
            continue
        a = clamp(ph / 0.25) * (1 - clamp((ph - 0.5) / 1.7))
        if a <= 0:
            continue
        for i in range(5):
            u = ph * (0.5 + i * 0.12)
            px = x + dirn * (14 + u * 38 + i * 6) * size + wind * u * 30 * size + noise1(cyc * 3 + i, seed) * 6 * size
            py = y + (4 - u * 22 - i * 3) * size
            r = (8 + u * 22 + i * 4) * size
            ctx.set_source(radial(px, py, r, [(0, (0.92, 0.94, 1.0, 0.33 * a * k)), (1, (0.92, 0.94, 1.0, 0))]))
            circle(ctx, px, py, r)
            ctx.fill()


def clump(ctx, root, tip, width, bend=0.0, fill=None, lw=0.8, seed=0, curl=0.0, wob=0.5, outline=True):
    """Прядь волос: изогнутый заострённый «лепесток» от корня к кончику."""
    rx, ry = root
    tx, ty = tip
    dx, dy = tx - rx, ty - ry
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    mx, my = rx + dx * 0.5 + nx * bend * L, ry + dy * 0.5 + ny * bend * L
    w = width / 2
    # кончик с лёгким завитком
    cx, cy = tx + nx * curl * L * 0.3, ty + ny * curl * L * 0.3
    ctx.move_to(rx + nx * w, ry + ny * w)
    ctx.curve_to(mx + nx * w * 0.9, my + ny * w * 0.9, mx + nx * w * 0.3 + dx * 0.25, my + ny * w * 0.3 + dy * 0.25, cx, cy)
    ctx.curve_to(mx - nx * w * 0.2 + dx * 0.2, my - ny * w * 0.2 + dy * 0.2, mx - nx * w * 0.9, my - ny * w * 0.9,
                 rx - nx * w, ry - ny * w)
    ctx.close_path()
    if fill is not None:
        ink(ctx, fill, lw=lw if outline else 0, seed=seed, wob=wob)
