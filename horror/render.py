#!/usr/bin/env python3
"""
Рендер хоррор-мультика 9:16 (720x1280, 30 fps) по файлу серии (episodeNN.py).

  python horror/render.py --episode episode01
  python horror/render.py --episode episode01 --engine silent --stills 1,5,20   # быстрый предпросмотр

Голоса: роли из episode.ROLES, движки fish/silero/piper (см. voices.py).
Своя озвучка: положите файлы voice/<episode>/<id>.wav (или .mp3/.m4a) — номер реплики;
такие реплики берутся из файла вместо синтеза.
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

import cairo
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import art  # noqa: E402
import scenes as sc  # noqa: E402
import sfx  # noqa: E402
import ui  # noqa: E402
import voices  # noqa: E402

W, H, FPS, SR = 720, 1280, 30, 48000
ROOT = HERE.parent
MAX_LEN = 60.5      # целевая максимальная длина серии, с


def log(m):
    print(f"[horror] {m}", flush=True)


# --------------------------------------------------------------------------- #
# Таймлайн
# --------------------------------------------------------------------------- #
def tokens(text):
    out = []
    for raw in text.split():
        red = "*" in raw
        out.append((raw.replace("*", ""), red))
    # «*два слова*» — красные оба
    red_on = False
    res = []
    for raw in text.split():
        starts, ends = raw.startswith("*"), raw.rstrip(".,!?…—").endswith("*")
        if starts:
            red_on = True
        res.append((raw.replace("*", ""), red_on))
        if ends:
            red_on = False
    return [(w, r) for w, r in res if re.search(r"\w", w)] if res else out


def split_track(path: Path, n: int) -> list[np.ndarray]:
    """Своя озвучка одним файлом -> n реплик (по паузам между ними)."""
    a = voices.read_wav(path)
    hop = SR // 100
    rms = np.sqrt(np.convolve(a ** 2, np.ones(hop) / hop, "same"))[::hop]
    thr = max(0.008, np.percentile(rms, 95) * 0.08)
    voiced = rms > thr
    segs, i = [], 0
    while i < len(voiced):
        if voiced[i]:
            j = i
            while j < len(voiced) and (voiced[j] or (j + 25 < len(voiced) and voiced[j:j + 25].any())):
                j += 1
            segs.append([i, j])
            i = j
        else:
            i += 1
    segs = [sg for sg in segs if sg[1] - sg[0] > 8]          # отбросить щелчки < 80 мс
    while len(segs) > n:                                      # склеить через самые короткие паузы
        gaps = [segs[k + 1][0] - segs[k][1] for k in range(len(segs) - 1)]
        k = int(np.argmin(gaps))
        segs[k][1] = segs[k + 1][1]
        del segs[k + 1]
    if len(segs) < n:
        raise SystemExit(f"В записи найдено {len(segs)} фраз, а реплик {n}. "
                         "Сделайте паузу около секунды между репликами (метка [ПАУЗА] в тексте).")
    return [a[max(0, s0 * hop - 2000): s1 * hop + 2000] for s0, s1 in segs]


class Timeline:
    def __init__(self, ep, cast, own_dir: Path | None, lead=0.25, track: Path | None = None):
        self.ep = ep
        self.lines = {}
        t = lead
        audio = {}
        if track:
            log(f"Своя озвучка одним файлом: {track}")
            work = ROOT / "output" / "own_voice"
            work.mkdir(parents=True, exist_ok=True)
            for ln, a in zip(ep.LINES, split_track(track, len(ep.LINES))):
                fx = ep.ROLES[ln["role"]].get("fx")
                if fx:   # голос почтальона и т.п. обрабатывается так же, как синтезированный
                    src, dst = work / f"{ln['id']}_raw.wav", work / f"{ln['id']}.wav"
                    voices.write_wav(src, a)
                    voices.postprocess(src, dst, fx)
                    a = voices.read_wav(dst)
                audio[ln["id"]] = a
                cast.report[ln["role"]] = "своя озвучка"
        for ln in ([] if track else ep.LINES):
            own = None
            if own_dir and own_dir.is_dir():
                for ext in (".wav", ".mp3", ".m4a", ".ogg", ".flac"):
                    for name in (f"{ln['id']}", f"{ln['id']:02d}"):
                        p = own_dir / f"{name}{ext}"
                        if p.exists():
                            own = p
            if own:
                fx = ep.ROLES[ln["role"]].get("fx")
                if fx:   # своя/готовая озвучка проходит ту же обработку роли (голос монстра и т.п.)
                    work = ROOT / "output" / "own_voice"
                    work.mkdir(parents=True, exist_ok=True)
                    dst = work / f"{ep.__name__}_{ln['id']}.wav"
                    voices.postprocess(own, dst, fx)
                    own = dst
                a = voices.trim_silence(voices.read_wav(own))
                cast.report.setdefault(ln["role"], "своя озвучка")
            else:
                a = cast.line(ln["role"], ln["text"], ln["id"])
            audio[ln["id"]] = a
        # подгонка темпа под MAX_LEN
        speech = sum(len(a) for a in audio.values()) / SR
        pauses = sum(ln["pause"] for ln in ep.LINES) + lead
        self.tempo = 1.0
        max_len = getattr(ep, "MAX_LEN", MAX_LEN)
        if speech + pauses > max_len:
            self.tempo = min(getattr(ep, "TEMPO_CAP", 1.15), speech / max(1.0, max_len - pauses))
            log(f"Ускоряю речь в {self.tempo:.2f} раза, чтобы уложиться в {max_len:.0f} с")
            audio = {k: atempo(a, self.tempo) for k, a in audio.items()}
        for ln in ep.LINES:
            a = audio[ln["id"]]
            d = len(a) / SR
            words = tokens(ln["text"])
            # время слов пропорционально длине
            weights = [len(w) + 1.5 for w, _ in words]
            tot = sum(weights)
            acc = 0
            wt = []
            for (w, r), wgt in zip(words, weights):
                wt.append((t + d * acc / tot, w, r))
                acc += wgt
            self.lines[ln["id"]] = dict(start=t, dur=d, end=t + d, audio=a, role=ln["role"], words=wt,
                                        pause=ln["pause"])
            t += d + ln["pause"]
        self.total = t
        self.marks = {k: self.resolve(*v) for k, v in getattr(ep, "MARKS", {}).items()}
        self.shots = []
        self.hard = set()
        for item in ep.SHOTS:
            lid, frac, fn = item[:3]
            L = self.lines[lid]
            st = L["start"] + frac * L["dur"]
            self.shots.append((st, fn))
            if len(item) > 3 and item[3] == "cut":      # резкая склейка (испуг) вместо наплыва
                self.hard.add(round(st, 4))
        self.shots.sort(key=lambda s: s[0])
        self.sfx = []
        for lid, off, name, gain in ep.SFX:
            self.sfx.append((self.resolve(lid, off), name, gain))
        self.envs = self.envelopes()
        self.subs = self.subtitle_chunks()

    def resolve(self, lid, off, extra=0.0):
        if isinstance(lid, str):
            return self.marks[lid] + (off if isinstance(off, (int, float)) else 0) + extra
        L = self.lines[lid]
        if isinstance(off, str) and "+" in off:          # "end+0.3", "word:4+0.2"
            off, add = off.split("+", 1)
            extra += float(add)
        if off == "end":
            return L["end"] + extra
        if isinstance(off, str) and off.startswith("word:"):
            return L["words"][int(off[5:])][0] + extra
        return L["start"] + off + extra

    def envelopes(self):
        n = int(self.total * FPS) + 2
        envs = {}
        for L in self.lines.values():
            e = envs.setdefault(L["role"], np.zeros(n))
            a = L["audio"]
            hop = SR // FPS
            k0 = int(L["start"] * FPS)
            for i in range(len(a) // hop):
                if k0 + i < n:
                    e[k0 + i] = math.sqrt(float(np.mean(a[i * hop:(i + 1) * hop] ** 2)))
        for r, e in envs.items():
            p = np.percentile(e[e > 0], 90) if np.any(e > 0) else 1
            e = np.clip(e / (p + 1e-9), 0, 1)
            # сглаживание и «слоговая» дискретизация для мультяшного рта
            e = np.convolve(e, np.ones(2) / 2, "same")
            envs[r] = np.where(e > 0.15, np.round(e * 3) / 3, 0)
        return envs

    def subtitle_chunks(self):
        chunks = []
        for lid, L in self.lines.items():
            color = self.ep.ROLES[L["role"]]["color"]
            cur = []
            for i, (tm, w, red) in enumerate(L["words"]):
                cur.append((tm, w, red))
                brk = bool(re.search(r"[.,!?…—:]$", w)) or len(cur) >= 3 or \
                    sum(len(x[1]) for x in cur) >= 15
                if brk or i == len(L["words"]) - 1:
                    chunks.append(dict(start=cur[0][0], words=[(x[1].upper(), ui.RED if x[2] else color) for x in cur],
                                       line=lid))
                    cur = []
        for a, b in zip(chunks, chunks[1:]):
            a["end"] = b["start"] if b["line"] == a["line"] else min(b["start"], self.lines[a["line"]]["end"] + 0.35)
        last = chunks[-1]
        last["end"] = self.lines[last["line"]]["end"] + 1.2
        return chunks


def atempo(a: np.ndarray, f: float) -> np.ndarray:
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", f"atempo={f:.4f}", "-f", "f32le", "-"], input=a.astype(np.float32).tobytes(),
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy()


# --------------------------------------------------------------------------- #
# Звук
# --------------------------------------------------------------------------- #
def keyframes(tl, spec, n):
    pts = [(tl.lines[lid]["start"], g) for lid, g in spec]
    tt = np.arange(n) / SR
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return np.interp(tt, xs, ys).astype(np.float32)


def mix_audio(tl, ep, out_wav: Path):
    n = int((tl.total + 0.5) * SR)
    mixcfg = {"bed": 0.55, "fx": 0.6, "duck": 0.5, "lufs": -16, "level_lines": False, **getattr(ep, "MIX", {})}
    voice = np.zeros(n, np.float32)
    for L in tl.lines.values():
        i = int(L["start"] * SR)
        a = L["audio"][: n - i].copy()
        if mixcfg["level_lines"]:
            # выравниваем реплики: шёпот и крик звучат одинаково разборчиво
            act = a[np.abs(a) > 0.01]
            rms = float(np.sqrt(np.mean(act ** 2))) if len(act) else 0.0
            if rms > 1e-4:
                a *= min(8.0, 0.12 / rms)
            a = np.tanh(a * 1.2) / np.tanh(1.2)          # мягкое ограничение пиков
        voice[i:i + len(a)] += a
    pk = np.max(np.abs(voice)) or 1
    voice = voice / pk * 0.95
    # огибающая голоса для «приглушения» фона
    hop = 480
    env = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, "same"))
    duck = 1 - mixcfg["duck"] * np.clip(env / (np.percentile(env[env > 0], 80) + 1e-9), 0, 1)
    duck = np.convolve(duck, np.ones(4800) / 4800, "same").astype(np.float32)

    bed = np.zeros(n, np.float32)
    beds = getattr(ep, "BEDS", {})
    if "rain" in beds:
        bed += sfx.rain(n / SR)[:n] * keyframes(tl, beds["rain"], n)
    if "wind" in beds:
        bed += sfx.wind(n / SR)[:n] * keyframes(tl, beds["wind"], n)
    if "drone" in beds:
        lid, g = beds["drone"]
        s = int(tl.lines[lid]["start"] * SR)
        d = sfx.drone((n - s) / SR, 55, rise=0.12)
        bed[s:s + len(d)] += d[: n - s] * g
    if "heartbeat" in beds:
        lid, g = beds["heartbeat"]
        s = int(tl.lines[lid]["start"] * SR)
        e = int(tl.lines[ep.LINES[-1]["id"]]["end"] * SR)
        hb = sfx.heartbeat((e - s) / SR, 100)
        bed[s:s + len(hb)] += hb * g
    fx = np.zeros(n, np.float32)
    for tm, name, gain in tl.sfx:
        s = sfx.LIB[name]()
        i = max(0, int(tm * SR))
        s = s[: n - i]
        fx[i:i + len(s)] += s * gain
    mix = voice + bed * duck * mixcfg["bed"] + fx * mixcfg["fx"]
    mix /= max(1.0, np.max(np.abs(mix)) / 0.95)
    stereo = np.stack([mix, mix], 1)
    import wave
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(stereo, -1, 1) * 32767).astype(np.int16).tobytes())


# --------------------------------------------------------------------------- #
# Кадры
# --------------------------------------------------------------------------- #
class T:
    def __init__(self, tl, t, shot_start, shot_end):
        self.tl, self.t = tl, t
        self.lt = t - shot_start
        self.dur = max(1e-3, shot_end - shot_start)
        self.k = max(0.0, min(1.0, self.lt / self.dur))
        self.frame = int(t * FPS)
        ep = tl.ep
        if hasattr(ep, "rules_state"):
            self.rules_shown, self.rules_k, self.neq = ep.rules_state(self)

    def env(self, *roles):
        i = self.frame
        return max((float(self.tl.envs[r][i]) if r in self.tl.envs and i < len(self.tl.envs[r]) else 0.0)
                   for r in roles)

    def blink(self, phase=0.0):
        p = (self.t + phase * 3.1) % 3.4
        return 1.0 if p < 0.12 else 0.0

    def mark(self, name):
        return self.tl.marks[name]

    def line_start(self, lid):
        return self.tl.lines[lid]["start"]

    def line_dur(self, lid):
        return self.tl.lines[lid]["dur"]

    def sfx_times(self, name):
        return [tm for tm, n, _ in self.tl.sfx if n == name]


XFADE = 0.32     # длительность наплыва между кадрами, с
_XSURF = {}


def _shot_at(tl, t):
    idx = 0
    for i, (st, _) in enumerate(tl.shots):
        if t >= st:
            idx = i
    st, fn = tl.shots[idx]
    end = tl.shots[idx + 1][0] if idx + 1 < len(tl.shots) else tl.total
    return idx, st, end, fn


def draw_frame(ctx, tl, t):
    ep = tl.ep
    art.BOIL["frame"] = int(t * FPS)
    idx, st, end, fn = _shot_at(tl, t)
    TT = T(tl, t, st, end)
    ctx.save()
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    fn(ctx, TT)
    ctx.restore()
    ctx.identity_matrix()
    xf = getattr(ep, "XFADE", XFADE)
    if idx > 0 and TT.lt < xf:
        if round(st, 4) in tl.hard:
            # резкая склейка: короткая белая/тёмная вспышка
            ctx.set_source_rgba(0, 0, 0, 0.55 * (1 - TT.lt / 0.1)) if TT.lt < 0.1 else None
            if TT.lt < 0.1:
                ctx.paint()
        else:
            # наплыв: предыдущий кадр (продолжающий своё движение) поверх с затуханием
            pst, pfn = tl.shots[idx - 1]
            surf = _XSURF.get("s")
            if surf is None:
                surf = _XSURF["s"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            c2 = cairo.Context(surf)
            c2.set_source_rgb(0, 0, 0)
            c2.paint()
            PT = T(tl, t, pst, st + xf)
            pfn(c2, PT)
            k = TT.lt / xf
            a = 1 - k * k * (3 - 2 * k)
            ctx.set_source_surface(surf, 0, 0)
            ctx.paint_with_alpha(a)
    if hasattr(ep, "overlays"):
        ep.overlays(ctx, TT)
    s, glitch = ep.clock(TT)
    ui.timer(ctx, s, glitch)
    for ch in tl.subs:
        if ch["start"] <= t < ch["end"]:
            ui.subtitle(ctx, ch["words"], appear_k=(t - ch["start"]) / 0.15)
            break


def render(ep_name, engine, out: Path, stills=None, preset="medium", crf=18, own_voice=None):
    ep = importlib.import_module(ep_name)
    work = out.parent / f"{ep_name}_work"
    work.mkdir(parents=True, exist_ok=True)
    cast = voices.Cast(ep.ROLES, only_engine=engine, work=ROOT / "output" / "tts_cache")
    log("Озвучка реплик ...")
    own_dir = Path(own_voice) if own_voice else ROOT / "voice" / ep_name
    track = None
    for ext in (".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac", ".opus"):
        if (ROOT / "voice" / f"{ep_name}{ext}").exists():
            track = ROOT / "voice" / f"{ep_name}{ext}"
    tl = Timeline(ep, cast, own_dir, track=track)
    log(f"Голоса: {json.dumps(cast.report, ensure_ascii=False)}")
    log(f"Длительность: {tl.total:.1f} c, кадров: {int(tl.total * FPS)}")

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    if stills:
        for s in stills:
            draw_frame(ctx, tl, s)
            p = work / f"still_{s:05.2f}.png"
            surf.write_to_png(str(p))
            log(f"кадр {p}")
        return tl

    wav = work / "mix.wav"
    mix_audio(tl, ep, wav)
    nframes = int(tl.total * FPS)
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y",
           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav),
           "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-af", f"loudnorm=I={getattr(ep, 'MIX', {}).get('lufs', -16)}:TP=-1.0:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-shortest", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(nframes):
        draw_frame(ctx, tl, i / FPS)
        surf.flush()
        proc.stdin.write(bytes(surf.get_data()))
        if i % 300 == 0:
            log(f"кадр {i}/{nframes} ({time.time() - t0:.0f} c)")
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg не смог собрать видео")
    # субтитры отдельным файлом
    srt = []
    for i, ch in enumerate(tl.subs, 1):
        def ts(x):
            ms = int(x * 1000)
            return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
        srt += [str(i), f"{ts(ch['start'])} --> {ts(ch['end'])}", " ".join(w for w, _ in ch["words"]), ""]
    out.with_suffix(".srt").write_text("\n".join(srt), encoding="utf-8")
    log(f"Готово: {out} ({out.stat().st_size / 1e6:.1f} МБ)")
    return tl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", default="episode01")
    ap.add_argument("--engine", default=None, help="fish / silero / piper / silent — только этот движок")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--stills", default=None, help="секунды через запятую — сохранить кадры вместо видео")
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--own-voice", default=None, help="папка со своими файлами реплик <id>.wav")
    a = ap.parse_args()
    out = a.out or ROOT / "output" / f"{a.episode}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    stills = [float(x) for x in a.stills.split(",")] if a.stills else None
    render(a.episode, a.engine, out, stills, a.preset, own_voice=a.own_voice)


if __name__ == "__main__":
    main()
