import bundled from '../../../animedroch/app/src/main/assets/episodes.json'
import type { Episode, EpisodeSource } from './types'

/**
 * Официальные источники (assets/episodes.json, как в приложении): плейлисты и видео YouTube,
 * прямые ссылки; а также ручные привязки релизов AniLibria / AnimeVost.
 * Свежая версия подтягивается из репозитория, встроенная — запасная.
 */
const REMOTE = 'https://raw.githubusercontent.com/fandy-10/Igor/main/animedroch/app/src/main/assets/episodes.json'

export const dubIds: { anilibria: Record<number, number>; animevost: Record<number, number> } = { anilibria: {}, animevost: {} }
let official: Record<number, EpisodeSource> = {}

type Raw = Record<string, any>

function apply(text: Raw) {
  const root = (text?.anime || {}) as Record<string, Raw>
  const result: Record<number, EpisodeSource> = {}
  dubIds.anilibria = {}
  dubIds.animevost = {}
  for (const [key, o] of Object.entries(root)) {
    const id = parseInt(key, 10)
    if (!id || !o || typeof o !== 'object') continue
    if (Number(o.anilibria) > 0) dubIds.anilibria[id] = Number(o.anilibria)
    if (Number(o.animevost) > 0) dubIds.animevost[id] = Number(o.animevost)
    const playlist: string | null = o.playlist || null
    let list: Episode[] = []
    if (Array.isArray(o.episodes) && o.episodes.length) {
      list = o.episodes.map((e: Raw, i: number): Episode => ({
        number: Number(e.n) || i + 1,
        title: e.title || null,
        youtubeId: e.youtube ? youtubeIdFrom(e.youtube) || (String(e.youtube).length === 11 ? e.youtube : null) : null,
        streams: e.url ? { 720: String(e.url) } : ({} as Record<number, string>),
      }))
    } else if (playlist) {
      const count = Math.min(500, Math.max(1, Number(o.count) || 12))
      list = Array.from({ length: count }, (_, i) => ({ number: i + 1, streams: {}, playlistId: playlist, playlistIndex: i }))
    }
    if (list.length) result[id] = { source: o.source || 'YouTube', episodes: list, official: true }
  }
  official = result
}

apply(bundled as Raw)

let refreshed: Promise<void> | null = null

/** Один раз за сессию берём свежий episodes.json из репозитория. */
export function refreshOfficial(): Promise<void> {
  if (!refreshed) {
    refreshed = fetch(REMOTE, { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => {
        if (j) apply(j)
      })
      .catch(() => undefined)
  }
  return refreshed
}

export const officialSource = (id: number): EpisodeSource | null => official[id] || null

export function youtubeIdFrom(url: string | null | undefined): string | null {
  if (!url) return null
  for (const re of [/[?&]v=([A-Za-z0-9_-]{11})/, /youtu\.be\/([A-Za-z0-9_-]{11})/, /embed\/([A-Za-z0-9_-]{11})/]) {
    const m = re.exec(url)
    if (m) return m[1]
  }
  return null
}
