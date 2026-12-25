import type {
  BoardComment,
  BoardCommentPayload,
  BoardData,
  BoardForm,
  BoardItemDetail,
  BoardProtocol,
  BoardStatus,
  BoardTransferResult,
  BoardTransferTarget,
} from '@/features/deepseek_harness/modules/harness_board/definitions/harnessBoardTypes.ts'

export class HarnessBoardService {
  constructor(private readonly apiBase: string) {}

  async getBoard(): Promise<BoardData> {
    const data = await this.request<{ success: boolean; data: BoardData }>(
      '/harness_board/board',
    )
    return data.data
  }

  async getItem(itemId: number): Promise<BoardItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: BoardItemDetail } }>(
      `/harness_board/items/${itemId}`,
    )
    return data.data.item
  }

  async createItem(form: BoardForm): Promise<BoardItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: BoardItemDetail } }>(
      '/harness_board/items',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: form.title,
          body: form.body,
          kind: form.kind,
          priority: form.priority,
          tags: form.tags,
          needs_response: form.needsResponse,
        }),
      },
    )
    return data.data.item
  }

  async updateItem(itemId: number, form: BoardForm): Promise<BoardItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: BoardItemDetail } }>(
      `/harness_board/items/${itemId}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: form.title,
          body: form.body,
          kind: form.kind,
          priority: form.priority,
          tags: form.tags,
        }),
      },
    )
    return data.data.item
  }

  async moveItem(itemId: number, status: BoardStatus): Promise<BoardItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: BoardItemDetail } }>(
      `/harness_board/items/${itemId}/move`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status }),
      },
    )
    return data.data.item
  }

  async addComment(
    itemId: number,
    payload: BoardCommentPayload,
  ): Promise<{ item: BoardItemDetail; comment: BoardComment }> {
    const data = await this.request<{
      success: boolean
      data: { item: BoardItemDetail; comment: BoardComment }
    }>(`/harness_board/items/${itemId}/comments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    return data.data
  }

  async getProtocol(): Promise<BoardProtocol> {
    const data = await this.request<{ success: boolean; data: BoardProtocol }>(
      '/harness_board/agent/protocol',
    )
    return data.data
  }

  async getTransferTargets(): Promise<BoardTransferTarget[]> {
    const data = await this.request<{
      success: boolean
      data: { boards: BoardTransferTarget[] }
    }>('/agile/kanban/transfer_targets?source_kind=harness_board')
    return data.data.boards
  }

  async transferItems(payload: {
    item_ids: number[]
    target: { kind: 'kanban'; board_id: number } | { kind: 'harness_board' }
    mode: 'copy' | 'move'
  }): Promise<BoardTransferResult> {
    const data = await this.request<{ success: boolean; data: BoardTransferResult }>(
      '/agile/kanban/transfer',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          source: { kind: 'harness_board' },
          item_ids: payload.item_ids,
          target: payload.target,
          mode: payload.mode,
          actor: 'human',
        }),
      },
    )
    return data.data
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
