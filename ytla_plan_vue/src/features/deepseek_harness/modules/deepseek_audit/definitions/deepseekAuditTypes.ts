export interface DeepseekAuditUsage {
  input_tokens: number
  cache_read_tokens: number
  output_tokens: number
  cache_write_tokens: number
  total_tokens: number
}

export interface DeepseekAuditRun {
  run_id: string
  unique_key?: string
  source: string
  trigger_source: string
  trigger_reason: string
  trigger_events?: unknown[]
  item_id: number | null
  item_title: string
  board_action: string
  user_name: string
  user_kind: string
  account_id?: string | null
  session_id: string | null
  session_link_method: string
  permission_mode: string
  provider: string
  model: string
  region: string
  currency: string
  exchange_rate: number
  status: string
  error_message: string
  prompt_text?: string
  final_answer?: string
  reasoning_text?: string
  prompt_preview?: string
  final_answer_preview?: string
  prompt_chars?: number
  final_answer_chars?: number
  duration_ms: number
  started_at: string
  ended_at: string | null
  created_at: string
  updated_at: string
  api_call_count: number
  input_tokens: number
  cache_read_tokens: number
  output_tokens: number
  cache_write_tokens: number
  total_tokens: number
  cost_original: number
  cost_cny: number
  cost_estimated: boolean
  is_estimated?: boolean
  price_snapshot?: Record<string, any>
  cost_detail?: Record<string, any>
  metadata?: Record<string, any>
  source_ref?: string
  watcher_run_id?: string
  watcher_fingerprint?: string
}

export interface DeepseekAuditStep {
  step_id: number
  run_id: string
  step_index: number
  turn: number | null
  step_number: number | null
  event_seq: number | null
  step_type: string
  timestamp: string | null
  provider: string
  model: string
  region: string
  input_tokens: number
  cache_read_tokens: number
  output_tokens: number
  cache_write_tokens: number
  total_tokens: number
  cost_original: number
  cost_cny: number
  reasoning_text: string
  text_content: string
  tool_calls: unknown[]
  full_message: Record<string, any>
  usage: Record<string, any>
}

export interface DeepseekAuditTraceEvent {
  trace_id: number
  run_id: string
  seq: number | null
  event_time: string | null
  event_type: string
  phase: string
  payload: Record<string, any>
  text_text: string
  tool_name: string
  tool_call_id: string
}

export interface DeepseekAuditRunDetail {
  run: DeepseekAuditRun
  steps: DeepseekAuditStep[]
  trace: DeepseekAuditTraceEvent[]
}

export interface DeepseekAuditAggregate {
  key: string | null
  run_count: number
  api_call_count: number
  input_tokens: number
  cache_read_tokens: number
  output_tokens: number
  cache_write_tokens: number
  total_tokens: number
  cost_cny: number
}

export interface DeepseekAuditPricingSummary {
  default_region: string
  display_currency: string
  exchange_rates_to_cny: Record<string, number>
  regions: Array<{
    region: string
    label: string
    currency: string
    models: Array<{
      model: string
      cache_hit: number
      cache_miss: number
      output: number
      cache_write: number
    }>
  }>
  override_path: string
  override_exists: boolean
  estimated: boolean
}

export interface DeepseekAuditSyncSummary {
  scanned: number
  imported: number
  updated: number
  skipped: number
  skipped_other_workspace: number
  errors: number
  error_details: Array<{ session_id?: string; error: string }>
  started_at: string
  finished_at: string | null
}

export interface DeepseekAuditOverview {
  run_count: number
  api_call_count: number
  input_tokens: number
  cache_read_tokens: number
  output_tokens: number
  cache_write_tokens: number
  total_tokens: number
  cost_cny: number
  last_run_at: string | null
  by_source: DeepseekAuditAggregate[]
  by_trigger_source: DeepseekAuditAggregate[]
  by_model: DeepseekAuditAggregate[]
  by_user: DeepseekAuditAggregate[]
  by_status: DeepseekAuditAggregate[]
  filters: {
    sources: string[]
    models: string[]
    users: string[]
    statuses: string[]
    trigger_sources: string[]
  }
  pricing: DeepseekAuditPricingSummary
  db_path: string
  last_sync: DeepseekAuditSyncSummary | null
  sync?: DeepseekAuditSyncSummary
}

export interface DeepseekAuditRunList {
  items: DeepseekAuditRun[]
  total: number
  limit: number
  offset: number
}

export interface DeepseekAuditFilterState {
  source: string
  status: string
  model: string
  user: string
  item_id: string
  started_after: string
  started_before: string
  q: string
  limit: number
  offset: number
}
