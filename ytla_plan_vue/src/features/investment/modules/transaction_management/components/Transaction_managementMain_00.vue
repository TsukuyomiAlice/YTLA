<template>
  <div class="tm-main">
    <!-- 选中默认待处理列表中的交易时：主区域显示全部待确认/待完成交易 -->
    <template v-if="store.mode === 'pending-transaction'">
      <div class="section-header">
        <div>
          <h2>待确认 / 待完成交易</h2>
          <p class="section-hint">当前交易库内全部 x1 / x8 交易，点击可切换正在编辑的记录。</p>
        </div>
        <button class="ghost-btn" @click="store.clearSelectedTransaction()">返回默认</button>
      </div>

      <div v-if="store.pendingTransactions.length === 0" class="empty-box">
        暂无待确认或待完成的交易。
      </div>
      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>交易日期</th>
              <th>交易编号</th>
              <th>基金代码</th>
              <th>基金名称</th>
              <th>交易类型</th>
              <th>金额</th>
              <th>份额</th>
              <th>价格</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="tx in store.pendingTransactions"
              :key="tx.transaction_id"
              class="selectable-row"
              :class="{ selected: store.selectedTransactionId === tx.transaction_id }"
              @click="store.selectPendingTransaction(tx.transaction_id)"
            >
              <td>{{ tx.transaction_date }}</td>
              <td>#{{ tx.transaction_id }}</td>
              <td>{{ tx.code }}</td>
              <td>{{ tx.fund_name || '--' }}</td>
              <td>
                <span class="type-badge" :class="statusClass(tx.transaction_type)">
                  {{ getTransactionTypeLabel(tx.transaction_type) }}
                </span>
              </td>
              <td>{{ formatNumber(tx.amount, 2) }}</td>
              <td>{{ formatNumber(tx.share, 4) }}</td>
              <td>{{ formatNumber(tx.price, 4) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <!-- 选中基金时：显示该基金历史交易表 -->
    <template v-else-if="store.activeFundCode">
      <div class="section-header">
        <div>
          <h2>
            {{ store.activeFundCode }}
            <small class="fund-name">{{ store.activeFundName || '未知名称' }}</small>
          </h2>
          <p class="section-hint">按交易日期、交易编号倒序排列；点击一行可在右侧查看/编辑，任意状态均可删除。</p>
        </div>
        <div class="header-actions">
          <FundRefreshButtons :code="store.activeFundCode" />
          <button class="ghost-btn" @click="store.clearFund()">返回基金列表</button>
        </div>
      </div>

      <div v-if="store.fundTransactions.length === 0" class="empty-box">
        该基金暂无交易记录，请在右侧新增交易。
      </div>
      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>交易日期</th>
              <th>交易编号</th>
              <th>交易类型</th>
              <th>金额</th>
              <th>份额</th>
              <th>价格</th>
              <th>手续费</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="tx in store.fundTransactions"
              :key="tx.transaction_id"
              class="selectable-row"
              :class="{ selected: store.selectedTransactionId === tx.transaction_id }"
              @click="store.selectFundTransaction(tx.transaction_id)"
            >
              <td>{{ tx.transaction_date }}</td>
              <td>#{{ tx.transaction_id }}</td>
              <td>
                <span class="type-badge" :class="statusClass(tx.transaction_type)">
                  {{ getTransactionTypeLabel(tx.transaction_type) }}
                </span>
              </td>
              <td>{{ formatNumber(tx.amount, 2) }}</td>
              <td>{{ formatNumber(tx.share, 4) }}</td>
              <td>{{ formatNumber(tx.price, 4) }}</td>
              <td>{{ formatNumber(tx.transaction_fee, 2) }}</td>
              <td>
                <button class="delete-btn" :disabled="store.submitting" @click.stop="handleDelete(tx)">
                  删除
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <!-- 默认：基金查询 + 交易库基金列表 -->
    <template v-else>
      <div class="fund-input-section">
        <input
          v-model="fundCodeInput"
          type="text"
          placeholder="请输入基金代码"
          class="fund-code-input"
          @keyup.enter="handleSearch"
        />
        <button class="search-btn" :disabled="store.loading" @click="handleSearch">
          {{ store.loading ? '加载中...' : '查询' }}
        </button>
        <button class="ghost-btn" :disabled="store.loading" @click="refreshAll">刷新</button>
      </div>

      <div class="fund-list-section">
        <h3 class="section-title">交易库中的基金</h3>
        <p class="section-hint">按最近交易日期倒序；点击基金查看该基金的历史交易。</p>

        <div v-if="store.funds.length === 0" class="empty-box">
          交易库中还没有基金记录，可输入基金代码开始新增交易。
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
                v-for="fund in store.funds"
                :key="fund.code"
                class="selectable-row"
                @click="store.selectFund(fund.code, fund.fund_name)"
              >
                <td class="code-cell">{{ fund.code }}</td>
                <td>{{ fund.fund_name || '--' }}</td>
                <td>{{ fund.latest_transaction_date || '--' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>

    <div v-if="store.error" class="error-message">{{ store.error }}</div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'
import { useTransactionManagementStore } from '@/features/investment/modules/transaction_management/stores/transactionManagementStore.ts'
import type { TransactionRecord } from '@/features/investment/modules/transaction_management/services/transactionManagementService.ts'
import { getTransactionTypeLabel } from '@/features/investment/modules/transaction_management/utils/transactionMeta.ts'
import FundRefreshButtons from '@/features/investment/modules/fund_info/components/FundRefreshButtons.vue'

const panelStore = usePanelStore()
const store = useTransactionManagementStore()

const fundCodeInput = ref('')

const getContext = () => {
  const planId = Number.parseInt(panelStore.activePanel.split('_')[1])
  const moduleId = Number.parseInt(panelStore.activeModuleId)
  return { planId, moduleId }
}

onMounted(async () => {
  const { planId, moduleId } = getContext()
  store.setContext(planId, moduleId)
  await store.initialize()
})

const handleSearch = async () => {
  const code = fundCodeInput.value.trim()
  if (!code) return
  await store.selectFund(code)
}

const refreshAll = async () => {
  await store.initialize(true)
}

const handleDelete = async (tx: TransactionRecord) => {
  if (!window.confirm(`确定删除交易 #${tx.transaction_id} 吗？删除后无法恢复。`)) return
  const { planId, moduleId } = getContext()
  await store.deleteTransaction(planId, moduleId, tx.transaction_id)
}

const statusClass = (type: string) => {
  const suffix = String(type).slice(-1)
  if (suffix === '8') return 'confirmed'
  if (suffix === '9') return 'done'
  return 'generate'
}

const formatNumber = (value: number | null | undefined, digits: number) => {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '--'
  return Number(value).toFixed(digits)
}
</script>

<style scoped lang="scss">
.tm-main {
  max-width: 1400px;
  margin: 0 auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;

  .fund-input-section {
    display: flex;
    align-items: center;
    gap: 10px;

    .fund-code-input {
      padding: 10px 16px;
      font-size: 15px;
      border: 2px solid #e0e0e0;
      border-radius: 8px;
      width: 280px;
      outline: none;
      transition: border-color 0.3s;

      &:focus {
        border-color: #1976d2;
      }
    }

    .search-btn {
      padding: 10px 24px;
      font-size: 15px;
      background: #1976d2;
      color: white;
      border: none;
      border-radius: 8px;
      cursor: pointer;

      &:hover:not(:disabled) {
        background: #1565c0;
      }

      &:disabled {
        background: #90caf9;
        cursor: not-allowed;
      }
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

  .section-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;

    .header-actions {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }

    h2 {
      margin: 0;
      font-size: 20px;
      color: #333;

      .fund-name {
        margin-left: 8px;
        font-size: 14px;
        font-weight: 400;
        color: #777;
      }
    }
  }

  .section-title {
    margin: 0 0 6px 0;
    font-size: 18px;
    color: #333;
  }

  .section-hint {
    margin: 4px 0 10px 0;
    font-size: 12px;
    color: #777;
    line-height: 1.6;
  }

  .fund-list-section,
  .table-wrap {
    background: white;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  }

  .fund-list-section {
    padding: 16px;
  }

  .table-wrap {
    overflow-x: auto;
    padding: 8px;
  }

  .empty-box {
    background: white;
    border-radius: 12px;
    padding: 28px 16px;
    text-align: center;
    color: #999;
    font-size: 14px;
  }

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

      &.selected {
        background: #e3f2fd;
      }
    }

    .type-badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 10px;
      font-size: 12px;
      font-weight: 600;

      &.generate {
        background: #fff3e0;
        color: #ef6c00;
      }

      &.confirmed {
        background: #e3f2fd;
        color: #1976d2;
      }

      &.done {
        background: #e8f5e9;
        color: #2e7d32;
      }
    }

    .delete-btn {
      padding: 4px 10px;
      border: 1px solid #ef9a9a;
      border-radius: 5px;
      background: #ffebee;
      color: #c62828;
      font-size: 12px;
      cursor: pointer;

      &:hover:not(:disabled) {
        background: #ffcdd2;
      }

      &:disabled {
        opacity: 0.55;
        cursor: not-allowed;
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
