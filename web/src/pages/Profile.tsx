import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { STATUSES, isWatched } from '../lib/types'
import { favoritesOf, listOf, useData } from '../lib/store'
import {
  configured,
  setNickname,
  setUsername,
  signIn,
  signInWithGoogle,
  signOut,
  signUp,
  syncNow,
  useAccount,
  usernameProblem,
} from '../lib/account'
import { QUALITIES, preferredQuality, setPreferredQuality } from '../lib/quality'
import { Modal, Spinner, toast } from '../components/ui'
import { IDownload, IEdit, IGoogle, ILogout, ISync } from '../components/Icons'

export const APK_URL = 'https://github.com/fandy-10/Igor/releases/download/animedroch-latest/Animedroch.apk'

const rank = (level: number) =>
  level >= 50 ? 'Ками' : level >= 40 ? 'Легенда' : level >= 30 ? 'Сёгун' : level >= 20 ? 'Сенсей' : level >= 15 ? 'Знаток' : level >= 10 ? 'Отаку' : level >= 6 ? 'Любитель' : level >= 3 ? 'Зритель' : 'Новичок'

const tierColor = (level: number) =>
  level >= 50 ? '#F2C14E' : level >= 40 ? '#F2638F' : level >= 30 ? '#A78BFA' : level >= 20 ? '#60A5FA' : level >= 10 ? '#4ADE80' : '#A3A3AD'

export default function Profile() {
  const acc = useAccount((s) => s)
  if (!acc.ready) return <div className="page center"><Spinner size={40} /></div>
  return <div className="page profile-page">{acc.userId ? <Me /> : <Auth />}<Settings /></div>
}

function Me() {
  const acc = useAccount((s) => s)
  const data = useData((s) => s)
  const [nickOpen, setNickOpen] = useState(false)
  const p = acc.profile
  const level = p?.level || 1
  const stats = useMemo(() => {
    const items = Object.values(data.progress)
    const eps = items.filter((x) => isWatched(x)).length
    const minutes = Math.round(items.reduce((s, x) => s + Math.min(x.p, x.d || x.p), 0) / 60)
    return { eps, hours: Math.floor(minutes / 60), minutes: minutes % 60 }
  }, [data.progress])

  return (
    <>
      <section className="profile-card">
        <div className="profile-banner" style={p?.bannerUrl ? { backgroundImage: `url("${p.bannerUrl}")` } : undefined} />
        <div className="profile-main">
          <div className="avatar-xl" style={{ boxShadow: `0 0 0 3px ${tierColor(level)}` }}>
            {p?.avatarUrl ? <img src={p.avatarUrl} alt="" referrerPolicy="no-referrer" /> : <span>{(p?.nickname || acc.email || '?').slice(0, 1).toUpperCase()}</span>}
          </div>
          <div className="profile-name">
            {p?.nickname || 'Без ника'}
            <button className="icon-btn" onClick={() => setNickOpen(true)} aria-label="Сменить ник">
              <IEdit size={16} />
            </button>
          </div>
          <div className="profile-user">
            {p?.username ? `@${p.username}` : acc.email}
            {p?.publicId ? <span className="muted"> · ID {p.publicId}</span> : null}
          </div>
          <div className="profile-badges">
            <span className="level-badge" style={{ background: tierColor(level) }}>
              {level}
            </span>
            <span className="muted">{rank(level)}</span>
            {p?.badge === 'developer' && <span className="tag tag-dev">Разработчик</span>}
          </div>
          {p?.bio && <p className="profile-bio">{p.bio}</p>}
        </div>
        <div className="stat-row">
          {STATUSES.slice(0, 3).map((s) => (
            <Link key={s.key} to={`/lists?tab=${s.key}`} className="stat">
              <b style={{ color: s.color }}>{listOf(data, s.key).length}</b>
              <span>{s.title}</span>
            </Link>
          ))}
          <Link to="/lists?tab=fav" className="stat">
            <b style={{ color: 'var(--accent)' }}>{favoritesOf(data).length}</b>
            <span>Любимое</span>
          </Link>
          <div className="stat">
            <b>{stats.eps}</b>
            <span>Серий</span>
          </div>
          <div className="stat">
            <b>{stats.hours}ч {stats.minutes}м</b>
            <span>Просмотрено</span>
          </div>
        </div>
      </section>

      {acc.needsUsername && <UsernameForm />}

      <section className="panel">
        <div className="panel-row">
          <div className="grow">
            <div className="panel-title">Синхронизация с приложением</div>
            <div className="muted small">
              {acc.syncing ? 'Синхронизация…' : acc.error ? `Ошибка: ${acc.error}` : acc.lastSync ? `Обновлено в ${new Date(acc.lastSync).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}` : 'Ещё не синхронизировано'}
            </div>
          </div>
          <button className="btn btn-soft" onClick={() => void syncNow()} disabled={acc.syncing}>
            <ISync size={16} /> Обновить
          </button>
        </div>
        <div className="muted small">Списки, подборки и прогресс серий общие с приложением. Уровни, монеты, лавка, чат и друзья — пока только в приложении.</div>
        <div className="panel-row">
          <div className="grow" />
          <button
            className="btn btn-ghost"
            onClick={async () => {
              await signOut()
              toast('Вы вышли из аккаунта')
            }}
          >
            <ILogout size={16} /> Выйти
          </button>
        </div>
      </section>
      {nickOpen && <NickDialog current={p?.nickname || ''} onClose={() => setNickOpen(false)} />}
    </>
  )
}

function NickDialog({ current, onClose }: { current: string; onClose: () => void }) {
  const [name, setName] = useState(current)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  return (
    <Modal title="Сменить ник" onClose={onClose}>
      <form
        onSubmit={async (e) => {
          e.preventDefault()
          setBusy(true)
          setErr(null)
          try {
            await setNickname(name)
            toast('Ник изменён')
            onClose()
          } catch (x) {
            setErr((x as Error).message)
          } finally {
            setBusy(false)
          }
        }}
      >
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} maxLength={24} autoFocus />
        <div className="muted small">Ник можно менять раз в 7 дней.</div>
        {err && <div className="form-error">{err}</div>}
        <div className="modal-actions">
          <button type="button" className="btn btn-soft" onClick={onClose}>
            Отмена
          </button>
          <button className="btn btn-accent" disabled={busy || name.trim().length < 2}>
            Сохранить
          </button>
        </div>
      </form>
    </Modal>
  )
}

function UsernameForm() {
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  return (
    <section className="panel">
      <div className="panel-title">Придумайте юзернейм</div>
      <div className="muted small">По нему вас найдут друзья и можно входить вместо почты. Задаётся один раз.</div>
      <form
        className="inline-form"
        onSubmit={async (e) => {
          e.preventDefault()
          setBusy(true)
          setErr(null)
          try {
            await setUsername(name)
            toast('Юзернейм сохранён')
          } catch (x) {
            setErr((x as Error).message)
          } finally {
            setBusy(false)
          }
        }}
      >
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="latin_name" maxLength={20} />
        <button className="btn btn-accent" disabled={busy || !!usernameProblem(name)}>
          Сохранить
        </button>
      </form>
      {err && <div className="form-error">{err}</div>}
    </section>
  )
}

function Auth() {
  const [mode, setMode] = useState<'in' | 'up'>('in')
  const [login, setLogin] = useState('')
  const [email, setEmail] = useState('')
  const [username, setUser] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const [confirm, setConfirm] = useState<string | null>(null)

  if (!configured) {
    return (
      <section className="panel auth">
        <div className="panel-title">Аккаунт недоступен</div>
        <div className="muted">Сервер аккаунтов не подключён в этой сборке сайта. Смотреть аниме можно и без входа — списки и прогресс сохранятся в браузере.</div>
      </section>
    )
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setErr(null)
    try {
      if (mode === 'in') await signIn(login, password)
      else {
        const loggedIn = await signUp(email, username, password)
        if (!loggedIn) setConfirm(email.trim())
      }
    } catch (x) {
      setErr((x as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (confirm) {
    return (
      <section className="panel auth">
        <div className="panel-title">Подтвердите почту</div>
        <div className="muted">Мы отправили письмо на {confirm}. Перейдите по ссылке из письма — и войдите здесь.</div>
        <button className="btn btn-accent" onClick={() => { setConfirm(null); setMode('in'); setLogin(confirm) }}>
          Ко входу
        </button>
      </section>
    )
  }

  return (
    <section className="panel auth">
      <div className="auth-logo">A</div>
      <h1 className="auth-title">{mode === 'in' ? 'Вход в Animedroch' : 'Регистрация'}</h1>
      <div className="muted small center-text">Тот же аккаунт, что и в приложении: списки, подборки и прогресс — на всех устройствах.</div>
      <div className="seg seg-full">
        <button className={mode === 'in' ? 'on' : ''} onClick={() => setMode('in')}>
          Вход
        </button>
        <button className={mode === 'up' ? 'on' : ''} onClick={() => setMode('up')}>
          Регистрация
        </button>
      </div>
      <form onSubmit={submit} className="auth-form">
        {mode === 'in' ? (
          <input className="input" value={login} onChange={(e) => setLogin(e.target.value)} placeholder="Почта или юзернейм" autoComplete="username" required />
        ) : (
          <>
            <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Почта" autoComplete="email" required />
            <input className="input" value={username} onChange={(e) => setUser(e.target.value)} placeholder="Юзернейм (латиница, 5–20)" maxLength={20} autoComplete="username" required />
          </>
        )}
        <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Пароль" autoComplete={mode === 'in' ? 'current-password' : 'new-password'} minLength={6} required />
        {err && <div className="form-error">{err}</div>}
        <button className="btn btn-accent btn-lg" disabled={busy}>
          {busy ? <Spinner size={18} /> : mode === 'in' ? 'Войти' : 'Создать аккаунт'}
        </button>
      </form>
      <div className="divider">или</div>
      <button
        className="btn btn-soft btn-lg"
        onClick={() => signInWithGoogle().catch((x) => setErr((x as Error).message))}
      >
        <IGoogle /> Войти через Google
      </button>
    </section>
  )
}

function Settings() {
  const [q, setQ] = useState(preferredQuality())
  return (
    <section className="panel">
      <div className="panel-row">
        <div className="grow">
          <div className="panel-title">Качество видео</div>
          <div className="muted small">Если выбранного нет — ближайшее ниже.</div>
        </div>
        <div className="seg">
          {QUALITIES.map((x) => (
            <button key={x} className={x === q ? 'on' : ''} onClick={() => { setPreferredQuality(x); setQ(x) }}>
              {x}p
            </button>
          ))}
        </div>
      </div>
      <div className="panel-row">
        <div className="grow">
          <div className="panel-title">Приложение для Android</div>
          <div className="muted small">Чат, друзья, уровни и лавка — в приложении.</div>
        </div>
        <a className="btn btn-soft" href={APK_URL}>
          <IDownload size={16} /> Скачать APK
        </a>
      </div>
    </section>
  )
}
