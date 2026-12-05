import { useSyncExternalStore } from 'react'
import { createClient, type SupabaseClient } from '@supabase/supabase-js'
import { ls } from './net'
import { clearAll, exportLibrary, exportProgress, mergeRemote, setOnChange } from './store'

/**
 * Аккаунт Animedroch — тот же сервер Supabase, что и у приложения: вход по почте или юзернейму,
 * регистрация, вход через Google; списки и прогресс синхронизируются с таблицей user_data.
 */
const URL_BASE = (import.meta.env.VITE_SUPABASE_URL as string | undefined) || ''
const ANON = (import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined) || ''

export const configured = URL_BASE.startsWith('https://') && ANON.length > 0

export const supabase: SupabaseClient | null = configured
  ? createClient(URL_BASE, ANON, {
      auth: { flowType: 'pkce', persistSession: true, autoRefreshToken: true, detectSessionInUrl: true, storageKey: 'animedroch-auth' },
    })
  : null

export interface Profile {
  username: string | null
  nickname: string | null
  bio: string | null
  avatarUrl: string | null
  bannerUrl: string | null
  badge: string | null
  level: number | null
  title: string | null
  publicId: number | null
}

export interface AccountState {
  ready: boolean
  userId: string | null
  email: string | null
  profile: Profile | null
  syncing: boolean
  lastSync: number | null
  error: string | null
  needsUsername: boolean
}

let st: AccountState = { ready: !configured, userId: null, email: null, profile: null, syncing: false, lastSync: null, error: null, needsUsername: false }
const listeners = new Set<() => void>()
const set = (patch: Partial<AccountState>) => {
  st = { ...st, ...patch }
  listeners.forEach((l) => l())
}

export const getAccount = () => st
export function useAccount<T>(select: (s: AccountState) => T): T {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l)
      return () => listeners.delete(l)
    },
    () => select(st),
  )
}

// ---------- Вход и регистрация ----------

export const USER_RE = /^[A-Za-z0-9_.]{5,20}$/

export function usernameProblem(name: string): string | null {
  const n = name.trim()
  if (n.length < 5) return 'Юзернейм — минимум 5 символов'
  if (n.length > 20) return 'Юзернейм — максимум 20 символов'
  if (!USER_RE.test(n)) return 'В юзернейме — только латинские буквы, цифры, _ и .'
  return null
}

const FIRST = ['Сонный', 'Неоновый', 'Хитрый', 'Космический', 'Тихий', 'Дерзкий', 'Ленивый', 'Ночной', 'Шустрый', 'Загадочный', 'Весёлый', 'Пушистый', 'Стальной', 'Лунный', 'Огненный', 'Мятный']
const SECOND = ['Енот', 'Тануки', 'Кицунэ', 'Ниндзя', 'Самурай', 'Отаку', 'Сёнен', 'Ронин', 'Дракон', 'Шиноби', 'Котик', 'Сенсей']
const pick = <T,>(a: T[]) => a[Math.floor(Math.random() * a.length)]
export const randomNickname = () => `${pick(FIRST)} ${pick(SECOND)} ${1000 + Math.floor(Math.random() * 9000)}`

function client(): SupabaseClient {
  if (!supabase) throw new Error('Сервер аккаунтов не подключён в этой сборке сайта')
  return supabase
}

function authError(e: { message?: string } | null | undefined): Error {
  const m = (e?.message || '').toLowerCase()
  if (m.includes('invalid login')) return new Error('Неверная почта или пароль')
  if (m.includes('email not confirmed')) return new Error('Подтвердите почту по ссылке из письма')
  if (m.includes('already registered')) return new Error('Эта почта уже зарегистрирована')
  if (m.includes('password should be')) return new Error('Пароль слишком короткий (минимум 6 символов)')
  if (m.includes('rate limit')) return new Error('Слишком много попыток, попробуйте позже')
  return new Error(e?.message || 'Ошибка сервера')
}

/** Вход по почте или юзернейму (почту по юзернейму сервер отдаёт только при верном пароле). */
export async function signIn(login: string, password: string) {
  const sb = client()
  let email = login.trim()
  if (!email.includes('@')) {
    const { data, error } = await sb.rpc('login_email', { login: email, password })
    if (error) throw authError(error)
    email = String(data || '').trim()
    if (!email || email === 'null') throw new Error('Неверный юзернейм или пароль')
  }
  const { error } = await sb.auth.signInWithPassword({ email, password })
  if (error) throw authError(error)
}

/** true — вход выполнен; false — нужно подтвердить почту. */
export async function signUp(email: string, username: string, password: string): Promise<boolean> {
  const sb = client()
  const u = username.trim()
  const problem = usernameProblem(u)
  if (problem) throw new Error(problem)
  if (!(await usernameAvailable(u))) throw new Error(`Юзернейм «${u}» уже занят`)
  const { data, error } = await sb.auth.signUp({
    email: email.trim(),
    password,
    options: { data: { username: u, nickname: randomNickname() }, emailRedirectTo: siteUrl() },
  })
  if (error) throw authError(error)
  return !!data.session
}

export async function signInWithGoogle() {
  const { error } = await client().auth.signInWithOAuth({
    provider: 'google',
    options: { redirectTo: siteUrl(), queryParams: { prompt: 'select_account' } },
  })
  if (error) throw authError(error)
}

export async function signOut() {
  await pushNow().catch(() => undefined)
  await client().auth.signOut({ scope: 'local' })
}

const siteUrl = () => window.location.origin + window.location.pathname

export async function usernameAvailable(name: string): Promise<boolean> {
  const { data, error } = await client().rpc('username_available', { name: name.trim() })
  if (error) throw authError(error)
  return data !== false
}

async function patchRow(fields: Record<string, unknown>) {
  const uid = st.userId
  if (!uid) throw new Error('Войдите в аккаунт')
  const { error } = await client().from('user_data').upsert({ ...fields, user_id: uid }, { onConflict: 'user_id' })
  if (error) throw new Error(error.message?.includes('nickname') ? 'Ник можно менять раз в 7 дней' : error.message || 'Ошибка сервера')
}

export async function setUsername(name: string) {
  const n = name.trim()
  const problem = usernameProblem(n)
  if (problem) throw new Error(problem)
  if (!(await usernameAvailable(n))) throw new Error(`Юзернейм «${n}» уже занят`)
  await patchRow({ username: n })
  let nickname = st.profile?.nickname || null
  if (!nickname) {
    nickname = randomNickname()
    await patchRow({ nickname }).catch(() => undefined)
  }
  set({ needsUsername: false, profile: { ...(st.profile || emptyProfile()), username: n, nickname } })
}

export async function setNickname(name: string) {
  const n = name.trim()
  if (n.length < 2 || n.length > 24) throw new Error('Ник — от 2 до 24 символов')
  await patchRow({ nickname: n })
  set({ profile: { ...(st.profile || emptyProfile()), nickname: n } })
}

const emptyProfile = (): Profile => ({ username: null, nickname: null, bio: null, avatarUrl: null, bannerUrl: null, badge: null, level: null, title: null, publicId: null })

// ---------- Синхронизация ----------

const OWNER_KEY = 'animedroch_owner'
let pulledFor: string | null = null
let running: Promise<void> = Promise.resolve()
let timer: ReturnType<typeof setTimeout> | null = null
let dueAt = 0

type Row = Record<string, any>

async function loadRow(uid: string): Promise<Row | null> {
  const { data, error } = await client().from('user_data').select('*').eq('user_id', uid).maybeSingle()
  if (error) throw new Error(error.message || 'Не удалось загрузить данные')
  return data as Row | null
}

function applyRow(row: Row | null) {
  const s = (k: string) => {
    const v = row?.[k]
    return v == null ? null : String(v).trim() || null
  }
  const profile: Profile = {
    username: s('username'),
    nickname: s('nickname'),
    bio: s('bio'),
    avatarUrl: s('avatar_url'),
    bannerUrl: s('banner_url'),
    badge: s('badge'),
    level: row?.level != null ? Number(row.level) : null,
    title: s('title'),
    publicId: row?.public_id != null ? Number(row.public_id) : null,
  }
  set({ profile, needsUsername: !profile.username })
}

/** Скачать, слить, отправить. Данные игры (уровни, монеты) берутся с сервера как есть — сайт их не меняет. */
function runSync(): Promise<void> {
  const job = running.then(async () => {
    const uid = st.userId
    if (!uid || !supabase) return
    set({ syncing: true })
    try {
      const row = await loadRow(uid)
      if (st.userId !== uid) return
      mergeRemote(row?.library, row?.progress)
      applyRow(row)
      pulledFor = uid
      const game = row?.library?.game
      const library = game !== undefined ? { ...exportLibrary(), game } : exportLibrary()
      const { error } = await supabase
        .from('user_data')
        .upsert({ user_id: uid, library, progress: exportProgress(), updated_at: new Date().toISOString() }, { onConflict: 'user_id' })
      if (error) throw new Error(error.message || 'Ошибка синхронизации')
      if (!row?.nickname && row?.username) await patchRow({ nickname: randomNickname() }).then(() => loadRow(uid).then(applyRow)).catch(() => undefined)
      set({ lastSync: Date.now(), error: null })
    } catch (e) {
      set({ error: (e as Error).message || 'Ошибка синхронизации' })
    } finally {
      set({ syncing: false })
    }
  })
  running = job.catch(() => undefined)
  return job
}

function schedule(ms: number) {
  if (!st.userId) return
  const due = Date.now() + ms
  if (timer && dueAt <= due) return
  if (timer) clearTimeout(timer)
  dueAt = due
  timer = setTimeout(() => {
    timer = null
    void runSync()
  }, ms)
}

export function syncNow() {
  return runSync()
}

export async function pushNow() {
  if (timer) {
    clearTimeout(timer)
    timer = null
  }
  if (st.userId) await runSync()
}

function onSession(uid: string | null, email: string | null) {
  if (uid === st.userId) {
    if (!st.ready) set({ ready: true })
    return
  }
  const owner = ls.get<string | null>(OWNER_KEY, null)
  if (!uid) {
    // Выход: данные принадлежат аккаунту и остаются на сервере.
    if (owner) clearAll()
    ls.remove(OWNER_KEY)
    pulledFor = null
    set({ ready: true, userId: null, email: null, profile: null, lastSync: null, error: null, needsUsername: false })
    return
  }
  if (owner && owner !== uid) clearAll()
  ls.set(OWNER_KEY, uid)
  set({ ready: true, userId: uid, email, profile: null, lastSync: null, error: null })
  void runSync()
}

export function initAccount() {
  setOnChange((kind) => {
    if (pulledFor !== st.userId) return
    schedule(kind === 'library' ? 2000 : 30000)
  })
  if (!supabase) return
  supabase.auth.getSession().then(({ data }) => onSession(data.session?.user.id ?? null, data.session?.user.email ?? null))
  supabase.auth.onAuthStateChange((_event, session) => {
    // Вызовы Supabase внутри обработчика — только после него (иначе клиент может зависнуть).
    setTimeout(() => onSession(session?.user.id ?? null, session?.user.email ?? null), 0)
  })
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden' && timer) void pushNow()
  })
}
