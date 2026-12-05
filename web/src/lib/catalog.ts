import data from '../../../animedroch/app/src/main/assets/catalog.json'
import type { Anime } from './types'

/** Встроенный каталог приложения (assets/catalog.json): русские названия и описания, подборки по разделам. */
interface RawItem {
  id: number
  title: string
  original?: string
  type?: string
  year?: number
  episodes?: number | null
  genres: string[]
  sections: string[]
  description?: string
}

export const sections: { key: string; title: string }[] = (data as { sections: { key: string; title: string }[] }).sections

export const localAll: Anime[] = ((data as { anime: RawItem[] }).anime).map((o) => ({
  id: o.id,
  title: o.title,
  altTitle: o.original || null,
  imageUrl: null,
  episodes: o.episodes ?? null,
  type: o.type || null,
  year: o.year || null,
  synopsis: o.description || null,
  genres: o.genres || [],
  sections: o.sections || [],
  local: true,
}))

const byId = new Map(localAll.map((a) => [a.id, a]))

export const localGet = (id: number) => byId.get(id)

export const editorsPicks = [52991, 5114, 16498, 38000, 40748, 50265, 32281, 9253, 57334, 199]

export const inSection = (key: string) => localAll.filter((a) => a.sections?.includes(key))

/** Подмешивает онлайн-данные к русской карточке встроенного каталога. */
export function mergeLocal(remote: Anime): Anime {
  const local = byId.get(remote.id)
  if (!local) return remote
  return {
    ...remote,
    title: local.title,
    altTitle: local.altTitle || remote.altTitle,
    synopsis: local.synopsis || remote.synopsis,
    genres: local.genres.length ? local.genres : remote.genres,
    sections: local.sections,
    local: true,
  }
}

/** Похожие из встроенного каталога: общие разделы и жанры. */
export function similar(anime: Anime): Anime[] {
  const secs = new Set(anime.sections || [])
  const genres = new Set(anime.genres)
  return localAll
    .filter((a) => a.id !== anime.id)
    .map((a) => [a, (a.sections || []).filter((s) => secs.has(s)).length * 2 + a.genres.filter((g) => genres.has(g)).length] as const)
    .filter(([, s]) => s > 1)
    .sort((x, y) => y[1] - x[1])
    .slice(0, 12)
    .map(([a]) => a)
}

/** Простой поиск по встроенному каталогу (русское и оригинальное название). */
export function localSearch(q: string): Anime[] {
  const n = norm(q)
  if (n.length < 2) return []
  return localAll.filter((a) => norm(a.title).includes(n) || norm(a.altTitle || '').includes(n))
}

export const norm = (s: string) => s.toLowerCase().replace(/ё/g, 'е').replace(/[^0-9a-zа-я]/g, '')
