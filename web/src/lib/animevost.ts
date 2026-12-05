import type { Anime, Episode, EpisodeSource } from './types'
import { ls, postForm } from './net'
import { dubIds } from './official'
import { norm } from './catalog'

/**
 * Озвучка AnimeVost (API v1). Релиз ищется по названию и году (±1), как в приложении.
 * Серии — MP4 720p (hd) и 480p (std). Сервер видео отдаёт http-ссылки: на https-сайте
 * пробуем https-вариант того же адреса.
 */
export const ANIMEVOST = 'AnimeVost'
const API = 'https://api.animevost.org/v1'

const cache = new Map<number, EpisodeSource | null>()

export async function loadAnimevost(anime: Anime): Promise<EpisodeSource | null> {
  if (cache.has(anime.id)) return cache.get(anime.id)!
  const releaseId = dubIds.animevost[anime.id] || ls.get<number>(`av_rel_${anime.id}`, 0) || (await findRelease(anime))
  if (!releaseId) {
    cache.set(anime.id, null)
    return null
  }
  ls.set(`av_rel_${anime.id}`, releaseId)
  const playlist = await postForm<Raw[]>(`${API}/playlist`, { id: String(releaseId) })
  const episodes = parsePlaylist(Array.isArray(playlist) ? playlist : [])
  const source = episodes.length ? { source: ANIMEVOST, episodes, official: false } : null
  cache.set(anime.id, source)
  return source
}

async function findRelease(anime: Anime): Promise<number | null> {
  const ru = norm(anime.title)
  const original = anime.altTitle ? norm(anime.altTitle) : ''
  const queries = [...new Set([anime.title, anime.altTitle].filter((q): q is string => !!q && q.trim().length >= 2).map((q) => q.trim()))]
  for (const q of queries) {
    const res = await postForm<{ data?: Raw[] }>(`${API}/search`, { name: q }).catch(() => null)
    for (const r of res?.data || []) {
      const [rRu, rEn] = splitTitle(String(r.title || ''))
      const nameOk = (ru && norm(rRu) === ru) || (original && norm(rEn) === original)
      const year = parseInt(r.year, 10)
      const yearOk = !anime.year || !year || Math.abs(year - anime.year) <= 1
      if (nameOk && yearOk && parseInt(r.id, 10) > 0) return parseInt(r.id, 10)
    }
  }
  return null
}

type Raw = Record<string, any>

function parsePlaylist(items: Raw[]): Episode[] {
  const numbered: [number, Raw][] = []
  for (const o of items) {
    const m = /^\s*(\d+)\s*серия/i.exec(String(o?.name || ''))
    if (m) numbered.push([parseInt(m[1], 10), o])
  }
  const list = !numbered.length && items.length === 1 ? ([[1, items[0]]] as [number, Raw][]) : numbered
  const out: Episode[] = []
  for (const [n, o] of list) {
    const streams: Record<number, string> = {}
    if (url(o.hd)) streams[720] = url(o.hd)!
    if (url(o.std)) streams[480] = url(o.std)!
    if (!Object.keys(streams).length) continue
    out.push({ number: n, streams, previewUrl: url(o.preview) })
  }
  out.sort((a, b) => a.number - b.number)
  return out.filter((e, i) => i === 0 || out[i - 1].number !== e.number)
}

/** "Русское / English [1-12 из 12]" -> ["Русское", "English"]. */
function splitTitle(title: string): [string, string] {
  const clean = title.replace(/\s*\[[^\]]*]/g, '').trim()
  const i = clean.indexOf(' / ')
  return i < 0 ? [clean, ''] : [clean.slice(0, i).trim(), clean.slice(i + 3).trim()]
}

function url(v: unknown): string | null {
  return typeof v === 'string' && v.trim().startsWith('http') ? v.trim() : null
}
