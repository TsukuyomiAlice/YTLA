import type {
  LabNote,
  LabNotePayload,
  LabNotesListData,
} from '@/features/dsh_lab/modules/lab_notes/definitions/labNotesTypes.ts'

export class LabNotesService {
  constructor(private readonly apiBase: string) {}

  async getNotes(): Promise<LabNotesListData> {
    const data = await this.request<{ success: boolean; data: LabNotesListData }>(
      '/dsh_lab/lab_notes/notes',
    )
    return data.data
  }

  async createNote(payload: LabNotePayload): Promise<LabNote> {
    const data = await this.request<{ success: boolean; data: { note: LabNote } }>(
      '/dsh_lab/lab_notes/notes',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      },
    )
    return data.data.note
  }

  async updateNote(noteId: number, payload: LabNotePayload): Promise<LabNote> {
    const data = await this.request<{ success: boolean; data: { note: LabNote } }>(
      `/dsh_lab/lab_notes/notes/${noteId}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      },
    )
    return data.data.note
  }

  async deleteNote(noteId: number): Promise<void> {
    await this.request<{ success: boolean; data: { note_id: number } }>(
      `/dsh_lab/lab_notes/notes/${noteId}`,
      { method: 'DELETE' },
    )
  }

  private async request<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await fetch(`${this.apiBase}${path}`, init)
    let data: any = null
    try {
      data = await response.json()
    } catch {
      data = null
    }

    if (!response.ok || data?.success === false) {
      throw new Error(data?.message || data?.error || `请求失败（HTTP ${response.status}）`)
    }
    if (!data) {
      throw new Error('服务端返回了空响应')
    }
    return data as T
  }
}
