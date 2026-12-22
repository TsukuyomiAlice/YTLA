export function formatAuditTime(value: string | null | undefined): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString()
}

export function formatAuditNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return '0'
  return new Intl.NumberFormat().format(value)
}

export function formatAuditCost(value: number | null | undefined): string {
  const amount = Number(value ?? 0)
  if (!Number.isFinite(amount)) return '¥0.000000'
  if (amount !== 0 && Math.abs(amount) < 0.000001) {
    return `¥${amount.toExponential(3)}`
  }
  return `¥${amount.toFixed(6)}`
}

export function formatAuditCurrencies(run: { currency?: string; cost_original?: number; cost_cny?: number }): string {
  const parts = [`¥${Number(run.cost_cny ?? 0).toFixed(6)}`]
  if (run.currency && run.currency !== 'CNY') {
    parts.push(`${run.currency} ${Number(run.cost_original ?? 0).toFixed(6)}`)
  }
  return parts.join(' / ')
}

export function formatAuditDuration(ms: number | null | undefined): string {
  const value = Number(ms ?? 0)
  if (value < 1000) return `${value} ms`
  const seconds = value / 1000
  if (seconds < 60) return `${seconds.toFixed(1)} s`
  const minutes = Math.floor(seconds / 60)
  const rest = Math.round(seconds % 60)
  return `${minutes}m ${rest}s`
}

export function formatAuditJson(value: unknown): string {
  try {
    return JSON.stringify(value ?? {}, null, 2)
  } catch {
    return String(value ?? '')
  }
}

export function truncateAuditText(value: string | null | undefined, limit = 160): string {
  const text = value || ''
  if (text.length <= limit) return text
  return `${text.slice(0, limit)}…`
}
