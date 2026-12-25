<template>
  <div class="investment-container">
    <!-- 基金代码输入区域 -->
    <div class="top-bar">
      <div class="fund-input-section">
        <input
          v-model="fundCodeInput"
          type="text"
          placeholder="请输入基金代码"
          class="fund-code-input"
          :disabled="isLoading"
          @keyup.enter="handleSearch"
        />
        <button
          class="search-btn"
          @click="handleSearch"
          :disabled="isLoading || !transactionStore.sourceConfirmed"
        >
          {{ isLoading ? '加载中...' : '查询' }}
        </button>
        <button v-if="hasData" class="ghost-btn" :disabled="isLoading" @click="backToDefault">
          返回基金列表
        </button>
      </div>
      <div v-if="transactionStore.selectedSource" class="source-badge">
        数据源：{{ transactionStore.selectedSource.name || '未命名模块' }}
        <span class="source-id">#{{ transactionStore.selectedSource.module_id }}</span>
      </div>
    </div>

    <div
      v-if="!transactionStore.sourceConfirmed && !transactionStore.sourcesLoading && transactionStore.sources.length > 0"
      class="source-hint"
    >
      请先在右侧选择并确认数据源交易库，确认后才能查询基金分析。
    </div>

    <!-- 错误信息 -->
    <div v-if="error" class="error-message">{{ error }}</div>
    <div v-if="locateNotice" class="locate-notice">{{ locateNotice }}</div>

    <!-- 默认：最近查询 + 数据源交易库中的基金 -->
    <div v-if="!hasData" class="default-area">
      <div class="list-section">
        <h3 class="section-title">最近查询</h3>
        <p class="section-hint">保留最近查询过的 20 条基金记录；点击可重新查询。</p>
        <div v-if="transactionStore.recentFunds.length === 0" class="empty-box">
          暂无最近查询记录，请确认数据源后查询基金。
        </div>
        <div v-else class="recent-list">
          <button
            v-for="fund in transactionStore.recentFunds"
            :key="fund.code"
            class="recent-item"
            :disabled="!transactionStore.sourceConfirmed || isLoading"
            @click="handleSelectFund(fund.code)"
          >
            <span class="recent-code">{{ fund.code }}</span>
            <span class="recent-name">{{ fund.name || '--' }}</span>
          </button>
        </div>
      </div>

      <div class="list-section">
        <h3 class="section-title">交易库中的基金</h3>
        <p class="section-hint">来自当前数据源的 transaction.db，按最近交易日期倒序。</p>
        <div v-if="!transactionStore.sourceConfirmed" class="empty-box">
          确认数据源后显示交易库中的基金。
        </div>
        <div v-else-if="transactionStore.fundsLoading" class="empty-box">加载中...</div>
        <div v-else-if="transactionStore.sourceFunds.length === 0" class="empty-box">
          该数据源交易库中暂无基金记录。
        </div>
        <div v-else class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>基金代码</th>
                <th>基金名称</th>
                <th>最近交易日期</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="fund in transactionStore.sourceFunds"
                :key="fund.code"
                class="selectable-row"
                @click="handleSelectFund(fund.code)"
              >
                <td class="code-cell">{{ fund.code }}</td>
                <td>{{ fund.fund_name || '--' }}</td>
                <td>{{ fund.latest_transaction_date || '--' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- 内容区域 -->
    <div v-else class="content-area">
      <div v-if="hasData" class="analysis-action-bar">
        <FundRefreshButtons :code="activeFundCode" :disabled="isLoading" @refreshed="handleFundRefreshed" />
      </div>
      <div v-if="sourceNotice" class="source-notice">{{ sourceNotice }}</div>
      <div class="analysis-grid">
        <div class="left-panel">
          <FundInfoCard :fund-info="localFundInfo" />
          <div class="left-scroll-content">
            <FundPriceChart
              :history="localFundHistory"
              :transactions="transactionStore.transactionData?.transactions || []"
              :selected-group="selectedGroup"
              @locate-transaction="handleLocateTransaction"
            />
            <HoldingStats
              :brief="transactionStore.transactionData?.brief"
              :fund-days="transactionStore.transactionData?.continuous_history?.fund_days"
            />
            <ContinuousStats
              :continuous-history="transactionStore.transactionData?.continuous_history"
            />
          </div>
        </div>
        <div ref="rightPanelRef" class="right-panel">
          <GroupAnalysisCard
            v-for="(group, index) in transactionStore.transactionData?.match_list || []"
            :key="index"
            :group="group"
            :index="index"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted, onUnmounted, onActivated, onDeactivated } from 'vue'
import { useFundTransactionStore } from '@/features/investment/modules/fund_transaction/stores/fundTransactionStore.ts'
import { FundInfoService, type FundRefreshData } from '@/features/investment/modules/fund_info/services/fundInfoService.ts'
import FundInfoCard from '@/features/investment/modules/fund_info/components/FundInfoCard.vue'
import FundPriceChart from '@/features/investment/modules/fund_info/components/FundPriceChart.vue'
import FundRefreshButtons from '@/features/investment/modules/fund_info/components/FundRefreshButtons.vue'
import type { LocateTransactionPayload } from '@/features/investment/modules/fund_info/components/FundPriceChart.vue'
import HoldingStats from '@/features/investment/modules/fund_transaction/components/HoldingStats.vue'
import ContinuousStats from '@/features/investment/modules/fund_transaction/components/ContinuousStats.vue'
import GroupAnalysisCard from '@/features/investment/modules/fund_transaction/components/GroupAnalysisCard.vue'
import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const fundInfoService = new FundInfoService(API_BASE)

const panelStore = usePanelStore()
const transactionStore = useFundTransactionStore()

const fundCodeInput = ref('')

// 本地状态，不依赖另一个store
const localFundInfo = ref<null | {
  code: string
  name: string
  fund_type: string
  ratio: number
  share_accuracy: number
  fee_free_limit: number
  latest_price: number
}>(null)

const localFundHistory = ref<
  Array<{
    transaction_date: string
    current_price: number
    origin_price: number
    fluctuation: number
    share_change_ratio: number
    share_change_note: string
  }>
>([])

const localIsLoading = ref(false)
const localError = ref<null | string>(null)
const rightPanelRef = ref<HTMLElement | null>(null)
const locateNotice = ref<string | null>(null)
let locateNoticeTimer: number | null = null

const clearLocateNotice = () => {
  if (locateNoticeTimer !== null) {
    window.clearTimeout(locateNoticeTimer)
    locateNoticeTimer = null
  }
  locateNotice.value = null
}

const showLocateNotice = (message: string) => {
  clearLocateNotice()
  locateNotice.value = message
  locateNoticeTimer = window.setTimeout(() => {
    locateNotice.value = null
    locateNoticeTimer = null
  }, 3000)
}

const handleLocateTransaction = async (payload: LocateTransactionPayload) => {
  const found = transactionStore.locateTransaction(payload.transactionId, payload.transactionDate)
  if (!found) {
    showLocateNotice('未在交易分组中找到该笔交易')
    return
  }
  clearLocateNotice()
  await nextTick()
  const panel = rightPanelRef.value
  if (!panel) return
  const highlightedRow = panel.querySelector('.tx-row.highlighted-tx') as HTMLElement | null
  if (highlightedRow) {
    highlightedRow.scrollIntoView({ behavior: 'smooth', block: 'center' })
    return
  }
  const groupIndex = transactionStore.expandedIndex
  if (groupIndex !== null) {
    const cards = panel.querySelectorAll('.group-analysis-card')
    const targetCard = cards[groupIndex] as HTMLElement | undefined
    targetCard?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }
}

const getContext = () => {
  const planId = Number.parseInt(panelStore.activePanel.split('_')[1])
  const moduleId = Number.parseInt(panelStore.activeModuleId)
  return { planId, moduleId }
}

const initializeModule = async () => {
  transactionStore.reloadRecentFunds()
  const { planId, moduleId } = getContext()
  await transactionStore.enterModule(planId, moduleId)
}

onMounted(initializeModule)
onActivated(initializeModule)

const leaveModule = () => {
  clearLocateNotice()
  transactionStore.leaveModule()
}

onDeactivated(leaveModule)
onUnmounted(leaveModule)

const isLoading = computed(() => localIsLoading.value || transactionStore.isLoading)
const error = computed(() => localError.value || transactionStore.error || transactionStore.sourceError)
const hasData = computed(
  () =>
    localFundInfo.value !== null ||
    localFundHistory.value.length > 0 ||
    transactionStore.transactionData !== null,
)

const activeFundCode = computed(
  () => localFundInfo.value?.code || transactionStore.fundCode || fundCodeInput.value.trim()
)

const sourceNotice = computed(() => {
  const status = transactionStore.transactionData?.source_status
  if (status === 'missing' || status === 'empty') {
    return transactionStore.transactionData?.source_message || '数据源交易库不存在或为空'
  }
  return ''
})

// 当前选中的交易分组（点击分组卡片或图表圆点快速定位都会更新 expandedIndex）
const selectedGroup = computed(() => {
  const data = transactionStore.transactionData
  const index = transactionStore.expandedIndex
  if (!data || index === null) return null
  return data.match_list[index] || null
})

// 切换/重新选择数据源时，清空当前的基金与分析结果并回到默认视图
watch(
  () => [transactionStore.sourceConfirmed, transactionStore.selectedSourceId] as const,
  () => {
    localFundInfo.value = null
    localFundHistory.value = []
    localError.value = null
    clearLocateNotice()
    transactionStore.clear()
  }
)

const loadFund = async (code: string) => {
  const trimmed = code.trim()
  if (!trimmed) return
  if (!transactionStore.sourceConfirmed || transactionStore.selectedSourceId === null) {
    localError.value = '请先选择并确认数据源交易库'
    return
  }

  fundCodeInput.value = trimmed
  // 清空所有旧数据
  localFundInfo.value = null
  localFundHistory.value = []
  localError.value = null
  clearLocateNotice()
  transactionStore.clear()

  localIsLoading.value = true
  try {
    const { planId, moduleId } = getContext()
    const sourceModuleId = transactionStore.selectedSourceId

    // 先获取基金信息（后端在 fund.db 缺失时会触发抓取并补全历史净值）
    const infoResponse = await fundInfoService.getFundInfo(trimmed)
    if (!(infoResponse.success && infoResponse.data)) {
      localError.value = infoResponse.message || '获取基金信息失败'
      return
    }
    localFundInfo.value = infoResponse.data

    const [historyResponse, analysisOk] = await Promise.all([
      fundInfoService.getFundHistory(trimmed),
      transactionStore.fetchTransactionAnalysis(planId, moduleId, trimmed, sourceModuleId)
    ])

    let historyOk = false
    if (historyResponse.success && historyResponse.data) {
      localFundHistory.value = historyResponse.data
      historyOk = true
    } else if (!localError.value) {
      localError.value = historyResponse.message || '获取历史净值失败'
    }

    if (historyOk && analysisOk) {
      transactionStore.recordRecentFund(
        trimmed,
        infoResponse.data.name || transactionStore.transactionData?.brief?.fund_name || ''
      )
    }
  } catch (err) {
    localError.value = err instanceof Error ? err.message : '加载失败'
  } finally {
    localIsLoading.value = false
  }
}

const handleFundRefreshed = async (payload: FundRefreshData) => {
  const code = payload.code
  localError.value = null
  try {
    const infoResponse = await fundInfoService.getFundInfo(code)
    if (infoResponse.success && infoResponse.data) {
      localFundInfo.value = infoResponse.data
    }
    const historyResponse = await fundInfoService.getFundHistory(code)
    if (historyResponse.success && historyResponse.data) {
      localFundHistory.value = historyResponse.data
    }
    const { planId, moduleId } = getContext()
    const sourceModuleId = transactionStore.selectedSourceId
    if (sourceModuleId !== null) {
      await transactionStore.fetchTransactionAnalysis(planId, moduleId, code, sourceModuleId)
    }
  } catch (err) {
    localError.value = err instanceof Error ? err.message : '刷新后重新加载失败'
  }
}

const handleSearch = async () => {
  await loadFund(fundCodeInput.value)
}

const handleSelectFund = async (code: string) => {
  await loadFund(code)
}

const backToDefault = () => {
  fundCodeInput.value = ''
  localFundInfo.value = null
  localFundHistory.value = []
  localError.value = null
  clearLocateNotice()
  transactionStore.clear()
}
</script>

<style scoped lang="scss">
.investment-container {
  max-width: 1500px;
  margin: 0 auto;
  padding: 20px;

  .top-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    margin-bottom: 12px;
    flex-wrap: wrap;
  }

  .source-badge {
    font-size: 13px;
    color: #555;
    background: #f0f5ff;
    border: 1px solid #d6e4ff;
    border-radius: 8px;
    padding: 6px 12px;

    .source-id {
      color: #1976d2;
      margin-left: 4px;
    }
  }

  .fund-input-section {
    display: flex;
    justify-content: left;
    align-items: center;
    gap: 10px;
    margin-bottom: 0;

    .fund-code-input {
      padding: 12px 20px;
      font-size: 16px;
      border: 2px solid #e0e0e0;
      border-radius: 8px;
      width: 300px;
      outline: none;
      transition: border-color 0.3s;

      &:focus {
        border-color: #1976d2;
      }
    }

    .search-btn {
      padding: 12px 30px;
      font-size: 16px;
      background: #1976d2;
      color: white;
      border: none;
      border-radius: 8px;
      cursor: pointer;
      transition: background 0.3s;

      &:hover:not(:disabled) {
        background: #1565c0;
      }

      &:disabled {
        background: #90caf9;
        cursor: not-allowed;
      }
    }

    .ghost-btn {
      padding: 10px 16px;
      font-size: 14px;
      border: 1px solid #dcdfe6;
      border-radius: 8px;
      background: white;
      color: #555;
      cursor: pointer;

      &:hover:not(:disabled) {
        border-color: #1976d2;
        color: #1976d2;
      }

      &:disabled {
        opacity: 0.55;
        cursor: not-allowed;
      }
    }
  }

  .source-hint {
    margin-bottom: 14px;
    padding: 8px 12px;
    background: #fff8e1;
    color: #8d6e63;
    border-radius: 6px;
    font-size: 13px;
  }

  .error-message {
    text-align: center;
    color: #d32f2f;
    padding: 10px;
    margin-bottom: 20px;
  }

  .locate-notice {
    margin-bottom: 12px;
    padding: 8px 12px;
    background: #fff3cd;
    color: #8d6e63;
    border: 1px solid #ffe08a;
    border-radius: 6px;
    font-size: 13px;
  }

  .default-area {
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .list-section {
    background: white;
    border-radius: 12px;
    padding: 18px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);

    .section-title {
      margin: 0 0 6px 0;
      font-size: 18px;
      color: #333;
    }

    .section-hint {
      margin: 0 0 12px 0;
      font-size: 12px;
      color: #777;
    }

    .empty-box {
      padding: 24px 12px;
      text-align: center;
      color: #999;
      font-size: 14px;
      background: #fafafa;
      border-radius: 8px;
    }

    .recent-list {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
      gap: 10px;

      .recent-item {
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        gap: 4px;
        padding: 10px 12px;
        border: 1px solid #e4e7ed;
        border-radius: 8px;
        background: white;
        cursor: pointer;
        text-align: left;
        transition: background 0.15s, border-color 0.15s;

        &:hover:not(:disabled) {
          background: #f5f9ff;
          border-color: #1976d2;
        }

        &:disabled {
          opacity: 0.55;
          cursor: not-allowed;
        }

        .recent-code {
          font-weight: 700;
          color: #1976d2;
          font-size: 14px;
        }

        .recent-name {
          color: #555;
          font-size: 13px;
        }
      }
    }

    .table-wrap {
      overflow-x: auto;

      .data-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;

        th,
        td {
          padding: 9px 10px;
          text-align: left;
          border-bottom: 1px solid #f0f0f0;
          white-space: nowrap;
        }

        th {
          color: #666;
          font-weight: 600;
          background: #f7f7f7;
        }

        .code-cell {
          font-weight: 600;
          color: #1976d2;
        }

        .selectable-row {
          cursor: pointer;
          transition: background 0.15s;

          &:hover {
            background: #f5f9ff;
          }
        }
      }
    }
  }

  .analysis-action-bar {
    margin-bottom: 12px;
  }

  .source-notice {
    margin-bottom: 12px;
    padding: 10px 12px;
    background: #fff8e1;
    color: #8d6e63;
    border-radius: 6px;
    font-size: 13px;
  }

  .content-area {
    min-height: 400px;
  }

  .analysis-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    height: calc(100vh - 240px);
  }

  .left-panel,
  .right-panel {
    display: flex;
    flex-direction: column;
    gap: 20px;
    height: 100%;
    overflow: hidden;
  }

  .left-panel {
    .left-scroll-content {
      flex: 1;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 20px;
    }
  }

  .right-panel {
    overflow-y: auto;
  }

  .left-panel > *,
  .right-panel > * {
    flex-shrink: 0;
  }
}

.fund-info-container,
.fund-transaction-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin-bottom: 30px;
}
</style>
