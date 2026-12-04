"""
Взрослые персонажи: горожане, отец-стеклодув Гордей, Гаситель, Погасшие.

Общий «взрослый» риг (пропорции ~5.5 голов) с вариантами одежды, головных уборов и лиц.
"""
from __future__ import annotations

import math

import cairo

from core import (INK, TAU, alpha, catmull, circle, clamp, clipped, ellipse, fbm1, glow, hexc, ink, lerp, linear,
                  mix, noise1, poly, radial, rnd, rrect, saved, shade, spline, src, stroke, tube, resample_widths)
from parts import brow, breath_puffs, clump, eye, felt_boot, hand_skin, limb, mitten, mouth
from rig import Face, Pose, solve, tail_points


def _proj(fx, c, s, depth=30.0, half=80.0):
    d = depth * math.sqrt(max(0.0, 1 - (fx / half) ** 2))
    return fx * c + d * s


ADULT = dict(thigh=118, shin=110, ankle=20, torso=220, sh_w=74, hip_w=30, upper=96, fore=88, head_r=74, neck=24,
             sh_drop=22, chest_d=34, chest_y=78)


class Adult:
    """Горожанин. cfg — словарь внешности."""

    def __init__(self, **cfg):
        d = dict(
            skin=hexc("e2ad88"), hair=hexc("5a3a2a"), coat=hexc("6d4a3a"), coat2=hexc("8a6a52"), trim=hexc("e8dcc4"),
            pants=hexc("3e3a44"), boot=hexc("4a3a30"), sole=hexc("221c1c"), mitt=hexc("9a3b2e"),
            hat=None, hat_col=hexc("6a5a4a"), coat_style="long", beard=None, beard_col=hexc("6a5a50"),
            nose="round", eye_col=hexc("6a4a2a"), height=1.0, width=1.0, head=1.0, old=0.0, female=False,
            light=1.0, light_col=(1.0, 0.8, 0.45), pale=False, dead=False, shawl_col=hexc("8a2a2a"),
            pattern=None, cane=False, eye_glow=None, scar=False,
        )
        d.update(cfg)
        self.cfg = d
        k = d["height"]
        self.dims = {kk: (v * k if kk not in ("head_r",) else v * d["head"]) for kk, v in ADULT.items()}
        self.dims["sh_w"] *= d["width"]
        self.dims["hip_w"] *= d["width"]

    # ------------------------------------------------------------------ #
    def draw(self, fr, p: Pose, emit_light=True):
        cfg = self.cfg
        j = solve(p, self.dims)
        ctxs = [fr.ctx, fr.lctx, fr.ectx]
        for c in ctxs:
            c.save()
            c.translate(p.x, p.y)
            c.scale(p.s, p.s)
        ctx, ectx = fr.ctx, fr.ectx
        from core import occlude_figure
        occlude_figure(ectx, j, self.dims["head_r"] * (1.5 if isinstance(self, Gasitel) else 1.05),
                       body_w=80 * cfg["width"], hem=120 if cfg["coat_style"] in ("long", "dress") else 60, limb_w=46)
        if emit_light and not cfg["dead"]:
            x, y = self.chest_center(j, p)
            k = self.light_level(p)
            if k > 0:
                glow(fr.lctx, x, y, 1000, p.light_col, a=0.55 * k, falloff=1.5)
                glow(fr.lctx, x, y, 300, p.light_col, a=0.2 * k, falloff=1.8)
        self.back_details(ctx, j, p)
        self.arm(ctx, j, p, near=False)
        self.leg(ctx, j, p, near=False)
        self.leg(ctx, j, p, near=True)
        self.neck(ctx, j, p)
        self.torso(ctx, ectx, j, p)
        self.head(ctx, ectx, j, p)
        self.arm(ctx, j, p, near=True)
        self.front_details(ctx, j, p)
        if not cfg["dead"]:
            hx, hy = j.head
            R = self.dims["head_r"]
            st = math.sin(p.head_turn)
            breath_puffs(ctx, hx + st * R * 0.8, hy + R * 0.7, p.t, period=3.6, seed=p.seed + 3,
                         dirn=1 if st >= 0 else -1, size=1.1, wind=p.wind, offset=p.seed * 1.3, k=0.8)
        for c in ctxs:
            c.restore()
        return j

    def back_details(self, ctx, j, p):
        pass

    def front_details(self, ctx, j, p):
        if self.cfg["cane"]:
            wx, wy = j.wr_n
            ctx.new_path()
            ctx.move_to(wx, wy + 6)
            ctx.line_to(wx + 26 * j.dirn, 0)
            ctx.set_line_width(9)
            src(ctx, INK)
            ctx.stroke_preserve()
            ctx.set_line_width(5)
            src(ctx, hexc("8a6a4a"))
            ctx.stroke()

    def chest_center(self, j, p):
        hx, hy = j.hip
        T = self.dims["torso"]
        cx = _proj(0, j.cos_t, j.sin_t, 36)
        lx, ly = cx, -T + self.dims["chest_y"]
        a = p.lean * j.dirn
        return hx + lx * math.cos(a) - ly * math.sin(a), hy + lx * math.sin(a) + ly * math.cos(a)

    def light_level(self, p):
        if p.dead or self.cfg["dead"]:
            return 0.0
        k = p.light
        if p.light_flicker > 0:
            t = p.t
            fl = 0.7 + 0.25 * math.sin(t * 17.0 + p.seed) * math.sin(t * 5.3 + 1) + 0.2 * fbm1(t * 7, p.seed + 1)
            k *= lerp(1.0, fl, p.light_flicker)
        return max(0.0, k)

    # ------------------------------------------------------------------ #
    def leg(self, ctx, j, p, near):
        cfg = self.cfg
        hp = j.hp_n if near else j.hp_f
        kn = j.kn_n if near else j.kn_f
        an = j.an_n if near else j.an_f
        toe = j.toe_n if near else j.toe_f
        k = 1.0 if near else 0.8
        limb(ctx, [hp, kn, an], [52, 40, 32], shade(cfg["pants"], k), n=6, seed=11 + near,
             shade_col=alpha(shade(cfg["pants"], 0.7 * k), 0.8), shade_side=-j.dirn)
        felt_boot(ctx, an, kn, toe, j.dirn, shade(cfg["boot"], k), cfg["sole"], None, 1.12, seed=40 + near, speck=False)

    def arm(self, ctx, j, p, near):
        cfg = self.cfg
        sh = j.sh_n if near else j.sh_f
        el = j.el_n if near else j.el_f
        wr = j.wr_n if near else j.wr_f
        k = 1.0 if near else 0.8
        ex, ey = el
        wx, wy = wr
        dx, dy = wx - ex, wy - ey
        L = math.hypot(dx, dy) or 1
        cuff0 = (wx - dx / L * 14, wy - dy / L * 14)
        limb(ctx, [sh, el, cuff0], [50, 42, 40], shade(cfg["coat"], k), n=6, seed=21 + near,
             shade_col=alpha(shade(cfg["coat"], 0.72 * k), 0.85), shade_side=-j.dirn)
        if cfg["coat_style"] in ("long", "sheep"):
            ctx.new_path()
            poly(ctx, tube([cuff0, (wx, wy)], [44, 42]))
            ink(ctx, shade(cfg["trim"], k), lw=0.9, seed=25 + near, wob=0.6)
        ang = math.atan2(dy, dx) - math.pi / 2
        mitten(ctx, wx, wy, ang, 18, shade(cfg["mitt"], k), seed=29 + near, thumb_side=j.dirn if near else -j.dirn)

    def neck(self, ctx, j, p):
        cfg = self.cfg
        hx, hy = j.head
        nx, ny = j.neck
        R = self.dims["head_r"]
        ctx.new_path()
        poly(ctx, tube([(nx, ny + 10), (hx + math.sin(p.head_turn) * 6, hy + R * 0.75)], [R * 0.62, R * 0.58]))
        ink(ctx, shade(cfg["skin"], 0.8), lw=0.9, seed=51)

    # ------------------------------------------------------------------ #
    def torso_outline(self, j, p):
        T = self.dims["torso"]
        c, s = j.cos_t, j.sin_t
        wf = (1 - 0.12 * abs(s)) * self.cfg["width"]
        style = self.cfg["coat_style"]
        hem = 150 if style == "long" else (120 if style == "dress" else 60)
        flare = 1.25 if style in ("long", "dress") else 1.05
        sw = math.sin(p.t * 1.6 + p.seed) * 6 * (1 if style in ("long", "dress") else 0.3)
        L = [(-34, -T + 6), (-74, -T + 26), (-82, -T + 62), (-76, -T + 110), (-70, -60), (-74, -10),
             (-80 * flare + sw, hem * 0.6), (-84 * flare + sw, hem), (-30 + sw, hem + 8), (30 + sw, hem + 8),
             (84 * flare + sw, hem), (80 * flare + sw, hem * 0.6), (74, -10), (70, -60), (76, -T + 110),
             (82, -T + 62), (74, -T + 26), (34, -T + 6)]
        return [(_proj(fx * wf, c, s, 30 if abs(fx) < 60 else 10, 90), y) for fx, y in L], hem

    def torso(self, ctx, ectx, j, p):
        cfg = self.cfg
        hx, hy = j.hip
        T = self.dims["torso"]
        c, s = j.cos_t, j.sin_t
        a = p.lean * j.dirn
        for cc in (ctx, ectx):
            cc.save()
            cc.translate(hx, hy)
            cc.rotate(a)
        pts, hem = self.torso_outline(j, p)

        def path(cc):
            spline(cc, pts, closed=True, n=6)

        X = lambda fx: _proj(fx, c, s, 30, 90)
        ctx.new_path()
        path(ctx)
        src(ctx, cfg["coat"])
        ctx.fill()
        with clipped(ctx, path):
            sd = -j.dirn if abs(s) > 0.05 else -1
            ctx.new_path()
            spline(ctx, [(x + sd * 30, y + 4) for x, y in pts], closed=True, n=6)
            ctx.rectangle(-600, -600, 1200, 1200)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, alpha(shade(cfg["coat"], 0.68), 0.9))
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            style = cfg["coat_style"]
            if style in ("long", "sheep"):
                # центральный борт с меховой опушкой
                ctx.new_path()
                ctx.move_to(X(-8), -T + 4)
                ctx.line_to(X(-6), hem + 10)
                ctx.set_line_width(16)
                src(ctx, cfg["trim"])
                ctx.stroke()
                ctx.set_line_width(1.2)
                src(ctx, alpha(INK, 0.5))
                ctx.move_to(X(-16), -T + 4)
                ctx.line_to(X(-14), hem + 10)
                ctx.stroke()
                # подол с опушкой
                ctx.new_path()
                ctx.move_to(X(-120), hem - 4)
                ctx.line_to(X(120), hem - 4)
                ctx.set_line_width(18)
                src(ctx, cfg["trim"])
                ctx.stroke()
                # пуговицы
                for yy in (-T + 120, -T + 170, -T + 220):
                    circle(ctx, X(4), yy, 5)
                    src(ctx, hexc("3a2a20"))
                    ctx.fill()
            if style == "dress":
                # фартук-передник с вышивкой
                ctx.new_path()
                rrect(ctx, X(-46), -30, X(46) - X(-46), hem + 10, 10)
                ink(ctx, cfg["coat2"], lw=0.7, seed=91, wob=0.5)
                src(ctx, cfg["trim"])
                ctx.set_line_width(3)
                ctx.set_dash([6, 4])
                ctx.move_to(X(-40), hem - 14)
                ctx.line_to(X(40), hem - 14)
                ctx.stroke()
                ctx.set_dash([])
            if cfg["pattern"] == "patches":
                for q in range(3):
                    qx = X(-50 + q * 48)
                    qy = -40 + q * 47
                    ctx.new_path()
                    rrect(ctx, qx - 12, qy - 10, 24, 20, 3)
                    ink(ctx, shade(cfg["coat2"], 0.9 + 0.1 * q), lw=0.6, seed=95 + q, wob=0.5)
            # пояс-кушак
            ctx.new_path()
            ctx.rectangle(-300, -46, 600, 18)
            src(ctx, shade(cfg["coat"], 0.55))
            ctx.fill()
            # складки
            for fx in (-50, -20, 25, 55):
                ctx.new_path()
                ctx.move_to(X(fx), -26)
                ctx.curve_to(X(fx + 6), 20, X(fx - 4), hem * 0.6, X(fx + 8), hem)
                stroke(ctx, lw=0.4, col=alpha(INK, 0.45), seed=fx)
        ctx.new_path()
        path(ctx)
        stroke(ctx, lw=1.05, seed=60)
        # окошко
        wx, wy = X(0) + 6 * s, -T + self.dims["chest_y"]
        if not p.back:
            self.window(ctx, ectx, wx, wy, p, c)
        # шаль/шарф поверх плеч
        if cfg["hat"] == "shawl":
            ctx.new_path()
            ctx.move_to(X(-80), -T + 30)
            ctx.curve_to(X(-40), -T + 90, X(40), -T + 90, X(80), -T + 30)
            ctx.line_to(X(70), -T + 6)
            ctx.curve_to(X(30), -T - 10, X(-30), -T - 10, X(-70), -T + 6)
            ctx.close_path()
            ink(ctx, cfg["shawl_col"], lw=1.0, seed=97, wob=0.8)
        for cc in (ctx, ectx):
            cc.restore()

    def window(self, ctx, ectx, x, y, p, c, R=28):
        cfg = self.cfg
        sx = 0.55 + 0.45 * abs(c)
        k = self.light_level(p)
        with saved(ctx):
            ctx.translate(x, y)
            ctx.scale(sx, 1)
            ctx.new_path()
            circle(ctx, 0, 0, R)
            ink(ctx, hexc("b8924a") if not cfg["pale"] else hexc("6f6a60"), lw=0.9, seed=70, wob=0.4)
            inner = R * 0.74
            if cfg["dead"] or p.dead:
                ctx.new_path()
                circle(ctx, 0, 0, inner)
                ctx.set_source(radial(0, 0, inner, [(0, hexc("050508")), (1, hexc("1a1e28"))]))
                ctx.fill()
            else:
                col = p.light_col
                ctx.new_path()
                circle(ctx, 0, 0, inner)
                ctx.set_source(radial(0, 0, inner, [(0, (1, 1, 0.9, 1)), (0.45, (col[0], col[1], col[2], 1)),
                                                    (1, shade(col, 0.6))]))
                ctx.fill()
            ctx.set_line_width(3)
            src(ctx, hexc("6a5024") if not cfg["pale"] else hexc("3a3a40"))
            ctx.move_to(-inner, 0)
            ctx.line_to(inner, 0)
            ctx.move_to(0, -inner)
            ctx.line_to(0, inner)
            ctx.stroke()
            if cfg["scar"] and (cfg["dead"] or p.dead):
                tong_scar(ctx, R, inner, p.seed)
        if k > 0.001 and not cfg["dead"]:
            col = p.light_col
            with saved(ectx):
                ectx.translate(x, y)
                ectx.scale(sx, 1)
                glow(ectx, 0, 0, 160, col, a=0.5 * k, falloff=2.4)
                glow(ectx, 0, 0, 44, (1, 0.95, 0.8), a=0.85 * k, falloff=1.6)

    # ------------------------------------------------------------------ #
    def head_back(self, ctx, j, p):
        cfg = self.cfg
        hx, hy = j.head
        R = self.dims["head_r"]
        with saved(ctx):
            ctx.translate(hx, hy)
            ctx.rotate(p.head_tilt)
            ctx.new_path()
            ellipse(ctx, 0, 0.1 * R, 0.95 * R, 1.05 * R)
            ink(ctx, shade(cfg["skin"], 0.8), lw=1.0, seed=290)
            col = cfg["shawl_col"] if cfg["hat"] == "shawl" else (cfg["hat_col"] if cfg["hat"] in ("ushanka", "cap") else cfg["hair"])
            ctx.new_path()
            spline(ctx, [(-1.05 * R, 0.4 * R), (-1.0 * R, -0.7 * R), (0, -1.15 * R), (1.0 * R, -0.7 * R), (1.05 * R, 0.4 * R),
                         (0.6 * R, 0.85 * R), (-0.6 * R, 0.85 * R)], closed=True, n=5)
            ink(ctx, col, lw=1.0, seed=291)

    def head(self, ctx, ectx, j, p):
        if p.back:
            return self.head_back(ctx, j, p)
        cfg = self.cfg
        hx, hy = j.head
        R = self.dims["head_r"]
        th = p.head_turn
        c, s = math.cos(th), math.sin(th)
        f = p.face
        look = clamp(p.head_look, -1, 1)
        for cc in (ctx, ectx):
            cc.save()
            cc.translate(hx, hy)
            cc.rotate(p.head_tilt)
        skin = cfg["skin"]
        hair = cfg["hair"]
        # волосы сзади / платок сзади
        if cfg["hat"] == "shawl":
            ctx.new_path()
            spline(ctx, [(-1.15 * R - s * 0.2 * R, 0.2 * R), (-1.1 * R, -0.7 * R), (0, -1.25 * R), (1.1 * R, -0.7 * R),
                         (1.15 * R - s * 0.2 * R, 0.2 * R), (0.9 * R, 1.2 * R), (-0.9 * R, 1.2 * R)], closed=True, n=5)
            ink(ctx, cfg["shawl_col"], lw=1.0, seed=300)
        elif cfg["pale"]:
            sw = 0.05 * R * math.sin(p.t * 0.7 + p.seed)
            for q in range(9):
                x0 = (-0.95 + q * 0.24) * R
                L = (1.3 + 0.5 * rnd(q, p.seed + 7)) * R
                ctx.new_path()
                clump(ctx, (x0 * 0.9, -0.7 * R), (x0 * 1.12 + sw * (1 + q % 3), -0.7 * R + L), 0.32 * R,
                      0.06 * (1 if q % 2 else -1), fill=shade(hair, 0.55 + 0.1 * (q % 3)), lw=0.7, seed=300 + q)
        elif cfg["female"]:
            ctx.new_path()
            ln = 0.9
            spline(ctx, [(-1.05 * R, 0), (-1.0 * R, -0.75 * R), (0, -1.12 * R), (1.0 * R, -0.75 * R), (1.05 * R, 0),
                         (1.0 * R, ln * R), (0.7 * R, (ln - 0.1) * R), (-0.7 * R, (ln - 0.1) * R), (-1.0 * R, ln * R)],
                   closed=True, n=5)
            ink(ctx, shade(hair, 0.8), lw=1.0, seed=301)
        # лицо: у взрослых длиннее
        base = [(0, -1.0), (0.62, -0.9), (0.9, -0.5), (0.95, 0.0), (0.9, 0.42), (0.72, 0.78), (0.38, 1.02),
                (0.0, 1.08), (-0.38, 1.02), (-0.72, 0.78), (-0.9, 0.42), (-0.95, 0.0), (-0.9, -0.5), (-0.62, -0.9)]
        if cfg["pale"]:
            base = [(x * (0.84 if y > 0.2 else 0.9), y * 1.12) for x, y in base]
        pts = []
        for x, y in base:
            kx = 1 - 0.06 * abs(s) if x * s > 0 else 1 + 0.04 * abs(s)
            pts.append(((x * kx + s * 0.16 * max(0, y + 0.1)) * R, y * R))

        def face_path(cc):
            spline(cc, pts, closed=True, n=6)

        ctx.new_path()
        face_path(ctx)
        src(ctx, skin)
        ctx.fill()
        with clipped(ctx, face_path):
            sd = -1 if s >= 0 else 1
            ctx.new_path()
            face_path(ctx)
            ctx.translate(-sd * 0.18 * R, 0)
            face_path(ctx)
            ctx.translate(sd * 0.18 * R, 0)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, alpha(shade(skin, 0.75), 0.6))
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            if not cfg["pale"]:
                for sx in (-1, 1):
                    bx = (sx * 0.52 * c + s * 0.5) * R
                    ctx.set_source(radial(bx, 0.48 * R, 0.25 * R, [(0, (0.9, 0.45, 0.4, 0.35)), (1, (0.9, 0.45, 0.4, 0))]))
                    ctx.paint()
            else:
                # провалы глаз и впалые щёки
                for sx in (-1, 1):
                    bx = (sx * 0.36 * c + s * 0.7) * R
                    ctx.set_source(radial(bx, 0.1 * R, 0.36 * R, [(0, (0.12, 0.14, 0.24, 0.95)), (0.6, (0.2, 0.22, 0.34, 0.6)),
                                                                  (1, (0.25, 0.28, 0.4, 0))]))
                    ctx.paint()
                    cx_ = (sx * 0.5 * c + s * 0.55) * R
                    with saved(ctx):
                        ctx.translate(cx_, 0.58 * R)
                        ctx.scale(0.16 * R, 0.34 * R)
                        ctx.set_source(radial(0, 0, 1, [(0, (0.2, 0.22, 0.34, 0.6)), (1, (0.2, 0.22, 0.34, 0))]))
                        ctx.arc(0, 0, 1, 0, TAU)
                        ctx.fill()
                # серые губы-трещинки
                src(ctx, alpha(hexc("5a6070"), 0.6))
                ctx.set_line_width(0.015 * R)
                for q in range(4):
                    xx = (s * 0.92 - 0.12 + q * 0.08) * R
                    ctx.move_to(xx, 0.78 * R)
                    ctx.line_to(xx + 0.01 * R, 0.88 * R)
                ctx.stroke()
            if cfg["old"] > 0:
                src(ctx, alpha(shade(skin, 0.6), 0.6 * cfg["old"]))
                ctx.set_line_width(0.025 * R)
                for sx in (-1, 1):
                    bx = (sx * 0.62 * c + s * 0.4) * R
                    ctx.move_to(bx, 0.05 * R)
                    ctx.line_to(bx + sx * 0.12 * R, 0.0)
                    ctx.move_to(bx, 0.12 * R)
                    ctx.line_to(bx + sx * 0.12 * R, 0.14 * R)
                for q in range(3):
                    yy = -0.55 * R + q * 0.1 * R
                    ctx.move_to(s * 0.3 * R - 0.35 * R, yy)
                    ctx.curve_to(s * 0.3 * R - 0.1 * R, yy - 0.04 * R, s * 0.3 * R + 0.1 * R, yy - 0.04 * R, s * 0.3 * R + 0.35 * R, yy)
                ctx.stroke()
        ctx.new_path()
        face_path(ctx)
        stroke(ctx, lw=1.05, seed=310)

        def fx(x, depth):
            return (x * c + s * depth) * R

        eye_y = (0.1 - 0.06 * look) * R
        for side in (-1, 1):
            far = side * s > 0
            rx = 0.16 * R * (c * 0.7 + 0.3 if far else 1)
            ex = fx(side * 0.36, 0.78)
            op = f.open_l if side < 0 else f.open_r
            if cfg["pale"]:
                gk = clamp(f.pupil)
                eg = cfg["eye_glow"]
                if eg is None:
                    eye(ctx, ectx, ex, eye_y, rx * 1.15, 0.19 * R, op, 0, 0, (0.85, 0.95, 1, 1), skin, side=side, pupil=0,
                        lashes=0, seed=320 + side, iris_r=0.0, dead=True, hl=0.0,
                        white=mix((0.45, 0.5, 0.6, 1), (0.92, 0.98, 1.0, 1), gk))
                    circle(ectx, ex, eye_y, rx * 2.4)
                    ectx.set_source(radial(ex, eye_y, rx * 2.4, [(0, (0.75, 0.92, 1.0, 0.75 * gk)), (0.4, (0.6, 0.8, 1.0, 0.25 * gk)),
                                                                 (1, (0.6, 0.8, 1.0, 0))]))
                    ectx.fill()
                else:
                    # живые янтарные глаза среди Погасших
                    eye(ctx, ectx, ex, eye_y, rx * 1.15, 0.19 * R, op, f.gaze_x, f.gaze_y, eg, skin, side=side,
                        pupil=0.7, lashes=1, seed=320 + side, iris_r=0.7, hl=1.0, white=(0.85, 0.9, 0.95, 1))
                    circle(ectx, ex, eye_y, rx * 2.2)
                    ectx.set_source(radial(ex, eye_y, rx * 2.2, [(0, (eg[0], eg[1], eg[2], 0.55 * gk)), (0.5, (eg[0], eg[1], eg[2], 0.18 * gk)),
                                                                 (1, (eg[0], eg[1], eg[2], 0))]))
                    ectx.fill()
            else:
                eye(ctx, ectx, ex, eye_y, rx, 0.17 * R, op * (0.85 if cfg["old"] else 1), f.gaze_x, f.gaze_y,
                    cfg["eye_col"], skin, side=side, pupil=f.pupil, lashes=1 if cfg["female"] else 0,
                    seed=320 + side, iris_r=0.7)
            brow(ctx, fx(side * 0.36, 0.8), (-0.2 - 0.05 * look) * R, 0.34 * R * (c * 0.7 + 0.3 if far else 1),
                 0.09 * R, f.brow_l if side < 0 else f.brow_r, f.worry, f.angry, side,
                 col=shade(hair, 0.6) if not cfg["pale"] else (0.7, 0.75, 0.8, 1), seed=330 + side)
        # нос
        nx, ny = fx(0, 1.02), (0.42 - 0.04 * look) * R
        sgn = 1 if s >= 0 else -1
        ctx.new_path()
        if cfg["nose"] == "long":
            ctx.move_to(nx - sgn * 0.12 * R, ny - 0.42 * R)
            ctx.curve_to(nx + sgn * 0.08 * R, ny - 0.2 * R, nx + sgn * 0.24 * R, ny, nx + sgn * 0.12 * R, ny + 0.12 * R)
            ctx.curve_to(nx, ny + 0.18 * R, nx - sgn * 0.12 * R, ny + 0.12 * R, nx - sgn * 0.1 * R, ny + 0.06 * R)
        else:
            ctx.move_to(nx - sgn * 0.06 * R, ny - 0.3 * R)
            ctx.curve_to(nx + sgn * 0.02 * R, ny - 0.1 * R, nx + sgn * 0.2 * R, ny - 0.05 * R, nx + sgn * 0.16 * R, ny + 0.1 * R)
            ctx.curve_to(nx + sgn * 0.08 * R, ny + 0.18 * R, nx - sgn * 0.1 * R, ny + 0.16 * R, nx - sgn * 0.12 * R, ny + 0.08 * R)
        stroke(ctx, lw=0.9, seed=340)
        if not cfg["pale"]:
            ctx.set_source(radial(nx + sgn * 0.06 * R, ny + 0.02 * R, 0.14 * R, [(0, (0.9, 0.45, 0.42, 0.45)),
                                                                                 (1, (0.9, 0.45, 0.42, 0))]))
            circle(ctx, nx, ny, 0.2 * R)
            ctx.fill()
        # борода/усы
        my = (0.72 - 0.04 * look) * R
        mx = fx(0, 0.92)
        if cfg["beard"] == "full":
            ctx.new_path()
            spline(ctx, [(fx(-0.85, 0.3), 0.2 * R), (fx(-0.7, 0.6), 0.85 * R), (mx, 1.35 * R), (fx(0.7, 0.6), 0.85 * R),
                         (fx(0.85, 0.3), 0.2 * R), (fx(0.5, 0.8), 0.62 * R), (mx, 0.58 * R), (fx(-0.5, 0.8), 0.62 * R)],
                   closed=True, n=5)
            ink(ctx, cfg["beard_col"], lw=0.9, seed=350, wob=1.2)
            src(ctx, alpha(shade(cfg["beard_col"], 0.7), 0.7))
            ctx.set_line_width(0.02 * R)
            for q in range(6):
                bx = fx(-0.5 + q * 0.2, 0.8)
                ctx.move_to(bx, 0.75 * R)
                ctx.line_to(bx + 0.02 * R, 1.05 * R)
            ctx.stroke()
        mouth(ctx, mx, my, 0.3 * R, f.mouth_open, f.mouth_wide, f.smile, f.tremble, p.t, seed=360,
              inner=hexc("3a1418") if not cfg["pale"] else hexc("101018"))
        if cfg["beard"] in ("full", "moustache"):
            for sx in (-1, 1):
                ctx.new_path()
                clump(ctx, (mx, my - 0.1 * R), (mx + sx * 0.32 * R, my + 0.12 * R), 0.16 * R, -sx * 0.15,
                      fill=cfg["beard_col"], lw=0.8, seed=370 + sx)
        # волосы спереди / головной убор
        hat = cfg["hat"]
        if hat == "ushanka":
            ctx.new_path()
            spline(ctx, [(-1.1 * R, -0.25 * R), (-1.05 * R, -0.9 * R), (0, -1.35 * R), (1.05 * R, -0.9 * R),
                         (1.1 * R, -0.25 * R), (0.6 * R, -0.42 * R), (-0.6 * R, -0.42 * R)], closed=True, n=5)
            ink(ctx, cfg["hat_col"], lw=1.0, seed=380, wob=1.4)
            for sx in (-1, 1):
                if sx * s > 0.4:
                    continue
                ctx.new_path()
                rrect(ctx, sx * 0.85 * R - 0.25 * R - s * 0.3 * R, -0.45 * R, 0.5 * R, 0.95 * R, 0.2 * R)
                ink(ctx, shade(cfg["hat_col"], 1.12), lw=0.9, seed=385 + sx, wob=1.2)
            ctx.new_path()
            rrect(ctx, -0.95 * R + s * 0.2 * R, -0.62 * R, 1.9 * R, 0.32 * R, 0.14 * R)
            ink(ctx, shade(cfg["hat_col"], 1.2), lw=0.9, seed=389, wob=1.4)
        elif hat == "cap":
            ctx.new_path()
            spline(ctx, [(-1.02 * R, -0.3 * R), (-0.9 * R, -1.0 * R), (0.1 * R, -1.42 * R), (0.95 * R, -1.0 * R),
                         (1.02 * R, -0.3 * R)], closed=True, n=5)
            ink(ctx, cfg["hat_col"], lw=1.0, seed=390)
            src(ctx, alpha(shade(cfg["hat_col"], 0.7), 0.8))
            ctx.set_line_width(0.04 * R)
            for q in range(5):
                xx = -0.8 * R + q * 0.4 * R
                ctx.move_to(xx, -0.35 * R)
                ctx.line_to(xx * 0.4, -1.2 * R)
            ctx.stroke()
            ctx.new_path()
            rrect(ctx, -1.05 * R, -0.45 * R, 2.1 * R, 0.24 * R, 0.1 * R)
            ink(ctx, shade(cfg["hat_col"], 1.15), lw=0.9, seed=391)
            circle(ctx, 0.1 * R, -1.45 * R, 0.16 * R)
            ink(ctx, cfg["trim"], lw=0.8, seed=392)
        elif hat == "shawl":
            ctx.new_path()
            spline(ctx, [(-1.05 * R, 0.3 * R), (-1.0 * R, -0.75 * R), (0, -1.22 * R), (1.0 * R, -0.75 * R),
                         (1.05 * R, 0.3 * R), (0.82 * R, -0.3 * R), (0, -0.62 * R), (-0.82 * R, -0.3 * R)], closed=True, n=5)
            ink(ctx, cfg["shawl_col"], lw=1.0, seed=393)
            src(ctx, alpha(cfg["trim"], 0.8))
            for q in range(7):
                a = math.pi * (1.1 + q * 0.12)
                circle(ctx, math.cos(a) * 0.9 * R, math.sin(a) * 0.9 * R - 0.1 * R, 0.05 * R)
                ctx.fill()
        elif hat == "hood":
            pass
        else:
            ctx.new_path()
            hl = -0.45 if cfg["old"] < 0.5 else -0.62
            spline(ctx, [(-1.0 * R, 0.0), (-1.0 * R, -0.7 * R), (0, -1.1 * R), (1.0 * R, -0.7 * R), (1.0 * R, 0.0),
                         (0.85 * R, -0.3 * R), (0.5 * R + s * 0.3 * R, hl * R), (-0.5 * R + s * 0.3 * R, hl * R),
                         (-0.85 * R, -0.3 * R)], closed=True, n=5)
            ink(ctx, hair, lw=1.0, seed=395, wob=1.0)
            if cfg["pale"]:
                sw = 0.04 * R * math.sin(p.t * 0.6 + p.seed)
                for q in range(5):
                    x0 = (-0.55 + q * 0.27 + 0.1 * rnd(q, p.seed)) * R + s * 0.4 * R
                    L = (0.8 + 0.7 * rnd(q, p.seed + 3)) * R
                    ctx.new_path()
                    clump(ctx, (x0, -0.95 * R), (x0 + sw + 0.05 * R * (q - 2), -0.95 * R + L), 0.14 * R,
                          0.05 * (1 if q % 2 else -1), fill=shade(hair, 0.75), lw=0.6, seed=340 + q)
            if False:
                # длинные пряди
                src(ctx, alpha(shade(hair, 1.2), 0.8))
                ctx.set_line_width(0.04 * R)
                for q in range(6):
                    xx = (-0.9 + q * 0.36) * R
                    w = 0.05 * R * math.sin(p.t * 0.8 + q)
                    ctx.move_to(xx, -0.4 * R)
                    ctx.curve_to(xx + w, 0.2 * R, xx - w, 0.8 * R, xx + w * 2, 1.3 * R)
                ctx.stroke()
        for cc in (ctx, ectx):
            cc.restore()


# =========================================================================== #
# Погасший
# =========================================================================== #
def tong_scar(ctx, R, inner, seed=0):
    """Следы латунных щипцов: два ожога-полумесяца по бокам окошка, трещины на тёмном стекле, иней."""
    for side in (-1, 1):
        cx = side * (R + 5)
        ctx.new_path()
        ctx.move_to(cx - side * 2, -13)
        ctx.curve_to(cx + side * 9, -8, cx + side * 9, 8, cx - side * 2, 13)
        ctx.curve_to(cx + side * 3, 6, cx + side * 3, -6, cx - side * 2, -13)
        ctx.close_path()
        src(ctx, (0.72, 0.5, 0.55, 0.85))
        ctx.fill_preserve()
        ctx.set_line_width(1.2)
        src(ctx, alpha(INK, 0.7))
        ctx.stroke()
        # стянутые рубцы
        src(ctx, (0.85, 0.66, 0.7, 0.8))
        ctx.set_line_width(1.0)
        for q in range(3):
            yy = -7 + q * 7
            ctx.move_to(cx + side * 3, yy)
            ctx.line_to(cx + side * 12, yy + (q - 1) * 3)
        ctx.stroke()
    # трещины на стекле
    src(ctx, (0.6, 0.66, 0.78, 0.7))
    ctx.set_line_width(0.9)
    for q in range(4):
        a = rnd(q, seed + 40) * TAU
        ctx.move_to(0, 0)
        r1 = inner * (0.5 + 0.4 * rnd(q, seed + 41))
        ctx.line_to(math.cos(a) * r1 * 0.5 + 2, math.sin(a) * r1 * 0.5)
        ctx.line_to(math.cos(a + 0.2) * r1, math.sin(a + 0.2) * r1)
    ctx.stroke()
    # иней вокруг
    for q in range(16):
        a = rnd(q, seed + 50) * TAU
        rr = R * (0.9 + 0.7 * rnd(q, seed + 51))
        circle(ctx, math.cos(a) * rr, math.sin(a) * rr, 0.8 + 1.4 * rnd(q, seed + 52))
        src(ctx, (0.9, 0.95, 1.0, 0.75))
        ctx.fill()


def extinguished(seed=0, **kw):
    pal = [hexc("5a5a62"), hexc("4a4f5a"), hexc("62584e"), hexc("4e5450"), hexc("5d5060")]
    d = dict(skin=hexc("a9b9c8"), hair=hexc("5a6070"), coat=pal[seed % len(pal)], coat2=shade(pal[(seed + 2) % len(pal)], 1.1),
             trim=hexc("7a7a80"), pants=hexc("3a3c44"), boot=hexc("3a3a40"), mitt=hexc("8a96a4"), pale=True, dead=True,
             coat_style="long", width=0.85 + 0.15 * rnd(seed, 3), height=0.95 + 0.12 * rnd(seed, 4),
             female=rnd(seed, 5) > 0.5, pattern="patches" if seed % 3 == 0 else None)
    d.update(kw)
    return Adult(**d)


# =========================================================================== #
# Отец — Гордей, стеклодув
# =========================================================================== #
FATHER = dict(thigh=126, shin=118, ankle=20, torso=236, sh_w=80, hip_w=30, upper=104, fore=94, head_r=76, neck=26,
              sh_drop=24, chest_d=36, chest_y=84)

FC = dict(skin=hexc("d9a27c"), skin_sh=hexc("b07a5c"), hair=hexc("4a3830"), grey=hexc("a9a29a"),
          sweater=hexc("4e627c"), sweater_sh=hexc("394a60"), apron=hexc("7c4c2c"), apron_sh=hexc("5a341c"),
          brass=hexc("c9a04e"), lens=hexc("2c3a3c"), pants=hexc("3a3440"), boot=hexc("3c2e26"),
          scar=hexc("e89a8a"), glass_eye=hexc("8fb7d6"), eye=hexc("5a4632"))


class Father(Adult):
    def __init__(self):
        super().__init__(skin=FC["skin"], hair=FC["hair"], coat=FC["sweater"], pants=FC["pants"], boot=FC["boot"])
        self.dims = dict(FATHER)

    def arm(self, ctx, j, p, near):
        sh = j.sh_n if near else j.sh_f
        el = j.el_n if near else j.el_f
        wr = j.wr_n if near else j.wr_f
        k = 1.0 if near else 0.8
        # свитер до локтя (рукава закатаны), дальше — голое предплечье
        ex, ey = el
        wx, wy = wr
        sx, sy = sh
        roll = (ex + (wx - ex) * 0.12, ey + (wy - ey) * 0.12)
        limb(ctx, [(sx, sy), (ex, ey), roll], [54, 48, 50], shade(FC["sweater"], k), n=5, seed=21 + near,
             shade_col=alpha(shade(FC["sweater_sh"], k), 0.9), shade_side=-j.dirn)
        P, ws = limb(ctx, [roll, (wx, wy)], [36, 30], shade(FC["skin"], k), n=4, seed=23 + near)
        # волоски и шрам от ожога на предплечье
        with clipped(ctx, lambda cc: poly(cc, tube(P, ws))):
            src(ctx, alpha(shade(FC["skin"], 0.55), 0.6))
            ctx.set_line_width(1.0)
            for q in range(10):
                u = q / 10
                px = lerp(roll[0], wx, u) + 6 * math.sin(q * 2.3)
                py = lerp(roll[1], wy, u) + 4 * math.cos(q * 1.7)
                ctx.move_to(px, py)
                ctx.line_to(px + 3, py + 4)
            ctx.stroke()
            if near:
                ellipse(ctx, lerp(roll[0], wx, 0.55), lerp(roll[1], wy, 0.55), 12, 7, 0.6)
                src(ctx, alpha(FC["scar"], 0.85))
                ctx.fill()
        # закатанный валик рукава
        ctx.new_path()
        dx, dy = wx - ex, wy - ey
        L = math.hypot(dx, dy) or 1
        r2 = (roll[0] + dx / L * 6, roll[1] + dy / L * 6)
        poly(ctx, tube([roll, r2], [56, 54]))
        ink(ctx, shade(FC["sweater"], 1.1 * k), lw=0.9, seed=26 + near, wob=0.6)
        ang = math.atan2(dy, dx) - math.pi / 2
        hand = j.hand_n if near else j.hand_f
        kind = {"mitt": "relaxed", "open": "relaxed"}.get(hand, hand)
        hand_skin(ctx, wx, wy, ang, 19, shade(FC["skin"], k), kind=kind, seed=29 + near,
                  thumb_side=j.dirn if near else -j.dirn, scars=near)

    def torso_outline(self, j, p):
        T = self.dims["torso"]
        c, s = j.cos_t, j.sin_t
        wf = 1 - 0.12 * abs(s)
        L = [(-34, -T + 6), (-80, -T + 26), (-88, -T + 66), (-80, -T + 120), (-70, -60), (-72, -10), (-74, 30),
             (-30, 40), (30, 40), (74, 30), (72, -10), (70, -60), (80, -T + 120), (88, -T + 66), (80, -T + 26), (34, -T + 6)]
        return [(_proj(fx * wf, c, s, 30 if abs(fx) < 60 else 10, 95), y) for fx, y in L], 40

    def torso(self, ctx, ectx, j, p):
        hx, hy = j.hip
        T = self.dims["torso"]
        c, s = j.cos_t, j.sin_t
        a = p.lean * j.dirn
        for cc in (ctx, ectx):
            cc.save()
            cc.translate(hx, hy)
            cc.rotate(a)
        pts, hem = self.torso_outline(j, p)
        X = lambda fx: _proj(fx, c, s, 32, 95)

        def path(cc):
            spline(cc, pts, closed=True, n=6)

        ctx.new_path()
        path(ctx)
        src(ctx, FC["sweater"])
        ctx.fill()
        with clipped(ctx, path):
            # вязка «косами»
            src(ctx, alpha(FC["sweater_sh"], 0.9))
            ctx.set_line_width(2.2)
            for q in range(-4, 5):
                bx = X(q * 22)
                for yy in range(-T + 30, 40, 18):
                    ctx.move_to(bx - 6, yy)
                    ctx.curve_to(bx - 6, yy + 6, bx + 6, yy + 8, bx + 6, yy + 16)
                    ctx.move_to(bx + 6, yy)
                    ctx.curve_to(bx + 6, yy + 5, bx + 2, yy + 7, bx + 1, yy + 8)
            ctx.stroke()
            sd = -j.dirn if abs(s) > 0.05 else -1
            ctx.new_path()
            spline(ctx, [(x + sd * 30, y + 4) for x, y in pts], closed=True, n=6)
            ctx.rectangle(-600, -600, 1200, 1200)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, alpha(FC["sweater_sh"], 0.75))
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        ctx.new_path()
        path(ctx)
        stroke(ctx, lw=1.05, seed=60)
        # горловина свитера
        ctx.new_path()
        ellipse(ctx, X(0), -T + 8, 46, 16)
        ink(ctx, shade(FC["sweater"], 1.12), lw=0.9, seed=61)
        # кожаный фартук: нагрудник + юбка до колен
        apron = [(X(-48), -T + 50), (X(48), -T + 50), (X(56), -60), (X(78), -20), (X(84), 150), (X(-84), 150),
                 (X(-78), -20), (X(-56), -60)]

        def apath(cc):
            spline(cc, apron, closed=True, n=3)

        ctx.new_path()
        apath(ctx)
        src(ctx, FC["apron"])
        ctx.fill()
        with clipped(ctx, apath):
            # подпалины
            for q in range(7):
                ex_, ey_ = X(-60 + 120 * rnd(q, 11)), -T + 80 + (T + 50) * rnd(q, 12)
                ctx.set_source(radial(ex_, ey_, 14, [(0, (0.12, 0.06, 0.03, 0.85)), (1, (0.12, 0.06, 0.03, 0))]))
                circle(ctx, ex_, ey_, 14)
                ctx.fill()
            # потёртости
            src(ctx, alpha(shade(FC["apron"], 1.3), 0.5))
            ctx.set_line_width(1.2)
            for q in range(12):
                ex_, ey_ = X(-70 + 140 * rnd(q, 21)), -40 + 180 * rnd(q, 22)
                ctx.move_to(ex_, ey_)
                ctx.line_to(ex_ + 8, ey_ + 2)
            ctx.stroke()
            sd = -j.dirn if abs(s) > 0.05 else -1
            ctx.new_path()
            spline(ctx, [(x + sd * 24, y + 2) for x, y in apron], closed=True, n=3)
            ctx.rectangle(-600, -600, 1200, 1200)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, alpha(FC["apron_sh"], 0.8))
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            # строчка по краю
            ctx.set_dash([5, 4])
            src(ctx, alpha(hexc("e0c08a"), 0.7))
            ctx.set_line_width(1.4)
            spline(ctx, [(x * 0.94, y * 0.97 + 4) for x, y in apron], closed=True, n=3)
            ctx.stroke()
            ctx.set_dash([])
            # карман с инструментами
            px, py = X(30), 10
            ctx.new_path()
            rrect(ctx, px - 30, py, 60, 46, 6)
            ink(ctx, shade(FC["apron"], 0.88), lw=0.8, seed=62)
        # инструменты торчат из кармана (поверх фартука)
        px, py = X(30), 10
        ctx.new_path()
        rrect(ctx, px - 18, py - 40, 7, 46, 3)
        ink(ctx, hexc("8a8a92"), lw=0.7, seed=63)
        ctx.new_path()
        rrect(ctx, px + 4, py - 30, 10, 36, 3)
        ink(ctx, hexc("a07040"), lw=0.7, seed=64)
        ctx.new_path()
        apath(ctx)
        stroke(ctx, lw=1.0, seed=65)
        # лямка через шею
        for sx in (-1, 1):
            ctx.new_path()
            ctx.move_to(X(sx * 44), -T + 52)
            ctx.line_to(X(sx * 30), -T + 4)
            ctx.set_line_width(10)
            src(ctx, INK)
            ctx.stroke_preserve()
            ctx.set_line_width(6)
            src(ctx, FC["apron_sh"])
            ctx.stroke()
        # окошко на нагруднике
        wx, wy = X(0) + 6 * s, -T + self.dims["chest_y"]
        self.window(ctx, ectx, wx, wy, p, c, R=30)
        for cc in (ctx, ectx):
            cc.restore()

    def head(self, ctx, ectx, j, p):
        hx, hy = j.head
        R = self.dims["head_r"]
        th = p.head_turn
        c, s = math.cos(th), math.sin(th)
        f = p.face
        look = clamp(p.head_look, -1, 1)
        t = p.t
        for cc in (ctx, ectx):
            cc.save()
            cc.translate(hx, hy)
            cc.rotate(p.head_tilt)
        skin = FC["skin"]
        sgn = 1 if s >= 0 else -1
        # хвостик сзади
        tx = -sgn * (0.95 * R * c * 0.3 + 0.75 * R * abs(s))
        pts = tail_points(tx, -0.1 * R, 0.7 * R, 5, t, -sgn * 0.5, p.wind * 0.3, 0, p.seed + 31, stiff=0.7, wave=0.1)
        ctx.new_path()
        poly(ctx, tube(catmull(pts, 4), resample_widths([0.22 * R, 0.2 * R, 0.12 * R], 17)))
        ink(ctx, FC["hair"], lw=0.8, seed=400)
        circle(ctx, pts[1][0], pts[1][1], 0.08 * R)
        src(ctx, hexc("8a2a2a"))
        ctx.fill()
        # вытянутое лицо с тяжёлой челюстью
        base = [(0, -1.0), (0.62, -0.92), (0.88, -0.5), (0.9, 0.0), (0.92, 0.5), (0.82, 0.92), (0.5, 1.2),
                (0.0, 1.28), (-0.5, 1.2), (-0.82, 0.92), (-0.92, 0.5), (-0.9, 0.0), (-0.88, -0.5), (-0.62, -0.92)]
        P = []
        for x, y in base:
            kx = 1 - 0.07 * abs(s) if x * s > 0 else 1 + 0.04 * abs(s)
            P.append(((x * kx + s * 0.16 * max(0, y + 0.1)) * R, y * R))

        def face_path(cc):
            spline(cc, P, closed=True, n=6)

        ctx.new_path()
        face_path(ctx)
        src(ctx, skin)
        ctx.fill()
        with clipped(ctx, face_path):
            sd = -sgn
            ctx.new_path()
            face_path(ctx)
            ctx.translate(-sd * 0.2 * R, 0)
            face_path(ctx)
            ctx.translate(sd * 0.2 * R, 0)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, alpha(FC["skin_sh"], 0.65))
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            # щетина
            src(ctx, alpha(hexc("4a3a34"), 0.55))
            for q in range(90):
                ux = -0.85 + 1.7 * rnd(q, 401)
                uy = 0.55 + 0.7 * rnd(q, 402)
                if abs(ux) > 0.95 - (uy - 0.5) * 0.5:
                    continue
                circle(ctx, (ux * c + s * 0.8) * R, uy * R, 0.012 * R + 0.006 * R * rnd(q, 403))
                ctx.fill()
            # шрам-ожог на левой щеке (правая на экране)
            bx = (0.55 * c + s * 0.6) * R
            if 0.55 * s > -0.4:
                ctx.new_path()
                spline(ctx, [(bx - 0.12 * R, 0.35 * R), (bx + 0.05 * R, 0.28 * R), (bx + 0.2 * R, 0.4 * R),
                             (bx + 0.18 * R, 0.68 * R), (bx + 0.02 * R, 0.82 * R), (bx - 0.14 * R, 0.62 * R)], closed=True, n=4)
                src(ctx, alpha(FC["scar"], 0.8))
                ctx.fill_preserve()
                src(ctx, alpha(hexc("9a5a4a"), 0.7))
                ctx.set_line_width(0.012 * R)
                ctx.stroke()
                src(ctx, (1, 0.9, 0.85, 0.5))
                circle(ctx, bx + 0.02 * R, 0.45 * R, 0.03 * R)
                ctx.fill()
            # морщины-«гусиные лапки» и мешки под глазами
            src(ctx, alpha(FC["skin_sh"], 0.9))
            ctx.set_line_width(0.018 * R)
            for side in (-1, 1):
                ex = (side * 0.36 * c + s * 0.78) * R
                ctx.move_to(ex - 0.13 * R, 0.24 * R)
                ctx.curve_to(ex - 0.05 * R, 0.3 * R, ex + 0.05 * R, 0.3 * R, ex + 0.13 * R, 0.24 * R)
                ox = ex + side * 0.2 * R
                for q in range(3):
                    ctx.move_to(ox, 0.04 * R + q * 0.06 * R)
                    ctx.line_to(ox + side * 0.1 * R, 0.0 + q * 0.08 * R)
            ctx.stroke()
        ctx.new_path()
        face_path(ctx)
        stroke(ctx, lw=1.1, seed=410)
        # ухо
        ex = -sgn * (0.88 * R * c + 0.12 * R * abs(s))
        ctx.new_path()
        ellipse(ctx, ex, 0.1 * R, 0.14 * R, 0.24 * R, -sgn * 0.15)
        ink(ctx, skin, lw=0.9, seed=411, wob=0.5)
        # откушенный край уха
        ctx.new_path()
        circle(ctx, ex - sgn * 0.09 * R, -0.1 * R, 0.06 * R)
        src(ctx, alpha(FC["skin_sh"], 1.0))
        ctx.fill()

        def fx(x, depth):
            return (x * c + s * depth) * R

        eye_y = (0.12 - 0.06 * look) * R
        for side in (-1, 1):
            far = side * s > 0
            rx = 0.15 * R * (c * 0.7 + 0.3 if far else 1)
            ex = fx(side * 0.36, 0.8)
            op = (f.open_l if side < 0 else f.open_r) * 0.9
            glass = side == 1   # левый глаз отца — стеклянный, выдутый им самим
            gx = f.gaze_x if not glass else 0.25
            gy = f.gaze_y if not glass else -0.2
            # тёмные круги
            ctx.set_source(radial(ex, eye_y + 0.06 * R, 0.24 * R, [(0, (0.35, 0.2, 0.2, 0.35)), (1, (0.35, 0.2, 0.2, 0))]))
            circle(ctx, ex, eye_y + 0.06 * R, 0.24 * R)
            ctx.fill()
            eye(ctx, ectx, ex, eye_y, rx, 0.15 * R, op, gx, gy, FC["glass_eye"] if glass else FC["eye"], skin,
                side=side, pupil=f.pupil, lashes=0, seed=420 + side, iris_r=0.72, glass=glass)
            brow(ctx, fx(side * 0.36, 0.82), (-0.14 - 0.05 * look) * R, 0.38 * R * (c * 0.7 + 0.3 if far else 1),
                 0.12 * R, f.brow_l if side < 0 else f.brow_r, f.worry, f.angry, side, col=hexc("3a2a24"), seed=430 + side)
        # большой нос с горбинкой (был сломан)
        nx, ny = fx(0, 1.05), (0.5 - 0.04 * look) * R
        tipx = nx + sgn * 0.12 * R
        ctx.new_path()
        ellipse(ctx, tipx, ny + 0.02 * R, 0.15 * R, 0.13 * R)
        ink(ctx, shade(skin, 1.03), lw=0.9, seed=440, wob=0.4)
        ctx.new_path()
        ellipse(ctx, nx - sgn * 0.06 * R, ny + 0.08 * R, 0.09 * R, 0.07 * R)
        ink(ctx, shade(skin, 0.97), lw=0.8, seed=441, wob=0.3)
        ctx.new_path()
        ctx.move_to(nx - sgn * 0.06 * R, ny - 0.5 * R)
        ctx.curve_to(nx + sgn * 0.06 * R, ny - 0.38 * R, nx + sgn * 0.0 * R, ny - 0.28 * R, nx + sgn * 0.1 * R, ny - 0.2 * R)
        ctx.curve_to(nx + sgn * 0.2 * R, ny - 0.12 * R, nx + sgn * 0.22 * R, ny - 0.06 * R, tipx + sgn * 0.12 * R, ny - 0.02 * R)
        stroke(ctx, lw=0.9, seed=442)
        ctx.set_source(radial(tipx, ny, 0.16 * R, [(0, (0.85, 0.4, 0.35, 0.5)), (1, (0.85, 0.4, 0.35, 0))]))
        circle(ctx, tipx, ny, 0.16 * R)
        ctx.fill()
        circle(ctx, tipx + sgn * 0.03 * R, ny - 0.04 * R, 0.03 * R)
        src(ctx, (1, 1, 1, 0.45))
        ctx.fill()
        # рот и усы
        mx, my = fx(0, 0.95), (0.86 - 0.04 * look) * R
        mouth(ctx, mx, my, 0.3 * R, f.mouth_open, f.mouth_wide, f.smile, f.tremble, t, seed=450)
        for side in (-1, 1):
            ctx.new_path()
            clump(ctx, (mx + side * 0.02 * R, my - 0.14 * R), (mx + side * 0.36 * R, my + 0.16 * R + f.mouth_open * 0.05 * R),
                  0.17 * R, -side * 0.2, fill=hexc("6e5f56"), lw=0.85, seed=460 + side)
            src(ctx, alpha(FC["grey"], 0.8))
            ctx.set_line_width(0.012 * R)
            for q in range(3):
                ctx.move_to(mx + side * (0.06 + q * 0.07) * R, my - 0.1 * R)
                ctx.line_to(mx + side * (0.12 + q * 0.08) * R, my + 0.06 * R)
            ctx.stroke()
        # волосы: высокий лоб, зачёсаны назад, седые пряди
        ctx.new_path()
        hair_pts = [(-0.95 * R, 0.0), (-0.98 * R, -0.62 * R), (-0.55 * R + s * 0.1 * R, -1.08 * R), (0.2 * R, -1.12 * R),
                    (0.85 * R, -0.85 * R), (0.95 * R, -0.2 * R), (0.82 * R, -0.35 * R), (0.55 * R + s * 0.3 * R, -0.76 * R),
                    (0.0 + s * 0.35 * R, -0.86 * R), (-0.5 * R + s * 0.3 * R, -0.74 * R), (-0.82 * R, -0.3 * R)]
        spline(ctx, hair_pts, closed=True, n=5)
        ink(ctx, FC["hair"], lw=0, wob=0.8, seed=470, keep=True)
        hp = ctx.copy_path()
        ctx.save()
        ctx.clip()
        ctx.new_path()
        src(ctx, alpha(FC["grey"], 0.7))
        ctx.set_line_width(0.025 * R)
        for q in range(7):
            xx = (-0.7 + q * 0.24) * R + s * 0.3 * R
            ctx.move_to(xx, -0.78 * R)
            ctx.curve_to(xx - 0.15 * R, -0.95 * R, xx - 0.35 * R, -1.0 * R, xx - 0.6 * R, -0.75 * R)
        ctx.stroke()
        ctx.restore()
        ctx.new_path()
        ctx.append_path(hp)
        stroke(ctx, lw=1.0, seed=470, wob=0)
        # очки-гогглы на лбу
        gy = -0.62 * R
        ctx.new_path()
        ctx.move_to(-1.0 * R, gy + 0.05 * R)
        ctx.curve_to(-0.5 * R, gy - 0.12 * R, 0.5 * R, gy - 0.12 * R, 1.0 * R, gy + 0.05 * R)
        ctx.set_line_width(0.12 * R)
        src(ctx, INK)
        ctx.stroke_preserve()
        ctx.set_line_width(0.08 * R)
        src(ctx, hexc("4a3020"))
        ctx.stroke()
        for side in (-1, 1):
            if side * s > 0.6:
                continue
            gx = fx(side * 0.33, 0.85)
            ctx.new_path()
            circle(ctx, gx, gy, 0.2 * R * (c * 0.6 + 0.4 if side * s > 0 else 1))
            ink(ctx, FC["brass"], lw=0.9, seed=480 + side, wob=0.3)
            ctx.new_path()
            circle(ctx, gx, gy, 0.14 * R * (c * 0.6 + 0.4 if side * s > 0 else 1))
            ctx.set_source(radial(gx - 0.04 * R, gy - 0.04 * R, 0.16 * R, [(0, hexc("5a7a7a")), (1, FC["lens"])]))
            ctx.fill()
            ellipse(ctx, gx - 0.05 * R, gy - 0.05 * R, 0.05 * R, 0.025 * R, -0.6)
            src(ctx, (1, 1, 1, 0.6))
            ctx.fill()
            ellipse(ectx, gx - 0.05 * R, gy - 0.05 * R, 0.05 * R, 0.025 * R, -0.6)
            ectx.set_source_rgba(1, 0.9, 0.7, 0.25)
            ectx.fill()
        for cc in (ctx, ectx):
            cc.restore()


# =========================================================================== #
# Гаситель
# =========================================================================== #
GAS = dict(thigh=148, shin=138, ankle=22, torso=270, sh_w=78, hip_w=30, upper=112, fore=104, head_r=68, neck=30,
           sh_drop=24, chest_d=36, chest_y=92)
GC = dict(coat=hexc("6e6c74"), coat_sh=hexc("4c4a52"), cape=hexc("5c5a62"), brass=hexc("c49a4c"), brass_dk=hexc("7a5a28"),
          lens=hexc("10181c"), glove=hexc("1e1a1c"), pole=hexc("5a4030"), boot=hexc("1e1c20"))


class Gasitel(Adult):
    def __init__(self, seed=0):
        super().__init__(coat=GC["coat"], boot=GC["boot"])
        self.dims = dict(GAS)
        self.seed = seed

    def light_level(self, p):
        return 0.0

    def draw(self, fr, p: Pose, emit_light=True, pole=True, pole_target=None):
        self.pole = pole
        self.pole_target = pole_target
        return super().draw(fr, p, emit_light=False)

    def leg(self, ctx, j, p, near):
        an = j.an_n if near else j.an_f
        kn = j.kn_n if near else j.kn_f
        toe = j.toe_n if near else j.toe_f
        k = 1.0 if near else 0.75
        limb(ctx, [kn, an], [40, 32], shade(hexc("2a282e"), k), n=3, seed=11 + near)
        felt_boot(ctx, an, kn, toe, j.dirn, shade(GC["boot"], k), hexc("0c0c0e"), None, 1.2, seed=40 + near, speck=False)

    def arm(self, ctx, j, p, near):
        sh = j.sh_n if near else j.sh_f
        el = j.el_n if near else j.el_f
        wr = j.wr_n if near else j.wr_f
        k = 1.0 if near else 0.75
        limb(ctx, [sh, el, wr], [52, 44, 40], shade(GC["coat"], k), n=6, seed=21 + near,
             shade_col=alpha(shade(GC["coat_sh"], k), 0.9), shade_side=-j.dirn)
        dx, dy = wr[0] - el[0], wr[1] - el[1]
        ang = math.atan2(dy, dx) - math.pi / 2
        hand_skin(ctx, wr[0], wr[1], ang, 18, shade(GC["glove"], 1.0 + 0.4 * k), kind="grip", seed=29 + near,
                  thumb_side=j.dirn, glove=shade(GC["glove"], k))
        if near and self.pole:
            self.draw_pole(ctx, j, p, wr)

    def draw_pole(self, ctx, j, p, wr):
        wx, wy = wr
        if self.pole_target is not None:
            tx, ty = self.pole_target
        else:
            tx, ty = wx + 40 * j.dirn, wy - 520
        dx, dy = tx - wx, ty - wy
        L = math.hypot(dx, dy) or 1
        ux, uy = dx / L, dy / L
        bx, by = wx - ux * 260, wy - uy * 260
        ctx.new_path()
        ctx.move_to(bx, by)
        ctx.line_to(tx, ty)
        ctx.set_line_width(14)
        src(ctx, INK)
        ctx.stroke_preserve()
        ctx.set_line_width(9)
        src(ctx, GC["pole"])
        ctx.stroke()
        # латунные кольца на шесте
        for q in (0.3, 0.6):
            cx, cy = lerp(bx, tx, q), lerp(by, ty, q)
            ctx.new_path()
            ellipse(ctx, cx, cy, 9, 5, math.atan2(uy, ux) + math.pi / 2)
            ink(ctx, GC["brass"], lw=0.6, seed=int(q * 10))
        # гасильный колпак, висит на шарнире
        sway = 0.12 * math.sin(p.t * 1.9 + self.seed)
        with saved(ctx):
            ctx.translate(tx, ty)
            ctx.rotate(sway)
            ctx.new_path()
            ctx.move_to(-6, 0)
            ctx.line_to(-6, 22)
            ctx.line_to(6, 22)
            ctx.line_to(6, 0)
            ink(ctx, GC["brass_dk"], lw=0.7, seed=91)
            ctx.new_path()
            ctx.move_to(0, 18)
            ctx.curve_to(-22, 26, -30, 70, -38, 92)
            ctx.curve_to(-14, 100, 14, 100, 38, 92)
            ctx.curve_to(30, 70, 22, 26, 0, 18)
            ctx.close_path()
            ctx.set_source(linear(-38, 0, 38, 0, [(0, shade(GC["brass"], 0.6)), (0.35, shade(GC["brass"], 1.25)),
                                                   (1, shade(GC["brass"], 0.55))]))
            ink(ctx, None, lw=0, wob=0.4, seed=92, keep=True)
            ctx.fill_preserve()
            stroke(ctx, lw=0.9, wob=0, seed=92)
            ctx.new_path()
            ellipse(ctx, 0, 93, 38, 8)
            src(ctx, hexc("0c0a0a"))
            ctx.fill()
            src(ctx, alpha(hexc("2a1a10"), 0.6))
            ctx.set_line_width(1.5)
            for q in range(3):
                ctx.move_to(-28 + q * 4, 48 + q * 14)
                ctx.curve_to(-10, 52 + q * 14, 10, 52 + q * 14, 28 - q * 4, 48 + q * 14)
            ctx.stroke()

    def neck(self, ctx, j, p):
        pass

    def torso_outline(self, j, p):
        T = self.dims["torso"]
        c, s = j.cos_t, j.sin_t
        wf = 1 - 0.1 * abs(s)
        hem = 268 + p.bob * 0.5
        sw = math.sin(p.t * 1.3 + self.seed) * 10 + (j.kn_n[0] - j.kn_f[0]) * 0.18
        L = [(-36, -T + 2), (-80, -T + 30), (-86, -T + 80), (-78, -T + 140), (-70, -60), (-76, -10),
             (-96 + sw * 0.6, hem * 0.55), (-112 + sw, hem), (-40 + sw, hem + 6), (40 + sw, hem + 6),
             (112 + sw, hem), (96 + sw * 0.6, hem * 0.55), (76, -10), (70, -60), (78, -T + 140), (86, -T + 80),
             (80, -T + 30), (36, -T + 2)]
        return [(_proj(fx * wf, c, s, 30 if abs(fx) < 60 else 10, 120), y) for fx, y in L], hem

    def torso(self, ctx, ectx, j, p):
        hx, hy = j.hip
        T = self.dims["torso"]
        c, s = j.cos_t, j.sin_t
        a = p.lean * j.dirn
        for cc in (ctx, ectx):
            cc.save()
            cc.translate(hx, hy)
            cc.rotate(a)
        pts, hem = self.torso_outline(j, p)
        X = lambda fx: _proj(fx, c, s, 32, 120)

        def path(cc):
            spline(cc, pts, closed=True, n=6)

        ctx.new_path()
        path(ctx)
        ctx.set_source(linear(0, -T, 0, hem, [(0, GC["coat"]), (1, shade(GC["coat"], 0.8))]))
        ctx.fill()
        with clipped(ctx, path):
            sd = -j.dirn if abs(s) > 0.05 else -1
            ctx.new_path()
            spline(ctx, [(x + sd * 34, y + 4) for x, y in pts], closed=True, n=6)
            ctx.rectangle(-900, -900, 1800, 1800)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, alpha(GC["coat_sh"], 0.85))
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            # длинные складки шинели
            for fx_ in (-70, -35, 0, 40, 75):
                ctx.new_path()
                ctx.move_to(X(fx_ * 0.5), -20)
                ctx.curve_to(X(fx_ * 0.8), hem * 0.3, X(fx_ * 1.1), hem * 0.7, X(fx_ * 1.25), hem)
                stroke(ctx, lw=0.45, col=alpha(INK, 0.55), seed=fx_)
            # ряд латунных пуговиц
            for q in range(7):
                yy = -T + 60 + q * 42
                ctx.new_path()
                circle(ctx, X(-10), yy, 6)
                ink(ctx, GC["brass"], lw=0.6, seed=100 + q, wob=0.2)
            # пояс + связка ключей
            ctx.new_path()
            ctx.rectangle(-300, -46, 600, 22)
            src(ctx, hexc("2a2224"))
            ctx.fill()
            ctx.new_path()
            rrect(ctx, X(-24), -50, 30, 30, 4)
            ink(ctx, GC["brass"], lw=0.7, seed=110)
            kx = X(50)
            ctx.new_path()
            ctx.arc(kx, -10, 12, 0, TAU)
            src(ctx, GC["brass_dk"])
            ctx.set_line_width(3)
            ctx.stroke()
            for q in range(3):
                kk = math.sin(p.t * 3 + q) * 0.2
                with saved(ctx):
                    ctx.translate(kx, 0)
                    ctx.rotate(-0.4 + q * 0.4 + kk)
                    ctx.rectangle(-2, 0, 4, 30)
                    src(ctx, GC["brass"])
                    ctx.fill()
                    circle(ctx, 0, 30, 4)
                    ctx.fill()
            # рваный подол
            src(ctx, hexc("121014"))
            for q in range(6):
                xx = X(-100 + q * 40)
                ctx.move_to(xx, hem + 8)
                ctx.line_to(xx + 8, hem - 14)
                ctx.line_to(xx + 16, hem + 8)
                ctx.fill()
        ctx.new_path()
        path(ctx)
        stroke(ctx, lw=1.1, seed=60)
        # закрытое окошко: латунная заслонка с замочной скважиной
        wx, wy = X(0) + 6 * s, -T + self.dims["chest_y"]
        sx = 0.55 + 0.45 * abs(c)
        with saved(ctx):
            if p.back:
                ctx.translate(1e6, 1e6)
            ctx.translate(wx, wy)
            ctx.scale(sx, 1)
            ctx.new_path()
            circle(ctx, 0, 0, 30)
            ctx.set_source(radial(-8, -8, 34, [(0, shade(GC["brass"], 1.2)), (1, GC["brass_dk"])]))
            ink(ctx, None, lw=0, wob=0.3, seed=120, keep=True)
            ctx.fill_preserve()
            stroke(ctx, lw=0.9, wob=0, seed=120)
            circle(ctx, 0, -4, 5)
            src(ctx, INK)
            ctx.fill()
            ctx.move_to(-3, -2)
            ctx.line_to(3, -2)
            ctx.line_to(2, 10)
            ctx.line_to(-2, 10)
            ctx.close_path()
            ctx.fill()
            for q in range(6):
                a = TAU * q / 6
                circle(ctx, math.cos(a) * 24, math.sin(a) * 24, 2.2)
                src(ctx, shade(GC["brass"], 0.6))
                ctx.fill()
        # пелерина
        cape = [(X(-40), -T - 4), (X(-104), -T + 50), (X(-112), -T + 150), (X(-60), -T + 160), (X(0), -T + 168),
                (X(60), -T + 160), (X(112), -T + 150), (X(104), -T + 50), (X(40), -T - 4)]
        sw = math.sin(p.t * 1.7 + self.seed) * 4
        cape = [(x + (sw if y > -T + 100 else 0), y) for x, y in cape]
        ctx.new_path()
        spline(ctx, cape, closed=True, n=5)
        ink(ctx, GC["cape"], lw=1.05, seed=130)
        # высокий воротник
        ctx.new_path()
        rrect(ctx, X(-52), -T - 30, X(52) - X(-52), 44, 10)
        ink(ctx, shade(GC["coat"], 0.9), lw=1.0, seed=131)
        for cc in (ctx, ectx):
            cc.restore()

    def head(self, ctx, ectx, j, p):
        """Капюшон и латунная маска."""
        hx, hy = j.head
        R = self.dims["head_r"]
        if p.back:
            with saved(ctx):
                ctx.translate(hx, hy)
                hood = [(-1.3 * R, 1.0 * R), (-1.42 * R, -0.2 * R), (-1.1 * R, -1.15 * R), (-0.3 * R, -1.75 * R),
                        (0.15 * R, -1.95 * R), (0.7 * R, -1.3 * R), (1.32 * R, -0.5 * R), (1.38 * R, 0.6 * R),
                        (1.1 * R, 1.35 * R), (-0.9 * R, 1.35 * R)]
                ctx.new_path()
                spline(ctx, hood, closed=True, n=5)
                ink(ctx, shade(GC["cape"], 0.9), lw=1.05, seed=200)
                ctx.new_path()
                ctx.move_to(0.1 * R, -1.8 * R)
                ctx.curve_to(0.0, -0.8 * R, 0.1 * R, 0.2 * R, 0.0, 1.3 * R)
                stroke(ctx, lw=0.5, col=alpha(INK, 0.6), seed=205)
            return
        th = p.head_turn
        c, s = math.cos(th), math.sin(th)
        t = p.t
        for cc in (ctx, ectx):
            cc.save()
            cc.translate(hx, hy)
            cc.rotate(p.head_tilt)
        # капюшон-клобук с острым верхом и складками
        hood = [(-1.3 * R, 1.0 * R), (-1.42 * R, -0.2 * R), (-1.1 * R, -1.15 * R), (-0.3 * R - s * 0.2 * R, -1.75 * R),
                (0.15 * R - s * 0.3 * R, -1.95 * R), (0.7 * R, -1.3 * R), (1.32 * R, -0.5 * R), (1.38 * R, 0.6 * R),
                (1.1 * R, 1.35 * R), (-0.9 * R, 1.35 * R)]
        ctx.new_path()
        spline(ctx, hood, closed=True, n=5)
        ctx.set_source(linear(0, -2 * R, 0, 1.3 * R, [(0, shade(GC["cape"], 1.1)), (1, shade(GC["cape"], 0.8))]))
        ink(ctx, None, lw=0, wob=0.8, seed=200, keep=True)
        ctx.fill_preserve()
        stroke(ctx, lw=1.05, wob=0, seed=200)
        for k, (x0, y0, x1, y1) in enumerate(((-1.15, -0.6, -1.0, 0.9), (1.1, -0.5, 1.0, 1.0), (-0.4, -1.5, -0.95, -0.9))):
            ctx.new_path()
            ctx.move_to(x0 * R, y0 * R)
            ctx.curve_to((x0 + 0.1) * R, (y0 + y1) / 2 * R, (x1 - 0.05) * R, (y0 + y1) / 2 * R, x1 * R, y1 * R)
            stroke(ctx, lw=0.5, col=alpha(INK, 0.6), seed=201 + k)
        # тёмный провал капюшона
        ctx.new_path()
        ellipse(ctx, s * 0.25 * R, 0.05 * R, 1.0 * R, 1.3 * R)
        ctx.set_source(radial(s * 0.25 * R, 0.1 * R, 1.3 * R, [(0, hexc("0a0a0e")), (0.8, hexc("0a0a0e")), (1, hexc("1a1a22"))]))
        ctx.fill()
        # маска: вытянутый латунный лик, как перевёрнутый гасильный колпак
        mx = s * 0.35 * R
        mw = 0.74 * R * (0.75 + 0.25 * c)

        def mask(cc):
            cc.move_to(mx, -1.12 * R)
            cc.curve_to(mx + mw * 1.15, -1.05 * R, mx + mw * 1.08, 0.35 * R, mx + mw * 0.5, 0.95 * R)
            cc.curve_to(mx + mw * 0.25, 1.22 * R, mx - mw * 0.25, 1.22 * R, mx - mw * 0.5, 0.95 * R)
            cc.curve_to(mx - mw * 1.08, 0.35 * R, mx - mw * 1.15, -1.05 * R, mx, -1.12 * R)
            cc.close_path()

        ctx.new_path()
        mask(ctx)
        ctx.set_source(radial(mx - 0.3 * R, -0.35 * R, 1.5 * R, [(0, shade(GC["brass"], 1.4)), (0.45, GC["brass"]),
                                                                (1, GC["brass_dk"])]))
        ctx.fill()
        with clipped(ctx, mask):
            src(ctx, alpha(GC["brass_dk"], 0.65))
            ctx.set_line_width(0.022 * R)
            for q in range(5):
                ctx.new_path()
                ellipse(ctx, mx, 1.5 * R, (0.75 + q * 0.22) * R, (0.7 + q * 0.24) * R)
                ctx.stroke()
            # шов по центру
            ctx.new_path()
            ctx.move_to(mx, -1.12 * R)
            ctx.line_to(mx, -0.3 * R)
            ctx.set_line_width(0.02 * R)
            ctx.stroke()
            for q in range(12):
                px = mx + (rnd(q, 210) - 0.5) * 1.4 * R
                py = (rnd(q, 211) - 0.5) * 2.2 * R
                ctx.set_source(radial(px, py, 0.2 * R, [(0, (0.22, 0.42, 0.36, 0.4)), (1, (0.22, 0.42, 0.36, 0))]))
                circle(ctx, px, py, 0.2 * R)
                ctx.fill()
            # потёки копоти из глазниц
            for side in (-1, 1):
                ex = mx + side * 0.3 * R * c
                ctx.set_source(linear(0, -0.25 * R, 0, 0.6 * R, [(0, (0.05, 0.04, 0.03, 0.55)), (1, (0.05, 0.04, 0.03, 0))]))
                ctx.rectangle(ex - 0.05 * R, -0.25 * R, 0.1 * R, 0.85 * R)
                ctx.fill()
        ctx.new_path()
        mask(ctx)
        stroke(ctx, lw=1.1, seed=210)
        for q in range(9):
            a = math.pi * (0.1 + 0.8 * q / 8)
            circle(ctx, mx + math.cos(a) * mw * 0.92, 0.1 * R - math.sin(a) * 1.0 * R + 0.0, 0.03 * R)
            src(ctx, shade(GC["brass"], 0.55))
            ctx.fill()

        def fx(x, d):
            return mx + (x * c * 0.9) * R + s * d * R * 0.2

        for side in (-1, 1):
            ex = fx(side * 0.3, 0.5)
            ey = -0.3 * R
            rr = 0.12 * R * (c * 0.6 + 0.4 if side * s > 0 else 1)
            ctx.new_path()
            circle(ctx, ex, ey, rr * 1.5)
            ctx.set_source(radial(ex, ey, rr * 1.6, [(0, hexc("000000")), (0.6, hexc("1a120a")), (1, GC["brass_dk"])]))
            ctx.fill()
            ctx.new_path()
            circle(ctx, ex, ey, rr)
            ctx.set_source(radial(ex - rr * 0.3, ey - rr * 0.3, rr * 1.3, [(0, hexc("24403e")), (1, GC["lens"])]))
            ink(ctx, None, lw=0, wob=0.2, seed=221 + side, keep=True)
            ctx.fill_preserve()
            stroke(ctx, lw=0.8, wob=0, seed=221 + side)
            ellipse(ectx, ex - rr * 0.35, ey - rr * 0.35, rr * 0.32, rr * 0.16, -0.7)
            ectx.set_source_rgba(0.6, 0.85, 0.9, 0.6)
            ectx.fill()
            ellipse(ctx, ex - rr * 0.35, ey - rr * 0.35, rr * 0.32, rr * 0.16, -0.7)
            src(ctx, (0.8, 0.95, 1, 0.75))
            ctx.fill()
        # вытянутая решётка дыхания
        gx, gy = fx(0, 0.8), 0.45 * R
        ctx.new_path()
        rrect(ctx, gx - 0.16 * R, gy - 0.3 * R, 0.32 * R, 0.62 * R, 0.08 * R)
        ink(ctx, shade(GC["brass"], 0.7), lw=0.8, seed=230)
        src(ctx, hexc("060505"))
        for q in range(4):
            ctx.rectangle(gx - 0.12 * R + q * 0.07 * R, gy - 0.24 * R, 0.032 * R, 0.5 * R)
        ctx.fill()
        # знак пламени на лбу (перечёркнутый)
        fx0, fy0 = fx(0, 0.6), -0.78 * R
        ctx.new_path()
        ctx.move_to(fx0, fy0 - 0.14 * R)
        ctx.curve_to(fx0 + 0.09 * R, fy0 - 0.02 * R, fx0 + 0.07 * R, fy0 + 0.09 * R, fx0, fy0 + 0.1 * R)
        ctx.curve_to(fx0 - 0.07 * R, fy0 + 0.09 * R, fx0 - 0.09 * R, fy0 - 0.02 * R, fx0, fy0 - 0.14 * R)
        src(ctx, alpha(GC["brass_dk"], 0.95))
        ctx.set_line_width(0.028 * R)
        ctx.stroke()
        ctx.move_to(fx0 - 0.12 * R, fy0 + 0.1 * R)
        ctx.line_to(fx0 + 0.12 * R, fy0 - 0.12 * R)
        ctx.stroke()
        # пар сквозь решётку
        breath_puffs(ctx, gx, gy + 0.1 * R, t, period=2.6, seed=self.seed + 7, dirn=1 if s >= 0 else -1,
                     size=1.2, wind=p.wind, offset=self.seed * 0.9, k=1.0)
        for cc in (ctx, ectx):
            cc.restore()


# =========================================================================== #
# Набор горожан
# =========================================================================== #
def townsfolk(seed):
    r = lambda k, a=0.0, b=1.0: rnd(seed * 17 + k, 9, a, b)
    coats = [hexc("7a4a36"), hexc("5a5a3e"), hexc("4a5a6e"), hexc("6e3e44"), hexc("8a6a3a"), hexc("3e5a52")]
    hats = ["ushanka", "cap", "shawl", None, "ushanka", "shawl"]
    female = seed % 3 == 2 or hats[seed % len(hats)] == "shawl"
    return Adult(
        coat=coats[seed % len(coats)], coat2=shade(coats[(seed + 3) % len(coats)], 1.1),
        hat=hats[seed % len(hats)], hat_col=[hexc("5a4636"), hexc("3e3a3a"), hexc("8a7a5a")][seed % 3],
        shawl_col=[hexc("8a2a2a"), hexc("2a4a6a"), hexc("6a2a5a")][seed % 3],
        beard=("full" if seed % 4 == 1 else ("moustache" if seed % 4 == 3 else None)) if not female else None,
        female=female, coat_style="dress" if female else ("long" if seed % 2 else "sheep"),
        height=0.92 + r(1) * 0.16, width=0.9 + r(2) * 0.25, skin=mix(hexc("e8b892"), hexc("b88262"), r(3)),
        hair=[hexc("3a2a20"), hexc("6a4a2a"), hexc("2a2a2e"), hexc("8a8580")][seed % 4],
        mitt=[hexc("9a3b2e"), hexc("3a5a8a"), hexc("c8a040"), hexc("5a7a4a")][seed % 4],
        pattern="patches" if seed % 3 == 0 else None,
    )


# =========================================================================== #
# Мама Яси — Погасшая с живыми янтарными глазами
# =========================================================================== #
class Mother(Adult):
    """Мирослава, мама Яси. Шесть лет за Стеной. Выцветшие медные волосы с сединой, коса с той же латунной
    бусиной, что у дочери; на ней старая куртка цвета морской волны — Яся носит такую же «на вырост»."""

    def __init__(self):
        super().__init__(skin=hexc("b8c2cc"), hair=hexc("8a6a5a"), coat=hexc("3a5452"), coat2=hexc("4a6a66"),
                         trim=hexc("7a8a88"), pants=hexc("33363e"), boot=hexc("3a3a40"), mitt=hexc("8a96a4"),
                         pale=True, dead=True, coat_style="long", female=True, width=0.86, height=0.98,
                         eye_glow=(1.0, 0.62, 0.22), pattern="patches")

    def head(self, ctx, ectx, j, p):
        """Своя голова: мягкое лицо, длинные выцветшие волосы с пробором, нос-кнопка как у дочери."""
        if p.back:
            return super().head(ctx, ectx, j, p)
        from parts import nose_button
        cfg = self.cfg
        hx, hy = j.head
        R = self.dims["head_r"]
        th = p.head_turn
        c, s = math.cos(th), math.sin(th)
        f = p.face
        look = clamp(p.head_look, -1, 1)
        t = p.t
        hair = cfg["hair"]
        grey = hexc("b8b4b8")
        for cc in (ctx, ectx):
            cc.save()
            cc.translate(hx, hy)
            cc.rotate(p.head_tilt)
        sw = 0.05 * R * math.sin(t * 0.7 + 1) + p.wind * 0.08 * R
        # длинные волосы сзади — ниже плеч
        back = [(-1.05, -0.2), (-1.0, -0.8), (-0.6, -1.12), (0.0, -1.18), (0.6, -1.12), (1.0, -0.8), (1.05, -0.2),
                (1.12 + sw / R, 0.6), (1.2 + sw / R, 1.5), (1.0 + sw / R, 2.1), (0.6, 1.9), (0.3, 2.2), (-0.3, 2.2),
                (-0.6, 1.9), (-1.0 + sw / R, 2.1), (-1.2 + sw / R, 1.5), (-1.12 + sw / R, 0.6)]
        ctx.new_path()
        spline(ctx, [((x - s * 0.12) * R, y * R) for x, y in back], closed=True, n=5)
        ctx.set_source(linear(0, -R, 0, 2.2 * R, [(0, shade(hair, 0.85)), (1, shade(hair, 0.6))]))
        ink(ctx, None, lw=0, wob=0.8, seed=620, keep=True)
        ctx.fill_preserve()
        stroke(ctx, lw=1.0, seed=620, wob=0)
        src(ctx, alpha(grey, 0.3))
        ctx.set_line_width(0.025 * R)
        for q in range(7):
            x0 = (-0.9 + q * 0.3) * R
            ctx.move_to(x0, 0.2 * R)
            ctx.curve_to(x0 + sw, 0.9 * R, x0 - sw, 1.5 * R, x0 + sw * 1.5, 2.0 * R)
        ctx.stroke()
        # лицо: мягкий овал
        base = [(0, -1.0), (0.6, -0.9), (0.9, -0.48), (0.93, 0.02), (0.86, 0.45), (0.66, 0.8), (0.34, 1.02),
                (0.0, 1.08), (-0.34, 1.02), (-0.66, 0.8), (-0.86, 0.45), (-0.93, 0.02), (-0.9, -0.48), (-0.6, -0.9)]
        P = []
        for x, y in base:
            kx = 1 - 0.06 * abs(s) if x * s > 0 else 1 + 0.04 * abs(s)
            P.append(((x * kx + s * 0.15 * max(0, y + 0.1)) * R, y * R))

        def face(cc):
            spline(cc, P, closed=True, n=6)

        ctx.new_path()
        face(ctx)
        ctx.set_source(radial(s * 0.3 * R, 0.2 * R, 1.3 * R, [(0, shade(cfg["skin"], 1.08)), (1, shade(cfg["skin"], 0.9))]))
        ctx.fill()
        with clipped(ctx, face):
            sd = -1 if s >= 0 else 1
            ctx.new_path()
            face(ctx)
            ctx.translate(-sd * 0.16 * R, 0)
            face(ctx)
            ctx.translate(sd * 0.16 * R, 0)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, alpha(hexc("7a8aa0"), 0.45))
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            for sx in (-1, 1):
                bx = (sx * 0.36 * c + s * 0.72) * R
                ctx.set_source(radial(bx, 0.12 * R, 0.3 * R, [(0, (0.3, 0.34, 0.48, 0.45)), (1, (0.3, 0.34, 0.48, 0))]))
                ctx.paint()
            # бледный румянец-иней и выцветшие веснушки
            src(ctx, alpha(hexc("7a6a70"), 0.5))
            for q in range(20):
                sx = 1 if q % 2 else -1
                ux = sx * (0.1 + 0.42 * rnd(q, 77))
                uy = 0.26 + 0.24 * rnd(q, 78) + abs(ux) * 0.12
                if ux * s > 0.4:
                    continue
                circle(ctx, (ux * c + s * 0.8 * math.sqrt(max(0, 1 - ux * ux))) * R, uy * R * 1.05, (0.8 + rnd(q, 79)) * R / 74)
                ctx.fill()
            ctx.new_path()
            ellipse(ctx, s * 0.25 * R, -0.78 * R, 1.2 * R, 0.5 * R)
            src(ctx, alpha(hexc("6a7488"), 0.5))
            ctx.fill()
        ctx.new_path()
        face(ctx)
        stroke(ctx, lw=1.05, seed=630)

        def fx(x, d):
            return (x * c + s * d) * R

        eye_y = (0.12 - 0.06 * look) * R
        gk = clamp(f.pupil)
        eg = cfg["eye_glow"]
        for side in (-1, 1):
            far = side * s > 0
            rx = 0.19 * R * (c * 0.7 + 0.3 if far else 1)
            ex = fx(side * 0.36, 0.76)
            op = f.open_l if side < 0 else f.open_r
            iris = mix((0.72, 0.78, 0.84, 1), (eg[0], eg[1] * 0.9, eg[2] * 0.6, 1), gk)
            eye(ctx, ectx, ex, eye_y, rx, 0.2 * R, op, f.gaze_x, f.gaze_y, iris, cfg["skin"], side=side, pupil=0.25 + 0.5 * gk,
                lashes=2, seed=640 + side, iris_r=0.66, hl=gk, white=(0.86, 0.9, 0.96, 1))
            circle(ectx, ex, eye_y, rx * 2.3)
            ectx.set_source(radial(ex, eye_y, rx * 2.3, [(0, (eg[0], eg[1], eg[2], 0.5 * gk)), (0.5, (eg[0], eg[1], eg[2], 0.15 * gk)),
                                                         (1, (eg[0], eg[1], eg[2], 0))]))
            ectx.fill()
            # иней на ресницах
            for q in range(5):
                circle(ctx, ex - 0.14 * R + q * 0.07 * R, eye_y - 0.2 * R - 0.02 * R * (q % 2), 0.02 * R)
                src(ctx, (0.92, 0.96, 1.0, 0.9))
                ctx.fill()
            brow(ctx, fx(side * 0.36, 0.8), (-0.2 - 0.05 * look) * R, 0.32 * R * (c * 0.7 + 0.3 if far else 1),
                 0.055 * R, f.brow_l if side < 0 else f.brow_r, f.worry, f.angry, side, col=shade(hair, 0.55), seed=650 + side)
        nose_button(ctx, fx(0, 0.98), (0.42 - 0.04 * look) * R, 0.08 * R, s, cfg["skin"], tip=hexc("9aa0b4"), seed=660)
        mouth(ctx, fx(0, 0.9), (0.7 - 0.04 * look) * R, 0.28 * R, f.mouth_open, f.mouth_wide, f.smile, f.tremble, t,
              inner=hexc("2a2030"), seed=670)
        # волосы спереди: прямой пробор, пряди обрамляют лицо
        part = s * 0.35 * R
        for side in (-1, 1):
            if side * s > 0.6:
                continue
            ctx.new_path()
            ctx.move_to(part, -1.08 * R)
            ctx.curve_to(part + side * 0.6 * R, -1.1 * R, side * 1.0 * R + part * 0.3, -0.7 * R, side * 0.98 * R, -0.1 * R)
            ctx.curve_to(side * 1.0 * R + sw, 0.5 * R, side * 0.92 * R + sw, 1.0 * R, side * 0.84 * R + sw, 1.5 * R)
            ctx.line_to(side * 0.7 * R + sw, 1.3 * R)
            ctx.curve_to(side * 0.76 * R, 0.6 * R, side * 0.8 * R, 0.0, side * 0.62 * R + part * 0.4, -0.55 * R)
            ctx.curve_to(side * 0.4 * R + part * 0.6, -0.85 * R, side * 0.15 * R + part, -0.95 * R, part, -0.92 * R)
            ctx.close_path()
            ctx.set_source(linear(0, -1.1 * R, 0, 1.5 * R, [(0, hair), (1, shade(hair, 0.7))]))
            ink(ctx, None, lw=0, wob=0.6, seed=680 + side, keep=True)
            ctx.fill_preserve()
            stroke(ctx, lw=0.95, seed=680 + side, wob=0)
        src(ctx, alpha(grey, 0.6))
        ctx.set_line_width(0.02 * R)
        for q in range(4):
            x0 = part + (q - 1.5) * 0.18 * R
            ctx.move_to(x0, -1.0 * R)
            ctx.curve_to(x0 + (q - 1.5) * 0.3 * R, -0.8 * R, (q - 1.5) * 0.6 * R, -0.4 * R, (q - 1.5) * 0.62 * R, 0.1 * R)
        ctx.stroke()
        # выбившаяся прядь через лицо
        ctx.new_path()
        ctx.move_to(part + 0.05 * R, -0.9 * R)
        ctx.curve_to(part + 0.25 * R + sw, -0.3 * R, part + 0.1 * R + sw, 0.3 * R, part + 0.3 * R + sw * 1.4, 0.75 * R)
        src(ctx, shade(hair, 0.75))
        ctx.set_line_width(0.035 * R)
        ctx.stroke()
        for cc in (ctx, ectx):
            cc.restore()
        # коса с латунной бусиной (как у Яси)
        with saved(ctx):
            ctx.translate(hx, hy)
            ctx.rotate(p.head_tilt)
            bx = -(0.9 * c - 0.2 * s) * R
            pts = tail_points(bx, 0.3 * R, 1.6 * R, 9, p.t, 0.05 + p.wind * 0.2, p.wind * 0.4, 0, p.seed + 5,
                              stiff=0.7, wave=0.08, freq=0.6)
            for k in range(len(pts) - 1):
                (x0, y0), (x1, y1) = pts[k], pts[k + 1]
                ctx.new_path()
                ellipse(ctx, (x0 + x1) / 2, (y0 + y1) / 2, 0.08 * R, 0.11 * R,
                        math.atan2(y1 - y0, x1 - x0) + math.pi / 2 + (0.4 if k % 2 else -0.4))
                ink(ctx, shade(hair, 0.95 if k % 2 else 0.8), lw=0.6, seed=600 + k, wob=0.3)
            ex_, ey_ = pts[-1]
            ctx.new_path()
            circle(ctx, ex_, ey_ + 0.06 * R, 0.09 * R)
            ink(ctx, hexc("c9a04e"), lw=0.7, seed=610, wob=0.2)
            circle(ctx, ex_ - 0.03 * R, ey_ + 0.03 * R, 0.025 * R)
            src(ctx, (1, 1, 0.9, 0.85))
            ctx.fill()
