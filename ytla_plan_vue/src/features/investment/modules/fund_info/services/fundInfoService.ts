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
}
