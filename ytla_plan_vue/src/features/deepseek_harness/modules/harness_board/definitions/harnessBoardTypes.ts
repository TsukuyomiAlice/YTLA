export type BoardStatus = 'inbox' | 'planned' | 'doing' | 'review' | 'done'
export type BoardKind = 'request' | 'idea' | 'task' | 'question' | 'note'
export type BoardPriority = 'low' | 'medium' | 'high' | 'urgent'
export type BoardAuthor = string
export type BoardWaiting = 'agent' | 'human' | 'none'
export type BoardFilter = 'all' | 'agent' | 'human' | 'ideas'

export interface BoardMeta {
  board_name: string
  board_description: string
  schema_version: string
  agent_protocol_version: string
  created_at: string | null
}

export interface BoardLane {
  key: BoardStatus
  title: string
  order: number
  description: string
}

export interface BoardOption {
  key: string
  title: string
}

export interface BoardItem {
  item_id: number
  title: string
  body: string
  kind: BoardKind
  author: BoardAuthor
  status: BoardStatus
  waiting_on: BoardWaiting
  priority: BoardPriority
  tags: string
  sort_order: number
  created_at: string
  updated_at: string
  completed_at: string | null
  comment_count: number
  assigned_agent?: string
  source_board_kind?: string
  source_board_id?: number | null
  source_board_name?: string
  source_item_id?: number | null
  imported_at?: string | null
}

export interface BoardComment {
  comment_id: number
  item_id: number
  author: BoardAuthor
  body: string
  created_at: string
}

export interface BoardEvent {
  event_id: number
  item_id: number
  event_type: string
  actor: string
  detail: Record<string, unknown>
  created_at: string
}

export interface BoardItemDetail extends BoardItem {
  comments: BoardComment[]
  events?: BoardEvent[]
}

export interface BoardSummary {
  total: number
  open: number
  by_status: Record<BoardStatus, number>
  by_waiting: Record<BoardWaiting, number>
  deepseek_ideas: number
}

export interface BoardData {
  meta: BoardMeta
  lanes: BoardLane[]
  kinds: BoardOption[]
  priorities: BoardOption[]
  items: BoardItem[]
  summary: BoardSummary
  generated_at: string
}

export interface BoardLaneView {
  lane: BoardLane
  items: BoardItem[]
}

export interface BoardProtocol {
  title: string
  version: string
  format: string
  content: string
}

export interface BoardForm {
  title: string
  body: string
  kind: BoardKind
  priority: BoardPriority
  tags: string
  needsResponse: boolean
}

export interface BoardCommentPayload {
  body: string
  notify_agent: boolean
}

export interface BoardTransferTarget {
  kind: 'kanban' | 'harness_board'
  board_id: number | null
  plan_id: number | null
  module_id: number | null
  plan_name?: string
  module_name?: string
  name: string
  description: string
  initialized: boolean
  scope_display: string
  item_count: number
  is_source: boolean
}

export interface BoardTransferResultItem {
  source_item_id: number
  target_item_id: number
  transfer_id?: number
  title: string
  waiting_on_before: string
  waiting_on_after: string
  downgraded: boolean
}

export interface BoardTransferResult {
  batch_id: string
  mode: 'copy' | 'move'
  source: Record<string, unknown>
  target: Record<string, unknown>
  count: number
  downgraded_count: number
  transfer_ids: number[]
  items: BoardTransferResultItem[]
}
