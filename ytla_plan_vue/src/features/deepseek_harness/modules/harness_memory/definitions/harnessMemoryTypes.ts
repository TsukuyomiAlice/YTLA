export interface HarnessHandoff {
  content: string
  path: string
  history_dir: string
  updated_at: string | null
  archive_count: number
}

export interface HarnessMemoryHistoryItem {
  name: string
  size: number
  updated_at: string | null
}

export interface HarnessMemoryHistory {
  items: HarnessMemoryHistoryItem[]
  count: number
}

export interface HarnessMemoryHistoryDocument {
  name: string
  content: string
  updated_at: string | null
}

export interface HarnessMemoryProtocol {
  title: string
  format: string
  content: string
}

export interface HarnessMemorySaveResult {
  handoff: HarnessHandoff
  archived: string | null
}
