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
  следующая серия с обратным отсчётом, смена озвучки прямо в плеере (настройки → «Озвучка»), таймер просмотра
  в верхней панели (а при таймере сна — сколько осталось),
  «картинка в картинке» (кнопкой или при сворачивании), пауза при уходе в фон и отключении наушников.
  Видео с YouTube по-прежнему играет официальный плеер YouTube.
- **Меню** — круглая кнопка по центру нижней панели: прогресс (уровни, лавка, достижения, друзья, награда дня),
  аккаунты (редактирование профиля, смена и добавление аккаунтов), плеер, оформление, уведомления, о приложении.
- **Профиль** — баннер и аватарка (фото, GIF или видео до 50 МБ, хранятся в аккаунте), рамка аватарки, титул над ником,
  уровень рядом с ником (нажатие — все уровни и награды), монетки, @юзернейм и ID, кнопки «Друзья», «Достижения»,
  «Лавка» и одна кнопка «Редактировать профиль» для всего сразу. Без аккаунта статистика не показывается.
- **Только с аккаунтом:** просмотр серий (трейлеры — без входа), аватарка и баннер, уровни, монетки и достижения.
- **Поиск** — на главном экране и в Каталоге. Находит тайтл с опечатками, в неправильной раскладке
  («yfhenj» → «Наруто») и транслитом; онлайн при пустом результате пробует исправленные варианты запроса.
  Введённый текст сохраняется между запусками, есть «Недавние». Код — `data/Search.kt`.
- **Уровни, монетки, титулы, достижения** (`data/Game.kt`, `ui/GameUi.kt`). Опыт — только за реальное время
  воспроизведения: 1 XP за 30 секунд (перемотка не считается), +30 XP и 5 монеток за серию, которую смотрели хотя бы
  наполовину (один раз за серию). Списки опыт не дают. За уровень — 25 × уровень монеток, на 3, 5, 10 и 20 уровнях —
  подарки (аватарка, рамка, титулы). Награда дня растёт с серией дней. В **Лавке** за монетки покупаются титулы,
  рамки аватарки и готовые аватарки (енот на фирменном фоне); редкие — переливаются и светятся.
  24 достижения, много лёгких — за них дают титулы («Первооткрыватель», «Ценитель», «Стильный», «Душа компании» …).
  Монетка — енот в очках, сумма награды подписана прямо на монетке. Прогресс хранится в аккаунте
  (`user_data.library.game`), при слиянии побеждает больший опыт, предметы и достижения объединяются.
- **Друзья** — поиск профилей по нику, @юзернейму или ID, заявки (принять / отклонить), чужой профиль с баннером,
  аватаркой, титулом и уровнем. Код — `data/Social.kt`, `ui/FriendsScreen.kt`.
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
