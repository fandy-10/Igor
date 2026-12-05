import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import type { Anime } from '../lib/types'
import { GENRES, ORDERS, shikimori } from '../lib/shikimori'
import { localSearch, mergeLocal } from '../lib/catalog'
import { AnimeCard, Empty, Grid, Spinner } from '../components/ui'
import { IClose, ISearch } from '../components/Icons'

/** Каталог Shikimori: сортировки, жанры, бесконечная лента и поиск по русским и оригинальным названиям. */
export default function Catalog() {
  const [params, setParams] = useSearchParams()
  const sortKey = params.get('sort') || 'popular'
  const genre = params.get('genre') ? Number(params.get('genre')) : null
  const q = params.get('q') || ''
  const [input, setInput] = useState(q)
  const order = ORDERS.find((o) => o.key === sortKey) || ORDERS[0]

  const update = (patch: Record<string, string | null>) => {
    const next = new URLSearchParams(params)
    for (const [k, v] of Object.entries(patch)) {
      if (v == null || v === '') next.delete(k)
      else next.set(k, v)
    }
    setParams(next, { replace: true })
  }

  // Поиск с задержкой, чтобы не дёргать API на каждую букву.
  useEffect(() => {
    const t = setTimeout(() => {
      if (input.trim() !== q) update({ q: input.trim() || null })
    }, 450)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [input])

  return (
    <div className="page">
      <div className="catalog-head">
        <h1 className="page-title">Каталог</h1>
        <label className="search">
          <ISearch size={18} />
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Название аниме — по-русски или в оригинале" autoFocus={!!params.get('focus')} />
          {input && (
            <button className="icon-btn" onClick={() => setInput('')} aria-label="Очистить">
              <IClose size={16} />
            </button>
          )}
        </label>
      </div>
      {q ? (
        <SearchResults q={q} />
      ) : (
        <>
          <div className="chips">
            {ORDERS.map((o) => (
              <button key={o.key} className={`chip ${o.key === order.key ? 'on' : ''}`} onClick={() => update({ sort: o.key })}>
                {o.title}
              </button>
            ))}
          </div>
          <div className="chips chips-scroll">
            <button className={`chip chip-small ${genre == null ? 'on' : ''}`} onClick={() => update({ genre: null })}>
              Все жанры
            </button>
            {GENRES.map(([id, name]) => (
              <button key={id} className={`chip chip-small ${genre === id ? 'on' : ''}`} onClick={() => update({ genre: String(id) })}>
                {name}
              </button>
            ))}
          </div>
          <Feed key={`${order.key}-${genre}`} orderKey={order.key} genre={genre} />
        </>
      )}
    </div>
  )
}

function Feed({ orderKey, genre }: { orderKey: string; genre: number | null }) {
  const order = ORDERS.find((o) => o.key === orderKey)!
  const [items, setItems] = useState<Anime[]>([])
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [retry, setRetry] = useState(0)
  const sentinel = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let alive = true
    setLoading(true)
    setError(null)
    shikimori
      .page(page, order, genre)
      .then((list) => {
        if (!alive) return
        setItems((prev) => {
          const seen = new Set(prev.map((a) => a.id))
          return [...prev, ...list.filter((a) => !seen.has(a.id)).map(mergeLocal)]
        })
        if (list.length < 30) setDone(true)
      })
      .catch((e) => alive && setError((e as Error).message))
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [page, order, genre, retry])

  useEffect(() => {
    const el = sentinel.current
    if (!el) return
    const io = new IntersectionObserver((es) => {
      if (es[0].isIntersecting && !loading && !done && !error) setPage((p) => p + 1)
    }, { rootMargin: '800px' })
    io.observe(el)
    return () => io.disconnect()
  }, [loading, done, error])

  return (
    <>
      <Grid>
        {items.map((a) => (
          <AnimeCard key={a.id} anime={a} />
        ))}
      </Grid>
      <div ref={sentinel} className="feed-end">
        {loading && <Spinner />}
        {error && (
          <div className="error-box">
            Не удалось загрузить каталог: {error}{' '}
            <button className="btn btn-soft" onClick={() => setRetry((r) => r + 1)}>
              Повторить
            </button>
          </div>
        )}
        {done && items.length === 0 && <Empty title="Ничего не нашлось" />}
      </div>
    </>
  )
}

function SearchResults({ q }: { q: string }) {
  const [items, setItems] = useState<Anime[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    let alive = true
    setItems(null)
    setError(null)
    const local = localSearch(q)
    shikimori
      .search(q)
      .then((remote) => {
        if (!alive) return
        const seen = new Set<number>()
        const all = [...local, ...remote.map(mergeLocal)].filter((a) => !seen.has(a.id) && !!seen.add(a.id))
        setItems(all)
      })
      .catch((e) => {
        if (!alive) return
        setItems(local)
        if (!local.length) setError((e as Error).message)
      })
    return () => {
      alive = false
    }
  }, [q])
  if (!items) return <div className="feed-end"><Spinner /></div>
  if (error) return <Empty title="Поиск недоступен" text={error} />
  if (!items.length) return <Empty title="Ничего не нашлось" text="Попробуйте другое написание или оригинальное название" />
  return (
    <Grid>
      {items.map((a) => (
        <AnimeCard key={a.id} anime={a} />
      ))}
    </Grid>
  )
}
