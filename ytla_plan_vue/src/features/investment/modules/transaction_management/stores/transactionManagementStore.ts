import { defineStore } from 'pinia'
import {
  TransactionManagementService,
  type FundSummary,
  type TransactionPayload,
  type TransactionRecord
} from '@/features/investment/modules/transaction_management/services/transactionManagementService.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const service = new TransactionManagementService(API_BASE)

export const useTransactionManagementStore = defineStore('transactionManagement', {
  state: () => ({
    planId: 0,
    moduleId: 0,
    funds: [] as FundSummary[],
    fundTransactions: [] as TransactionRecord[],
    pendingTransactions: [] as TransactionRecord[],
    activeFundCode: '',
    activeFundName: '',
    selectedTransactionId: null as number | null,
    selectedTransaction: null as TransactionRecord | null,
    loading: false,
    submitting: false,
    initialized: false,
    initializing: false,
    error: null as string | null
  }),
  getters: {
    mode(state): 'default' | 'fund' | 'fund-transaction' | 'pending-transaction' {
      if (state.selectedTransactionId !== null && !state.activeFundCode) return 'pending-transaction'
      if (state.selectedTransactionId !== null && state.activeFundCode) return 'fund-transaction'
      if (state.activeFundCode) return 'fund'
      return 'default'
    },
    activeFund(state): FundSummary | null {
      if (!state.activeFundCode) return null
      return (
        state.funds.find((fund) => fund.code === state.activeFundCode) || {
          code: state.activeFundCode,
          fund_name: state.activeFundName,
          latest_transaction_date: ''
        }
      )
    }
  },
  actions: {
    _errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },

    setContext(planId: number, moduleId: number) {
      const changed = this.planId !== planId || this.moduleId !== moduleId
      this.planId = planId
      this.moduleId = moduleId
      if (changed) {
        this.initialized = false
        this.funds = []
        this.fundTransactions = []
        this.pendingTransactions = []
        this.activeFundCode = ''
        this.activeFundName = ''
        this.selectedTransactionId = null
        this.selectedTransaction = null
        this.error = null
      }
    },

    async refreshFunds() {
      const planId = this.planId
      const moduleId = this.moduleId
      if (!planId || !moduleId) return
      try {
        const response = await service.getFunds(planId, moduleId)
        if (response.success && response.data) {
          this.funds = response.data
          this._syncActiveFundName()
        } else {
          this.error = response.message || '获取基金列表失败'
        }
      } catch (error) {
        this.error = this._errorMessage(error, '获取基金列表失败')
      }
    },

    async refreshPending() {
      const planId = this.planId
      const moduleId = this.moduleId
      if (!planId || !moduleId) return
      try {
        const response = await service.getPendingTransactions(planId, moduleId)
        if (response.success && response.data) {
          this.pendingTransactions = response.data
        } else {
          this.error = response.message || '获取待处理交易失败'
        }
      } catch (error) {
        this.error = this._errorMessage(error, '获取待处理交易失败')
      }
    },

    async loadFundTransactions(code: string) {
      const planId = this.planId
      const moduleId = this.moduleId
      if (!planId || !moduleId) return
      try {
        const response = await service.getFundTransactions(planId, moduleId, code)
        if (response.success && response.data) {
          if (this.activeFundCode === code) {
            this.fundTransactions = response.data
            if (!this.activeFundName && response.data.length > 0 && response.data[0].fund_name) {
              this.activeFundName = response.data[0].fund_name
            }
          }
        } else {
          this.error = response.message || '获取历史交易失败'
        }
      } catch (error) {
        this.error = this._errorMessage(error, '获取历史交易失败')
      }
    },

    async fetchTransactionDetail(transactionId: number) {
      const planId = this.planId
      const moduleId = this.moduleId
      if (!planId || !moduleId) return
      try {
        const response = await service.getTransaction(planId, moduleId, transactionId)
        if (response.success && response.data) {
          if (this.selectedTransactionId === transactionId) {
            this.selectedTransaction = response.data
          }
        }
      } catch (error) {
        this.error = this._errorMessage(error, '获取交易详情失败')
      }
    },

    async initialize(force = false) {
      if (this.initializing) return
      if (this.initialized && !force) return
      this.initializing = true
      this.loading = true
      this.error = null
      try {
        await Promise.all([this.refreshFunds(), this.refreshPending()])
        if (this.activeFundCode) {
          await this.loadFundTransactions(this.activeFundCode)
        }
        if (this.selectedTransactionId !== null) {
          await this.fetchTransactionDetail(this.selectedTransactionId)
        }
        this.initialized = true
      } finally {
        this.loading = false
        this.initializing = false
      }
    },

    async selectFund(code: string, name?: string) {
      const trimmed = String(code || '').trim()
      if (!trimmed) return
      const known = this.funds.find((fund) => fund.code === trimmed)
      this.activeFundCode = trimmed
      this.activeFundName = name || known?.fund_name || ''
      this.fundTransactions = []
      this.selectedTransactionId = null
      this.selectedTransaction = null
      this.error = null
      await this.loadFundTransactions(trimmed)
    },

    clearFund() {
      this.activeFundCode = ''
      this.activeFundName = ''
      this.fundTransactions = []
      this.selectedTransactionId = null
      this.selectedTransaction = null
      this.error = null
    },

    async selectFundTransaction(transactionId: number) {
      if (!this.activeFundCode) return
      this.selectedTransactionId = transactionId
      this.error = null
      const local = this.fundTransactions.find((tx) => tx.transaction_id === transactionId)
      this.selectedTransaction = local || null
      await this.fetchTransactionDetail(transactionId)
    },

    async selectPendingTransaction(transactionId: number) {
      this.activeFundCode = ''
      this.activeFundName = ''
      this.fundTransactions = []
      this.selectedTransactionId = transactionId
      this.error = null
      const local = this.pendingTransactions.find((tx) => tx.transaction_id === transactionId)
      this.selectedTransaction = local || null
      await this.fetchTransactionDetail(transactionId)
    },

    clearSelectedTransaction() {
      this.selectedTransactionId = null
      this.selectedTransaction = null
      this.error = null
    },

    async addTransaction(plan_id: number, module_id: number, payload: TransactionPayload) {
      this.planId = plan_id
      this.moduleId = module_id
      this.submitting = true
      this.error = null
      try {
        const response = await service.addTransaction(plan_id, module_id, payload)
        if (!response.success) {
          this.error = response.message || '新增交易失败'
          return { success: false, message: this.error }
        }
        this.selectedTransactionId = null
        this.selectedTransaction = null
        const code = this.activeFundCode || payload.code
        await Promise.all([
          this.refreshFunds(),
          this.refreshPending(),
          this.loadFundTransactions(code)
        ])
        return { success: true, message: response.message || '添加成功' }
      } catch (error) {
        this.error = this._errorMessage(error, '新增交易失败')
        return { success: false, message: this.error }
      } finally {
        this.submitting = false
      }
    },

    async updateTransaction(
      plan_id: number,
      module_id: number,
      transaction_id: number,
      payload: TransactionPayload
    ) {
      this.planId = plan_id
      this.moduleId = module_id
      this.submitting = true
      this.error = null
      try {
        const response = await service.updateTransaction(plan_id, module_id, transaction_id, payload)
        if (!response.success) {
          this.error = response.message || '更新交易失败'
          return { success: false, message: this.error }
        }
        const tasks: Promise<void>[] = [this.refreshFunds(), this.refreshPending()]
        if (this.activeFundCode) {
          tasks.push(this.loadFundTransactions(this.activeFundCode))
        }
        await Promise.all(tasks)
        await this.fetchTransactionDetail(transaction_id)
        return { success: true, message: response.message || '更新成功' }
      } catch (error) {
        this.error = this._errorMessage(error, '更新交易失败')
        return { success: false, message: this.error }
      } finally {
        this.submitting = false
      }
    },

    async deleteTransaction(plan_id: number, module_id: number, transaction_id: number) {
      this.planId = plan_id
      this.moduleId = module_id
      this.submitting = true
      this.error = null
      try {
        const response = await service.deleteTransaction(plan_id, module_id, transaction_id)
        if (!response.success) {
          this.error = response.message || '删除交易失败'
          return { success: false, message: this.error }
        }
        const keepFund = Boolean(this.activeFundCode)
        const fundCode = this.activeFundCode
        this.selectedTransactionId = null
        this.selectedTransaction = null
        if (keepFund) {
          await Promise.all([
            this.refreshFunds(),
            this.refreshPending(),
            this.loadFundTransactions(fundCode)
          ])
        } else {
          this.activeFundCode = ''
          this.activeFundName = ''
          this.fundTransactions = []
          await Promise.all([this.refreshFunds(), this.refreshPending()])
        }
        return { success: true, message: response.message || '删除成功' }
      } catch (error) {
        this.error = this._errorMessage(error, '删除交易失败')
        return { success: false, message: this.error }
      } finally {
        this.submitting = false
      }
    },

    _syncActiveFundName() {
      if (!this.activeFundCode) return
      const fund = this.funds.find((item) => item.code === this.activeFundCode)
      if (fund && fund.fund_name) {
        this.activeFundName = fund.fund_name
      }
    }
  }
})
