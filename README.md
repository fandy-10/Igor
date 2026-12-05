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
- **Каталог** — онлайн-лента Shikimori (запасной — Jikan) с бесконечной подгрузкой: сортировки «Популярные / Лучшие /
  Онгоинги / Новые / Анонсы», 23 жанра, поиск; встроенный каталог остался как подборки редакции (★). Код — `ui/CatalogScreen.kt`.
- **Постеры.** У части тайтлов REST API Shikimori отдаёт заглушку вместо обложки — тогда постеры берутся из GraphQL
  Shikimori (`poster.originalUrl`) одним запросом на страницу, а если картинка всё равно не загрузилась — с MyAnimeList
  (Jikan). Найденная ссылка кэшируется. Код — `data/PosterResolver.kt`, `AnimePoster` в `ui/Components.kt`.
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
  Видео отдаётся по HTTP и перенаправляется на зеркала, поэтому HTTP разрешён для видеопотоков
  (`res/xml/network_security_config.xml`), а ExoPlayer принимает редиректы http ↔ https.
  Код — `data/Animevost.kt`.
- **Переключение озвучки.** Если у тайтла несколько источников, на странице тайтла и в плеере появляется ряд
  «Озвучка»: официальный канал, AniLibria, AnimeVost. Выбор запоминается для каждого тайтла, при переключении плеер
  открывает ту же серию. Ручная привязка релизов — в `episodes.json`: `"5114": {"anilibria": 9528, "animevost": 398}`.
- **Плеер Animedroch** (`ui/VideoPlayer.kt`, ExoPlayer + свои элементы управления): двойной тап слева / справа —
  перемотка (шаг 5–30 с), по центру — пауза; удержание — 2×; свайпы — перемотка, яркость (слева), громкость (справа);
  скорость 0,5–2×, качество, масштаб (вписать / заполнить / растянуть), таймер сна, блокировка экрана,
  пропуск опенинга и эндинга (кнопкой или автоматически, оба отмечены на полосе), список серий прямо в плеере,
  следующая серия с обратным отсчётом, смена озвучки прямо в плеере (настройки → «Озвучка»), таймер просмотра
  в верхней панели (а при таймере сна — сколько осталось),
  «картинка в картинке» (кнопкой или при сворачивании), пауза при уходе в фон и отключении наушников.
  Видео с YouTube по-прежнему играет официальный плеер YouTube.
- **Меню** — круглая кнопка по центру нижней панели: прогресс (уровни, лавка, достижения, друзья, награда дня),
  аккаунты (редактирование профиля, смена и добавление аккаунтов), плеер, оформление, уведомления, о приложении.
- **Профиль** (компактный) — невысокий баннер, аватарка сбоку от ника (фото, GIF или видео до 50 МБ), рамка,
  @юзернейм и значок уровня, статус «В сети» / «Был(а) … назад», титул, PREMIUM, серия дней, «Смотрит сейчас»,
  статистика одной строкой (часы, серии, досмотрено, награды), «Продолжить», плитки «Друзья / Награды / Лавка /
  Поделиться», списки одной полосой, «Любимое» 1…10 маленькими постерами.
  При прокрутке шапка размывается (haze), потянуть вниз — обновить. Чужие профили выглядят так же.
  Без аккаунта статистика не показывается. Код — `ui/ProfileScreen.kt`.
- **Любимое** — до 10 тайтлов, места по порядку добавления (№1 — первый). Видно в профиле и другим.
- **Только с аккаунтом:** просмотр серий (трейлеры — без входа), аватарка и баннер, уровни, монетки и достижения.
- **Поиск** — на главном экране и в Каталоге. Находит тайтл с опечатками, в неправильной раскладке
  («yfhenj» → «Наруто») и транслитом; онлайн при пустом результате пробует исправленные варианты запроса.
  Введённый текст сохраняется между запусками, есть «Недавние». Код — `data/Search.kt`.
- **Уровни, монетки, титулы, достижения** (`data/Game.kt`, `ui/GameUi.kt`, `ui/LevelUi.kt`). Опыт — только за
  реальное время воспроизведения: 1 XP за 30 секунд (перемотка не считается). Серия засчитывается (+30 XP,
  5 монеток, счётчик «серий» в статистике) только по таймеру — не меньше 15 минут реального просмотра
  (у коротких серий — 90% длины), один раз за серию. Списки опыт не дают.
  Уровней 50 («пасс»): за каждый — 20 × уровень монеток, на каждом 5-м — подарок и бонус. Значок уровня меняется
  каждые 10 уровней: железо → бронза → серебро → золото → рубин → космос (форма, цвет, перелив, вращающееся кольцо,
  искры, корона на 50-м). Экран уровней «Путь отаку»: карточка прогресса, полоса ступеней Железо → Космос и вертикальный путь по 50 уровням
  с группами по ступеням, подарками и тем, что открывается в лавке.
  Титулы: в лавке — только скромные (одноцветные), яркие переливающиеся — за сложные достижения
  («Марафонец» — 12 серий за день, «Верный» — 30 дней подряд, «Живу в аниме» — 500 серий, «Бессмертный» — 1000)
  и за 30 / 40 / 50 уровни («Сёгун», «Легенда», «Ками»). Прогресс хранится в аккаунте (`user_data.library.game`);
  пока данные аккаунта не скачаны, приложение ничего не отправляет, поэтому статистика не теряется при перезаходе.
- **Друзья** — поиск профилей по нику, @юзернейму или ID, заявки (принять / отклонить), «в сети» и что смотрит друг,
  чужой профиль. Код — `data/Social.kt`, `ui/FriendsScreen.kt`.
- **Уведомления** — колокольчик на главной и в профиле, пункт в Меню: заявки в друзья (принять прямо из списка),
  принятые заявки, новые уровни, достижения, награды. Пока приложение открыто, раз в минуту отмечаемся «в сети»
  и раз в две минуты проверяем заявки. Код — `data/Notifications.kt`, `ui/NotificationsScreen.kt`.
- **Плеер: ошибка загрузки** — свой HTTP-источник ExoPlayer (User-Agent, редиректы между http и https, длинные
  таймауты, 6 повторов сегмента). Если видео всё равно не грузится, приложение заново запрашивает список серий озвучки
  (ссылки в кэше могли устареть) и открывает ту же серию со свежей ссылкой, затем пробует другое качество; только потом
  показывает ошибку. При открытии плеера серии озвучек обновляются в фоне. При смене озвучки открывается та же серия,
  а если её нет — ближайшая по номеру. Кнопки «Открыть во внешнем плеере» больше нет.
- **Плеер: внешний вид** — серии плиткой с прогрессом, панель «предыдущая / во весь экран / следующая», озвучка и
  качество в одной карточке, тонкая полоска прогресса поверх видео, когда панель скрыта.
- **Общий чат** — Меню → «Общий чат» или кнопка на главной. Сообщения до 500 символов, обновление раз в 4 секунды,
  долгим нажатием своё сообщение можно удалить (разработчику — любое), не чаще одного сообщения в 3 секунды и 15 в минуту.
  Код — `data/Chat.kt`, `ui/ChatScreen.kt`.
- **Telegram-канал и премиум** — Меню → «Telegram-канал»: подписаться на [@animedrochk](https://t.me/animedrochk) и
  забрать титул «Ящик пандоры» и 10 дней премиума (один раз на аккаунт). Проверить подписку без Telegram-бота нельзя,
  поэтому награда выдаётся по нажатию «Я подписался». Премиум: опыт за просмотр ×1,5, награда дня ×2, значок PREMIUM в
  профиле и в чате. Код — `data/Perks.kt`, `ui/PerksUi.kt`.
- **Особые титулы** — «Олд» первым 100 зарегистрированным, «Дедушка» первым 1000 (номер регистрации считает сервер
  по дате создания аккаунта). Плюс 17 новых достижений и 6 новых титулов за них.
- **Обновления** — при запуске приложение смотрит описание релиза `animedroch-latest` («Версия 5.5 (код 19)», пишет
  сборка) и, если вышла версия новее, показывает окно и уведомление со ссылкой на Telegram-канал. Код — `data/Updates.kt`.
- **Публичный профиль** — кнопка «Поделиться» отправляет ID и ссылку `animedroch://u/<ID>`; по ссылке профиль
  открывается в приложении, в том числе без входа (как и поиск профилей).
- **Только онлайн.** Без интернета приложение не загружается: поверх всех экранов показывается «Нет подключения
  к интернету», плеер встаёт на паузу. Короткие пропадания сети (например, при возврате в приложение) заглушку
  не вызывают. «Назад» на главном экране сворачивает приложение, поэтому при возврате ничего не загружается заново.
  Код — `data/NetworkMonitor.kt`, `ui/OfflineScreen.kt`.
- **Аккаунт Animedroch (Supabase).** Регистрация: почта, юзернейм (уникальный логин: латиница, цифры, `_ .`, 5–20 символов,
  не меняется) и пароль; ник выдаётся случайный и меняется в профиле не чаще раза в 7 дней. Вход — по почте или
  юзернейму, либо через Google (тогда приложение попросит придумать юзернейм). Можно сохранить несколько аккаунтов
  и переключаться между ними без пароля. В аккаунте хранятся списки, прогресс, уровни, монетки, предметы, профиль и друзья;
  при смене аккаунта или выходе данные прежнего аккаунта убираются с телефона.
  Код — `data/Account.kt`, `data/CloudSync.kt`, `ui/AccountScreen.kt`.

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

     **Обновление 5.3** (юзернейм и ник, аватарки и баннеры в облаке, поиск профилей, друзья, вход по юзернейму) —
     выполните в **SQL Editor** (скрипт можно запускать повторно):
     ```sql
     -- Юзернейм (уникальный логин) и ник (не уникален, меняется раз в 7 дней)
     alter table public.user_data add column if not exists username text;
     alter table public.user_data add column if not exists nickname_changed_at timestamptz;
     alter table public.user_data add column if not exists avatar_url text;
     alter table public.user_data add column if not exists banner_url text;
     alter table public.user_data add column if not exists level int not null default 1;
     alter table public.user_data add column if not exists title text;
     alter table public.user_data add column if not exists frame text;
     alter table public.user_data add column if not exists public_id bigint generated by default as identity;
     create unique index if not exists user_data_public_id_unique on public.user_data (public_id);
     update public.user_data set username = nickname where username is null and nickname is not null;
     drop index if exists public.user_data_nickname_unique;
     create unique index if not exists user_data_username_unique on public.user_data (lower(username));
     drop function if exists public.nickname_available(text);
     create or replace function public.username_available(name text) returns boolean
       language sql stable security definer set search_path = '' as $fn$
       select not exists (select 1 from public.user_data where lower(username) = lower(trim(name)));
     $fn$;
     grant execute on function public.username_available(text) to anon, authenticated;

     create or replace function public.handle_new_user() returns trigger
       language plpgsql security definer set search_path = '' as $fn$
     begin
       insert into public.user_data (user_id, username, nickname)
       values (new.id, nullif(trim(new.raw_user_meta_data->>'username'), ''), nullif(trim(new.raw_user_meta_data->>'nickname'), ''));
       return new;
     end;
     $fn$;

     -- Юзернейм задаётся один раз; ник — раз в 7 дней (первая смена случайного ника — сразу)
     create or replace function public.user_data_guard() returns trigger
       language plpgsql set search_path = '' as $fn$
     begin
       if old.username is not null and new.username is distinct from old.username then
         raise exception 'username_locked';
       end if;
       if new.nickname is distinct from old.nickname then
         if old.nickname is not null and old.nickname_changed_at is not null
            and old.nickname_changed_at > now() - interval '7 days' then
           raise exception 'nickname_cooldown';
         end if;
         new.nickname_changed_at := case when old.nickname is null then old.nickname_changed_at else now() end;
       else
         new.nickname_changed_at := old.nickname_changed_at;
       end if;
       return new;
     end;
     $fn$;
     drop trigger if exists user_data_guard on public.user_data;
     create trigger user_data_guard before update on public.user_data
       for each row execute function public.user_data_guard();

     revoke insert, update on public.user_data from authenticated;
     grant insert (user_id, username, nickname, bio, library, progress, updated_at, avatar_url, banner_url, level, title, frame)
       on public.user_data to authenticated;
     grant update (user_id, username, nickname, bio, library, progress, updated_at, avatar_url, banner_url, level, title, frame)
       on public.user_data to authenticated;

     -- Вход по юзернейму: почта отдаётся только при верном пароле, не больше 10 ошибок за 15 минут
     create table if not exists public.login_failures (login text not null, at timestamptz not null default now());
     alter table public.login_failures enable row level security;
     revoke all on public.login_failures from anon, authenticated;
     create or replace function public.login_email(login text, password text) returns text
       language plpgsql security definer set search_path = '' as $fn$
     declare
       l text := lower(trim(login));
       e text;
       pw text;
     begin
       if (select count(*) from public.login_failures f where f.login = l and f.at > now() - interval '15 minutes') >= 10 then
         raise exception 'too_many_attempts';
       end if;
       select u.email, u.encrypted_password into e, pw
         from public.user_data d join auth.users u on u.id = d.user_id
         where lower(d.username) = l;
       if e is null or coalesce(pw, '') = '' or pw <> extensions.crypt(password, pw) then
         insert into public.login_failures (login) values (l);
         return null;
       end if;
       return e;
     end;
     $fn$;
     revoke execute on function public.login_email(text, text) from public;
     grant execute on function public.login_email(text, text) to anon, authenticated;

     -- Поиск профилей по нику, @юзернейму или ID и публичный профиль
     drop function if exists public.search_profiles(text);
     create or replace function public.search_profiles(q text)
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge
       from public.user_data d
       where d.username is not null and (
         d.public_id = case when ltrim(trim(q), '#') ~ '^[0-9]{1,15}$' then ltrim(trim(q), '#')::bigint end
         or starts_with(lower(d.username), lower(ltrim(trim(q), '@')))
         or position(lower(trim(q)) in lower(coalesce(d.nickname, ''))) > 0
       )
       order by (lower(d.username) = lower(ltrim(trim(q), '@'))) desc, d.level desc
       limit 30;
     $fn$;
     drop function if exists public.profile_by_id(uuid);
     create or replace function public.profile_by_id(uid uuid)
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge
       from public.user_data d where d.user_id = uid;
     $fn$;
     revoke execute on function public.search_profiles(text) from public, anon;
     revoke execute on function public.profile_by_id(uuid) from public, anon;
     grant execute on function public.search_profiles(text) to authenticated;
     grant execute on function public.profile_by_id(uuid) to authenticated;

     -- Друзья: заявка (accepted = false) → принять (accepted = true)
     create table if not exists public.friends (
       user_id uuid not null references auth.users on delete cascade default auth.uid(),
       friend_id uuid not null references auth.users on delete cascade,
       accepted boolean not null default false,
       created_at timestamptz not null default now(),
       primary key (user_id, friend_id),
       check (user_id <> friend_id)
     );
     alter table public.friends enable row level security;
     revoke all on public.friends from anon;
     grant select, insert, delete on public.friends to authenticated;
     grant update (accepted) on public.friends to authenticated;
     drop policy if exists "friends read" on public.friends;
     drop policy if exists "friends request" on public.friends;
     drop policy if exists "friends accept" on public.friends;
     drop policy if exists "friends remove" on public.friends;
     create policy "friends read" on public.friends for select to authenticated using (auth.uid() in (user_id, friend_id));
     create policy "friends request" on public.friends for insert to authenticated with check (auth.uid() = user_id and not accepted);
     create policy "friends accept" on public.friends for update to authenticated using (auth.uid() = friend_id) with check (auth.uid() = friend_id);
     create policy "friends remove" on public.friends for delete to authenticated using (auth.uid() in (user_id, friend_id));
     drop function if exists public.my_friends();
     create or replace function public.my_friends()
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text, status text)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge,
              case when f.accepted then 'friend' when f.user_id = auth.uid() then 'outgoing' else 'incoming' end
       from public.friends f
       join public.user_data d on d.user_id = case when f.user_id = auth.uid() then f.friend_id else f.user_id end
       where auth.uid() in (f.user_id, f.friend_id);
     $fn$;
     revoke execute on function public.my_friends() from public, anon;
     grant execute on function public.my_friends() to authenticated;

     -- Хранилище аватарок и баннеров (фото, GIF, видео до 50 МБ): каждый пишет только в свою папку
     insert into storage.buckets (id, name, public, file_size_limit)
       values ('media', 'media', true, 52428800)
       on conflict (id) do update set public = true, file_size_limit = 52428800;
     drop policy if exists "media own read" on storage.objects;
     drop policy if exists "media own insert" on storage.objects;
     drop policy if exists "media own update" on storage.objects;
     drop policy if exists "media own delete" on storage.objects;
     create policy "media own read" on storage.objects for select to authenticated
       using (bucket_id = 'media' and (storage.foldername(name))[1] = auth.uid()::text);
     create policy "media own insert" on storage.objects for insert to authenticated
       with check (bucket_id = 'media' and (storage.foldername(name))[1] = auth.uid()::text);
     create policy "media own update" on storage.objects for update to authenticated
       using (bucket_id = 'media' and (storage.foldername(name))[1] = auth.uid()::text);
     create policy "media own delete" on storage.objects for delete to authenticated
       using (bucket_id = 'media' and (storage.foldername(name))[1] = auth.uid()::text);
     ```

     **Обновление 5.4** («в сети», «смотрит сейчас», статистика профиля, дата регистрации, уведомления о принятых
     заявках) — выполните в **SQL Editor** после блока 5.3 (скрипт можно запускать повторно):
     ```sql
     alter table public.user_data add column if not exists last_seen timestamptz;
     alter table public.user_data add column if not exists watching jsonb;
     alter table public.user_data add column if not exists stats jsonb;
     grant insert (stats) on public.user_data to authenticated;
     grant update (stats) on public.user_data to authenticated;

     -- Правки из SQL Editor (без пользователя) проверку юзернейма и ника не проходят
     create or replace function public.user_data_guard() returns trigger
       language plpgsql set search_path = '' as $fn$
     begin
       if auth.uid() is null then
         return new;
       end if;
       if old.username is not null and new.username is distinct from old.username then
         raise exception 'username_locked';
       end if;
       if new.nickname is distinct from old.nickname then
         if old.nickname is not null and old.nickname_changed_at is not null
            and old.nickname_changed_at > now() - interval '7 days' then
           raise exception 'nickname_cooldown';
         end if;
         new.nickname_changed_at := case when old.nickname is null then old.nickname_changed_at else now() end;
       else
         new.nickname_changed_at := old.nickname_changed_at;
       end if;
       return new;
     end;
     $fn$;

     -- «В сети»: время ставит сервер; «смотрит сейчас» — что открыто в плеере
     create or replace function public.touch_presence(w jsonb default null) returns void
       language sql security definer set search_path = '' as $fn$
       update public.user_data set last_seen = now(), watching = w where user_id = auth.uid();
     $fn$;
     revoke execute on function public.touch_presence(jsonb) from public, anon;
     grant execute on function public.touch_presence(jsonb) to authenticated;

     -- Когда заявку приняли (для уведомлений)
     alter table public.friends add column if not exists accepted_at timestamptz;
     create or replace function public.friends_accept_time() returns trigger
       language plpgsql set search_path = '' as $fn$
     begin
       if new.accepted and not old.accepted then
         new.accepted_at := now();
       end if;
       return new;
     end;
     $fn$;
     drop trigger if exists friends_accept_time on public.friends;
     create trigger friends_accept_time before update on public.friends
       for each row execute function public.friends_accept_time();

     -- Профили: + в сети, был(а), смотрит, статистика, дата регистрации
     drop function if exists public.search_profiles(text);
     create or replace function public.search_profiles(q text)
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text,
                      online boolean, last_seen timestamptz, watching jsonb, stats jsonb, joined timestamptz)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge,
              coalesce(d.last_seen > now() - interval '3 minutes', false), d.last_seen,
              case when d.last_seen > now() - interval '3 minutes' then d.watching end, d.stats, u.created_at
       from public.user_data d join auth.users u on u.id = d.user_id
       where d.username is not null and (
         d.public_id = case when ltrim(trim(q), '#') ~ '^[0-9]{1,15}$' then ltrim(trim(q), '#')::bigint end
         or starts_with(lower(d.username), lower(ltrim(trim(q), '@')))
         or position(lower(trim(q)) in lower(coalesce(d.nickname, ''))) > 0
       )
       order by (lower(d.username) = lower(ltrim(trim(q), '@'))) desc, d.level desc
       limit 30;
     $fn$;
     drop function if exists public.profile_by_id(uuid);
     create or replace function public.profile_by_id(uid uuid)
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text,
                      online boolean, last_seen timestamptz, watching jsonb, stats jsonb, joined timestamptz)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge,
              coalesce(d.last_seen > now() - interval '3 minutes', false), d.last_seen,
              case when d.last_seen > now() - interval '3 minutes' then d.watching end, d.stats, u.created_at
       from public.user_data d join auth.users u on u.id = d.user_id
       where d.user_id = uid;
     $fn$;
     revoke execute on function public.search_profiles(text) from public, anon;
     revoke execute on function public.profile_by_id(uuid) from public, anon;
     grant execute on function public.search_profiles(text) to authenticated;
     grant execute on function public.profile_by_id(uuid) to authenticated;

     drop function if exists public.my_friends();
     create or replace function public.my_friends()
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text, status text,
                      online boolean, last_seen timestamptz, watching jsonb, stats jsonb, joined timestamptz,
                      since timestamptz, i_requested boolean)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge,
              case when f.accepted then 'friend' when f.user_id = auth.uid() then 'outgoing' else 'incoming' end,
              coalesce(d.last_seen > now() - interval '3 minutes', false), d.last_seen,
              case when d.last_seen > now() - interval '3 minutes' then d.watching end, d.stats, u.created_at,
              case when f.accepted then coalesce(f.accepted_at, f.created_at) else f.created_at end,
              f.user_id = auth.uid()
       from public.friends f
       join public.user_data d on d.user_id = case when f.user_id = auth.uid() then f.friend_id else f.user_id end
       join auth.users u on u.id = d.user_id
       where auth.uid() in (f.user_id, f.friend_id);
     $fn$;
     revoke execute on function public.my_friends() from public, anon;
     grant execute on function public.my_friends() to authenticated;
     ```

     **Обновление 5.5** (общий чат, премиум и награда за Telegram-канал, титулы «Олд» / «Дедушка», публичные профили) —
     выполните в **SQL Editor** после блока 5.4 (скрипт можно запускать повторно):
     ```sql
     -- Привилегии: премиум и награда за канал. Пишутся только функциями ниже
     create table if not exists public.user_perks (
       user_id uuid primary key references auth.users on delete cascade,
       premium_until timestamptz,
       tg_claimed_at timestamptz
     );
     alter table public.user_perks enable row level security;

     create or replace function public.my_perks() returns jsonb
       language sql stable security definer set search_path = '' as $fn$
       select jsonb_build_object(
         'rank', (select count(*) from auth.users u
                  where u.created_at <= (select created_at from auth.users where id = auth.uid())),
         'premium_until', p.premium_until,
         'tg_claimed', p.tg_claimed_at is not null)
       from (select 1) x left join public.user_perks p on p.user_id = auth.uid()
       where auth.uid() is not null;
     $fn$;

     create or replace function public.claim_tg_reward() returns jsonb
       language plpgsql security definer set search_path = '' as $fn$
     begin
       if auth.uid() is null then
         raise exception 'not_authenticated';
       end if;
       insert into public.user_perks (user_id) values (auth.uid()) on conflict (user_id) do nothing;
       update public.user_perks
          set tg_claimed_at = now(),
              premium_until = greatest(coalesce(premium_until, now()), now()) + interval '10 days'
        where user_id = auth.uid() and tg_claimed_at is null;
       return public.my_perks();
     end;
     $fn$;
     revoke execute on function public.my_perks() from public, anon;
     revoke execute on function public.claim_tg_reward() from public, anon;
     grant execute on function public.my_perks() to authenticated;
     grant execute on function public.claim_tg_reward() to authenticated;

     -- Общий чат
     create table if not exists public.chat_messages (
       id bigint generated always as identity primary key,
       user_id uuid not null default auth.uid() references auth.users on delete cascade,
       body text not null check (char_length(body) between 1 and 500),
       created_at timestamptz not null default now()
     );
     create index if not exists chat_messages_user_time on public.chat_messages (user_id, created_at desc);
     alter table public.chat_messages enable row level security;
     revoke all on public.chat_messages from anon, authenticated;
     grant select, delete on public.chat_messages to authenticated;
     grant insert (body) on public.chat_messages to authenticated;
     drop policy if exists "chat read" on public.chat_messages;
     drop policy if exists "chat write" on public.chat_messages;
     drop policy if exists "chat delete" on public.chat_messages;
     create policy "chat read" on public.chat_messages for select to authenticated using (true);
     create policy "chat write" on public.chat_messages for insert to authenticated with check (user_id = auth.uid());
     create policy "chat delete" on public.chat_messages for delete to authenticated using (
       user_id = auth.uid()
       or exists (select 1 from public.user_data d where d.user_id = auth.uid() and d.badge = 'developer'));

     -- Не чаще одного сообщения в 3 секунды и 15 в минуту
     create or replace function public.chat_guard() returns trigger
       language plpgsql security definer set search_path = '' as $fn$
     begin
       new.user_id := auth.uid();
       new.created_at := now();
       new.body := btrim(new.body);
       if exists (select 1 from public.chat_messages m
                  where m.user_id = new.user_id and m.created_at > now() - interval '3 seconds') then
         raise exception 'chat_rate';
       end if;
       if (select count(*) from public.chat_messages m
           where m.user_id = new.user_id and m.created_at > now() - interval '1 minute') >= 15 then
         raise exception 'chat_rate';
       end if;
       return new;
     end;
     $fn$;
     drop trigger if exists chat_guard on public.chat_messages;
     create trigger chat_guard before insert on public.chat_messages
       for each row execute function public.chat_guard();

     -- Лента чата с данными авторов: последние 50, либо новые после after_id, либо старые до before_id
     create or replace function public.chat_feed(after_id bigint default null, before_id bigint default null)
       returns table (id bigint, user_id uuid, body text, created_at timestamptz, public_id bigint, username text,
                      nickname text, avatar_url text, level int, title text, frame text, badge text, premium boolean)
       language sql stable security definer set search_path = '' as $fn$
       select x.* from (
         select m.id, m.user_id, m.body, m.created_at, d.public_id, d.username, d.nickname, d.avatar_url,
                d.level, d.title, d.frame, d.badge, coalesce(p.premium_until > now(), false)
         from public.chat_messages m
         left join public.user_data d on d.user_id = m.user_id
         left join public.user_perks p on p.user_id = m.user_id
         where (after_id is null or m.id > after_id) and (before_id is null or m.id < before_id)
         order by case when after_id is null then -m.id else m.id end
         limit case when after_id is null then 50 else 200 end
       ) x order by x.id;
     $fn$;
     revoke execute on function public.chat_feed(bigint, bigint) from public, anon;
     grant execute on function public.chat_feed(bigint, bigint) to authenticated;

     -- Профили: + премиум; смотреть и искать можно и без входа (ссылка animedroch://u/ID)
     drop function if exists public.search_profiles(text);
     create or replace function public.search_profiles(q text)
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text,
                      online boolean, last_seen timestamptz, watching jsonb, stats jsonb, joined timestamptz,
                      premium boolean)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge,
              coalesce(d.last_seen > now() - interval '3 minutes', false), d.last_seen,
              case when d.last_seen > now() - interval '3 minutes' then d.watching end, d.stats, u.created_at,
              coalesce(p.premium_until > now(), false)
       from public.user_data d join auth.users u on u.id = d.user_id
       left join public.user_perks p on p.user_id = d.user_id
       where d.username is not null and (
         d.public_id = case when ltrim(trim(q), '#') ~ '^[0-9]{1,15}$' then ltrim(trim(q), '#')::bigint end
         or starts_with(lower(d.username), lower(ltrim(trim(q), '@')))
         or position(lower(trim(q)) in lower(coalesce(d.nickname, ''))) > 0
       )
       order by (lower(d.username) = lower(ltrim(trim(q), '@'))) desc, d.level desc
       limit 30;
     $fn$;
     drop function if exists public.profile_by_id(uuid);
     create or replace function public.profile_by_id(uid uuid)
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text,
                      online boolean, last_seen timestamptz, watching jsonb, stats jsonb, joined timestamptz,
                      premium boolean)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge,
              coalesce(d.last_seen > now() - interval '3 minutes', false), d.last_seen,
              case when d.last_seen > now() - interval '3 minutes' then d.watching end, d.stats, u.created_at,
              coalesce(p.premium_until > now(), false)
       from public.user_data d join auth.users u on u.id = d.user_id
       left join public.user_perks p on p.user_id = d.user_id
       where d.user_id = uid;
     $fn$;
     revoke execute on function public.search_profiles(text) from public;
     revoke execute on function public.profile_by_id(uuid) from public;
     grant execute on function public.search_profiles(text) to anon, authenticated;
     grant execute on function public.profile_by_id(uuid) to anon, authenticated;

     drop function if exists public.my_friends();
     create or replace function public.my_friends()
       returns table (user_id uuid, public_id bigint, username text, nickname text, avatar_url text, banner_url text,
                      bio text, level int, title text, frame text, badge text, status text,
                      online boolean, last_seen timestamptz, watching jsonb, stats jsonb, joined timestamptz,
                      since timestamptz, i_requested boolean, premium boolean)
       language sql stable security definer set search_path = '' as $fn$
       select d.user_id, d.public_id, d.username, d.nickname, d.avatar_url, d.banner_url, d.bio, d.level, d.title, d.frame, d.badge,
              case when f.accepted then 'friend' when f.user_id = auth.uid() then 'outgoing' else 'incoming' end,
              coalesce(d.last_seen > now() - interval '3 minutes', false), d.last_seen,
              case when d.last_seen > now() - interval '3 minutes' then d.watching end, d.stats, u.created_at,
              case when f.accepted then coalesce(f.accepted_at, f.created_at) else f.created_at end,
              f.user_id = auth.uid(),
              coalesce(p.premium_until > now(), false)
       from public.friends f
       join public.user_data d on d.user_id = case when f.user_id = auth.uid() then f.friend_id else f.user_id end
       join auth.users u on u.id = d.user_id
       left join public.user_perks p on p.user_id = d.user_id
       where auth.uid() in (f.user_id, f.friend_id);
     $fn$;
     revoke execute on function public.my_friends() from public, anon;
     grant execute on function public.my_friends() to authenticated;
     ```

     **Обновление 5.6** (реакции и ответы в общем чате, личные сообщения, подборки аниме, титул «В запое») —
     выполните в **SQL Editor** после блока 5.5 (скрипт можно запускать повторно):
     ```sql
     -- === Обновление 5.6 ===

     -- Реакции и ответы в общем чате
     alter table public.chat_messages add column if not exists reply_to bigint references public.chat_messages(id) on delete set null;
     grant insert (body, reply_to) on public.chat_messages to authenticated;

     create table if not exists public.chat_reactions (
       message_id bigint not null references public.chat_messages(id) on delete cascade,
       user_id uuid not null default auth.uid() references auth.users on delete cascade,
       emoji text not null check (char_length(emoji) between 1 and 8),
       created_at timestamptz not null default now(),
       primary key (message_id, user_id, emoji)
     );
     alter table public.chat_reactions enable row level security;
     revoke all on public.chat_reactions from anon, authenticated;
     grant select, delete on public.chat_reactions to authenticated;
     grant insert (message_id, emoji) on public.chat_reactions to authenticated;
     drop policy if exists "react read" on public.chat_reactions;
     drop policy if exists "react write" on public.chat_reactions;
     drop policy if exists "react delete" on public.chat_reactions;
     create policy "react read" on public.chat_reactions for select to authenticated using (true);
     create policy "react write" on public.chat_reactions for insert to authenticated with check (user_id = auth.uid());
     create policy "react delete" on public.chat_reactions for delete to authenticated using (user_id = auth.uid());

     -- Реакции одного сообщения: [{emoji, count, mine}]
     create or replace function public.chat_reactions_of(p_message bigint)
       returns jsonb language sql stable security definer set search_path = '' as $fn$
       select coalesce(jsonb_agg(jsonb_build_object('emoji', r.emoji, 'count', r.cnt, 'mine', r.mine) order by r.cnt desc), '[]'::jsonb)
       from (select emoji, count(*)::int cnt, bool_or(user_id = auth.uid()) mine
             from public.chat_reactions where message_id = p_message group by emoji) r;
     $fn$;

     -- Поставить/снять реакцию, вернуть актуальные реакции сообщения
     create or replace function public.chat_react(p_message bigint, p_emoji text)
       returns jsonb language plpgsql security definer set search_path = '' as $fn$
     begin
       if auth.uid() is null then raise exception 'not_authenticated'; end if;
       if char_length(btrim(p_emoji)) not between 1 and 8 then raise exception 'bad_emoji'; end if;
       if not exists (select 1 from public.chat_messages where id = p_message) then raise exception 'no_message'; end if;
       if exists (select 1 from public.chat_reactions where message_id = p_message and user_id = auth.uid() and emoji = p_emoji) then
         delete from public.chat_reactions where message_id = p_message and user_id = auth.uid() and emoji = p_emoji;
       else
         insert into public.chat_reactions (message_id, user_id, emoji) values (p_message, auth.uid(), p_emoji);
       end if;
       return public.chat_reactions_of(p_message);
     end;
     $fn$;
     revoke execute on function public.chat_react(bigint, text) from public, anon;
     grant execute on function public.chat_react(bigint, text) to authenticated;

     -- Лента чата: + ответ (reply_to / reply_author / reply_body) и реакции
     drop function if exists public.chat_feed(bigint, bigint);
     create or replace function public.chat_feed(after_id bigint default null, before_id bigint default null)
       returns table (id bigint, user_id uuid, body text, created_at timestamptz, public_id bigint, username text,
                      nickname text, avatar_url text, level int, title text, frame text, badge text, premium boolean,
                      reply_to bigint, reply_author text, reply_body text, reactions jsonb)
       language sql stable security definer set search_path = '' as $fn$
       select x.* from (
         select m.id, m.user_id, m.body, m.created_at, d.public_id, d.username, d.nickname, d.avatar_url,
                d.level, d.title, d.frame, d.badge, coalesce(p.premium_until > now(), false),
                m.reply_to, coalesce(rd.nickname, '@' || rd.username), left(rm.body, 120),
                public.chat_reactions_of(m.id)
         from public.chat_messages m
         left join public.user_data d on d.user_id = m.user_id
         left join public.user_perks p on p.user_id = m.user_id
         left join public.chat_messages rm on rm.id = m.reply_to
         left join public.user_data rd on rd.user_id = rm.user_id
         where (after_id is null or m.id > after_id) and (before_id is null or m.id < before_id)
         order by case when after_id is null then -m.id else m.id end
         limit case when after_id is null then 50 else 200 end
       ) x order by x.id;
     $fn$;
     revoke execute on function public.chat_feed(bigint, bigint) from public, anon;
     grant execute on function public.chat_feed(bigint, bigint) to authenticated;

     -- Личные сообщения
     create table if not exists public.dm_messages (
       id bigint generated always as identity primary key,
       sender uuid not null default auth.uid() references auth.users on delete cascade,
       recipient uuid not null references auth.users on delete cascade,
       body text not null check (char_length(body) between 1 and 1000),
       created_at timestamptz not null default now(),
       read_at timestamptz,
       check (sender <> recipient)
     );
     create index if not exists dm_pair_id on public.dm_messages (least(sender, recipient), greatest(sender, recipient), id);
     create index if not exists dm_unread on public.dm_messages (recipient, sender) where read_at is null;
     alter table public.dm_messages enable row level security;
     revoke all on public.dm_messages from anon, authenticated;
     grant select on public.dm_messages to authenticated;
     grant insert (recipient, body) on public.dm_messages to authenticated;
     drop policy if exists "dm read" on public.dm_messages;
     drop policy if exists "dm write" on public.dm_messages;
     create policy "dm read" on public.dm_messages for select to authenticated using (auth.uid() in (sender, recipient));
     create policy "dm write" on public.dm_messages for insert to authenticated with check (sender = auth.uid() and recipient <> auth.uid());

     -- Проставляем отправителя и время, лёгкий лимит против спама
     create or replace function public.dm_guard() returns trigger
       language plpgsql security definer set search_path = '' as $fn$
     begin
       new.sender := auth.uid();
       new.created_at := now();
       new.read_at := null;
       new.body := btrim(new.body);
       if new.recipient is null or new.recipient = new.sender then raise exception 'dm_bad_recipient'; end if;
       if not exists (select 1 from public.user_data where user_id = new.recipient) then raise exception 'dm_bad_recipient'; end if;
       if (select count(*) from public.dm_messages m where m.sender = new.sender and m.created_at > now() - interval '1 minute') >= 30 then
         raise exception 'dm_rate';
       end if;
       return new;
     end;
     $fn$;
     drop trigger if exists dm_guard on public.dm_messages;
     create trigger dm_guard before insert on public.dm_messages for each row execute function public.dm_guard();

     -- Список диалогов: по последнему сообщению с каждым собеседником + число непрочитанных
     create or replace function public.dm_threads()
       returns table (peer_id uuid, public_id bigint, username text, nickname text, avatar_url text, level int,
                      title text, frame text, badge text, premium boolean,
                      last_body text, last_time timestamptz, last_mine boolean, unread int)
       language sql stable security definer set search_path = '' as $fn$
       with mine as (
         select m.*, case when m.sender = auth.uid() then m.recipient else m.sender end as peer
         from public.dm_messages m where auth.uid() in (m.sender, m.recipient)
       ), last as (
         select distinct on (peer) peer, body, created_at, sender from mine order by peer, id desc
       )
       select l.peer, d.public_id, d.username, d.nickname, d.avatar_url, d.level, d.title, d.frame, d.badge,
              coalesce(p.premium_until > now(), false),
              l.body, l.created_at, l.sender = auth.uid(),
              (select count(*)::int from public.dm_messages u where u.recipient = auth.uid() and u.sender = l.peer and u.read_at is null)
       from last l
       left join public.user_data d on d.user_id = l.peer
       left join public.user_perks p on p.user_id = l.peer
       order by l.created_at desc;
     $fn$;

     -- Переписка с собеседником (пагинация как в чате)
     create or replace function public.dm_feed(p_peer uuid, after_id bigint default null, before_id bigint default null)
       returns table (id bigint, sender_id uuid, body text, created_at timestamptz)
       language sql stable security definer set search_path = '' as $fn$
       select x.* from (
         select m.id, m.sender, m.body, m.created_at
         from public.dm_messages m
         where ((m.sender = auth.uid() and m.recipient = p_peer) or (m.sender = p_peer and m.recipient = auth.uid()))
           and (after_id is null or m.id > after_id) and (before_id is null or m.id < before_id)
         order by case when after_id is null then -m.id else m.id end
         limit case when after_id is null then 50 else 200 end
       ) x order by x.id;
     $fn$;

     -- Отметить сообщения собеседника прочитанными
     create or replace function public.dm_read(p_peer uuid) returns void
       language sql security definer set search_path = '' as $fn$
       update public.dm_messages set read_at = now()
       where recipient = auth.uid() and sender = p_peer and read_at is null;
     $fn$;
     revoke execute on function public.dm_threads() from public, anon;
     revoke execute on function public.dm_feed(uuid, bigint, bigint) from public, anon;
     revoke execute on function public.dm_read(uuid) from public, anon;
     grant execute on function public.dm_threads() to authenticated;
     grant execute on function public.dm_feed(uuid, bigint, bigint) to authenticated;
     grant execute on function public.dm_read(uuid) to authenticated;

     -- my_perks: + особые именные титулы (specials) из колонки user_perks.special_titles
     alter table public.user_perks add column if not exists special_titles text[];
     create or replace function public.my_perks() returns jsonb
       language sql stable security definer set search_path = '' as $fn$
       select jsonb_build_object(
         'rank', (select count(*) from auth.users u
                  where u.created_at <= (select created_at from auth.users where id = auth.uid())),
         'premium_until', p.premium_until,
         'tg_claimed', p.tg_claimed_at is not null,
         'specials', to_jsonb(coalesce(p.special_titles, '{}'::text[])))
       from (select 1) x left join public.user_perks p on p.user_id = auth.uid()
       where auth.uid() is not null;
     $fn$;
     grant execute on function public.my_perks() to authenticated;
     ```

     Подборки аниме хранятся в аккаунте вместе со списками (поле `library`), отдельный SQL не нужен.

     Особый титул выдаётся вручную: в **SQL Editor** добавьте нужный код титула (например `drunk` —
     «В запое») в `special_titles` нужного аккаунта. Код аккаунта берётся по e-mail; саму команду
     с адресом выполняйте только в SQL Editor, в репозиторий её не коммитим.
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

## Сайт Animedroch (web/)

Веб-версия приложения: каталог Shikimori, поиск, страница тайтла, плеер с озвучками AniLibria
и AnimeVost (и официальными плейлистами YouTube из `episodes.json`), «Мои списки», «Любимое»,
подборки и прогресс серий. Вход — тот же аккаунт Supabase, что и в приложении: списки, подборки
и прогресс синхронизируются в обе стороны (таблица `user_data`, тот же формат JSON).
Уровни, монеты и лавка сайт не меняет — данные игры сохраняются как есть. Чат, друзья и ЛС пока
только в приложении. Новых SQL сайт не требует.

Стек: Vite + React + TypeScript, hls.js, supabase-js. Сборка и публикация —
`.github/workflows/site.yml` (при изменениях в `web/`).

Один раз:

1. **Settings → Pages → Source: GitHub Actions.** Сайт будет по адресу `https://fandy-10.github.io/Igor/`.
   Публиковать можно с ветки `main` (или разрешите нужную ветку в Settings → Environments → github-pages).
2. **Supabase → Authentication → URL Configuration → Redirect URLs:** добавьте
   `https://fandy-10.github.io/Igor/` — для входа через Google и ссылок подтверждения почты.

Локальный запуск: `cd web && npm install && npm run dev` (ключи — в `web/.env.local`, пример в `web/.env.example`).
