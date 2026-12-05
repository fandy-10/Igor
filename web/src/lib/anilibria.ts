import type { Anime, Episode, EpisodeSource } from './types'
import { getJson, ls } from './net'
import { dubIds } from './official'

/**
 * Озвучка AniLibria / AniLiberty (API v1). Релиз находится поиском по названию с совпадением mal.id,
 * как в приложении; ID релиза запоминается в браузере.
 */
export const ANILIBRIA = 'AniLibria'
const API = 'https://anilibria.top/api/v1'
const SITE = 'https://anilibria.top'

const cache = new Map<number, EpisodeSource | null>()

export async function loadAniLibria(anime: Anime): Promise<EpisodeSource | null> {
  if (cache.has(anime.id)) return cache.get(anime.id)!
  const releaseId = dubIds.anilibria[anime.id] || ls.get<number>(`al_rel_${anime.id}`, 0) || (await findRelease(anime))
  if (!releaseId) {
    cache.set(anime.id, null)
    return null
  }
  ls.set(`al_rel_${anime.id}`, releaseId)
  const release = await getJson<Raw>(`${API}/anime/releases/${releaseId}?exclude=torrents,members,sponsors`)
  const episodes = parseEpisodes(release?.episodes)
  const source = episodes.length ? { source: ANILIBRIA, episodes, official: false } : null
  cache.set(anime.id, source)
  return source
}

/** Последние обновления AniLibria — тайтлы, у которых точно есть серии. */
export async function aniLibriaLatest(limit = 30): Promise<Anime[]> {
  const arr = (await getJson<Raw[]>(`${API}/anime/releases/latest?limit=${limit}`)) || []
  const out: Anime[] = []
  const seen = new Set<number>()
  for (const r of arr) {
    if (r.is_blocked_by_geo || r.is_blocked_by_copyrights) continue
    const malId = Number(r.mal?.id) || 0
    const releaseId = Number(r.id) || 0
    if (!malId || !releaseId || seen.has(malId)) continue
    const title = r.name?.main || r.name?.english
    if (!title) continue
    seen.add(malId)
    if (!dubIds.anilibria[malId]) ls.set(`al_rel_${malId}`, releaseId)
    const type = r.type?.value as string | undefined
    out.push({
      id: malId,
      title,
      altTitle: r.name?.english || null,
      imageUrl: abs(r.poster?.optimized?.src || r.poster?.src),
      episodes: Number(r.episodes_total) || null,
      type: type === 'MOVIE' ? 'Movie' : type === 'WEB' ? 'ONA' : type === 'SPECIAL' ? 'Special' : type || null,
      year: Number(r.year) || null,
      status: r.is_ongoing ? 'Currently Airing' : null,
      genres: [],
    })
  }
  return out
}

async function findRelease(anime: Anime): Promise<number | null> {
  const queries = [...new Set([anime.altTitle, anime.title].filter((q): q is string => !!q && q.trim().length >= 2).map((q) => q.trim()))]
  for (const q of queries) {
    const arr = await getJson<Raw[]>(`${API}/app/search/releases?query=${encodeURIComponent(q)}`).catch(() => null)
    const hit = (arr || []).find((r) => Number(r.mal?.id) === anime.id)
    if (hit && Number(hit.id) > 0) return Number(hit.id)
  }
  return null
}

type Raw = Record<string, any>

function parseEpisodes(arr: unknown): Episode[] {
  if (!Array.isArray(arr)) return []
  const out: Episode[] = []
  for (const e of arr as Raw[]) {
    const ordinal = Number(e?.ordinal)
    if (!Number.isFinite(ordinal) || ordinal % 1 !== 0) continue // спешлы вида 12.5 пропускаем
    const streams: Record<number, string> = {}
    for (const q of [1080, 720, 480]) {
      const u = abs(e[`hls_${q}`])
      if (u) streams[q] = u
    }
    if (!Object.keys(streams).length) continue
    out.push({
      number: ordinal,
      title: e.name || e.name_english || null,
      streams,
      previewUrl: abs(e.preview?.optimized?.src || e.preview?.src),
      opening: range(e.opening),
      ending: range(e.ending),
    })
  }
  out.sort((a, b) => a.number - b.number)
  return out.filter((e, i) => i === 0 || out[i - 1].number !== e.number)
}

function range(o: Raw | null | undefined): [number, number] | null {
  const s = Number(o?.start)
  const e = Number(o?.stop)
  return o && o.start != null && o.stop != null && s >= 0 && e > s ? [s, e] : null
}

function abs(path: unknown): string | null {
  if (typeof path !== 'string' || !path.trim()) return null
  const p = path.trim()
  if (p.startsWith('http://') || p.startsWith('https://')) return p
  if (p.startsWith('//')) return `https:${p}`
  return `${SITE}/${p.replace(/^\/+/, '')}`
}
