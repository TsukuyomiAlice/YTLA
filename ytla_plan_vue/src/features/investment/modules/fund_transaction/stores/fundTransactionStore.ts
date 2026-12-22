import { defineStore } from 'pinia'
import {
  FundTransactionService,
  type FundTransactionAnalysisData,
  type FundTransactionDataSource,
  type FundTransactionSourceFund
} from '@/features/investment/modules/fund_transaction/services/fundTransactionService.ts'
import {
  loadRecentFunds,
  saveRecentFund,
  type RecentFund
} from '@/features/investment/utils/recentFunds.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const fundTransactionService = new FundTransactionService(API_BASE)
const RECENT_FUNDS_STORAGE_KEY = 'investment.fund_transaction.recent_funds'

export const useFundTransactionStore = defineStore('fundTransaction', {
  state: () => ({
    planId: 0,
    moduleId: 0,
    enteredKey: '',
    entered: false,
    entering: false,
    sources: [] as FundTransactionDataSource[],
    sourcesLoading: false,
    sourceError: null as string | null,
    selectedSourceId: null as number | null,
    pendingSourceId: null as number | null,
    sourceConfirmed: false,
    selectorOpen: false,
    sourceFunds: [] as FundTransactionSourceFund[],
    fundsLoading: false,
    recentFunds: loadRecentFunds(RECENT_FUNDS_STORAGE_KEY) as RecentFund[],
    fundCode: '' as string,
    transactionData: null as FundTransactionAnalysisData | null,
    isLoading: false,
    error: null as string | null,
    expandedIndex: null as number | null,
    highlightedTransactionId: null as number | null,
    highlightedTransactionDate: '',
  }),
  getters: {
    selectedSource(state): FundTransactionDataSource | null {
      if (state.selectedSourceId === null) return null
      return state.sources.find((source) => source.module_id === state.selectedSourceId) || null
    }
  },
  actions: {
    _errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },

    _resetModuleState() {
      this.sources = []
      this.sourcesLoading = false
      this.sourceError = null
      this.selectedSourceId = null
      this.pendingSourceId = null
      this.sourceConfirmed = false
      this.selectorOpen = false
      this.sourceFunds = []
      this.fundsLoading = false
      this.recentFunds = loadRecentFunds(RECENT_FUNDS_STORAGE_KEY)
      this.fundCode = ''
      this.transactionData = null
      this.isLoading = false
      this.error = null
      this.expandedIndex = null
      this.highlightedTransactionId = null
      this.highlightedTransactionDate = ''
      this.entered = false
      this.entering = false
    },

    async enterModule(planId: number, moduleId: number) {
      const key = `${planId}:${moduleId}`
      if (this.enteredKey === key && (this.entering || this.entered)) return
      this.enteredKey = key
      this._resetModuleState()
      this.planId = planId
      this.moduleId = moduleId
      this.entering = true
      try {
        await this.loadSources(true)
        this.entered = true
      } finally {
        this.entering = false
      }
    },

    leaveModule() {
      this.enteredKey = ''
      this.planId = 0
      this.moduleId = 0
      this._resetModuleState()
    },

    reloadRecentFunds() {
      this.recentFunds = loadRecentFunds(RECENT_FUNDS_STORAGE_KEY)
    },

    recordRecentFund(code: string, name: string) {
      this.recentFunds = saveRecentFund(RECENT_FUNDS_STORAGE_KEY, { code, name })
    },

    async loadSources(autoConfirmSingle = true) {
      const planId = this.planId
      if (!planId) return
      this.sourcesLoading = true
      this.sourceError = null
      try {
        const response = await fundTransactionService.getDataSources(planId)
        if (!(response.success && response.data)) {
          this.sourceError = response.message || '获取数据源列表失败'
          return
        }
        this.sources = response.data
        if (this.pendingSourceId !== null && !this.sources.some((s) => s.module_id === this.pendingSourceId)) {
          this.pendingSourceId = null
        }
        if (this.sources.length === 0) {
          this.selectedSourceId = null
          this.pendingSourceId = null
          this.sourceConfirmed = false
          this.sourceFunds = []
          return
        }
        if (autoConfirmSingle && this.sources.length === 1) {
          await this.confirmSource(this.sources[0].module_id)
        } else if (autoConfirmSingle) {
          this.selectorOpen = true
          this.sourceConfirmed = false
        }
      } catch (error) {
        this.sourceError = this._errorMessage(error, '获取数据源列表失败')
      } finally {
        this.sourcesLoading = false
      }
    },

    async loadSourceFunds() {
      const planId = this.planId
      const sourceId = this.selectedSourceId
      if (!planId || sourceId === null) {
        this.sourceFunds = []
        return
      }
      this.fundsLoading = true
      try {
        const response = await fundTransactionService.getSourceFunds(planId, sourceId)
        if (response.success && response.data) {
          if (this.selectedSourceId === sourceId) {
            this.sourceFunds = response.data
          }
        } else {
          this.sourceError = response.message || '获取交易库基金列表失败'
        }
      } catch (error) {
        this.sourceError = this._errorMessage(error, '获取交易库基金列表失败')
      } finally {
        this.fundsLoading = false
      }
    },

    selectPendingSource(moduleId: number) {
      this.pendingSourceId = moduleId
    },

    async confirmSource(moduleId: number) {
      const source = this.sources.find((item) => item.module_id === moduleId)
      if (!source) {
        this.sourceError = '所选数据源无效，请刷新列表后重试'
        return
      }
      const sourceChanged = this.selectedSourceId !== source.module_id
      this.selectedSourceId = source.module_id
      this.pendingSourceId = null
      this.sourceConfirmed = true
      this.selectorOpen = false
      this.sourceError = null
      this.clear()
      this.fundCode = ''
      if (sourceChanged) {
        this.sourceFunds = []
      }
      await this.loadSourceFunds()
    },

    async openSourceSelector() {
      this.sourceConfirmed = false
      this.selectorOpen = true
      this.pendingSourceId = this.selectedSourceId
      this.sourceFunds = []
      this.clear()
      this.fundCode = ''
      this.sourceError = null
      await this.loadSources(false)
    },

    setFundCode(code: string) {
      this.fundCode = code
    },

    async fetchTransactionAnalysis(
      plan_id: number,
      module_id: number,
      code: string,
      source_module_id: number
    ): Promise<boolean> {
      this.clear()
      this.isLoading = true
      this.error = null
      try {
        const response = await fundTransactionService.getTransactionAnalysis(
          plan_id,
          module_id,
          code,
          source_module_id
        )
        if (response.success && response.data) {
          this.transactionData = response.data
          this.fundCode = code
          return true
        } else {
          this.error = response.message || '获取交易分析失败'
          return false
        }
      } catch (error) {
        this.error = this._errorMessage(error, '获取交易分析失败')
        console.error(this.error)
        return false
      } finally {
        this.isLoading = false
      }
    },

    toggleExpandedIndex(index: number) {
      this.highlightedTransactionId = null
      this.highlightedTransactionDate = ''
      if (this.expandedIndex === index) {
        this.expandedIndex = null
      } else {
        this.expandedIndex = index
      }
    },

    locateTransaction(transactionId: number, transactionDate: string): boolean {
      this.highlightedTransactionId = null
      this.highlightedTransactionDate = ''
      const matchList = this.transactionData?.match_list
      if (!matchList || matchList.length === 0) return false
      const targetId = Number(transactionId)
      if (!Number.isFinite(targetId)) return false
      const targetDate = String(transactionDate || '').slice(0, 10)
      for (let groupIndex = 0; groupIndex < matchList.length; groupIndex += 1) {
        const group = matchList[groupIndex]
        const found = group.some((tx) => {
          if (Number(tx.transaction_id) !== targetId) return false
          // 排除拆分/合并产生的换算行：它复制了上一笔交易的 transaction_id
          if (String(tx.memo || '').trim().startsWith('SHARE CHANGE')) return false
          if (!targetDate) return true
          return String(tx.transaction_date || '').slice(0, 10) === targetDate
        })
        if (found) {
          this.expandedIndex = groupIndex
          this.highlightedTransactionId = targetId
          this.highlightedTransactionDate = targetDate
          return true
        }
      }
      return false
    },

    getSelectedGroup() {
      if (this.expandedIndex === null || !this.transactionData) return null
      return this.transactionData.match_list[this.expandedIndex] || null
    },

    clear() {
      this.transactionData = null
      this.expandedIndex = null
      this.highlightedTransactionId = null
      this.highlightedTransactionDate = ''
      this.error = null
    }
  }
})
