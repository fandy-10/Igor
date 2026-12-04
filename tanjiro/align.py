"""Склейка озвучки и выравнивание слов по времени.

Сегменты voice/<папка проекта>/NN.mp3 -> одна дорожка build/voice.wav (48 кГц, моно)
+ build/words.json: старт каждого слова, экраны субтитров, старты сегментов.

Слова раскладываются по «времени речи» (паузы вырезаны) пропорционально числу
звуков, затем границы со знаками препинания притягиваются к найденным паузам.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from script import SEGMENTS  # noqa: E402

SR = 48000
GAP = 0.16          # пауза между сегментами, с
HOP = 0.01          # шаг огибающей, с
VOWELS = set("АЕЁИОУЫЭЮЯ")


def decode(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def envelope_db(a: np.ndarray) -> np.ndarray:
    hop = int(SR * HOP)
    n = len(a) // hop
    fr = a[: n * hop].reshape(n, hop)
    return 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)


def trim(a: np.ndarray, with_offset=False):
    db = envelope_db(a)
    thr = db.max() - 40
    idx = np.where(db > thr)[0]
    s = max(0, int((idx[0] * HOP - 0.02) * SR))
    e = min(len(a), int((idx[-1] * HOP + 0.08) * SR))
    return (a[s:e], s / SR) if with_offset else a[s:e]


def pauses(a: np.ndarray, min_len=0.09) -> list[tuple[float, float]]:
    db = envelope_db(a)
    thr = db.max() - 33
    quiet = db < thr
    out, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * HOP >= min_len and i > 0 and j < len(quiet):
                out.append((i * HOP, j * HOP))
            i = j
        else:
            i += 1
    return out


def parse_caption(text: str):
    words = []
    for tok in text.split():
        w, _, col = tok.partition("|")
        if w in ("—", "-"):
            if words:
                words[-1]["text"] += " —"
            continue
        words.append({"text": w, "color": col or "w"})
    return words


def weight(word: str) -> float:
    letters = [c for c in word.upper() if c.isalpha()]
    v = sum(c in VOWELS for c in letters)
    return 0.35 + v * 1.0 + (len(letters) - v) * 0.45


def punct(word: str) -> int:
    if re.search(r"[.?!…]$|\.\.\.$", word):
        return 3
    if word.endswith("—") or word.endswith(":"):
        return 2
    if word.endswith(","):
        return 1
    return 0


def align_segment(a: np.ndarray, words: list[dict]) -> list[float]:
    dur = len(a) / SR
    ps = pauses(a)
    # ось «времени речи»
    speech = []
    t = 0.0
    for s, e in ps:
        speech.append((t, s))
        t = e
    speech.append((t, dur))
    total = sum(e - s for s, e in speech)

    def sp2real(x):
        acc = 0.0
        for s, e in speech:
            if x <= acc + (e - s) + 1e-9:
                return s + (x - acc)
            acc += e - s
        return dur

    w = np.array([weight(x["text"]) for x in words])
    cum = np.concatenate([[0], np.cumsum(w)]) / w.sum() * total
    starts = [sp2real(c) for c in cum[:-1]]
    # Слова раскладываются по кускам речи между паузами (DP): длина группы слов должна совпасть
    # с длиной её речи (по весу слогов), граница на паузе поощряется знаком препинания,
    # пауза внутри группы штрафуется по длительности.
    chunks = speech                       # [(s, e)] куски речи, между ними паузы ps
    m = len(chunks)
    N = len(words)
    cw = np.concatenate([[0], np.cumsum(w)])
    rate = total / w.sum()
    INF = 1e18

    def grp_cost(a_, b_, j0, j1):
        T = sum(chunks[c][1] - chunks[c][0] for c in range(a_, b_ + 1))
        W = (cw[j1] - cw[j0]) * rate
        c = (T - W) ** 2 / (0.04 + 0.12 * W)
        for kk in range(a_, b_):           # паузы внутри группы
            d = ps[kk][1] - ps[kk][0]
            c += 6.0 * max(0.0, d - 0.1)
        return c

    def bnd(k_, j1):                       # граница группы на паузе k_ после слова j1-1
        p_ = punct(words[j1 - 1]["text"])
        d = ps[k_][1] - ps[k_][0]
        return -0.8 * p_ if p_ else 0.9 + 3.0 * max(0.0, d - 0.15)

    f = [[INF] * (N + 1) for _ in range(m + 1)]
    bk = [[None] * (N + 1) for _ in range(m + 1)]
    f[0][0] = 0.0
    for a_ in range(m):
        for j0 in range(N):
            if f[a_][j0] >= INF:
                continue
            for b_ in range(a_, m):
                for j1 in range(j0 + 1, N + 1):
                    if b_ == m - 1 and j1 != N:
                        continue
                    if b_ < m - 1 and j1 == N:
                        continue
                    c = f[a_][j0] + grp_cost(a_, b_, j0, j1) + (bnd(b_, j1) if b_ < m - 1 else 0.0)
                    if c < f[b_ + 1][j1]:
                        f[b_ + 1][j1] = c
                        bk[b_ + 1][j1] = (a_, j0)
    anchors = {0: speech[0][0]}
    k_, j_ = m, N
    while k_ > 0:
        a_, j0 = bk[k_][j_]
        if j0 > 0:
            anchors[j0] = chunks[a_][0]
        k_, j_ = a_, j0
    anchors[len(words)] = dur
    keys = sorted(anchors)
    out = list(starts)
    for k0, k1 in zip(keys[:-1], keys[1:]):
        t0, t1 = anchors[k0], anchors[k1]
        # внутри якорей — по весам, но по времени речи (паузы внутри не считаем)
        seg_w = w[k0:k1]
        # реальные паузы внутри [t0, t1]
        inner = [(max(s, t0), min(e, t1)) for s, e in ps if e > t0 and s < t1]
        spans, t = [], t0
        for s, e in inner:
            if s > t:
                spans.append((t, s))
            t = max(t, e)
        if t < t1:
            spans.append((t, t1))
        tot = sum(e - s for s, e in spans) or (t1 - t0)
        c = np.concatenate([[0], np.cumsum(seg_w)]) / seg_w.sum() * tot
        for j in range(k0, k1):
            x = c[j - k0]
            acc = 0.0
            for s, e in spans:
                if x <= acc + (e - s) + 1e-9:
                    out[j] = s + (x - acc)
                    break
                acc += e - s
        out[k0] = t0 if k0 < len(words) else out[k0]
    return out


def main():
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    vdir = ROOT / "voice" / HERE.name   # voice/<имя папки проекта>/01.mp3 ...
    track, t = [], 0.0
    words_all, captions, seg_starts = [], [], []
    for si, caps in enumerate(SEGMENTS, 1):
        a, off = trim(decode(vdir / f"{si:02d}.mp3"), with_offset=True)
        words, cap_of = [], []
        for ci, cap in enumerate(caps):
            for wd in parse_caption(cap):
                words.append(wd)
                cap_of.append(len(captions) + ci)
        wj = vdir / f"{si:02d}.words.json"
        st = None
        if wj.exists():   # точные тайминги слов от ElevenLabs (вместе с озвучкой)
            el = json.load(open(wj))["starts"]
            if len(el) == len(words):
                st = [max(0.0, x - off) for x in el]
            else:
                print(f"  сегмент {si}: слов в сценарии {len(words)}, у ElevenLabs {len(el)} — выравниваю сам")
        if st is None:
            st = align_segment(a, words)
        seg_starts.append(t)
        for wd, s, c in zip(words, st, cap_of):
            words_all.append({**wd, "t": round(t + s, 3), "cap": c, "seg": si})
        for ci, cap in enumerate(caps):
            captions.append({"seg": si, "text": cap})
        track.append(a)
        t += len(a) / SR
        track.append(np.zeros(int(GAP * SR), np.float32))
        t += GAP
    voice = np.concatenate(track)
    # нормализация пика
    voice = voice / (np.abs(voice).max() + 1e-9) * 0.89
    import wave
    with wave.open(str(build / "voice.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((voice * 32767).astype(np.int16).tobytes())
    for ci, cap in enumerate(captions):
        ws = [w for w in words_all if w["cap"] == ci]
        cap["t0"] = ws[0]["t"]
    for ci, cap in enumerate(captions):
        cap["t1"] = captions[ci + 1]["t0"] if ci + 1 < len(captions) else round(len(voice) / SR + 0.3, 3)
    json.dump({"duration": round(len(voice) / SR, 3), "seg_starts": [round(x, 3) for x in seg_starts],
               "words": words_all, "captions": captions}, open(build / "words.json", "w"),
              ensure_ascii=False, indent=1)
    print(f"voice {len(voice)/SR:.2f}s, words {len(words_all)}, captions {len(captions)}")
    for c in captions:
        print(f"{c['t0']:6.2f}-{c['t1']:6.2f}  {c['text']}")


if __name__ == "__main__":
    main()
