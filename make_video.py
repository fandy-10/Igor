#!/usr/bin/env python3
"""
Генератор вертикальных видео 9:16 (1080x1920, 30 fps) для Shorts / Reels / TikTok.

Конвейер:
  1. Текст из script.txt.
  2. Озвучка: edge-tts (по умолчанию ru-RU-DmitryNeural) или ваш собственный
     аудиофайл (флаг --audio или любой файл в папке voice/).
  3. Субтитры subtitles.srt: тайминги слов от edge-tts, а для своей озвучки
     текст раскладывается по участкам речи, найденным через ffmpeg silencedetect.
  4. Фон: картинки/видео из assets/ с плавным приближением и панорамой и
     переходами между ними; если папка пуста, генерируется тёмный градиент.
  5. Крупные субтитры по центру экрана и итоговый файл output/result.mp4.

Нужен ffmpeg (с libass и libx264) в PATH.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent

WIDTH, HEIGHT, FPS = 1080, 1920, 30
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".opus", ".flac", ".aac"}

TAIL_SECONDS = 0.6        # тишина в конце ролика после озвучки
XFADE_SECONDS = 0.6       # длительность перехода между фонами
MAX_WORDS_PER_CUE = 3     # сколько слов показывать одновременно
MAX_CHARS_PER_CUE = 22


# --------------------------------------------------------------------------- #
# Утилиты
# --------------------------------------------------------------------------- #
def log(msg: str) -> None:
    print(f"[make_video] {msg}", flush=True)


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr[-4000:])
        raise SystemExit(f"Команда завершилась с ошибкой: {' '.join(cmd[:4])} ...")
    return proc


def check_ffmpeg() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            raise SystemExit(f"{tool} не найден. Установите ffmpeg и добавьте его в PATH.")


def media_duration(path: Path) -> float:
    out = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(path),
    ]).stdout
    return float(json.loads(out)["format"]["duration"])


@dataclass
class Word:
    text: str
    start: float  # секунды
    end: float


@dataclass
class Cue:
    start: float
    end: float
    text: str


# --------------------------------------------------------------------------- #
# Текст
# --------------------------------------------------------------------------- #
def read_script(path: Path) -> str:
    if not path.exists():
        raise SystemExit(f"Файл со сценарием не найден: {path}")
    text = " ".join(path.read_text(encoding="utf-8").split())
    return text


def tokenize(text: str) -> list[str]:
    """Слова вместе с прилипшей пунктуацией; отдельные тире приклеиваются к предыдущему слову."""
    tokens: list[str] = []
    for raw in text.split():
        if tokens and not re.search(r"\w", raw):
            tokens[-1] += " " + raw
        else:
            tokens.append(raw)
    return tokens


def norm(word: str) -> str:
    return re.sub(r"[^\w]", "", word.lower()).replace("ё", "е")


def ends_sentence(token: str) -> bool:
    return bool(re.search(r"[.!?…]+[»\"')]*$", token))


def ends_clause(token: str) -> bool:
    return bool(re.search(r"[,;:—–-]+[»\"')]*$", token))


# --------------------------------------------------------------------------- #
# Озвучка edge-tts
# --------------------------------------------------------------------------- #
async def _edge_tts(text: str, voice: str, rate: str, out_mp3: Path,
                    boundary: str) -> list[Word]:
    import edge_tts  # импорт здесь, чтобы режим "своя озвучка" работал и без edge-tts

    proxy = os.environ.get("EDGE_TTS_PROXY") or None
    communicate = edge_tts.Communicate(text, voice, rate=rate, boundary=boundary, proxy=proxy)
    items: list[Word] = []
    with out_mp3.open("wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                start = chunk["offset"] / 1e7          # единицы по 100 нс
                end = start + chunk["duration"] / 1e7
                items.append(Word(chunk["text"], start, end))
    return items


def split_sentences(sentences: list[Word]) -> list[Word]:
    """Разбивает фразы на слова, распределяя время пропорционально длине слов."""
    words: list[Word] = []
    for s in sentences:
        toks = tokenize(s.text)
        weights = [len(norm(t)) + 2 for t in toks]
        total, acc = sum(weights) or 1, 0
        for t, w in zip(toks, weights):
            a = s.start + (s.end - s.start) * acc / total
            acc += w
            words.append(Word(t, a, s.start + (s.end - s.start) * acc / total))
    return words


def synthesize(text: str, voice: str, rate: str, out_mp3: Path) -> list[Word]:
    import time

    attempts = [("WordBoundary", voice)] * 3 + [("SentenceBoundary", voice)] * 3
    fallback = "ru-RU-SvetlanaNeural" if voice != "ru-RU-SvetlanaNeural" else "ru-RU-DmitryNeural"
    attempts += [("SentenceBoundary", fallback)] * 2
    last_err: Exception | None = None
    for i, (boundary, v) in enumerate(attempts, 1):
        log(f"Озвучка edge-tts: голос {v}, {boundary}, попытка {i}/{len(attempts)} ...")
        try:
            items = asyncio.run(_edge_tts(text, v, rate, out_mp3, boundary))
            if out_mp3.stat().st_size == 0:
                raise RuntimeError("пустое аудио")
            if boundary == "SentenceBoundary":
                items = split_sentences(items)
            return restore_punctuation(items, tokenize(text))
        except Exception as e:  # сервис Microsoft иногда обрывает соединение
            last_err = e
            log(f"  не удалось: {type(e).__name__}: {str(e)[:200]}")
            time.sleep(min(5 * i, 20))
    raise SystemExit(f"edge-tts недоступен после всех попыток: {last_err}")


def restore_punctuation(words: list[Word], tokens: list[str]) -> list[Word]:
    """edge-tts отдаёт слова без знаков препинания: подставляем исходные токены из сценария."""
    result: list[Word] = []
    ti = 0
    for w in words:
        target = norm(w.text)
        found = None
        for j in range(ti, min(ti + 6, len(tokens))):
            nt = norm(tokens[j])
            if nt and (nt == target or nt.startswith(target) or target.startswith(nt)):
                found = j
                break
        if found is None:
            result.append(w)
            continue
        ti = found + 1
        result.append(Word(tokens[found], w.start, w.end))
    return result


# --------------------------------------------------------------------------- #
# Своя озвучка: тайминги по паузам в речи
# --------------------------------------------------------------------------- #
def speech_intervals(audio: Path, duration: float) -> list[tuple[float, float]]:
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(audio),
         "-af", "silencedetect=noise=-35dB:d=0.25", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", proc.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", proc.stderr)]
    silences = list(zip(starts, ends + [duration] * (len(starts) - len(ends))))

    intervals, cursor = [], 0.0
    for s, e in silences:
        s = max(0.0, s)
        if s - cursor > 0.05:
            intervals.append((cursor, s))
        cursor = max(cursor, e)
    if duration - cursor > 0.05:
        intervals.append((cursor, duration))
    return intervals or [(0.0, duration)]


def align_to_audio(text: str, audio: Path, duration: float) -> list[Word]:
    """Распределяет слова по участкам речи пропорционально длине слов."""
    tokens = tokenize(text)
    if not tokens:
        return []
    intervals = speech_intervals(audio, duration)
    speech_total = sum(e - s for s, e in intervals)

    weights = [len(norm(t)) + 2 + (3 if ends_sentence(t) else 1 if ends_clause(t) else 0)
               for t in tokens]
    total_w = sum(weights)

    def to_real(t_speech: float) -> float:
        acc = 0.0
        for s, e in intervals:
            length = e - s
            if t_speech <= acc + length:
                return s + (t_speech - acc)
            acc += length
        return intervals[-1][1]

    words, acc_w = [], 0.0
    for tok, w in zip(tokens, weights):
        a = to_real(speech_total * acc_w / total_w)
        acc_w += w
        b = to_real(speech_total * acc_w / total_w)
        words.append(Word(tok, a, b))
    return words


# --------------------------------------------------------------------------- #
# Субтитры
# --------------------------------------------------------------------------- #
def group_words(words: list[Word]) -> list[Cue]:
    cues: list[Cue] = []
    cur: list[Word] = []

    def flush():
        if cur:
            cues.append(Cue(cur[0].start, cur[-1].end, " ".join(w.text for w in cur)))
            cur.clear()

    for i, w in enumerate(words):
        if cur:
            gap = w.start - cur[-1].end
            length = len(" ".join(x.text for x in cur + [w]))
            if gap > 0.35 or len(cur) >= MAX_WORDS_PER_CUE or length > MAX_CHARS_PER_CUE:
                flush()
        cur.append(w)
        if ends_sentence(w.text) or ends_clause(w.text):
            flush()
    flush()

    # Растягиваем субтитр до начала следующего, чтобы текст не мигал.
    for a, b in zip(cues, cues[1:]):
        if b.start - a.end < 0.5:
            a.end = b.start
    for c in cues:
        c.end = max(c.end, c.start + 0.25)
    return cues


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues: list[Cue], path: Path) -> None:
    lines = []
    for i, c in enumerate(cues, 1):
        lines += [str(i), f"{srt_time(c.start)} --> {srt_time(c.end)}", c.text, ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_srt(path: Path) -> list[Cue]:
    cues = []
    blocks = re.split(r"\n\s*\n", path.read_text(encoding="utf-8").strip())

    def t(s: str) -> float:
        h, m, rest = s.strip().replace(".", ",").split(":")
        sec, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000

    for block in blocks:
        lines = [ln for ln in block.splitlines() if ln.strip()]
        idx = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if idx is None:
            continue
        a, b = lines[idx].split("-->")
        cues.append(Cue(t(a), t(b), " ".join(lines[idx + 1:])))
    return cues


def ass_time(t: float) -> str:
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def srt_to_ass(srt: Path, ass: Path, font: str, font_size: int, uppercase: bool) -> None:
    """SRT -> ASS с точным размером кадра 1080x1920 и стилем «как в Shorts»."""
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {WIDTH}
PlayResY: {HEIGHT}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{font},{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,4,5,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for c in parse_srt(srt):
        text = c.text.upper() if uppercase else c.text
        text = text.replace("{", "(").replace("}", ")")
        # Лёгкий «поп»: текст появляется чуть меньше и за 120 мс вырастает до 100%.
        fx = r"{\fad(60,0)\fscx88\fscy88\t(0,120,\fscx100\fscy100)}"
        events.append(
            f"Dialogue: 0,{ass_time(c.start)},{ass_time(c.end)},Main,,0,0,0,,{fx}{text}"
        )
    ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- #
# Фон
# --------------------------------------------------------------------------- #
KEN_BURNS = [
    # (zoom, x, y) — выражения zoompan; P = прогресс 0..1
    ("1+0.18*P", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),            # приближение
    ("1.18-0.18*P", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),         # отдаление
    ("1.15", "(iw-iw/zoom)*P", "ih/2-(ih/zoom/2)"),                  # панорама вправо
    ("1.15", "(iw-iw/zoom)*(1-P)", "ih/2-(ih/zoom/2)"),              # панорама влево
    ("1.05+0.12*P", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*(1-P)"),       # вверх с приближением
]


def collect_assets(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXT | VIDEO_EXT
    )


def background_inputs(assets: list[Path], total: float) -> tuple[list[str], list[str], str]:
    """Возвращает (аргументы -i, части filter_complex, имя выходного потока видео)."""
    W2, H2 = WIDTH * 2, HEIGHT * 2  # двойной размер для плавного zoompan без дрожания
    cover = (f"scale={W2}:{H2}:force_original_aspect_ratio=increase,"
             f"crop={W2}:{H2},setsar=1")

    if not assets:
        args = ["-f", "lavfi", "-i",
                f"gradients=s={WIDTH}x{HEIGHT}:r={FPS}:d={total:.3f}:"
                "c0=0x0b1026:c1=0x3a1352:c2=0x07263d:nb_colors=3:speed=0.008:type=linear"]
        filters = [f"[0:v]vignette=PI/4,noise=alls=5:allf=t,format=yuv420p,setsar=1[bg]"]
        return args, filters, "[bg]"

    n = len(assets)
    xf = XFADE_SECONDS if n > 1 else 0.0
    seg = (total + xf * (n - 1)) / n
    frames = max(1, round(seg * FPS))

    args, filters = [], []
    for i, path in enumerate(assets):
        label = f"[s{i}]"
        if path.suffix.lower() in IMAGE_EXT:
            args += ["-i", str(path)]
            z, x, y = KEN_BURNS[i % len(KEN_BURNS)]
            prog = f"(on/{max(frames - 1, 1)})"
            z, x, y = (e.replace("P", prog) for e in (z, x, y))
            filters.append(
                f"[{i}:v]{cover},zoompan=z='{z}':x='{x}':y='{y}':d={frames}:"
                f"s={WIDTH}x{HEIGHT}:fps={FPS},format=yuv420p,setsar=1{label}"
            )
        else:
            args += ["-stream_loop", "-1", "-t", f"{seg:.3f}", "-i", str(path)]
            filters.append(
                f"[{i}:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
                f"crop={WIDTH}:{HEIGHT},fps={FPS},trim=duration={seg:.3f},"
                f"setpts=PTS-STARTPTS,format=yuv420p,setsar=1{label}"
            )

    current = "[s0]"
    offset = 0.0
    transitions = ["fade", "smoothleft", "fade", "smoothup", "circleopen"]
    for i in range(1, n):
        offset += seg - xf
        out = f"[x{i}]"
        filters.append(
            f"{current}[s{i}]xfade=transition={transitions[i % len(transitions)]}:"
            f"duration={xf}:offset={offset:.3f}{out}"
        )
        current = out
    # Лёгкое затемнение, чтобы белые субтитры читались на любом фоне.
    filters.append(f"{current}eq=brightness=-0.06:saturation=1.05,vignette=PI/5[bg]")
    return args, filters, "[bg]"


def escape_filter_path(path: Path) -> str:
    s = str(path).replace("\\", "/")
    return s.replace(":", r"\:").replace("'", r"\'").replace(",", r"\,")


# --------------------------------------------------------------------------- #
# Сборка
# --------------------------------------------------------------------------- #
def render(audio: Path, ass: Path | None, assets: list[Path], out: Path,
           fonts_dir: Path | None, preset: str, crf: int, silent: bool = False) -> None:
    duration = media_duration(audio)
    total = duration + TAIL_SECONDS
    log(f"Длительность озвучки {duration:.2f} c, ролика {total:.2f} c, фонов: {len(assets) or 'генерируемый'}")
    if total > 60:
        log("Внимание: ролик длиннее 60 секунд.")

    bg_args, filters, bg = background_inputs(assets, total)
    audio_index = len(assets) if assets else 1

    if ass is not None:
        sub = f"subtitles=filename='{escape_filter_path(ass)}'"
        if fonts_dir and fonts_dir.is_dir():
            sub += f":fontsdir='{escape_filter_path(fonts_dir)}'"
        filters.append(f"{bg}{sub},format=yuv420p[v]")
    else:
        filters.append(f"{bg}format=yuv420p[v]")
    filters.append(
        f"[{audio_index}:a]aresample=48000{'' if silent else ',loudnorm=I=-14:TP=-1.5:LRA=11'},"
        f"apad=pad_dur={TAIL_SECONDS}[a]"
    )

    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y",
        *bg_args, "-i", str(audio),
        "-filter_complex", ";".join(filters),
        "-map", "[v]", "-map", "[a]",
        "-t", f"{total:.3f}", "-r", str(FPS),
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        str(out),
    ]
    log("Рендер видео ffmpeg ...")
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        raise SystemExit("ffmpeg не смог собрать видео.")


def find_own_voice(folder: Path) -> Path | None:
    if not folder.is_dir():
        return None
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in AUDIO_EXT)
    return files[0] if files else None


def main() -> None:
    p = argparse.ArgumentParser(description="Вертикальное видео 1080x1920 из текста и картинок.")
    p.add_argument("--script", type=Path, default=ROOT / "script.txt", help="файл с текстом")
    p.add_argument("--text", help="текст напрямую (вместо script.txt)")
    p.add_argument("--assets", type=Path, default=ROOT / "assets", help="папка с фонами")
    p.add_argument("--audio", type=Path, help="своя озвучка (mp3/wav/m4a/...) вместо edge-tts")
    p.add_argument("--voice-dir", type=Path, default=ROOT / "voice",
                   help="если здесь лежит аудиофайл, он используется как озвучка")
    p.add_argument("--silent", action="store_true",
                   help="без озвучки: тишина, субтитры в темпе чтения")
    p.add_argument("--cps", type=float, default=14.0,
                   help="скорость чтения в режиме --silent, символов в секунду")
    p.add_argument("--tts", action="store_true", help="всегда использовать edge-tts, игнорируя voice/")
    p.add_argument("--voice", default="ru-RU-DmitryNeural", help="голос edge-tts")
    p.add_argument("--rate", default="+0%", help="скорость речи edge-tts, напр. +10%% или -5%%")
    p.add_argument("--srt", type=Path, help="готовый .srt (тайминги не генерируются)")
    p.add_argument("--no-subs", action="store_true", help="без субтитров")
    p.add_argument("--font", default="DejaVu Sans", help="шрифт субтитров")
    p.add_argument("--font-size", type=int, default=92)
    p.add_argument("--fonts-dir", type=Path, default=ROOT / "fonts",
                   help="папка со своими .ttf/.otf шрифтами")
    p.add_argument("--uppercase", action="store_true", help="субтитры ЗАГЛАВНЫМИ")
    p.add_argument("--out-dir", type=Path, default=ROOT / "output")
    p.add_argument("--output", type=Path, help="итоговый файл (по умолчанию output/result.mp4)")
    p.add_argument("--preset", default="medium", help="пресет x264 (veryfast — быстрее)")
    p.add_argument("--crf", type=int, default=20)
    args = p.parse_args()

    check_ffmpeg()
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_mp3 = out_dir / "voice.mp3"
    srt_path = out_dir / "subtitles.srt"
    ass_path = out_dir / "subtitles.ass"
    result = args.output or out_dir / "result.mp4"

    text = " ".join(args.text.split()) if args.text else read_script(args.script)

    if args.silent:
        if not text:
            raise SystemExit("Текст пустой: заполните script.txt.")
        dur = max(3.0, len(text) / args.cps + 0.3 * len(re.findall(r"[.!?…]", text)))
        audio = out_dir / "silence.m4a"
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
             "anullsrc=r=48000:cl=stereo", "-t", f"{dur:.3f}", "-c:a", "aac", str(audio)])
        log(f"Режим без озвучки: {dur:.1f} c")
        words = align_to_audio(text, audio, dur)
        own = None
    else:
        own = args.audio or (None if args.tts else find_own_voice(args.voice_dir))
    if args.silent:
        pass
    elif own:
        if not own.exists():
            raise SystemExit(f"Аудиофайл не найден: {own}")
        log(f"Используется своя озвучка: {own}")
        audio = own
        words = align_to_audio(text, audio, media_duration(audio)) if text else []
    else:
        if not text:
            raise SystemExit("Текст пустой: заполните script.txt.")
        audio = voice_mp3
        words = synthesize(text, args.voice, args.rate, voice_mp3)

    ass = None
    if not args.no_subs:
        if args.srt:
            shutil.copyfile(args.srt, srt_path)
        elif words:
            write_srt(group_words(words), srt_path)
        if srt_path.exists() and (args.srt or words):
            srt_to_ass(srt_path, ass_path, args.font, args.font_size, args.uppercase)
            ass = ass_path
            log(f"Субтитры: {srt_path}")

    render(audio, ass, collect_assets(args.assets), result,
           args.fonts_dir, args.preset, args.crf, args.silent)
    log(f"Готово: {result} ({result.stat().st_size / 1e6:.1f} МБ)")


if __name__ == "__main__":
    main()
