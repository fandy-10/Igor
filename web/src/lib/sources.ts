import type { Anime, EpisodeSource } from './types'
import { ls } from './net'
import { officialSource, refreshOfficial } from './official'
import { loadAniLibria } from './anilibria'
import { loadAnimevost } from './animevost'

/**
 * Все источники серий тайтла: официальный (YouTube), затем озвучки AniLibria и AnimeVost.
 * Выбранная озвучка запоминается для каждого тайтла.
 */
const pending = new Map<number, Promise<EpisodeSource[]>>()

export function loadSources(anime: Anime): Promise<EpisodeSource[]> {
  let p = pending.get(anime.id)
  if (!p) {
    p = (async () => {
      await refreshOfficial()
      const [al, av] = await Promise.all([
        loadAniLibria(anime).catch(() => null),
        loadAnimevost(anime).catch(() => null),
      ])
      return [officialSource(anime.id), al, av].filter((s): s is EpisodeSource => !!s)
    })()
    pending.set(anime.id, p)
    p.then((list) => {
      if (!list.length) pending.delete(anime.id) // повторим при следующем открытии
    }, () => pending.delete(anime.id))
  }
  return p
}

export const selectedDub = (id: number): string | null => ls.get<string | null>(`dub_${id}`, null)
export const selectDub = (id: number, source: string) => ls.set(`dub_${id}`, source)

export function pickSource(id: number, list: EpisodeSource[]): EpisodeSource | null {
  const sel = selectedDub(id)
  return list.find((s) => s.source === sel) || list[0] || null
}
