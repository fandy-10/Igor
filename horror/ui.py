"""Интерфейс поверх кадра: таймер, субтитры, плашка «нет сети», правила, счётчик, финальный выбор."""
from __future__ import annotations

import math

import cairo

from art import hexc

W, H = 720, 1280
FONT = "Inter ExtraBold"
FONT_MED = "Inter SemiBold"
MONO = "DejaVu Sans Mono"

RED = hexc("F04A3A")
WHITE = (1, 1, 1)
BLUE = hexc("8EC5FF")


def ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def back_out(k):
    k = max(0.0, min(1.0, k))
    c = 1.70158
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


def rounded(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def font(ctx, size, face=FONT, bold=False):
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text_c(ctx, s, x, y, color=WHITE, size=40, face=FONT, outline=0, alpha=1.0, bold=False, shadow=True):
    font(ctx, size, face, bold)
    e = ctx.text_extents(s)
    tx = x - e.width / 2 - e.x_bearing
    if shadow:
        ctx.move_to(tx + 2, y + 4)
        ctx.text_path(s)
        ctx.set_source_rgba(0, 0, 0, 0.45 * alpha)
        ctx.fill()
    ctx.move_to(tx, y)
    ctx.text_path(s)
    if outline:
        ctx.set_source_rgba(0.07, 0.06, 0.08, alpha)
        ctx.set_line_width(outline)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*color[:3], alpha)
    ctx.fill()
    return e.width


# --------------------------------------------------------------------------- #
def timer(ctx, s, glitch=0.0):
    font(ctx, 22, MONO, bold=True)
    e = ctx.text_extents("00:00:00")
    w, h = e.width + 26, 36
    x, y = W / 2 - w / 2, 92
    rounded(ctx, x, y, w, h, 9)
    ctx.set_source_rgba(0.06, 0.06, 0.09, 0.78)
    ctx.fill()
    ctx.move_to(x + 13, y + 25)
    ctx.set_source_rgba(1, 0.35, 0.3, 1) if glitch > 0 else ctx.set_source_rgb(1, 1, 1)
    ctx.show_text(s)


def subtitle(ctx, words, appear_k=1.0, y=H * 0.70):
    """words: [(текст, цвет)], уже ЗАГЛАВНЫМИ."""
    size = 50
    font(ctx, size)
    space = ctx.text_extents(" ").x_advance + 4
    widths = [ctx.text_extents(w).x_advance for w, _ in words]
    total = sum(widths) + space * (len(words) - 1)
    lines = [list(range(len(words)))]
    if total > W - 70 and len(words) > 1:
        lines = [list(range(len(words) - 1)), [len(words) - 1]] if len(words) == 2 else \
            [list(range((len(words) + 1) // 2)), list(range((len(words) + 1) // 2, len(words)))]
    s = 0.86 + 0.14 * back_out(appear_k)
    ctx.save()
    ctx.translate(W / 2, y)
    ctx.scale(s, s)
    lh = size * 1.12
    y0 = -(len(lines) - 1) * lh / 2
    for li, idxs in enumerate(lines):
        lw = sum(widths[i] for i in idxs) + space * (len(idxs) - 1)
        x = -lw / 2
        for i in idxs:
            wtxt, col = words[i]
            yy = y0 + li * lh
            # тень
            ctx.move_to(x + 3, yy + 5)
            ctx.text_path(wtxt)
            ctx.set_source_rgba(0, 0, 0, 0.55)
            ctx.fill()
            ctx.move_to(x, yy)
            ctx.text_path(wtxt)
            ctx.set_source_rgba(0.08, 0.06, 0.08, 1)
            ctx.set_line_width(7)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke_preserve()
            ctx.set_source_rgb(*col)
            ctx.fill()
            x += widths[i] + space
    ctx.restore()


def no_signal(ctx, k, name="Мама", city="Сочи · 2 100 км"):
    a = ease(k * 3)
    yy = 190 - 40 * (1 - back_out(min(1, k * 3)))
    w, h = 330, 128
    x = W / 2 - w / 2
    ctx.save()
    rounded(ctx, x, yy, w, h, 22)
    ctx.set_source_rgba(0.08, 0.08, 0.11, 0.9 * a)
    ctx.fill()
    text_c(ctx, name, W / 2, yy + 44, WHITE, 32, FONT, alpha=a, shadow=False)
    blink = 1.0 if int(k * 8) % 2 == 0 else 0.55
    text_c(ctx, "Нет сети", W / 2, yy + 78, RED, 22, FONT_MED, alpha=a * blink, shadow=False)
    text_c(ctx, city, W / 2, yy + 108, (0.75, 0.75, 0.8), 19, FONT_MED, alpha=a, shadow=False)
    # перечёркнутая антенна
    ax, ay = x + w - 44, yy + 26
    ctx.set_source_rgba(1, 1, 1, 0.7 * a)
    for i in range(4):
        ctx.rectangle(ax + i * 7, ay + 16 - i * 5, 5, 4 + i * 5)
    ctx.fill()
    ctx.set_source_rgba(*RED, a)
    ctx.set_line_width(3)
    ctx.move_to(ax - 3, ay - 2)
    ctx.line_to(ax + 30, ay + 22)
    ctx.stroke()
    ctx.restore()


def rules_full(ctx, rules, shown, title="ПРАВИЛА ТЁТИ ВАЛИ", k_last=1.0, contradiction=(1, 3), show_neq=False):
    """Список правил на весь экран (бумага)."""
    ctx.set_source_rgb(*hexc("eee6d3"))
    ctx.paint()
    g = cairo.RadialGradient(W / 2, H / 2, 200, W / 2, H / 2, 900)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0.25, 0.15, 0.05, 0.55)
    ctx.set_source(g)
    ctx.paint()
    text_c(ctx, title, W / 2, 250, hexc("1f2547"), 46, FONT, shadow=False)
    ctx.set_source_rgb(*hexc("1f2547"))
    ctx.set_line_width(4)
    ctx.move_to(130, 278)
    ctx.line_to(590, 278)
    ctx.stroke()
    ys = []
    y = 360
    for i, (txt, danger) in enumerate(rules):
        lines = txt.split("\n")
        ys.append((y, y + 36 * (len(lines) - 1)))
        if i < shown:
            a = ease(k_last * 2.5) if i == shown - 1 else 1.0
            dx = (1 - a) * 40
            col = RED if danger else hexc("1f2547")
            font(ctx, 34)
            ctx.move_to(70 + dx, y)
            ctx.set_source_rgba(*col, a)
            ctx.show_text(f"{i + 1}.")
            for j, ln in enumerate(lines):
                font(ctx, 31)
                ctx.move_to(120 + dx, y + j * 38)
                ctx.set_source_rgba(*col, a)
                ctx.show_text(ln)
        y += 38 * len(lines) + 46
    if show_neq:
        a, b = contradiction
        y1 = ys[a][0] - 12
        y2 = ys[b][1] - 12
        ctx.set_source_rgb(*RED)
        ctx.set_line_width(4)
        ctx.move_to(640, y1)
        ctx.line_to(662, y1)
        ctx.line_to(662, y2)
        ctx.line_to(640, y2)
        ctx.stroke()
        text_c(ctx, "≠", 676 - 30, (y1 + y2) / 2 + 14, RED, 46, "DejaVu Sans", shadow=False)
    return ys


def rules_panel(ctx, rules, highlight=(), title="ПРАВИЛА ТЁТИ ВАЛИ", y=150, a=1.0):
    w = 620
    x = W / 2 - w / 2
    h = 56 + 34 * len(rules)
    rounded(ctx, x, y, w, h, 16)
    ctx.set_source_rgba(0.07, 0.07, 0.1, 0.82 * a)
    ctx.fill()
    text_c(ctx, title, W / 2, y + 34, hexc("ff8a7a"), 20, FONT, alpha=a, shadow=False)
    for i, (txt, danger) in enumerate(rules):
        col = RED if (danger or i in highlight) else WHITE
        al = a if (not highlight or i in highlight) else a * 0.45
        font(ctx, 20)
        ctx.move_to(x + 24, y + 70 + i * 34)
        ctx.set_source_rgba(*col, al)
        ctx.show_text(f"{i + 1}. " + txt.replace("\n", " "))


def counter(ctx, n, label="«МИЛА…»", y=170, pulse=0.0):
    w, h = 190, 70
    x = W / 2 - w / 2
    rounded(ctx, x, y, w, h, 14)
    ctx.set_source_rgba(0.07, 0.07, 0.1, 0.85)
    ctx.fill()
    text_c(ctx, label, W / 2, y + 24, (0.8, 0.8, 0.85), 15, FONT_MED, shadow=False)
    for i in range(3):
        cx = W / 2 + (i - 1) * 44
        cy = y + 48
        ctx.arc(cx, cy, 12 + (2 * pulse if i == n - 1 else 0), 0, 2 * math.pi)
        if i < n:
            ctx.set_source_rgb(*RED)
            ctx.fill()
        else:
            ctx.set_source_rgb(0.85, 0.85, 0.9)
            ctx.set_line_width(2.5)
            ctx.stroke()


def sound_marks(ctx, x, y, k, word="ТУК", size=44, color=WHITE, rot=0.0):
    """Звук графикой: чёрточки-лучи и надпись."""
    a = 1 - ease(max(0, k - 0.6) / 0.4)
    s = 0.7 + 0.3 * back_out(min(1, k * 4))
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(s, s)
    ctx.set_source_rgba(1, 1, 1, a)
    ctx.set_line_width(5)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for ang in (-60, -30, 0, 30, 60, 120, 150, 180, 210, 240):
        r0, r1 = 70, 98
        t = math.radians(ang)
        ctx.move_to(r0 * math.cos(t), r0 * math.sin(t) * 0.8)
        ctx.line_to(r1 * math.cos(t), r1 * math.sin(t) * 0.8)
    ctx.stroke()
    text_c(ctx, word, 0, size * 0.36, color, size, FONT, outline=7, alpha=a)
    ctx.restore()


def badge(ctx, x, y, n, color):
    ctx.arc(x, y, 22, 0, 2 * math.pi)
    ctx.set_source_rgb(*color)
    ctx.fill_preserve()
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(3)
    ctx.stroke()
    text_c(ctx, str(n), x, y + 9, WHITE, 26, FONT, shadow=False)


def final_choice(ctx, k, draw_pic1, draw_pic2, opt1, opt2, sub1, sub2, question="ЧТО МНЕ ДЕЛАТЬ?"):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hexc("231c3d"))
    g.add_color_stop_rgb(1, *hexc("140f24"))
    ctx.set_source(g)
    ctx.paint()
    a = ease(k * 4)
    text_c(ctx, question, W / 2, 290, WHITE, 50, FONT, alpha=a)
    for i, (pic, opt, sub, col) in enumerate(((draw_pic1, opt1, sub1, hexc("3d8bff")),
                                             (draw_pic2, opt2, sub2, hexc("ff8a1f")))):
        kk = back_out(min(1, max(0, k * 4 - 0.4 - i * 0.3)))
        x = 60 + i * 320
        y = 360
        w, h = 280, 400
        ctx.save()
        ctx.translate(x + w / 2, y + h / 2)
        ctx.scale(kk, kk)
        ctx.translate(-(x + w / 2), -(y + h / 2))
        rounded(ctx, x, y, w, h, 20)
        ctx.save()
        ctx.clip()
        ctx.translate(x, y)
        pic(ctx, w, h)
        ctx.restore()
        rounded(ctx, x, y, w, h, 20)
        ctx.set_source_rgb(*col)
        ctx.set_line_width(6)
        ctx.stroke()
        badge(ctx, x + 10, y + 10, i + 1, col)
        text_c(ctx, opt, x + w / 2, y + h + 56, WHITE, 32, FONT)
        text_c(ctx, sub, x + w / 2, y + h + 92, RED, 20, FONT_MED)
        ctx.restore()
    # кнопка
    kb = ease(max(0, k * 4 - 1.2))
    bw, bh = 470, 76
    bx, by = W / 2 - bw / 2, 1010
    pulse = 1 + 0.03 * math.sin(k * 40)
    ctx.save()
    ctx.translate(W / 2, by + bh / 2)
    ctx.scale(pulse, pulse)
    ctx.translate(-W / 2, -(by + bh / 2))
    rounded(ctx, bx, by, bw, bh, 38)
    ctx.set_source_rgba(*RED, kb)
    ctx.fill()
    text_c(ctx, "ГОЛОСУЙ В КОММЕНТАРИЯХ", W / 2, by + 49, WHITE, 28, FONT, alpha=kb, shadow=False)
    ctx.restore()
