"""
Яся (Ярослава), 13 лет — главная героиня.

Приметы: медно-рыжее каре, которое она стригла сама (неровная чёлка), вихор-«антенна» на макушке,
тонкая косичка с латунной бусиной, веснушки, шрам через левую бровь, щербинка между зубами,
красный от мороза нос, латунное колечко в ухе, янтарные глаза.
Одежда: стёганая куртка цвета морской волны на вырост (рукава подвёрнуты, рыжая подкладка),
латунное «световое окошко» на груди, кожаный пояс с подсумком, заплатки, длинный вязаный шарф
кирпичного цвета в кремовую полоску, горчичные митенки, серые валенки с калошами.
"""
from __future__ import annotations

import math

import cairo

from core import (INK, TAU, alpha, catmull, circle, clamp, clipped, ellipse, fbm1, glow, hexc, ink, lerp, linear, mix,
                  noise1, poly, radial, rnd, saved, shade, spline, src, stroke, tube, resample_widths)
from parts import brow, breath_puffs, clump, eye, felt_boot, limb, mitten, mouth, nose_button
from rig import Pose, solve, tail_points

C = dict(
    skin=hexc("f0c39b"), skin_sh=hexc("d99b7c"), blush=hexc("f08a7e"),
    hair=hexc("8c3f22"), hair_sh=hexc("5e2614"), hair_hl=hexc("c46a3a"),
    coat=hexc("2f6461"), coat_sh=hexc("214845"), coat_hl=hexc("4c8a83"), stitch=hexc("78b0a4"),
    lining=hexc("b0532c"), toggle=hexc("c08a45"), rope=hexc("d8c49a"),
    patch=hexc("cf9c3a"), patch2=hexc("8a5a8c"),
    belt=hexc("5a3a26"), brass=hexc("d4a94f"), brass_dk=hexc("7a5a24"),
    scarf=hexc("a83a2a"), scarf_sh=hexc("7a2619"), stripe=hexc("eadbb6"),
    mitt=hexc("d7a03a"), mitt_cuff=hexc("a8772a"),
    pants=hexc("4a4550"), pants_sh=hexc("35303a"), knee=hexc("8f6b3e"),
    boot=hexc("7b7672"), boot_sole=hexc("2c2a2e"), boot_band=hexc("c0392b"),
    iris=hexc("e0952e"),
)

DIMS = dict(thigh=98, shin=90, ankle=18, torso=172, sh_w=64, hip_w=25, upper=76, fore=70, head_r=88, neck=14,
            sh_drop=18, chest_d=30, chest_y=68)


def _proj(fx, c, s, depth=30.0, half=72.0):
    """Проекция точки на передней поверхности корпуса при повороте."""
    d = depth * math.sqrt(max(0.0, 1 - (fx / half) ** 2))
    return fx * c + d * s


class Yasya:
    name = "yasya"
    dims = DIMS
    col = C
    iris_r = 0.64      # размер радужки (для обложки — крупнее)
    brow_th = 0.1      # толщина бровей

    def draw(self, fr, p: Pose, emit_light=True, detail=1.0):
        if p.back:
            return self.draw_back(fr, p, emit_light)
        j = solve(p, self.dims)
        ctxs = [fr.ctx, fr.lctx, fr.ectx]
        for c in ctxs:
            c.save()
            c.translate(p.x, p.y)
            c.scale(p.s, p.s)
        ctx, ectx = fr.ctx, fr.ectx
        self._wind_cache = None
        from core import occlude_figure
        occlude_figure(ectx, j, self.dims["head_r"], body_w=72, hem=56, limb_w=40)
        if emit_light:
            self.light(fr, j, p)
        self.scarf_back(ctx, j, p)
        self.arm(ctx, j, p, near=False)
        self.leg(ctx, j, p, near=False)
        self.leg(ctx, j, p, near=True)
        self.neck(ctx, j, p)
        self.torso(ctx, ectx, j, p)
        self.scarf_wrap(ctx, j, p)
        self.head(ctx, ectx, j, p)
        self.scarf_front(ctx, j, p)
        self.arm(ctx, j, p, near=True)
        # пар изо рта
        hx, hy = j.head
        R = self.dims["head_r"]
        st = math.sin(p.head_turn)
        breath_puffs(ctx, hx + st * R * 0.75, hy + R * 0.58, p.t, seed=p.seed + 3, dirn=1 if st >= 0 else -1,
                     size=1.0, wind=p.wind, offset=p.seed * 0.7)
        for c in ctxs:
            c.restore()
        return j

    # ------------------------------------------------------------------ #
    def draw_back(self, fr, p: Pose, emit_light=True):
        """Яся со спины: затылок с каре, косичка, хвосты шарфа, стёганая спина куртки."""
        j = solve(p, self.dims)
        ctxs = [fr.ctx, fr.lctx, fr.ectx]
        for c in ctxs:
            c.save()
            c.translate(p.x, p.y)
            c.scale(p.s, p.s)
        ctx, ectx = fr.ctx, fr.ectx
        from core import occlude_figure
        occlude_figure(ectx, j, self.dims["head_r"], body_w=72, hem=56, limb_w=40)
        if emit_light:
            k = self.light_level(p)
            hx_, hy_ = j.hip
            # свет из груди падает вперёд — на снег перед ней
            glow(fr.lctx, hx_, hy_ - 120, 1150, p.light_col, a=0.55 * k, falloff=1.5)
            glow(fr.lctx, hx_, hy_ + 40, 520, p.light_col, a=0.3 * k, falloff=1.6)
            glow(ectx, hx_, hy_ - 110, 260, p.light_col, a=0.18 * k, falloff=2.2)
        self.leg(ctx, j, p, near=False)
        self.leg(ctx, j, p, near=True)
        self.arm(ctx, j, p, near=False)
        self.arm(ctx, j, p, near=True)
        hx, hy = j.hip
        T = self.dims["torso"]
        br = math.sin(TAU * p.breathe)
        L = [(-30, -T + 4), (-62, -T + 20), (-72, -T + 48), (-68, -T + 86), (-62, -48), (-66, -8), (-78, 34), (-68, 50),
             (0, 56), (68, 50), (78, 34), (66, -8), (62, -48), (68, -T + 86), (72, -T + 48), (62, -T + 20), (30, -T + 4)]
        with saved(ctx):
            ctx.translate(hx, hy)
            ctx.rotate(-p.lean * 0.5)
            ctx.new_path()
            spline(ctx, L, closed=True, n=6)
            src(ctx, shade(C["coat"], 0.9))
            ctx.fill()
            with clipped(ctx, lambda cc: spline(cc, L, closed=True, n=6)):
                ctx.set_dash([5, 4])
                ctx.set_line_width(1.4)
                for yy in range(-T + 40, 50, 25):
                    ctx.new_path()
                    for k in range(13):
                        fx = -80 + k * 160 / 12
                        (ctx.move_to if k == 0 else ctx.line_to)(fx, yy + 5 * (1 - (fx / 80) ** 2))
                    src(ctx, alpha(C["stitch"], 0.5))
                    ctx.stroke()
                ctx.set_dash([])
                # центральный шов спины и тень
                ctx.new_path()
                ctx.move_to(0, -T + 10)
                ctx.line_to(0, 56)
                src(ctx, alpha(INK, 0.4))
                ctx.set_line_width(2)
                ctx.stroke()
                ctx.rectangle(-200, -40 + 2 * br, 400, 16)
                src(ctx, C["belt"])
                ctx.fill()
            ctx.new_path()
            spline(ctx, L, closed=True, n=6)
            stroke(ctx, lw=1.05, seed=60)
        # шарф: узел сзади и два хвоста по ветру
        nx, ny = j.neck
        ctx.new_path()
        ellipse(ctx, nx, ny - 4, 60, 24)
        ink(ctx, C["scarf"], lw=1.0, seed=80)
        wind_ = p.wind - p.speed * 0.003
        for k, ax in enumerate((-18, 14)):
            pts = tail_points(nx + ax, ny + 8, 150 - 30 * k, 7, p.t + k * 0.4, 0.15 * (1 if k else -1), wind_ * 0.8, p.speed,
                              p.seed + 5 + k, stiff=0.35, wave=0.3, freq=1.0)
            self._tail(ctx, pts, 28, 83 + k)
        # затылок: каре, косичка, вихор
        hx2, hy2 = j.head
        R = self.dims["head_r"]
        with saved(ctx):
            ctx.translate(hx2, hy2)
            ctx.rotate(p.head_tilt)
            ctx.new_path()
            pts = [(-1.06, 0.0), (-1.06, -0.55), (-0.74, -1.0), (0.0, -1.14), (0.74, -1.0), (1.06, -0.55), (1.08, 0.05),
                   (1.04, 0.45), (0.92, 0.7), (0.8, 0.55), (0.62, 0.74), (0.4, 0.58), (0.18, 0.76), (-0.08, 0.6),
                   (-0.3, 0.78), (-0.52, 0.6), (-0.74, 0.76), (-0.9, 0.56), (-1.04, 0.42)]
            spline(ctx, [(x * R, y * R) for x, y in pts], closed=True, n=5)
            ctx.set_source(linear(0, -R, 0, 0.8 * R, [(0, C["hair"]), (1, C["hair_sh"])]))
            ink(ctx, None, lw=0, wob=0.8, seed=150, keep=True)
            ctx.fill_preserve()
            stroke(ctx, lw=1.0, seed=150, wob=0)
            src(ctx, alpha(C["hair_sh"], 0.8))
            ctx.set_line_width(0.02 * R)
            for q in range(9):
                x0 = -0.8 + q * 0.2
                ctx.move_to(x0 * 0.2 * R, -1.05 * R)
                ctx.curve_to(x0 * 0.7 * R, -0.6 * R, x0 * R, 0.1 * R, x0 * 1.05 * R, 0.6 * R)
            ctx.stroke()
            ctx.new_path()
            ctx.arc(0.1 * R, -0.3 * R, 0.8 * R, math.pi * 1.2, math.pi * 1.6)
            src(ctx, alpha(C["hair_hl"], 0.5))
            ctx.set_line_width(0.08 * R)
            ctx.stroke()
            # косичка на правой стороне Яси (со спины — экранная правая)
            pts = tail_points(0.95 * R, 0.1 * R, 0.85 * R, 7, p.t, -0.06 + p.wind * 0.3, p.wind * 0.5, p.speed,
                              p.seed + 21, stiff=0.6, wave=0.12, freq=0.8)
            for i in range(len(pts) - 1):
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                ctx.new_path()
                ellipse(ctx, (x0 + x1) / 2, (y0 + y1) / 2, 0.06 * R, 0.085 * R,
                        math.atan2(y1 - y0, x1 - x0) + math.pi / 2 + (0.4 if i % 2 else -0.4))
                ink(ctx, C["hair"] if i % 2 else shade(C["hair"], 0.85), lw=0.6, seed=180 + i, wob=0.3)
            ex, ey = pts[-1]
            ctx.new_path()
            circle(ctx, ex, ey + 0.05 * R, 0.075 * R)
            ink(ctx, C["brass"], lw=0.7, seed=190, wob=0.2)
            wob = 0.18 * math.sin(p.t * 2.2) + p.wind * 0.3
            cx, cy = 0.05 * R, -1.08 * R
            tip = (cx + math.sin(0.4 + wob) * 0.34 * R, cy - math.cos(0.4 + wob) * 0.34 * R)
            ctx.new_path()
            ctx.move_to(cx - 0.07 * R, cy + 0.06 * R)
            ctx.curve_to(cx - 0.02 * R, cy - 0.2 * R, tip[0] - 0.08 * R, tip[1] + 0.05 * R, tip[0], tip[1])
            ctx.curve_to(tip[0] - 0.01 * R, tip[1] + 0.12 * R, cx + 0.06 * R, cy - 0.12 * R, cx + 0.07 * R, cy + 0.07 * R)
            ctx.close_path()
            ink(ctx, C["hair"], lw=0.8, seed=195, wob=0.4)
        for c in ctxs:
            c.restore()
        return j

    # ------------------------------------------------------------------ #
    def chest_center(self, j, p):
        hx, hy = j.hip
        T = self.dims["torso"]
        cx = _proj(0, j.cos_t, j.sin_t, 34)
        lx, ly = cx, -T + self.dims["chest_y"]
        # поворот наклоном
        a = p.lean * j.dirn
        x = hx + lx * math.cos(a) - ly * math.sin(a)
        y = hy + lx * math.sin(a) + ly * math.cos(a)
        return x, y

    def light(self, fr, j, p):
        x, y = self.chest_center(j, p)
        k = self.light_level(p)
        if k <= 0.001:
            return
        col = p.light_col
        fr.lctx.save()
        glow(fr.lctx, x, y, 1150, col, a=0.62 * k, falloff=1.5)
        glow(fr.lctx, x, y, 360, col, a=0.22 * k, falloff=1.8)
        fr.lctx.restore()

    def light_level(self, p):
        if p.dead and not p.fake:
            return 0.0
        k = p.light
        if p.light_flicker > 0:
            t = p.t
            fl = 0.72 + 0.22 * math.sin(t * 23.0) * math.sin(t * 7.3 + 1) + 0.18 * fbm1(t * 9, p.seed + 1)
            k *= lerp(1.0, fl, p.light_flicker)
        return max(0.0, k)

    # ------------------------------------------------------------------ #
    def leg(self, ctx, j, p, near):
        hp = j.hp_n if near else j.hp_f
        kn = j.kn_n if near else j.kn_f
        an = j.an_n if near else j.an_f
        toe = j.toe_n if near else j.toe_f
        k = 1.0 if near else 0.82
        pants = shade(C["pants"], k)
        P, ws = limb(ctx, [hp, kn, an], [44, 34, 28], pants, n=6, seed=11 + near,
                     shade_col=alpha(shade(C["pants_sh"], k), 0.8), shade_side=-j.dirn)
        if near:
            # заплатка на колене
            kx, ky = kn
            dx, dy = an[0] - kn[0], an[1] - kn[1]
            a = math.atan2(dy, dx) - math.pi / 2
            with saved(ctx):
                ctx.translate(kx + j.dirn * 3, ky + 8)
                ctx.rotate(a)
                ctx.new_path()
                poly(ctx, [(-12, -10), (12, -11), (11, 12), (-11, 11)])
                ink(ctx, C["knee"], lw=0.7, seed=31, wob=0.6)
                ctx.set_dash([2.5, 2.5])
                poly(ctx, [(-9, -7), (9, -8), (8, 9), (-8, 8)])
                src(ctx, alpha(shade(C["knee"], 1.35), 0.9))
                ctx.set_line_width(1.1)
                ctx.stroke()
                ctx.set_dash([])
        felt_boot(ctx, an, kn, toe, j.dirn, shade(C["boot"], k), C["boot_sole"], C["boot_band"], 1.0, seed=40 + near)

    def arm(self, ctx, j, p, near):
        sh = j.sh_n if near else j.sh_f
        el = j.el_n if near else j.el_f
        wr = j.wr_n if near else j.wr_f
        hand = j.hand_n if near else j.hand_f
        k = 1.0 if near else 0.8
        coat = shade(C["coat"], k)
        # рукав (дутый, стёганый)
        ex, ey = el
        wx, wy = wr
        dx, dy = wx - ex, wy - ey
        L = math.hypot(dx, dy) or 1
        cuff0 = (wx - dx / L * 13, wy - dy / L * 13)
        limb(ctx, [sh, el, cuff0], [44, 36, 33], coat, n=6, seed=21 + near,
             shade_col=alpha(shade(C["coat_sh"], k), 0.9), shade_side=-j.dirn, quilt=(alpha(C["stitch"], 0.65), 22))
        # подвёрнутая манжета (рыжая подкладка)
        ctx.new_path()
        poly(ctx, tube([cuff0, (wx - dx / L * 1, wy - dy / L * 1)], [35, 33]))
        ink(ctx, shade(C["lining"], k), lw=0.9, seed=25 + near, wob=0.6)
        # складки на локте
        ctx.new_path()
        ctx.move_to(ex - 8, ey - 4)
        ctx.curve_to(ex - 2, ey + 2, ex + 4, ey + 2, ex + 9, ey - 3)
        stroke(ctx, lw=0.45, col=alpha(INK, 0.6), seed=27 + near)
        ang = math.atan2(dy, dx) - math.pi / 2
        mitten(ctx, wx, wy, ang, 15, shade(C["mitt"], k), cuff_col=shade(C["mitt_cuff"], k), kind=hand if hand != "mitt" else "mitt",
               skin=shade(C["skin"], k), seed=29 + near, thumb_side=j.dirn if near else -j.dirn)

    def neck(self, ctx, j, p):
        hx, hy = j.head
        nx, ny = j.neck
        R = self.dims["head_r"]
        ctx.new_path()
        poly(ctx, tube([(nx, ny + 10), (hx + math.sin(p.head_turn) * 8, hy + R * 0.7)], [42, 40]))
        ink(ctx, C["skin_sh"], lw=0.9, seed=51)

    # ------------------------------------------------------------------ #
    def torso(self, ctx, ectx, j, p):
        hx, hy = j.hip
        T = self.dims["torso"]
        c, s = j.cos_t, j.sin_t
        wf = 1 - 0.12 * abs(s)
        a = p.lean * j.dirn
        br = math.sin(TAU * p.breathe)
        for cc in (ctx, ectx):
            cc.save()
            cc.translate(hx, hy)
            cc.rotate(a)

        def X(fx, y, depth=30.0):
            return _proj(fx * wf, c, s, depth, 80) + (0 if True else 0)

        bulge = 4 * br
        L = [(-30, -T + 4), (-60 - bulge * 0.3, -T + 20), (-70, -T + 48), (-66, -T + 86), (-60, -48), (-64, -8),
             (-76, 34), (-66, 50), (-30, 54), (0, 56), (30, 54), (66, 50), (76, 34), (64, -8), (60, -48),
             (66, -T + 86), (70, -T + 48), (60 + bulge * 0.3, -T + 20), (30, -T + 4)]
        pts = [(X(fx, y, 26 if abs(fx) < 50 else 8), y) for fx, y in L]

        def coat_path(cc):
            spline(cc, pts, closed=True, n=6)

        ctx.new_path()
        coat_path(ctx)
        src(ctx, C["coat"])
        ctx.fill()
        with clipped(ctx, coat_path):
            # тень с теневой стороны (противоположной взгляду)
            sd = -j.dirn if abs(s) > 0.05 else -1
            ctx.new_path()
            spline(ctx, [(x + sd * 26, y + 4) for x, y in pts], closed=True, n=6)
            ctx.rectangle(-400, -400, 800, 800)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, C["coat_sh"])
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            # стёжка: горизонтальные швы с «улыбкой» объёма
            ctx.set_dash([5, 4])
            ctx.set_line_width(1.4)
            for yy in range(-T + 40, 50, 25):
                ctx.new_path()
                for k in range(13):
                    fx = -80 + k * 160 / 12
                    x = X(fx, yy)
                    y = yy + 5 * (1 - (fx / 80) ** 2)
                    (ctx.move_to if k == 0 else ctx.line_to)(x, y)
                src(ctx, alpha(C["stitch"], 0.55))
                ctx.stroke()
            ctx.set_dash([])
            # объёмные «подушки» стёжки: светлые полосы
            for yy in range(-T + 40, 50, 25):
                ctx.new_path()
                for k in range(13):
                    fx = -80 + k * 160 / 12
                    x = X(fx, yy - 12)
                    y = yy - 12 + 5 * (1 - (fx / 80) ** 2)
                    (ctx.move_to if k == 0 else ctx.line_to)(x, y)
                src(ctx, alpha(C["coat_hl"], 0.22))
                ctx.set_line_width(7)
                ctx.stroke()
            # линия запаха (застёжка смещена вправо персонажа)
            ox = -38
            ctx.new_path()
            ctx.move_to(X(ox + 10, -T + 10), -T + 10)
            ctx.curve_to(X(ox, -T + 60), -T + 60, X(ox - 4, -40), -40, X(ox - 2, 56), 56)
            stroke(ctx, lw=0.8, seed=61)
            # клапан запаха — тень
            ctx.new_path()
            ctx.move_to(X(ox + 10, -T + 10) + 3, -T + 12)
            ctx.curve_to(X(ox, -T + 60) + 4, -T + 60, X(ox - 4, -40) + 4, -40, X(ox - 2, 56) + 4, 56)
            src(ctx, alpha(INK, 0.18))
            ctx.set_line_width(5)
            ctx.stroke()
            # пуговицы-палочки с петлями из верёвки
            for yy in (-T + 46, -T + 104, -10, 30):
                bx = X(ox - 2, yy)
                ctx.new_path()
                ctx.move_to(bx + 2, yy - 6)
                ctx.curve_to(bx + 14, yy - 6, bx + 14, yy + 6, bx + 2, yy + 6)
                src(ctx, C["rope"])
                ctx.set_line_width(2.4)
                ctx.stroke()
                with saved(ctx):
                    ctx.translate(bx, yy)
                    ctx.rotate(-0.25)
                    ctx.new_path()
                    from core import rrect
                    rrect(ctx, -12, -4, 24, 8, 4)
                    ink(ctx, C["toggle"], lw=0.7, seed=int(yy), wob=0.4)
            # пояс
            by = -36 + 2 * br
            ctx.new_path()
            bl = [(X(-90, by), by - 8), (X(90, by), by - 8), (X(90, by), by + 8), (X(-90, by), by + 8)]
            ctx.move_to(X(-90, by), by - 8)
            for k in range(1, 13):
                fx = -90 + k * 15
                ctx.line_to(X(fx, by), by - 8 + 3 * (1 - (fx / 90) ** 2))
            for k in range(12, -1, -1):
                fx = -90 + k * 15
                ctx.line_to(X(fx, by), by + 8 + 3 * (1 - (fx / 90) ** 2))
            ctx.close_path()
            ink(ctx, C["belt"], lw=0.8, seed=63, wob=0.5)
            # пряжка
            bx = X(-12, by)
            ctx.new_path()
            from core import rrect
            rrect(ctx, bx - 11, by - 10, 22, 21, 4)
            ink(ctx, C["brass"], lw=0.8, seed=64, wob=0.3)
            ctx.new_path()
            rrect(ctx, bx - 6, by - 5, 12, 11, 2)
            src(ctx, C["belt"])
            ctx.fill()
            # подсумок
            px = X(52, by)
            ctx.new_path()
            rrect(ctx, px - 15, by + 4, 30, 34, 6)
            ink(ctx, shade(C["belt"], 1.15), lw=0.8, seed=65, wob=0.6)
            ctx.new_path()
            ctx.move_to(px - 15, by + 16)
            ctx.curve_to(px - 5, by + 22, px + 5, by + 22, px + 15, by + 16)
            stroke(ctx, lw=0.6, seed=66)
            circle(ctx, px, by + 20, 2.6)
            src(ctx, C["brass"])
            ctx.fill()
            # заплатка
            qx = X(-52, 20)
            with saved(ctx):
                ctx.translate(qx, 22)
                ctx.rotate(0.12)
                ctx.new_path()
                poly(ctx, [(-15, -13), (14, -15), (16, 13), (-14, 15)])
                ink(ctx, C["patch2"], lw=0.7, seed=67, wob=0.5)
                ctx.set_line_width(1.2)
                src(ctx, alpha(C["rope"], 0.9))
                for k in range(5):
                    yy = -10 + k * 5
                    ctx.move_to(-17, yy - 2)
                    ctx.line_to(-12, yy + 2)
                    ctx.move_to(13, yy - 2)
                    ctx.line_to(18, yy + 2)
                ctx.stroke()
            # складки над поясом и под мышками
            for fx, y0, y1 in ((-40, by - 10, by - 34), (30, by - 10, by - 30), (8, by + 10, by + 40)):
                ctx.new_path()
                ctx.move_to(X(fx, y0), y0)
                ctx.curve_to(X(fx + 4, (y0 + y1) / 2), (y0 + y1) / 2, X(fx - 2, y1), y1, X(fx + 3, y1), y1)
                stroke(ctx, lw=0.4, col=alpha(INK, 0.5), seed=fx)
        ctx.new_path()
        coat_path(ctx)
        stroke(ctx, lw=1.05, seed=60)
        # световое окошко
        wx, wy = _proj(0, c, s, 34), -T + self.dims["chest_y"]
        self.window(ctx, ectx, wx, wy, p, c)
        for cc in (ctx, ectx):
            cc.restore()

    def window(self, ctx, ectx, x, y, p, c):
        R = 27
        sx = 0.55 + 0.45 * abs(c)
        k = self.light_level(p)
        with saved(ctx):
            ctx.translate(x, y)
            ctx.scale(sx, 1)
            # латунное кольцо
            ctx.new_path()
            circle(ctx, 0, 0, R)
            ink(ctx, C["brass"], lw=0.9, seed=70, wob=0.4)
            # внутренность
            inner = R * 0.76

            def win_path(cc):
                circle(cc, 0, 0, inner)

            if p.dead and not p.fake:
                ctx.new_path()
                win_path(ctx)
                ctx.set_source(radial(0, 0, inner, [(0, hexc("0b0b12")), (1, hexc("1d2230"))]))
                ctx.fill()
                with clipped(ctx, win_path):
                    # иней
                    src(ctx, (0.75, 0.85, 0.95, 0.55))
                    ctx.set_line_width(0.9)
                    for q in range(9):
                        a = q * 0.7 + 0.3
                        r0 = inner * (0.55 + 0.4 * rnd(q, 5))
                        ctx.move_to(math.cos(a) * inner, math.sin(a) * inner)
                        ctx.line_to(math.cos(a) * r0, math.sin(a) * r0)
                        ctx.line_to(math.cos(a + 0.2) * (r0 - 3), math.sin(a + 0.2) * (r0 - 3))
                    ctx.stroke()
            else:
                col = p.light_col
                ctx.new_path()
                win_path(ctx)
                ctx.set_source(radial(0, 0, inner, [(0, (1, 1, 0.92, 1)), (0.4, (col[0], col[1], col[2], 1)),
                                                    (1, shade(col, 0.7))]))
                ctx.fill()
                if p.fake:
                    with clipped(ctx, win_path):
                        # стеклянный шар с огоньком
                        ctx.new_path()
                        circle(ctx, 0, 1, inner * 0.82)
                        src(ctx, (1, 0.7, 0.35, 0.35))
                        ctx.fill()
                        fl = 0.8 + 0.2 * math.sin(p.t * 19) * math.sin(p.t * 7)
                        ctx.new_path()
                        ctx.move_to(0, inner * 0.45)
                        ctx.curve_to(inner * 0.35, inner * 0.2, inner * 0.2, -inner * 0.3 * fl, 0, -inner * 0.62 * fl)
                        ctx.curve_to(-inner * 0.2, -inner * 0.3 * fl, -inner * 0.35, inner * 0.2, 0, inner * 0.45)
                        src(ctx, (1, 0.95, 0.7, 1))
                        ctx.fill()
                        ellipse(ctx, -inner * 0.35, -inner * 0.35, inner * 0.18, inner * 0.1, -0.6)
                        src(ctx, (1, 1, 1, 0.7))
                        ctx.fill()
            # решётка: крест + кольцо
            ctx.set_line_width(3.2)
            src(ctx, C["brass_dk"])
            ctx.move_to(-inner, 0)
            ctx.line_to(inner, 0)
            ctx.move_to(0, -inner)
            ctx.line_to(0, inner)
            ctx.stroke()
            circle(ctx, 0, 0, inner * 0.45)
            ctx.stroke()
            # заклёпки
            for q in range(8):
                a = TAU * q / 8 + 0.39
                circle(ctx, math.cos(a) * R * 0.88, math.sin(a) * R * 0.88, 2.0)
                src(ctx, shade(C["brass"], 1.25))
                ctx.fill_preserve()
                src(ctx, alpha(INK, 0.6))
                ctx.set_line_width(0.6)
                ctx.stroke()
            ctx.new_path()
            circle(ctx, 0, 0, inner)
            stroke(ctx, lw=0.7, seed=71)
        # свечение
        if k > 0.001:
            col = p.light_col
            with saved(ectx):
                ectx.translate(x, y)
                ectx.scale(sx, 1)
                glow(ectx, 0, 0, 170, col, a=0.55 * k, falloff=2.4)
                glow(ectx, 0, 0, 46, (1, 0.95, 0.8), a=0.9 * k, falloff=1.6)
                # лучики сквозь решётку
                ectx.set_line_width(3)
                for q in range(4):
                    a = TAU * q / 4 + math.pi / 4
                    g = radial(0, 0, 120, [(0, (col[0], col[1], col[2], 0.35 * k)), (1, (col[0], col[1], col[2], 0))])
                    ectx.set_source(g)
                    ectx.move_to(0, 0)
                    ectx.line_to(math.cos(a - 0.12) * 120, math.sin(a - 0.12) * 120)
                    ectx.line_to(math.cos(a + 0.12) * 120, math.sin(a + 0.12) * 120)
                    ectx.close_path()
                    ectx.fill()

    # ------------------------------------------------------------------ #
    def _scarf_anchor(self, j):
        nx, ny = j.neck
        return nx, ny - 8

    def scarf_wrap(self, ctx, j, p):
        nx, ny = self._scarf_anchor(j)
        st = math.sin(p.turn)
        w, h = 116, 44

        def path(cc):
            cc.move_to(nx - w / 2, ny - h * 0.35)
            cc.curve_to(nx - w / 2 - 6, ny + h * 0.5, nx - 20, ny + h * 0.75, nx + st * 12, ny + h * 0.72)
            cc.curve_to(nx + 24, ny + h * 0.75, nx + w / 2 + 6, ny + h * 0.5, nx + w / 2, ny - h * 0.35)
            cc.curve_to(nx + w / 2 - 10, ny - h * 0.7, nx - w / 2 + 10, ny - h * 0.7, nx - w / 2, ny - h * 0.35)
            cc.close_path()

        ctx.new_path()
        path(ctx)
        src(ctx, C["scarf"])
        ctx.fill()
        with clipped(ctx, path):
            # полоски и вязка
            for k, yy in enumerate((ny - 6, ny + 12)):
                ctx.new_path()
                ctx.move_to(nx - w, yy)
                ctx.curve_to(nx - 20, yy + 10, nx + 20, yy + 10, nx + w, yy)
                src(ctx, C["stripe"])
                ctx.set_line_width(6)
                ctx.stroke()
            ctx.set_line_width(1.0)
            src(ctx, alpha(C["scarf_sh"], 0.6))
            for k in range(-10, 11):
                xx = nx + k * 6
                ctx.move_to(xx, ny - h)
                ctx.line_to(xx + 2, ny + h)
            ctx.stroke()
            # тень под подбородком
            ellipse(ctx, nx + st * 14, ny - h * 0.55, w * 0.38, h * 0.38)
            src(ctx, alpha(C["scarf_sh"], 0.55))
            ctx.fill()
        ctx.new_path()
        path(ctx)
        stroke(ctx, lw=1.0, seed=80)
        # перехлёст-узел
        kx = nx - 30 + st * 18
        ctx.new_path()
        ellipse(ctx, kx, ny + 14, 22, 18, 0.3)
        ink(ctx, shade(C["scarf"], 0.92), lw=0.9, seed=81, wob=0.6)
        ctx.new_path()
        ctx.move_to(kx - 14, ny + 6)
        ctx.curve_to(kx - 4, ny + 14, kx + 4, ny + 14, kx + 14, ny + 6)
        stroke(ctx, lw=0.5, col=alpha(INK, 0.6), seed=82)

    def _tail(self, ctx, pts, width, seed, frayed=True):
        ws = [width * (1 - 0.15 * i / (len(pts) - 1)) for i in range(len(pts))]
        P = catmull(pts, 4, False)
        W = resample_widths(ws, len(P))
        outline = tube(P, W)

        def path(cc):
            poly(cc, outline)

        ctx.new_path()
        path(ctx)
        src(ctx, C["scarf"])
        ctx.fill()
        with clipped(ctx, path):
            # поперечные полосы
            acc = 0
            for i in range(1, len(P)):
                x0, y0 = P[i - 1]
                x1, y1 = P[i]
                acc += math.hypot(x1 - x0, y1 - y0)
                band = (acc // 18) % 3 == 1
                if band:
                    dx, dy = x1 - x0, y1 - y0
                    L = math.hypot(dx, dy) or 1
                    nx, ny = -dy / L, dx / L
                    ww = W[i] * 0.7
                    ctx.move_to(x1 + nx * ww, y1 + ny * ww)
                    ctx.line_to(x1 - nx * ww, y1 - ny * ww)
            src(ctx, C["stripe"])
            ctx.set_line_width(5)
            ctx.stroke()
            ctx.new_path()
            poly(ctx, tube([(x + 4, y + 2) for x, y in P], [w * 0.5 for w in W]))
            src(ctx, alpha(C["scarf_sh"], 0.35))
            ctx.fill()
        ctx.new_path()
        path(ctx)
        stroke(ctx, lw=0.9, seed=seed)
        # бахрома
        if frayed:
            x1, y1 = P[-1]
            x0, y0 = P[-2]
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy) or 1
            ux, uy = dx / L, dy / L
            nx, ny = -uy, ux
            ww = W[-1] * 0.45
            ctx.set_line_width(2.2)
            src(ctx, C["scarf_sh"])
            for k in range(6):
                o = -ww + k * ww * 2 / 5
                ctx.move_to(x1 + nx * o, y1 + ny * o)
                ctx.line_to(x1 + nx * o + ux * 12 + noise1(k + p_seed(seed), 3) * 3, y1 + ny * o + uy * 12)
            ctx.stroke()

    def scarf_back(self, ctx, j, p):
        nx, ny = self._scarf_anchor(j)
        st = math.sin(p.turn)
        ax = nx + (40 if st <= 0 else -40) * (0.6 + 0.4 * abs(st))
        side = -1 if st > 0 else 1
        base = side * 0.28
        wind = p.wind + (-p.speed * 0.006 * j.dirn)
        pts = tail_points(ax, ny + 6, 175, 8, p.t, base, wind * 0.75, p.speed, p.seed + 5, stiff=0.35, wave=0.3, freq=1.1)
        self._tail(ctx, pts, 30, 83)

    def scarf_front(self, ctx, j, p):
        nx, ny = self._scarf_anchor(j)
        st = math.sin(p.turn)
        ax = nx - 32 + st * 16
        wind = p.wind - p.speed * 0.003 * j.dirn
        pts = tail_points(ax, ny + 22, 112, 6, p.t, -0.08 + 0.1 * st, wind * 0.35, p.speed, p.seed + 9,
                          stiff=0.75, wave=0.12, freq=0.9)
        self._tail(ctx, pts, 30, 84)

    # ------------------------------------------------------------------ #
    def head(self, ctx, ectx, j, p):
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
        t = p.t
        self.hair_back(ctx, R, s, c, p)
        base = [(0, -1.0), (0.58, -0.9), (0.9, -0.52), (0.97, -0.05), (0.93, 0.32), (0.76, 0.62), (0.44, 0.86),
                (0.04, 0.97), (-0.38, 0.88), (-0.72, 0.64), (-0.92, 0.34), (-0.97, -0.05), (-0.9, -0.52), (-0.58, -0.9)]
        pts = []
        for x, y in base:
            k = 1.0
            if x * s > 0:
                k = 1 - 0.06 * abs(s)
            elif x * s < 0:
                k = 1 + 0.05 * abs(s)
            xs = x * k + s * 0.14 * max(0, y + 0.15)
            pts.append((xs * R, (y + (0.04 * look if y > 0.3 else 0)) * R))

        def face_path(cc):
            spline(cc, pts, closed=True, n=6)

        ear_far_side = 1 if s > 0 else -1
        # ухо за лицом (дальнее) — только почти анфас
        if abs(s) < 0.3:
            self.ear(ctx, ear_far_side * 0.95 * R * c, 0.1 * R, R, s, earring=ear_far_side < 0)
        ctx.new_path()
        face_path(ctx)
        ctx.set_source(radial(s * 0.3 * R, 0.25 * R, 1.3 * R, [(0, shade(C["skin"], 1.04)), (0.7, C["skin"]),
                                                              (1, shade(C["skin"], 0.9))]))
        ctx.fill()
        with clipped(ctx, face_path):
            # тень от волос на лбу
            ctx.new_path()
            ellipse(ctx, s * 0.25 * R, -0.78 * R, 1.25 * R, 0.55 * R)
            src(ctx, alpha(C["skin_sh"], 0.85))
            ctx.fill()
            # теневая сторона щеки
            sd = -1 if s >= 0 else 1
            ctx.new_path()
            face_path(ctx)
            ctx.translate(-sd * 0.16 * R, -0.02 * R)
            face_path(ctx)
            ctx.translate(sd * 0.16 * R, 0.02 * R)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            src(ctx, alpha(C["skin_sh"], 0.55))
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            # тень под подбородком
            ctx.new_path()
            ellipse(ctx, s * 0.2 * R, 1.12 * R, 0.62 * R, 0.24 * R)
            src(ctx, alpha(C["skin_sh"], 0.7))
            ctx.fill()
            # румянец
            for sx in (-1, 1):
                bx = (sx * 0.55 * c + s * 0.5) * R
                if sx * s > 0.55:
                    continue
                g = radial(bx, 0.46 * R, 0.26 * R, [(0, alpha(C["blush"], 0.6 * f.blush)), (1, alpha(C["blush"], 0))])
                ctx.set_source(g)
                ctx.paint()
            # веснушки
            src(ctx, alpha(hexc("a85a36"), 0.8))
            for q in range(26):
                sx = 1 if q % 2 else -1
                ux = sx * (0.1 + 0.46 * rnd(q, 77))
                uy = 0.24 + 0.26 * rnd(q, 78) + abs(ux) * 0.12
                if ux * s > 0.4:
                    continue
                fxp = (ux * c + s * 0.82 * math.sqrt(max(0, 1 - ux * ux))) * R
                circle(ctx, fxp, uy * R, (0.9 + 1.2 * rnd(q, 79)) * R / 88)
                ctx.fill()
        ctx.new_path()
        face_path(ctx)
        stroke(ctx, lw=1.1, seed=90)
        # ближнее ухо
        if abs(s) >= 0.3:
            ex = -ear_far_side * (0.93 * R * c + 0.12 * R * abs(s))
            self.ear(ctx, ex, 0.12 * R, R, s, earring=True)
        else:
            self.ear(ctx, -ear_far_side * 0.95 * R * c, 0.1 * R, R, s, earring=ear_far_side > 0)

        def fx(x, depth):
            return (x * c + s * depth) * R

        eye_y = (0.16 - 0.07 * look) * R
        gx, gy = f.gaze_x, f.gaze_y - look * 0.35
        for side in (-1, 1):
            far = side * s > 0
            rx = 0.215 * R * (c * 0.7 + 0.3 if far else (0.92 + 0.08 * c))
            ex = fx(side * 0.37, 0.74)
            op = f.open_l if side < 0 else f.open_r
            eye(ctx, ectx, ex, eye_y, rx, 0.255 * R, op, gx, gy, C["iris"], C["skin"], side=side, pupil=f.pupil,
                lashes=2, seed=100 + side, iris_r=self.iris_r)
        # нос
        nose_button(ctx, fx(0, 0.98), (0.43 - 0.05 * look) * R, 0.08 * R, s, C["skin"], seed=120)
        # рот
        mouth(ctx, fx(0, 0.9), (0.68 - 0.04 * look) * R, 0.32 * R * (0.8 + 0.2 * c), f.mouth_open, f.mouth_wide,
              f.smile, f.tremble, t, teeth_gap=True, seed=130)
        if f.mouth_open < 0.06:
            # нижняя губа
            ctx.new_path()
            mx = fx(0, 0.9)
            my = (0.68 - 0.04 * look) * R
            ctx.move_to(mx - 0.06 * R, my + 0.07 * R)
            ctx.curve_to(mx - 0.02 * R, my + 0.1 * R, mx + 0.02 * R, my + 0.1 * R, mx + 0.06 * R, my + 0.07 * R)
            stroke(ctx, lw=0.45, col=alpha(INK, 0.45), seed=131)
        if f.tear > 0:
            tx = fx(-0.42 if s >= 0 else 0.42, 0.7)
            ty = eye_y + 0.25 * R + f.tear * 0.5 * R
            ctx.new_path()
            ellipse(ctx, tx, ty, 0.035 * R, 0.05 * R)
            src(ctx, (0.8, 0.9, 1, 0.8))
            ctx.fill()
        # волосы спереди
        self.hair_front(ctx, R, s, c, p)
        # брови поверх чёлки
        for side in (-1, 1):
            far = side * s > 0
            bx = fx(side * 0.37, 0.78)
            bw = 0.36 * R * (c * 0.7 + 0.3 if far else 1)
            brow(ctx, bx, (-0.2 - 0.06 * look) * R, bw, self.brow_th * R, f.brow_l if side < 0 else f.brow_r, f.worry, f.angry,
                 side, scar=(side == 1), col=hexc("4a1a0c"), seed=110 + side)
        # шрам через левую бровь Яси (правая на экране)
        scx = fx(0.44, 0.78)
        ctx.new_path()
        ctx.move_to(scx - 0.03 * R, (-0.36 - 0.06 * look) * R)
        ctx.line_to(scx + 0.03 * R, (-0.06 - 0.06 * look) * R)
        src(ctx, alpha(hexc("f2b2a2"), 0.95))
        ctx.set_line_width(0.04 * R)
        ctx.stroke()
        for cc in (ctx, ectx):
            cc.restore()

    def ear(self, ctx, x, y, R, s, earring=False):
        with saved(ctx):
            ctx.translate(x, y)
            sx = -1 if x < 0 else 1
            ctx.new_path()
            ellipse(ctx, sx * 0.04 * R, 0, 0.15 * R, 0.21 * R, sx * 0.2)
            ink(ctx, C["skin"], lw=0.9, seed=140, wob=0.5)
            ctx.new_path()
            ctx.move_to(sx * 0.06 * R, -0.1 * R)
            ctx.curve_to(sx * 0.13 * R, -0.04 * R, sx * 0.1 * R, 0.08 * R, sx * 0.02 * R, 0.1 * R)
            stroke(ctx, lw=0.5, col=alpha(INK, 0.7), seed=141)
            ctx.new_path()
            ellipse(ctx, sx * 0.05 * R, 0.0, 0.06 * R, 0.1 * R, sx * 0.2)
            src(ctx, alpha(C["skin_sh"], 0.6))
            ctx.fill()
            if earring:
                ctx.new_path()
                ctx.arc(sx * 0.06 * R, 0.24 * R, 0.055 * R, 0, TAU)
                src(ctx, C["brass"])
                ctx.set_line_width(0.024 * R)
                ctx.stroke()

    def _hx(self, x, y, R, s, c):
        """Проекция точки на «сфере» причёски."""
        depth = math.sqrt(max(0.0, 1 - min(1, x * x)))
        return (x * (c * 0.55 + 0.45) + s * depth * (0.55 if y > -0.9 else 0.3)) * R

    def hair_back(self, ctx, R, s, c, p):
        cx = -s * 0.12 * R
        sw = 0.02 * math.sin(p.t * 1.1) + 0.04 * p.wind
        pts = [(-1.06, 0.0), (-1.06, -0.55), (-0.74, -1.0), (0.0, -1.16), (0.74, -1.0), (1.06, -0.55),
               (1.08, 0.0), (1.07 + sw, 0.42), (1.0 + sw, 0.7), (0.9 + sw, 0.58), (0.84 + sw, 0.74), (0.7, 0.52),
               (0.5, 0.56), (-0.5, 0.56), (-0.7, 0.52), (-0.84 + sw, 0.76), (-0.94 + sw, 0.6), (-1.02 + sw, 0.72),
               (-1.08 + sw, 0.42)]
        P = [(cx + x * R * (1.0 if x * s >= 0 else 1.0 + 0.07 * abs(s)), y * R) for x, y in pts]
        ctx.new_path()
        spline(ctx, P, closed=True, n=5)
        ctx.set_source(linear(0, -R, 0, 0.8 * R, [(0, C["hair"]), (1, C["hair_sh"])]))
        ink(ctx, None, lw=0, wob=0.8, seed=150, keep=True)
        ctx.fill_preserve()
        stroke(ctx, lw=1.0, seed=150, wob=0)

    def hair_front(self, ctx, R, s, c, p):
        t = p.t
        H = lambda x, y: (self._hx(x, y, R, s, c), y * R)
        hair = C["hair"]
        sway = 0.015 * math.sin(t * 1.7) + 0.03 * p.wind
        # внешний край: от левого виска через макушку к правому
        outer = [(-1.0, 0.05), (-1.03, -0.5), (-0.75, -0.97), (0.0, -1.15), (0.75, -0.97), (1.03, -0.5), (1.0, 0.05)]
        # внутренний край: правая боковая прядь, чёлка «как стригла сама», левая боковая прядь
        # (x, y, тип) тип: 't' — кончик, 'n' — выемка
        inner = [(0.9 + sway, 0.62, 't'), (0.8, -0.05, 'n'), (0.7, -0.24, 't'), (0.6, -0.5, 'n'), (0.46, -0.3, 't'),
                 (0.36, -0.52, 'n'), (0.22, -0.4, 't'), (0.12, -0.56, 'n'), (-0.02 + sway, -0.26, 't'),
                 (-0.12, -0.55, 'n'), (-0.26 + sway, -0.36, 't'), (-0.38, -0.53, 'n'), (-0.52 + sway, -0.28, 't'),
                 (-0.64, -0.5, 'n'), (-0.74, -0.2, 't'), (-0.82, -0.04, 'n'), (-0.9 + sway, 0.64, 't')]
        O = [H(x, y) for x, y in outer]
        I = [(H(x, y), k) for x, y, k in inner]

        def path(cc):
            pts = catmull(O, 6, False)
            cc.move_to(*pts[0])
            for q in pts[1:]:
                cc.line_to(*q)
            prev = I[0][0]
            cc.line_to(*prev)
            for (q, k) in I[1:]:
                (x0, y0), (x1, y1) = prev, q
                if k == 'n':
                    # от кончика вверх к выемке: вогнутая кривая
                    cc.curve_to(x0 + (x1 - x0) * 0.15, y0 - (y0 - y1) * 0.55, x1 - (x1 - x0) * 0.25, y1 + (y0 - y1) * 0.12, x1, y1)
                else:
                    cc.curve_to(x0 + (x1 - x0) * 0.3, y0 + (y1 - y0) * 0.15, x1 - (x1 - x0) * 0.15, y1 - (y1 - y0) * 0.55, x1, y1)
                prev = q
            cc.close_path()

        ctx.new_path()
        path(ctx)
        ctx.set_source(linear(0, -1.15 * R, 0, 0.6 * R, [(0, shade(hair, 1.1)), (0.55, hair), (1, shade(hair, 0.8))]))
        ctx.fill()
        with clipped(ctx, path):
            # блик-ободок
            ctx.new_path()
            ctx.arc(s * 0.3 * R, -0.2 * R, 0.84 * R, math.pi * 1.12, math.pi * 1.66)
            src(ctx, alpha(C["hair_hl"], 0.65))
            ctx.set_line_width(0.1 * R)
            ctx.stroke()
            # пряди: тонкие линии от макушки к выемкам
            src(ctx, alpha(C["hair_sh"], 0.8))
            ctx.set_line_width(0.016 * R)
            crown = H(0.05, -1.05)
            for (q, k) in I:
                if k != 'n':
                    continue
                ctx.move_to(*crown)
                mx = (crown[0] + q[0]) / 2 + (q[0] - crown[0]) * 0.2
                ctx.curve_to(mx, crown[1] + (q[1] - crown[1]) * 0.4, q[0], q[1] - 0.25 * R, q[0], q[1] + 0.04 * R)
            ctx.stroke()
            # тень у корней чёлки
            ctx.new_path()
            ellipse(ctx, s * 0.3 * R, -0.18 * R, 0.9 * R, 0.3 * R)
            src(ctx, alpha(C["hair_sh"], 0.35))
            ctx.fill()
        ctx.new_path()
        path(ctx)
        stroke(ctx, lw=1.0, seed=158)
        # непослушные волоски, торчащие за силуэт
        for k, (x0, y0, ang) in enumerate(((-0.62, -0.92, -2.2), (0.42, -1.06, -1.0), (0.96, -0.62, -0.4))):
            a = H(x0, y0)
            L = 0.26 * R
            w = 0.12 * math.sin(t * 2 + k) + 0.25 * p.wind
            ctx.new_path()
            ctx.move_to(*a)
            ctx.curve_to(a[0] + math.cos(ang + w) * L * 0.5, a[1] + math.sin(ang + w) * L * 0.5,
                         a[0] + math.cos(ang + 0.5 + w) * L, a[1] + math.sin(ang + 0.5 + w) * L,
                         a[0] + math.cos(ang + 1.0 + w) * L * 1.15, a[1] + math.sin(ang + 1.0 + w) * L * 1.15)
            src(ctx, INK)
            ctx.set_line_width(0.028 * R)
            ctx.stroke_preserve()
            src(ctx, C["hair"])
            ctx.set_line_width(0.012 * R)
            ctx.stroke()
        # косичка с латунной бусиной (на правой стороне Яси — экранная левая)
        bside = -1
        if not (bside * s > 0.45):
            bx, by = H(bside * 0.92, 0.05)
            pts = tail_points(bx, by, 0.85 * R, 7, t, 0.06 + p.wind * 0.3, p.wind * 0.5, p.speed,
                              p.seed + 21, stiff=0.6, wave=0.12, freq=0.8)
            for i in range(len(pts) - 1):
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                ctx.new_path()
                ellipse(ctx, mx, my, 0.06 * R, 0.085 * R,
                        math.atan2(y1 - y0, x1 - x0) + math.pi / 2 + (0.4 if i % 2 else -0.4))
                ink(ctx, hair if i % 2 else shade(hair, 0.85), lw=0.6, seed=180 + i, wob=0.3)
            ex, ey = pts[-1]
            ctx.new_path()
            circle(ctx, ex, ey + 0.05 * R, 0.075 * R)
            ink(ctx, C["brass"], lw=0.7, seed=190, wob=0.2)
            circle(ctx, ex - 0.025 * R, ey + 0.025 * R, 0.022 * R)
            src(ctx, (1, 1, 0.9, 0.85))
            ctx.fill()
        # вихор-«антенна»
        cx, cy = H(0.1, -1.08)
        wob = 0.18 * math.sin(t * 2.2) + 0.12 * fbm1(t * 1.5, 7) + p.wind * 0.3 - p.speed * 0.0008 * (1 if s >= 0 else -1)
        tip = (cx + math.sin(0.5 + wob) * 0.36 * R, cy - math.cos(0.5 + wob) * 0.36 * R)
        curl = (tip[0] + math.sin(1.9 + wob) * 0.12 * R, tip[1] - math.cos(1.9 + wob) * 0.12 * R)
        ctx.new_path()
        ctx.move_to(cx - 0.07 * R, cy + 0.06 * R)
        ctx.curve_to(cx - 0.02 * R, cy - 0.2 * R, tip[0] - 0.08 * R, tip[1] + 0.05 * R, curl[0], curl[1])
        ctx.curve_to(tip[0] - 0.01 * R, tip[1] + 0.12 * R, cx + 0.06 * R, cy - 0.12 * R, cx + 0.07 * R, cy + 0.07 * R)
        ctx.close_path()
        ink(ctx, C["hair"], lw=0.8, seed=195, wob=0.4)


def p_seed(s):
    return s * 13
