export interface FundTransactionDataSource {
  module_id: number
  name: string
  description: string
  fund_count: number
  latest_transaction_date: string
  db_exists: boolean
}

export interface FundTransactionSourceFund {
  code: string
  fund_name: string
  latest_transaction_date: string
}

export interface FundTransactionRecord {
  transaction_id: number
  code: string
  transaction_date: string
  transaction_type: string
  amount: number
  share: number
  price: number
  transaction_fee: number
  fund_name: string
}

export interface FundTransactionAnalysisData {
  brief: {
    code: string
    fund_name: string
    last_transaction_date: string
    latest_price: number
    holding_amount: number
    holding_share: number
    holding_average_price: number
    shown_amount: number
    shown_share: number
    profit_in_amount: number
    profit_in_share: number
    long_position_amount: number
    long_position_share: number
    short_position_share: number
    short_position_amount: number
  }
  match_list: Array<Array<{
    transaction_id: number
    code: string
    fund_name: string
    transaction_date: string
    transaction_type: string
    transaction_price: number
    transaction_amount: number
    transaction_share: number
    transaction_profit: number
    transaction_profit_pct: number
    transaction_base_price: number
    transaction_base_amount: number
    transaction_base_share: number
    transaction_profit_to_base: number
    transaction_profit_pct_to_base: number
    order_id: number
    memo: string
    analyze_transaction_profit: number
    transaction_profit_amount: number
    transaction_profit_share: number
    analyze_transaction_profit_pct: number
    analyze_transaction_type: string
    analyze_transaction_stage: string
    analyze_group_profit_amount: number
    analyze_group_profit_share: number
  }>>
  profit_list: Array<{
    date: string
    profit_amount: number
    profit_share: number
    total_profit_amount: number
    total_profit_share: number
  }>
  transactions?: FundTransactionRecord[]
  continuous_history: {
    buy_side: Array<Array<number>>
    sell_side: Array<Array<number>>
    fund_days: number
    buy_side_grades: Array<number>
    sell_side_grades: Array<number>
    latest_flows: Array<[string, number, number]>
  }
  source_status?: 'ok' | 'missing' | 'empty' | string
  source_message?: string
}

export class FundTransactionService {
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

  async getDataSources(plan_id: number): Promise<{
    success: boolean
    data?: FundTransactionDataSource[]
    message?: string
  }> {
    return this.postJson('/fund_transaction/data_sources', { plan_id }, '获取数据源列表失败')
  }

  async getSourceFunds(plan_id: number, source_module_id: number): Promise<{
    success: boolean
    data?: FundTransactionSourceFund[]
    message?: string
  }> {
    return this.postJson(
      '/fund_transaction/source_funds',
      { plan_id, source_module_id },
      '获取交易库基金列表失败'
    )
  }

  /**
   * 获取基金交易分析数据
   * @param plan_id 计划ID
   * @param module_id 当前分析模块ID
   * @param code 基金代码
   * @param source_module_id 数据源 transaction_management 模块ID
   */
  async getTransactionAnalysis(
    plan_id: number,
    module_id: number,
    code: string,
    source_module_id: number
  ): Promise<{
    success: boolean
    data?: FundTransactionAnalysisData
    message?: string
  }> {
    return this.postJson(
      '/fund_transaction/analysis',
      { plan_id, module_id, code, source_module_id },
      '获取交易分析失败'
    )
  }
}
