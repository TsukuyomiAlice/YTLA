export interface FundInfoResponse {
  success: boolean
  data?: {
    code: string
    name: string
    fund_type: string
    ratio: number
    share_accuracy: number
    fee_free_limit: number
    latest_price: number
  }
  message?: string
}

export interface FundHistoryResponse {
  success: boolean
  data?: Array<{
    transaction_date: string
    current_price: number
    origin_price: number
    fluctuation: number
    share_change_ratio: number
    share_change_note: string
  }>
  message?: string
}

export interface FundLatestPriceResponse {
  success: boolean
  data?: {
    latest_price: number
    origin_price: number
  }
  message?: string
}

export interface FundRefreshData {
  code: string
  mode: 'incremental' | 'full'
  updated_count: number
  latest_date: string
  latest_price: number
}

export interface FundRefreshResponse {
  success: boolean
  data?: FundRefreshData
  message?: string
}

export interface FundRefreshFailure {
  code: string
  message: string
}

export interface FundRefreshTask {
  task_id: number
  plan_id: number
  status: 'running' | 'completed' | 'interrupted' | 'failed' | string
  total: number
  processed: number
  failed_count: number
  current_code: string
  failures: FundRefreshFailure[]
  message: string
  started_at: string
  finished_at: string
  acknowledged: boolean
}

export interface FundRefreshTaskResponse {
  success: boolean
  data?: FundRefreshTask | null
  message?: string
}

export class FundInfoService {
  constructor(private readonly API_BASE: string) {}

  private async postJson<T>(path: string, body: unknown, fallbackError: string): Promise<T> {
    const response = await fetch(`${this.API_BASE}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    })
    let payload: any = null
    try {
      payload = await response.json()
    } catch {
      payload = null
    }
    if (!response.ok) {
      if (payload && typeof payload === 'object' && typeof payload.message === 'string') {
        return payload as T
      }
      throw new Error(fallbackError)
    }
    if (!payload || typeof payload !== 'object') {
      throw new Error(fallbackError)
    }
    return payload as T
  }

  /**
   * 获取基金基本信息
   * @param code 基金代码
   */
  async getFundInfo(code: string): Promise<FundInfoResponse> {
    return this.postJson('/fund_info/get', { code }, '获取基金信息失败')
  }

  /**
   * 获取基金历史净值数据
   * @param code 基金代码
   */
  async getFundHistory(code: string): Promise<FundHistoryResponse> {
    return this.postJson('/fund_info/history', { code }, '获取历史净值失败')
  }

  /**
   * 获取基金最新净值
   * @param code 基金代码
   */
  async getFundLatestPrice(code: string): Promise<FundLatestPriceResponse> {
    return this.postJson('/fund_info/latest_price', { code }, '获取最新净值失败')
  }

  /**
   * 刷新单只基金净值
   * @param code 基金代码
   * @param mode incremental 增量更新 / full 重新拉取全部历史
   */
  async refreshFund(code: string, mode: 'incremental' | 'full' = 'incremental'): Promise<FundRefreshResponse> {
    return this.postJson('/fund_info/refresh', { code, mode }, '刷新基金净值失败')
  }

  /**
   * 启动当前 Plan 下全部交易基金的批量净值更新任务
   */
  async startBatchRefresh(plan_id: number): Promise<FundRefreshTaskResponse> {
    return this.postJson('/fund_info/batch_refresh/start', { plan_id }, '启动批量更新失败')
  }

  /**
   * 获取当前 Plan 最近一个未确认的批量更新任务状态
   */
  async getBatchRefreshStatus(plan_id: number): Promise<FundRefreshTaskResponse> {
    return this.postJson('/fund_info/batch_refresh/status', { plan_id }, '获取批量更新状态失败')
  }

  /**
   * 确认并隐藏批量更新任务结果
   */
  async ackBatchRefresh(task_id: number): Promise<FundRefreshTaskResponse> {
    return this.postJson('/fund_info/batch_refresh/ack', { task_id }, '确认批量更新结果失败')
  }
}
