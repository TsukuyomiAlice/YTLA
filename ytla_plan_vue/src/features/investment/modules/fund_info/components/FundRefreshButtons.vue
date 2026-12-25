<template>
  <div class="fund-refresh-actions">
    <div class="refresh-button-row">
      <button
        class="refresh-btn"
        :disabled="isDisabled || refreshingMode !== null"
        @click="handleRefresh('incremental')"
      >
        {{ refreshingMode === 'incremental' ? '获取中...' : '获取最新净值' }}
      </button>
      <button
        class="refresh-btn secondary"
        :disabled="isDisabled || refreshingMode !== null"
        @click="handleRefresh('full')"
      >
        {{ refreshingMode === 'full' ? '拉取中...' : '重新拉取全部历史' }}
      </button>
    </div>
    <div v-if="resultMessage" class="refresh-result">{{ resultMessage }}</div>
    <div v-if="errorMessage" class="refresh-error">{{ errorMessage }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import {
  FundInfoService,
  type FundRefreshData
} from '@/features/investment/modules/fund_info/services/fundInfoService.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const fundInfoService = new FundInfoService(API_BASE)

const props = withDefaults(
  defineProps<{
    code?: string
    disabled?: boolean
  }>(),
  {
    code: '',
    disabled: false
  }
)

const emit = defineEmits<{
  (e: 'refreshed', data: FundRefreshData): void
}>()

const refreshingMode = ref<'incremental' | 'full' | null>(null)
const resultMessage = ref('')
const errorMessage = ref('')

const normalizedCode = computed(() => String(props.code || '').trim())
const isDisabled = computed(() => props.disabled || !normalizedCode.value)

watch(
  () => normalizedCode.value,
  () => {
    resultMessage.value = ''
    errorMessage.value = ''
  }
)

const handleRefresh = async (mode: 'incremental' | 'full') => {
  const code = normalizedCode.value
  if (!code || refreshingMode.value !== null) return
  refreshingMode.value = mode
  resultMessage.value = ''
  errorMessage.value = ''
  try {
    const response = await fundInfoService.refreshFund(code, mode)
    if (response.success && response.data) {
      const label = mode === 'incremental' ? '获取最新净值成功' : '重新拉取全部历史成功'
      const latestDate = response.data.latest_date || '--'
      const latestPrice = response.data.latest_price ?? '--'
      resultMessage.value = `${label}：写入/更新 ${response.data.updated_count} 条，最新日期 ${latestDate}，最新净值 ${latestPrice}`
      emit('refreshed', response.data)
    } else {
      errorMessage.value = response.message || '刷新基金净值失败'
    }
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '刷新基金净值失败'
  } finally {
    refreshingMode.value = null
  }
}
</script>

<style scoped lang="scss">
.fund-refresh-actions {
  display: flex;
  flex-direction: column;
  gap: 6px;
  align-items: flex-start;

  .refresh-button-row {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .refresh-btn {
    padding: 8px 14px;
    font-size: 13px;
    border-radius: 6px;
    border: 1px solid #1976d2;
    background: #1976d2;
    color: white;
    cursor: pointer;
    transition: background 0.2s, opacity 0.2s;

    &:hover:not(:disabled) {
      background: #1565c0;
    }

    &.secondary {
      background: white;
      color: #1976d2;

      &:hover:not(:disabled) {
        background: #f5f9ff;
      }
    }

    &:disabled {
      opacity: 0.55;
      cursor: not-allowed;
    }
  }

  .refresh-result {
    font-size: 12px;
    color: #2e7d32;
    background: #e8f5e9;
    border-radius: 5px;
    padding: 5px 9px;
  }

  .refresh-error {
    font-size: 12px;
    color: #c62828;
    background: #ffebee;
    border-radius: 5px;
    padding: 5px 9px;
  }
}
</style>
