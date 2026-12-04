"""
Субтитры части 4: один цвет — светлое золото, как титр «ЛАМПАДА» (шрифт с засечками, тёплое свечение).
1–3 слова, ЗАГЛАВНЫМИ, мягко «выплывают» в такт голосу.
"""
from __future__ import annotations

import re
from pathlib import Path

from timeline04 import words

GOLD = "&H0099DBFF"        # #FFDB99 (BGR)
GLOW = "&H002A6CC8"        # тёплое янтарное свечение
EDGE = "&H00081018"        # тёмная тёплая обводка
SKIP: set = set()


def chunks():
    ws = [w for w in words() if w[2] not in ("—",)]
    out, cur = [], []
    for (a, b, w, who) in ws:
        if cur and (len(cur) >= 3 or who != cur[-1][3] or a - cur[-1][1] > 0.35
                    or sum(len(x[2]) for x in cur) + len(w) > 16):
            out.append(cur)
            cur = []
        cur.append((a, b, w, who))
        if re.search(r"[.!?…,]$", w):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def ts(t):
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def build_ass(path: Path):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Glow,Liberation Serif,82,&HFF000000,&HFF000000,{GLOW},&HFF000000,-1,0,0,0,100,100,4,0,1,9,0,2,60,60,400,204
Style: Gold,Liberation Serif,82,{GOLD},{GOLD},{EDGE},&HA0000000,-1,0,0,0,100,100,4,0,1,3.2,2,2,60,60,400,204

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    ch = chunks()
    for i, c in enumerate(ch):
        a = c[0][0] - 0.03
        b = c[-1][1] + 0.12
        if i + 1 < len(ch):
            nxt = ch[i + 1][0][0]
            if nxt - b < 0.45:
                b = max(b, nxt - 0.02)
            b = min(b, nxt - 0.02)
        text = " ".join(w.upper() for (_, _, w, _) in c)
        anim = "{\\fad(70,90)\\fscx92\\fscy92\\t(0,160,\\fscx100\\fscy100)}"
        lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},Glow,,0,0,0,,{anim}{{\\blur9\\3a&H70&}}{text}")
        lines.append(f"Dialogue: 1,{ts(a)},{ts(b)},Gold,,0,0,0,,{anim}{{\\blur0.6}}{text}")
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    p = build_ass(Path(__file__).resolve().parent.parent / "output" / "lastlight_ep04.ass")
    print(p.read_text(encoding="utf-8")[-900:])
