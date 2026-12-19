export interface LabNoteStatusOption {
  key: string
  title: string
  order: number
}

export interface LabNote {
  note_id: number
  title: string
  body: string
  status: string
  tags: string
  created_at: string
  updated_at: string
  previous_status?: string
}

export interface LabNotesStats {
  total: number
  by_status: Record<string, number>
}

export interface LabNotesListData {
  items: LabNote[]
  count: number
  statuses: LabNoteStatusOption[]
  stats: LabNotesStats
}

export interface LabNotePayload {
  title: string
  body: string
  status: string
  tags: string
}
