<template>
  <div class="da-side">
    <header class="da-side__head">
      <p class="da-side__eyebrow">{{ t('deepseek_harness.modules.deepseek_audit.side.eyebrow') }}</p>
      <h2>{{ t('deepseek_harness.modules.deepseek_audit.side.title') }}</h2>
      <p>{{ t('deepseek_harness.modules.deepseek_audit.side.subtitle') }}</p>
    </header>

    <template v-if="store.detail">
      <div class="da-side__toolbar">
        <button type="button" class="da-button" @click="store.clearSelectedRun()">
          <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
          {{ t('deepseek_harness.modules.deepseek_audit.side.back_to_default') }}
        </button>
        <span v-if="store.detailLoading" class="da-spinner" aria-hidden="true"></span>
      </div>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.title') }}</h3>
        <div class="da-detail-meta">
          <div>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.status') }}</span>
            <strong><span class="da-status" :class="`is-${store.detail.run.status}`">{{ labelStatus(store.detail.run.status) }}</span></strong>
          </div>
          <div>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.user') }}</span>
            <strong>{{ store.detail.run.user_name }} <small>({{ store.detail.run.user_kind }})</small></strong>
          </div>
          <div>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.model') }}</span>
            <strong>{{ store.detail.run.model || '—' }} <small>{{ store.detail.run.provider }}</small></strong>
          </div>
          <div>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.region') }}</span>
            <strong>{{ store.detail.run.region }} · {{ store.detail.run.currency }}</strong>
          </div>
          <div>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.session') }}</span>
            <strong class="da-mono">{{ store.detail.run.session_id || '—' }}</strong>
            <small>{{ labelLink(store.detail.run.session_link_method) }}</small>
          </div>
          <div>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.permission') }}</span>
            <strong>{{ store.detail.run.permission_mode || '—' }}</strong>
          </div>
          <div>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.duration') }}</span>
            <strong>{{ formatAuditDuration(store.detail.run.duration_ms) }}</strong>
          </div>
          <div>
            <span>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.time_range') }}</span>
            <strong>{{ formatAuditTime(store.detail.run.started_at) }} → {{ formatAuditTime(store.detail.run.ended_at) }}</strong>
          </div>
        </div>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.trigger_reason') }}</h3>
        <p class="da-side__line">{{ store.detail.run.trigger_reason || '—' }}</p>
        <p v-if="store.detail.run.error_message" class="da-error-text">
          <strong>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.error') }}:</strong>
          {{ store.detail.run.error_message }}
        </p>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.tokens_title') }}</h3>
        <dl class="da-kv">
          <div><dt>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.tokens') }}</dt><dd>{{ formatAuditNumber(store.detail.run.input_tokens) }} / {{ formatAuditNumber(store.detail.run.cache_read_tokens) }} / {{ formatAuditNumber(store.detail.run.output_tokens) }} / {{ formatAuditNumber(store.detail.run.cache_write_tokens) }}</dd></div>
          <div><dt>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.api_calls') }}</dt><dd>{{ store.detail.run.api_call_count }}</dd></div>
          <div><dt>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.cost_original') }}</dt><dd>{{ store.detail.run.currency }} {{ Number(store.detail.run.cost_original || 0).toFixed(6) }}</dd></div>
          <div><dt>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.cost_cny') }}</dt><dd><strong>{{ formatAuditCost(store.detail.run.cost_cny) }}</strong> <small>{{ t('deepseek_harness.modules.deepseek_audit.common.estimated') }}</small></dd></div>
        </dl>
        <h4>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.cost_breakdown') }}</h4>
        <div class="da-table-wrap">
          <table class="da-table da-table--compact">
            <thead>
              <tr>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.category_type') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.unit_price') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.category_tokens') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.category_cost_original') }}</th>
                <th>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.category_cost_cny') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="category in costCategories" :key="category.key">
                <td>{{ labelCategory(category.key) }}</td>
                <td>{{ category.unit }}</td>
                <td>{{ formatAuditNumber(category.tokens) }}</td>
                <td>{{ category.original.toFixed(6) }}</td>
                <td>{{ category.cny.toFixed(6) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="da-side__section da-detail-grid">
        <div class="da-side__detail-block">
          <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.price_snapshot') }}</h3>
          <pre class="da-json">{{ formatAuditJson(store.detail.run.price_snapshot) }}</pre>
        </div>
        <div class="da-side__detail-block">
          <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.trigger_events') }}</h3>
          <pre class="da-json">{{ formatAuditJson(store.detail.run.trigger_events) }}</pre>
        </div>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.prompt_title') }}</h3>
        <pre class="da-text">{{ store.detail.run.prompt_text || '—' }}</pre>
      </section>

      <section class="da-side__section da-detail-grid">
        <div class="da-side__detail-block">
          <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.final_title') }}</h3>
          <pre class="da-text">{{ store.detail.run.final_answer || '—' }}</pre>
        </div>
        <div class="da-side__detail-block">
          <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.reasoning_title') }}</h3>
          <pre class="da-text">{{ store.detail.run.reasoning_text || '—' }}</pre>
        </div>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.steps_title', { count: store.detail.steps.length }) }}</h3>
        <p v-if="!store.detail.steps.length" class="da-side__muted">{{ t('deepseek_harness.modules.deepseek_audit.main.detail.steps_empty') }}</p>
        <article v-for="step in store.detail.steps" :key="step.step_id" class="da-step">
          <header class="da-step__head">
            <strong>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.step', { index: step.step_index }) }}</strong>
            <span>{{ step.step_type }} · {{ step.model || '—' }} · {{ formatAuditTime(step.timestamp) }}</span>
            <span class="da-step__usage">
              {{ formatAuditNumber(step.input_tokens) }} / {{ formatAuditNumber(step.cache_read_tokens) }} / {{ formatAuditNumber(step.output_tokens) }}
              · {{ formatAuditCost(step.cost_cny) }}
            </span>
          </header>
          <div v-if="step.reasoning_text" class="da-step__block">
            <h4>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.step_reasoning') }}</h4>
            <pre class="da-text">{{ step.reasoning_text }}</pre>
          </div>
          <div v-if="step.text_content" class="da-step__block">
            <h4>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.step_text') }}</h4>
            <pre class="da-text">{{ step.text_content }}</pre>
          </div>
          <details v-if="step.tool_calls && step.tool_calls.length" class="da-json-details">
            <summary>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.step_tools') }} ({{ step.tool_calls.length }})</summary>
            <pre class="da-json">{{ formatAuditJson(step.tool_calls) }}</pre>
          </details>
          <details class="da-json-details">
            <summary>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.step_message') }}</summary>
            <pre class="da-json">{{ formatAuditJson(step.full_message) }}</pre>
          </details>
        </article>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.trace_title', { count: store.detail.trace.length }) }}</h3>
        <p v-if="!store.detail.trace.length" class="da-side__muted">{{ t('deepseek_harness.modules.deepseek_audit.main.detail.trace_empty') }}</p>
        <details v-for="event in store.detail.trace" :key="event.trace_id" class="da-trace-event">
          <summary>
            <span class="da-trace-seq">#{{ event.seq }}</span>
            <span class="da-trace-type">{{ event.event_type }}</span>
            <span class="da-trace-phase">{{ event.phase }}</span>
            <span v-if="event.tool_name" class="da-trace-tool">{{ event.tool_name }}</span>
            <span class="da-trace-time">{{ formatAuditTime(event.event_time) }}</span>
          </summary>
          <pre class="da-json">{{ formatAuditJson(event.payload) }}</pre>
        </details>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.main.detail.metadata_title') }}</h3>
        <pre class="da-json">{{ formatAuditJson(store.detail.run.metadata) }}</pre>
      </section>
    </template>

    <template v-else>
      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.side.scope_title') }}</h3>
        <ul class="da-side__list">
          <li><i class="fa-solid fa-robot" aria-hidden="true"></i>{{ t('deepseek_harness.modules.deepseek_audit.side.scope_watcher') }}</li>
          <li><i class="fa-solid fa-desktop" aria-hidden="true"></i>{{ t('deepseek_harness.modules.deepseek_audit.side.scope_gui') }}</li>
          <li><i class="fa-solid fa-code" aria-hidden="true"></i>{{ t('deepseek_harness.modules.deepseek_audit.side.scope_api') }}</li>
        </ul>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.side.content_title') }}</h3>
        <ul class="da-side__list">
          <li><i class="fa-solid fa-align-left" aria-hidden="true"></i>{{ t('deepseek_harness.modules.deepseek_audit.side.content_full') }}</li>
          <li><i class="fa-solid fa-user" aria-hidden="true"></i>{{ t('deepseek_harness.modules.deepseek_audit.side.content_user') }}</li>
          <li><i class="fa-solid fa-shield-halved" aria-hidden="true"></i>{{ t('deepseek_harness.modules.deepseek_audit.side.content_redact') }}</li>
        </ul>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.side.pricing_title') }}</h3>
        <ul class="da-side__list">
          <li><i class="fa-solid fa-tags" aria-hidden="true"></i>{{ t('deepseek_harness.modules.deepseek_audit.side.pricing_regions') }}</li>
          <li><i class="fa-solid fa-coins" aria-hidden="true"></i>{{ t('deepseek_harness.modules.deepseek_audit.side.pricing_rmb') }}</li>
        </ul>
        <p v-if="store.overview?.pricing" class="da-side__code">
          {{ t('deepseek_harness.modules.deepseek_audit.side.pricing_override', { path: store.overview.pricing.override_path }) }}
        </p>
      </section>

      <section class="da-side__section">
        <h3>{{ t('deepseek_harness.modules.deepseek_audit.side.selected_title') }}</h3>
        <p class="da-side__muted">{{ t('deepseek_harness.modules.deepseek_audit.side.selected_none') }}</p>
        <p class="da-side__line">{{ t('deepseek_harness.modules.deepseek_audit.main.detail.empty') }}</p>
        <p v-if="store.lastSync" class="da-side__line">
          {{ t('deepseek_harness.modules.deepseek_audit.side.selected_sync', {
            scanned: store.lastSync.scanned,
            imported: store.lastSync.imported,
          }) }}
        </p>
      </section>

      <section v-if="store.overview?.db_path" class="da-side__section">
        <p class="da-side__code">{{ t('deepseek_harness.modules.deepseek_audit.side.db_path', { path: store.overview.db_path }) }}</p>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDeepseekAuditStore } from '@/features/deepseek_harness/modules/deepseek_audit/stores/deepseekAuditStore.ts'
import {
  formatAuditCost,
  formatAuditDuration,
  formatAuditJson,
  formatAuditNumber,
  formatAuditTime,
} from '@/features/deepseek_harness/modules/deepseek_audit/utils/deepseekAuditFormat.ts'

const store = useDeepseekAuditStore()
const { t, te } = useI18n()

const costCategories = computed(() => {
  const categories = (store.detail?.run.cost_detail?.categories || {}) as Record<string, any>
  return Object.entries(categories).map(([key, value]) => ({
    key,
    tokens: Number(value?.tokens ?? 0),
    unit: Number(value?.unit_price_per_million ?? 0),
    original: Number(value?.cost_original ?? 0),
    cny: Number(value?.cost_cny ?? 0),
  }))
})

function labelWithFallback(prefix: string, value: string | null | undefined): string {
  if (!value) return '—'
  const key = `${prefix}.${value}`
  return te(key) ? t(key) : value
}
function labelStatus(value: string | null | undefined) {
  return labelWithFallback('deepseek_harness.modules.deepseek_audit.statuses', value)
}
function labelLink(value: string | null | undefined) {
  return labelWithFallback('deepseek_harness.modules.deepseek_audit.links', value)
}
function labelCategory(value: string) {
  return labelWithFallback('deepseek_harness.modules.deepseek_audit.categories', value)
}
</script>

<style scoped lang="scss">
.da-side {
  --da-accent: #6b4f9e;
  --da-accent-soft: #f1ebff;
  --da-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --da-muted: #66707d;
  --da-error: #b23a48;
  --da-ok: #2f7d5a;
  display: grid;
  gap: 0.8rem;
  padding: 0.15rem;
  color: var(--color-text);

  &__head {
    h2 {
      margin: 0.2rem 0 0.35rem;
      color: var(--color-heading);
      font-size: 1.05rem;
    }

    p {
      margin: 0;
      color: var(--da-muted);
      font-size: 0.7rem;
      line-height: 1.6;
    }
  }

  &__eyebrow {
    color: var(--da-accent) !important;
    font-size: 0.6rem !important;
    font-weight: 800;
    letter-spacing: 0.16em;
    text-transform: uppercase;
  }

  &__toolbar {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  &__section {
    padding-top: 0.65rem;
    border-top: 1px solid var(--da-line);

    h3 {
      margin: 0 0 0.45rem;
      color: var(--color-heading);
      font-size: 0.72rem;
      font-weight: 800;
    }

    h4 {
      margin: 0.5rem 0 0.3rem;
      color: var(--da-muted);
      font-size: 0.66rem;
    }
  }

  &__detail-block {
    display: grid;
    gap: 0.35rem;
    min-width: 0;
  }

  &__list {
    display: grid;
    gap: 0.45rem;
    margin: 0;
    padding: 0;
    list-style: none;

    li {
      display: flex;
      align-items: flex-start;
      gap: 0.4rem;
      color: var(--da-muted);
      font-size: 0.68rem;
      line-height: 1.55;
    }

    i {
      margin-top: 0.15rem;
      color: var(--da-accent);
      font-size: 0.65rem;
    }
  }

  &__line,
  &__muted,
  &__code {
    margin: 0.3rem 0 0;
    font-size: 0.68rem;
    line-height: 1.55;
    color: var(--da-muted);
    overflow-wrap: anywhere;
  }

  &__code {
    font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
    font-size: 0.62rem;
  }

  &__line strong {
    color: var(--color-heading);
  }
}

.da-button {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.4rem 0.65rem;
  border: 1px solid var(--da-line);
  border-radius: 0.55rem;
  background: var(--color-surface, #fff);
  color: var(--color-text);
  font-size: 0.7rem;
  font-weight: 700;
  cursor: pointer;
}

.da-spinner {
  width: 0.85rem;
  height: 0.85rem;
  border: 2px solid var(--da-line);
  border-top-color: var(--da-accent);
  border-radius: 50%;
  animation: da-spin 0.8s linear infinite;
}

@keyframes da-spin {
  to { transform: rotate(360deg); }
}

.da-detail-meta {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr));
  gap: 0.45rem;

  div {
    display: grid;
    gap: 0.15rem;
    padding: 0.45rem;
    border: 1px solid var(--da-line);
    border-radius: 0.55rem;
    min-width: 0;
  }

  span {
    color: var(--da-muted);
    font-size: 0.6rem;
    font-weight: 700;
  }

  strong {
    font-size: 0.68rem;
    overflow-wrap: anywhere;
  }

  small {
    color: var(--da-muted);
    font-size: 0.6rem;
  }
}

.da-detail-grid {
  display: grid;
  gap: 0.6rem;
  min-width: 0;
}

.da-table-wrap {
  overflow-x: auto;
}

.da-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.62rem;

  th,
  td {
    padding: 0.3rem 0.35rem;
    border-bottom: 1px solid var(--da-line);
    text-align: left;
    vertical-align: top;
  }

  th {
    color: var(--da-muted);
    font-size: 0.58rem;
    font-weight: 800;
    white-space: nowrap;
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
    font-size: 0.64rem;
  }

  dd {
    margin: 0;
    font-size: 0.66rem;
    text-align: right;
    overflow-wrap: anywhere;
  }
}

.da-json,
.da-text {
  margin: 0;
  padding: 0.5rem;
  max-height: 20rem;
  overflow: auto;
  border: 1px solid var(--da-line);
  border-radius: 0.5rem;
  background: color-mix(in srgb, var(--color-bg, #f7f7fa) 88%, #000 2%);
  color: var(--color-text);
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.6rem;
  line-height: 1.5;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.da-text {
  max-height: 16rem;
}

.da-status {
  display: inline-block;
  padding: 0.12rem 0.4rem;
  border-radius: 999px;
  background: var(--da-accent-soft);
  color: var(--da-accent);
  font-size: 0.58rem;
  font-weight: 700;
  white-space: nowrap;

  &.is-completed { color: var(--da-ok); background: color-mix(in srgb, var(--da-ok) 12%, transparent); }
  &.is-failed { color: var(--da-error); background: color-mix(in srgb, var(--da-error) 12%, transparent); }
  &.is-interrupted { color: #9a6718; background: color-mix(in srgb, #9a6718 12%, transparent); }
}

.da-error-text {
  color: var(--da-error);
  font-size: 0.68rem;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.da-step {
  display: grid;
  gap: 0.4rem;
  padding: 0.5rem;
  border: 1px solid var(--da-line);
  border-radius: 0.6rem;
  margin-top: 0.4rem;

  &__head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.64rem;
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
  margin-top: 0.3rem;

  summary {
    cursor: pointer;
    font-size: 0.64rem;
    color: var(--da-muted);
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    align-items: center;
  }

  pre {
    margin-top: 0.3rem;
  }
}

.da-trace-seq,
.da-trace-type,
.da-trace-phase,
.da-trace-tool,
.da-trace-time {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.58rem;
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
  font-size: 0.6rem;
}
</style>
