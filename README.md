# Igor: генератор вертикальных видео

Скрипт собирает ролик 9:16 (1080×1920, 30 fps) для Shorts, Reels и TikTok:
текст → озвучка → фон с плавным движением → крупные субтитры по центру → `output/result.mp4`.

## Структура

| Путь | Что это |
|---|---|
| `script.txt` | текст ролика |
| `assets/` | фоновые картинки (`jpg`, `png`, `webp`) и/или видео (`mp4`, `mov`); идут по алфавиту. Если папка пуста, генерируется тёмный градиентный фон |
| `voice/` | своя озвучка (`mp3`, `wav`, `m4a`, `ogg` …). Если тут есть файл, ElevenLabs не используется |
| `fonts/` | (необязательно) свои `.ttf`/`.otf` шрифты для субтитров |
| `output/` | результат: `result.mp4`, `subtitles.srt` (в git не попадает) |
| `temp/` | промежуточные файлы сборки; создаётся и удаляется автоматически (в git не попадает) |

## Озвучка: ElevenLabs

Используется официальный SDK `elevenlabs`, модель `eleven_multilingual_v2`, формат `mp3_44100_128`.
Это единственный платный шаг: субтитры, фон, эффекты и рендер делаются локально (Python + ffmpeg).

1. Создайте ключ на elevenlabs.io (Developers → API Keys) и добавьте его в репозиторий:
   **Settings → Secrets and variables → Actions → New repository secret**, имя `ELEVENLABS_API_KEY`.
2. Голос: впишите ID в `ELEVENLABS_VOICE_ID` в начале `make_video.py` (Voices → голос → Copy voice ID).
   Порядок выбора: `--voice-id` / поле «voice_id» в форме запуска → `ELEVENLABS_VOICE_ID` в файле →
   переменная окружения `ELEVENLABS_VOICE_ID`.

Как экономятся символы:
- перед отправкой текст очищается: лишние пробелы, переносы строк, табы и невидимые символы удаляются;
- озвучка кэшируется (`.tts_cache/`, в Actions — через cache): тот же текст с тем же голосом второй раз не оплачивается;
- повтор запроса только при явном отказе сервера до генерации (HTTP 429/503); при ошибках ключа, квоты или таймауте повтора нет;
- субтитры строятся по таймингам из того же ответа, без дополнительных запросов.

## Запуск через GitHub Actions (ничего ставить не нужно)

1. Отредактируйте `script.txt` (или `assets/`) и запушьте в `main` — сборка запустится сама. Или вручную:
2. **Actions → Render vertical video → Run workflow.** Можно сразу вписать текст, ID голоса, скорость речи, включить ЗАГЛАВНЫЕ субтитры.
3. Когда запуск завершится, откройте его и скачайте архив `result-video-N` в блоке **Artifacts**.

## Локальный запуск

Нужны Python 3.9+ и ffmpeg (`sudo apt install ffmpeg`, `brew install ffmpeg` или `winget install ffmpeg`).

```bash
pip install -r requirements.txt
python make_video.py
```

Полезные параметры:

```bash
python make_video.py --text "Короткий текст прямо из командной строки"
python make_video.py --voice-id <ID голоса> --speed 1.1
python make_video.py --audio моя_запись.m4a     # своя озвучка из любого места
python make_video.py --tts                      # ElevenLabs, даже если в voice/ есть файл
python make_video.py --uppercase --font-size 100
python make_video.py --preset veryfast          # рендер быстрее, файл крупнее
python make_video.py --silent                   # без озвучки, только субтитры
python make_video.py --help                     # все параметры
```

## Своя озвучка

Положите запись в `voice/` (или передайте `--audio`). В `script.txt` должен лежать тот же текст, что звучит
в записи: из него строятся субтитры. Тайминги рассчитываются автоматически по паузам в речи (ffmpeg
`silencedetect`), поэтому лучше записывать чисто, с короткими паузами между предложениями. Если у вас есть
готовый `.srt`, передайте его через `--srt файл.srt`.

Аудио и видео git игнорирует везде, кроме исключений: своя озвучка в `voice/` (`mp3`, `wav`, `m4a`, `ogg`, `flac`)
и фоновые видео в `assets/` (`mp4`, `mov`, `webm`) коммитятся и используются в Actions.

## Мультик «Что делать, если обосрался на ночёвке» (`nochevka/`)

Плоский 2D-мультик 9:16 (1080×1920, 30 fps, ~60 с): вся рисовка, анимация, звуки и музыка — кодом
(pycairo + numpy), голос — ElevenLabs. Собирается только в Actions: **Render nochevka cartoon**
(сам при пуше в `nochevka/` или `voice/nochevka/`, либо вручную). Видео — в Artifacts.

- Сценарий, планы и звуки: `nochevka/story.py` (реплики с id `n01`…`n12`, `f01`…`f06`).
- Озвучка: файлы `voice/nochevka/<id>.mp3`. Если файла нет, реплика синтезируется через API
  (нужен `ELEVENLABS_API_KEY` с правом *Text to Speech*), иначе идёт без голоса.
- Голоса: рассказчик — Alex (Young YouTube & Shorts Narrator), друг — Egor (Young & Energetic);
  ID в `nochevka/tts.py`, можно заменить в форме запуска.
