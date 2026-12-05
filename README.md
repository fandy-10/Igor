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

## Android-приложение Animedroch

В папке `animedroch/` лежит Android-приложение каталога аниме (Kotlin + Jetpack Compose, минималистичная тёмная тема).

- **Встроенный каталог** — `app/src/main/assets/catalog.json`: русские названия, жанры, разделы и описания. Постеры при сборке скачивает `tools/fetch_posters.py` (Jikan / MyAnimeList) и кладёт в APK,
  поэтому каталог работает и без интернета. Чтобы добавить тайтл — допишите запись в `catalog.json` (id = ID на MyAnimeList).
- **Онлайн-подборки, поиск и карточки тайтлов** — открытый API [Shikimori](https://shikimori.io/api/doc)
  (`data/ShikimoriApi.kt`): русские названия, описания и жанры, поиск по-русски. ID Shikimori совпадают с MyAnimeList,
  поэтому списки, прогресс и серии AniLibria работают без пересчёта. Если Shikimori недоступен, приложение
  переключается на [Jikan](https://jikan.moe). Ключи не нужны.
- **Подборки на главной:** «Новое в озвучке AniLibria» (`/anime/releases/latest`, все тайтлы сразу с сериями),
  «Сейчас выходит», «Топ за всё время», «Популярное», «Скоро выйдет» (Shikimori).
- **Экраны:** Главная, Каталог, Поиск, Списки (смотрю / в планах / просмотрено / отложено / брошено / любимое), Профиль
  (свой баннер и аватар из галереи, имя, настройки). Порядок кнопок нижнего меню меняется в Профиле
  или долгим нажатием на меню.
- **Плеер и серии.** Сначала используются официальные источники из `app/src/main/assets/episodes.json` (ключ — ID на MyAnimeList):
  - официальный плейлист YouTube (например, каналы Muse Asia, Ani-One Asia):
    `"50265": {"source": "Muse Asia", "playlist": "PL...", "count": 12}`;
  - или список серий: `"episodes": [{"n": 1, "title": "...", "youtube": "https://youtu.be/..."}]`;
  - или прямые ссылки на свои / лицензированные видео (MP4 или HLS `.m3u8`, играет ExoPlayer):
    `"episodes": [{"n": 1, "url": "https://.../ep1.m3u8"}]`.

  Приложение при запуске скачивает свежий `episodes.json` из ветки `main`, так что новые серии появляются без
  обновления APK. Прогресс просмотра, отметки просмотренных серий и «Продолжить просмотр» хранятся на телефоне
  (и в аккаунте, если вход выполнен).
  Плейлисты YouTube могут быть недоступны в некоторых регионах — тогда плеер предложит открыть видео в YouTube.
- **AniLibria (API v1, `anilibria.top/api/v1`).** Если официального источника у тайтла нет, приложение ищет релиз
  на AniLibria (`/app/search/releases`, совпадение по `mal.id`) и берёт серии из `/anime/releases/{id}`:
  HLS-потоки 1080p / 720p / 480p играет ExoPlayer, в плеере есть выбор качества и кнопка «Пропустить опенинг».
  Найденный релиз и список серий кэшируются на телефоне. В интерфейсе такие серии подписаны как неофициальный
  источник (озвучка AniLibria). Код — `data/AniLibria.kt`.
- **AnimeVost (API v1, `api.animevost.org/v1`).** Второй источник озвучки: поиск `POST /search` (совпадение по русскому
  или оригинальному названию и году ±1, у AnimeVost нет ID MyAnimeList), серии `POST /playlist` — MP4 720p / 480p.
  Видео отдаётся по HTTP, поэтому для домена `animetop.info` разрешён cleartext (`res/xml/network_security_config.xml`).
  Код — `data/Animevost.kt`.
- **Переключение озвучки.** Если у тайтла несколько источников, на странице тайтла и в плеере появляется ряд
  «Озвучка»: официальный канал, AniLibria, AnimeVost. Выбор запоминается для каждого тайтла, при переключении плеер
  открывает ту же серию. Ручная привязка релизов — в `episodes.json`: `"5114": {"anilibria": 9528, "animevost": 398}`.
- **Плеер Animedroch** (`ui/VideoPlayer.kt`, ExoPlayer + свои элементы управления): двойной тап слева / справа —
  перемотка (шаг 5–30 с), по центру — пауза; удержание — 2×; свайпы — перемотка, яркость (слева), громкость (справа);
  скорость 0,5–2×, качество, масштаб (вписать / заполнить / растянуть), таймер сна, блокировка экрана,
  пропуск опенинга и эндинга (кнопкой или автоматически, оба отмечены на полосе), список серий прямо в плеере,
  следующая серия с обратным отсчётом,
  «картинка в картинке» (кнопкой или при сворачивании), пауза при уходе в фон и отключении наушников.
  Видео с YouTube по-прежнему играет официальный плеер YouTube.
- **Меню** — круглая кнопка по центру нижней панели: прогресс, аккаунт, настройки плеера, оформление, уведомления,
  о приложении. В Профиле — баннер, аватар, префикс, никнейм, значок, уровень и статистика просмотра.
- **Поиск** — на главном экране (кнопка поиска) и в Каталоге (строка над фильтрами: сначала ищет по каталогу,
  затем показывает результаты онлайн-поиска). Отдельной вкладки поиска больше нет.
- **Уровни, токены, префиксы, достижения** (`data/Game.kt`, `ui/GameUi.kt`). Опыт (XP) начисляется за просмотр:
  1 XP за 30 секунд видео, +30 XP и +5 токенов за досмотренную серию, +100 XP и +20 токенов за тайтл в «Просмотрено».
  За новый уровень — 25 × уровень токенов. Ежедневная награда растёт с серией дней подряд (до 7 дней).
  За токены в «Магазине префиксов» покупаются префиксы перед никнеймом (часть открывается с определённого уровня,
  у дорогих — анимированные огненные, золотые, радужные и «космические» стили, два — только за достижения).
  22 достижения: серии, часы просмотра, досмотренные тайтлы, «любимое», списки, ночной просмотр, марафон,
  серия дней, уровни, аккаунт, первая покупка — за каждое токены. Прогресс хранится в аккаунте
  (`user_data.library.game`), при слиянии побеждает больший опыт, купленное и полученное объединяется.
- **Только онлайн.** Без интернета приложение не загружается: поверх всех экранов показывается «Нет подключения
  к интернету», плеер встаёт на паузу. Как только сеть появляется (Android подтвердил выход в интернет), заглушка
  исчезает сама. Код — `data/NetworkMonitor.kt`, `ui/OfflineScreen.kt`.
- **Аккаунт Animedroch (Supabase).** Профиль → «Войти или создать аккаунт»: регистрация и вход по почте и паролю.
  Никнейм аккаунта уникален (от 5 до 20 символов: буквы, цифры, `_ . -`); при входе через Google приложение
  просит его задать. В аккаунте хранятся списки, «любимое», прогресс просмотра, никнейм и статус — они синхронизируются между телефонами
  (при слиянии побеждает более позднее изменение). Код — `data/Account.kt`, `data/CloudSync.kt`, `ui/AccountScreen.kt`.

  **Настройка сервера (один раз):**
  1. Зарегистрируйтесь на [supabase.com](https://supabase.com) → **New project** (бесплатный план).
  2. **SQL Editor** → выполните:
     ```sql
     create table public.user_data (
       user_id uuid primary key references auth.users on delete cascade default auth.uid(),
       nickname text,
       bio text,
       library jsonb not null default '{}'::jsonb,
       progress jsonb not null default '[]'::jsonb,
       updated_at timestamptz not null default now()
     );
     alter table public.user_data enable row level security;
     -- в новых проектах Supabase права на таблицы, созданные через SQL, не выдаются автоматически
     grant usage on schema public to authenticated;
     grant select, insert, update, delete on table public.user_data to authenticated;
     create policy "own data" on public.user_data for all to authenticated
       using (auth.uid() = user_id) with check (auth.uid() = user_id);

     -- «Удалить аккаунт» в приложении
     create or replace function public.delete_my_account() returns void
       language sql security definer set search_path = '' as $$
       delete from auth.users where id = auth.uid();
     $$;
     revoke execute on function public.delete_my_account() from public, anon;
     grant execute on function public.delete_my_account() to authenticated;

     -- Уникальный никнейм (без учёта регистра) и проверка «свободен ли» до регистрации
     create unique index if not exists user_data_nickname_unique on public.user_data (lower(nickname));
     create or replace function public.nickname_available(name text) returns boolean
       language sql stable security definer set search_path = '' as $fn$
       select not exists (select 1 from public.user_data where lower(nickname) = lower(trim(name)));
     $fn$;
     grant execute on function public.nickname_available(text) to anon, authenticated;

     -- Строка user_data с никнеймом создаётся сразу при регистрации: занятый никнейм не даст
     -- создать второй аккаунт (у входа через Google никнейма нет — приложение попросит его задать)
     create or replace function public.handle_new_user() returns trigger
       language plpgsql security definer set search_path = '' as $fn$
     begin
       insert into public.user_data (user_id, nickname)
       values (new.id, nullif(trim(new.raw_user_meta_data->>'nickname'), ''));
       return new;
     end;
     $fn$;
     drop trigger if exists on_auth_user_created on auth.users;
     create trigger on_auth_user_created after insert on auth.users
       for each row execute function public.handle_new_user();

     -- Значки аккаунтов (например, «Разработчик»): выдаются только из SQL Editor,
     -- приложение может писать лишь свои данные, но не колонку badge
     alter table public.user_data add column if not exists badge text;
     revoke all on public.user_data from anon;
     revoke insert, update on public.user_data from authenticated;
     grant insert (user_id, nickname, bio, library, progress, updated_at) on public.user_data to authenticated;
     grant update (user_id, nickname, bio, library, progress, updated_at) on public.user_data to authenticated;
     ```
     Выдать значок: `update public.user_data set badge = 'developer' where user_id = '<uuid из Authentication → Users>';`
  3. **Project Settings → API**: скопируйте **Project URL** и ключ **anon public**.
  4. В GitHub: репозиторий → **Settings → Secrets and variables → Actions → New repository secret** —
     `SUPABASE_URL` (Project URL) и `SUPABASE_ANON_KEY` (anon public). Запустите **Build Animedroch APK** заново.
  5. По желанию: **Authentication → Sign In / Providers → Email → Confirm email**. Если включено, после регистрации
     приходит письмо со ссылкой, и войти можно только после перехода по ней; если выключено — вход сразу.

  6. Вход через Google (кнопка «Войти через Google»): в Google Cloud Console → Google Auth Platform создайте
     OAuth client типа **Web application** с Authorized redirect URI
     `https://<project>.supabase.co/auth/v1/callback`; Client ID и Client Secret вставьте в Supabase →
     **Authentication → Sign In / Providers → Google**; в **Authentication → URL Configuration → Redirect URLs**
     добавьте `animedroch://auth` и поставьте его же в **Site URL** (иначе после входа браузер уйдёт на
     `localhost:3000`). Приложение открывает вход в браузере (OAuth + PKCE) и получает сессию
     по возврату на `animedroch://auth`.

  anon key публичный по замыслу Supabase: каждый пользователь видит и меняет только свою строку (политика RLS выше).
  Пароль в приложении не хранится — только токены сессии.

APK собирается в GitHub Actions (**Build Animedroch APK**) при любом пуше в `animedroch/`, либо вручную.
Готовый файл — в релизе **animedroch-latest** (Releases → `Animedroch.apk`) и в Artifacts запуска.
APK подписан debug-ключом сборки: при обновлении может понадобиться удалить старую версию.
