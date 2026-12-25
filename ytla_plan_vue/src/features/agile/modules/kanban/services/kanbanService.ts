import type {
  KanbanAgent,
  KanbanAgentPayload,
  KanbanBoardChoice,
  KanbanBoardData,
  KanbanDiscoveryOptions,
  KanbanEvent,
  KanbanForm,
  KanbanItemDetail,
  KanbanProvider,
  KanbanStatus,
  KanbanTransferAudit,
  KanbanTransferMode,
  KanbanTransferResult,
} from '@/features/agile/modules/kanban/definitions/kanbanTypes.ts'

export class KanbanService {
  constructor(private readonly apiBase: string) {}

  async getOptions(): Promise<KanbanDiscoveryOptions> {
    const data = await this.request<{ success: boolean; data: KanbanDiscoveryOptions }>(
      '/agile/kanban/options',
    )
    return data.data
  }

  async getBoard(planId: number, moduleId: number): Promise<KanbanBoardData> {
    const data = await this.request<{ success: boolean; data: KanbanBoardData }>(
      '/agile/kanban/board',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId }),
      },
    )
    return data.data
  }

  async initializeBoard(
    planId: number,
    moduleId: number,
    payload: Record<string, unknown>,
  ): Promise<KanbanBoardData> {
    const data = await this.request<{ success: boolean; data: KanbanBoardData }>(
      '/agile/kanban/init',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId, ...payload }),
      },
    )
    return data.data
  }

  async updateSettings(
    planId: number,
    moduleId: number,
    payload: { name?: string; description?: string },
  ): Promise<KanbanBoardData> {
    const data = await this.request<{ success: boolean; data: KanbanBoardData }>(
      '/agile/kanban/settings',
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId, ...payload }),
      },
    )
    return data.data
  }

  async createItem(planId: number, moduleId: number, form: KanbanForm): Promise<KanbanItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: KanbanItemDetail } }>(
      '/agile/kanban/items',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_id: planId,
          module_id: moduleId,
          title: form.title,
          body: form.body,
          kind: form.kind,
          priority: form.priority,
          tags: form.tags,
          needs_response: form.needsResponse,
          assigned_agent: form.assignedAgent || '',
        }),
      },
    )
    return data.data.item
  }

  async getItem(planId: number, moduleId: number, itemId: number): Promise<KanbanItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: KanbanItemDetail } }>(
      `/agile/kanban/items/${itemId}?plan_id=${planId}&module_id=${moduleId}`,
    )
    return data.data.item
  }

  async updateItem(
    planId: number,
    moduleId: number,
    itemId: number,
    form: KanbanForm,
  ): Promise<KanbanItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: KanbanItemDetail } }>(
      `/agile/kanban/items/${itemId}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_id: planId,
          module_id: moduleId,
          title: form.title,
          body: form.body,
          kind: form.kind,
          priority: form.priority,
          tags: form.tags,
          assigned_agent: form.assignedAgent || '',
        }),
      },
    )
    return data.data.item
  }

  async assignAgent(
    planId: number,
    moduleId: number,
    itemId: number,
    identity: string,
  ): Promise<KanbanItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: KanbanItemDetail } }>(
      `/agile/kanban/items/${itemId}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_id: planId,
          module_id: moduleId,
          assigned_agent: identity,
        }),
      },
    )
    return data.data.item
  }

  async moveItem(
    planId: number,
    moduleId: number,
    itemId: number,
    status: KanbanStatus,
  ): Promise<KanbanItemDetail> {
    const data = await this.request<{ success: boolean; data: { item: KanbanItemDetail } }>(
      `/agile/kanban/items/${itemId}/move`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId, status }),
      },
    )
    return data.data.item
  }

  async addComment(
    planId: number,
    moduleId: number,
    itemId: number,
    body: string,
    notifyAgent: boolean,
  ): Promise<{ item: KanbanItemDetail }> {
    const data = await this.request<{ success: boolean; data: { item: KanbanItemDetail } }>(
      `/agile/kanban/items/${itemId}/comments`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          plan_id: planId,
          module_id: moduleId,
          body,
          notify_agent: notifyAgent,
        }),
      },
    )
    return data.data
  }

  async getEvents(planId: number, moduleId: number, after = 0, limit = 100): Promise<{
    events: KanbanEvent[]
    cursor: number
    latest_event_id: number
    has_more: boolean
  }> {
    const data = await this.request<{
      success: boolean
      data: { events: KanbanEvent[]; cursor: number; latest_event_id: number; has_more: boolean }
    }>(`/agile/kanban/events?plan_id=${planId}&module_id=${moduleId}&after=${after}&limit=${limit}`)
    return data.data
  }

  async listProviders(planId: number, moduleId: number): Promise<{
    providers: KanbanProvider[]
    suggested_providers: Array<{ name: string; display_name: string; versions: string[] }>
  }> {
    const data = await this.request<{
      success: boolean
      data: {
        providers: KanbanProvider[]
        suggested_providers: Array<{ name: string; display_name: string; versions: string[] }>
      }
    }>(`/agile/kanban/ai_providers?plan_id=${planId}&module_id=${moduleId}`)
    return data.data
  }

  async createProvider(
    planId: number,
    moduleId: number,
    payload: { name: string; display_name: string; versions: string[] },
  ): Promise<KanbanProvider> {
    const data = await this.request<{ success: boolean; data: { provider: KanbanProvider } }>(
      '/agile/kanban/ai_providers',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId, ...payload }),
      },
    )
    return data.data.provider
  }

  async updateProvider(
    planId: number,
    moduleId: number,
    providerId: number,
    payload: { display_name?: string; versions?: string[] },
  ): Promise<KanbanProvider> {
    const data = await this.request<{ success: boolean; data: { provider: KanbanProvider } }>(
      `/agile/kanban/ai_providers/${providerId}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId, ...payload }),
      },
    )
    return data.data.provider
  }

  async deleteProvider(planId: number, moduleId: number, providerId: number): Promise<void> {
    await this.request<{ success: boolean; data: { provider_id: number } }>(
      `/agile/kanban/ai_providers/${providerId}`,
      {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId }),
      },
    )
  }

  async createAgent(
    planId: number,
    moduleId: number,
    payload: KanbanAgentPayload,
  ): Promise<KanbanAgent> {
    const data = await this.request<{ success: boolean; data: { agent: KanbanAgent } }>(
      '/agile/kanban/ai_agents',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId, ...payload }),
      },
    )
    return data.data.agent
  }

  async updateAgent(
    planId: number,
    moduleId: number,
    agentId: number,
    payload: Partial<KanbanAgentPayload>,
  ): Promise<KanbanAgent> {
    const data = await this.request<{ success: boolean; data: { agent: KanbanAgent } }>(
      `/agile/kanban/ai_agents/${agentId}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId, ...payload }),
      },
    )
    return data.data.agent
  }

  async deleteAgent(planId: number, moduleId: number, agentId: number): Promise<void> {
    await this.request<{ success: boolean; data: { agent_id: number } }>(
      `/agile/kanban/ai_agents/${agentId}`,
      {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, module_id: moduleId }),
      },
    )
  }

  async getBoards(
    planId: number,
    moduleId: number,
    sourceKind = 'kanban',
    sourceBoardId?: number | null,
  ): Promise<KanbanBoardChoice[]> {
    const params = new URLSearchParams({
      plan_id: String(planId),
      module_id: String(moduleId),
      source_kind: sourceKind,
    })
    if (sourceKind === 'kanban' && sourceBoardId != null) {
      params.set('source_board_id', String(sourceBoardId))
    }
    const data = await this.request<{ success: boolean; data: { boards: KanbanBoardChoice[] } }>(
      `/agile/kanban/transfer_targets?${params.toString()}`,
    )
    return data.data.boards
  }

  async transfer(payload: {
    source: Record<string, unknown>
    target: { kind: string; board_id?: number | null }
    item_ids: number[]
    mode: KanbanTransferMode
    actor?: string
  }): Promise<KanbanTransferResult> {
    const data = await this.request<{ success: boolean; data: KanbanTransferResult }>(
      '/agile/kanban/transfer',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ actor: 'human', ...payload }),
      },
    )
    return data.data
  }

  async getTransfers(
    planId: number,
    moduleId: number,
    limit = 50,
  ): Promise<KanbanTransferAudit[]> {
    const data = await this.request<{ success: boolean; data: { transfers: KanbanTransferAudit[] } }>(
      `/agile/kanban/transfers?plan_id=${planId}&module_id=${moduleId}&limit=${limit}`,
    )
    return data.data.transfers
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
