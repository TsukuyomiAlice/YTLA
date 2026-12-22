export interface TransactionRecord {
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

export interface TransactionPayload {
  code: string
  transaction_date: string
  transaction_type: string
  amount: number
  share: number
  price: number
  transaction_fee: number
}

export interface FundSummary {
  code: string
  fund_name: string
  latest_transaction_date: string
}

export interface TransactionMutationResponse {
  success: boolean
  data?: {
    transaction_id?: number
    [key: string]: unknown
  }
  message?: string
}

export class TransactionManagementService {
  constructor(private readonly API_BASE: string) {}

  private async postJson<T>(path: string, body: unknown): Promise<T> {
    const response = await fetch(`${this.API_BASE}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    })
    let payload: any
    try {
      payload = await response.json()
    } catch {
      throw new Error('请求失败')
    }
    if (!payload || typeof payload !== 'object') {
      throw new Error('请求失败')
    }
    return payload as T
  }

  async getFunds(plan_id: number, module_id: number): Promise<{
    success: boolean
    data?: FundSummary[]
    message?: string
  }> {
    return this.postJson('/transaction_management/funds', { plan_id, module_id })
  }

  async getFundTransactions(plan_id: number, module_id: number, code: string): Promise<{
    success: boolean
    data?: TransactionRecord[]
    message?: string
  }> {
    return this.postJson('/transaction_management/transactions', { plan_id, module_id, code })
  }

  async getPendingTransactions(plan_id: number, module_id: number): Promise<{
    success: boolean
    data?: TransactionRecord[]
    message?: string
  }> {
    return this.postJson('/transaction_management/pending', { plan_id, module_id })
  }

  async getTransaction(plan_id: number, module_id: number, transaction_id: number): Promise<{
    success: boolean
    data?: TransactionRecord
    message?: string
  }> {
    return this.postJson('/transaction_management/transaction', { plan_id, module_id, transaction_id })
  }

  async addTransaction(
    plan_id: number,
    module_id: number,
    payload: TransactionPayload
  ): Promise<TransactionMutationResponse> {
    return this.postJson('/transaction_management/add', { plan_id, module_id, ...payload })
  }

  async updateTransaction(
    plan_id: number,
    module_id: number,
    transaction_id: number,
    payload: TransactionPayload
  ): Promise<TransactionMutationResponse> {
    return this.postJson('/transaction_management/update', {
      plan_id,
      module_id,
      transaction_id,
      ...payload
    })
  }

  async deleteTransaction(
    plan_id: number,
    module_id: number,
    transaction_id: number
  ): Promise<TransactionMutationResponse> {
    return this.postJson('/transaction_management/delete', {
      plan_id,
      module_id,
      transaction_id
    })
  }
}
