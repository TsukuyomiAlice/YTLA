<template>
  <div class="fund-info-sub">
    <return-to-plan-dashboard-button />

    <section class="batch-refresh-card">
      <div class="card-header">
        <div>
          <h3>更新交易基金净值</h3>
          <p class="section-hint">
            更新当前计划下全部启用交易管理模块中出现过的基金代码（去重，忽略关注列表）；单个基金失败不会中断任务。
          </p>
        </div>
        <button
          class="primary-btn"
          :disabled="starting || task?.status === 'running'"
          @click="handleStart"
        >
          {{ starting ? '启动中...' : '更新交易基金净值' }}
        </button>
      </div>

      <div v-if="actionError" class="error-message">{{ actionError }}</div>

      <div v-if="task" class="progress-box">
        <div class="progress-header">
          <strong>{{ statusTitle }}</strong>
          <span class="status-pill" :class="task.status">{{ statusLabel }}</span>
        </div>

        <div class="progress-line">
          已完成 {{ task.processed }} / {{ task.total }}，失败 {{ task.failed_count }}
        </div>
        <div v-if="task.status === 'running' && task.current_code" class="progress-line current">
          正在更新 {{ task.current_code }}
        </div>

        <div class="progress-bar">
          <div class="progress-fill" :style="{ width: progressPercent + '%' }"></div>
        </div>

        <div v-if="task.failures && task.failures.length > 0" class="failure-list">
          <div class="failure-title">失败列表</div>
          <ul>
            <li v-for="failure in task.failures" :key="failure.code + failure.message">
              <span class="failure-code">{{ failure.code }}</span>
              <span>{{ failure.message }}</span>
            </li>
          </ul>
        </div>

        <div v-if="task.message" class="task-message">{{ task.message }}</div>

        <div v-if="task.status !== 'running'" class="progress-actions">
          <button class="confirm-btn" :disabled="acking" @click="handleAck">
            {{ acking ? '确认中...' : '确认' }}
          </button>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onActivated, onDeactivated, onMounted, onUnmounted, ref } from 'vue'
import ReturnToPlanDashboardButton from '@/features/investment/modules/_type/ui/ReturnToPlanDashboardButton.vue'
import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'
import {
  FundInfoService,
  type FundRefreshTask
} from '@/features/investment/modules/fund_info/services/fundInfoService.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const fundInfoService = new FundInfoService(API_BASE)
const panelStore = usePanelStore()

const task = ref<FundRefreshTask | null>(null)
const starting = ref(false)
const acking = ref(false)
const actionError = ref<string | null>(null)

let pollTimer: number | null = null
let statusLoading = false

const getPlanId = () => Number.parseInt(panelStore.activePanel.split('_')[1])

const stopPolling = () => {
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

const startPolling = () => {
  if (pollTimer !== null) return
  pollTimer = window.setInterval(() => {
    void loadStatus()
  }, 1000)
}

const loadStatus = async () => {
  const planId = getPlanId()
  if (!Number.isFinite(planId) || statusLoading) return
  statusLoading = true
  try {
    const response = await fundInfoService.getBatchRefreshStatus(planId)
    if (response.success) {
      task.value = response.data ?? null
      if (task.value && task.value.status === 'running') {
        startPolling()
      } else {
        stopPolling()
      }
    } else {
      actionError.value = response.message || '获取批量更新状态失败'
    }
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : '获取批量更新状态失败'
  } finally {
    statusLoading = false
  }
}

const handleStart = async () => {
  const planId = getPlanId()
  if (!Number.isFinite(planId)) return
  starting.value = true
  actionError.value = null
  try {
    const response = await fundInfoService.startBatchRefresh(planId)
    if (response.success && response.data) {
      task.value = response.data
      startPolling()
    } else {
      actionError.value = response.message || '启动批量更新失败'
      await loadStatus()
    }
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : '启动批量更新失败'
  } finally {
    starting.value = false
  }
}

const handleAck = async () => {
  if (!task.value) return
  acking.value = true
  actionError.value = null
  try {
    const response = await fundInfoService.ackBatchRefresh(task.value.task_id)
    if (response.success) {
      task.value = null
      stopPolling()
    } else {
      actionError.value = response.message || '确认批量更新结果失败'
    }
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : '确认批量更新结果失败'
  } finally {
    acking.value = false
  }
}

const statusTitle = computed(() => {
  const current = task.value
  if (!current) return ''
  if (current.status === 'running') return '正在更新基金净值'
  if (current.status === 'completed') return current.failed_count > 0 ? '更新完成（部分失败）' : '更新完成'
  if (current.status === 'interrupted') return '任务已中断'
  if (current.status === 'failed') return '任务失败'
  return '更新任务'
})

const statusLabel = computed(() => {
  const current = task.value
  if (!current) return ''
  if (current.status === 'running') return '运行中'
  if (current.status === 'completed') return '已完成'
  if (current.status === 'interrupted') return '已中断'
  if (current.status === 'failed') return '失败'
  return current.status
})

const progressPercent = computed(() => {
  const current = task.value
  if (!current || current.total <= 0) return 0
  const percent = Math.round((current.processed / current.total) * 100)
  return Math.max(0, Math.min(100, percent))
})

onMounted(async () => {
  await loadStatus()
})

onActivated(async () => {
  await loadStatus()
})

onDeactivated(stopPolling)
onUnmounted(stopPolling)
</script>

<style scoped lang="scss">
.fund-info-sub {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;

  .batch-refresh-card {
    background: white;
    border-radius: 12px;
    padding: 18px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;

    h3 {
      margin: 0 0 6px 0;
      font-size: 16px;
      color: #333;
    }
  }

  .section-hint {
    margin: 0;
    font-size: 12px;
    color: #777;
    line-height: 1.6;
  }

  .primary-btn {
    padding: 9px 16px;
    font-size: 14px;
    border-radius: 8px;
    border: none;
    background: #1976d2;
    color: white;
    cursor: pointer;
    white-space: nowrap;
    transition: background 0.2s;

    &:hover:not(:disabled) {
      background: #1565c0;
    }

    &:disabled {
      background: #90caf9;
      cursor: not-allowed;
    }
  }

  .error-message {
    margin-top: 12px;
    color: #c62828;
    background: #ffebee;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
  }

  .progress-box {
    margin-top: 14px;
    border: 1px solid #d6e4ff;
    background: #f7faff;
    border-radius: 8px;
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 8px;

    .progress-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;

      strong {
        font-size: 14px;
        color: #333;
      }
    }

    .status-pill {
      font-size: 12px;
      padding: 2px 8px;
      border-radius: 10px;
      font-weight: 600;
      background: #e3f2fd;
      color: #1976d2;

      &.completed {
        background: #e8f5e9;
        color: #2e7d32;
      }

      &.interrupted,
      &.failed {
        background: #ffebee;
        color: #c62828;
      }
    }

    .progress-line {
      font-size: 13px;
      color: #555;

      &.current {
        color: #1976d2;
        font-weight: 600;
      }
    }

    .progress-bar {
      height: 8px;
      background: #e4ecf7;
      border-radius: 4px;
      overflow: hidden;

      .progress-fill {
        height: 100%;
        background: #1976d2;
        transition: width 0.3s;
      }
    }

    .failure-list {
      .failure-title {
        font-size: 12px;
        font-weight: 600;
        color: #c62828;
        margin-bottom: 4px;
      }

      ul {
        margin: 0;
        padding: 0;
        list-style: none;
        max-height: 160px;
        overflow-y: auto;
        font-size: 12px;
        color: #555;

        li {
          padding: 3px 0;
          border-bottom: 1px dashed #f0d0d0;
          display: flex;
          gap: 8px;
          align-items: baseline;
        }

        .failure-code {
          color: #c62828;
          font-weight: 600;
          flex-shrink: 0;
        }
      }
    }

    .task-message {
      font-size: 12px;
      color: #666;
    }

    .progress-actions {
      display: flex;
      justify-content: flex-end;

      .confirm-btn {
        padding: 7px 18px;
        font-size: 13px;
        border-radius: 6px;
        border: 1px solid #1976d2;
        background: #1976d2;
        color: white;
        cursor: pointer;

        &:hover:not(:disabled) {
          background: #1565c0;
        }

        &:disabled {
          opacity: 0.55;
          cursor: not-allowed;
        }
      }
    }
  }
}
</style>
