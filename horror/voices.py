"""
Озвучка по ролям несколькими бесплатными движками с автоматическим запасным вариантом.

Движки:
  fish   — Fish Audio (fish-audio-sdk, бесплатная модель s2.1-pro-free, ключ FISH_API_KEY).
           Текст длиннее 450 символов делится на куски и склеивается (код общий с make_video.py).
           Голос: ID с fish.audio или "auto" — подбор из популярных русских голосов
           (выбор пишется в лог и закрепляется в кэше моделей).
  silero — нейросеть Silero TTS v4 (офлайн, CPU, нужен torch); голоса aidar, baya, kseniya, xenia, eugene
  piper  — Piper TTS (офлайн, onnx); ru_RU-irina/denis/dmitri/ruslan
  silent — заглушка: тишина расчётной длины (для предпросмотра без сети)

Для каждой роли задан список кандидатов: первый сработавший закрепляется за ролью,
чтобы голос персонажа не менялся посреди ролика.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
CACHE = Path(os.environ.get("TTS_CACHE", Path(__file__).resolve().parent.parent / "output" / "tts_cache"))
MODELS = Path(os.environ.get("TTS_MODELS", Path.home() / ".cache" / "horror_tts"))


def log(m):
    print(f"[voices] {m}", flush=True)


def plain(text: str) -> str:
    """Текст для синтеза: без разметки *красных слов* и лишних символов."""
    t = text.replace("*", "")
    t = t.replace("—", ",").replace("–", ",").replace("«", "").replace("»", "")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def read_wav(path: Path) -> np.ndarray:
    """Любой аудиофайл -> mono float32 48 кГц (через ffmpeg)."""
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).copy()


def write_wav(path: Path, a: np.ndarray, sr=SR):
    a = np.clip(a, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


def trim_silence(a: np.ndarray, thr=0.01, pad=0.04) -> np.ndarray:
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0:
        return a
    s = max(0, idx[0] - int(pad * SR))
    e = min(len(a), idx[-1] + int(pad * SR))
    return a[s:e]


# --------------------------------------------------------------------------- #
# Движки
# --------------------------------------------------------------------------- #
class Engine:
    name = "base"
    ok = True

    def synth(self, text: str, voice: dict, out: Path) -> bool:
        raise NotImplementedError


class SileroEngine(Engine):
    name = "silero"
    URLS = ["https://models.silero.ai/models/tts/ru/v4_ru.pt"]

    def __init__(self):
        self.model = None
        self.ok = True

    def _load(self):
        if self.model is not None:
            return
        import torch  # noqa
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        MODELS.mkdir(parents=True, exist_ok=True)
        path = MODELS / "silero_v4_ru.pt"
        if not path.exists() or path.stat().st_size < 1_000_000:
            for url in self.URLS:
                try:
                    log(f"Скачиваю модель Silero: {url}")
                    torch.hub.download_url_to_file(url, str(path), progress=False)
                    break
                except Exception as e:  # noqa
                    log(f"  не удалось: {e}")
        self.model = torch.package.PackageImporter(str(path)).load_pickle("tts_models", "model")
        self.model.to(torch.device("cpu"))

    def synth(self, text, voice, out):
        try:
            self._load()
            audio = self.model.apply_tts(text=plain(text), speaker=voice["voice"], sample_rate=48000,
                                         put_accent=True, put_yo=True)
            write_wav(out, audio.numpy().astype(np.float32))
            return True
        except Exception as e:
            log(f"silero/{voice.get('voice')}: {type(e).__name__}: {str(e)[:200]}")
            self.ok = False
            return False


class FishEngine(Engine):
    """Fish Audio. Запросы, деление на куски и повторы — из make_video.py."""
    name = "fish"

    def __init__(self):
        self.client = None
        self.used: set[str] = set()
        self.pins_file = MODELS / "fish_voices.json"

    @staticmethod
    def _mv():
        root = str(Path(__file__).resolve().parent.parent)
        if root not in sys.path:
            sys.path.insert(0, root)
        import make_video
        return make_video

    def _pins(self) -> dict:
        try:
            return json.loads(self.pins_file.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def resolve(self, voice: dict) -> str | None:
        vid = voice.get("voice")
        if vid and vid != "auto":
            self.used.add(vid)
            return vid
        if voice.get("_id"):
            return voice["_id"]
        spec = json.dumps({k: voice.get(k) for k in ("tags", "title", "slot", "exclude_tags", "prefer_tags")},
                          sort_keys=True, ensure_ascii=False)
        pins = self._pins()
        pin = pins.get(spec)
        if pin and pin["id"] not in self.used:
            chosen = pin
        else:
            chosen = None
            for tags in (voice.get("tags"), None):
                kw = dict(language="ru", page_size=40, sort_by="task_count")
                if tags:
                    kw["tags"] = tags
                if voice.get("title"):
                    kw["title"] = voice["title"]
                try:
                    items = self.client.voices.list(**kw).items
                except Exception as e:
                    log(f"Fish: не удалось получить список голосов: {e}")
                    items = []
                bad = set(voice.get("exclude_tags", []))
                ok = [v for v in items if v.type == "tts" and v.id not in self.used
                      and str(getattr(v.state, "value", v.state)) in ("trained", "ready")
                      and not bad & set(v.tags)]
                prefer = voice.get("prefer_tags", [])
                ok.sort(key=lambda v: -len(set(prefer) & set(v.tags)))          # стабильно: внутри — по популярности
                log(f"Fish: поиск голоса {kw}: найдено {len(items)}, подходит {len(ok)}")
                for v in ok[:5]:
                    log(f"    кандидат «{v.title}» {v.id} теги={list(v.tags)[:6]} использований={v.task_count}")
                if ok:
                    v = ok[0]
                    chosen = {"id": v.id, "title": v.title, "tags": list(v.tags)[:8]}
                    break
            if not chosen:
                return None
            pins[spec] = chosen
            MODELS.mkdir(parents=True, exist_ok=True)
            self.pins_file.write_text(json.dumps(pins, ensure_ascii=False, indent=1), encoding="utf-8")
        self.used.add(chosen["id"])
        voice["_id"], voice["_title"] = chosen["id"], chosen["title"]
        log(f"Fish: голос «{chosen['title']}» ({chosen['id']}), теги {chosen.get('tags')}. "
            f"Другой голос можно задать переменной FISH_VOICE_<РОЛЬ>")
        return chosen["id"]

    def describe(self, voice: dict) -> str:
        vid = voice.get("_id") or voice.get("voice")
        return f"fish:{voice.get('_title', '')} {vid}".replace(": ", ":")

    def synth(self, text, voice, out):
        try:
            mv = self._mv()
            if self.client is None:
                self.client = mv.fish_client()
            vid = self.resolve(voice)
            if vid is None:
                log("Fish: подходящий голос не найден")
                return False
            mp3 = out.with_suffix(".mp3")
            mv.fish_audio_file(plain(text), vid, voice.get("speed", 1.0), mp3, self.client)
            write_wav(out, read_wav(mp3))
            mp3.unlink(missing_ok=True)
            return True
        except (Exception, SystemExit) as e:    # fish_* завершаются SystemExit при отказе
            log(f"fish/{voice.get('voice')}: {type(e).__name__}: {str(e)[:300]}")
            self.ok = False                      # в этом запуске больше не пытаемся
            return False


class PiperEngine(Engine):
    name = "piper"
    BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/{spk}/{q}/ru_RU-{spk}-{q}.onnx"

    def _model(self, spk, q="medium"):
        MODELS.mkdir(parents=True, exist_ok=True)
        onnx = MODELS / f"ru_RU-{spk}-{q}.onnx"
        if not onnx.exists():
            import urllib.request
            url = self.BASE.format(spk=spk, q=q)
            log(f"Скачиваю голос Piper: {url}")
            urllib.request.urlretrieve(url, onnx)
            urllib.request.urlretrieve(url + ".json", str(onnx) + ".json")
        return onnx

    def synth(self, text, voice, out):
        try:
            onnx = self._model(voice["voice"], voice.get("quality", "medium"))
            args = [sys.executable, "-m", "piper", "-m", str(onnx), "-f", str(out)]
            if voice.get("length_scale"):
                args += ["--length-scale", str(voice["length_scale"])]
            p = subprocess.run(args, input=plain(text), text=True, capture_output=True, timeout=300)
            if p.returncode != 0 or not out.exists():
                log(f"piper: {p.stderr[-300:]}")
                return False
            return True
        except Exception as e:
            log(f"piper/{voice.get('voice')}: {type(e).__name__}: {str(e)[:200]}")
            self.ok = False
            return False


class SilentEngine(Engine):
    name = "silent"

    def synth(self, text, voice, out):
        n = len(plain(text))
        dur = 0.35 + n / voice.get("cps", 14.5)
        # «псевдоречь» для липсинка: огибающая по слогам, почти неслышная
        t = np.arange(int(dur * SR)) / SR
        env = (0.5 + 0.5 * np.sin(2 * np.pi * 4.2 * t)) * 0.004
        write_wav(out, (env * np.sin(2 * np.pi * 180 * t)).astype(np.float32))
        return True


ENGINES = {"fish": FishEngine(), "silero": SileroEngine(), "piper": PiperEngine(), "silent": SilentEngine()}


# --------------------------------------------------------------------------- #
# Обработка голоса по ролям (ffmpeg)
# --------------------------------------------------------------------------- #
def postprocess(src: Path, dst: Path, chain: str | None):
    a = ["ffmpeg", "-v", "error", "-y", "-i", str(src)]
    if chain:
        a += ["-af", chain]
    a += ["-ac", "1", "-ar", str(SR), str(dst)]
    subprocess.run(a, check=True)


class Cast:
    """Распределение голосов по ролям с закреплением первого сработавшего кандидата."""

    def __init__(self, roles: dict, only_engine: str | None = None, work: Path = CACHE):
        self.roles = roles
        self.only = only_engine
        self.locked: dict[str, dict] = {}
        self.work = work
        self.work.mkdir(parents=True, exist_ok=True)
        self.report: dict[str, str] = {}

    def candidates(self, role):
        src = self.roles[role].get("same_as")
        if src:
            if src not in self.locked:
                return self.roles[src]["voices"]     # те же объекты: авто-выбор голоса будет общим
            base = self.locked[src]
            return [base] + [c for c in self.roles[src]["voices"] if c is not base]
        cands = self.roles[role]["voices"]
        if self.only:
            cands = [c for c in cands if c["engine"] == self.only] or [{"engine": self.only, "voice": "-"}]
        if role in self.locked:
            return [self.locked[role]] + [c for c in cands if c != self.locked[role]]
        return cands

    def line(self, role: str, text: str, idx: int) -> np.ndarray:
        for cand in self.candidates(role):
            eng = ENGINES[cand["engine"]]
            if not eng.ok:
                continue
            if cand["engine"] == "fish" and ENGINES["fish"].client is not None:
                ENGINES["fish"].resolve(cand)
            key = hashlib.md5(json.dumps([{k: v for k, v in cand.items() if k != "_title"}, plain(text),
                                          self.roles[role].get("fx")], sort_keys=True,
                                         ensure_ascii=False).encode()).hexdigest()[:16]
            raw = self.work / f"{key}_raw.wav"
            fin = self.work / f"{key}.wav"
            if not fin.exists():
                if not raw.exists() and not eng.synth(text, cand, raw):
                    continue
                postprocess(raw, fin, self.roles[role].get("fx"))
            self.locked[role] = cand
            self.report[role] = getattr(eng, "describe", lambda c: f"{c['engine']}:{c['voice']}")(cand)
            a = read_wav(fin)
            return trim_silence(a) if cand["engine"] != "silent" else a
        raise RuntimeError(f"Ни один голос не сработал для роли {role}")
