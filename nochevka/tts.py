"""
Озвучка реплик мультика nochevka через ElevenLabs (официальный SDK), если нет готовых файлов voice/nochevka/.

- Модель по умолчанию eleven_v3: понимает эмоциональные теги вроде [screaming], [whispers].
  Если аккаунту v3 недоступна, запрос отклоняется без списания символов, и все реплики
  автоматически идут через eleven_multilingual_v2 (теги из текста убираются).
- Формат pcm_24000 (сырой звук): декодер не нужен, доступен на любом тарифе.
- Кэш .tts_cache/nochevka/: та же реплика тем же голосом второй раз не оплачивается.
- Повтор запроса только при 429/503 (сервер не принял запрос), иначе — ошибка.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".tts_cache" / "nochevka"
SR = 48000
FMT, FMT_SR = "pcm_24000", 24000
MODEL_V3 = "eleven_v3"
MODEL_V2 = "eleven_multilingual_v2"

# Голоса из библиотеки ElevenLabs (можно заменить переменными NOCHEVKA_VOICE_N / NOCHEVKA_VOICE_F)
VOICES = {
    "N": "bEB1ivLXp6ETU5XKk49b",   # Я (рассказчик): Alex — Young YouTube & Shorts Narrator, живой, с юмором
    "F": "g1G73EpCIdK4HUyDiLYF",   # Друг: Egor — Young & Energetic, для мультяшных персонажей
}


def log(m: str) -> None:
    print(f"[tts] {m}", flush=True)


def voice_for(role: str) -> str:
    return os.environ.get(f"NOCHEVKA_VOICE_{role}", "").strip() or VOICES[role]


def strip_tags(text: str) -> str:
    return " ".join(re.sub(r"\[[^\]]*\]", " ", text).replace("*", "").split())


def clean(text: str) -> str:
    text = re.sub(r"[​-‏⁠﻿]", "", text).replace("*", "")
    return " ".join(text.split())


def trim(a: np.ndarray, thr: float = 0.01) -> np.ndarray:
    if not len(a):
        return a
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx):
        return a
    pad = int(0.03 * SR)
    return a[max(0, idx[0] - pad): idx[-1] + pad]


class Speaker:
    def __init__(self, model: str = MODEL_V3):
        self.model = model
        self.client = None
        self.chars = 0

    def _client(self):
        if self.client is None:
            key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
            if not key:
                raise SystemExit(
                    "Не задан ELEVENLABS_API_KEY. В GitHub: Settings -> Secrets and variables -> Actions -> "
                    "New repository secret с именем ELEVENLABS_API_KEY. Без озвучки: --silent.")
            from elevenlabs.client import ElevenLabs
            self.client = ElevenLabs(api_key=key, timeout=300)
        return self.client

    def _request(self, text: str, voice: str, model: str) -> bytes:
        from elevenlabs.core.api_error import ApiError
        for attempt in range(1, 4):
            try:
                chunks = self._client().text_to_speech.convert(
                    voice_id=voice, text=text, model_id=model, output_format=FMT,
                    request_options={"max_retries": 0})
                data = b"".join(chunks)
                if not data:
                    raise SystemExit("ElevenLabs вернул пустой звук.")
                self.chars += len(text)
                return data
            except ApiError as e:
                if e.status_code in (429, 503) and attempt < 3:
                    log(f"HTTP {e.status_code}: запрос не принят, жду {10 * attempt} с")
                    time.sleep(10 * attempt)
                    continue
                raise

    def say(self, role: str, text: str) -> np.ndarray:
        from elevenlabs.core.api_error import ApiError
        voice = voice_for(role)
        while True:
            sent = clean(text) if self.model == MODEL_V3 else strip_tags(text)
            key = hashlib.sha256(json.dumps([sent, voice, self.model, FMT]).encode()).hexdigest()[:24]
            path = CACHE / f"{key}.pcm"
            if path.exists():
                log(f"кэш  {role}: {strip_tags(text)[:50]}")
                data = path.read_bytes()
                break
            try:
                log(f"{self.model} {role}: {strip_tags(text)[:50]}")
                data = self._request(sent, voice, self.model)
            except ApiError as e:
                body = str(e.body)
                if self.model == MODEL_V3 and e.status_code in (400, 403, 404, 422):
                    log(f"модель {MODEL_V3} недоступна (HTTP {e.status_code}: {body[:200]}); "
                        f"переключаюсь на {MODEL_V2}")
                    self.model = MODEL_V2
                    continue
                raise SystemExit(f"ElevenLabs отклонил запрос (HTTP {e.status_code}): {body}\n"
                                 "Проверьте ключ, ID голоса и остаток символов.")
            CACHE.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            break
        pcm = np.frombuffer(data[: len(data) // 2 * 2], dtype="<i2").astype(np.float32) / 32768.0
        audio = resample_poly(pcm, SR, FMT_SR).astype(np.float32)
        return trim(audio)
