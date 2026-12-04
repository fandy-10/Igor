#!/usr/bin/env python3
"""
Рендер мультика «Что если пердеть жене в лицо каждую ночь» (9:16, 30 fps).

  python cartoon/render.py                          # озвучка ElevenLabs -> output/cartoon.mp4
  python cartoon/render.py --silent                 # без озвучки (тайминги по длине текста)
  python cartoon/render.py --silent --stills 5,31   # только PNG-кадры для проверки рисовки

Запускается в GitHub Actions (.github/workflows/render_cartoon.yml).
"""
from __future__ import annotations

import argparse
import math
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

import cairo
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import art  # noqa: E402
import sfx  # noqa: E402
import story  # noqa: E402
import tts  # noqa: E402

ROOT = HERE.parent
TEMP = ROOT / "temp" / "cartoon"
SR = sfx.SR
LEAD = 0.08            # тишина перед репликой внутри бита

NUM_DEFAULT = dict(cx=360.0, cy=600.0, zoom=1.12, h_aim=0.0, belly=0.0, meter=0.0, lamp=0.0,
                   wall=0.0, pin=0.0, beans=0.0)
# время плавного перехода (с): камера и шкала — неторопливо
NUM_TRANS = dict(cx=1.4, cy=1.4, zoom=1.4, h_aim=0.7, belly=1.0, meter=2.6, lamp=0.8,
                 wall=0.0, pin=0.0, beans=0.0)
DISC_DEFAULT = dict(w="sleep", h="sleep", clock="23:47")

FART_GAIN = {"classic": 0.9, "big": 1.0, "slow": 0.55, "squeak": 0.75, "long": 0.95, "epic": 1.0}


def log(m: str) -> None:
    print(f"[cartoon] {m}", flush=True)


def ease(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def est_duration(text: str) -> float:
    return max(1.0, len(tts.strip_tags(text)) * 0.068 + 0.35)


# --------------------------------------------------------------------------- #
# Таймлайн
# --------------------------------------------------------------------------- #
class Frame:
    __slots__ = ("t", "v", "d", "since", "talk", "ev", "shake", "black", "blow", "jiggle", "clock", "sub")

    def events_of(self, name):
        return self.ev.get(name, ())


class Timeline:
    def __init__(self, beats, audio: dict, silent: bool):
        self.kf = {k: [] for k in NUM_DEFAULT}
        self.dk = {k: [] for k in DISC_DEFAULT}
        self.events, self.lines, self.cuts, self.beat_times = [], [], [], []
        t = 0.0
        for i, b in enumerate(beats):
            if b.role:
                a = audio.get(i)
                d = len(a) / SR if a is not None else est_duration(b.text)
                st = t + LEAD
                self.lines.append(dict(start=st, end=st + d, role=b.role, text=tts.strip_tags(b.text), audio=a))
                dur = LEAD + d + b.pause
            else:
                dur = b.dur
            self.beat_times.append((t, dur, b))
            if b.cut and t > 0:
                self.cuts.append(t)
            ts = t + b.at
            for k, v in b.set.items():
                if k in NUM_DEFAULT:
                    tr = 0.0 if (b.cut and k != "meter") else NUM_TRANS[k]
                    self.kf[k].append((ts, float(v), tr))
                elif k in DISC_DEFAULT:
                    self.dk[k].append((ts, v))
                else:
                    raise KeyError(f"Неизвестный параметр сцены: {k}")
            for fx in b.fx:
                ev = dict(fx)
                ev["t"] = t + fx.get("at", 0.0)
                self.events.append(ev)
                if ev["name"] == "pin_fly":
                    self.kf["pin"].append((ev["t"], 0.0, 0.0))
                if ev["name"] == "clock_run":
                    self.dk["clock"].append((ev["t"] + ev["dur"], ev["to"]))
            t += dur
        self.total = t + 0.2
        for k in self.kf:
            self.kf[k].sort(key=lambda x: x[0])
        for k in self.dk:
            self.dk[k].sort(key=lambda x: x[0])
        self.by_name = {}
        for ev in self.events:
            self.by_name.setdefault(ev["name"], []).append(ev)
        self._talk_env(silent)

    # --- значения состояния ---
    def num(self, key, t):
        v = NUM_DEFAULT[key]
        prev = None
        for kt, val, d in self.kf[key]:
            if kt > t:
                break
            if prev:
                v = self._tv(prev, kt)
            prev = (kt, v, val, d)
        return self._tv(prev, t) if prev else v

    @staticmethod
    def _tv(p, t):
        kt, a, b, d = p
        if d <= 0:
            return b
        return a + (b - a) * ease((t - kt) / d)

    def disc(self, key, t):
        v, since, last = DISC_DEFAULT[key], 0.0, None
        for kt, val in self.dk[key]:
            if kt > t:
                break
            if val != last:
                since = kt
            v = last = val
        return v, since

    # --- озвучка -> движение рта ---
    def _talk_env(self, silent):
        n = int(self.total * 100) + 10
        self.env = {"W": np.zeros(n), "H": np.zeros(n), "N": np.zeros(n)}
        for ln in self.lines:
            e = self.env[ln["role"]]
            k0 = int(ln["start"] * 100)
            if ln["audio"] is not None and not silent:
                a = ln["audio"]
                hop = SR // 100
                m = len(a) // hop
                rms = np.sqrt(np.mean(a[: m * hop].reshape(m, hop) ** 2, axis=1))
                ref = max(1e-4, float(np.percentile(rms, 90)))
                vals = np.clip(rms / ref, 0, 1.2)
            else:
                m = int((ln["end"] - ln["start"]) * 100)
                tt = np.arange(m) / 100
                vals = np.clip(0.55 + 0.45 * np.sin(tt * 23) * np.sin(tt * 7.3 + 1), 0, 1)
            m = min(len(vals), n - k0)
            e[k0:k0 + m] = np.maximum(e[k0:k0 + m], vals[:m])
        k = np.ones(4) / 4
        for r in self.env:
            self.env[r] = np.convolve(self.env[r], k, "same")

    def frame(self, t: float) -> Frame:
        f = Frame()
        f.t = t
        f.v = {k: self.num(k, t) for k in NUM_DEFAULT}
        f.d, f.since = {}, {}
        for k in DISC_DEFAULT:
            f.d[k], f.since[k] = self.disc(k, t)
        i = min(int(t * 100), len(self.env["W"]) - 1)
        f.talk = {r: float(self.env[r][i]) for r in self.env}
        f.ev = self.by_name
        # тряска камеры
        sx = sy = 0.0
        for ev in self.by_name.get("shake", ()):
            p = t - ev["t"]
            if 0 <= p <= ev["dur"]:
                a = ev["amount"] * (1 - p / ev["dur"])
                sx += a * math.sin(t * 53.0 + ev["t"])
                sy += a * math.cos(t * 47.0 + ev["t"] * 2)
        f.shake = (sx, sy)
        # затемнения между ночами
        black = 0.0
        for tc in self.cuts:
            if tc - 0.45 <= t < tc:
                black = max(black, ease((t - (tc - 0.45)) / 0.45))
            elif tc <= t < tc + 1.3:
                black = max(black, 1 - ease((t - tc - 0.3) / 0.9))
        if t > self.total - 0.5:
            black = max(black, ease((t - (self.total - 0.5)) / 0.5))
        f.black = black
        # пук: тряска ягодиц и «ветер» в волосах
        jig = blow = 0.0
        for ev in self.by_name.get("fart", ()):
            p = t - ev["t"]
            d = sfx.FART_PRESETS[ev["kind"]]["dur"]
            if ev.get("origin") != "hip" and -0.05 <= p <= d + 0.3:
                jig = max(jig, 1 - ease((p - d) / 0.3))
            if ev["kind"] in ("big", "epic", "long") and 0.05 <= p <= 1.8:
                blow = max(blow, math.sin(math.pi * (p - 0.05) / 1.75))
        f.jiggle, f.blow = jig, blow
        # часы
        f.clock = f.d["clock"]
        for ev in self.by_name.get("clock_run", ()):
            p = (t - ev["t"]) / ev["dur"]
            if 0 <= p < 1:
                a, b = (int(x[:2]) * 60 + int(x[3:]) for x in (ev["frm"], ev["to"]))
                m = int(a + (b - a) * p)
                f.clock = f"{m // 60:02d}:{m % 60:02d}"
        # субтитры
        f.sub = None
        for j, ln in enumerate(self.lines):
            nxt = self.lines[j + 1]["start"] if j + 1 < len(self.lines) else 1e9
            if ln["start"] - 0.05 <= t <= min(ln["end"] + 0.35, nxt - 0.02):
                words = ln["text"].split()
                if not words:
                    continue
                p = (t - ln["start"]) / max(0.1, ln["end"] - ln["start"])
                weights = np.cumsum([len(w) + 2 for w in words])
                active = int(np.searchsorted(weights, p * weights[-1])) if p <= 1 else -1
                k = min(1.0, (t - ln["start"] + 0.05) / 0.12)
                f.sub = (ln["role"], words, active, k)
        return f


# --------------------------------------------------------------------------- #
# Звук
# --------------------------------------------------------------------------- #
def place(buf, snd, t, gain=1.0):
    s = int(t * SR)
    if s >= len(buf) or s + len(snd) <= 0:
        return
    if s < 0:
        snd, s = snd[-s:], 0
    m = min(len(snd), len(buf) - s)
    buf[s:s + m] += snd[:m] * gain


def fit(a: np.ndarray, n: int) -> np.ndarray:
    return a[:n] if len(a) >= n else np.pad(a, (0, n - len(a)))


def mix_audio(tl: Timeline) -> np.ndarray:
    n = int(tl.total * SR) + SR // 2
    voice, fxb, amb = np.zeros(n), np.zeros(n), np.zeros(n)
    for ln in tl.lines:
        if ln["audio"] is not None:
            place(voice, ln["audio"], ln["start"], 1.0)
    for ev in tl.events:
        name, t = ev["name"], ev["t"]
        if name == "fart":
            place(fxb, sfx.fart(ev["kind"], seed=int(t * 7) + 1), t, FART_GAIN[ev["kind"]])
        elif name == "sfx":
            place(fxb, sfx.SFX[ev["sound"]](), t, ev.get("gain", 0.8))
        elif name == "pillow_hit":
            place(fxb, sfx.whoosh(8, 0.4), t, 0.6)
            place(fxb, sfx.thump(), t + 0.4, 1.0)
        elif name == "card":
            place(fxb, sfx.bell(sfx.midi(81), 1.6, 2.4), t + 0.1, 0.12)
            place(fxb, sfx.bell(sfx.midi(88), 1.6, 2.4), t + 0.25, 0.1)
        elif name == "title":
            place(fxb, sfx.pop(), t + 0.1, 0.6)
            place(fxb, sfx.boing(), t + 0.3, 0.35)
        elif name == "pin_fly":
            pass
    # храп мужа, пока он спит
    snore_src = sfx.snore(tl.total + 1)
    hs = tl.dk["h"]
    for j, (kt, val) in enumerate(hs):
        end = hs[j + 1][0] if j + 1 < len(hs) else tl.total
        if val == "sleep" and end - kt > 1.0:
            s0, s1 = int(kt * SR), int(end * SR)
            seg = snore_src[s0:s1].copy()
            ramp = min(len(seg) // 2, int(0.3 * SR))
            if ramp > 0:
                seg[:ramp] *= np.linspace(0, 1, ramp)
                seg[-ramp:] *= np.linspace(1, 0, ramp)
            place(amb, seg, kt, 0.55)
    amb += fit(sfx.crickets(tl.total + 0.5), n) * 0.5
    music = fit(sfx.music(tl.total + 0.5, lambda x: tl.num("meter", x)), n)
    # приглушение музыки под голос
    env = np.abs(voice)
    w = int(0.25 * SR)
    env = np.convolve(env, np.ones(w) / w, "same")
    duck = 1 - 0.6 * np.clip(env / 0.05, 0, 1)
    master = voice * 1.0 + fxb * 0.8 + music * 0.30 * duck + amb * 0.35
    peak = float(np.max(np.abs(master))) or 1.0
    master = np.tanh(master / peak * 1.15) / math.tanh(1.15) * 0.93
    fade = int(0.5 * SR)
    master[-fade:] *= np.linspace(1, 0, fade)
    return master.astype(np.float32)


def write_wav(path: Path, a: np.ndarray):
    pcm = (np.clip(a, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# --------------------------------------------------------------------------- #
# Кадры
# --------------------------------------------------------------------------- #
G = {}


def render_frame(i: int) -> bytes:
    tl, scale, fps = G["tl"], G["scale"], G["fps"]
    pw, ph = G["size"]
    surf = G.get("surf")
    if surf is None:
        surf = G["surf"] = cairo.ImageSurface(cairo.FORMAT_RGB24, pw, ph)
    cr = cairo.Context(surf)
    cr.set_source_rgb(0, 0, 0)
    cr.paint()
    cr.scale(scale, scale)
    art.draw_frame(cr, tl.frame(i / fps))
    surf.flush()
    return bytes(surf.get_data())


def even(x: float) -> int:
    return int(round(x / 2)) * 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "output" / "cartoon.mp4"))
    ap.add_argument("--silent", action="store_true", help="без озвучки")
    ap.add_argument("--model", default=os.environ.get("CARTOON_TTS_MODEL", "").strip() or tts.MODEL_V3)
    ap.add_argument("--scale", type=float, default=1.5, help="1.5 = 1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=19)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--until", type=float, default=0.0, help="рендерить только первые N секунд")
    ap.add_argument("--stills", default="", help="только PNG-кадры: время через запятую или 'beats'")
    ap.add_argument("--stills-dir", default=str(ROOT / "output" / "stills"))
    args = ap.parse_args()

    beats = story.BEATS
    audio = {}
    if not args.silent:
        sp = tts.Speaker(args.model)
        for i, b in enumerate(beats):
            if b.role:
                audio[i] = sp.say(b.role, b.text)
        log(f"Озвучка готова: модель {sp.model}, потрачено символов: {sp.chars}")
    tl = Timeline(beats, audio, args.silent)
    log(f"Длительность: {tl.total:.1f} с, реплик: {len(tl.lines)}, событий: {len(tl.events)}")

    G.update(tl=tl, scale=args.scale, fps=args.fps, size=(even(art.W * args.scale), even(art.H * args.scale)))

    if args.stills:
        out = Path(args.stills_dir)
        out.mkdir(parents=True, exist_ok=True)
        if args.stills == "beats":
            times = [st + d * 0.6 for st, d, _ in tl.beat_times]
        else:
            times = [float(x) for x in args.stills.split(",") if x.strip()]
        pw, ph = G["size"]
        for t in times:
            surf = cairo.ImageSurface(cairo.FORMAT_RGB24, pw, ph)
            cr = cairo.Context(surf)
            cr.scale(args.scale, args.scale)
            art.draw_frame(cr, tl.frame(t))
            p = out / f"frame_{t:07.2f}.png"
            surf.write_to_png(str(p))
            log(f"кадр {p}")
        return

    TEMP.mkdir(parents=True, exist_ok=True)
    total = min(tl.total, args.until) if args.until > 0 else tl.total
    wav = TEMP / "audio.wav"
    t0 = time.time()
    write_wav(wav, mix_audio(tl)[: int(total * SR)])
    log(f"Звук сведён за {time.time() - t0:.1f} с")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pw, ph = G["size"]
    nframes = int(total * args.fps)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{pw}x{ph}", "-r", str(args.fps), "-i", "-",
           "-i", str(wav), "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    ctx = mp.get_context("fork")
    with ctx.Pool(max(1, args.jobs)) as pool:
        for k, data in enumerate(pool.imap(render_frame, range(nframes), chunksize=4)):
            proc.stdin.write(data)
            if k % (args.fps * 10) == 0:
                el = time.time() - t0
                log(f"кадр {k}/{nframes} ({k / args.fps:.0f} с видео, {el:.0f} с прошло)")
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg завершился с ошибкой")
    log(f"Готово: {out} ({out.stat().st_size / 1e6:.1f} МБ) за {time.time() - t0:.0f} с")
    shutil.rmtree(TEMP, ignore_errors=True)


if __name__ == "__main__":
    main()
