<template>
  <div class="transaction-form">
    <div class="header-row">
      <h3 class="section-title">
        <template v-if="mode === 'add'">新增交易</template>
        <template v-else>
          交易 #{{ record?.transaction_id }}
          <span class="status-badge" :class="statusClass">{{ statusLabel }}</span>
        </template>
      </h3>
    </div>

    <p class="section-hint">
      <template v-if="mode === 'add'">
        新增交易默认使用 x1 状态（未确认）。买入/卖出价格可留 0，系统会按交易日净值补全；金额与份额可留空一项自动推算。
      </template>
      <template v-else-if="currentStatus === '1'">
        当前为新增 (x1) 状态：可以修改数据后继续保存为 x1，或迁移为已确认 (x8)、已完成 (x9)。
      </template>
      <template v-else-if="currentStatus === '8'">
        当前为已确认 (x8) 状态：可以修改数据并迁移为已完成 (x9)。
      </template>
      <template v-else>
        当前为已完成 (x9) 状态：内容只读，不能再修改或迁移，但仍可删除。
      </template>
    </p>

    <div class="form-grid">
      <label class="form-item">
        <span>基金代码</span>
        <input :value="displayCode || '--'" type="text" readonly class="readonly-input" />
      </label>

      <label class="form-item">
        <span>基金名称</span>
        <input :value="displayName || '--'" type="text" readonly class="readonly-input" />
      </label>

      <label class="form-item">
        <span>交易日期</span>
        <input v-model="form.transaction_date" type="date" :disabled="isReadonly" />
      </label>

      <label class="form-item">
        <span>交易类型</span>
        <select v-if="mode === 'add'" v-model="form.transaction_type">
          <option v-for="option in TRANSACTION_TYPE_OPTIONS" :key="option.value" :value="option.value">
            {{ option.label }}
          </option>
        </select>
        <input
          v-else
          :value="getTransactionTypeLabel(record?.transaction_type || '')"
          type="text"
          readonly
          class="readonly-input"
        />
      </label>

      <label class="form-item">
        <span>交易金额</span>
        <input v-model="form.amount" type="number" step="0.01" min="0" placeholder="0.00" :disabled="isReadonly" />
      </label>

      <label class="form-item">
        <span>交易份额</span>
        <input v-model="form.share" type="number" step="0.0001" min="0" placeholder="0.0000" :disabled="isReadonly" />
      </label>

      <label class="form-item">
        <span>交易价格</span>
        <input v-model="form.price" type="number" step="0.0001" min="0" placeholder="0.0000" :disabled="isReadonly" />
      </label>

      <label class="form-item">
        <span>手续费</span>
        <input v-model="form.transaction_fee" type="number" step="0.01" min="0" placeholder="0.00" :disabled="isReadonly" />
      </label>
    </div>

    <div class="form-actions">
      <template v-if="mode === 'add'">
        <button class="primary-btn" :disabled="store.submitting" @click="handleAdd">
          {{ store.submitting ? '提交中...' : '新增交易' }}
        </button>
      </template>
      <template v-else-if="currentStatus === '1'">
        <button class="secondary-btn" :disabled="store.submitting" @click="handleEdit('1')">
          保存修改 (x1)
        </button>
        <button class="primary-btn" :disabled="store.submitting" @click="handleEdit('8')">
          确认交易 (x8)
        </button>
        <button class="success-btn" :disabled="store.submitting" @click="handleEdit('9')">
          完成交易 (x9)
        </button>
        <button class="danger-btn" :disabled="store.submitting" @click="handleDelete">删除交易</button>
      </template>
      <template v-else-if="currentStatus === '8'">
        <button class="success-btn" :disabled="store.submitting" @click="handleEdit('9')">
          完成交易 (x9)
        </button>
        <button class="danger-btn" :disabled="store.submitting" @click="handleDelete">删除交易</button>
      </template>
      <template v-else>
        <button class="danger-btn" :disabled="store.submitting" @click="handleDelete">删除交易</button>
      </template>
    </div>

    <div v-if="message" class="message" :class="messageType">{{ message }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'
import { useTransactionManagementStore } from '@/features/investment/modules/transaction_management/stores/transactionManagementStore.ts'
import type { TransactionRecord } from '@/features/investment/modules/transaction_management/services/transactionManagementService.ts'
import {
  TRANSACTION_TYPE_OPTIONS,
  getTodayDateString,
  getTransactionStatusLabel,
  getTransactionTypeLabel,
  replaceStatusSuffix
} from '@/features/investment/modules/transaction_management/utils/transactionMeta.ts'

const props = defineProps<{
  mode: 'add' | 'edit'
  fundCode?: string
  record?: TransactionRecord | null
}>()

const panelStore = usePanelStore()
const store = useTransactionManagementStore()

const message = ref('')
const messageType = ref<'success' | 'error'>('success')
const loadedId = ref<number | null>(null)

const createDefaultForm = () => ({
  transaction_date: getTodayDateString(),
  transaction_type: '01',
  amount: '',
  share: '',
  price: '',
  transaction_fee: ''
})

const form = reactive(createDefaultForm())

const resetAddForm = () => {
  Object.assign(form, createDefaultForm())
}

const loadForm = (record: TransactionRecord | null | undefined) => {
  if (!record) return
  form.transaction_date = record.transaction_date || ''
  form.amount = record.amount === null || record.amount === undefined ? '' : String(record.amount)
  form.share = record.share === null || record.share === undefined ? '' : String(record.share)
  form.price = record.price === null || record.price === undefined ? '' : String(record.price)
  form.transaction_fee =
    record.transaction_fee === null || record.transaction_fee === undefined ? '' : String(record.transaction_fee)
}

watch(
  () => [props.mode, props.fundCode],
  ([mode]) => {
    if (mode === 'add') {
      resetAddForm()
      message.value = ''
      loadedId.value = null
    }
  },
  { immediate: true }
)

watch(
  () => props.record,
  (record) => {
    if (props.mode !== 'edit' || !record) return
    if (loadedId.value !== record.transaction_id) {
      message.value = ''
      loadedId.value = record.transaction_id
    }
    loadForm(record)
  },
  { immediate: true, deep: true }
)

const currentStatus = computed(() => String(props.record?.transaction_type || '').slice(-1))
const isReadonly = computed(() => props.mode === 'edit' && currentStatus.value === '9')
const statusLabel = computed(() => getTransactionStatusLabel(props.record?.transaction_type || ''))
const statusClass = computed(() => {
  if (currentStatus.value === '1') return 'generate'
  if (currentStatus.value === '8') return 'confirmed'
  return 'done'
})
const displayCode = computed(() => (props.mode === 'add' ? props.fundCode || '' : props.record?.code || ''))
const displayName = computed(() =>
  props.mode === 'add' ? store.activeFundName || '' : props.record?.fund_name || ''
)

const toNumber = (value: string | number): number => {
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : 0
}

const getContext = () => {
  const planId = Number.parseInt(panelStore.activePanel.split('_')[1])
  const moduleId = Number.parseInt(panelStore.activeModuleId)
  return { planId, moduleId }
}

const handleAdd = async () => {
  if (!props.fundCode) {
    messageType.value = 'error'
    message.value = '请先在主区域选择基金'
    return
  }
  if (!form.transaction_date) {
    messageType.value = 'error'
    message.value = '请选择交易日期'
    return
  }
  const { planId, moduleId } = getContext()
  const result = await store.addTransaction(planId, moduleId, {
    code: props.fundCode,
    transaction_date: form.transaction_date,
    transaction_type: form.transaction_type,
    amount: toNumber(form.amount),
    share: toNumber(form.share),
    price: toNumber(form.price),
    transaction_fee: toNumber(form.transaction_fee)
  })
  messageType.value = result.success ? 'success' : 'error'
  message.value = result.message
  if (result.success) {
    resetAddForm()
  }
}

const handleEdit = async (targetSuffix: string) => {
  const record = props.record
  if (!record || isReadonly.value) return
  if (!form.transaction_date) {
    messageType.value = 'error'
    message.value = '请选择交易日期'
    return
  }
  const { planId, moduleId } = getContext()
  const targetType = replaceStatusSuffix(record.transaction_type, targetSuffix)
  const result = await store.updateTransaction(planId, moduleId, record.transaction_id, {
    code: record.code,
    transaction_date: form.transaction_date,
    transaction_type: targetType,
    amount: toNumber(form.amount),
    share: toNumber(form.share),
    price: toNumber(form.price),
    transaction_fee: toNumber(form.transaction_fee)
  })
  messageType.value = result.success ? 'success' : 'error'
  message.value = result.message
}

const handleDelete = async () => {
  const record = props.record
  if (!record) return
  if (!window.confirm(`确定删除交易 #${record.transaction_id} 吗？删除后无法恢复。`)) return
  const { planId, moduleId } = getContext()
  const result = await store.deleteTransaction(planId, moduleId, record.transaction_id)
  messageType.value = result.success ? 'success' : 'error'
  message.value = result.message
}
</script>

<style scoped lang="scss">
.transaction-form {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);

  .header-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 8px;

    .section-title {
      margin: 0;
      font-size: 18px;
      color: #333;
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .status-badge {
      padding: 3px 10px;
      border-radius: 12px;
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
  }

  .section-hint {
    margin: 0 0 16px 0;
    font-size: 12px;
    color: #777;
    line-height: 1.6;
  }

  .form-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px 16px;

    .form-item {
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 13px;
      color: #555;

      input,
      select {
        padding: 8px 10px;
        border: 1px solid #dcdfe6;
        border-radius: 6px;
        font-size: 14px;
        outline: none;
        background: white;

        &:focus {
          border-color: #1976d2;
        }

        &:disabled {
          background: #f5f5f5;
          color: #666;
          cursor: not-allowed;
        }
      }

      .readonly-input {
        background: #f5f5f5;
        color: #666;
      }
    }
  }

  .form-actions {
    margin-top: 16px;
    display: flex;
    justify-content: flex-end;
    flex-wrap: wrap;
    gap: 10px;

    button {
      padding: 9px 18px;
      border: none;
      border-radius: 6px;
      font-size: 14px;
      cursor: pointer;

      &:disabled {
        opacity: 0.55;
        cursor: not-allowed;
      }
    }

    .primary-btn {
      background: #1976d2;
      color: white;

      &:hover:not(:disabled) {
        background: #1565c0;
      }
    }

    .secondary-btn {
      background: #fff3e0;
      color: #ef6c00;
      border: 1px solid #ffcc80;

      &:hover:not(:disabled) {
        background: #ffe0b2;
      }
    }

    .success-btn {
      background: #2e7d32;
      color: white;

      &:hover:not(:disabled) {
        background: #1b5e20;
      }
    }

    .danger-btn {
      background: #c62828;
      color: white;

      &:hover:not(:disabled) {
        background: #8e0000;
      }
    }
  }

  .message {
    margin-top: 12px;
    padding: 8px 12px;
    border-radius: 6px;
    font-size: 13px;

    &.success {
      background: #e8f5e9;
      color: #2e7d32;
    }

    &.error {
      background: #ffebee;
      color: #c62828;
    }
  }
}
</style>
