# Igor: генератор вертикальных видео

Скрипт собирает ролик 9:16 (1080×1920, 30 fps) для Shorts, Reels и TikTok:
текст → озвучка → фон с плавным движением → крупные субтитры по центру → `output/result.mp4`.

## Структура

| Путь | Что это |
|---|---|
| `script.txt` | текст ролика |
| `assets/` | фоновые картинки (`jpg`, `png`, `webp`) и/или видео (`mp4`, `mov`); идут по алфавиту. Если папка пуста, генерируется тёмный градиентный фон |
| `voice/` | своя озвучка (`mp3`, `wav`, `m4a`, `ogg` …). Если тут есть файл, Fish Audio не используется |
| `fonts/` | (необязательно) свои `.ttf`/`.otf` шрифты для субтитров |
| `output/` | результат: `result.mp4`, `voice.mp3`, `subtitles.srt` (в git не попадает) |

## Озвучка: Fish Audio

Используется официальный SDK `fish-audio-sdk` и бесплатная модель `s2.1-pro-free` (кредиты не списываются).
Текст автоматически делится на куски до 450 символов (лимит API: 500 на запрос), куски озвучиваются
по очереди и склеиваются в один `voice.mp3`.

1. Создайте ключ на fish.audio (раздел API) и добавьте его в репозиторий:
   **Settings → Secrets and variables → Actions → New repository secret**, имя `FISH_API_KEY`.
2. Голос: в начале `make_video.py` есть переменная `VOICE_ID` (по умолчанию `None`). Впишите туда ID голоса:
   это последняя часть ссылки `https://fish.audio/m/<ID>`. В Actions по умолчанию читает голос диктора
   `8623fc746f89406ebc201ac1ab9c2e4a` (через переменную окружения `FISH_VOICE_ID`). Порядок выбора:
   `--voice-id` / поле «voice_id» в форме запуска → `VOICE_ID` в файле → `FISH_VOICE_ID` → голос по умолчанию.
3. Локально ключ задаётся так: `export FISH_API_KEY=...` (Windows: `setx FISH_API_KEY ...`).

## Запуск через GitHub Actions (ничего ставить не нужно)

1. Отредактируйте `script.txt`, при желании положите картинки в `assets/` и свою запись в `voice/`, затем закоммитьте.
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
python make_video.py --voice-id 8623fc746f89406ebc201ac1ab9c2e4a --speed 1.1
python make_video.py --audio моя_запись.m4a     # своя озвучка из любого места
python make_video.py --tts                      # Fish Audio, даже если в voice/ есть файл
python make_video.py --uppercase --font-size 100
python make_video.py --preset veryfast          # рендер быстрее, файл крупнее
python make_video.py --silent                   # без озвучки, только субтитры
python make_video.py --help                     # все параметры
```

Голоса ищите на fish.audio/discovery: откройте нужный, скопируйте ID из адреса страницы.

## Своя озвучка

Положите запись в `voice/` (или передайте `--audio`). В `script.txt` должен лежать тот же текст, что звучит
в записи: из него строятся субтитры. Тайминги рассчитываются автоматически по паузам в речи (ffmpeg
`silencedetect`), поэтому лучше записывать чисто, с короткими паузами между предложениями. Если у вас есть
готовый `.srt`, передайте его через `--srt файл.srt`.

`*.mp3` и `*.mp4` в корне игнорируются git'ом, но для `voice/*.mp3`, `assets/*.mp4` и `assets/*.mov`
сделаны исключения, так что эти файлы можно коммитить и рендерить в Actions.

---

# «Последний свет» — 2D-мультсериал (папка `lastlight/`)

Мрачное фэнтези, 9:16, 1080×1920, 30 fps. Солнце умерло 300 лет назад; свет остался только в людях —
искра в груди. Часть 1 «Погасшая» (~1,5 мин): у девочки Яси искра гаснет, а она остаётся жива.
Мир, персонажи и план на 6 частей — в [`lastlight/LORE.md`](lastlight/LORE.md).

Готовые ролики лежат в `renders/`:
- `renders/lastlight_ep01.mp4` — с субтитрами (для Shorts/Reels/TikTok);
- `renders/lastlight_ep01_clean.mp4` — без субтитров;
- `renders/lastlight_ep01_cover.png` — обложка.

Озвучка — ElevenLabs (`voice/lastlight01/01..14.mp3`, голоса Dasha / Deniel / Mr. Mystery, модель eleven_v4).
Всё остальное сделано кодом: рисовка (pycairo), скелетная анимация с ИК ног, мимика и липсинк по громкости
голоса, освещение «картой света» (люди — источники света), блум, погода (пепельный снег, туман, пар изо рта),
вся музыка и шумы синтезированы (numpy/scipy).

| Файл | Что внутри |
|---|---|
| `lastlight/core.py` | контур «от руки», шум, слои кадра, свет, блум, зерно, цветокоррекция |
| `lastlight/rig.py` | поза, повороты 3/4, ИК, цикл ходьбы, моргание, вторичная анимация (шарф, косичка, вихор) |
| `lastlight/yasya.py`, `people.py`, `parts.py` | Яся, отец-стеклодув, Гаситель, горожане, Погасшие |
| `lastlight/bg.py`, `bg2.py`, `fx.py` | мёртвое солнце, панорама Лампады, улица, мастерская, Стена, колокольня, ворота, погода |
| `lastlight/ep01.py`, `timeline.py` | раскадровка части 1 (22 плана) и тайминг реплик |
| `lastlight/audio.py`, `subs.py` | музыка, звуки, сведение; субтитры |
| `lastlight/render.py`, `cover.py` | рендер (кадры в 4 потока), сборка mp4, обложка |

Локальный рендер (нужны Python 3.10+, ffmpeg, шрифты Inter и Liberation):

```bash
pip install -r lastlight/requirements.txt
python lastlight/audio.py                          # звук -> output/lastlight_ep01_audio.wav
python lastlight/render.py --video --mux           # кадры + сборка -> output/lastlight_ep01*.mp4
python lastlight/render.py --stills 2,20,47,86     # контрольные кадры -> output/stills/
python lastlight/cover.py                          # обложка
```

Или в GitHub: **Actions → Render «Последний свет» → Run workflow** (около часа).
