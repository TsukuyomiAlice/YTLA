export interface IdeaIncubatorOption {
  key: string
  title: string
  order: number
}

export interface IdeaIncubatorIdea {
  idea_id: number
  title: string
  category: string
  status: string
  board_card_id: number | null
  target_feature: string
  notes: string
  created_at: string
  updated_at: string
  previous_status?: string
}

export interface IdeaIncubatorStats {
  total: number
  by_status: Record<string, number>
  by_category: Record<string, number>
}

export interface IdeaIncubatorListData {
  items: IdeaIncubatorIdea[]
  count: number
  statuses: IdeaIncubatorOption[]
  categories: IdeaIncubatorOption[]
  stats: IdeaIncubatorStats
}

export interface IdeaIncubatorImportResult {
  imported: IdeaIncubatorIdea[]
  imported_count: number
  skipped_count: number
  scanned_count: number
  board_api_base: string
}

export interface IdeaIncubatorPayload {
  title: string
  category: string
  status: string
  board_card_id: number | null
  target_feature: string
  notes: string
}

export interface IdeaIncubatorForm {
  title: string
  category: string
  status: string
  board_card_id: string
  target_feature: string
  notes: string
}
