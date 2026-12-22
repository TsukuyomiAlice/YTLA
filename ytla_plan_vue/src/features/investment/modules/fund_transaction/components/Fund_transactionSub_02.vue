<template>
  <div class="sub-container">
    <return-to-plan-dashboard-button />

    <!-- 未确认数据源：选择当前 Plan 下的 transaction_management 数据源 -->
    <div v-if="!transactionStore.sourceConfirmed" class="source-panel">
      <h3 class="section-title">选择数据源交易库</h3>
      <p class="section-hint">
        请选择当前 Plan 下要分析的 transaction_management 模块的 transaction.db。
        数据源选择仅在当前页面有效，每次进入模块都会重新选择。
      </p>

      <div v-if="transactionStore.sourcesLoading" class="empty-hint">正在加载数据源...</div>
      <template v-else>
        <div v-if="transactionStore.sources.length === 0" class="empty-hint">
          当前 Plan 下没有启用中的 transaction_management 模块，无法选择数据源。
          <div class="empty-actions">
            <button class="ghost-btn" :disabled="transactionStore.sourcesLoading" @click="refreshSources">
              刷新列表
            </button>
          </div>
        </div>
        <template v-else>
          <div class="source-list">
            <label
              v-for="source in transactionStore.sources"
              :key="source.module_id"
              class="source-item"
              :class="{ selected: transactionStore.pendingSourceId === source.module_id }"
            >
              <input
                type="radio"
                name="fund-transaction-source"
                :checked="transactionStore.pendingSourceId === source.module_id"
                @change="transactionStore.selectPendingSource(source.module_id)"
              />
              <div class="source-info">
                <div class="source-title">
                  <span class="source-name">{{ source.name || '未命名模块' }}</span>
                  <span class="source-id">module #{{ source.module_id }}</span>
                </div>
                <div class="source-meta">
                  <span>基金 {{ source.fund_count }} 只</span>
                  <span>最近交易 {{ source.latest_transaction_date || '--' }}</span>
                  <span v-if="!source.db_exists" class="warn">交易库尚未创建</span>
                </div>
                <div v-if="source.description" class="source-desc">{{ source.description }}</div>
              </div>
            </label>
          </div>
          <div class="source-actions">
            <button
              class="confirm-btn"
              :disabled="transactionStore.pendingSourceId === null"
              @click="handleConfirmSource"
            >
              确认数据源
            </button>
            <button class="ghost-btn" :disabled="transactionStore.sourcesLoading" @click="refreshSources">
              刷新列表
            </button>
          </div>
        </template>
      </template>

      <div v-if="transactionStore.sourceError" class="error-message">{{ transactionStore.sourceError }}</div>
    </div>

    <!-- 已确认数据源 -->
    <template v-else>
      <div class="current-source-bar">
        <div class="source-summary">
          <span class="label">当前数据源：</span>
          <strong>{{ transactionStore.selectedSource?.name || '未命名模块' }}</strong>
          <span class="source-id">module #{{ transactionStore.selectedSourceId }}</span>
          <span v-if="transactionStore.selectedSource && !transactionStore.selectedSource.db_exists" class="warn">
            交易库尚未创建
          </span>
        </div>
        <button class="ghost-btn" :disabled="transactionStore.sourcesLoading" @click="handleSwitchSource">
          切换数据源
        </button>
      </div>

      <div v-if="selectedGroup" class="group-display">
        <GroupAnalysisCard
          :group="selectedGroup"
          :index="transactionStore.expandedIndex || 0"
          :force-expand="true"
        />
      </div>
      <div v-else class="empty-hint">
        <p>请在左侧点击一组交易记录来查看详情，或在左侧选择基金开始分析。</p>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onActivated, onMounted } from 'vue'
import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'
import ReturnToPlanDashboardButton from '@/features/investment/modules/_type/ui/ReturnToPlanDashboardButton.vue'
import GroupAnalysisCard from '@/features/investment/modules/fund_transaction/components/GroupAnalysisCard.vue'
import { useFundTransactionStore } from '@/features/investment/modules/fund_transaction/stores/fundTransactionStore.ts'

const panelStore = usePanelStore()
const transactionStore = useFundTransactionStore()

const initializeModule = async () => {
  const planId = Number.parseInt(panelStore.activePanel.split('_')[1])
  const moduleId = Number.parseInt(panelStore.activeModuleId)
  await transactionStore.enterModule(planId, moduleId)
}

onMounted(initializeModule)
onActivated(initializeModule)

const selectedGroup = computed(() => {
  return transactionStore.getSelectedGroup()
})

const handleConfirmSource = async () => {
  const sourceId = transactionStore.pendingSourceId
  if (sourceId === null) return
  await transactionStore.confirmSource(sourceId)
}

const refreshSources = async () => {
  await transactionStore.loadSources(false)
}

const handleSwitchSource = async () => {
  await transactionStore.openSourceSelector()
}
</script>

<style scoped lang="scss">
.sub-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;

  .section-title {
    margin: 0 0 6px 0;
    font-size: 18px;
    color: #333;
  }

  .section-hint {
    margin: 0 0 14px 0;
    font-size: 12px;
    color: #777;
    line-height: 1.6;
  }

  .source-panel {
    margin-top: 16px;
    background: white;
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  }

  .source-list {
    display: flex;
    flex-direction: column;
    gap: 10px;

    .source-item {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      padding: 12px 14px;
      border: 1px solid #e4e7ed;
      border-radius: 8px;
      cursor: pointer;
      transition: background 0.15s, border-color 0.15s;

      &:hover {
        background: #f5f9ff;
      }

      &.selected {
        border-color: #1976d2;
        background: #e3f2fd;
      }

      input[type='radio'] {
        margin-top: 3px;
      }

      .source-info {
        flex: 1;
        min-width: 0;

        .source-title {
          display: flex;
          align-items: baseline;
          gap: 8px;
          flex-wrap: wrap;

          .source-name {
            font-weight: 600;
            color: #333;
            font-size: 15px;
          }

          .source-id {
            color: #1976d2;
            font-size: 12px;
          }
        }

        .source-meta {
          display: flex;
          flex-wrap: wrap;
          gap: 12px;
          margin-top: 6px;
          color: #666;
          font-size: 12px;

          .warn {
            color: #ef6c00;
          }
        }

        .source-desc {
          margin-top: 6px;
          color: #888;
          font-size: 12px;
          line-height: 1.5;
        }
      }
    }
  }

  .source-actions {
    display: flex;
    gap: 10px;
    margin-top: 14px;
  }

  .confirm-btn {
    padding: 8px 18px;
    border: none;
    border-radius: 6px;
    background: #1976d2;
    color: white;
    font-size: 14px;
    cursor: pointer;

    &:hover:not(:disabled) {
      background: #1565c0;
    }

    &:disabled {
      background: #90caf9;
      cursor: not-allowed;
    }
  }

  .ghost-btn {
    padding: 7px 14px;
    border: 1px solid #dcdfe6;
    border-radius: 6px;
    background: white;
    color: #555;
    font-size: 13px;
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

  .current-source-bar {
    margin-top: 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 12px 14px;
    background: #f0f5ff;
    border: 1px solid #d6e4ff;
    border-radius: 8px;
    font-size: 13px;
    color: #555;
    flex-wrap: wrap;

    .source-summary {
      display: flex;
      align-items: baseline;
      gap: 6px;
      flex-wrap: wrap;

      strong {
        color: #333;
      }

      .source-id {
        color: #1976d2;
      }

      .warn {
        color: #ef6c00;
        font-size: 12px;
      }
    }
  }

  .group-display {
    margin-top: 20px;
  }

  .empty-hint {
    margin-top: 24px;
    text-align: center;
    color: #999;
    font-size: 14px;

    .empty-actions {
      margin-top: 12px;
    }
  }

  .error-message {
    margin-top: 12px;
    color: #d32f2f;
    padding: 8px 12px;
    background: #ffebee;
    border-radius: 6px;
    font-size: 13px;
  }
}
</style>
