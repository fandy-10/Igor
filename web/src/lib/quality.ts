import { ls } from './net'

export const QUALITIES = [1080, 720, 480]

export function preferredQuality(): number {
  return ls.get('quality', 1080)
}

export function setPreferredQuality(q: number) {
  ls.set('quality', q)
}

/** Поток нужного качества, иначе ближайший доступный (сначала ниже, потом выше) — как в приложении. */
export function pickQuality(streams: Record<number, string>, quality = preferredQuality()): number | null {
  if (streams[quality]) return quality
  const lower = QUALITIES.filter((q) => q < quality).find((q) => streams[q])
  if (lower) return lower
  const higher = [...QUALITIES].reverse().find((q) => streams[q])
  if (higher) return higher
  const any = Object.keys(streams).map(Number)[0]
  return any ?? null
}
