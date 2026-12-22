export interface TransactionTypeOption {
  value: string
  label: string
}

export const TRANSACTION_TYPE_OPTIONS: TransactionTypeOption[] = [
  { value: '01', label: '新增买入交易 (01)' },
  { value: '11', label: '新增卖出交易 (11)' },
  { value: '21', label: '新增份额变动 (21)' },
  { value: '31', label: '新增份额分红 (31)' },
  { value: '41', label: '新增现金分红 (41)' }
]

const CATEGORY_LABELS: Record<string, string> = {
  '0': '买入',
  '1': '卖出',
  '2': '份额变动',
  '3': '份额分红',
  '4': '现金分红'
}

const STATUS_LABELS: Record<string, string> = {
  '1': '新增',
  '8': '已确认',
  '9': '已完成'
}

export function getTransactionCategoryLabel(type: string): string {
  return CATEGORY_LABELS[String(type).charAt(0)] || '未知类别'
}

export function getTransactionStatusLabel(type: string): string {
  return STATUS_LABELS[String(type).charAt(1)] || '未知状态'
}

export function getTransactionTypeLabel(type: string): string {
  const value = String(type)
  return `${getTransactionCategoryLabel(value)} · ${getTransactionStatusLabel(value)} (${value})`
}

export function replaceStatusSuffix(type: string, suffix: string): string {
  const value = String(type)
  return `${value.charAt(0)}${suffix}`
}

export function getTodayDateString(): string {
  const now = new Date()
  const year = now.getFullYear()
  const month = `${now.getMonth() + 1}`.padStart(2, '0')
  const day = `${now.getDate()}`.padStart(2, '0')
  return `${year}-${month}-${day}`
}
