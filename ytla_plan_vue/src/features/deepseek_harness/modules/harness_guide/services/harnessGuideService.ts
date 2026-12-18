import type {
  HarnessDocument,
  HarnessDocumentListResponse,
  HarnessDocumentSummary,
  HarnessPlanRequest,
  HarnessPlanResult,
} from '@/features/deepseek_harness/modules/harness_guide/definitions/harnessGuideTypes.ts'

export class HarnessGuideService {
  constructor(private readonly apiBase: string) {}

  async listDocuments(): Promise<{
    documents: HarnessDocumentSummary[]
    categories: string[]
    count: number
  }> {
    const data = await this.request<HarnessDocumentListResponse>(
      '/harness_guide/documents',
    )
    return {
      documents: data.documents || [],
      categories: data.categories || [],
      count: data.count || 0,
    }
  }

  async getDocument(documentId: string): Promise<HarnessDocument> {
    const data = await this.request<{ success: boolean; document: HarnessDocument }>(
      `/harness_guide/documents/${encodeURIComponent(documentId)}`,
    )
    if (!data.document) {
      throw new Error('文档内容为空')
    }
    return data.document
  }

  async buildPlan(payload: HarnessPlanRequest): Promise<HarnessPlanResult> {
    return this.request<HarnessPlanResult>('/harness_guide/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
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
