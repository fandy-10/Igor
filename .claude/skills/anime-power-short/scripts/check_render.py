#!/usr/bin/env python3
"""Сверка готового ролика с эталоном стиля (цифры из style/style_profile.json).

  python3 .claude/skills/anime-power-short/scripts/check_render.py renders/<имя>.mp4

Каждый кадр при 30 fps: яркость, контраст, тени, клип, насыщенность, виньетка, темп склеек;
плюс громкость звука. Печатает таблицу «значение / цель / ok».
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
ANALYZE = ROOT / "style" / "tools" / "analyze.py"

TARGETS = {  # (мин, макс) — диапазон пяти референсов
    "длительность, с": (53, 60),
    "fps": (60, 60),
    "средняя яркость": (42, 80),
    "контраст (σ яркости)": (46, 59),
    "p1 (чёрные)": (6, 13),
    "p99 (света)": (215, 234),
    "доля <40 (тени)": (0.38, 0.72),
    "клип >245": (0, 0.012),
    "насыщенность": (0.36, 0.51),
    "центр − край (виньетка)": (45, 65),
    "склеек в минуту": (25, 38),
    "громкость, LUFS": (-16.5, -13.5),
}


def cuts(F):
    d = np.array([f.get("diff", 0) for f in F])
    hd = np.array([f.get("hist_d", 0) for f in F])
    out = []
    for i in range(1, len(F)):
        loc = np.median(d[max(1, i - 15): i + 15])
        if (d[i] > max(10, 3.0 * loc) and hd[i] > 0.25) or hd[i] > 0.6:
            if not out or i - out[-1] > 2:
                out.append(i)
    merged = []  # как в style/tools/stats.py: вспышка-кат даёт пару детекций N, N+3
    for c in out:
        if not merged or c - merged[-1] > 6:
            merged.append(c)
    return merged


def main():
    video = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(ANALYZE), str(video), tmp], check=True, capture_output=True)
        F = json.load(open(Path(tmp) / "frames.json"))
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=r_frame_rate",
                                       "-select_streams", "v:0", "-of", "json", str(video)],
                                      capture_output=True, text=True).stdout)
    dur = float(probe["format"]["duration"])
    num, den = probe["streams"][0]["r_frame_rate"].split("/")
    ebur = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-map", "0:a", "-af", "ebur128", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", ebur)
    a = lambda k: np.array([f[k] for f in F], float)  # noqa: E731
    vals = {
        "длительность, с": dur,
        "fps": int(num) / int(den),
        "средняя яркость": a("luma").mean(),
        "контраст (σ яркости)": a("luma_std").mean(),
        "p1 (чёрные)": a("p1").mean(),
        "p99 (света)": a("p99").mean(),
        "доля <40 (тени)": a("dark").mean(),
        "клип >245": a("clip").mean(),
        "насыщенность": a("sat_col").mean(),
        "центр − край (виньетка)": (a("center") - a("edge")).mean(),
        "склеек в минуту": len(cuts(F)) / (len(F) / 30) * 60,
        "громкость, LUFS": float(m[-1]) if m else float("nan"),
    }
    bad = 0
    print(f"{'метрика':28s} {'значение':>10s}   цель")
    for k, (lo, hi) in TARGETS.items():
        v = vals[k]
        ok = lo <= v <= hi
        bad += not ok
        print(f"{k:28s} {v:10.3f}   {lo}…{hi}  {'ok' if ok else 'ВНЕ НОРМЫ'}")
    print("итог:", "всё в норме" if not bad else f"вне нормы: {bad}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
