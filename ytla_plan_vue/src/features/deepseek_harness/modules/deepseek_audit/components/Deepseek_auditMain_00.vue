<template>
  <div class="da-main">
    <ReturnToPlanDashboardButton />
    <header class="da-hero">
      <div class="da-hero__copy">
        <p class="da-hero__eyebrow">{{ t('deepseek_harness.modules.deepseek_audit.main.eyebrow') }}</p>
        <h1>{{ t('deepseek_harness.modules.deepseek_audit.main.title') }}</h1>
        <p class="da-hero__subtitle">{{ t('deepseek_harness.modules.deepseek_audit.main.subtitle') }}</p>
      </div>
      <div class="da-hero__actions">
        <button type="button" class="da-button" :disabled="store.loading" @click="store.refresh()">
          <i class="fa-solid fa-rotate" :class="{ 'fa-spin': store.loading }" aria-hidden="true"></i>
          {{ t('deepseek_harness.modules.deepseek_audit.main.refresh') }}
        </button>
        <button type="button" class="da-button da-button--primary" :disabled="store.syncing" @click="store.syncAndRefresh(false)">
          <i class="fa-solid fa-cloud-arrow-down" :class="{ 'fa-spin': store.syncing }" aria-hidden="true"></i>
          {{ store.syncing ? t('deepseek_harness.modules.deepseek_audit.main.syncing') : t('deepseek_harness.modules.deepseek_audit.main.sync_sessions') }}
        </button>
      </div>
    </header>

    <div v-if="store.syncError" class="da-notice da-notice--error" role="alert">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <span>{{ t('deepseek_harness.modules.deepseek_audit.main.sync_error', { message: store.syncError }) }}</span>
    </div>
    <div v-else-if="store.lastSync" class="da-notice" role="status">
      <i class="fa-solid fa-circle-check" aria-hidden="true"></i>
      <span>
        {{ t('deepseek_harness.modules.deepseek_audit.main.sync_result', {
          scanned: store.lastSync.scanned,
          imported: store.lastSync.imported,
          updated: store.lastSync.updated,
          skipped: store.lastSync.skipped,
          other: store.lastSync.skipped_other_workspace,
          errors: store.lastSync.errors,
        }) }}
      </span>
    </div>

    <section v-if="store.loading && !store.overview" class="da-state">
      <span class="da-spinner" aria-hidden="true"></span>
      {{ t('deepseek_harness.modules.deepseek_audit.main.loading') }}
    </section>

    <section v-else-if="store.error && !store.overview" class="da-state da-state--error">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <p>{{ store.error }}</p>
      <button type="button" class="da-button" @click="store.refresh()">
        {{ t('deepseek_harness.modules.deepseek_audit.common.retry') }}
      </button>
    </section>

    <template v-else-if="store.overview">
      <div v-if="store.error" class="da-notice da-notice--error" role="alert">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <span>{{ store.error }}</span>
      </div>

      <section class="da-stats">
        <article class="da-stat">
          <span class="da-stat__label">{{ t('deepseek_harness.modules.deepseek_audit.main.stats.runs') }}</span>
          <strong>{{ formatAuditNumber(store.overview.run_count) }}</strong>
        </article>
        <article class="da-stat">
          <span class="da-stat__label">{{ t('deepseek_harness.modules.deepseek_audit.main.stats.api_calls') }}</span>
          <strong>{{ formatAuditNumber(store.overview.api_call_count) }}</strong>
        </article>
        <article class="da-stat da-stat--wide">
          <span class="da-stat__label">{{ t('deepseek_harness.modules.deepseek_audit.main.stats.tokens') }}</span>
          <strong>{{ formatAuditNumber(store.overview.total_tokens) }}</strong>
          <small>
            {{ t('deepseek_harness.modules.deepseek_audit.main.stats.tokens_detail', {
              miss: formatAuditNumber(store.overview.input_tokens),
              hit: formatAuditNumber(store.overview.cache_read_tokens),
              output: formatAuditNumber(store.overview.output_tokens),
            }) }}
          </small>
        </article>
        <article class="da-stat da-stat--wide">
          <span class="da-stat__label">{{ t('deepseek_harness.modules.deepseek_audit.main.stats.cost') }}</span>
          <strong>{{ formatAuditCost(store.overview.cost_cny) }}</strong>
          <small>{{ t('deepseek_harness.modules.deepseek_audit.main.stats.cost_note') }}</small>
        </article>
        <article class="da-stat da-stat--wide">
          <span class="da-stat__label">{{ t('deepseek_harness.modules.deepseek_audit.main.stats.last_run') }}</span>
          <strong class="da-stat__time">{{ formatAuditTime(store.overview.last_run_at) }}</strong>
          <small class="da-stat__db" :title="store.overview.db_path">{{ store.overview.db_path }}</small>
        </article>
      </section>

      <section class="da-groups">
        <article v-for="group in groupCards" :key="group.key" class="da-group">
          <h2>{{ t(group.titleKey) }}</h2>
          <div v-for="row in group.rows" :key="String(row.key)" class="da-group__row">
            <span class="da-group__key" :title="String(row.key)">{{ row.key || '—' }}</span>
            <span>{{ row.run_count }} · {{ formatAuditCost(row.cost_cny) }}</span>
          </div>
          <p v-if="!group.rows.length" class="da-muted">{{ t('deepseek_harness.modules.deepseek_audit.common.none') }}</p>
        </article>
      </section>

      <section class="da-panel">
        <header class="da-panel__head">
          <h2><i class="fa-solid fa-filter" aria-hidden="true"></i> {{ t('deepseek_harness.modules.deepseek_audit.main.filters.title') }}</h2>
          <div class="da-panel__actions">
            <button type="button" class="da-button da-button--small" @click="applyFilters">
              {{ t('deepseek_harness.modules.deepseek_audit.main.filters.apply') }}
            </button>
            <button type="button" class="da-button da-button--small da-button--ghost" @click="resetFilters">
              {{ t('deepseek_harness.modules.deepseek_audit.main.filters.reset') }}
            </button>
          </div>
        </header>
        <div class="da-filters">
          <label>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.filters.source') }}</span>
            <select v-model="store.filters.source">
              <option value="">{{ t('deepseek_harness.modules.deepseek_audit.main.filters.all') }}</option>
              <option v-for="value in sourceOptions" :key="value" :value="value">{{ labelSource(value) }}</option>
            </select>
          </label>
          <label>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.filters.model') }}</span>
            <select v-model="store.filters.model">
              <option value="">{{ t('deepseek_harness.modules.deepseek_audit.main.filters.all') }}</option>
              <option v-for="value in modelOptions" :key="value" :value="value">{{ value }}</option>
            </select>
          </label>
          <label>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.filters.user') }}</span>
            <select v-model="store.filters.user">
              <option value="">{{ t('deepseek_harness.modules.deepseek_audit.main.filters.all') }}</option>
              <option v-for="value in userOptions" :key="value" :value="value">{{ value }}</option>
            </select>
          </label>
          <label>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.filters.status') }}</span>
            <select v-model="store.filters.status">
              <option value="">{{ t('deepseek_harness.modules.deepseek_audit.main.filters.all') }}</option>
              <option v-for="value in statusOptions" :key="value" :value="value">{{ labelStatus(value) }}</option>
            </select>
          </label>
          <label>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.filters.item_id') }}</span>
            <input v-model="store.filters.item_id" type="text" inputmode="numeric" :placeholder="t('deepseek_harness.modules.deepseek_audit.main.filters.item_placeholder')" @keyup.enter="applyFilters" />
          </label>
          <label>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.filters.started_after') }}</span>
            <input v-model="store.filters.started_after" type="text" :placeholder="t('deepseek_harness.modules.deepseek_audit.main.filters.time_placeholder')" @keyup.enter="applyFilters" />
          </label>
          <label>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.filters.started_before') }}</span>
            <input v-model="store.filters.started_before" type="text" :placeholder="t('deepseek_harness.modules.deepseek_audit.main.filters.time_placeholder')" @keyup.enter="applyFilters" />
          </label>
          <label class="da-filters__search">
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.filters.q') }}</span>
            <input v-model="store.filters.q" type="search" :placeholder="t('deepseek_harness.modules.deepseek_audit.main.filters.search_placeholder')" @keyup.enter="applyFilters" />
          </label>
        </div>
      </section>

      <section class="da-runs-panel">
        <header class="da-panel__head">
          <h2><i class="fa-solid fa-list" aria-hidden="true"></i> {{ t('deepseek_harness.modules.deepseek_audit.main.runs.title') }} <small>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.count', { total: store.total }) }}</small></h2>
          <span v-if="store.runsLoading" class="da-spinner da-spinner--small" aria-hidden="true"></span>
        </header>

        <div v-if="!store.runs.length && !store.runsLoading" class="da-empty">
          <i class="fa-regular fa-chart-bar" aria-hidden="true"></i>
          <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.empty') }}</h3>
          <p>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.empty_hint') }}</p>
        </div>

        <div v-else class="da-table-wrap">
          <table class="da-table">
            <thead>
              <tr>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.time') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.source') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.task') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.user') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.model') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.tokens') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.calls') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.cost') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.columns.status') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="run in store.runs"
                :key="run.run_id"
                class="da-row"
                :class="{ 'is-selected': store.selectedRunId === run.run_id }"
                @click="store.selectRun(run.run_id)"
              >
                <td class="da-nowrap">{{ formatAuditTime(run.started_at) }}</td>
                <td>
                  <span class="da-tag" :class="`is-${run.source}`">{{ labelSource(run.source) }}</span>
                  <small>{{ labelTrigger(run.trigger_source) }}</small>
                </td>
                <td>
                  <strong v-if="run.item_id" class="da-card-ref">#{{ run.item_id }}</strong>
                  <span class="da-task-title">{{ run.item_title || run.trigger_reason || '—' }}</span>
                  <small v-if="run.item_title && run.trigger_reason">{{ truncateAuditText(run.trigger_reason, 90) }}</small>
                </td>
                <td>
                  {{ run.user_name || '—' }}
                  <small>{{ run.user_kind || '' }}</small>
                </td>
                <td>
                  {{ run.model || '—' }}
                  <small>{{ run.provider || '' }}</small>
                </td>
                <td class="da-nowrap">
                  {{ formatAuditNumber(run.input_tokens) }} / {{ formatAuditNumber(run.cache_read_tokens) }} / {{ formatAuditNumber(run.output_tokens) }}
                </td>
                <td>{{ run.api_call_count }}</td>
                <td class="da-nowrap">{{ formatAuditCost(run.cost_cny) }}</td>
                <td>
                  <span class="da-status" :class="`is-${run.status}`">{{ labelStatus(run.status) }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <footer v-if="store.total > store.filters.limit" class="da-pagination">
          <button type="button" class="da-button da-button--small" :disabled="!hasPrevPage" @click="store.changePage(store.filters.offset - store.filters.limit)">
            {{ t('deepseek_harness.modules.deepseek_audit.main.runs.page_prev') }}
          </button>
          <span>{{ t('deepseek_harness.modules.deepseek_audit.main.runs.page_info', { from: pageFrom, to: pageTo, total: store.total }) }}</span>
          <button type="button" class="da-button da-button--small" :disabled="!hasNextPage" @click="store.changePage(store.filters.offset + store.filters.limit)">
            {{ t('deepseek_harness.modules.deepseek_audit.main.runs.page_next') }}
          </button>
        </footer>
      </section>

    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import ReturnToPlanDashboardButton from '@/features/planManage/modules/_type/ui/ReturnToPlanDashboardButton.vue'
import { useDeepseekAuditStore } from '@/features/deepseek_harness/modules/deepseek_audit/stores/deepseekAuditStore.ts'
import {
  formatAuditCost,
  formatAuditNumber,
  formatAuditTime,
  truncateAuditText,
} from '@/features/deepseek_harness/modules/deepseek_audit/utils/deepseekAuditFormat.ts'

const store = useDeepseekAuditStore()
const { t, te } = useI18n()

onMounted(() => {
  store.initialize()
})

const sourceOptions = computed(() => {
  const values = store.overview?.filters?.sources || []
  return values.length ? values : ['watcher', 'dsh_gui', 'direct_api']
})
const modelOptions = computed(() => store.overview?.filters?.models || [])
const userOptions = computed(() => store.overview?.filters?.users || [])
const statusOptions = computed(() => {
  const values = store.overview?.filters?.statuses || []
  return values.length ? values : ['completed', 'failed', 'running', 'interrupted']
})

const groupCards = computed(() => [
  {
    key: 'source',
    titleKey: 'deepseek_harness.modules.deepseek_audit.main.groups.by_source',
    rows: store.overview?.by_source || [],
  },
  {
    key: 'model',
    titleKey: 'deepseek_harness.modules.deepseek_audit.main.groups.by_model',
    rows: store.overview?.by_model || [],
  },
  {
    key: 'user',
    titleKey: 'deepseek_harness.modules.deepseek_audit.main.groups.by_user',
    rows: store.overview?.by_user || [],
  },
])

const pageFrom = computed(() => (store.total ? store.filters.offset + 1 : 0))
const pageTo = computed(() => Math.min(store.filters.offset + store.runs.length, store.total))
const hasPrevPage = computed(() => store.filters.offset > 0)
const hasNextPage = computed(() => store.filters.offset + store.filters.limit < store.total)

function labelWithFallback(prefix: string, value: string | null | undefined): string {
  if (!value) return '—'
  const key = `${prefix}.${value}`
  return te(key) ? t(key) : value
}
function labelSource(value: string | null | undefined) {
  return labelWithFallback('deepseek_harness.modules.deepseek_audit.sources', value)
}
function labelTrigger(value: string | null | undefined) {
  return labelWithFallback('deepseek_harness.modules.deepseek_audit.triggers', value)
}
function labelStatus(value: string | null | undefined) {
  return labelWithFallback('deepseek_harness.modules.deepseek_audit.statuses', value)
}

function applyFilters() {
  store.setFilter({ ...store.filters, offset: 0 })
}

function resetFilters() {
  store.resetFilters()
}
</script>

<style scoped lang="scss">
.da-main {
  --da-accent: #6b4f9e;
  --da-accent-soft: #f1ebff;
  --da-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --da-muted: #66707d;
  --da-error: #b23a48;
  --da-ok: #2f7d5a;
  display: grid;
  gap: 1rem;
  color: var(--color-text);
}

.da-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
  flex-wrap: wrap;

  &__eyebrow {
    margin: 0 0 0.25rem;
    color: var(--da-accent);
    font-size: 0.65rem;
    font-weight: 800;
    letter-spacing: 0.14em;
    text-transform: uppercase;
  }

  h1 {
    margin: 0;
    color: var(--color-heading);
    font-size: 1.5rem;
  }

  &__subtitle {
    margin: 0.4rem 0 0;
    max-width: 70ch;
    color: var(--da-muted);
    font-size: 0.8rem;
    line-height: 1.6;
  }

  &__actions {
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
  }
}

.da-button {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.5rem 0.85rem;
  border: 1px solid var(--da-line);
  border-radius: 0.6rem;
  background: var(--color-surface, #fff);
  color: var(--color-text);
  font-size: 0.75rem;
  font-weight: 700;
  cursor: pointer;

  &:disabled {
    opacity: 0.55;
    cursor: wait;
  }

  &--primary {
    border-color: transparent;
    background: var(--da-accent);
    color: #fff;
  }

  &--ghost {
    background: transparent;
  }

  &--small {
    padding: 0.35rem 0.65rem;
    font-size: 0.7rem;
  }
}

.da-notice {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  padding: 0.55rem 0.75rem;
  border: 1px solid var(--da-line);
  border-radius: 0.6rem;
  background: var(--da-accent-soft);
  color: var(--color-text);
  font-size: 0.72rem;
  line-height: 1.5;

  &--error {
    border-color: color-mix(in srgb, var(--da-error) 35%, transparent);
    background: color-mix(in srgb, var(--da-error) 10%, transparent);
    color: var(--da-error);
  }
}

.da-state {
  display: grid;
  place-items: center;
  gap: 0.5rem;
  padding: 2.5rem 1rem;
  color: var(--da-muted);
  font-size: 0.8rem;

  &--error {
    color: var(--da-error);
  }
}

.da-spinner {
  width: 1.2rem;
  height: 1.2rem;
  border: 2px solid var(--da-line);
  border-top-color: var(--da-accent);
  border-radius: 50%;
  animation: da-spin 0.8s linear infinite;

  &--small {
    width: 0.85rem;
    height: 0.85rem;
  }
}

@keyframes da-spin {
  to { transform: rotate(360deg); }
}

.da-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr));
  gap: 0.75rem;
}

.da-stat {
  display: grid;
  gap: 0.25rem;
  padding: 0.85rem;
  border: 1px solid var(--da-line);
  border-radius: 0.8rem;
  background: var(--color-surface, #fff);

  &__label {
    color: var(--da-muted);
    font-size: 0.68rem;
    font-weight: 700;
  }

  strong {
    color: var(--color-heading);
    font-size: 1.25rem;
  }

  small {
    color: var(--da-muted);
    font-size: 0.66rem;
    line-height: 1.45;
    overflow-wrap: anywhere;
  }

  &__time {
    font-size: 0.95rem !important;
  }

  &__db {
    font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  }
}

.da-groups {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  gap: 0.75rem;
}

.da-group {
  padding: 0.75rem;
  border: 1px solid var(--da-line);
  border-radius: 0.8rem;
  background: var(--color-surface, #fff);

  h2 {
    margin: 0 0 0.45rem;
    color: var(--color-heading);
    font-size: 0.78rem;
  }

  &__row {
    display: flex;
    justify-content: space-between;
    gap: 0.5rem;
    padding: 0.22rem 0;
    color: var(--da-muted);
    font-size: 0.68rem;
    border-top: 1px dashed var(--da-line);
  }

  &__key {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.da-panel,
.da-runs-panel,
.da-detail-panel {
  display: grid;
  gap: 0.75rem;
  padding: 0.85rem;
  border: 1px solid var(--da-line);
  border-radius: 0.85rem;
  background: var(--color-surface, #fff);
  min-width: 0;
}

.da-panel__head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.6rem;

  h2 {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    margin: 0;
    color: var(--color-heading);
    font-size: 0.85rem;

    small {
      color: var(--da-muted);
      font-size: 0.65rem;
      font-weight: 500;
    }
  }

  &__actions {
    display: flex;
    gap: 0.4rem;
  }
}

.da-filters {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr));
  gap: 0.6rem;

  label {
    display: grid;
    gap: 0.25rem;
    min-width: 0;
  }

  span {
    color: var(--da-muted);
    font-size: 0.65rem;
    font-weight: 700;
  }

  input,
  select {
    width: 100%;
    min-width: 0;
    box-sizing: border-box;
    padding: 0.42rem 0.5rem;
    border: 1px solid var(--da-line);
    border-radius: 0.5rem;
    background: var(--color-bg, #fff);
    color: var(--color-text);
    font-size: 0.72rem;
  }

  &__search {
    grid-column: 1 / -1;
  }
}

.da-table-wrap {
  overflow-x: auto;
}

.da-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.7rem;

  th,
  td {
    padding: 0.48rem 0.5rem;
    border-bottom: 1px solid var(--da-line);
    text-align: left;
    vertical-align: top;
  }

  th {
    color: var(--da-muted);
    font-size: 0.62rem;
    font-weight: 800;
    white-space: nowrap;
  }

  small {
    display: block;
    margin-top: 0.15rem;
    color: var(--da-muted);
    font-size: 0.62rem;
  }

  &--compact {
    font-size: 0.66rem;

    th,
    td {
      padding: 0.3rem 0.35rem;
    }
  }
}

.da-row {
  cursor: pointer;
  transition: background 0.15s ease;

  &:hover {
    background: color-mix(in srgb, var(--da-accent) 7%, transparent);
  }

  &.is-selected {
    background: var(--da-accent-soft);
  }
}

.da-nowrap {
  white-space: nowrap;
}

.da-tag,
.da-status {
  display: inline-block;
  padding: 0.12rem 0.4rem;
  border-radius: 999px;
  background: var(--da-accent-soft);
  color: var(--da-accent);
  font-size: 0.6rem;
  font-weight: 700;
  white-space: nowrap;
}

.da-status {
  &.is-completed { color: var(--da-ok); background: color-mix(in srgb, var(--da-ok) 12%, transparent); }
  &.is-failed { color: var(--da-error); background: color-mix(in srgb, var(--da-error) 12%, transparent); }
  &.is-interrupted { color: #9a6718; background: color-mix(in srgb, #9a6718 12%, transparent); }
}

.da-card-ref {
  display: inline-block;
  margin-right: 0.3rem;
  color: var(--da-accent);
}

.da-task-title {
  overflow-wrap: anywhere;
}

.da-muted {
  margin: 0;
  color: var(--da-muted);
  font-size: 0.7rem;
}

.da-error-text {
  color: var(--da-error);
  font-size: 0.72rem;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.da-empty {
  display: grid;
  place-items: center;
  gap: 0.35rem;
  padding: 1.5rem 0.75rem;
  color: var(--da-muted);
  text-align: center;
  font-size: 0.75rem;

  h3 {
    margin: 0;
    color: var(--color-heading);
    font-size: 0.85rem;
  }

  p {
    margin: 0;
  }
}

.da-pagination {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  color: var(--da-muted);
  font-size: 0.68rem;
}

.da-detail-meta {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr));
  gap: 0.55rem;

  div {
    display: grid;
    gap: 0.18rem;
    padding: 0.5rem;
    border: 1px solid var(--da-line);
    border-radius: 0.55rem;
    min-width: 0;
  }

  span {
    color: var(--da-muted);
    font-size: 0.62rem;
    font-weight: 700;
  }

  strong {
    font-size: 0.72rem;
    overflow-wrap: anywhere;
  }

  small {
    color: var(--da-muted);
    font-size: 0.62rem;
  }
}

.da-detail-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr));
  gap: 0.75rem;
  min-width: 0;
}

.da-detail-block {
  display: grid;
  gap: 0.45rem;
  min-width: 0;

  h3 {
    margin: 0;
    color: var(--color-heading);
    font-size: 0.76rem;
  }

  h4 {
    margin: 0.35rem 0 0;
    color: var(--da-muted);
    font-size: 0.68rem;
  }

  > p {
    margin: 0;
    font-size: 0.72rem;
    line-height: 1.55;
    overflow-wrap: anywhere;
  }
}

.da-kv {
  display: grid;
  gap: 0.3rem;
  margin: 0;

  div {
    display: flex;
    justify-content: space-between;
    gap: 0.6rem;
    border-top: 1px dashed var(--da-line);
    padding-top: 0.3rem;
  }

  dt {
    color: var(--da-muted);
    font-size: 0.66rem;
  }

  dd {
    margin: 0;
    font-size: 0.7rem;
    text-align: right;
    overflow-wrap: anywhere;
  }
}

.da-json,
.da-text {
  margin: 0;
  padding: 0.55rem;
  max-height: 22rem;
  overflow: auto;
  border: 1px solid var(--da-line);
  border-radius: 0.5rem;
  background: color-mix(in srgb, var(--color-bg, #f7f7fa) 88%, #000 2%);
  color: var(--color-text);
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.64rem;
  line-height: 1.5;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.da-text {
  max-height: 18rem;
}

.da-step {
  display: grid;
  gap: 0.4rem;
  padding: 0.55rem;
  border: 1px solid var(--da-line);
  border-radius: 0.6rem;

  &__head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.68rem;
    color: var(--da-muted);

    strong {
      color: var(--color-heading);
    }
  }

  &__usage {
    margin-left: auto;
    font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  }

  &__block {
    display: grid;
    gap: 0.25rem;
  }
}

.da-json-details,
.da-trace-event {
  border-top: 1px dashed var(--da-line);
  padding-top: 0.3rem;

  summary {
    cursor: pointer;
    font-size: 0.68rem;
    color: var(--da-muted);
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    align-items: center;
  }

  pre {
    margin-top: 0.35rem;
  }
}

.da-trace-seq,
.da-trace-type,
.da-trace-phase,
.da-trace-tool,
.da-trace-time {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.62rem;
}

.da-trace-type {
  color: var(--da-accent);
  font-weight: 700;
}

.da-trace-time {
  margin-left: auto;
}

.da-mono {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.64rem;
}
</style>
