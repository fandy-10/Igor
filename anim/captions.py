"""Субтитры для шортсов: 1–3 слова, крупно, активное слово подсвечено и «подпрыгивает».
Цвет подсветки зависит от того, кто говорит."""
from __future__ import annotations

import re
from dataclasses import dataclass

from core import H, W, back_out, clamp, draw_text, font, smooth

ROLE_STYLE = {
    "sych": dict(hi="#ffc14d", base="#ffffff"),
    "captain": dict(hi="#ff5a4a", base="#efe6d6"),
    "shadow": dict(hi="#9fc8ff", base="#dfe8ff"),
    "spark": dict(hi="#ffe08a", base="#fff6dd"),
}


@dataclass
class Cue:
    s: float
    e: float
    words: list      # [(текст, начало)]
    role: str


def build(tl, style=None, skip=()):
    cues = []
    for lid, ln in sorted(tl.lines.items(), key=lambda kv: kv[1].start):
        if lid in skip:
            continue
        cur = []

        def flush():
            if cur:
                cues.append(Cue(cur[0][1], cur[-1][2], [(w, s) for w, s, _ in cur], ln.role))
                cur.clear()

        for w, s, e in ln.words:
            if not re.search(r"\w", w):          # отдельное тире — пропускаем
                continue
            if cur:
                ln_chars = len(" ".join(x[0] for x in cur + [(w, s, e)]))
                if len(cur) >= 3 or ln_chars > 17 or s - cur[-1][2] > 0.45:
                    flush()
            cur.append((w, s, e))
            if re.search(r"[.!?…,;:]+$", w):
                flush()
        flush()
    cues.sort(key=lambda c: c.s)
    for a, b in zip(cues, cues[1:]):
        a.e = min(b.s, max(a.e + 0.25, a.e)) if b.s - a.e < 0.7 else a.e + 0.3
    if cues:
        cues[-1].e += 0.5
    return cues


def write_srt(cues, path):
    def ts(t):
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    out = []
    for i, c in enumerate(cues, 1):
        out += [str(i), f"{ts(c.s)} --> {ts(c.e)}", " ".join(w for w, _ in c.words), ""]
    path.write_text("\n".join(out), encoding="utf-8")


Y = 1420
SIZE = 82


def draw(cv, cues, T):
    for c in cues:
        if c.s - 0.02 <= T < c.e:
            _draw_cue(cv, c, T)
            return True
    return False


def _draw_cue(cv, c: Cue, T):
    st = ROLE_STYLE.get(c.role, ROLE_STYLE["sych"])
    f = font("Montserrat_900Black.ttf", SIZE)
    words = [w.upper() for w, _ in c.words]
    space = SIZE * 0.3
    widths = [f.measureText(w) for w in words]
    active = 0
    for k, (_, s) in enumerate(c.words):
        if T >= s - 0.02:
            active = k
    POP = 0.1
    slots = [w * (1 + POP) if k == active else w for k, w in enumerate(widths)]
    total = sum(slots) + space * (len(words) - 1)
    scale = min(1.0, (W - 120) / max(1.0, total))
    age = T - c.s
    a_in = smooth(age / 0.12)
    a_out = 1 - smooth((T - (c.e - 0.12)) / 0.12)
    alpha = clamp(min(a_in, a_out))
    cv.save()
    cv.translate(W / 2, Y + (1 - a_in) * 18)
    cv.scale(scale, scale)
    xx = -total / 2
    for k, w in enumerate(words):
        is_act = k == active
        pop = back_out(clamp((T - c.words[k][1]) / 0.16)) if is_act else 1.0
        sc = 1.0 + (POP * clamp(pop, 0, 1.15) if is_act else 0.0)
        cx = xx + slots[k] / 2
        cv.save()
        cv.translate(cx, 0)
        cv.scale(sc, sc)
        col = st["hi"] if is_act else st["base"]
        draw_text(cv, w, 0, 0, f, c=col, a=alpha, stroke=SIZE * 0.16, stroke_c="#07060a", shadow=10)
        cv.restore()
        xx += slots[k] + space
    cv.restore()


_ = H
