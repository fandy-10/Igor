"""Озвучка ElevenLabs (единственный платный шаг) + тайминги слов из посимвольного выравнивания.

Кэш: .tts_cache/<hash>.mp3 и .json. Тот же текст тем же голосом второй раз не оплачивается.
Повтор запроса только при явном отказе до генерации (429/503). Если выбранный голос
недоступен ключу (404/400/402 на голосе), берётся первый подходящий голос аккаунта —
такой отказ символы не списывает.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".tts_cache"
MODEL = "eleven_multilingual_v2"
FORMAT = "mp3_44100_128"


def log(msg):
    print(f"[tts] {msg}", flush=True)


class TTSUnavailable(Exception):
    """Ключ не может озвучивать (нет ключа, нет права text_to_speech, неверный ключ)."""


def tokenize(text: str) -> list[str]:
    """Слова с прилипшей пунктуацией; отдельное тире приклеивается к предыдущему слову."""
    toks: list[str] = []
    for raw in text.split():
        if toks and not re.search(r"\w", raw):
            toks[-1] += " " + raw
        else:
            toks.append(raw)
    return toks


def _client():
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        raise TTSUnavailable("Нет ELEVENLABS_API_KEY. В GitHub: Settings -> Secrets and variables -> Actions -> "
                             "New repository secret с именем ELEVENLABS_API_KEY.")
    from elevenlabs.client import ElevenLabs
    return ElevenLabs(api_key=key, timeout=300)


def _fallback_voice(client) -> str | None:
    try:
        res = client.voices.search(page_size=50)
        voices = getattr(res, "voices", None) or []
    except Exception as e:  # noqa: BLE001
        log(f"не удалось получить список голосов: {e}")
        return None
    best = None
    for v in voices:
        labels = {k: str(val).lower() for k, val in (getattr(v, "labels", None) or {}).items()}
        desc = " ".join([str(getattr(v, "name", "")), str(getattr(v, "description", "")), *labels.values()]).lower()
        score = 0
        score += 3 if labels.get("gender") == "male" else 0
        score += 2 if any(w in desc for w in ("deep", "calm", "narrat", "documentary", "low")) else 0
        score += 1 if labels.get("age") in ("middle_aged", "middle-aged", "old") else 0
        if best is None or score > best[0]:
            best = (score, v.voice_id, getattr(v, "name", ""))
    if best:
        log(f"запасной голос: {best[2]} ({best[1]})")
        return best[1]
    return None


def _request(client, text, voice_id, speed, stability):
    from elevenlabs import VoiceSettings
    from elevenlabs.core.api_error import ApiError

    kw = dict(voice_id=voice_id, text=text, model_id=MODEL, output_format=FORMAT,
              voice_settings=VoiceSettings(stability=stability, similarity_boost=0.8, style=0.15,
                                           use_speaker_boost=True, speed=min(1.2, max(0.7, speed))),
              request_options={"max_retries": 0})
    for attempt in range(1, 4):
        try:
            r = client.text_to_speech.convert_with_timestamps(**kw)
            audio = base64.b64decode(r.audio_base_64 or "")
            if not audio:
                raise SystemExit("ElevenLabs вернул пустой звук.")
            return audio, r.alignment
        except ApiError as e:
            if e.status_code in (429, 503) and attempt < 3:
                log(f"HTTP {e.status_code}: запрос не принят, жду {10 * attempt} с")
                time.sleep(10 * attempt)
                continue
            raise


def synthesize(text: str, voice_id: str, out_mp3: Path, speed=1.0, stability=0.5) -> list[dict]:
    """Возвращает [{'w': слово, 's': начало, 'e': конец}] и пишет mp3."""
    key = hashlib.sha256(json.dumps([text, voice_id, MODEL, FORMAT, round(speed, 3), stability]).encode()).hexdigest()[:20]
    CACHE.mkdir(exist_ok=True)
    c_mp3, c_js = CACHE / f"{key}.mp3", CACHE / f"{key}.json"
    if c_mp3.exists() and c_js.exists():
        log(f"озвучка из кэша ({c_mp3.name}), символы не тратятся")
        out_mp3.write_bytes(c_mp3.read_bytes())
        return json.loads(c_js.read_text(encoding="utf-8"))

    from elevenlabs.core.api_error import ApiError

    client = _client()
    log(f"ElevenLabs {MODEL}: {len(text)} символов, голос {voice_id}")
    try:
        audio, al = _request(client, text, voice_id, speed, stability)
    except ApiError as e:
        body = str(e.body).lower()
        if e.status_code == 401:
            raise TTSUnavailable(f"ElevenLabs: ключ не принят (HTTP 401): {e.body}")
        if e.status_code in (400, 402, 403, 404) and "voice" in body:
            log(f"голос {voice_id} недоступен этому ключу (HTTP {e.status_code}): {e.body}")
            fb = _fallback_voice(client)
            if not fb:
                raise SystemExit("Нет доступного голоса. Укажите voice_id из своего аккаунта ElevenLabs.")
            audio, al = _request(client, text, fb, speed, stability)
        else:
            raise SystemExit(f"ElevenLabs отклонил запрос (HTTP {e.status_code}): {e.body}")

    words = words_from_alignment(text, al)
    out_mp3.write_bytes(audio)
    c_mp3.write_bytes(audio)
    c_js.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    old = sorted(CACHE.glob("*.mp3"), key=lambda p: p.stat().st_mtime)[:-6]
    for p in old:
        p.unlink(missing_ok=True)
        p.with_suffix(".json").unlink(missing_ok=True)
    return words


def words_from_alignment(text: str, al) -> list[dict]:
    chars = list(getattr(al, "characters", None) or [])
    st = list(getattr(al, "character_start_times_seconds", None) or [])
    en = list(getattr(al, "character_end_times_seconds", None) or [])
    joined = "".join(chars)
    if joined != text or len(st) != len(chars):
        log("выравнивание не совпало с текстом посимвольно — сопоставляю по буквам")
        # сопоставление по последовательности букв/цифр
        idx = [i for i, c in enumerate(chars) if c.strip()]
        txt_idx = [i for i, c in enumerate(text) if c.strip()]
        mapping = {}
        for a, b in zip(txt_idx, idx):
            mapping[a] = b
        st2, en2 = [], []
        last_s = last_e = 0.0
        for i in range(len(text)):
            if i in mapping:
                last_s, last_e = st[mapping[i]], en[mapping[i]]
            st2.append(last_s)
            en2.append(last_e)
        st, en = st2, en2
    out, pos = [], 0
    for tok in tokenize(text):
        i = text.find(tok, pos)
        j = i + len(tok) - 1
        out.append({"w": tok, "s": float(st[i]), "e": float(en[j])})
        pos = j + 1
    return out


MANUAL = CACHE / "manual"


def manual_voice(episode: str, text: str) -> tuple[Path, list[dict]] | None:
    """Готовая озвучка (сгенерирована в ElevenLabs через коннектор Claude) + пословные тайминги
    из расшифровки: .tts_cache/manual/<episode>.mp3 и <episode>.words.json."""
    mp3, js = MANUAL / f"{episode}.mp3", MANUAL / f"{episode}.words.json"
    if not (mp3.exists() and js.exists()):
        # своя озвучка в репозитории: voice/<episode>.mp3 + neon/episodes/<episode>.words.json
        mp3, js = ROOT / "voice" / f"{episode}.mp3", ROOT / "neon" / "episodes" / f"{episode}.words.json"
    if not (mp3.exists() and js.exists()):
        return None
    data = json.loads(js.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("words") or data.get("transcript", {}).get("words") or []
    log(f"готовая озвучка: {mp3.name}, слов в расшифровке {len(data)}")
    return mp3, align_transcript(text, data)


def _norm(w: str) -> str:
    return re.sub(r"[^0-9a-zа-я]", "", w.lower().replace("ё", "е"))


def align_transcript(text: str, twords: list) -> list[dict]:
    """Слова сценария -> время по расшифровке (difflib; несовпавшие куски делят время по длине)."""
    import difflib

    def g(d, *keys, default=None):
        for k in keys:
            if k in d and d[k] is not None:
                return d[k]
        return default

    tw = []
    for d in twords:
        if g(d, "type", default="word") not in ("word",):
            continue
        w = str(g(d, "text", "word", "w", default=""))
        if not _norm(w):
            continue
        tw.append((_norm(w), float(g(d, "start", "s", default=0)), float(g(d, "end", "e", default=0))))
    toks = tokenize(text)
    a = [_norm(t) for t in toks]
    b = [x[0] for x in tw]
    st = [None] * len(toks)
    en = [None] * len(toks)

    def spread(i1, i2, t0, t1):
        lens = [max(1, len(a[i])) for i in range(i1, i2)]
        tot = sum(lens)
        t = t0
        for i, ln in zip(range(i1, i2), lens):
            d = (t1 - t0) * ln / tot
            st[i], en[i] = t, t + d
            t += d

    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            for k in range(i2 - i1):
                st[i1 + k], en[i1 + k] = tw[j1 + k][1], tw[j1 + k][2]
        elif tag == "replace":
            spread(i1, i2, tw[j1][1], tw[j2 - 1][2])
    # удалённые (нет в расшифровке): между соседями
    i = 0
    while i < len(toks):
        if st[i] is None:
            j = i
            while j < len(toks) and st[j] is None:
                j += 1
            t0 = en[i - 1] if i > 0 else 0.0
            t1 = st[j] if j < len(toks) else t0 + 0.3 * (j - i)
            spread(i, j, t0, max(t0 + 0.05, t1))
            i = j
        else:
            i += 1
    matched = sum(1 for tag, i1, i2, *_ in ops if tag == "equal" for _ in range(i2 - i1))
    log(f"выравнивание по расшифровке: совпало {matched}/{len(toks)} слов")
    return [{"w": t, "s": float(s_), "e": float(e_)} for t, s_, e_ in zip(toks, st, en)]


def estimate(text: str, wps=2.55) -> list[dict]:
    """Без озвучки: тайминги по длине слов (для пробного рендера без трат)."""
    out, t = [], 0.4
    for tok in tokenize(text):
        d = 0.12 + len(re.sub(r"\W", "", tok)) * 0.062
        out.append({"w": tok, "s": t, "e": t + d})
        t += d + (0.42 if re.search(r"[.!?…]$", tok) else 0.18 if re.search(r"[,;:—–-]$", tok) else 0.05)
    return out
