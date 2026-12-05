/** fetch с таймаутом: JSON или null при 404. */
export async function getJson<T = unknown>(url: string, init?: RequestInit, timeoutMs = 15000): Promise<T | null> {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), timeoutMs)
  try {
    const res = await fetch(url, { ...init, signal: ctrl.signal, headers: { Accept: 'application/json', ...(init?.headers || {}) } })
    if (res.status === 404) return null
    if (!res.ok) throw new HttpError(res.status)
    const text = (await res.text()).trim()
    return text ? (JSON.parse(text) as T) : null
  } finally {
    clearTimeout(timer)
  }
}

export class HttpError extends Error {
  constructor(public code: number) {
    super(`Сервер ответил ${code}`)
  }
}

/** POST в формате формы (как в приложении для AnimeVost) — простой запрос без preflight. */
export function postForm<T = unknown>(url: string, form: Record<string, string>): Promise<T | null> {
  return getJson<T>(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
    body: new URLSearchParams(form).toString(),
  })
}

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

/** Небольшое хранилище в localStorage с безопасным JSON. */
export const ls = {
  get<T>(key: string, fallback: T): T {
    try {
      const raw = localStorage.getItem(key)
      return raw == null ? fallback : (JSON.parse(raw) as T)
    } catch {
      return fallback
    }
  },
  set(key: string, value: unknown) {
    try {
      localStorage.setItem(key, JSON.stringify(value))
    } catch {
      /* переполнение хранилища — не критично */
    }
  },
  remove(key: string) {
    try {
      localStorage.removeItem(key)
    } catch {
      /* ignore */
    }
  },
}
