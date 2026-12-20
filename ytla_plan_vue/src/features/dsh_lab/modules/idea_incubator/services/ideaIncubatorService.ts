import type {
  IdeaIncubatorIdea,
  IdeaIncubatorImportResult,
  IdeaIncubatorListData,
  IdeaIncubatorPayload,
} from '@/features/dsh_lab/modules/idea_incubator/definitions/ideaIncubatorTypes.ts'

export class IdeaIncubatorService {
  constructor(private readonly apiBase: string) {}

  async getIdeas(): Promise<IdeaIncubatorListData> {
    const data = await this.request<{ success: boolean; data: IdeaIncubatorListData }>(
      '/dsh_lab/idea_incubator/ideas',
    )
    return data.data
  }

  async importFromBoard(): Promise<IdeaIncubatorImportResult> {
    const data = await this.request<{ success: boolean; data: IdeaIncubatorImportResult }>(
      '/dsh_lab/idea_incubator/ideas/import_board',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      },
    )
    return data.data
  }

  async createIdea(payload: IdeaIncubatorPayload): Promise<IdeaIncubatorIdea> {
    const data = await this.request<{ success: boolean; data: { idea: IdeaIncubatorIdea } }>(
      '/dsh_lab/idea_incubator/ideas',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      },
    )
    return data.data.idea
  }

  async updateIdea(
    ideaId: number,
    payload: Partial<IdeaIncubatorPayload>,
  ): Promise<IdeaIncubatorIdea> {
    const data = await this.request<{ success: boolean; data: { idea: IdeaIncubatorIdea } }>(
      `/dsh_lab/idea_incubator/ideas/${ideaId}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      },
    )
    return data.data.idea
  }

  async deleteIdea(ideaId: number): Promise<void> {
    await this.request<{ success: boolean; data: { idea_id: number } }>(
      `/dsh_lab/idea_incubator/ideas/${ideaId}`,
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
