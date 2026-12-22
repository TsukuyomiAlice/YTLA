<template>
  <div class="tm-sub">
    <return-to-plan-dashboard-button />

    <!-- 选中交易：显示交易详情 / 确认表单 -->
    <template v-if="store.selectedTransaction">
      <div class="sub-toolbar">
        <button class="back-btn" @click="store.clearSelectedTransaction()">
          {{ store.activeFundCode ? '返回新增交易' : '返回待处理列表' }}
        </button>
      </div>
      <TransactionForm mode="edit" :record="store.selectedTransaction" />
    </template>

    <!-- 选中基金且未选中交易：新增交易表单 -->
    <template v-else-if="store.activeFundCode">
      <TransactionForm mode="add" :fund-code="store.activeFundCode" />
    </template>

    <!-- 默认：全部待确认/待完成交易列表 -->
    <template v-else>
      <div class="pending-section">
        <h3 class="section-title">尚未确认或完成的交易</h3>
        <p class="section-hint">
          展示当前交易库中全部 x1 / x8 交易。点击一条交易可进入编辑；在主区域选择或查询基金可新增交易。
        </p>

        <div v-if="store.pendingTransactions.length === 0" class="empty-hint">
          暂无待处理交易。请在主区域输入基金代码或选择基金开始新增。
        </div>
        <div v-else class="pending-list">
          <div
            v-for="tx in store.pendingTransactions"
            :key="tx.transaction_id"
            class="pending-item"
            :class="statusClass(tx.transaction_type)"
            @click="store.selectPendingTransaction(tx.transaction_id)"
          >
            <div class="item-main">
              <span class="item-id">#{{ tx.transaction_id }}</span>
              <span class="item-date">{{ tx.transaction_date }}</span>
              <span class="item-code">{{ tx.code }} {{ tx.fund_name || '' }}</span>
              <span class="item-type">{{ getTransactionTypeLabel(tx.transaction_type) }}</span>
            </div>
            <div class="item-numbers">
              <span>金额 {{ formatNumber(tx.amount, 2) }}</span>
              <span>份额 {{ formatNumber(tx.share, 4) }}</span>
              <span>价格 {{ formatNumber(tx.price, 4) }}</span>
            </div>
            <span class="item-action">编辑 / 确认 →</span>
          </div>
        </div>
      </div>
    </template>

    <div v-if="store.error" class="error-message">{{ store.error }}</div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'
import ReturnToPlanDashboardButton from '@/features/investment/modules/_type/ui/ReturnToPlanDashboardButton.vue'
import TransactionForm from '@/features/investment/modules/transaction_management/components/TransactionForm.vue'
import { useTransactionManagementStore } from '@/features/investment/modules/transaction_management/stores/transactionManagementStore.ts'
import { getTransactionTypeLabel } from '@/features/investment/modules/transaction_management/utils/transactionMeta.ts'

const panelStore = usePanelStore()
const store = useTransactionManagementStore()

onMounted(async () => {
  const planId = Number.parseInt(panelStore.activePanel.split('_')[1])
  const moduleId = Number.parseInt(panelStore.activeModuleId)
  store.setContext(planId, moduleId)
  await store.initialize()
})

const statusClass = (type: string) => {
  const suffix = String(type).slice(-1)
  if (suffix === '8') return 'confirmed'
  return 'generate'
}

const formatNumber = (value: number | null | undefined, digits: number) => {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '--'
  return Number(value).toFixed(digits)
}
</script>

<style scoped lang="scss">
.tm-sub {
  max-width: 1000px;
  margin: 0 auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;

  .sub-toolbar {
    display: flex;
    justify-content: flex-start;
  }

  .back-btn {
    padding: 6px 14px;
    border: 1px solid #dcdfe6;
    border-radius: 6px;
    background: white;
    color: #555;
    font-size: 13px;
    cursor: pointer;

    &:hover {
      border-color: #1976d2;
      color: #1976d2;
    }
  }

  .pending-section {
    background: white;
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);

    .section-title {
      margin: 0 0 6px 0;
      font-size: 18px;
      color: #333;
    }

    .section-hint {
      margin: 0 0 12px 0;
      font-size: 12px;
      color: #777;
      line-height: 1.6;
    }
  }

  .empty-hint {
    padding: 24px 8px;
    text-align: center;
    color: #999;
    font-size: 14px;
  }

  .pending-list {
    display: flex;
    flex-direction: column;
    gap: 10px;

    .pending-item {
      display: flex;
      flex-direction: column;
      gap: 6px;
      padding: 12px 14px;
      border-radius: 8px;
      border: 1px solid #e4e7ed;
      border-left: 4px solid #ff9800;
      cursor: pointer;
      transition: background 0.2s, box-shadow 0.2s;

      &.confirmed {
        border-left-color: #1976d2;
      }

      &:hover {
        background: #f5f9ff;
        box-shadow: 0 2px 8px rgba(25, 118, 210, 0.12);
      }

      .item-main {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;

        .item-id {
          font-weight: 700;
          color: #333;
        }

        .item-date,
        .item-code {
          color: #666;
          font-size: 13px;
        }

        .item-type {
          padding: 2px 8px;
          border-radius: 10px;
          background: #fff3e0;
          color: #ef6c00;
          font-size: 12px;
          font-weight: 600;
        }
      }

      .item-numbers {
        display: flex;
        flex-wrap: wrap;
        gap: 14px;
        color: #666;
        font-size: 12px;
      }

      .item-action {
        align-self: flex-end;
        color: #1976d2;
        font-size: 12px;
      }
    }
  }

  .error-message {
    color: #d32f2f;
    padding: 8px 12px;
    background: #ffebee;
    border-radius: 6px;
    font-size: 13px;
  }
}
</style>
