<template>
  <div class="fund-price-chart">
    <v-chart
      v-if="chartOption"
      :option="chartOption"
      class="chart"
      autoresize
      @click="handleChartClick"
    />
    <div v-else class="empty-state">
      暂无数据
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, ScatterChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  DataZoomComponent
} from 'echarts/components'

use([
  CanvasRenderer,
  LineChart,
  ScatterChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  DataZoomComponent
])

interface HistoryItem {
  transaction_date: string
  current_price: number
  origin_price: number
  fluctuation: number
  share_change_ratio: number
  share_change_note: string
}

interface TransactionItem {
  transaction_id?: number
  transaction_date: string
  transaction_type: string
  amount?: number
  share?: number
  price?: number
  transaction_fee?: number
  fund_name?: string
}

interface SelectedGroupRow {
  transaction_id?: number
  transaction_date?: string
  transaction_type?: string
  memo?: string
}

interface Props {
  history: HistoryItem[]
  transactions?: TransactionItem[]
  selectedGroup?: SelectedGroupRow[] | null
}

type MarkerCategory = 'buy' | 'sell' | 'shareChange' | 'dividend'

interface MarkerEvent {
  category: MarkerCategory
  dateIndex: number
  navPrice: number
  y: number
  kind: 'transaction' | 'shareChange'
  transactionId?: number
  transactionDate?: string
  transactionType?: string
  amount?: number
  share?: number
  tradePrice?: number
  fee?: number
  ratio?: number
  note?: string
}

export interface LocateTransactionPayload {
  transactionId: number
  transactionDate: string
  transactionType: string
}

const props = defineProps<Props>()

const emit = defineEmits<{
  (e: 'locate-transaction', payload: LocateTransactionPayload): void
}>()

const MARKER_SERIES: Array<{ category: MarkerCategory; name: string; color: string }> = [
  { category: 'buy', name: '买入', color: '#e53935' },
  { category: 'sell', name: '卖出', color: '#1e88e5' },
  { category: 'shareChange', name: '份额变动', color: '#fb8c00' },
  { category: 'dividend', name: '分红', color: '#8e24aa' }
]

const CATEGORY_LABELS: Record<string, string> = {
  '0': '买入',
  '1': '卖出',
  '2': '份额变动',
  '3': '份额分红',
  '4': '现金分红'
}

const STATUS_LABELS: Record<string, string> = {
  '1': '新增',
  '8': '已确认',
  '9': '已完成'
}

function getMarkerCategory(type: string): MarkerCategory | null {
  const first = String(type || '').charAt(0)
  if (first === '0') return 'buy'
  if (first === '1') return 'sell'
  if (first === '2') return 'shareChange'
  if (first === '3' || first === '4') return 'dividend'
  return null
}

function getTransactionTypeLabel(type: string): string {
  const value = String(type || '')
  const category = CATEGORY_LABELS[value.charAt(0)] || '未知类别'
  const status = STATUS_LABELS[value.charAt(1)] || '未知状态'
  return `${value} ${status}${category}`.trim()
}

function isShareChangeHistory(item: HistoryItem): boolean {
  const ratio = Number(item.share_change_ratio) || 0
  const note = String(item.share_change_note || '')
  return ratio > 0 && note.startsWith('每份基金份额')
}

function parseDateValue(value: string): number {
  const text = String(value || '').slice(0, 10)
  const time = Date.parse(`${text}T00:00:00`)
  return Number.isNaN(time) ? NaN : time
}

function findNearestDateIndex(dates: string[], target: string): number {
  if (dates.length === 0) return -1
  if (target === '') return 0
  const targetValue = parseDateValue(target)
  if (Number.isNaN(targetValue)) return 0
  let low = 0
  let high = dates.length - 1
  while (low < high) {
    const mid = Math.floor((low + high) / 2)
    const midValue = parseDateValue(dates[mid])
    if (midValue < targetValue) {
      low = mid + 1
    } else {
      high = mid
    }
  }
  if (low > 0) {
    const currentValue = parseDateValue(dates[low])
    const prevValue = parseDateValue(dates[low - 1])
    if (Math.abs(prevValue - targetValue) < Math.abs(currentValue - targetValue)) {
      return low - 1
    }
  }
  return low
}

function formatNumber(value: unknown, maxDigits = 4): string {
  const num = Number(value)
  if (!Number.isFinite(num)) return '0'
  const fixed = num.toFixed(maxDigits)
  return fixed.replace(/\.?0+$/, '') || '0'
}

function escapeHtml(value: unknown): string {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function handleChartClick(params: any) {
  const data = params?.data
  if (!data || typeof data !== 'object') return
  const category = data.markerCategory
  if (category !== 'buy' && category !== 'sell') return
  const transactionId = Number(data.transactionId)
  if (!Number.isFinite(transactionId) || transactionId <= 0) return
  emit('locate-transaction', {
    transactionId,
    transactionDate: String(data.transactionDate || ''),
    transactionType: String(data.transactionType || '')
  })
}

const chartOption = computed(() => {
  if (!props.history || props.history.length === 0) return null

  const dates = props.history.map(item => item.transaction_date)
  const prices = props.history.map(item => Number(item.current_price) || 0)
  const dateIndexByDate = new Map<string, number>()
  dates.forEach((date, index) => {
    dateIndexByDate.set(date, index)
  })

  // 只有传入 transactions（fund_transaction）时才绘制交易与份额变动标记，fund_info 保持原样
  const includeMarkers = props.transactions !== undefined
  const markerEvents: MarkerEvent[] = []

  // 选中交易分组时，只保留该组实际产生的买入、卖出和组内份额变动（拆分/合并）点
  const groupFilterActive = Array.isArray(props.selectedGroup)
  const groupBuySellKeys = new Set<string>()
  const groupShareChangeDates = new Set<string>()
  if (groupFilterActive) {
    for (const row of props.selectedGroup || []) {
      const rowDate = String(row.transaction_date || '').slice(0, 10)
      const rowMemo = String(row.memo || '').trim()
      if (rowMemo.startsWith('SHARE CHANGE')) {
        if (rowDate) groupShareChangeDates.add(rowDate)
        continue
      }
      const rowId = Number(row.transaction_id)
      if (Number.isFinite(rowId) && rowId > 0 && rowDate) {
        groupBuySellKeys.add(`${rowId}|${rowDate}`)
      }
    }
  }

  if (includeMarkers) {
    const providedTransactions = Array.isArray(props.transactions) ? props.transactions : []
    for (const transaction of providedTransactions) {
      const category = getMarkerCategory(transaction.transaction_type)
      if (!category) continue
      const transactionId = transaction.transaction_id === undefined || transaction.transaction_id === null
        ? undefined
        : Number(transaction.transaction_id)
      const transactionDate = String(transaction.transaction_date || '')
      if (groupFilterActive) {
        // 选中分组时：只保留该组的买入/卖出真实交易，隐藏原始份额变动与分红
        if (category !== 'buy' && category !== 'sell') continue
        if (transactionId === undefined || !Number.isFinite(transactionId) || transactionId <= 0) continue
        const key = `${transactionId}|${transactionDate.slice(0, 10)}`
        if (!groupBuySellKeys.has(key)) continue
      }
      const dateIndex = findNearestDateIndex(dates, transactionDate)
      if (dateIndex < 0) continue
      markerEvents.push({
        category,
        dateIndex,
        navPrice: prices[dateIndex],
        y: prices[dateIndex],
        kind: 'transaction',
        transactionId,
        transactionDate,
        transactionType: String(transaction.transaction_type || ''),
        amount: Number(transaction.amount) || 0,
        share: Number(transaction.share) || 0,
        tradePrice: Number(transaction.price) || 0,
        fee: Number(transaction.transaction_fee) || 0
      })
    }

    // FUND_HISTORY 中的基金拆分/合并（与分析的份额变动口径一致）
    props.history.forEach((item, index) => {
      if (!isShareChangeHistory(item)) return
      if (groupFilterActive && !groupShareChangeDates.has(String(item.transaction_date || '').slice(0, 10))) return
      markerEvents.push({
        category: 'shareChange',
        dateIndex: index,
        navPrice: prices[index],
        y: prices[index],
        kind: 'shareChange',
        ratio: Number(item.share_change_ratio) || 0,
        note: String(item.share_change_note || '')
      })
    })
  }

  // 按交易日分组，重叠点位轻微错开
  const eventsByDateIndex = new Map<number, MarkerEvent[]>()
  for (const event of markerEvents) {
    const dayEvents = eventsByDateIndex.get(event.dateIndex)
    if (dayEvents) {
      dayEvents.push(event)
    } else {
      eventsByDateIndex.set(event.dateIndex, [event])
    }
  }

  const minPrice = Math.min(...prices)
  const maxPrice = Math.max(...prices)
  const priceRange = maxPrice - minPrice
  const positivePrices = prices.map(price => Math.abs(price)).filter(price => price > 0)
  const referencePrice = positivePrices.length > 0
    ? Math.min(...positivePrices)
    : Math.max(Math.abs(maxPrice), 1)
  const staggerStep = priceRange > 0
    ? priceRange * 0.018
    : Math.max(referencePrice * 0.004, 0.005)

  eventsByDateIndex.forEach((dayEvents) => {
    const count = dayEvents.length
    dayEvents.forEach((event, index) => {
      const slot = index - (count - 1) / 2
      event.y = event.navPrice + slot * staggerStep
    })
  })

  const markerSeries = MARKER_SERIES.map(definition => {
    const clickable = definition.category === 'buy' || definition.category === 'sell'
    return {
      name: definition.name,
      type: 'scatter',
      cursor: clickable ? 'pointer' : 'default',
      data: markerEvents
        .filter(event => event.category === definition.category)
        .map(event => ({
          value: [event.dateIndex, event.y],
          markerCategory: event.category,
          transactionId: event.transactionId,
          transactionDate: event.transactionDate,
          transactionType: event.transactionType
        })),
      symbolSize: 10,
      itemStyle: {
        color: definition.color,
        borderColor: '#ffffff',
        borderWidth: 1
      },
      emphasis: {
        scale: 1.4
      },
      z: 5
    }
  }).filter(series => series.data.length > 0)

  // 计算显示范围，默认显示最近250天
  const totalDays = dates.length
  const displayDays = Math.min(totalDays, 250)
  const startIdx = totalDays - displayDays

  const option: Record<string, any> = {
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const paramList = Array.isArray(params) ? params : [params]
        const axisValue = paramList[0]?.axisValue
        const axisDateText = axisValue === undefined || axisValue === null ? '' : String(axisValue)
        let dateIndex = dateIndexByDate.get(axisDateText)
        if (dateIndex === undefined && typeof paramList[0]?.dataIndex === 'number') {
          dateIndex = paramList[0].dataIndex
        }
        const dateText = dateIndex !== undefined ? dates[dateIndex] : axisDateText
        const navPrice = dateIndex !== undefined
          ? prices[dateIndex]
          : paramList[0]?.value
        const dayEvents = dateIndex !== undefined
          ? eventsByDateIndex.get(dateIndex) || []
          : []
        const lines = [
          escapeHtml(dateText),
          `净值: ${formatNumber(navPrice)}`
        ]
        dayEvents.forEach(event => {
          if (event.kind === 'transaction') {
            lines.push(`<b>${escapeHtml(getTransactionTypeLabel(event.transactionType || ''))}</b>`)
            lines.push(
              `金额: ${formatNumber(event.amount)} | 份额: ${formatNumber(event.share)} | ` +
              `价格: ${formatNumber(event.tradePrice)} | 手续费: ${formatNumber(event.fee)}`
            )
            if ((event.category === 'buy' || event.category === 'sell') && event.transactionId !== undefined) {
              lines.push('点击圆点可定位到交易分组')
            }
          } else {
            lines.push('<b>份额变动（拆分/合并）</b>')
            lines.push(`份额变动比率: 1 -> ${formatNumber(event.ratio)}`)
            if (event.note) {
              lines.push(`备注: ${escapeHtml(event.note)}`)
            }
          }
        })
        return lines.join('<br/>')
      }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true,
      ...(markerSeries.length > 0 ? { top: 40 } : {})
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: {
        rotate: 45,
        interval: Math.floor(dates.length / 10)
      }
    },
    yAxis: {
      type: 'value',
      scale: true
    },
    dataZoom: [
      {
        type: 'inside',
        startValue: startIdx,
        endValue: totalDays - 1
      },
      {
        type: 'slider',
        startValue: startIdx,
        endValue: totalDays - 1,
        height: 25,
        bottom: 5
      }
    ],
    series: [
      {
        name: '净值',
        type: 'line',
        smooth: true,
        data: prices,
        itemStyle: {
          color: '#1976d2'
        },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(25, 118, 210, 0.3)' },
              { offset: 1, color: 'rgba(25, 118, 210, 0.05)' }
            ]
          }
        }
      },
      ...markerSeries
    ]
  }

  if (markerSeries.length > 0) {
    option.legend = {
      top: 0,
      data: ['净值', ...markerSeries.map(series => series.name)]
    }
  }

  return option
})
</script>

<style scoped lang="scss">
.fund-price-chart {
  background: white;
  border-radius: 8px;
  padding: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  flex-shrink: 0;

  .chart {
    height: 420px;
    width: 100%;
  }

  .empty-state {
    text-align: center;
    color: #999;
    padding: 80px;
  }
}
</style>
