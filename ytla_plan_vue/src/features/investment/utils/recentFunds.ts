export interface RecentFund {
  code: string
  name: string
}

export const RECENT_FUND_LIMIT = 20

export function loadRecentFunds(storageKey: string): RecentFund[] {
  try {
    const raw = window.localStorage.getItem(storageKey)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed
      .filter((item) => item && typeof item.code === 'string' && item.code.trim() !== '')
      .map((item) => ({
        code: String(item.code).trim(),
        name: typeof item.name === 'string' ? item.name : ''
      }))
      .slice(0, RECENT_FUND_LIMIT)
  } catch {
    return []
  }
}

export function saveRecentFund(storageKey: string, entry: RecentFund): RecentFund[] {
  const code = String(entry.code || '').trim()
  if (!code) return loadRecentFunds(storageKey)
  const normalized: RecentFund = { code, name: String(entry.name || '').trim() }
  const current = loadRecentFunds(storageKey)
  const next = [normalized, ...current.filter((item) => item.code !== code)].slice(0, RECENT_FUND_LIMIT)
  try {
    window.localStorage.setItem(storageKey, JSON.stringify(next))
  } catch {
    // ignore storage failures (private mode / quota)
  }
  return next
}
