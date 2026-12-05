#!/usr/bin/env python3
"""Рендер ролика в стиле «неоновый рентген».

    python neon/render.py --episode insomnia            # озвучка ElevenLabs + полный рендер
    python neon/render.py --episode insomnia --silent   # без озвучки (тайминги по длине слов)
    python neon/render.py --episode insomnia --stills   # только PNG-кадры середин планов

Запускается в GitHub Actions (.github/workflows/render_neon.yml). Результат: output/<episode>.mp4,
output/<episode>.srt, output/stills/*.png. Промежуточные файлы — в temp/, удаляются в конце.
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import multiprocessing as mp
import os
import resource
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
from PIL import Image  # noqa: E402

import gfx  # noqa: E402
import scenes  # noqa: E402
import scenes2  # noqa: E402
import scenes3  # noqa: E402
import sfx  # noqa: E402
import tts  # noqa: E402
import ui  # noqa: E402

ALL_SCENES = {**scenes.SCENES, **scenes2.SCENES2, **scenes3.SCENES3}
from gfx import FPS, H, W, Theme, clamp, lerp  # noqa: E402

TEMP = ROOT / "temp"
OUT = ROOT / "output"


def log(msg):
    print(f"[neon] {msg}", flush=True)


# --------------------------------------------------------------------------- #
# Текст, тайминги, субтитры
# --------------------------------------------------------------------------- #
def norm(w: str) -> str:
    return re.sub(r"[^\w]", "", w.lower()).replace("ё", "е")


@dataclass
class Word:
    w: str
    s: float
    e: float
    key: bool = False


class Timeline:
    def __init__(self, words: list[Word]):
        self.words = words
        self.n = [norm(w.w) for w in words]
        self._cache: dict = {}

    def idx(self, phrase: str) -> int:
        if phrase in self._cache:
            return self._cache[phrase]
        q = [norm(x) for x in phrase.split() if norm(x)]
        hits = [i for i in range(len(self.n) - len(q) + 1) if self.n[i:i + len(q)] == q]
        if not hits:
            raise SystemExit(f"Якорь не найден в тексте: «{phrase}»")
        if len(hits) > 1:
            raise SystemExit(f"Якорь встречается {len(hits)} раз, уточните: «{phrase}»")
        self._cache[phrase] = hits[0]
        return hits[0]

    def at(self, phrase: str) -> float:
        return self.words[self.idx(phrase)].s

    def end(self, phrase: str) -> float:
        i = self.idx(phrase) + len([x for x in phrase.split() if norm(x)]) - 1
        return self.words[i].e

    def word_at(self, phrase: str, k: int) -> Word:
        return self.words[self.idx(phrase) + k]


def parse_script(raw: str):
    raw = " ".join(raw.split())
    toks = tts.tokenize(raw)
    keys = ["*" in t for t in toks]
    clean = raw.replace("*", "")
    clean_toks = tts.tokenize(clean)
    if len(clean_toks) != len(toks):
        raise SystemExit("Разметка *ключевых слов* сломала разбиение на слова.")
    return clean, keys


@dataclass
class Cue:
    s: float
    e: float
    words: list  # [(текст, ключевое)]
    times: list


def build_cues(words: list[Word], start_at: float, max_words=3, max_chars=20) -> list[Cue]:
    cues: list[Cue] = []
    cur: list[Word] = []

    def flush():
        if cur:
            cues.append(Cue(cur[0].s, cur[-1].e, [(x.w, x.key) for x in cur], [x.s for x in cur]))
            cur.clear()

    for w in words:
        if w.s < start_at - 0.01:
            continue
        if cur:
            gap = w.s - cur[-1].e
            ln = len(" ".join(x.w for x in cur + [w]))
            if gap > 0.35 or len(cur) >= max_words or ln > max_chars:
                flush()
        cur.append(w)
        if re.search(r"[.!?…,;:—–-]+[»\"')]*$", w.w):
            flush()
    flush()
    for a, b in zip(cues, cues[1:]):
        a.e = b.s if b.s - a.e < 0.6 else a.e + 0.3
    if cues:
        cues[-1].e += 0.6
    return cues


def srt(cues: list[Cue], path: Path):
    def ts(t):
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    lines = []
    for i, c in enumerate(cues, 1):
        lines += [str(i), f"{ts(c.s)} --> {ts(c.e)}", " ".join(w for w, _ in c.words), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


# --------------------------------------------------------------------------- #
# Планы и контекст кадра
# --------------------------------------------------------------------------- #
@dataclass
class Shot:
    scene: str
    start: float
    end: float
    p: dict = field(default_factory=dict)
    trans: str = "scan"


class Ctx:
    def __init__(self, T, frame, shot: Shot | None, tl: Timeline, theme: Theme, heat: float, total: float):
        self.T, self.frame, self.tl, self.theme, self.heat, self.total = T, frame, tl, theme, heat, total
        self.shot = shot
        if shot is not None:
            self.t = T - shot.start
            self.dur = max(0.1, shot.end - shot.start)
            self.u = clamp(self.t / self.dur)
            self.p = shot.p
        else:
            self.t, self.dur, self.u, self.p = T, total, T / total, {}

    def at(self, phrase):
        return self.tl.at(phrase)

    def since(self, phrase):
        return self.T - self.tl.at(phrase)


# --------------------------------------------------------------------------- #
# Состояние рендера (наследуется воркерами через fork)
# --------------------------------------------------------------------------- #
class State:
    ep = None
    theme: Theme = None
    tl: Timeline = None
    shots: list = []
    cues: list = []
    total = 0.0
    hits: list = []
    warp_grid = None


S = State()


def shot_at(T):
    for sh in S.shots:
        if sh.start <= T < sh.end:
            return sh
    return S.shots[-1]


def warp(img, T, k):
    if S.warp_grid is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        S.warp_grid = (xx, yy)
    xx, yy = S.warp_grid
    a = 14 * k
    mx = xx + a * np.sin(yy / 95 + T * 2.1)
    my = yy + a * 0.7 * np.cos(xx / 120 + T * 1.6)
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def render_frame(i: int) -> np.ndarray:
    T = i / FPS
    sh = shot_at(T)
    heat = S.ep.heat(T, S.tl, S.total) if hasattr(S.ep, "heat") else 0.4
    c = Ctx(T, i, sh, S.tl, S.theme, heat, S.total)
    L = gfx.Layers()
    camd = ALL_SCENES[sh.scene](L, c) or {}
    img = gfx.compose(L, camd.get("glow", 1.0))
    if camd.get("blur", 0) > 0.3:
        img = gfx.blur_img(img, camd["blur"])
    if camd.get("warp", 0) > 0.01:
        img = warp(img, T, camd["warp"])
    # тряска на ударах
    sk = 0.0
    for ht, amp in S.hits:
        dt = T - ht
        if 0 <= dt < 0.45:
            sk += amp * math.exp(-dt * 9)
    dx = camd.get("dx", 0) + sk * 14 * math.sin(T * 97)
    dy = camd.get("dy", 0) + sk * 10 * math.cos(T * 83)
    zoom = camd.get("zoom", 1.0) * (1 + 0.03 * sk)
    ccx, ccy, rot = camd.get("cx", W / 2), camd.get("cy", H / 2), camd.get("rot", 0.0)
    # кадр не должен открывать чёрные края: минимальный зум под сдвиг, тряску и наклон
    need = max((W / 2 + abs(dx)) / max(1.0, min(ccx, W - ccx)),
               (H / 2 + abs(dy)) / max(1.0, min(ccy, H - ccy))) * (1 + 1.8 * abs(math.radians(rot)))
    zoom = max(zoom, min(need, 1.6))
    img = gfx.camera(np.clip(img, 0, 255), zoom, ccx, ccy, dx, dy, rot)
    t_in = T - sh.start
    flash = camd.get("flash", 0.0)
    if sh.trans == "flash" and t_in < 2 / FPS + 1e-6:
        flash = max(flash, 0.75 if t_in < 1 / FPS else 0.35)
    if sh.trans == "black":
        img = img * clamp(t_in / 0.3)
    if sh.trans == "scan" and t_in < 0.4:
        y = int(lerp(240, H, t_in / 0.4))
        img[y:] *= 0.12
    out = gfx.post(img, i, S.theme, grain=4.5, ca=1.4 + 2.5 * sk, desat=camd.get("desat", 0.0),
                   flash=flash, glitch=camd.get("glitch", 0.0) + (0.6 if sh.trans == "glitch" and t_in < 0.1 else 0))
    # ---- интерфейс ----
    F = Image.fromarray(out)
    U = ui.ui_layers(F)
    g = Ctx(T, i, sh, S.tl, S.theme, heat, S.total)
    g.shake = (sk * 10 * math.sin(T * 97), sk * 8 * math.cos(T * 83))
    g.cam = dict(camd, dx=dx, dy=dy, zoom=zoom)
    g.shots = S.shots
    if sh.trans == "scan" and t_in < 0.4:
        ui.scanner_line(U, S.theme, lerp(240, H, t_in / 0.4))
    S.ep.overlay(U, g)
    for cue in S.cues:
        if cue.s <= T < cue.e:
            ui.caption(U, S.theme, cue.words, T - cue.s, word_times=cue.times, t=T)
            break
    arr = np.asarray(F, np.float32) + gfx.bloom(np.asarray(U.glow, np.float32), 0.9)
    return np.clip(arr, 0, 255).astype(np.uint8)


def worker(args):
    k, a, b, seg, stills = args
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-maxrate", "16M", "-bufsize", "32M",
           "-pix_fmt", "yuv420p",
           "-threads", "1", "-x264-params", "rc-lookahead=20", str(seg)] if seg else None
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE) if cmd else None
    t0 = time.time()
    for i in range(a, b):
        fr = render_frame(i)
        if proc:
            proc.stdin.write(fr.tobytes())
        if i in stills:
            Image.fromarray(fr).save(OUT / "stills" / f"{i / FPS:06.2f}s.png")
        if (i - a) % 150 == 0:
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
            log(f"воркер {k}: кадр {i - a}/{b - a} ({(time.time() - t0):.0f} с, память {rss:.0f} МБ)")
    if proc:
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg воркера {k} завершился с ошибкой")
    return k


# --------------------------------------------------------------------------- #
# Звук
# --------------------------------------------------------------------------- #
def decode_mp3(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sfx.SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", default="insomnia")
    ap.add_argument("--silent", action="store_true", help="без озвучки: тайминги по длине слов")
    ap.add_argument("--stills", action="store_true", help="только PNG-кадры (середины планов), без видео")
    ap.add_argument("--voice-id", default="")
    ap.add_argument("--speed", type=float, default=None)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--theme", default="")
    args = ap.parse_args()

    ep = importlib.import_module(f"episodes.{args.episode}")
    S.ep = ep
    S.theme = Theme.get(args.theme or ep.THEME)
    clean, keys = parse_script(ep.SCRIPT)
    TEMP.mkdir(exist_ok=True)
    (OUT / "stills").mkdir(parents=True, exist_ok=True)

    voice_mp3 = TEMP / "voice.mp3"
    voice, raw_words, name = None, None, args.episode
    if not args.silent:
        vid = args.voice_id or os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or ep.VOICE_ID
        manual = tts.manual_voice(args.episode, clean)
        if manual:
            voice_mp3, raw_words = manual
            voice = decode_mp3(voice_mp3)
        else:
            try:
                raw_words = tts.synthesize(clean, vid, voice_mp3, speed=args.speed or ep.SPEED,
                                           stability=getattr(ep, "STABILITY", 0.5))
                voice = decode_mp3(voice_mp3)
            except tts.TTSUnavailable as e:
                print(f"::warning title=Нет озвучки::{e} Собираю превью без голоса. Нужен ключ ElevenLabs с правом "
                      "Text to Speech в секрете ELEVENLABS_API_KEY.", flush=True)
                name = f"{args.episode}_NO_VOICE"
    if raw_words is None:
        raw_words = tts.estimate(clean)
        log("режим без озвучки: тайминги оценены по длине слов")
    lead = getattr(ep, "LEAD_IN", 0.35)
    words = [Word(w["w"], w["s"] + lead, w["e"] + lead, k) for w, k in zip(raw_words, keys)]
    S.tl = Timeline(words)
    voice_end = words[-1].e
    S.total = voice_end + getattr(ep, "TAIL", 1.6)

    # планы
    shots = []
    for spec in ep.SHOTS:
        st = 0.0 if spec["at"] in (0, None) else S.tl.at(spec["at"]) + spec.get("off", -0.06)
        shots.append(Shot(spec["scene"], max(0.0, st), 0, dict(spec.get("p", {})), spec.get("trans", "scan")))
    for a, b in zip(shots, shots[1:]):
        a.end = b.start
    shots[-1].end = S.total
    for sh in shots:
        if sh.scene not in ALL_SCENES:
            raise SystemExit(f"Нет сцены «{sh.scene}». Есть: {', '.join(sorted(ALL_SCENES))}")
    S.shots = shots
    S.hits = ep.hits(S.tl, shots) if hasattr(ep, "hits") else [(sh.start, 0.6) for sh in shots[1:]]
    S.cues = build_cues(words, S.tl.at(ep.CAPTIONS_FROM) if getattr(ep, "CAPTIONS_FROM", None) else 0.0)
    for a_, b_ in getattr(ep, "CAPTIONS_HIDE", ()):   # участки без верхних субтитров (титульная карточка)
        t0, t1 = S.tl.at(a_), S.tl.at(b_)
        S.cues = [q for q in S.cues if not (t0 - 0.05 <= q.s < t1)]
    srt(S.cues, OUT / f"{name}.srt")
    nfr = int(S.total * FPS)
    log(f"длительность {S.total:.2f} с, кадров {nfr}, планов {len(shots)}, субтитров {len(S.cues)}")
    for sh in shots:
        log(f"  {sh.start:6.2f}–{sh.end:6.2f}  {sh.scene}")
    (OUT / f"{name}_timing.json").write_text(json.dumps(
        {"total": S.total, "shots": [[s.scene, round(s.start, 2), round(s.end, 2)] for s in shots],
         "words": [[w.w, round(w.s, 2), round(w.e, 2)] for w in words]}, ensure_ascii=False, indent=1), encoding="utf-8")

    stills = sorted({int(((sh.start + sh.end) / 2) * FPS) for sh in shots} | {0, nfr - 1})
    # одно ядро оставляем раннеру GitHub: при полной загрузке он теряет связь с сервером
    nw = args.workers or max(1, (os.cpu_count() or 2) - 1)
    t0 = time.time()
    if args.stills:
        for i in stills:
            Image.fromarray(render_frame(i)).save(OUT / "stills" / f"{i / FPS:06.2f}s.png")
        log(f"кадры готовы: {len(stills)} за {time.time() - t0:.0f} с")
        return

    # звук
    mx = sfx.Mixer(S.total)
    ep.sound(mx, S.tl, shots, S.total)
    if voice is not None:
        mx.mix_voice(voice, lead)
    for path, t0, gain in getattr(ep, "SAMPLES", ()):   # готовые звуки (крик и т. п.) из репозитория
        smp = decode_mp3(ROOT / path)
        mx.add(smp / (float(np.max(np.abs(smp))) or 1.0) * 1.2, t0, gain)
    wav = TEMP / "mix.wav"
    mx.write(wav, S.total)

    # видео: N непрерывных сегментов параллельно
    bounds = np.linspace(0, nfr, nw + 1).astype(int)
    jobs = [(k, int(bounds[k]), int(bounds[k + 1]), TEMP / f"seg{k:02d}.mp4", set(stills)) for k in range(nw)]
    log(f"рендер {nfr} кадров в {nw} процессах")
    ctx = mp.get_context("fork")
    with ctx.Pool(nw) as pool:
        for k in pool.imap_unordered(worker, jobs):
            log(f"сегмент {k} готов")
    lst = TEMP / "segs.txt"
    lst.write_text("".join(f"file '{j[3].as_posix()}'\n" for j in jobs))
    out = OUT / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True)
    log(f"готово: {out} ({out.stat().st_size / 1e6:.1f} МБ) за {time.time() - t0:.0f} с")
    shutil.rmtree(TEMP, ignore_errors=True)


if __name__ == "__main__":
    main()
