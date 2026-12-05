import { useEffect, useState } from 'react'
import type { Anime } from '../lib/types'
import { posters } from '../lib/shikimori'

/** Постеры, которых нет в данных тайтла (встроенный каталог), собираются в один запрос к Shikimori. */
const known: Record<number, string | null> = {}
let queue = new Set<number>()
let waiters: (() => void)[] = []
let flushTimer: ReturnType<typeof setTimeout> | null = null

function requestPoster(id: number, done: () => void) {
  queue.add(id)
  waiters.push(done)
  if (flushTimer) return
  flushTimer = setTimeout(async () => {
    const ids = [...queue]
    const ws = waiters
    queue = new Set()
    waiters = []
    flushTimer = null
    const found = await posters(ids)
    for (const id of ids) known[id] = found[id] ?? null
    ws.forEach((w) => w())
  }, 30)
}

export function usePoster(anime: Pick<Anime, 'id' | 'imageUrl'>): string | null {
  const [, force] = useState(0)
  const url = anime.imageUrl || known[anime.id] || null
  useEffect(() => {
    if (anime.imageUrl || anime.id in known || anime.id <= 0) return
    let alive = true
    requestPoster(anime.id, () => alive && force((x) => x + 1))
    return () => {
      alive = false
    }
  }, [anime.id, anime.imageUrl])
  return url
}

export function Poster({ anime, className = '', eager = false }: { anime: Pick<Anime, 'id' | 'imageUrl' | 'title'>; className?: string; eager?: boolean }) {
  const url = usePoster(anime)
  const [failed, setFailed] = useState(false)
  if (!url || failed) {
    return (
      <div className={`poster poster-empty ${className}`}>
        <span>{anime.title.slice(0, 1)}</span>
      </div>
    )
  }
  return (
    <img
      className={`poster ${className}`}
      src={url}
      alt={anime.title}
      loading={eager ? 'eager' : 'lazy'}
      decoding="async"
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
    />
  )
}
