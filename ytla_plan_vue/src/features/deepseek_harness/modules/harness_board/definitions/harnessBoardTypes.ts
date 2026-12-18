export type BoardStatus = 'inbox' | 'planned' | 'doing' | 'review' | 'done'
export type BoardKind = 'request' | 'idea' | 'task' | 'question' | 'note'
export type BoardPriority = 'low' | 'medium' | 'high' | 'urgent'
export type BoardAuthor = 'human' | 'deepseek_harness'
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
}

export interface BoardComment {
  comment_id: number
  item_id: number
  author: BoardAuthor
  body: string
  created_at: string
}

export interface BoardItemDetail extends BoardItem {
  comments: BoardComment[]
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
