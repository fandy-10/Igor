#!/usr/bin/env python3
"""
Рендер «Последний свет», часть 1.

  python lastlight/render.py --stills 1,4,8,20        # контрольные кадры (PNG + лист)
  python lastlight/render.py --video                   # полный рендер кадров -> output/lastlight_ep01_video.mp4
  python lastlight/render.py --mux                     # + звук -> output/lastlight_ep01.mp4 (+ версия с субтитрами)
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import time
from multiprocessing import Process
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cairo  # noqa: E402
import numpy as np  # noqa: E402

import core  # noqa: E402
from core import FPS, H, W, Frame, default_grade, finish, smooth  # noqa: E402

ROOT = HERE.parent
OUT = ROOT / "output"


def render_frame(f, ep):
    T = f / FPS
    shot = ep.shot_at(T)
    t = T - shot.t0
    core.BOIL[0] = f // 3
    fr = Frame(shot.ambient)
    post = shot.draw(fr, t, T) or {}
    fr.apply_light()
    fr.compose_emit()
    fade = post.pop("fade", 1.0)
    if shot.fade_in > 0:
        fade *= smooth(t / shot.fade_in)
    if shot.fade_out > 0:
        fade *= smooth((shot.t1 - T) / shot.fade_out)
    post.setdefault("grade", default_grade)
    return finish(fr.base, f, fade=fade, **post)


def worker(k, frames, ep_name, path):
    import importlib
    ep = importlib.import_module(ep_name)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-tune", "animation", "-pix_fmt", "yuv420p",
           "-threads", "1", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i, f in enumerate(frames):
        p.stdin.write(render_frame(f, ep))
        if i % 60 == 0:
            el = time.time() - t0
            print(f"[w{k}] {i}/{len(frames)} кадр {f}  {el / (i + 1):.2f} с/кадр", flush=True)
    p.stdin.close()
    p.wait()


def ep_info(ep):
    """Имя файлов, длительность и модуль субтитров серии (по умолчанию — часть 1)."""
    import timeline
    return (getattr(ep, "NAME", "lastlight_ep01"), getattr(ep, "DURATION", timeline.DURATION),
            getattr(ep, "SUBS", "subs"))


def video(ep_name, workers=4, start=0.0, end=None):
    import importlib
    ep = importlib.import_module(ep_name)
    name, DURATION, _ = ep_info(ep)
    end = end or DURATION
    f0, f1 = int(start * FPS), int(end * FPS)
    frames = list(range(f0, f1))
    OUT.mkdir(exist_ok=True)
    n = len(frames)
    chunks = [frames[i * n // workers:(i + 1) * n // workers] for i in range(workers)]
    parts = [OUT / f"part_{k}.mp4" for k in range(workers)]
    procs = [Process(target=worker, args=(k, chunks[k], ep_name, parts[k])) for k in range(workers)]
    t0 = time.time()
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    lst = OUT / "parts.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    dst = OUT / f"{name}_video.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(dst)],
                   check=True)
    for p in parts:
        p.unlink()
    lst.unlink()
    print(f"видео: {dst}  ({time.time() - t0:.0f} с)")


def mux(crf=20, ep_name="ep01"):
    """Видео + звук -> чистая версия и версия с субтитрами."""
    import importlib
    ep = importlib.import_module(ep_name)
    name, _, subs_name = ep_info(ep)
    subs = importlib.import_module(subs_name)
    vid = OUT / f"{name}_video.mp4"
    aud = OUT / f"{name}_audio.wav"
    ass = subs.build_ass(OUT / f"{name}.ass")
    clean = OUT / f"{name}_clean.mp4"
    main_ = OUT / f"{name}.mp4"
    common = ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-tune", "animation", "-pix_fmt", "yuv420p",
              "-profile:v", "high", "-maxrate", "9M", "-bufsize", "18M",
              "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(aud), *common, str(clean)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(aud), "-vf", f"ass={ass}", *common,
                    str(main_)], check=True)
    for p in (clean, main_):
        print(p, f"{p.stat().st_size / 1e6:.1f} MB")


def stills(ep_name, times, out_dir, sheet=True):
    import importlib
    ep = importlib.import_module(ep_name)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    imgs = []
    for T in times:
        f = int(round(T * FPS))
        t0 = time.time()
        data = render_frame(f, ep)
        arr = np.frombuffer(data, np.uint8).reshape(H, W, 4)
        surf = cairo.ImageSurface.create_for_data(bytearray(arr.tobytes()), cairo.FORMAT_ARGB32, W, H)
        name = out_dir / f"still_{T:06.2f}.png"
        surf.write_to_png(str(name))
        imgs.append(name)
        print(f"{T:6.2f}s  {ep.shot_at(T).name:12s} {time.time() - t0:.2f} с", flush=True)
    if sheet and imgs:
        cols = min(6, len(imgs))
        rows = math.ceil(len(imgs) / cols)
        sc = 0.25
        sh = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(W * sc * cols), int(H * sc * rows))
        c = cairo.Context(sh)
        c.set_source_rgb(0, 0, 0)
        c.paint()
        for i, name in enumerate(imgs):
            s = cairo.ImageSurface.create_from_png(str(name))
            c.save()
            c.translate((i % cols) * W * sc, (i // cols) * H * sc)
            c.scale(sc, sc)
            c.set_source_surface(s, 0, 0)
            c.paint()
            c.restore()
            c.set_source_rgb(1, 1, 0)
            c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            c.set_font_size(22)
            c.move_to((i % cols) * W * sc + 8, (i // cols) * H * sc + 26)
            c.show_text(f"{times[i]:.1f}")
        sh.write_to_png(str(out_dir / "sheet.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", default="ep01")
    ap.add_argument("--stills", default="")
    ap.add_argument("--out", default=str(OUT / "stills"))
    ap.add_argument("--video", action="store_true")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--mux", action="store_true")
    ap.add_argument("--crf", type=int, default=20)
    a = ap.parse_args()
    if a.stills:
        stills(a.episode, [float(x) for x in a.stills.split(",")], a.out)
    if a.video:
        video(a.episode, a.workers, a.start, a.end)
    if a.mux:
        mux(a.crf, a.episode)


if __name__ == "__main__":
    main()
