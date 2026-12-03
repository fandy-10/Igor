#!/usr/bin/env python3
"""
Генератор вертикальных видео 9:16 (1080x1920, 30 fps) для Shorts / Reels / TikTok.

Конвейер:
  1. Текст из script.txt.
  2. Озвучка: ElevenLabs (официальный SDK elevenlabs, модель eleven_multilingual_v2,
     mp3_44100_128, ключ в ELEVENLABS_API_KEY) или ваш собственный аудиофайл
     (флаг --audio или любой файл в папке voice/). Это единственный платный шаг:
     текст очищается от лишних пробелов/переносов, озвучка кэшируется, повторы
     только при явном отказе сервера (429/503).
  3. Субтитры subtitles.srt: по посимвольным таймингам ElevenLabs (локально),
     для своей озвучки — по участкам речи через ffmpeg silencedetect.
  4. Фон: картинки/видео из assets/ с плавным приближением и панорамой и
     переходами между ними; если папка пуста, генерируется тёмный градиент.
  5. Крупные субтитры по центру экрана и итоговый файл output/result.mp4.

Нужен ffmpeg (с libass и libx264) в PATH.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# ID голоса ElevenLabs (Voices -> голос -> «Copy voice ID»), например "JBFqnCBsd6RMkjVDRZzb".
# Если None, берётся переменная окружения ELEVENLABS_VOICE_ID; ключ --voice-id сильнее обоих.
ELEVENLABS_VOICE_ID = None

ELEVENLABS_MODEL = "eleven_multilingual_v2"
ELEVENLABS_FORMAT = "mp3_44100_128"
MAX_CHARS_PER_REQUEST = 9500    # лимит модели 10 000 символов на запрос, берём с запасом
TEMP_DIR = ROOT / "temp"         # все промежуточные файлы; удаляется после сборки
CACHE_DIR = ROOT / ".tts_cache"  # готовые озвучки: тот же текст повторно не оплачивается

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
    text = clean_text(path.read_text(encoding="utf-8"))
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
# Озвучка ElevenLabs (единственный платный шаг; всё остальное делается локально)
# --------------------------------------------------------------------------- #
_ZERO_WIDTH = re.compile(r"[​-‏⁠﻿­]")


def clean_text(text: str) -> str:
    """Убирает всё, за что ElevenLabs списал бы символы впустую: невидимые символы,
    лишние пробелы, табы и переносы строк, пробелы перед знаками препинания."""
    text = _ZERO_WIDTH.sub("", text).replace(" ", " ")
    text = " ".join(text.split())
    text = re.sub(r"\s+([,.!?;:…»)])", r"\1", text)
    text = re.sub(r"([«(])\s+", r"\1", text)
    return text.strip()


def elevenlabs_client():
    """Клиент ElevenLabs; ключ из ELEVENLABS_API_KEY. Встроенные повторы SDK отключены."""
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        raise SystemExit(
            "Не задана переменная окружения ELEVENLABS_API_KEY (ключ ElevenLabs).\n"
            "  В GitHub: Settings -> Secrets and variables -> Actions -> New repository secret "
            "с именем ELEVENLABS_API_KEY.\n"
            "  Или положите свою озвучку в voice/ (или --audio), или запустите с --silent."
        )
    from elevenlabs.client import ElevenLabs  # импорт здесь: «своя озвучка» и --silent работают без SDK

    return ElevenLabs(api_key=key, timeout=300)


def split_text(text: str, limit: int = MAX_CHARS_PER_REQUEST) -> list[str]:
    """Делит текст на куски не длиннее limit символов, стараясь резать по концам предложений."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return [text] if text else []

    def pieces(t: str) -> list[str]:
        out: list[str] = []
        for sent in re.findall(r".+?(?:[.!?…]+[»\"')]*(?:\s+|$)|$)", t):
            sent = sent.strip()
            if not sent:
                continue
            if len(sent) <= limit:
                out.append(sent)
                continue
            for clause in re.findall(r".+?(?:[,;:—–]\s+|$)", sent):
                clause = clause.strip()
                if not clause:
                    continue
                while len(clause) > limit:
                    cut = clause.rfind(" ", 0, limit)
                    cut = cut if cut > 0 else limit
                    out.append(clause[:cut].strip())
                    clause = clause[cut:].strip()
                if clause:
                    out.append(clause)
        return out

    chunks: list[str] = []
    cur = ""
    for piece in pieces(text):
        if cur and len(cur) + 1 + len(piece) > limit:
            chunks.append(cur)
            cur = piece
        else:
            cur = f"{cur} {piece}".strip()
    if cur:
        chunks.append(cur)
    return chunks


def elevenlabs_speech(client, text: str, voice_id: str, speed: float):
    """Один запрос к ElevenLabs: (mp3 в байтах, выравнивание по символам или None).

    Повтор только если сервер явно отказал до генерации (429 — лимит одновременных
    запросов, 503 — перегрузка): такие запросы символы не списывают. Ошибки ключа,
    голоса, квоты и таймауты не повторяются, чтобы не платить дважды."""
    import base64
    from elevenlabs import VoiceSettings
    from elevenlabs.core.api_error import ApiError

    kwargs = {"voice_id": voice_id, "text": text, "model_id": ELEVENLABS_MODEL,
              "output_format": ELEVENLABS_FORMAT, "request_options": {"max_retries": 0}}
    if speed and abs(speed - 1.0) > 1e-3:
        kwargs["voice_settings"] = VoiceSettings(speed=min(1.2, max(0.7, speed)))
    for attempt in range(1, 4):
        try:
            resp = client.text_to_speech.convert_with_timestamps(**kwargs)
            audio = base64.b64decode(resp.audio_base_64 or "")
            if not audio:
                raise SystemExit("ElevenLabs вернул пустой звук.")
            return audio, resp.alignment
        except ApiError as e:
            if e.status_code in (429, 503) and attempt < 3:
                wait = 10 * attempt
                log(f"  ElevenLabs: HTTP {e.status_code}, запрос не принят; жду {wait} с и пробую ещё раз")
                time.sleep(wait)
                continue
            raise SystemExit(f"ElevenLabs отклонил запрос (HTTP {e.status_code}): {e.body}\n"
                             "Проверьте ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID и остаток символов.")


def words_from_alignment(chunk: str, alignment) -> list[Word] | None:
    """Тайминги слов из посимвольного выравнивания ElevenLabs (точнее, чем по паузам)."""
    if not alignment:
        return None
    chars = alignment.characters or []
    starts = alignment.character_start_times_seconds or []
    ends = alignment.character_end_times_seconds or []
    if "".join(chars) != chunk or len(starts) != len(chars) or len(ends) != len(chars):
        return None
    words, pos = [], 0
    for tok in tokenize(chunk):
        i = chunk.find(tok, pos)
        if i < 0:
            return None
        j = i + len(tok) - 1
        words.append(Word(tok, float(starts[i]), float(ends[j])))
        pos = j + 1
    return words


def synthesize(text: str, voice_id: str, speed: float, out_mp3: Path) -> list[Word]:
    """Озвучка ElevenLabs + тайминги слов. Результат кэшируется в .tts_cache/:
    при том же тексте, голосе и скорости повторный запуск не тратит символы."""
    key = hashlib.sha256(json.dumps([text, voice_id, ELEVENLABS_MODEL, ELEVENLABS_FORMAT,
                                     round(speed, 3)]).encode()).hexdigest()[:20]
    CACHE_DIR.mkdir(exist_ok=True)
    c_mp3, c_json = CACHE_DIR / f"{key}.mp3", CACHE_DIR / f"{key}.json"
    if c_mp3.exists() and c_json.exists():
        log(f"ElevenLabs: озвучка найдена в кэше ({c_mp3.name}), символы не тратятся")
        shutil.copyfile(c_mp3, out_mp3)
        return [Word(*w) for w in json.loads(c_json.read_text(encoding="utf-8"))]

    client = elevenlabs_client()
    chunks = split_text(text)
    if not chunks:
        raise SystemExit("Текст пустой.")
    log(f"ElevenLabs {ELEVENLABS_MODEL}: {len(text)} символов, запросов: {len(chunks)}")
    parts: list[Path] = []
    aligns = []
    for i, chunk in enumerate(chunks, 1):
        audio, alignment = elevenlabs_speech(client, chunk, voice_id, speed)
        part = out_mp3.with_name(f"{out_mp3.stem}_part{i:02d}.mp3")
        part.write_bytes(audio)
        parts.append(part)
        aligns.append(alignment)
    durs = [media_duration(p) for p in parts]
    if len(parts) == 1:
        shutil.copyfile(parts[0], out_mp3)
    else:
        cmd = ["ffmpeg", "-v", "error", "-y"]
        for p_ in parts:
            cmd += ["-i", str(p_)]
        cmd += ["-filter_complex", f"concat=n={len(parts)}:v=0:a=1[a]", "-map", "[a]",
                "-c:a", "libmp3lame", "-b:a", "128k", str(out_mp3)]
        run(cmd)

    words: list[Word] = []
    t = 0.0
    for chunk, part, dur, alignment in zip(chunks, parts, durs, aligns):
        ws = words_from_alignment(chunk, alignment) or align_to_audio(chunk, part, dur)
        words += [Word(w.text, w.start + t, w.end + t) for w in ws]
        t += dur
    for p_ in parts:
        p_.unlink(missing_ok=True)

    shutil.copyfile(out_mp3, c_mp3)
    c_json.write_text(json.dumps([[w.text, w.start, w.end] for w in words], ensure_ascii=False),
                      encoding="utf-8")
    old = sorted(CACHE_DIR.glob("*.mp3"), key=lambda p: p.stat().st_mtime)[:-5]
    for p_ in old:  # храним только 5 последних озвучек
        p_.unlink(missing_ok=True)
        p_.with_suffix(".json").unlink(missing_ok=True)
    return words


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
    p.add_argument("--audio", type=Path, help="своя озвучка (mp3/wav/m4a/...) вместо ElevenLabs")
    p.add_argument("--voice-dir", type=Path, default=ROOT / "voice",
                   help="если здесь лежит аудиофайл, он используется как озвучка")
    p.add_argument("--silent", action="store_true",
                   help="без озвучки: тишина, субтитры в темпе чтения")
    p.add_argument("--cps", type=float, default=14.0,
                   help="скорость чтения в режиме --silent, символов в секунду")
    p.add_argument("--tts", action="store_true", help="всегда озвучивать через ElevenLabs, игнорируя voice/")
    p.add_argument("--voice-id", default=None, help="ID голоса ElevenLabs (по умолчанию ELEVENLABS_VOICE_ID в начале файла)")
    p.add_argument("--speed", type=float, default=1.0, help="скорость речи, 0.7-1.2 (1.0 = обычная)")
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
    shutil.rmtree(TEMP_DIR, ignore_errors=True)
    TEMP_DIR.mkdir(parents=True)
    try:
        build(args, TEMP_DIR)
    finally:
        shutil.rmtree(TEMP_DIR, ignore_errors=True)  # промежуточные файлы не остаются на диске


def build(args: argparse.Namespace, tmp: Path) -> None:
    """В output/ попадают только result.mp4 и subtitles.srt, всё остальное — в tmp."""
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_mp3 = tmp / "voice.mp3"
    srt_path = out_dir / "subtitles.srt"
    ass_path = tmp / "subtitles.ass"
    result = args.output or out_dir / "result.mp4"

    text = clean_text(args.text) if args.text else read_script(args.script)

    if args.silent:
        if not text:
            raise SystemExit("Текст пустой: заполните script.txt.")
        dur = max(3.0, len(text) / args.cps + 0.3 * len(re.findall(r"[.!?…]", text)))
        audio = tmp / "silence.m4a"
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
        voice_id = (args.voice_id or ELEVENLABS_VOICE_ID
                    or os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or None)
        if not voice_id:
            raise SystemExit("Не задан голос: впишите ELEVENLABS_VOICE_ID в начале make_video.py "
                             "(или переменную окружения ELEVENLABS_VOICE_ID, или --voice-id).")
        log(f"Голос ElevenLabs: {voice_id}")
        words = synthesize(text, voice_id, args.speed, voice_mp3)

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
