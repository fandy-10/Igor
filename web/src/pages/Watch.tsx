import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import Hls from 'hls.js'
import type { Anime, Episode, EpisodeSource } from '../lib/types'
import { fraction, isWatched } from '../lib/types'
import { shikimori, knownMeta, rememberMeta } from '../lib/shikimori'
import { localGet, mergeLocal } from '../lib/catalog'
import { loadSources, pickSource, selectDub } from '../lib/sources'
import { QUALITIES, pickQuality, preferredQuality, setPreferredQuality } from '../lib/quality'
import { getProgress, updateProgress, useData } from '../lib/store'
import { Empty, Spinner, useAsync } from '../components/ui'
import { IBack, ICheck, IPrev, ISkip } from '../components/Icons'

async function resolveAnime(id: number): Promise<Anime> {
  try {
    return mergeLocal(await shikimori.details(id))
  } catch (e) {
    const fallback = localGet(id) || knownMeta(id)
    if (fallback) return fallback
    throw e
  }
}

export default function Watch() {
  const id = Number(useParams().id)
  const epNum = Number(useParams().ep)
  const nav = useNavigate()
  const details = useAsync(() => resolveAnime(id), [id])
  const anime = details.data
  const sources = useAsync<EpisodeSource[]>(() => (anime ? loadSources(anime) : Promise.resolve([])), [anime?.id])
  const [dub, setDub] = useState<string | null>(null)
  const source = useMemo(() => {
    const list = sources.data || []
    return list.find((s) => s.source === dub) || pickSource(id, list)
  }, [sources.data, dub, id])
  const episode = source?.episodes.find((e) => e.number === epNum) || null
  const idx = source && episode ? source.episodes.indexOf(episode) : -1
  const prev = idx > 0 ? source!.episodes[idx - 1] : null
  const next = source && idx >= 0 && idx < source.episodes.length - 1 ? source.episodes[idx + 1] : null
  const progress = useData((s) => s.progress)

  useEffect(() => {
    if (anime) {
      rememberMeta(anime)
      document.title = `${epNum} серия — ${anime.title}`
    }
    return () => {
      document.title = 'Animedroch — аниме онлайн'
    }
  }, [anime, epNum])

  const goEp = useCallback((n: number) => nav(`/watch/${id}/${n}`, { replace: true }), [id, nav])

  function switchDub(s: EpisodeSource) {
    setDub(s.source)
    selectDub(id, s.source)
    if (!s.episodes.some((e) => e.number === epNum)) {
      const near = s.episodes.reduce((b, e) => (Math.abs(e.number - epNum) < Math.abs(b.number - epNum) ? e : b), s.episodes[0])
      goEp(near.number)
    }
  }

  const loading = details.loading || sources.loading
  return (
    <div className="watch">
      <div className="watch-top">
        <button className="icon-btn" onClick={() => nav(`/anime/${id}`)} aria-label="К тайтлу">
          <IBack />
        </button>
        <div className="watch-heading">
          <Link to={`/anime/${id}`} className="watch-anime">
            {anime?.title || 'Загрузка…'}
          </Link>
          <div className="watch-ep">
            {epNum} серия{episode?.title ? ` · ${episode.title}` : ''}
            {source ? ` · ${source.source}` : ''}
          </div>
        </div>
      </div>

      <div className="player-wrap">
        {loading ? (
          <div className="player-placeholder">
            <Spinner size={42} />
          </div>
        ) : !source ? (
          <div className="player-placeholder">
            <Empty title="Серий не найдено" text={details.error || 'Ни один источник не нашёл этот тайтл.'} />
          </div>
        ) : !episode ? (
          <div className="player-placeholder">
            <Empty title={`${epNum} серии нет в «${source.source}»`}>
              <button className="btn btn-soft" onClick={() => goEp(source.episodes[0].number)}>
                К первой серии
              </button>
            </Empty>
          </div>
        ) : episode.youtubeId || episode.playlistId ? (
          <YouTubePlayer key={`${source.source}-${epNum}`} animeId={id} episode={episode} />
        ) : (
          <VideoPlayer
            key={`${source.source}-${epNum}`}
            animeId={id}
            episode={episode}
            onEnded={() => next && goEp(next.number)}
            otherSources={(sources.data || []).filter((s) => s !== source)}
            onSwitch={switchDub}
          />
        )}
      </div>

      {source && (
        <div className="watch-body">
          <div className="watch-controls">
            <button className="btn btn-soft" disabled={!prev} onClick={() => prev && goEp(prev.number)}>
              <IPrev size={16} /> Назад
            </button>
            <button className="btn btn-soft" disabled={!next} onClick={() => next && goEp(next.number)}>
              Следующая <ISkip size={16} />
            </button>
            <div className="grow" />
            {(sources.data || []).length > 1 && (
              <div className="seg">
                {(sources.data || []).map((s) => (
                  <button key={s.source} className={s.source === source.source ? 'on' : ''} onClick={() => switchDub(s)}>
                    {s.source}
                  </button>
                ))}
              </div>
            )}
          </div>
          <div className="ep-grid ep-grid-compact">
            {source.episodes.map((e) => {
              const p = progress[`${id}:${e.number}`]
              const watched = isWatched(p)
              return (
                <button key={e.number} className={`ep ${watched ? 'watched' : ''} ${e.number === epNum ? 'current' : ''}`} onClick={() => goEp(e.number)} title={e.title || undefined}>
                  <span className="ep-num">{e.number}</span>
                  {watched && <ICheck size={14} className="ep-check" />}
                  {p && !watched && (
                    <span className="ep-bar">
                      <span style={{ width: `${fraction(p) * 100}%` }} />
                    </span>
                  )}
                </button>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}

function YouTubePlayer({ animeId, episode }: { animeId: number; episode: Episode }) {
  useEffect(() => {
    // У встроенного YouTube нет доступа к позиции — отмечаем, что серию открывали.
    if (!getProgress(animeId, episode.number)) updateProgress(animeId, episode.number, 1, 0)
  }, [animeId, episode.number])
  const src = episode.youtubeId
    ? `https://www.youtube-nocookie.com/embed/${episode.youtubeId}?autoplay=1&rel=0`
    : `https://www.youtube-nocookie.com/embed/videoseries?list=${episode.playlistId}&index=${episode.playlistIndex ?? 0}&autoplay=1&rel=0`
  return (
    <div className="video-frame">
      <iframe src={src} title={`${episode.number} серия`} allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen />
    </div>
  )
}

/** https-вариант http-ссылки: сайт открыт по https, и браузер не загрузит видео по http. */
const httpsOf = (u: string) => (u.startsWith('http://') && location.protocol === 'https:' ? 'https://' + u.slice(7) : u)

function VideoPlayer({
  animeId,
  episode,
  onEnded,
  otherSources,
  onSwitch,
}: {
  animeId: number
  episode: Episode
  onEnded: () => void
  otherSources: EpisodeSource[]
  onSwitch: (s: EpisodeSource) => void
}) {
  const video = useRef<HTMLVideoElement>(null)
  const [quality, setQuality] = useState(() => pickQuality(episode.streams, preferredQuality()))
  const [error, setError] = useState<string | null>(null)
  const [time, setTime] = useState(0)
  const [buffering, setBuffering] = useState(true)
  const resumeAt = useRef<number | null>(null)
  const lastSave = useRef(0)
  const url = quality != null ? episode.streams[quality] : null
  const available = QUALITIES.filter((q) => episode.streams[q])

  // Где остановились в прошлый раз (если серия не досмотрена).
  useEffect(() => {
    const p = getProgress(animeId, episode.number)
    resumeAt.current = p && !isWatched(p) && p.p > 5 ? p.p : null
  }, [animeId, episode.number])

  const save = useCallback(
    (force = false) => {
      const v = video.current
      if (!v || !v.duration || !Number.isFinite(v.duration)) return
      const now = Date.now()
      if (!force && now - lastSave.current < 5000) return
      lastSave.current = now
      updateProgress(animeId, episode.number, v.currentTime, v.duration)
    },
    [animeId, episode.number],
  )

  // Источник: HLS через hls.js (или нативно в Safari), MP4 — напрямую с попыткой https.
  useEffect(() => {
    const v = video.current
    if (!v || !url) return
    setError(null)
    setBuffering(true)
    let hls: Hls | null = null
    let triedHttp = false
    const isHls = url.includes('.m3u8')
    const onErr = () => {
      if (!isHls && !triedHttp && httpsOf(url) !== url) {
        triedHttp = true
        v.src = url
        v.play().catch(() => undefined)
        return
      }
      setError('Видео не загрузилось')
    }
    if (isHls && Hls.isSupported()) {
      hls = new Hls({ maxBufferLength: 40, startPosition: resumeAt.current ?? -1 })
      hls.on(Hls.Events.ERROR, (_e, data) => {
        if (!data.fatal) return
        if (data.type === Hls.ErrorTypes.MEDIA_ERROR) hls?.recoverMediaError()
        else setError(data.type === Hls.ErrorTypes.NETWORK_ERROR ? 'Сервер видео недоступен из браузера' : 'Видео не загрузилось')
      })
      hls.loadSource(url)
      hls.attachMedia(v)
    } else {
      v.src = isHls ? url : httpsOf(url)
    }
    v.addEventListener('error', onErr)
    v.play().catch(() => undefined)
    return () => {
      v.removeEventListener('error', onErr)
      hls?.destroy()
      v.removeAttribute('src')
      v.load()
    }
  }, [url])

  useEffect(() => () => save(true), [save])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const v = video.current
      const t = e.target as HTMLElement
      if (!v || t.tagName === 'INPUT' || t.tagName === 'TEXTAREA') return
      if (e.key === 'ArrowRight') v.currentTime = Math.min(v.duration || 0, v.currentTime + 10)
      else if (e.key === 'ArrowLeft') v.currentTime = Math.max(0, v.currentTime - 10)
      else if (e.key === ' ' && t === document.body) v.paused ? v.play() : v.pause()
      else if (e.key.toLowerCase() === 'f' || e.key.toLowerCase() === 'а') {
        if (document.fullscreenElement) document.exitFullscreen()
        else v.parentElement?.requestFullscreen?.()
      } else return
      e.preventDefault()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  function changeQuality(q: number) {
    const v = video.current
    if (v && v.currentTime > 1) resumeAt.current = v.currentTime
    setPreferredQuality(q)
    setQuality(q)
  }

  const op = episode.opening
  const inOpening = !!op && time >= op[0] && time < op[1] - 1

  return (
    <div className="video-box">
      <video
        ref={video}
        controls
        playsInline
        preload="auto"
        poster={episode.previewUrl || undefined}
        onLoadedMetadata={(e) => {
          const v = e.currentTarget
          if (resumeAt.current && Math.abs(v.currentTime - resumeAt.current) > 3) v.currentTime = resumeAt.current
          resumeAt.current = null
        }}
        onTimeUpdate={(e) => {
          setTime(e.currentTarget.currentTime)
          save()
        }}
        onWaiting={() => setBuffering(true)}
        onPlaying={() => setBuffering(false)}
        onCanPlay={() => setBuffering(false)}
        onPause={() => save(true)}
        onEnded={() => {
          save(true)
          onEnded()
        }}
      />
      {buffering && !error && (
        <div className="video-spinner">
          <Spinner size={44} />
        </div>
      )}
      {inOpening && (
        <button className="skip-btn" onClick={() => video.current && (video.current.currentTime = op![1])}>
          Пропустить опенинг <ISkip size={16} />
        </button>
      )}
      {available.length > 1 && !error && (
        <div className="quality">
          {available.map((q) => (
            <button key={q} className={q === quality ? 'on' : ''} onClick={() => changeQuality(q)}>
              {q}p
            </button>
          ))}
        </div>
      )}
      {error && (
        <div className="video-error">
          <div className="video-error-title">{error}</div>
          <div className="video-error-text">
            Попробуйте другое качество или озвучку. Если не помогает — источник не разрешает воспроизведение на сайтах; в приложении Animedroch он работает.
          </div>
          <div className="video-error-actions">
            {available
              .filter((q) => q !== quality)
              .map((q) => (
                <button key={q} className="btn btn-soft" onClick={() => changeQuality(q)}>
                  {q}p
                </button>
              ))}
            {otherSources.map((s) => (
              <button key={s.source} className="btn btn-accent" onClick={() => onSwitch(s)}>
                {s.source}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
