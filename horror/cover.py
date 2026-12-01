#!/usr/bin/env python3
"""
Обложка серии в PNG 1080x1920 (9:16), крупный текст по центру.

  python horror/cover.py --episode episode02
"""
from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

import cairo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import art  # noqa: E402
import scenes as sc  # noqa: E402
import ui  # noqa: E402
from art import hexc  # noqa: E402

W, H = 720, 1280
SCALE = 1.5          # 720x1280 -> 1080x1920


def blurred_bg(ctx, draw, factor=5):
    """Размытый фон для поверхности 1080x1920 (scenes.blurred рассчитан на 720x1280)."""
    small = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(W * SCALE / factor), int(H * SCALE / factor))
    c2 = cairo.Context(small)
    c2.scale(SCALE / factor, SCALE / factor)
    draw(c2)
    ctx.save()
    ctx.identity_matrix()
    ctx.scale(factor, factor)
    ctx.set_source_surface(small, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
    ctx.paint()
    ctx.restore()


def vignette(ctx, strength=0.75):
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.28, W / 2, H / 2, H * 0.78)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, strength)
    ctx.set_source(g)
    ctx.paint()


class _T:
    """Минимальное «время» для функций рисования серии."""
    t, lt, k, dur = 0.7, 0.7, 0.5, 1.0

    def blink(self, *_):
        return 0.0

    def env(self, *_):
        return 0.0


def title_block(ctx, title, accent_word, tagline, y=640):
    # тёмная подложка-полоса под текстом
    g = cairo.LinearGradient(0, y - 170, 0, y + 150)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(0.3, 0, 0, 0, 0.55)
    g.add_color_stop_rgba(0.7, 0, 0, 0, 0.55)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g)
    ctx.rectangle(0, y - 170, W, 320)
    ctx.fill()
    words = title.split()
    size = 118
    ui.font(ctx, size)
    widths = [ctx.text_extents(w).x_advance for w in words]
    space = ctx.text_extents(" ").x_advance + 10
    while sum(widths) + space * (len(words) - 1) > W - 60:
        size -= 4
        ui.font(ctx, size)
        widths = [ctx.text_extents(w).x_advance for w in words]
        space = ctx.text_extents(" ").x_advance + 10
    x = W / 2 - (sum(widths) + space * (len(words) - 1)) / 2
    for w, wd in zip(words, widths):
        col = ui.RED if w == accent_word else ui.WHITE
        for dx, dy, a in ((6, 9, 0.6),):
            ctx.move_to(x + dx, y + dy)
            ctx.text_path(w)
            ctx.set_source_rgba(0, 0, 0, a)
            ctx.fill()
        ctx.move_to(x, y)
        ctx.text_path(w)
        ctx.set_source_rgb(0.07, 0.05, 0.07)
        ctx.set_line_width(14)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*col)
        ctx.fill()
        x += wd + space
    ui.text_c(ctx, tagline, W / 2, y + 78, hexc("FFD36B"), 40, ui.FONT, outline=9)


def cover_episode02(ctx):
    ep = importlib.import_module("episode02")
    T = _T()
    # фон: прихожая ночью, холодный свет из-под двери
    blurred_bg(ctx, lambda c: ep.hall(c, T.t, lit=0.4, cold=1.0, face_k=1.0), factor=4)
    sc.grade(ctx, "night", 0.7)
    # Двойник сверху
    ctx.save()
    ctx.translate(360, 300)
    ctx.scale(1.75, 1.75)
    art.papa(ctx, {"t": T.t, "double": True, "body": True})
    ctx.restore()
    ep.snow(ctx, 2.0, 0.5, 0.7, area=(0, 0, W, 560))
    sc.grade(ctx, "red", 0.35)
    # Ваня снизу, рот заклеен
    ctx.save()
    ctx.translate(360, 1040)
    ctx.scale(1.75, 1.75)
    art.vanya(ctx, {"t": T.t, "tape": 2, "brows": "worried", "wide": 1.2, "look": (0, -0.9), "sweat": True})
    ctx.restore()
    vignette(ctx, 0.75)
    title_block(ctx, "ПАПА ДОМА", "ДОМА", "КТО ИЗ НИХ НАСТОЯЩИЙ?")
    ui.timer(ctx, "03:00:00")


def cover_episode03(ctx):
    ep = importlib.import_module("episode03")
    T = _T()

    def under(c):
        c.save()
        c.translate(360, 330)
        c.scale(1.35, 1.35)
        art.donny_face(c, {"t": T.t, "jaw": 0.7, "look": 0.2})
        c.restore()
    # лёд сверху, под ним Донный с раскрытой пастью
    ep.ice_top(ctx, T.t, under=under, snow_cover=0.0, tint=0.35,
               cracks=[[(360, 560), (300, 470), (330, 380)], [(360, 560), (470, 500), (520, 420)]])
    sc.grade(ctx, "red", 0.35)
    # снизу Федя лежит на льду
    art.plain_rect(ctx, -100, 860, 920, 600, ep.ICE_SNOW)
    ctx.save()
    ctx.translate(360, 1030)
    ctx.scale(1.55, 1.55)
    art.fedya(ctx, {"t": T.t, "body": False, "mouth_kind": "O", "brows": "worried", "wide": 1.2,
                    "look": (0, -0.9), "sweat": True, "frost": 0.3})
    for side in (-1, 1):
        art.shape(ctx, art.ell(side * 150, 120, 50, 30), art.hexc("3d3d48"), seed=1711 + side)
    ctx.restore()
    ep.snow(ctx, 2.0, 0.7, 0.8)
    vignette(ctx, 0.75)
    title_block(ctx, "ПОДО ЛЬДОМ", "ЛЬДОМ", "ОН ИДЁТ ЗА ШАГАМИ")
    ui.timer(ctx, "03:00:00")


def cover_episode04(ctx):
    ep = importlib.import_module("episode04")
    import art3 as A
    T = _T()
    # фон: ночное озеро с сиянием, прорубь, из неё поднимается Донный с острогой в голове
    ep.world(ctx, 2.0, horizon=430, props=False)
    ep.hole_ice(ctx, 2.0, 360, 620, 330, 90, ripple=False)
    ctx.save()
    ctx.rectangle(-100, -100, 920, 720)
    ctx.clip()
    ctx.save()
    ctx.translate(360, 330)
    ctx.scale(0.95, 0.95)
    A.donny_face(ctx, {"t": 2.0, "jaw": 0.45, "look": 0.0})
    ctx.restore()
    ctx.restore()
    art.shape(ctx, [(30, 610), (690, 610), (680, 670), (40, 670)], art.hexc("070d1e"), None, seed=5)
    sc.grade(ctx, "red", 0.35)
    # снизу Федя с тетрадью «Правила Донного»
    art.plain_rect(ctx, -100, 880, 920, 600, art.hexc("5a4a3a"))
    ctx.save()
    ctx.translate(360, 960)
    ctx.scale(1.45, 1.45)
    A.fedya_body(ctx, {"t": 1.0, "arms": "down"})
    A.fedya_head(ctx, {"t": 1.0, "brows": "worried", "mouth_kind": "O", "wide": 1.2, "look": (0, -0.9),
                       "tears": True, "sweat": True})
    ctx.restore()
    ctx.save()
    ctx.translate(360, 1200)
    ctx.rotate(-0.06)
    art.shape(ctx, art.rrect(-150, -80, 300, 170, 10), art.hexc("5f7f6a"), seed=6, lw=5)
    art.shape(ctx, art.rrect(-120, -60, 240, 80, 6), art.hexc("e8dcc0"), seed=7, lw=3.5)
    ui.font(ctx, 19)
    ctx.set_source_rgb(*art.hexc("2a3f8f"))
    ctx.move_to(-106, -28)
    ctx.show_text("ПРАВИЛА ДОННОГО")
    ui.font(ctx, 18, ui.FONT_MED)
    ctx.move_to(-106, 2)
    ctx.show_text("Миша, 1956 г.")
    ctx.restore()
    for side in (-1, 1):
        A.mitten(ctx, 360 + side * 150, 1220, 1.3, side * 0.4, A.MITT_F, seed=90 + side)
    ep.snow(ctx, 2.0, 0.7)
    vignette(ctx, 0.75)
    title_block(ctx, "ПОДО ЛЬДОМ 2", "2", "СКАЖИ МОЁ ИМЯ")
    ui.timer(ctx, "03:00:34")


def cover_episode05(ctx):
    ep = importlib.import_module("episode05")
    import art3 as A
    # сверху: Донный в проруби с человеческими глазами и слезами
    ep.world(ctx, 2.0, horizon=430, props=False)
    ep.hole_ice(ctx, 2.0, 360, 620, 330, 90, ripple=False)
    ctx.save()
    ctx.rectangle(-100, -100, 920, 720)
    ctx.clip()
    ctx.save()
    ctx.translate(360, 330)
    ctx.scale(0.95, 0.95)
    A.donny_face(ctx, {"t": 2.0, "jaw": 0.1, "look": 0.0})
    ep.human_eyes(ctx, 1.0, 2.3)
    ctx.restore()
    ctx.restore()
    art.shape(ctx, [(30, 610), (690, 610), (680, 670), (40, 670)], art.hexc("070d1e"), None, seed=5)
    # снизу: тёплая изба, прадед с перепончатой рукой
    ctx.save()
    ctx.rectangle(-100, 860, 920, 600)
    ctx.clip()
    ep.izba(ctx, 2.0)
    ctx.restore()
    ctx.save()
    ctx.translate(250, 1000)
    ctx.scale(1.25, 1.25)
    A.ded_body(ctx, {"t": 1.0})
    A.ded_head(ctx, {"t": 1.0, "brows": "neutral", "look": (0.3, -0.6), "blink": 0.0, "breath": False})
    ctx.restore()
    ctx.save()
    ctx.translate(540, 1110)
    ctx.scale(0.8, 0.8)
    ctx.rotate(0.15)
    ep.webbed_hand(ctx, 1.0, 1.0)
    ctx.restore()
    sc.grade(ctx, "cold", 0.15)
    ep.snow(ctx, 2.0, 0.6)
    vignette(ctx, 0.75)
    title_block(ctx, "ПОДО ЛЬДОМ: ФИНАЛ", "ФИНАЛ", "НОВЫЙ ДОННЫЙ?")
    ui.timer(ctx, "07:14:00")


COVERS = {"episode02": cover_episode02, "episode03": cover_episode03, "episode04": cover_episode04,
          "episode05": cover_episode05}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", default="episode02")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    out = a.out or HERE.parent / "output" / f"{a.episode}_cover.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(W * SCALE), int(H * SCALE))
    ctx = cairo.Context(surf)
    ctx.scale(SCALE, SCALE)
    COVERS[a.episode](ctx)
    surf.write_to_png(str(out))
    print(out)


if __name__ == "__main__":
    main()
