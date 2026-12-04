"""Интерфейс сканера (раздел 13 скилла): HUD, всплывающие окна, курсор, субтитры, титры.

Рисуется поверх кадра ПОСЛЕ камеры и плёнки, поэтому не качается вместе со сценой
(кроме тряски на ударах — её передают явно через shake).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from gfx import (GREY, H, W, WHITE, Layers, Theme, add_region, clamp, ease_out, ease_out_back, flicker, font,
                 lerp, text_size)

PANEL = (6, 4, 10, 200)


def ui_layers(frame: Image.Image) -> Layers:
    L = Layers.__new__(Layers)
    L.w, L.h = W, H
    L.base = frame
    L.glow = Image.new("RGB", (W, H), (0, 0, 0))
    L.d = ImageDraw.Draw(L.base, "RGBA")
    L.g = ImageDraw.Draw(L.glow, "RGBA")
    return L


def brackets(d, box, col, ln=34, wd=6):
    x0, y0, x1, y1 = box
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((cx, cy, cx + ln * sx, cy), fill=col, width=wd)
        d.line((cx, cy, cx, cy + ln * sy), fill=col, width=wd)


# --------------------------------------------------------------------------- #
# Окно
# --------------------------------------------------------------------------- #
class Window:
    """Окно интерфейса, рисуется в собственный тайл (RGBA + свечение)."""

    def __init__(self, theme: Theme, w: int, h: int, title: str, icon: str = "!", critical=False):
        self.theme, self.w, self.h, self.title, self.icon = theme, w, h, title, icon
        self.pad = 40
        self.img = Image.new("RGBA", (w + self.pad * 2, h + self.pad * 2), (0, 0, 0, 0))
        self.gl = Image.new("RGB", self.img.size, (0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.g = ImageDraw.Draw(self.gl, "RGBA")
        self.critical = critical
        self.x0, self.y0 = self.pad, self.pad
        self.body_y = self.pad + 56 + 26

    def frame(self, t: float):
        th, p = self.theme, self.pad
        box = (p, p, p + self.w, p + self.h)
        self.d.rounded_rectangle(box, 8, fill=PANEL)
        # скан-линии
        for y in range(p + 58, p + self.h, 6):
            self.d.line((p + 4, y, p + self.w - 4, y), fill=(255, 255, 255, 8))
        bar = tuple(int(c * 0.32) for c in th.neon)
        self.d.rounded_rectangle((p, p, p + self.w, p + 56), 8, fill=bar + (235,))
        self.d.rectangle((p, p + 40, p + self.w, p + 56), fill=bar + (235,))
        fl = flicker(t, 3, 10, 0.9)
        # иконка
        self.d.ellipse((p + 16, p + 12, p + 48, p + 44), outline=WHITE + (255,), width=3)
        self.d.text((p + 32, p + 28), self.icon, font=font("mono", 22), fill=WHITE + (255,), anchor="mm")
        self.d.text((p + 62, p + 28), self.title, font=font("mono", 27), fill=WHITE + (int(255 * fl),), anchor="lm")
        self.d.text((p + self.w - 30, p + 27), "×", font=font("bold", 34), fill=WHITE + (255,), anchor="mm")
        self.d.line((p + self.w - 80, p + 28, p + self.w - 62, p + 28), fill=WHITE + (255,), width=3)
        outline = th.elec if self.critical and int(t * 4) % 2 == 0 else WHITE
        self.d.rounded_rectangle(box, 8, outline=outline + (255,), width=3)
        brackets(self.d, box, th.neon + (255,))
        self.g.rounded_rectangle(box, 8, outline=(th.elec if self.critical else th.neon) + (170,), width=10)
        brackets(self.g, box, th.neon + (255,), wd=12)

    def line(self, y, text, col=WHITE, size=31, x=None, kind="mono", anchor="la", glow=False):
        x = self.pad + 30 if x is None else x
        self.d.text((x, y), text, font=font(kind, size), fill=col + (255,), anchor=anchor)
        if glow:
            self.g.text((x, y), text, font=font(kind, size), fill=self.theme.neon + (200,), anchor=anchor,
                        stroke_width=3, stroke_fill=self.theme.neon + (200,))

    def bar(self, y, frac, label, value, col=None):
        col = col or self.theme.neon
        p = self.pad
        self.line(y, label, GREY, 26)
        self.line(y, value, col, 28, x=p + self.w - 30, anchor="ra")
        x0, x1 = p + 30, p + self.w - 30
        self.d.rectangle((x0, y + 40, x1, y + 52), outline=(255, 255, 255, 120), width=2)
        xf = x0 + (x1 - x0) * clamp(frac)
        if xf > x0 + 3:
            self.d.rectangle((x0 + 2, y + 42, xf, y + 50), fill=col + (255,))
            self.g.rectangle((x0, y + 40, xf, y + 52), fill=col + (200,))

    def button(self, x1, y, text, hover=0.0):
        th = self.theme
        f = font("cap", 30)
        tw, _ = text_size(text, f)
        bw = tw + 44
        box = (x1 - bw, y, x1, y + 58)
        oc = tuple(int(lerp(a, 255, hover)) for a in th.neon)
        self.d.rounded_rectangle(box, 6, outline=oc + (255,), width=3,
                                 fill=tuple(int(c * 0.25 * hover) for c in th.neon) + (int(200 * hover),))
        self.d.text(((box[0] + box[2]) / 2, y + 29), text, font=f, fill=oc + (255,), anchor="mm")
        self.g.rounded_rectangle(box, 6, outline=th.neon + (int(140 + 115 * hover),), width=8)
        return box

    def place(self, L: Layers, cx, cy, t_in: float, t_out: float = 1e9, shake=(0, 0)):
        """t_in — секунды с появления, t_out — секунды до закрытия (<0 уже закрыто)."""
        if t_in < 0 or t_out < -0.2:
            return
        if t_out < 0:  # схлопывание в точку
            k = 1 + t_out / 0.2
            sx, sy, a = max(0.02, k), max(0.02, k * k), 1.0
        else:
            k = ease_out_back(t_in / 0.27) * 0.15 + 0.85 if t_in < 0.27 else 1.0
            sx = sy = k
            a = clamp(t_in / 0.1)
        w, h = self.img.size
        nw, nh = max(2, int(w * sx)), max(2, int(h * sy))
        im = self.img.resize((nw, nh), Image.BILINEAR)
        gl = self.gl.resize((nw, nh), Image.BILINEAR)
        if a < 1:
            al = np.asarray(im.getchannel("A"), np.float32) * a
            im.putalpha(Image.fromarray(al.astype(np.uint8)))
        x, y = int(cx - nw / 2 + shake[0]), int(cy - nh / 2 + shake[1])
        # glitch-in: первые 2 кадра — RGB-раздвоение
        if 0 <= t_in < 0.07:
            r, g, b, al = im.split()
            L.base.paste(Image.merge("RGB", (r, r, r)), (x + 8, y), al)
        L.base.paste(im, (x, y), im)
        add_region(L.glow, gl, x, y, a * 0.9)
        if t_out < 0 and t_out > -0.2:
            L.g.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=self.theme.neon + (255,))


# --------------------------------------------------------------------------- #
# HUD
# --------------------------------------------------------------------------- #
def hud_top(L: Layers, theme: Theme, t: float, label: str, alpha=1.0):
    if alpha <= 0:
        return
    a = int(255 * alpha)
    L.d.text((64, 336), label, font=font("mono", 28), fill=GREY + (a,), anchor="lm")
    L.d.rectangle((52, 314, 52 + text_size(label, font("mono", 28))[0] + 24, 358), outline=GREY + (int(a * 0.5),),
                  width=2)
    on = (int(t * 2) % 2) == 0
    if on:
        L.d.ellipse((W - 330, 324, W - 306, 348), fill=theme.neon + (a,))
        L.g.ellipse((W - 336, 318, W - 300, 354), fill=theme.neon + (int(200 * alpha),))
    L.d.text((W - 296, 336), "REC", font=font("mono", 28), fill=WHITE + (a,), anchor="lm")
    fr = int(t * 30) % 30
    s = int(t)
    tc = f"00:{s // 60:02d}:{s % 60:02d}:{fr:02d}"
    L.d.text((W - 64, 374), tc, font=font("mono", 26), fill=GREY + (a,), anchor="rm")


def hud_counter(L: Layers, theme: Theme, t: float, label: str, value: float, unit: str, alpha=1.0, shake=0.0,
                y=430, fmt="{:,.0f}", compact=False):
    """«Нервная» цифра справа: моноширинная, меняется счётчиком. compact — одна строка у края."""
    if alpha <= 0:
        return
    a = int(255 * alpha)
    x1 = W - 64
    txt = fmt.format(value).replace(",", " ")
    dx = (math.sin(t * 90) * 4 * shake) if shake else 0
    if compact:
        L.d.rounded_rectangle((x1 - 250, y - 14, x1 + 10, y + 62), 8, fill=(0, 0, 0, int(150 * alpha)),
                              outline=(255, 255, 255, int(90 * alpha)), width=2)
        brackets(L.d, (x1 - 250, y - 14, x1 + 10, y + 62), theme.neon + (a,), ln=16, wd=3)
        L.d.text((x1 - 236, y + 24), label.split()[0], font=font("mono", 22), fill=GREY + (a,), anchor="lm")
        L.d.text((x1 - 6 + dx, y + 24), txt, font=font("mono", 44), fill=WHITE + (a,), anchor="rm")
        L.g.text((x1 - 6 + dx, y + 24), txt, font=font("mono", 44), fill=theme.neon + (int(220 * alpha),),
                 anchor="rm", stroke_width=3, stroke_fill=theme.neon + (int(220 * alpha),))
        return
    L.d.rounded_rectangle((x1 - 330, y - 14, x1 + 10, y + 150), 8, fill=(0, 0, 0, int(150 * alpha)),
                          outline=(255, 255, 255, int(90 * alpha)), width=2)
    brackets(L.d, (x1 - 330, y - 14, x1 + 10, y + 150), theme.neon + (a,), ln=22, wd=4)
    L.d.text((x1 - 10, y + 4), label, font=font("mono", 24), fill=GREY + (a,), anchor="ra")
    L.d.text((x1 - 10 + dx, y + 40), txt, font=font("mono", 70), fill=WHITE + (a,), anchor="ra")
    L.g.text((x1 - 10 + dx, y + 40), txt, font=font("mono", 70), fill=theme.neon + (int(220 * alpha),), anchor="ra",
             stroke_width=4, stroke_fill=theme.neon + (int(220 * alpha),))
    L.d.text((x1 - 10, y + 118), unit, font=font("mono", 24), fill=theme.cap + (a,), anchor="ra")


def hud_vitals(L: Layers, theme: Theme, t: float, pulse: float, temp: float, sleep_h: float, alpha=1.0,
               alarm=0.0, y=430):
    if alpha <= 0:
        return
    a = int(255 * alpha)
    x0, x1 = 40, 330
    L.d.rounded_rectangle((x0, y - 14, x1, y + 258), 8, fill=(0, 0, 0, int(150 * alpha)),
                          outline=(255, 255, 255, int(90 * alpha)), width=2)
    brackets(L.d, (x0, y - 14, x1, y + 258), theme.neon + (a,), ln=22, wd=4)
    rows = [("ПУЛЬС", f"{pulse:3.0f}", "уд/м"), ("T°", f"{temp:4.1f}", "°C"), ("СОН", f"{sleep_h:3.1f}", "ч/сут")]
    for i, (k, v, u) in enumerate(rows):
        yy = y + 6 + i * 56
        col = theme.cap if (alarm > 0.5 and (i == 0 or (i == 2 and sleep_h < 2.5))) else WHITE
        L.d.text((x0 + 16, yy), k, font=font("mono", 22), fill=GREY + (a,))
        L.d.text((x0 + 200, yy - 4), v, font=font("mono", 34), fill=col + (a,), anchor="ra")
        L.d.text((x0 + 208, yy + 4), u, font=font("mono", 19), fill=GREY + (a,))
    # мини-ЭКГ
    yb = y + 214
    pts = []
    period = 60.0 / max(30, pulse)
    for i in range(0, 264, 4):
        tt = t - (264 - i) / 264 * 2.0
        ph = (tt % period) / period
        v = 0.0
        if 0.1 < ph < 0.14:
            v = -0.25
        elif 0.14 < ph < 0.18:
            v = 1.0
        elif 0.18 < ph < 0.22:
            v = -0.45
        elif 0.35 < ph < 0.45:
            v = 0.18 * math.sin((ph - 0.35) / 0.1 * math.pi)
        pts.append((x0 + 14 + i, yb - v * 30))
    L.d.line(pts, fill=WHITE + (a,), width=3)
    L.g.line(pts, fill=theme.neon + (int(230 * alpha),), width=8)


def hud_tabs(L: Layers, theme: Theme, tabs, active: int, alpha=1.0, y=1452):
    if alpha <= 0:
        return
    a = int(255 * alpha)
    f = font("mono", 26)
    widths = [text_size(s, f)[0] + 36 for s in tabs]
    x = (W - sum(widths)) / 2
    for i, (s, bw) in enumerate(zip(tabs, widths)):
        on = i == active
        col = WHITE if on else GREY
        L.d.text((x + bw / 2, y), s, font=f, fill=col + (a if on else int(a * 0.6),), anchor="mm")
        if on:
            L.d.line((x + 10, y + 26, x + bw - 10, y + 26), fill=theme.neon + (a,), width=4)
            L.g.line((x + 10, y + 26, x + bw - 10, y + 26), fill=theme.neon + (a,), width=12)
        x += bw
    L.d.line(((W - sum(widths)) / 2, y + 42, (W + sum(widths)) / 2, y + 42), fill=(255, 255, 255, int(40 * alpha)),
             width=1)


def quest(L: Layers, theme: Theme, t_in: float, text: str, done: float = 0.0, y=800, alpha=1.0):
    """Квест-трекер «ЦЕЛЬ» — открытая петля; done 0..1 закрывает её галочкой."""
    if t_in < 0 or alpha <= 0:
        return
    k = ease_out(t_in / 0.4)
    x0 = int(lerp(-420, 56, k))
    a = int(255 * alpha)
    L.d.rounded_rectangle((x0, y, x0 + 430, y + 118), 8, fill=(0, 0, 0, int(160 * alpha)),
                          outline=(255, 255, 255, int(100 * alpha)), width=2)
    L.d.text((x0 + 18, y + 14), "ЦЕЛЬ", font=font("mono", 24), fill=theme.cap + (a,))
    lines = text.split("\n")
    for i, s in enumerate(lines):
        L.d.text((x0 + 18, y + 46 + i * 32), s, font=font("mono", 25), fill=WHITE + (a,))
    bx = x0 + 380
    L.d.rectangle((bx, y + 14, bx + 30, y + 44), outline=WHITE + (a,), width=3)
    if done > 0:
        p = clamp(done)
        p1 = (bx + 5, y + 30)
        p2 = (bx + 13, y + 39)
        p3 = (bx + 36, y + 6)
        L.d.line([p1, (lerp(p1[0], p2[0], min(1, p * 2)), lerp(p1[1], p2[1], min(1, p * 2)))], fill=theme.cap + (a,),
                 width=6)
        if p > 0.5:
            q = (p - 0.5) * 2
            L.d.line([p2, (lerp(p2[0], p3[0], q), lerp(p2[1], p3[1], q))], fill=theme.cap + (a,), width=6)
        L.g.rectangle((bx - 6, y + 8, bx + 40, y + 50), outline=theme.neon + (int(255 * p),), width=10)


def toast(L: Layers, theme: Theme, t_in: float, dur: float, text: str, y=620, x1=W - 56):
    """Тост-уведомление справа (460×110)."""
    if t_in < 0 or t_in > dur + 0.3:
        return
    k = ease_out(t_in / 0.25) if t_in < dur else 1 - ease_out((t_in - dur) / 0.3)
    w = 470
    x0 = x1 - w + (1 - k) * 520
    L.d.rounded_rectangle((x0, y, x0 + w, y + 100), 8, fill=(0, 0, 0, 190), outline=WHITE + (255,), width=2)
    brackets(L.d, (x0, y, x0 + w, y + 100), theme.neon + (255,), ln=20, wd=4)
    L.d.rectangle((x0, y, x0 + 10, y + 100), fill=theme.neon + (255,))
    L.g.rounded_rectangle((x0, y, x0 + w, y + 100), 8, outline=theme.neon + (180,), width=8)
    L.d.text((x0 + 34, y + 50), text, font=font("mono", 30), fill=WHITE + (255,), anchor="lm")


def reticle(L: Layers, theme: Theme, t: float, cx, cy, r, label: str, value: str = "", side=1, alpha=1.0):
    """Прицел сканера: уголки + выноска с подписью."""
    if alpha <= 0:
        return
    a = int(255 * alpha)
    rr = r * (1 + 0.04 * math.sin(t * 6))
    box = (cx - rr, cy - rr, cx + rr, cy + rr)
    brackets(L.d, box, WHITE + (a,), ln=int(r * 0.35), wd=4)
    brackets(L.g, box, theme.neon + (a,), ln=int(r * 0.35), wd=10)
    L.d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=theme.neon + (a,))
    ex = cx + side * (rr + 60)
    ey = cy - rr - 40
    L.d.line([(cx + side * rr * 0.7, cy - rr * 0.7), (ex, ey), (ex + side * 200, ey)], fill=WHITE + (a,), width=3)
    L.g.line([(cx + side * rr * 0.7, cy - rr * 0.7), (ex, ey), (ex + side * 200, ey)], fill=theme.neon + (a,), width=8)
    anchor = "ls" if side > 0 else "rs"
    L.d.text((ex + side * 6, ey - 10), label, font=font("mono", 30), fill=WHITE + (a,), anchor=anchor)
    if value:
        L.d.text((ex + side * 6, ey + 36), value, font=font("mono", 26), fill=theme.cap + (a,), anchor=anchor)


def cursor(L: Layers, x, y, click: float = -1):
    pts = [(x, y), (x, y + 58), (x + 15, y + 44), (x + 26, y + 68), (x + 36, y + 63), (x + 25, y + 40), (x + 44, y + 40)]
    L.d.polygon(pts, fill=WHITE + (255,), outline=(0, 0, 0, 255))
    L.d.line(pts + [pts[0]], fill=(0, 0, 0, 255), width=3)
    if 0 <= click <= 0.4:
        r = 20 + 50 * (click / 0.4)
        a = int(255 * (1 - click / 0.4))
        L.d.ellipse((x - r, y - r, x + r, y + r), outline=WHITE + (a,), width=4)
        L.g.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, a), width=10)


# --------------------------------------------------------------------------- #
# Субтитры и титры
# --------------------------------------------------------------------------- #
def caption(L: Layers, theme: Theme, words, t_in: float, y=244, max_w=960, alpha=1.0, word_times=None, t=0.0):
    """words: [(текст, ключевое?)]; появление 0.9 -> 1.12 -> 1.0, ключевое слово в акценте и подпрыгивает."""
    if not words or alpha <= 0:
        return
    size = 78
    f = font("cap", size)
    sp = size * 0.28
    while True:
        ws = [text_size(w.upper(), f)[0] for w, _ in words]
        total = sum(ws) + sp * (len(words) - 1)
        if total <= max_w or size <= 50:
            break
        size -= 4
        f = font("cap", size)
        sp = size * 0.28
    tile_w, tile_h = int(total + 60), int(size * 1.6)
    img = Image.new("RGBA", (tile_w, tile_h), (0, 0, 0, 0))
    gl = Image.new("RGB", (tile_w, tile_h), (0, 0, 0))
    d = ImageDraw.Draw(img)
    g = ImageDraw.Draw(gl, "RGBA")
    x = 30
    for i, ((w, key), ww) in enumerate(zip(words, ws)):
        s = w.upper()
        yy = tile_h * 0.55
        if key:
            wt = (t - word_times[i]) if word_times else t_in
            bounce = -10 * math.sin(clamp(wt / 0.25) * math.pi) if wt >= 0 else 0
            col = WHITE if 0 <= wt < 0.07 else theme.cap
            g.text((x, yy + bounce), s, font=f, fill=theme.neon + (255,), anchor="lm", stroke_width=5,
                   stroke_fill=theme.neon + (255,))
            d.text((x, yy + bounce), s, font=f, fill=col + (255,), anchor="lm", stroke_width=3,
                   stroke_fill=(0, 0, 0, 255))
        else:
            d.text((x, yy), s, font=f, fill=WHITE + (255,), anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0, 255))
        x += ww + sp
    k = 1.0
    if t_in < 0.2:
        p = t_in / 0.2
        k = 0.9 + 0.22 * math.sin(p * math.pi * 0.5) if p < 0.6 else 1.12 - 0.12 * (p - 0.6) / 0.4
    nw, nh = int(tile_w * k), int(tile_h * k)
    im = img.resize((nw, nh), Image.BILINEAR)
    gim = gl.resize((nw, nh), Image.BILINEAR)
    a = clamp(t_in / 0.08) * alpha
    if a < 1:
        im.putalpha(Image.fromarray((np.asarray(im.getchannel("A"), np.float32) * a).astype(np.uint8)))
    px, py = int(W / 2 - nw / 2), int(y - nh / 2)
    # подложка-тень для читаемости
    sh = Image.new("RGBA", (nw + 40, nh + 10), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((0, 0, nw + 40, nh + 10), 20, fill=(0, 0, 0, int(90 * a)))
    L.base.paste(sh, (px - 20, py - 5), sh)
    L.base.paste(im, (px, py), im)
    add_region(L.glow, gim, px, py, 0.8 * a)


def title_card(L: Layers, theme: Theme, lines, t_in: float, cy=980, sub: str | None = None, sub_t: float = -1,
               alpha=1.0):
    """Большое название болезни: буквы проявляются, линия-сканер прорисовывается под текстом."""
    if t_in < 0 or alpha <= 0:
        return
    sizes = [96, 96, 104]
    y = cy - 170
    for i, s in enumerate(lines):
        ti = t_in - i * 0.22
        if ti < 0:
            y += sizes[i] * 1.12
            continue
        f = font("title", sizes[i])
        tw, _ = text_size(s, f)
        while tw > 980:
            sizes[i] -= 4
            f = font("title", sizes[i])
            tw, _ = text_size(s, f)
        n = len(s)
        shown = s[:max(1, int(n * clamp(ti / 0.35)))]
        a = int(255 * alpha * clamp(ti / 0.15))
        col = theme.cap if i == len(lines) - 1 else WHITE
        x = W / 2 - tw / 2
        if i == len(lines) - 1:
            L.g.text((x, y), shown, font=f, fill=theme.neon + (a,), anchor="lt", stroke_width=6,
                     stroke_fill=theme.neon + (a,))
        # хроматическая аберрация заголовка
        L.d.text((x - 3, y), shown, font=f, fill=(255, 40, 80, int(a * 0.45)), anchor="lt")
        L.d.text((x + 3, y), shown, font=f, fill=(60, 200, 255, int(a * 0.45)), anchor="lt")
        L.d.text((x, y), shown, font=f, fill=col + (a,), anchor="lt")
        y += sizes[i] * 1.12
    # линия под текстом
    lk = ease_out((t_in - 0.5) / 0.6)
    if lk > 0:
        half = 440 * lk
        L.d.line((W / 2 - half, y + 28, W / 2 + half, y + 28), fill=WHITE + (int(255 * alpha),), width=3)
        L.g.line((W / 2 - half, y + 28, W / 2 + half, y + 28), fill=theme.neon + (int(255 * alpha),), width=12)
    if sub and sub_t >= 0:
        f = font("cap", 120)
        k = ease_out_back(sub_t / 0.3) * 0.2 + 0.8 if sub_t < 0.3 else 1.0
        f = font("cap", int(120 * k))
        a = int(255 * alpha * clamp(sub_t / 0.1))
        L.g.text((W / 2, y + 140), sub, font=f, fill=theme.neon + (a,), anchor="mm", stroke_width=6,
                 stroke_fill=theme.neon + (a,))
        L.d.text((W / 2, y + 140), sub, font=f, fill=WHITE + (a,), anchor="mm", stroke_width=3,
                 stroke_fill=(0, 0, 0, a))


def scanner_line(L: Layers, theme: Theme, y: float, alpha=1.0):
    """Фирменная линия-сканер на смене сцены."""
    a = int(255 * alpha)
    L.d.line((0, y, W, y), fill=(255, 255, 255, a), width=3)
    L.g.rectangle((0, y - 10, W, y + 10), fill=theme.neon + (a,))
    L.g.rectangle((0, y - 60, W, y - 10), fill=theme.neon + (int(a * 0.25),))
