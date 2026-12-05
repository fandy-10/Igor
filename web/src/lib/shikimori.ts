import type { Anime } from './types'
import { getJson, HttpError, ls, sleep } from './net'

/**
 * Открытый API Shikimori (как в приложении): русские названия, описания, жанры.
 * ID тайтлов совпадают с MyAnimeList. Не больше ~4 запросов в секунду — запросы идут по очереди.
 */
export const SHIKI = 'https://shikimori.io'
const API = `${SHIKI}/api`
const KINDS = 'tv,movie,ova,ona,special,tv_special'

/** Очередь запросов: не чаще раза в 260 мс; постеры (urgent) идут вперёд списков. */
const jobs: { run: () => void; urgent: boolean }[] = []
let busy = false
let lastAt = 0

function queued<T>(job: () => Promise<T>, urgent = false): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const item = { urgent, run: () => job().then(resolve, reject) }
    if (urgent) {
      const i = jobs.findIndex((j) => !j.urgent)
      jobs.splice(i < 0 ? jobs.length : i, 0, item)
    } else jobs.push(item)
    void pump()
  })
}

async function pump() {
  if (busy) return
  busy = true
  while (jobs.length) {
    const wait = 260 - (Date.now() - lastAt)
    if (wait > 0) await sleep(wait)
    lastAt = Date.now()
    jobs.shift()!.run() // ответа не ждём: ограничиваем только частоту запросов
  }
  busy = false
}

async function get(path: string): Promise<unknown> {
  for (let attempt = 1; ; attempt++) {
    try {
      return await queued(() => getJson(API + path))
    } catch (e) {
      if (e instanceof HttpError && (e.code === 429 || e.code >= 500) && attempt < 4) {
        await sleep(1000 * attempt)
        continue
      }
      throw e
    }
  }
}

const listCache = new Map<string, Anime[]>()
const detailsCache = new Map<number, Anime>()

export type CatalogOrder = { key: string; title: string; order: string; status: string | null }

export const ORDERS: CatalogOrder[] = [
  { key: 'popular', title: 'Популярные', order: 'popularity', status: null },
  { key: 'top', title: 'Лучшие', order: 'ranked', status: null },
  { key: 'ongoing', title: 'Онгоинги', order: 'popularity', status: 'ongoing' },
  { key: 'fresh', title: 'Новые', order: 'aired_on', status: 'released' },
  { key: 'anons', title: 'Анонсы', order: 'popularity', status: 'anons' },
]

export const GENRES: [number, string][] = [
  [1, 'Экшен'], [4, 'Комедия'], [22, 'Романтика'], [10, 'Фэнтези'], [2, 'Приключения'], [8, 'Драма'],
  [36, 'Повседневность'], [37, 'Сверхъестественное'], [24, 'Фантастика'], [7, 'Детектив'], [23, 'Школа'],
  [30, 'Спорт'], [40, 'Психологическое'], [14, 'Ужасы'], [18, 'Меха'], [41, 'Триллер'], [19, 'Музыка'],
  [62, 'Исекай'], [13, 'Исторический'], [38, 'Военное'], [27, 'Сёнен'], [25, 'Сёдзё'], [42, 'Сэйнэн'],
]

export const shikimori = {
  seasonNow: () => list(`/animes?status=ongoing&order=popularity&limit=20&censored=true&kind=${KINDS}`),
  upcoming: () => list(`/animes?status=anons&order=popularity&limit=20&censored=true&kind=${KINDS}`),
  topAllTime: () => list(`/animes?order=ranked&limit=20&censored=true&kind=${KINDS}`),
  popular: () => list(`/animes?order=popularity&limit=20&censored=true&kind=${KINDS}`),
  search: (q: string) => list(`/animes?limit=24&censored=true&order=popularity&search=${encodeURIComponent(q.trim())}`),
  page(page: number, order: CatalogOrder, genre: number | null, limit = 30) {
    let q = `/animes?page=${page}&limit=${limit}&censored=true&kind=${KINDS}&order=${order.order}`
    if (order.status) q += `&status=${order.status}`
    if (genre != null) q += `&genre=${genre}`
    return list(q)
  },
  async details(id: number): Promise<Anime> {
    const cached = detailsCache.get(id)
    if (cached) return cached
    const o = await get(`/animes/${id}`)
    if (!o) throw new Error('Тайтл не найден')
    let anime = parseAnime(o as Raw)
    if (!anime.imageUrl) {
      const p = await posters([id])
      if (p[id]) anime = { ...anime, imageUrl: p[id] }
    }
    detailsCache.set(id, anime)
    rememberMeta(anime)
    return anime
  },
  posters,
}

async function list(path: string): Promise<Anime[]> {
  const cached = listCache.get(path)
  if (cached) return cached
  const arr = ((await get(path)) as Raw[] | null) || []
  const seen = new Set<number>()
  let result: Anime[] = []
  for (const o of arr) {
    const a = parseAnime(o)
    if (a.id > 0 && !seen.has(a.id)) {
      seen.add(a.id)
      result.push(a)
    }
  }
  // REST API отдаёт заглушку вместо постеров, переехавших в новое хранилище, — берём их из GraphQL.
  const noImage = result.filter((a) => !a.imageUrl).map((a) => a.id)
  if (noImage.length) {
    const found = await posters(noImage)
    result = result.map((a) => (found[a.id] ? { ...a, imageUrl: found[a.id] } : a))
  }
  listCache.set(path, result)
  return result
}

const POSTERS_KEY = 'shiki_posters'
const posterCache: Record<number, string> = ls.get(POSTERS_KEY, {})

/** Постеры по ID через GraphQL Shikimori. Ошибки — пустой результат. */
export async function posters(ids: number[]): Promise<Record<number, string>> {
  const out: Record<number, string> = {}
  const need: number[] = []
  for (const id of ids) {
    if (posterCache[id]) out[id] = posterCache[id]
    else need.push(id)
  }
  for (let i = 0; i < need.length; i += 50) {
    const chunk = need.slice(i, i + 50)
    const query = `{ animes(ids: "${chunk.join(',')}", limit: ${chunk.length}) { id poster { originalUrl mainUrl } } }`
    try {
      const res = (await queued(
        () => getJson(`${API}/graphql`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query }) }),
        true,
      )) as { data?: { animes?: { id: string; poster?: { originalUrl?: string; mainUrl?: string } }[] } } | null
      for (const a of res?.data?.animes || []) {
        const url = a.poster?.originalUrl || a.poster?.mainUrl
        const id = Number(a.id)
        if (url && id && !url.includes('missing_')) {
          out[id] = absolute(url)
          posterCache[id] = out[id]
        }
      }
    } catch {
      /* без постеров */
    }
  }
  if (need.length) ls.set(POSTERS_KEY, posterCache)
  return out
}

// ---------- Короткие карточки тайтлов, которые уже открывали (для «Продолжить просмотр») ----------

const META_KEY = 'anime_meta'
const meta: Record<number, Anime> = ls.get(META_KEY, {})

export function rememberMeta(a: Anime) {
  const short: Anime = {
    id: a.id, title: a.title, altTitle: a.altTitle, imageUrl: a.imageUrl, score: a.score, episodes: a.episodes,
    type: a.type, year: a.year, status: a.status, genres: a.genres.slice(0, 4),
  }
  meta[a.id] = short
  ls.set(META_KEY, meta)
}

export const knownMeta = (id: number): Anime | undefined => meta[id]

// ---------- Разбор ----------

type Raw = Record<string, any>

function str(o: Raw | null | undefined, k: string): string | null {
  const v = o?.[k]
  if (v == null) return null
  const s = String(v).trim()
  return s && s !== 'null' ? s : null
}

function parseAnime(o: Raw): Anime {
  const type = typeFrom(str(o, 'kind'))
  const eps = Number(o.episodes) > 0 ? Number(o.episodes) : Number(o.episodes_aired) > 0 ? Number(o.episodes_aired) : null
  const english = Array.isArray(o.english) ? (o.english[0] as string | null) : null
  const original = str(o, 'name')
  const img = str(o.image, 'original')
  const score = Number(str(o, 'score'))
  const members = Array.isArray(o.rates_statuses_stats)
    ? o.rates_statuses_stats.reduce((s: number, x: Raw) => s + (Number(x?.value) || 0), 0)
    : 0
  const dur = Number(o.duration) > 0 ? Number(o.duration) : null
  return {
    id: Number(o.id) || 0,
    title: str(o, 'russian') || english || original || 'Без названия',
    altTitle: original || english,
    imageUrl: img && !img.includes('missing_') ? absolute(img) : null,
    score: score > 0 ? score : null,
    episodes: eps,
    type,
    year: Number(str(o, 'aired_on')?.slice(0, 4)) || null,
    status: ({ ongoing: 'Currently Airing', released: 'Finished Airing', anons: 'Not yet aired' } as Record<string, string>)[o.status] || null,
    synopsis: cleanDescription(str(o, 'description')),
    genres: names(o.genres, 'russian', 'name'),
    studios: names(o.studios, 'filtered_name', 'name'),
    members: members > 0 ? members : null,
    duration: dur ? (type === 'Movie' ? `${dur} мин` : `${dur} мин / серия`) : null,
    rating: ({ g: 'G', pg: 'PG', pg_13: 'PG-13', r: 'R-17+', r_plus: 'R+', rx: 'Rx' } as Record<string, string>)[o.rating] || null,
    url: str(o, 'url') ? absolute(str(o, 'url')!) : null,
    trailerUrl: trailerFrom(o.videos),
  }
}

function typeFrom(kind: string | null): string | null {
  if (!kind) return null
  return ({ tv: 'TV', movie: 'Movie', ova: 'OVA', ona: 'ONA', special: 'Special', tv_special: 'TV Special', music: 'Music' } as Record<string, string>)[kind] || kind.toUpperCase()
}

function trailerFrom(videos: unknown): string | null {
  if (!Array.isArray(videos)) return null
  const yt = videos.filter((v: Raw) => v?.hosting === 'youtube')
  return (yt.find((v: Raw) => v.kind === 'pv') || yt[0])?.url || null
}

/** Убирает BBCode Shikimori: [anime=121]Название[/anime] -> Название. */
function cleanDescription(text: string | null): string | null {
  if (!text) return null
  const tags = 'character|anime|manga|ranobe|person|url|b|i|u|s|spoiler|quote|size|color'
  const s = text
    .replace(/\[\[(.+?)]]/g, '$1')
    .replace(new RegExp(`\\[(${tags})(=[^\\]]*)?]`, 'gi'), '')
    .replace(new RegExp(`\\[/(${tags})]`, 'gi'), '')
    .replace(/\[source][\s\S]*?\[\/source]/gi, '')
    .replace(/\[[a-z_]+=?[^\]]*]/gi, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
  return s || null
}

function names(arr: unknown, ...keys: string[]): string[] {
  if (!Array.isArray(arr)) return []
  const out: string[] = []
  for (const o of arr) {
    const v = keys.map((k) => str(o, k)).find(Boolean)
    if (v && !out.includes(v)) out.push(v)
  }
  return out
}

function absolute(path: string) {
  return path.startsWith('http') ? path : `${SHIKI}/${path.replace(/^\/+/, '')}`
}
