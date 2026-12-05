import { useSyncExternalStore } from 'react'
import type { Anime, AnimeCollection, EpisodeProgress, LibraryEntry, ListStatus } from './types'
import { ls } from './net'
import { localGet } from './catalog'

/**
 * Списки, «Любимое», подборки и прогресс просмотра — в том же формате, что и в приложении
 * (user_data.library и user_data.progress), чтобы синхронизация шла в обе стороны.
 */
export const MAX_FAVORITES = 10
const KEY = 'animedroch_data'

export interface DataState {
  entries: Record<number, LibraryEntry>
  removed: Record<number, number>
  collections: AnimeCollection[]
  colRemoved: Record<string, number>
  progress: Record<string, EpisodeProgress>
}

const empty = (): DataState => ({ entries: {}, removed: {}, collections: [], colRemoved: {}, progress: {} })

let state: DataState = { ...empty(), ...ls.get<Partial<DataState>>(KEY, {}) }
const listeners = new Set<() => void>()

/** Изменение списков (быстрая отправка) или прогресса (реже). */
export type ChangeKind = 'library' | 'progress'
let onChange: ((kind: ChangeKind) => void) | null = null
export const setOnChange = (fn: (kind: ChangeKind) => void) => {
  onChange = fn
}

function commit(next: DataState, kind: ChangeKind | null) {
  state = next
  ls.set(KEY, state)
  listeners.forEach((l) => l())
  if (kind) onChange?.(kind)
}

export const getData = () => state

export function useData<T>(select: (s: DataState) => T): T {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l)
      return () => listeners.delete(l)
    },
    () => select(state),
  )
}

// ---------- Списки ----------

function update(anime: Anime, status: ListStatus | null, favorite: boolean, favAt: number) {
  const now = Date.now()
  const entries = { ...state.entries }
  const removed = { ...state.removed }
  if (!status && !favorite) {
    delete entries[anime.id]
    removed[anime.id] = now
  } else {
    entries[anime.id] = { anime: slim(anime), status, favorite, updatedAt: now, favAt: favorite ? favAt || now : 0 }
    delete removed[anime.id]
  }
  commit({ ...state, entries, removed }, 'library')
}

export function setStatus(anime: Anime, status: ListStatus | null) {
  const old = state.entries[anime.id]
  update(anime, status, old?.favorite ?? false, old?.favAt ?? 0)
}

/** false — все 10 мест «Любимого» заняты. */
export function toggleFavorite(anime: Anime): boolean {
  const old = state.entries[anime.id]
  const fav = old?.favorite ?? false
  if (!fav && favoriteCount() >= MAX_FAVORITES) return false
  update(anime, old?.status ?? null, !fav, fav ? 0 : Date.now())
  return true
}

export const favoriteCount = () => Object.values(state.entries).filter((e) => e.favorite).length

export function listOf(s: DataState, status: ListStatus): LibraryEntry[] {
  return Object.values(s.entries).filter((e) => e.status === status).sort((a, b) => b.updatedAt - a.updatedAt)
}

export function favoritesOf(s: DataState): LibraryEntry[] {
  return Object.values(s.entries).filter((e) => e.favorite).sort((a, b) => (a.favAt || a.updatedAt) - (b.favAt || b.updatedAt))
}

// ---------- Подборки ----------

export function createCollection(name: string): AnimeCollection {
  const now = Date.now()
  const c: AnimeCollection = { id: `c${now}_${Math.floor(Math.random() * 10000)}`, name: name.trim() || 'Подборка', items: [], updatedAt: now }
  commit({ ...state, collections: [c, ...state.collections] }, 'library')
  return c
}

function updateCollection(id: string, fn: (c: AnimeCollection) => AnimeCollection) {
  const collections = state.collections.map((c) => (c.id === id ? { ...fn(c), updatedAt: Date.now() } : c))
  commit({ ...state, collections }, 'library')
}

export const renameCollection = (id: string, name: string) => updateCollection(id, (c) => ({ ...c, name: name.trim() || c.name }))

export function deleteCollection(id: string) {
  commit({ ...state, collections: state.collections.filter((c) => c.id !== id), colRemoved: { ...state.colRemoved, [id]: Date.now() } }, 'library')
}

export function toggleInCollection(id: string, anime: Anime) {
  updateCollection(id, (c) => ({
    ...c,
    items: c.items.some((a) => a.id === anime.id) ? c.items.filter((a) => a.id !== anime.id) : [...c.items, slim(anime)],
  }))
}

// ---------- Прогресс ----------

const pkey = (a: number, e: number) => `${a}:${e}`

export const getProgress = (a: number, e: number): EpisodeProgress | undefined => state.progress[pkey(a, e)]

export function updateProgress(animeId: number, ep: number, positionSec: number, durationSec: number) {
  if (durationSec <= 0 && positionSec <= 0) return
  const old = state.progress[pkey(animeId, ep)]
  const watched = old && old.d > 0 && old.p >= old.d * 0.9
  // Досмотренную серию не сбрасываем при повторном открытии с начала.
  const p = watched && positionSec < 5 ? old.p : Math.round(positionSec)
  const item: EpisodeProgress = { a: animeId, e: ep, p, d: Math.max(Math.round(durationSec), old?.d ?? 0), t: Date.now() }
  commit({ ...state, progress: { ...state.progress, [pkey(animeId, ep)]: item } }, 'progress')
}

/** Последняя открытая серия тайтла. */
export function lastOf(s: DataState, animeId: number): EpisodeProgress | undefined {
  let best: EpisodeProgress | undefined
  for (const p of Object.values(s.progress)) if (p.a === animeId && (!best || p.t > best.t)) best = p
  return best
}

/** «Продолжить просмотр»: по одной записи на тайтл, свежие сверху. */
export function continueWatching(s: DataState): EpisodeProgress[] {
  const latest = new Map<number, EpisodeProgress>()
  for (const p of Object.values(s.progress)) {
    const cur = latest.get(p.a)
    if (!cur || p.t > cur.t) latest.set(p.a, p)
  }
  return [...latest.values()].sort((a, b) => b.t - a.t)
}

export function clearAll() {
  commit(empty(), null)
}

// ---------- Синхронизация: формат приложения ----------

type Raw = Record<string, any>

function animeJson(a: Anime) {
  return {
    id: a.id,
    title: a.title,
    alt: a.altTitle || '',
    image: a.imageUrl || '',
    score: a.score || 0,
    type: a.type || '',
    year: a.year || 0,
    episodes: a.episodes || 0,
    genres: a.genres || [],
  }
}

function animeOf(o: Raw): Anime {
  const id = Number(o.id)
  const local = localGet(id)
  const image = typeof o.image === 'string' && o.image.startsWith('http') ? o.image : null // file:///android_asset — только в приложении
  const base: Anime = {
    id,
    title: String(o.title || ''),
    altTitle: o.alt || null,
    imageUrl: image,
    score: Number(o.score) > 0 ? Number(o.score) : null,
    episodes: Number(o.episodes) > 0 ? Number(o.episodes) : null,
    type: o.type || null,
    year: Number(o.year) > 0 ? Number(o.year) : null,
    genres: Array.isArray(o.genres) ? o.genres.map(String) : [],
  }
  return local ? { ...local, imageUrl: image } : base
}

/** Только нужные для списков поля (без описания), как в приложении. */
const slim = (a: Anime): Anime => animeOf(animeJson(a))

export function exportLibrary() {
  const entries = Object.values(state.entries).map((e) => ({
    ...animeJson(e.anime),
    status: e.status || '',
    favorite: e.favorite,
    updatedAt: e.updatedAt,
    favAt: e.favAt,
  }))
  const collections = state.collections.map((c) => ({ id: c.id, name: c.name, updatedAt: c.updatedAt, items: c.items.map(animeJson) }))
  return { entries, removed: { ...state.removed }, collections, colRemoved: { ...state.colRemoved } }
}

export const exportProgress = () => Object.values(state.progress)

/** Слияние с данными сервера: побеждает более позднее изменение (как Library.mergeJson). */
export function mergeRemote(library: Raw | null | undefined, progress: unknown) {
  const s: DataState = {
    entries: { ...state.entries },
    removed: { ...state.removed },
    collections: [...state.collections],
    colRemoved: { ...state.colRemoved },
    progress: { ...state.progress },
  }
  if (library && typeof library === 'object') {
    for (const [k, t] of Object.entries((library.removed || {}) as Record<string, number>)) {
      const id = parseInt(k, 10)
      if (id && Number(t) > (s.removed[id] || 0)) s.removed[id] = Number(t)
    }
    for (const o of (Array.isArray(library.entries) ? library.entries : []) as Raw[]) {
      if (!o || !Number(o.id)) continue
      const statuses = ['WATCHING', 'PLANNED', 'COMPLETED', 'ON_HOLD', 'DROPPED']
      const fav = !!o.favorite
      const updated = Number(o.updatedAt) || 0
      const e: LibraryEntry = {
        anime: animeOf(o),
        status: statuses.includes(o.status) ? (o.status as ListStatus) : null,
        favorite: fav,
        updatedAt: updated,
        favAt: fav ? Number(o.favAt) || updated : 0,
      }
      const local = s.entries[e.anime.id]
      if (!local || e.updatedAt > local.updatedAt) s.entries[e.anime.id] = e
    }
    for (const [k, t] of Object.entries(s.removed)) {
      const id = Number(k)
      const e = s.entries[id]
      if (e && e.updatedAt <= t) delete s.entries[id]
    }
    for (const k of Object.keys(s.removed)) if (s.entries[Number(k)]) delete s.removed[Number(k)]

    for (const [k, t] of Object.entries((library.colRemoved || {}) as Record<string, number>)) {
      if (Number(t) > (s.colRemoved[k] || 0)) s.colRemoved[k] = Number(t)
    }
    for (const co of (Array.isArray(library.collections) ? library.collections : []) as Raw[]) {
      const id = String(co?.id || '')
      if (!id) continue
      const merged: AnimeCollection = {
        id,
        name: String(co.name || ''),
        updatedAt: Number(co.updatedAt) || 0,
        items: (Array.isArray(co.items) ? co.items : []).filter((x: Raw) => Number(x?.id)).map(animeOf),
      }
      const idx = s.collections.findIndex((c) => c.id === id)
      if (idx < 0) s.collections.push(merged)
      else if (merged.updatedAt > s.collections[idx].updatedAt) s.collections[idx] = merged
    }
    s.collections = s.collections.filter((c) => !(s.colRemoved[c.id] && c.updatedAt <= s.colRemoved[c.id]))
    for (const k of Object.keys(s.colRemoved)) if (s.collections.some((c) => c.id === k)) delete s.colRemoved[k]
  }
  if (Array.isArray(progress)) {
    for (const o of progress as Raw[]) {
      const p: EpisodeProgress = { a: Number(o?.a), e: Number(o?.e), p: Number(o?.p), d: Number(o?.d), t: Number(o?.t) }
      if (!p.a || !Number.isFinite(p.e) || !Number.isFinite(p.t)) continue
      const local = s.progress[pkey(p.a, p.e)]
      if (!local || p.t > local.t) s.progress[pkey(p.a, p.e)] = p
    }
  }
  commit(s, null)
}
