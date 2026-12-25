<template>
  <div class="investment-container">
    <!-- 基金代码输入区域 -->
    <div class="fund-input-section">
      <input
        v-model="fundCodeInput"
        type="text"
        placeholder="请输入基金代码"
        class="fund-code-input"
        @keyup.enter="handleSearch"
      />
      <button class="search-btn" @click="handleSearch" :disabled="isLoading">
        {{ isLoading ? '加载中...' : '查询' }}
      </button>
      <button v-if="hasData" class="ghost-btn" :disabled="isLoading" @click="handleBackToDefault">
        返回最近查询
      </button>
    </div>

    <!-- 错误信息 -->
    <div v-if="error" class="error-message">{{ error }}</div>

    <!-- 内容区域 -->
    <div v-if="hasData" class="content-area">
      <div class="fund-info-container">
        <div class="result-actions">
          <FundRefreshButtons :code="activeFundCode" :disabled="isLoading" @refreshed="handleFundRefreshed" />
        </div>
        <FundInfoCard :fund-info="fundInfoStore.fundInfo" />
        <FundPriceChart :history="fundInfoStore.fundHistory" />
      </div>
    </div>

    <!-- 默认：最近查询的基金（localStorage 保留 20 条） -->
    <div v-else class="recent-section">
      <h3 class="section-title">最近查询</h3>
      <p class="section-hint">保留最近查询过的 20 条基金记录；点击可重新查询。</p>
      <div v-if="fundInfoStore.recentFunds.length === 0" class="empty-box">
        暂无最近查询记录，请输入基金代码开始查询。
      </div>
      <div v-else class="recent-list">
        <button
          v-for="fund in fundInfoStore.recentFunds"
          :key="fund.code"
          class="recent-item"
          :disabled="isLoading"
          @click="handleSelectRecent(fund.code)"
        >
          <span class="recent-code">{{ fund.code }}</span>
          <span class="recent-name">{{ fund.name || '--' }}</span>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onActivated } from 'vue'
import { useFundInfoStore } from '@/features/investment/modules/fund_info/stores/fundInfoStore.ts'
import FundInfoCard from '@/features/investment/modules/fund_info/components/FundInfoCard.vue'
import FundPriceChart from '@/features/investment/modules/fund_info/components/FundPriceChart.vue'
import FundRefreshButtons from '@/features/investment/modules/fund_info/components/FundRefreshButtons.vue'
import type { FundRefreshData } from '@/features/investment/modules/fund_info/services/fundInfoService.ts'

const fundInfoStore = useFundInfoStore()

const fundCodeInput = ref('')

const isLoading = computed(() => fundInfoStore.isLoading)
const error = computed(() => fundInfoStore.error)
const hasData = computed(() => fundInfoStore.fundInfo !== null || fundInfoStore.fundHistory.length > 0)
const activeFundCode = computed(() => fundInfoStore.fundInfo?.code || fundInfoStore.fundCode || '')

const reloadRecent = () => {
  fundInfoStore.reloadRecentFunds()
}

onMounted(reloadRecent)
onActivated(reloadRecent)

const handleSearch = async () => {
  const code = fundCodeInput.value.trim()
  if (!code) return

  await fundInfoStore.loadAllData(code)
}

const handleSelectRecent = async (code: string) => {
  fundCodeInput.value = code
  await fundInfoStore.loadAllData(code)
}

const handleBackToDefault = () => {
  fundCodeInput.value = ''
  fundInfoStore.backToDefault()
}

const handleFundRefreshed = async (payload: FundRefreshData) => {
  await fundInfoStore.reloadFundData(payload.code)
}
</script>

<style scoped lang="scss">
.investment-container {
  max-width: 1500px;
  margin: 0 auto;
  padding: 20px;

  .fund-input-section {
    display: flex;
    justify-content: left;
    align-items: center;
    gap: 10px;
    margin-bottom: 20px;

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

  .error-message {
    text-align: center;
    color: #d32f2f;
    padding: 10px;
    margin-bottom: 20px;
  }

  .content-area {
    min-height: 400px;
  }

  .recent-section {
    background: white;
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);

    .section-title {
      margin: 0 0 6px 0;
      font-size: 18px;
      color: #333;
    }

    .section-hint {
      margin: 0 0 14px 0;
      font-size: 12px;
      color: #777;
    }

    .empty-box {
      padding: 28px 16px;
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
  }
}

.fund-info-container {
  display: flex;
  flex-direction: column;
  gap: 20px;

  .result-actions {
    display: flex;
    justify-content: flex-start;
  }
}
</style>
