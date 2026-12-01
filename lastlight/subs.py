"""
Субтитры для вертикального ролика: 1–3 слова, ЗАГЛАВНЫМИ, «выпрыгивают» в такт голосу.
Цвет по говорящему: рассказчица — белый, отец — тёплый янтарь, Гаситель — холодный голубой.
Слова-«свет» — золотые, слова-«угроза» — красные.
"""
from __future__ import annotations

import re
from pathlib import Path

from timeline import words

WHITE = "&H00FFFFFF"
COL = {"N": "&H00FFFFFF", "F": "&H004DC9FF", "G": "&H00FFC58E"}   # BGR
GOLD = "&H0050C8FF"
RED = "&H003A4AF0"

LIGHT_WORDS = {"свет", "искра", "лампада", "сердце", "огнём", "золотой", "солнце", "жива"}
DANGER_WORDS = {"погас", "гасители", "стену", "стена", "тьму", "погасшим", "погасшие", "возвращаются", "копотью",
                "колокол", "колпак", "моргнуло", "меня", "никто", "дрожал", "стоять", "мёртвое", "умерло", "все"}
SKIP = {(20.0, "Лампада.")}   # слово показано титром на экране


def _clean(w):
    return re.sub(r"[^\wё-]", "", w.lower())


def chunks():
    ws = [w for w in words() if w[2] not in ("—",)]
    out = []
    cur = []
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
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass(path: Path):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Inter ExtraBold,78,&H00FFFFFF,&H00FFFFFF,&H00100810,&H96000000,-1,0,0,0,100,100,1,0,1,6,4,2,60,60,400,204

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
        who = c[0][3]
        parts = []
        for (wa, wb, w, _) in c:
            if any(abs(wa - s0) < 3 and w == sw for (s0, sw) in SKIP):
                continue
            k = _clean(w)
            col = COL[who]
            if k in LIGHT_WORDS:
                col = GOLD
            elif k in DANGER_WORDS:
                col = RED
            parts.append(f"{{\\c{col}}}{w.upper()}")
        if not parts:
            continue
        text = " ".join(parts)
        anim = "{\\fad(50,80)\\fscx86\\fscy86\\t(0,110,\\fscx104\\fscy104)\\t(110,190,\\fscx100\\fscy100)}"
        lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},Main,,0,0,0,,{anim}{text}")
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    p = build_ass(Path(__file__).resolve().parent.parent / "output" / "lastlight_ep01.ass")
    print(p.read_text(encoding="utf-8")[-1500:])
