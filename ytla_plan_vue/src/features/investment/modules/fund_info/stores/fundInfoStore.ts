import { defineStore } from 'pinia'
import { FundInfoService } from '@/features/investment/modules/fund_info/services/fundInfoService.ts'
import {
  loadRecentFunds,
  saveRecentFund,
  type RecentFund
} from '@/features/investment/utils/recentFunds.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const fundInfoService = new FundInfoService(API_BASE)
const RECENT_FUNDS_STORAGE_KEY = 'investment.fund_info.recent_funds'

export const useFundInfoStore = defineStore('fundInfo', {
  state: () => ({
    fundCode: '' as string,
    fundInfo: null as {
      code: string
      name: string
      fund_type: string
      ratio: number
      share_accuracy: number
      fee_free_limit: number
      latest_price: number
    } | null,
    fundHistory: [] as Array<{
      transaction_date: string
      current_price: number
      origin_price: number
      fluctuation: number
      share_change_ratio: number
      share_change_note: string
    }>,
    recentFunds: loadRecentFunds(RECENT_FUNDS_STORAGE_KEY) as RecentFund[],
    isLoading: false,
    error: null as string | null,
  }),
  actions: {
    setFundCode(code: string) {
      this.fundCode = code
    },

    reloadRecentFunds() {
      this.recentFunds = loadRecentFunds(RECENT_FUNDS_STORAGE_KEY)
    },

    async loadAllData(code: string) {
      this.clear()
      this.isLoading = true
      this.error = null
      try {
        const infoResponse = await fundInfoService.getFundInfo(code)
        if (!(infoResponse.success && infoResponse.data)) {
          this.error = infoResponse.message || '获取基金信息失败'
          return
        }
        this.fundInfo = infoResponse.data
        this.fundCode = code

        // 后端在基金缺失时会触发抓取；先等待信息抓取完成，再读取历史净值
        const historyResponse = await fundInfoService.getFundHistory(code)
        if (!(historyResponse.success && historyResponse.data)) {
          this.error = historyResponse.message || '获取历史净值失败'
          return
        }
        this.fundHistory = historyResponse.data
        this.recentFunds = saveRecentFund(RECENT_FUNDS_STORAGE_KEY, {
          code,
          name: infoResponse.data.name || ''
        })
      } catch (error) {
        this.error = error instanceof Error ? error.message : '获取基金信息失败'
        console.error(this.error)
      } finally {
        this.isLoading = false
      }
    },

    async reloadFundData(code: string) {
      // 刷新净值后重新读取基金信息和历史净值，失败时保留当前展示的数据
      this.error = null
      try {
        const infoResponse = await fundInfoService.getFundInfo(code)
        if (infoResponse.success && infoResponse.data) {
          this.fundInfo = infoResponse.data
        } else {
          this.error = infoResponse.message || '获取基金信息失败'
        }
        const historyResponse = await fundInfoService.getFundHistory(code)
        if (historyResponse.success && historyResponse.data) {
          this.fundHistory = historyResponse.data
        } else if (!this.error) {
          this.error = historyResponse.message || '获取历史净值失败'
        }
        this.fundCode = code
        if (this.fundInfo) {
          this.recentFunds = saveRecentFund(RECENT_FUNDS_STORAGE_KEY, {
            code,
            name: this.fundInfo.name || ''
          })
        }
      } catch (error) {
        this.error = error instanceof Error ? error.message : '重新读取基金数据失败'
      }
    },

    clear() {
      this.fundInfo = null
      this.fundHistory = []
      this.error = null
    },

    backToDefault() {
      this.fundCode = ''
      this.clear()
      this.reloadRecentFunds()
    }
  }
})
