import type {
  DeepseekAuditOverview,
  DeepseekAuditRunDetail,
  DeepseekAuditRunList,
  DeepseekAuditSyncSummary,
} from '@/features/deepseek_harness/modules/deepseek_audit/definitions/deepseekAuditTypes.ts'

export class DeepseekAuditService {
  constructor(private readonly apiBase: string) {}

  async getOverview(): Promise<DeepseekAuditOverview> {
    return this.request<{ success: boolean; data: DeepseekAuditOverview }>(
      '/deepseek_audit/overview',
    ).then((data) => data.data)
  }

  async getRuns(params: Record<string, string | number>): Promise<DeepseekAuditRunList> {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) {
        query.set(key, String(value))
      }
    })
    const suffix = query.toString() ? `?${query.toString()}` : ''
    return this.request<{ success: boolean; data: DeepseekAuditRunList }>(
      `/deepseek_audit/runs${suffix}`,
    ).then((data) => data.data)
  }

  async getRun(runId: string): Promise<DeepseekAuditRunDetail> {
    return this.request<{ success: boolean; data: DeepseekAuditRunDetail }>(
      `/deepseek_audit/runs/${encodeURIComponent(runId)}`,
    ).then((data) => data.data)
  }

  async syncSessions(force = false): Promise<DeepseekAuditSyncSummary> {
    return this.request<{ success: boolean; data: DeepseekAuditSyncSummary }>(
      '/deepseek_audit/sessions/sync',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ force }),
      },
    ).then((data) => data.data)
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
