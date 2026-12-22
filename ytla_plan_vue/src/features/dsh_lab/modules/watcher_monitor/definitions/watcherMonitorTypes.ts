export interface WatcherMonitorDailyIdea {
  today: string
  timezone: string
  max_daily_quota: number
  is_today: boolean
  today_status: string
  today_count: number
  remaining_quota: number
}

export interface WatcherMonitorInflightEvent {
  run_id: string | null
  pid: number | null
  event_id: number | null
  event_ids: number[]
  item_id: number | null
  action: string | null
  started_at: string | null
  fingerprint: string | null
  age_seconds: number | null
}

export interface WatcherMonitorProcessedEvents {
  count: number
  last_processed_at: string | null
}

export interface WatcherMonitorLogTail {
  exists: boolean
  requested_lines: number
  returned_lines: number
  shortened_lines: number
  max_lines: number
  max_line_chars: number
  lines: string[]
}

export interface WatcherMonitorStatus {
  exists: boolean
  parse_error: string | null
  last_event_id: number | null
  updated_at: string | null
  last_poll_at: string | null
  last_idea_date: string | null
  idea_status: string | null
  idea_count: number
  idea_item_ids: number[]
  idea_attempt_at: string | null
  daily_idea: WatcherMonitorDailyIdea
  inflight_event: WatcherMonitorInflightEvent | null
  processed_events: WatcherMonitorProcessedEvents
  log_tail: WatcherMonitorLogTail
}
