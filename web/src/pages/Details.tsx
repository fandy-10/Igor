import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import type { Anime, EpisodeSource } from '../lib/types'
import { STATUS_RU, TYPE_RU, fraction, isWatched, statusInfo } from '../lib/types'
import { shikimori, rememberMeta } from '../lib/shikimori'
import { localGet, mergeLocal, similar } from '../lib/catalog'
import { loadSources, pickSource, selectDub } from '../lib/sources'
import { lastOf, toggleFavorite, useData, MAX_FAVORITES } from '../lib/store'
import { youtubeIdFrom } from '../lib/official'
import { AnimeCard, Empty, Modal, Row, Spinner, toast, useAsync } from '../components/ui'
import { Poster, usePoster } from '../components/Poster'
import { ListMenu } from '../components/ListMenu'
import { ICheck, IHeart, IPlay, IPlus, IStar } from '../components/Icons'

export default function Details() {
  const id = Number(useParams().id)
  const [params] = useSearchParams()
  const nav = useNavigate()
  const details = useAsync(async () => {
    try {
      return mergeLocal(await shikimori.details(id))
    } catch (e) {
      const local = localGet(id)
      if (local) return local
      throw e
    }
  }, [id])
  const anime = details.data
  const sources = useAsync<EpisodeSource[]>(() => (anime ? loadSources(anime) : Promise.resolve([])), [anime?.id])
  const [dub, setDub] = useState<string | null>(null)
  const source = useMemo(() => {
    const list = sources.data || []
    return list.find((s) => s.source === dub) || pickSource(id, list)
  }, [sources.data, dub, id])

  const entry = useData((s) => s.entries[id])
  const last = useData((s) => lastOf(s, id))
  const progress = useData((s) => s.progress)
  const [menu, setMenu] = useState(false)
  const [trailer, setTrailer] = useState(false)
  const [full, setFull] = useState(false)
  const bg = usePoster(anime || { id, imageUrl: null })

  useEffect(() => {
    if (anime) {
      rememberMeta(anime)
      document.title = `${anime.title} — Animedroch`
    }
    return () => {
      document.title = 'Animedroch — аниме онлайн'
    }
  }, [anime])

  // Кнопка «Смотреть» с главной: как только найдены серии — сразу в плеер.
  useEffect(() => {
    if (params.get('play') && source?.episodes.length) nav(`/watch/${id}/${nextEpisode()}`, { replace: true })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [source])

  function nextEpisode(): number {
    const eps = source?.episodes || []
    if (!last) return eps[0]?.number ?? 1
    if (isWatched(last)) {
      const next = eps.find((e) => e.number > last.e)
      if (next) return next.number
    }
    return last.e
  }

  if (details.loading) return <div className="page center"><Spinner size={40} /></div>
  if (!anime) return <div className="page"><Empty title="Не удалось открыть тайтл" text={details.error || ''}><button className="btn btn-soft" onClick={details.reload}>Повторить</button></Empty></div>

  const sim = anime.local ? similar(anime) : []
  const ytTrailer = youtubeIdFrom(anime.trailerUrl)
  const watchLabel = last ? (isWatched(last) && source?.episodes.some((e) => e.number > last.e) ? `Смотреть ${nextEpisode()} серию` : `Продолжить ${last.e} серию`) : 'Смотреть'

  return (
    <div className="details">
      <div className="details-backdrop">{bg && <div style={{ backgroundImage: `url("${bg}")` }} />}</div>
      <div className="page details-page">
        <div className="details-top">
          <div className="details-poster">
            <Poster anime={anime} eager />
          </div>
          <div className="details-info">
            <h1 className="details-title">{anime.title}</h1>
            {anime.altTitle && <div className="details-alt">{anime.altTitle}</div>}
            <div className="tags">
              {anime.score ? (
                <span className="tag tag-score">
                  <IStar size={13} /> {anime.score.toFixed(2)}
                </span>
              ) : null}
              {anime.type && <span className="tag">{TYPE_RU[anime.type] || anime.type}</span>}
              {anime.year && <span className="tag">{anime.year}</span>}
              {anime.episodes && <span className="tag">{anime.episodes} эп.</span>}
              {anime.status && <span className={`tag ${anime.status === 'Currently Airing' ? 'tag-live' : ''}`}>{STATUS_RU[anime.status] || anime.status}</span>}
              {anime.rating && <span className="tag">{anime.rating}</span>}
            </div>
            <div className="details-buttons">
              <button
                className="btn btn-accent btn-lg"
                disabled={!source?.episodes.length}
                onClick={() => nav(`/watch/${id}/${nextEpisode()}`)}
              >
                <IPlay size={18} /> {sources.loading ? 'Ищем серии…' : source ? watchLabel : 'Нет серий'}
              </button>
              <button className="btn btn-soft btn-lg" onClick={() => setMenu(true)} style={entry?.status ? { color: statusInfo(entry.status).color } : undefined}>
                {entry?.status ? <ICheck size={18} /> : <IPlus size={18} />} {entry?.status ? statusInfo(entry.status).title : 'В список'}
              </button>
              <button
                className={`btn btn-soft btn-lg btn-icon ${entry?.favorite ? 'fav-on' : ''}`}
                aria-label="Любимое"
                onClick={() => {
                  if (!toggleFavorite(anime)) toast(`В «Любимом» уже ${MAX_FAVORITES} тайтлов`)
                }}
              >
                <IHeart size={20} filled={entry?.favorite} />
              </button>
              {ytTrailer && (
                <button className="btn btn-ghost btn-lg" onClick={() => setTrailer(true)}>
                  Трейлер
                </button>
              )}
            </div>
            {anime.genres.length > 0 && (
              <div className="genres">
                {anime.genres.map((g) => (
                  <span key={g}>{g}</span>
                ))}
              </div>
            )}
            {anime.synopsis && (
              <p className={`synopsis ${full ? 'full' : ''}`} onClick={() => setFull(!full)}>
                {anime.synopsis}
              </p>
            )}
            <InfoTable anime={anime} />
          </div>
        </div>

        <section className="episodes-block">
          <div className="row-head">
            <h2>Серии</h2>
            {source && <span className="muted">{source.episodes.length} шт.</span>}
          </div>
          {sources.loading ? (
            <div className="dub-loading">
              <Spinner size={20} /> Ищем озвучки AniLibria и AnimeVost…
            </div>
          ) : !sources.data?.length ? (
            <Empty title="Серий пока нет" text="Ни один источник не нашёл этот тайтл. Попробуйте позже — переводы появляются после выхода серий.">
              <button className="btn btn-soft" onClick={sources.reload}>
                Искать снова
              </button>
            </Empty>
          ) : (
            <>
              <div className="chips">
                {sources.data.map((s) => (
                  <button
                    key={s.source}
                    className={`chip ${s.source === source?.source ? 'on' : ''}`}
                    onClick={() => {
                      setDub(s.source)
                      selectDub(id, s.source)
                    }}
                  >
                    {s.source}
                    <span className="chip-count">{s.episodes.length}</span>
                  </button>
                ))}
              </div>
              <div className="ep-grid">
                {source?.episodes.map((e) => {
                  const p = progress[`${id}:${e.number}`]
                  const watched = isWatched(p)
                  return (
                    <Link key={e.number} to={`/watch/${id}/${e.number}`} className={`ep ${watched ? 'watched' : ''} ${last?.e === e.number ? 'current' : ''}`} title={e.title || undefined}>
                      <span className="ep-num">{e.number}</span>
                      <span className="ep-label">{e.title || 'серия'}</span>
                      {watched && <ICheck size={14} className="ep-check" />}
                      {p && !watched && (
                        <span className="ep-bar">
                          <span style={{ width: `${fraction(p) * 100}%` }} />
                        </span>
                      )}
                    </Link>
                  )
                })}
              </div>
            </>
          )}
        </section>

        {sim.length > 0 && (
          <Row title="Похожие">
            {sim.map((a) => (
              <AnimeCard key={a.id} anime={a} />
            ))}
          </Row>
        )}
      </div>
      {menu && <ListMenu anime={anime} onClose={() => setMenu(false)} />}
      {trailer && ytTrailer && (
        <Modal title="Трейлер" onClose={() => setTrailer(false)} wide>
          <div className="video-frame">
            <iframe src={`https://www.youtube-nocookie.com/embed/${ytTrailer}?autoplay=1`} title="Трейлер" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen />
          </div>
        </Modal>
      )}
    </div>
  )
}

function InfoTable({ anime }: { anime: Anime }) {
  const rows: [string, string | null | undefined][] = [
    ['Студия', anime.studios?.join(', ')],
    ['Длительность', anime.duration],
    ['Оценки', anime.members ? anime.members.toLocaleString('ru-RU') : null],
  ]
  const shown = rows.filter(([, v]) => v)
  if (!shown.length && !anime.url) return null
  return (
    <dl className="info-table">
      {shown.map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>{v}</dd>
        </div>
      ))}
      {anime.url && (
        <div>
          <dt>Shikimori</dt>
          <dd>
            <a href={anime.url} target="_blank" rel="noreferrer">
              Открыть страницу
            </a>
          </dd>
        </div>
      )}
    </dl>
  )
}
