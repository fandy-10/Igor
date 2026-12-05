import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { Anime } from '../lib/types'
import { STATUS_RU, TYPE_RU, fraction, statusInfo } from '../lib/types'
import { useData } from '../lib/store'
import { Poster } from './Poster'
import { IChevronLeft, IChevronRight, IClose, IStar } from './Icons'

export const Spinner = ({ size = 28 }: { size?: number }) => <span className="spinner" style={{ width: size, height: size }} />

export function Empty({ title, text, children }: { title: string; text?: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <div className="empty-title">{title}</div>
      {text && <div className="empty-text">{text}</div>}
      {children}
    </div>
  )
}

export function metaLine(a: Anime): string {
  return [a.type ? TYPE_RU[a.type] || a.type : null, a.year, a.episodes ? `${a.episodes} эп.` : null].filter(Boolean).join(' · ')
}

export const statusLabel = (s?: string | null) => (s ? STATUS_RU[s] || null : null)

/** Карточка тайтла: постер с оценкой и отметкой списка, название, тип и год. */
export function AnimeCard({ anime, progress, sub, to }: { anime: Anime; progress?: number; sub?: string; to?: string }) {
  const entry = useData((s) => s.entries[anime.id])
  return (
    <Link to={to || `/anime/${anime.id}`} className="card">
      <div className="card-poster">
        <Poster anime={anime} />
        {anime.score ? (
          <span className="card-score">
            <IStar size={12} /> {anime.score.toFixed(1)}
          </span>
        ) : null}
        {entry?.status && <span className="card-status" style={{ background: statusInfo(entry.status).color }} title={statusInfo(entry.status).title} />}
        {progress != null && (
          <span className="card-progress">
            <span style={{ width: `${Math.max(4, progress * 100)}%` }} />
          </span>
        )}
      </div>
      <div className="card-title">{anime.title}</div>
      <div className="card-sub">{sub ?? metaLine(anime)}</div>
    </Link>
  )
}

export function Row({ title, to, children, loading }: { title: string; to?: string; children: ReactNode; loading?: boolean }) {
  const ref = useRef<HTMLDivElement>(null)
  const scroll = (d: number) => ref.current?.scrollBy({ left: d * ref.current.clientWidth * 0.85, behavior: 'smooth' })
  return (
    <section className="row">
      <div className="row-head">
        <h2>{title}</h2>
        <div className="row-actions">
          {to && (
            <Link to={to} className="row-more">
              Все
            </Link>
          )}
          <button className="icon-btn desktop-only" onClick={() => scroll(-1)} aria-label="Назад">
            <IChevronLeft size={18} />
          </button>
          <button className="icon-btn desktop-only" onClick={() => scroll(1)} aria-label="Вперёд">
            <IChevronRight size={18} />
          </button>
        </div>
      </div>
      <div className="row-scroll" ref={ref}>
        {loading ? Array.from({ length: 8 }, (_, i) => <div key={i} className="card skeleton-card" />) : children}
      </div>
    </section>
  )
}

export function Grid({ children }: { children: ReactNode }) {
  return <div className="grid">{children}</div>
}

/** Список тайтлов в ряд с подгрузкой и без ошибок наружу. */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]): { data: T | null; error: string | null; loading: boolean; reload: () => void } {
  const [state, setState] = useState<{ data: T | null; error: string | null; loading: boolean }>({ data: null, error: null, loading: true })
  const [n, setN] = useState(0)
  useEffect(() => {
    let alive = true
    setState((s) => ({ ...s, loading: true, error: null }))
    fn().then(
      (data) => alive && setState({ data, error: null, loading: false }),
      (e) => alive && setState({ data: null, error: (e as Error).message || 'Ошибка загрузки', loading: false }),
    )
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, n])
  return { ...state, reload: () => setN((x) => x + 1) }
}

export function Modal({ title, onClose, children, wide }: { title?: string; onClose: () => void; children: ReactNode; wide?: boolean }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = prev
    }
  }, [onClose])
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className={`modal ${wide ? 'modal-wide' : ''}`} role="dialog" aria-modal="true">
        <div className="modal-head">
          {title && <h3>{title}</h3>}
          <button className="icon-btn" onClick={onClose} aria-label="Закрыть">
            <IClose size={20} />
          </button>
        </div>
        {children}
      </div>
    </div>
  )
}

// ---------- Всплывающие сообщения ----------

let toastFn: ((t: string) => void) | null = null
export const toast = (t: string) => toastFn?.(t)

export function Toaster() {
  const [text, setText] = useState<string | null>(null)
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>
    toastFn = (t) => {
      setText(t)
      clearTimeout(timer)
      timer = setTimeout(() => setText(null), 2600)
    }
    return () => {
      toastFn = null
      clearTimeout(timer)
    }
  }, [])
  return text ? <div className="toast">{text}</div> : null
}

export { fraction }
