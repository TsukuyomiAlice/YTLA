import type {
  HarnessHandoff,
  HarnessMemoryHistory,
  HarnessMemoryHistoryDocument,
  HarnessMemoryProtocol,
  HarnessMemorySaveResult,
} from '@/features/deepseek_harness/modules/harness_memory/definitions/harnessMemoryTypes.ts'

export class HarnessMemoryService {
  constructor(private readonly apiBase: string) {}

  async getHandoff(): Promise<HarnessHandoff> {
    const data = await this.request<{ success: boolean; data: HarnessHandoff }>(
      '/harness_memory/handoff',
    )
    return data.data
  }

  async saveHandoff(content: string): Promise<HarnessMemorySaveResult> {
    const data = await this.request<{ success: boolean; data: HarnessMemorySaveResult }>(
      '/harness_memory/handoff',
      {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content }),
      },
    )
    return data.data
  }

  async getHistory(): Promise<HarnessMemoryHistory> {
    const data = await this.request<{ success: boolean; data: HarnessMemoryHistory }>(
      '/harness_memory/history',
    )
    return data.data
  }

  async getHistoryItem(name: string): Promise<HarnessMemoryHistoryDocument> {
    const data = await this.request<{
      success: boolean
      data: HarnessMemoryHistoryDocument
    }>(`/harness_memory/history/${encodeURIComponent(name)}`)
    return data.data
  }

  async getProtocol(): Promise<HarnessMemoryProtocol> {
    const data = await this.request<{ success: boolean; data: HarnessMemoryProtocol }>(
      '/harness_memory/protocol',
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
