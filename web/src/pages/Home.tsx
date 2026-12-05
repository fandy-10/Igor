import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import type { Anime } from '../lib/types'
import { fraction } from '../lib/types'
import { shikimori, knownMeta } from '../lib/shikimori'
import { aniLibriaLatest } from '../lib/anilibria'
import { editorsPicks, inSection, localGet, sections } from '../lib/catalog'
import { continueWatching, useData } from '../lib/store'
import { AnimeCard, Row, metaLine, useAsync } from '../components/ui'
import { Poster, usePoster } from '../components/Poster'
import { IPlay } from '../components/Icons'

export default function Home() {
  const progress = useData((s) => s)
  const cont = useMemo(() => continueWatching(progress).slice(0, 20), [progress])
  const entries = useData((s) => s.entries)

  const latest = useAsync(() => aniLibriaLatest(24), [])
  const ongoing = useAsync(() => shikimori.seasonNow(), [])
  const popular = useAsync(() => shikimori.popular(), [])
  const top = useAsync(() => shikimori.topAllTime(), [])
  const anons = useAsync(() => shikimori.upcoming(), [])

  const resolve = (id: number): Anime => entries[id]?.anime || localGet(id) || knownMeta(id) || { id, title: `Тайтл #${id}`, genres: [] }

  return (
    <div className="page">
      <Hero />
      {cont.length > 0 && (
        <Row title="Продолжить просмотр">
          {cont.map((p) => {
            const a = resolve(p.a)
            return <AnimeCard key={p.a} anime={a} progress={fraction(p)} sub={`${p.e} серия`} to={`/watch/${p.a}/${p.e}`} />
          })}
        </Row>
      )}
      <Row title="Новые серии в озвучке" loading={latest.loading}>
        {(latest.data || []).map((a) => (
          <AnimeCard key={a.id} anime={a} />
        ))}
      </Row>
      <Row title="Онгоинги сезона" to="/catalog?sort=ongoing" loading={ongoing.loading}>
        {(ongoing.data || []).map((a) => (
          <AnimeCard key={a.id} anime={a} />
        ))}
      </Row>
      <Row title="Популярное" to="/catalog?sort=popular" loading={popular.loading}>
        {(popular.data || []).map((a) => (
          <AnimeCard key={a.id} anime={a} />
        ))}
      </Row>
      {sections.slice(0, 4).map((s) => (
        <Row key={s.key} title={s.title}>
          {inSection(s.key).map((a) => (
            <AnimeCard key={a.id} anime={a} />
          ))}
        </Row>
      ))}
      <Row title="Лучшие за всё время" to="/catalog?sort=top" loading={top.loading}>
        {(top.data || []).map((a) => (
          <AnimeCard key={a.id} anime={a} />
        ))}
      </Row>
      {sections.slice(4).map((s) => (
        <Row key={s.key} title={s.title}>
          {inSection(s.key).map((a) => (
            <AnimeCard key={a.id} anime={a} />
          ))}
        </Row>
      ))}
      <Row title="Скоро выйдет" to="/catalog?sort=anons" loading={anons.loading}>
        {(anons.data || []).map((a) => (
          <AnimeCard key={a.id} anime={a} />
        ))}
      </Row>
    </div>
  )
}

/** Карусель «Выбор редакции» из встроенного каталога. */
function Hero() {
  const picks = useMemo(() => editorsPicks.map(localGet).filter((a): a is Anime => !!a), [])
  const [i, setI] = useState(0)
  useEffect(() => {
    const t = setInterval(() => setI((x) => (x + 1) % picks.length), 7000)
    return () => clearInterval(t)
  }, [picks.length])
  const a = picks[i]
  const bg = usePoster(a)
  const nav = useNavigate()
  if (!a) return null
  return (
    <section className="hero">
      {bg && <div className="hero-bg" style={{ backgroundImage: `url("${bg}")` }} />}
      <div className="hero-shade" />
      <div className="hero-body">
        <Link to={`/anime/${a.id}`} className="hero-poster">
          <Poster anime={a} eager />
        </Link>
        <div className="hero-info">
          <div className="hero-kicker">Выбор редакции</div>
          <h1 className="hero-title">{a.title}</h1>
          <div className="hero-meta">{metaLine(a)}</div>
          <p className="hero-text">{a.synopsis}</p>
          <div className="hero-buttons">
            <button className="btn btn-accent" onClick={() => nav(`/anime/${a.id}?play=1`)}>
              <IPlay size={18} /> Смотреть
            </button>
            <Link to={`/anime/${a.id}`} className="btn btn-soft">
              Подробнее
            </Link>
          </div>
        </div>
      </div>
      <div className="hero-dots">
        {picks.map((p, j) => (
          <button key={p.id} className={j === i ? 'on' : ''} onClick={() => setI(j)} aria-label={p.title} />
        ))}
      </div>
    </section>
  )
}
