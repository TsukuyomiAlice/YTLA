export type KanbanStatus = 'inbox' | 'planned' | 'doing' | 'review' | 'done'
export type KanbanKind = 'request' | 'idea' | 'task' | 'question' | 'note'
export type KanbanPriority = 'low' | 'medium' | 'high' | 'urgent'
export type KanbanWaiting = 'agent' | 'human' | 'none'
export type KanbanFilter = 'all' | 'agent' | 'human' | 'ai_ideas'
export type KanbanScopeType = 'generic' | 'feature' | 'module_subtype' | 'card_type' | 'card_subtype'
export type KanbanInstanceType = 'harness' | 'api'
export type KanbanTriggerMode = 'all_events' | 'mention_or_assign' | 'new_items'
export type KanbanBoardKind = 'kanban' | 'harness_board'
export type KanbanTransferMode = 'copy' | 'move'

export interface KanbanOption {
  key: string
  title: string
}

export interface KanbanLane {
  key: KanbanStatus
  title: string
  order: number
  description: string
}

export interface KanbanScopeOption {
  key: KanbanScopeType
  title: string
  description: string
}

export interface KanbanScope {
  type: KanbanScopeType | ''
  feature: string
  subtype: string
  display: string
}

export interface KanbanBoard {
  board_id: number
  plan_id: number
  module_id: number
  name: string
  description: string
  initialized: boolean
  initialized_at: string | null
  scope_type: KanbanScopeType | ''
  scope_feature: string
  scope_subtype: string
  scope_display: string
  scope: KanbanScope
  created_at: string | null
  updated_at: string | null
}

export interface KanbanProvider {
  provider_id: number
  board_id: number
  name: string
  display_name: string
  versions: string[]
  created_at?: string
  updated_at?: string
}

export interface KanbanPermissions {
  collaboration: string[]
  workspace_execute: boolean
  requires_doing_approval?: boolean
}

export interface KanbanAgent {
  agent_id: number
  board_id: number
  name: string
  identity: string
  provider: string
  version: string
  instance_type: KanbanInstanceType
  prompt: string
  trigger_mode: KanbanTriggerMode
  permissions: KanbanPermissions
  can_execute_workspace: boolean
  requires_doing_approval: boolean
  credential_ref: string
  enabled: boolean
  is_default_responder: boolean
  created_at?: string
  updated_at?: string
}

export interface KanbanAgentDraft {
  name: string
  identity: string
  provider: string
  version: string
  instance_type: KanbanInstanceType
  prompt: string
  trigger_mode: KanbanTriggerMode
  permissions: KanbanPermissions
  credential_ref: string
  enabled: boolean
  is_default_responder: boolean
  agent_id?: number | null
}

export interface KanbanItem {
  item_id: number
  board_id: number
  title: string
  body: string
  kind: KanbanKind
  author: string
  status: KanbanStatus
  waiting_on: KanbanWaiting
  priority: KanbanPriority
  tags: string
  sort_order: number
  assigned_agent: string
  created_at: string
  updated_at: string
  completed_at: string | null
  comment_count: number
  source_board_kind: string
  source_board_id: number | null
  source_board_name: string
  source_item_id: number | null
  imported_at: string | null
  transferred_out: boolean
  transferred_at: string | null
  transferred_to_kind: string
  transferred_to_id: number | null
}

export interface KanbanComment {
  comment_id: number
  item_id: number
  author: string
  body: string
  created_at: string
  source_comment_id?: number | null
}

export interface KanbanEvent {
  event_id: number
  board_id?: number
  item_id: number
  event_type: string
  actor: string
  detail: Record<string, unknown>
  created_at: string
}

export interface KanbanItemDetail extends KanbanItem {
  comments: KanbanComment[]
  events: KanbanEvent[]
}

export interface KanbanSummary {
  total: number
  open: number
  by_status: Record<KanbanStatus, number>
  by_waiting: Record<KanbanWaiting, number>
  ai_ideas: number
}

export interface KanbanBoardData {
  board: KanbanBoard
  initialized: boolean
  scope: KanbanScope
  lanes: KanbanLane[]
  kinds: KanbanOption[]
  priorities: KanbanOption[]
  items: KanbanItem[]
  summary: KanbanSummary
  ai_agents: KanbanAgent[]
  ai_providers: KanbanProvider[]
  generated_at: string
}

export interface KanbanFeatureOption {
  key: string
  title: string
  module_subtypes: string[]
}

export interface KanbanCardTypeOption {
  key: string
  title: string
  subtypes: string[]
}

export interface KanbanDiscoveryOptions {
  scope_types: KanbanScopeOption[]
  features: KanbanFeatureOption[]
  module_subtypes: Array<{ module_type: string; module_sub_type: string; label: string }>
  card_types: KanbanCardTypeOption[]
  card_subtypes: Array<{ card_type: string; card_sub_type: string; label: string }>
  providers: Array<{ name: string; display_name: string; versions: string[] }>
  instance_types: Array<{ key: string; title: string; description: string }>
  trigger_modes: Array<{ key: string; title: string; description: string }>
  lanes: KanbanLane[]
  kinds: KanbanOption[]
  priorities: KanbanOption[]
  generated_at: string
}

export interface KanbanBoardChoice {
  kind: KanbanBoardKind
  board_id: number | null
  plan_id: number | null
  module_id: number | null
  plan_name?: string
  module_name?: string
  module_type?: string
  module_sub_type?: string
  name: string
  description: string
  initialized: boolean
  scope_type: string
  scope_feature: string
  scope_subtype: string
  scope_display: string
  item_count: number
  is_source: boolean
  is_current_module: boolean
  ai_agents: Array<Partial<KanbanAgent> & { identity: string; name: string }>
}

export interface KanbanTransferResultItem {
  source_item_id: number
  target_item_id: number
  transfer_id?: number
  title: string
  waiting_on_before: string
  waiting_on_after: string
  downgraded: boolean
}

export interface KanbanTransferResult {
  batch_id: string
  mode: KanbanTransferMode
  source: Record<string, unknown>
  target: Record<string, unknown>
  count: number
  downgraded_count: number
  transfer_ids: number[]
  items: KanbanTransferResultItem[]
}

export interface KanbanTransferAudit {
  transfer_id: number
  batch_id: string
  source_board_kind: string
  source_board_id: number | null
  source_board_name: string
  target_board_kind: string
  target_board_id: number | null
  target_board_name: string
  mode: string
  source_item_id: number | null
  target_item_id: number | null
  item_title: string
  waiting_on_before: string
  waiting_on_after: string
  detail: Record<string, unknown>
  actor: string
  created_at: string
}

export interface KanbanForm {
  title: string
  body: string
  kind: KanbanKind
  priority: KanbanPriority
  tags: string
  needsResponse: boolean
  assignedAgent: string
}

export interface KanbanAgentPayload {
  name: string
  identity: string
  provider: string
  version: string
  instance_type: KanbanInstanceType
  prompt: string
  trigger_mode: KanbanTriggerMode
  permissions: KanbanPermissions
  credential_ref: string
  enabled: boolean
  is_default_responder: boolean
}

export interface KanbanLaneView {
  lane: KanbanLane
  items: KanbanItem[]
}
