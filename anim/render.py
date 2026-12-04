#!/usr/bin/env python3
"""Рендер серии мультсериала «После Солнца».

    python anim/render.py --episode ep01            # полный ролик output/ep01.mp4 (+ .srt)
    python anim/render.py --episode ep01 --stills   # только контрольные кадры (PNG + JPEG в лог)

Запускается ТОЛЬКО в GitHub Actions (.github/workflows/render_anim.yml). Озвучка берётся из
.voice_cache/<episode>/<id>.mp3 (её скачивает anim/fetch_voice.py), тайминги слов — из манифеста
anim/episodes/<episode>_voice.json. Промежуточные файлы — в temp/, удаляются в конце.
"""
from __future__ import annotations

import argparse
import base64
import importlib
import json
import math
import multiprocessing as mp
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import skia  # noqa: E402

import captions  # noqa: E402
import core  # noqa: E402
import sfx  # noqa: E402
from core import FPS, H, W  # noqa: E402

TEMP = ROOT / "temp"
OUT = ROOT / "output"
VOICE = ROOT / ".voice_cache"


def log(msg):
    print(f"[anim] {msg}", flush=True)


# --------------------------------------------------------------------------- #
# Тайминг
# --------------------------------------------------------------------------- #
@dataclass
class Line:
    id: str
    role: str
    start: float            # глобальное время начала, с
    dur: float
    words: list             # [(слово, начало, конец)] — глобальные времена
    audio: np.ndarray | None = None


@dataclass
class Shot:
    name: str
    scene: object
    start: float
    end: float
    lines: dict = field(default_factory=dict)   # id -> Line
    p: dict = field(default_factory=dict)
    trans: str = "cut"


class Ctx:
    """Всё, что нужно сцене для кадра: время, реплики, громкость голосов (для мимики)."""

    def __init__(self, T, frame, shot: Shot, tl):
        self.T, self.frame, self.shot, self.tl = T, frame, shot, tl
        self.t = T - shot.start
        self.dur = shot.end - shot.start
        self.u = core.clamp(self.t / self.dur)
        self.p = shot.p

    def line(self, lid):
        ln = self.tl.lines[lid]
        return ln.start - self.shot.start, ln.start - self.shot.start + ln.dur

    def word(self, lid, k):
        """Локальное время начала k-го слова реплики (k<0 — с конца)."""
        ln = self.tl.lines[lid]
        return ln.words[k][1] - self.shot.start

    def word_end(self, lid, k):
        ln = self.tl.lines[lid]
        return ln.words[k][2] - self.shot.start

    def at(self, lid, word: str):
        """Локальное время начала слова (по тексту, без учёта регистра и знаков)."""
        ln = self.tl.lines[lid]
        key = norm(word)
        for w, s, _ in ln.words:
            if norm(w) == key:
                return s - self.shot.start
        raise KeyError(f"нет слова «{word}» в реплике {lid}")

    def talk(self, role):
        return self.tl.talk(role, self.T)


def norm(w):
    return re.sub(r"[^\w]", "", w.lower()).replace("ё", "е")


class Timeline:
    def __init__(self):
        self.lines: dict[str, Line] = {}
        self.shots: list[Shot] = []
        self.total = 0.0
        self.env: dict[str, np.ndarray] = {}
        self.env_rate = 100

    def talk(self, role, T):
        e = self.env.get(role)
        if e is None:
            return 0.0
        i = int(T * self.env_rate)
        if i < 0 or i >= len(e):
            return 0.0
        return float(e[i])

    def shot_at(self, T):
        for sh in self.shots:
            if sh.start <= T < sh.end:
                return sh
        return self.shots[-1]


def build(ep, manifest) -> Timeline:
    tl = Timeline()
    mlines = {m["id"]: m for m in manifest["lines"]}
    T = 0.0
    for spec in ep.SHOTS:
        start = T
        cur = start + spec.get("pre", 0.0)
        lines = {}
        for k, lid in enumerate(spec.get("lines", [])):
            m = mlines[lid]
            if k > 0:
                cur += spec.get("gap", 0.35)
            dur = max(m["duration"], m["words"][-1][2] if m["words"] else 0) + 0.05
            words = [(w, cur + s, cur + e) for w, s, e in m["words"]]
            ln = Line(lid, m["role"], cur, dur, words)
            tl.lines[lid] = ln
            lines[lid] = ln
            cur += dur
        end = cur + spec.get("post", 0.0)
        if "dur" in spec:
            end = max(end, start + spec["dur"])
        sh = Shot(spec["name"], spec["scene"], start, end, lines, dict(spec.get("p", {})), spec.get("trans", "cut"))
        tl.shots.append(sh)
        T = end
    tl.total = T
    return tl


# --------------------------------------------------------------------------- #
# Звук голосов
# --------------------------------------------------------------------------- #
def decode(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sfx.SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def load_voices(tl: Timeline, episode: str):
    missing = []
    for lid, ln in tl.lines.items():
        p = VOICE / episode / f"{lid}.mp3"
        if p.exists():
            a = decode(p)
            rms = float(np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2))) if np.any(np.abs(a) > 0.01) else 0.1
            ln.audio = a * (0.16 / max(rms, 1e-3))
        else:
            missing.append(lid)
    if missing:
        print(f"::warning title=Озвучка::нет файлов для реплик {', '.join(missing)} — они будут только субтитрами",
              flush=True)
    # огибающая громкости по ролям (для губ и пульсации)
    n = int(tl.total * tl.env_rate) + 2
    for ln in tl.lines.values():
        if ln.audio is None:
            # без звука — «говорим» по таймингам слов
            e = tl.env.setdefault(ln.role, np.zeros(n, np.float32))
            for w, s, en in ln.words:
                i0, i1 = int(s * tl.env_rate), int(en * tl.env_rate)
                for i in range(i0, min(n, i1)):
                    e[i] = max(e[i], 0.6 + 0.3 * math.sin(i * 1.7))
            continue
        hop = sfx.SR // tl.env_rate
        a = ln.audio
        frames = len(a) // hop
        rms = np.sqrt(np.mean(a[: frames * hop].reshape(frames, hop) ** 2, axis=1))
        rms = rms / (np.percentile(rms, 95) + 1e-6)
        rms = np.clip((rms - 0.08) / 0.8, 0, 1.2)
        k = np.array([0.25, 0.5, 0.25], np.float32)
        rms = np.convolve(rms, k, mode="same")
        e = tl.env.setdefault(ln.role, np.zeros(n, np.float32))
        i0 = int(ln.start * tl.env_rate)
        i1 = min(n, i0 + len(rms))
        e[i0:i1] = np.maximum(e[i0:i1], rms[: i1 - i0])


# --------------------------------------------------------------------------- #
# Кадр
# --------------------------------------------------------------------------- #
class State:
    tl: Timeline = None
    ep = None
    cues = []
    surf = None
    arr = None
    over = None
    over_arr = None


S = State()


def render_frame(i: int) -> np.ndarray:
    if S.surf is None:
        S.arr, S.surf = core.new_surface()
        S.over_arr, S.over = core.new_surface()
    T = i / FPS
    sh = S.tl.shot_at(T)
    c = Ctx(T, i, sh, S.tl)
    cv = S.surf.getCanvas()
    cv.resetMatrix()
    cv.clear(skia.Color4f(0, 0, 0, 1))
    cv.save()
    grade = sh.scene(cv, c) or {}
    cv.restore()
    # переходы
    t_in = T - sh.start
    t_out = sh.end - T
    if sh.trans == "black" and t_in < 0.35:
        grade["fade"] = max(grade.get("fade", 0.0), 1 - t_in / 0.35)
    if sh.trans == "flash" and t_in < 0.2:
        grade["flash"] = max(grade.get("flash", 0.0), 1 - t_in / 0.2)
    if sh.p.get("out") == "black" and t_out < 0.3:
        grade["fade"] = max(grade.get("fade", 0.0), 1 - t_out / 0.3)
    rgb = core.post(S.arr, i, grade)
    # субтитры поверх (без зерна и свечения)
    if not grade.get("no_caps"):
        ov = S.over.getCanvas()
        ov.clear(skia.Color4f(0, 0, 0, 0))
        drawn = captions.draw(ov, S.cues, T)
        if drawn:
            a = S.over_arr[..., 3:4].astype(np.float32) * (1 / 255.0)
            rgb = (rgb.astype(np.float32) * (1 - a) + S.over_arr[..., :3].astype(np.float32)).clip(0, 255).astype(np.uint8)
    return rgb


def worker(args):
    k, a, b, seg = args
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-threads", "1",
           str(seg)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(a, b):
        proc.stdin.write(render_frame(i).tobytes())
        if (i - a) % 120 == 0:
            log(f"воркер {k}: {i - a}/{b - a} кадров, {time.time() - t0:.0f} с")
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg воркера {k}")
    return k


def emit_still(name: str, rgb: np.ndarray):
    """PNG в output/stills и уменьшенный JPEG в лог (base64) — для проверки картинки без скачивания."""
    (OUT / "stills").mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT / "stills" / f"{name}.png"), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    small = cv2.resize(rgb, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(small, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 80])
    b64 = base64.b64encode(buf.tobytes()).decode()
    print(f"@@STILL {name} {len(b64)}", flush=True)
    for k in range(0, len(b64), 8000):
        print(f"@@B {b64[k:k + 8000]}", flush=True)
    print("@@END", flush=True)


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", default="ep01")
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--only", default="", help="через запятую: имена планов для кадров")
    ap.add_argument("--workers", type=int, default=0)
    args = ap.parse_args()

    ep = importlib.import_module(f"episodes.{args.episode}")
    manifest = json.loads((HERE / "episodes" / f"{args.episode}_voice.json").read_text(encoding="utf-8"))
    TEMP.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    tl = build(ep, manifest)
    S.tl, S.ep = tl, ep
    load_voices(tl, args.episode)
    S.cues = captions.build(tl, getattr(ep, "CAPTION_STYLE", {}), getattr(ep, "NO_CAPTIONS", ()))
    captions.write_srt(S.cues, OUT / f"{args.episode}.srt")
    nfr = int(math.ceil(tl.total * FPS))
    log(f"длительность {tl.total:.2f} с, кадров {nfr}, планов {len(tl.shots)}")
    for sh in tl.shots:
        log(f"  {sh.start:6.2f}–{sh.end:6.2f}  {sh.name}  {' '.join(sh.lines)}")

    if args.stills:
        only = set(filter(None, args.only.split(",")))
        t0 = time.time()
        for sh in tl.shots:
            if only and sh.name not in only:
                continue
            marks = getattr(ep, "STILLS", {}).get(sh.name, [0.5])
            for m in marks:
                T = sh.start + (m * (sh.end - sh.start) if m <= 1.0 else m)
                T = min(T, sh.end - 1 / FPS)
                fi = int(T * FPS)
                try:
                    emit_still(f"{fi / FPS:06.2f}_{sh.name}", render_frame(fi))
                except Exception as e:  # noqa: BLE001
                    import traceback
                    traceback.print_exc()
                    print(f"::error title=Кадр {sh.name}::{type(e).__name__}: {e}", flush=True)
        log(f"кадры готовы за {time.time() - t0:.0f} с")
        t0 = time.time()
        mix = sfx.score(ep, tl, verbose=True)
        peak = float(np.max(np.abs(mix)))
        log(f"проверка звука: {time.time() - t0:.0f} с, пик {peak:.2f}")
        return

    # звук
    t0 = time.time()
    mix = sfx.score(ep, tl, verbose=True)
    wav = TEMP / "mix.wav"
    sfx.write_wav(wav, mix)
    log(f"звук готов за {time.time() - t0:.0f} с")
    # видео параллельно
    nw = args.workers or max(1, (os.cpu_count() or 2))
    bounds = np.linspace(0, nfr, nw + 1).astype(int)
    jobs = [(k, int(bounds[k]), int(bounds[k + 1]), TEMP / f"seg{k:02d}.mp4") for k in range(nw)]
    log(f"рендер {nfr} кадров в {nw} процессах")
    t0 = time.time()
    with mp.get_context("fork").Pool(nw) as pool:
        for k in pool.imap_unordered(worker, jobs):
            log(f"сегмент {k} готов ({time.time() - t0:.0f} с)")
    lst = TEMP / "segs.txt"
    lst.write_text("".join(f"file '{j[3].as_posix()}'\n" for j in jobs))
    out = OUT / f"{args.episode}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True)
    log(f"готово: {out} ({out.stat().st_size / 1e6:.1f} МБ) за {time.time() - t0:.0f} с")
    shutil.rmtree(TEMP, ignore_errors=True)


if __name__ == "__main__":
    main()
