#!/usr/bin/env python3
"""
Рендер мультика «Что делать, если обосрался на ночёвке прямо в кровати с другом?» (9:16, 30 fps).

  python nochevka/render.py                  # озвучка voice/nochevka/<id>.mp3 -> output/nochevka.mp4
  python nochevka/render.py --silent         # без голоса (тайминги по длине текста)
  python nochevka/render.py --stills shots   # только PNG-кадры (середины планов) + контактный лист

Озвучка ElevenLabs: файлы voice/nochevka/<id реплики>.mp3 (id — в story.py). Если файла нет и
ELEVENLABS_API_KEY умеет text_to_speech, реплика синтезируется через API (tts.py), иначе идёт без голоса.

Запускается только в GitHub Actions (.github/workflows/render_nochevka.yml).
"""
from __future__ import annotations

import argparse
import base64
import io
import math
import multiprocessing as mp
import os
import re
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

import json  # noqa: E402

import gfx  # noqa: E402
import scenes  # noqa: E402
import sfx  # noqa: E402
import story  # noqa: E402
import tts  # noqa: E402
import ui  # noqa: E402

ROOT = HERE.parent
TEMP = ROOT / "temp" / "nochevka"
VOICE_DIR = ROOT / "voice" / "nochevka"
WORDS_FILE = HERE / "voice_words.json"   # пословные тайминги готовой озвучки (из ElevenLabs)
SR = sfx.SR
LEAD = 0.06
MAX_LEN = 60.5       # целевая длина, с
TEMPO_CAP = 1.15


def log(m: str) -> None:
    print(f"[nochevka] {m}", flush=True)


def est_duration(text: str) -> float:
    return max(0.9, len(tts.strip_tags(text)) * 0.066 + 0.4)


# --------------------------------------------------------------------------- #
# Субтитры: куски по 1–3 слова
# --------------------------------------------------------------------------- #
def words_of(text: str):
    """[(слово, красное?)] без [тегов]; *слова* в звёздочках — красные."""
    text = re.sub(r"\[[^\]]*\]", " ", text)
    out, red = [], False
    for raw in text.split():
        st = raw.startswith("*")
        if st:
            red = True
        w = raw.replace("*", "")
        is_red = red
        if raw.rstrip(".,!?…—").endswith("*") or raw.endswith("*"):
            red = False
        if not re.search(r"\w", w):
            if out:
                out[-1] = (out[-1][0] + " " + w, out[-1][1])
            continue
        out.append((w, is_red))
    return out


def chunks_of(words, max_words=3, max_chars=15):
    res, cur = [], []
    for w, r in words:
        ln = sum(len(x) + 1 for x, _ in cur) + len(w)
        if cur and (len(cur) >= max_words or ln > max_chars):
            res.append(cur)
            cur = []
        cur.append((w, r))
        if re.search(r"[.!?…]$", w):
            res.append(cur)
            cur = []
    if cur:
        res.append(cur)
    return res


# --------------------------------------------------------------------------- #
# Таймлайн
# --------------------------------------------------------------------------- #
class Frame:
    pass


class Timeline:
    def __init__(self, audio: dict, silent: bool, offsets: dict | None = None):
        items = story.ITEMS
        offsets = offsets or {}
        wt = json.loads(WORDS_FILE.read_text(encoding="utf-8")) if WORDS_FILE.exists() else {}
        dur = {}
        for it in items:
            if it.role:
                a = audio.get(it.id)
                dur[it.id] = len(a) / SR if a is not None else est_duration(it.text)
        speech = sum(dur.values())
        rest = sum(LEAD + it.pause if it.role else it.dur for it in items)
        self.tempo = 1.0
        pk = 1.0
        if speech + rest > MAX_LEN:
            pk = max(0.45, (MAX_LEN - speech) / rest)
            if speech + rest * pk > MAX_LEN and audio:
                self.tempo = min(TEMPO_CAP, speech / max(1.0, MAX_LEN - rest * pk))
        if self.tempo > 1.001:
            log(f"Ускоряю речь в {self.tempo:.2f} раза, чтобы уложиться в {MAX_LEN:.0f} с")
            for k in list(audio):
                audio[k] = atempo(audio[k], self.tempo)
                dur[k] = len(audio[k]) / SR
        if pk < 0.999:
            log(f"Паузы сжаты до {pk:.0%}")
        self.items, self.lines, self.span = items, [], {}
        t = 0.0
        for it in items:
            if it.role:
                st = t + LEAD * pk
                en = st + dur[it.id]
                words = words_of(it.text)
                chs = chunks_of(words)
                weights = [sum(len(w) + 1 for w, _ in c) + 1.5 for c in chs]
                tot = sum(weights)
                acc, cts = 0.0, []
                for c, wgt in zip(chs, weights):
                    cts.append((st + (en - st) * acc / tot, c))
                    acc += wgt
                real = [w for w in wt.get(it.id, []) if re.search(r"\w", w[0])]
                if it.id in offsets and len(real) == len(words):
                    # тайминги слов из ElevenLabs: начало куска = начало его первого слова
                    k, cts = 0, []
                    for c in chs:
                        ws = (real[k][1] - offsets[it.id]) / self.tempo
                        cts.append((st + max(0.0, ws), c))
                        k += len(c)
                self.lines.append(dict(id=it.id, role=it.role, start=st, end=en, audio=audio.get(it.id),
                                       chunks=cts))
                self.span[it.id] = (st, en)
                t = en + it.pause * pk
            else:
                gd = it.dur * (1.0 if it.id == "g_end" else pk)
                self.span[it.id] = (t, t + gd)
                t += gd
        self.total = t
        self.shots = sorted(((self.at(a, fr), name) for a, fr, name in story.SHOTS), key=lambda s: s[0])
        self.sfx = [(self.at(a, fr) + off, name, g) for a, fr, off, name, g in story.SFX]
        self.shake = [(self.at(a, fr), amt, d) for a, fr, amt, d in story.SHAKE]
        self.flash = [(self.at(a, fr), c) for a, fr, c in story.FLASH]
        self.music = [(self.at(a0, f0), self.at(a1, f1), m) for a0, f0, a1, f1, m in story.MUSIC]
        self._talk_env(silent)

    def at(self, anchor, frac=0.0):
        st, en = self.span[anchor]
        if frac == "end":
            return en
        return st + (en - st) * float(frac)

    def line(self, lid):
        return next(ln for ln in self.lines if ln["id"] == lid)

    def _talk_env(self, silent):
        n = int(self.total * 100) + 10
        self.env = {"N": np.zeros(n), "F": np.zeros(n)}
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
        f.t, f.tl = t, self
        idx = 0
        for i, (st, _) in enumerate(self.shots):
            if st <= t + 1e-6:
                idx = i
        f.shot = self.shots[idx][1]
        f.st = self.shots[idx][0]
        f.lt = t - f.st
        f.dur = (self.shots[idx + 1][0] if idx + 1 < len(self.shots) else self.total) - f.st
        i = min(max(0, int(t * 100)), len(self.env["N"]) - 1)
        f.talk = {r: float(self.env[r][i]) for r in self.env}
        sx = sy = 0.0
        for st, amt, d in self.shake:
            p = t - st
            if 0 <= p <= d:
                a = amt * (1 - p / d)
                sx += a * math.sin(t * 53.0 + st)
                sy += a * math.cos(t * 47.0 + st * 2)
        f.shake = (sx, sy)
        f.flash = None
        for st, c in self.flash:
            p = t - st
            if 0 <= p < 0.35:
                f.flash = (c, (1 - p / 0.35) * (0.75 if c == "white" else 0.55))
        f.sub = None
        for j, ln in enumerate(self.lines):
            nxt = self.lines[j + 1]["start"] if j + 1 < len(self.lines) else 1e9
            if ln["start"] - 0.05 <= t <= min(ln["end"] + 0.3, nxt - 0.02):
                cur = None
                for k, (ct, c) in enumerate(ln["chunks"]):
                    if ct <= t + 0.03:
                        cur = (k, ct, c)
                if cur is None:
                    cur = (0, ln["chunks"][0][0], ln["chunks"][0][1])
                f.sub = (ln["role"], cur[2], t - cur[1])
        f.black = 0.0
        if t < 0.25:
            f.black = 1 - t / 0.25
        if t > self.total - 0.5:
            f.black = gfx.clamp((t - (self.total - 0.5)) / 0.5)
        return f


# --------------------------------------------------------------------------- #
# Озвучка
# --------------------------------------------------------------------------- #
def decode(path: Path):
    """-> (звук без тишины по краям, сколько секунд срезано в начале)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.float32).astype(np.float64)
    idx = np.where(np.abs(a) > 0.01)[0]
    if not len(idx):
        return a, 0.0
    pad = int(0.03 * SR)
    s0 = max(0, idx[0] - pad)
    return a[s0: idx[-1] + pad], s0 / SR


def atempo(a: np.ndarray, k: float) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-filter:a", f"atempo={k:.4f}", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"],
                       input=a.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(np.float64)


def load_voices(model):
    audio, offsets, missing = {}, {}, []
    for it in story.ITEMS:
        if not it.role:
            continue
        path = next((VOICE_DIR / f"{it.id}{ext}" for ext in (".mp3", ".wav", ".m4a")
                     if (VOICE_DIR / f"{it.id}{ext}").exists()), None)
        if path:
            audio[it.id], offsets[it.id] = decode(path)
        else:
            missing.append(it)
    log(f"Озвучка из {VOICE_DIR.relative_to(ROOT)}: {len(audio)} реплик, нет файлов: "
        f"{', '.join(it.id for it in missing) or '—'}")
    if missing and os.environ.get("ELEVENLABS_API_KEY"):
        sp = tts.Speaker(model)
        for it in missing:
            try:
                audio[it.id] = sp.say(it.role, it.text)
            except (Exception, SystemExit) as e:  # ключ без права text_to_speech и т. п.
                log(f"API ElevenLabs недоступен ({type(e).__name__}: {str(e)[:200]}); остальные реплики без голоса")
                break
    return audio, offsets


# --------------------------------------------------------------------------- #
# Звук
# --------------------------------------------------------------------------- #
def mix_audio(tl: Timeline) -> np.ndarray:
    n = int(tl.total * SR) + SR // 2
    voice, fxb, amb = np.zeros(n), np.zeros(n), np.zeros(n)
    for ln in tl.lines:
        if ln["audio"] is not None:
            sfx.add(voice, ln["audio"], ln["start"], 1.0)
    for t, name, g in tl.sfx:
        sfx.add(fxb, sfx.SFX[name](), max(0.0, t), g)
    # сопение друга, пока он спит
    t_wake = tl.at("f01", 0.0)
    sn = sfx.snore(t_wake + 0.5)
    ramp = int(0.4 * SR)
    sn[-ramp:] *= np.linspace(1, 0, ramp)
    sfx.add(amb, sn, 0.0, 0.5)
    # сверчки и тиканье часов в комнате (кроме погони и финала)
    t_chase = tl.at("n11", 0.0)
    cr = sfx.crickets(t_chase + 0.5)
    cr[-ramp:] *= np.linspace(1, 0, ramp)
    sfx.add(amb, cr, 0.0, 0.6)
    sfx.add(amb, sfx.clock_ticks(min(t_chase, tl.at("n05", 0.0))), 0.3, 0.35)
    # топот в погоне
    t_end = tl.at("n12", 0.0)
    sfx.add(fxb, sfx.footsteps(t_end - t_chase, 7.5), t_chase, 0.55)
    sfx.add(fxb, sfx.footsteps(t_end - t_chase - 0.2, 7.0, 31), t_chase + 0.2, 0.4)
    # сердцебиение, пока он ест
    hb0, hb1 = tl.at("n06", 0.0), tl.at("f01", 0.0)
    sfx.add(amb, sfx.heartbeat(hb1 - hb0, 116), hb0, 0.5)
    mus = sfx.music(tl.total + 0.5, tl.music)[:n]
    mus = np.pad(mus, (0, n - len(mus)))
    env = np.convolve(np.abs(voice), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    duck = 1 - 0.55 * np.clip(env / 0.05, 0, 1)
    master = voice * 1.0 + fxb * 0.75 + mus * 0.32 * duck + amb * 0.35
    peak = float(np.max(np.abs(master))) or 1.0
    master = np.tanh(master / peak * 1.2) / math.tanh(1.2) * 0.93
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
def draw(cr, f):
    gfx.set_boil(f.t)
    cr.save()
    cr.translate(*f.shake)
    scenes.draw(cr, f)
    cr.restore()
    if f.flash:
        c, a = f.flash
        gfx.tint(cr, (1, 1, 1) if c == "white" else (0.85, 0.08, 0.06), a)
    ui.draw(cr, f)
    if f.black > 0:
        gfx.tint(cr, (0, 0, 0), f.black)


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
    draw(cr, tl.frame(i / fps))
    surf.flush()
    return bytes(surf.get_data())


def even(x: float) -> int:
    return int(round(x / 2)) * 2


def contact_sheet(paths, out: Path):
    """Сетка уменьшенных кадров в JPEG + base64 в лог (артефакты Actions не всегда можно скачать)."""
    from PIL import Image, ImageDraw
    cols, tw, th = 4, 270, 480
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for k, (t, p) in enumerate(paths):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (k % cols) * tw, (k // cols) * th
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 64, y + 18], fill=(0, 0, 0))
        d.text((x + 3, y + 3), f"{t:5.2f}", fill=(255, 255, 0))
    sheet.save(out, quality=72)
    buf = io.BytesIO()
    sheet.save(buf, "JPEG", quality=60)
    b64 = base64.b64encode(buf.getvalue()).decode()
    print(f"=====SHEET-BEGIN {out.name}=====")
    for i in range(0, len(b64), 3000):
        print(b64[i:i + 3000])
    print(f"=====SHEET-END {out.name}=====", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "output" / "nochevka.mp4"))
    ap.add_argument("--silent", action="store_true", help="без озвучки")
    ap.add_argument("--model", default=os.environ.get("NOCHEVKA_TTS_MODEL", "").strip() or tts.MODEL_V3)
    ap.add_argument("--scale", type=float, default=1.5, help="1.5 = 1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=19)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--stills", default="", help="только PNG-кадры: время через запятую или 'shots'")
    ap.add_argument("--stills-dir", default=str(ROOT / "output" / "stills"))
    args = ap.parse_args()

    audio, offsets = ({}, {}) if args.silent else load_voices(args.model)
    tl = Timeline(audio, args.silent, offsets)
    log(f"Длительность: {tl.total:.1f} с, реплик: {len(tl.lines)}, планов: {len(tl.shots)}")
    for ln in tl.lines:
        log(f"  {ln['id']} {ln['start']:6.2f}-{ln['end']:6.2f}")
    G.update(tl=tl, scale=args.scale, fps=args.fps, size=(even(gfx.W * args.scale), even(gfx.H * args.scale)))

    if args.stills:
        out = Path(args.stills_dir)
        out.mkdir(parents=True, exist_ok=True)
        if args.stills == "shots":
            times = []
            for k, (st, _) in enumerate(tl.shots):
                en = tl.shots[k + 1][0] if k + 1 < len(tl.shots) else tl.total
                times += [st + (en - st) * 0.3, st + (en - st) * 0.8]
        else:
            times = [float(x) for x in args.stills.split(",") if x.strip()]
        pw, ph = G["size"]
        paths = []
        for t in times:
            surf = cairo.ImageSurface(cairo.FORMAT_RGB24, pw, ph)
            cr = cairo.Context(surf)
            cr.scale(args.scale, args.scale)
            draw(cr, tl.frame(t))
            p = out / f"frame_{t:07.2f}.png"
            surf.write_to_png(str(p))
            paths.append((t, p))
        log(f"кадров: {len(paths)} -> {out}")
        for i in range(0, len(paths), 16):
            contact_sheet(paths[i:i + 16], out / f"sheet_{i // 16 + 1}.jpg")
        return

    TEMP.mkdir(parents=True, exist_ok=True)
    wav = TEMP / "audio.wav"
    t0 = time.time()
    write_wav(wav, mix_audio(tl))
    log(f"Звук сведён за {time.time() - t0:.1f} с")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pw, ph = G["size"]
    nframes = int(tl.total * args.fps)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{pw}x{ph}", "-r", str(args.fps), "-i", "-",
           "-i", str(wav), "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
           "-shortest", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    ctx = mp.get_context("fork")
    with ctx.Pool(max(1, args.jobs)) as pool:
        for k, data in enumerate(pool.imap(render_frame, range(nframes), chunksize=4)):
            proc.stdin.write(data)
            if k % (args.fps * 10) == 0:
                log(f"кадр {k}/{nframes} ({time.time() - t0:.0f} с прошло)")
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg завершился с ошибкой")
    log(f"Готово: {out} ({out.stat().st_size / 1e6:.1f} МБ) за {time.time() - t0:.0f} с")
    shutil.rmtree(TEMP, ignore_errors=True)


if __name__ == "__main__":
    main()
