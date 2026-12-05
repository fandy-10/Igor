export interface Anime {
  id: number
  title: string
  altTitle?: string | null
  imageUrl?: string | null
  score?: number | null
  episodes?: number | null
  type?: string | null
  year?: number | null
  status?: string | null
  synopsis?: string | null
  genres: string[]
  studios?: string[]
  rank?: number | null
  members?: number | null
  duration?: string | null
  rating?: string | null
  url?: string | null
  trailerUrl?: string | null
  sections?: string[]
  local?: boolean
}

export interface Episode {
  number: number
  title?: string | null
  /** Потоки по качеству: 1080 / 720 / 480 -> адрес HLS или MP4. */
  streams: Record<number, string>
  previewUrl?: string | null
  opening?: [number, number] | null
  ending?: [number, number] | null
  youtubeId?: string | null
  playlistId?: string | null
  playlistIndex?: number
}

export interface EpisodeSource {
  source: string
  episodes: Episode[]
  official: boolean
}

export type ListStatus = 'WATCHING' | 'PLANNED' | 'COMPLETED' | 'ON_HOLD' | 'DROPPED'

export const STATUSES: { key: ListStatus; title: string; color: string }[] = [
  { key: 'WATCHING', title: 'Смотрю', color: '#60A5FA' },
  { key: 'PLANNED', title: 'В планах', color: '#A78BFA' },
  { key: 'COMPLETED', title: 'Просмотрено', color: '#4ADE80' },
  { key: 'ON_HOLD', title: 'Отложено', color: '#FBBF24' },
  { key: 'DROPPED', title: 'Брошено', color: '#F87171' },
]

export const statusInfo = (s: ListStatus) => STATUSES.find((x) => x.key === s)!

export interface LibraryEntry {
  anime: Anime
  status: ListStatus | null
  favorite: boolean
  updatedAt: number
  favAt: number
}

export interface AnimeCollection {
  id: string
  name: string
  items: Anime[]
  updatedAt: number
}

/** Прогресс серии в формате приложения: a — тайтл, e — серия, p/d — позиция и длительность (с), t — время изменения (мс). */
export interface EpisodeProgress {
  a: number
  e: number
  p: number
  d: number
  t: number
}

export const isWatched = (p?: EpisodeProgress | null) => !!p && p.d > 0 && p.p >= p.d * 0.9
export const fraction = (p?: EpisodeProgress | null) => (p && p.d > 0 ? Math.min(1, Math.max(0, p.p / p.d)) : 0)

export const TYPE_RU: Record<string, string> = {
  TV: 'Сериал',
  Movie: 'Фильм',
  OVA: 'OVA',
  ONA: 'ONA',
  Special: 'Спешл',
  'TV Special': 'ТВ-спешл',
  Music: 'Клип',
}

export const STATUS_RU: Record<string, string> = {
  'Currently Airing': 'Онгоинг',
  'Finished Airing': 'Вышел',
  'Not yet aired': 'Анонс',
}
