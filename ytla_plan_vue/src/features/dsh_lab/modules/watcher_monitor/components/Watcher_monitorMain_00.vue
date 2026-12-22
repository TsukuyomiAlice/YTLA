<template>
  <div class="wm-main">
    <ReturnToPlanDashboardButton />
    <header class="wm-hero">
      <div class="wm-hero__copy">
        <p class="wm-hero__eyebrow">{{ $t('dsh_lab.modules.watcher_monitor.main.eyebrow') }}</p>
        <h1>{{ $t('dsh_lab.modules.watcher_monitor.main.title') }}</h1>
        <p class="wm-hero__subtitle">{{ $t('dsh_lab.modules.watcher_monitor.main.subtitle') }}</p>
      </div>
      <button
        type="button"
        class="wm-button wm-button--primary"
        :disabled="store.loading"
        @click="store.refresh()"
      >
        <i class="fa-solid fa-rotate" :class="{ 'fa-spin': store.loading }" aria-hidden="true"></i>
        {{ $t('dsh_lab.modules.watcher_monitor.main.refresh') }}
      </button>
    </header>

    <p class="wm-readonly">
      <i class="fa-solid fa-shield-halved" aria-hidden="true"></i>
      {{ $t('dsh_lab.modules.watcher_monitor.main.readonly_note') }}
    </p>

    <section v-if="store.loading && !store.status" class="wm-state">
      <span class="wm-spinner" aria-hidden="true"></span>
      {{ $t('dsh_lab.modules.watcher_monitor.main.loading') }}
    </section>

    <section v-else-if="store.error && !store.status" class="wm-state wm-state--error">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <p>{{ store.error }}</p>
      <button type="button" class="wm-button" @click="store.refresh()">
        {{ $t('dsh_lab.modules.watcher_monitor.common.retry') }}
      </button>
    </section>

    <template v-else-if="store.status">
      <section v-if="!store.status.exists" class="wm-notice wm-notice--warning" role="status">
        <i class="fa-solid fa-circle-info" aria-hidden="true"></i>
        <span>{{ $t('dsh_lab.modules.watcher_monitor.main.banners.missing_state') }}</span>
      </section>
      <section v-else-if="store.status.parse_error" class="wm-notice wm-notice--error" role="alert">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <span>{{ $t('dsh_lab.modules.watcher_monitor.main.banners.parse_error', { message: store.status.parse_error }) }}</span>
      </section>
      <section v-if="store.error" class="wm-notice wm-notice--error" role="alert">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <span>{{ store.error }}</span>
      </section>

      <div class="wm-grid">
        <article class="wm-card">
          <header class="wm-card__head">
            <h2>
              <i class="fa-solid fa-file-code" aria-hidden="true"></i>
              {{ $t('dsh_lab.modules.watcher_monitor.main.state.title') }}
            </h2>
            <span class="wm-pill" :class="store.status.exists ? 'is-done' : 'is-failed'">
              {{ store.status.exists
                ? $t('dsh_lab.modules.watcher_monitor.main.state.exists')
                : $t('dsh_lab.modules.watcher_monitor.main.state.missing') }}
            </span>
          </header>
          <dl class="wm-kv">
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.state.updated_at') }}</dt>
              <dd>{{ formatMonitorTime(store.status.updated_at) }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.state.last_poll_at') }}</dt>
              <dd>{{ formatMonitorTime(store.status.last_poll_at) }}</dd>
            </div>
          </dl>
        </article>

        <article class="wm-card">
          <header class="wm-card__head">
            <h2>
              <i class="fa-solid fa-arrow-right-to-bracket" aria-hidden="true"></i>
              {{ $t('dsh_lab.modules.watcher_monitor.main.cursor.title') }}
            </h2>
          </header>
          <div class="wm-big">{{ store.status.last_event_id ?? '—' }}</div>
          <p class="wm-card__note">{{ $t('dsh_lab.modules.watcher_monitor.main.cursor.last_event_id') }}</p>
        </article>

        <article class="wm-card wm-card--daily">
          <header class="wm-card__head">
            <h2>
              <i class="fa-solid fa-lightbulb" aria-hidden="true"></i>
              {{ $t('dsh_lab.modules.watcher_monitor.main.daily.title') }}
            </h2>
            <span class="wm-pill" :class="`is-${store.status.daily_idea.today_status}`">
              {{ dailyStatusLabel(store.status.daily_idea.today_status) }}
            </span>
          </header>
          <div class="wm-quota">
            <div class="wm-quota__value">
              {{ store.status.daily_idea.remaining_quota }}
              <small>/ {{ store.status.daily_idea.max_daily_quota }}</small>
            </div>
            <div class="wm-quota__label">{{ $t('dsh_lab.modules.watcher_monitor.main.daily.remaining') }}</div>
          </div>
          <dl class="wm-kv">
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.daily.today') }}</dt>
              <dd>{{ store.status.daily_idea.today }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.daily.status') }}</dt>
              <dd>{{ dailyStatusLabel(store.status.daily_idea.today_status) }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.daily.count') }}</dt>
              <dd>{{ store.status.daily_idea.today_count }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.daily.last_record') }}</dt>
              <dd>{{ store.status.last_idea_date ?? '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.daily.attempt_at') }}</dt>
              <dd>{{ formatMonitorTime(store.status.idea_attempt_at) }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.daily.item_ids') }}</dt>
              <dd>
                {{ store.status.idea_item_ids.length
                  ? store.status.idea_item_ids.join(', ')
                  : $t('dsh_lab.modules.watcher_monitor.main.daily.none') }}
              </dd>
            </div>
          </dl>
          <p class="wm-card__note">{{ $t('dsh_lab.modules.watcher_monitor.main.daily.quota_note') }}</p>
        </article>

        <article class="wm-card">
          <header class="wm-card__head">
            <h2>
              <i class="fa-solid fa-list-check" aria-hidden="true"></i>
              {{ $t('dsh_lab.modules.watcher_monitor.main.processed.title') }}
            </h2>
          </header>
          <div class="wm-big">{{ store.status.processed_events.count }}</div>
          <dl class="wm-kv">
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.processed.last_processed_at') }}</dt>
              <dd>{{ formatMonitorTime(store.status.processed_events.last_processed_at) }}</dd>
            </div>
          </dl>
        </article>
      </div>

      <section class="wm-panel" :class="{ 'wm-panel--alert': !!store.status.inflight_event }">
        <header class="wm-panel__head">
          <h2>
            <i class="fa-solid fa-satellite-dish" aria-hidden="true"></i>
            {{ $t('dsh_lab.modules.watcher_monitor.main.inflight.title') }}
          </h2>
        </header>
        <template v-if="store.status.inflight_event">
          <p class="wm-alert-title">
            <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
            {{ $t('dsh_lab.modules.watcher_monitor.main.inflight.present_title') }}
          </p>
          <p class="wm-alert-hint">
            {{ $t('dsh_lab.modules.watcher_monitor.main.inflight.present_hint') }}
          </p>
          <dl class="wm-kv wm-kv--wide">
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.inflight.action') }}</dt>
              <dd>{{ actionLabel(store.status.inflight_event.action) }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.inflight.item') }}</dt>
              <dd>#{{ store.status.inflight_event.item_id ?? '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.inflight.events') }}</dt>
              <dd>
                {{ store.status.inflight_event.event_ids.length
                  ? store.status.inflight_event.event_ids.join(', ')
                  : '—' }}
              </dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.inflight.started_at') }}</dt>
              <dd>{{ formatMonitorTime(store.status.inflight_event.started_at) }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.inflight.age') }}</dt>
              <dd>{{ formatMonitorAge(store.status.inflight_event.age_seconds) }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.inflight.run_id') }}</dt>
              <dd class="wm-mono">{{ store.status.inflight_event.run_id || '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.inflight.pid') }}</dt>
              <dd>{{ store.status.inflight_event.pid ?? '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('dsh_lab.modules.watcher_monitor.main.inflight.fingerprint') }}</dt>
              <dd class="wm-mono">{{ store.status.inflight_event.fingerprint || '—' }}</dd>
            </div>
          </dl>
        </template>
        <p v-else class="wm-ok">
          <i class="fa-solid fa-circle-check" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.watcher_monitor.main.inflight.none') }}
        </p>
      </section>

      <section class="wm-panel">
        <header class="wm-panel__head wm-panel__head--split">
          <h2>
            <i class="fa-solid fa-terminal" aria-hidden="true"></i>
            {{ $t('dsh_lab.modules.watcher_monitor.main.log.title') }}
          </h2>
          <label class="wm-lines">
            <span>{{ $t('dsh_lab.modules.watcher_monitor.main.log.lines_label') }}</span>
            <select
              :value="store.logLines"
              :disabled="store.loading"
              @change="onLogLinesChange"
            >
              <option v-for="value in logLineOptions" :key="value" :value="value">
                {{ value }}
              </option>
            </select>
          </label>
        </header>
        <p class="wm-card__note">
          {{ $t('dsh_lab.modules.watcher_monitor.main.log.readonly_note', {
            max_lines: store.status.log_tail.max_lines,
            max_line_chars: store.status.log_tail.max_line_chars,
          }) }}
        </p>
        <details class="wm-log">
          <summary>
            <span>{{ $t('dsh_lab.modules.watcher_monitor.main.log.title') }}</span>
            <small>
              {{ $t('dsh_lab.modules.watcher_monitor.main.log.summary', {
                returned: store.status.log_tail.returned_lines,
                requested: store.status.log_tail.requested_lines,
              }) }}
            </small>
          </summary>
          <div v-if="store.status.log_tail.shortened_lines" class="wm-log__meta">
            {{ $t('dsh_lab.modules.watcher_monitor.main.log.shortened', {
              count: store.status.log_tail.shortened_lines,
              chars: store.status.log_tail.max_line_chars,
            }) }}
          </div>
          <p v-if="!store.status.log_tail.exists" class="wm-log__empty">
            {{ $t('dsh_lab.modules.watcher_monitor.main.log.missing') }}
          </p>
          <p v-else-if="!store.status.log_tail.lines.length" class="wm-log__empty">
            {{ $t('dsh_lab.modules.watcher_monitor.main.log.empty') }}
          </p>
          <pre v-else class="wm-log__pre">{{ store.status.log_tail.lines.join('\n') }}</pre>
        </details>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import ReturnToPlanDashboardButton from '@/features/planManage/modules/_type/ui/ReturnToPlanDashboardButton.vue'
import { useWatcherMonitorStore } from '@/features/dsh_lab/modules/watcher_monitor/stores/watcherMonitorStore.ts'
import {
  formatMonitorAge,
  formatMonitorTime,
} from '@/features/dsh_lab/modules/watcher_monitor/utils/watcherMonitorFormat.ts'

const store = useWatcherMonitorStore()
const { t } = useI18n()
const logLineOptions = [50, 100, 200]

function dailyStatusLabel(value: string) {
  return t(`dsh_lab.modules.watcher_monitor.statuses.${value}`)
}

function actionLabel(value: string | null) {
  if (!value) return '—'
  if (value === 'execute' || value === 'reply') {
    return t(`dsh_lab.modules.watcher_monitor.actions.${value}`)
  }
  return value
}

function onLogLinesChange(event: Event) {
  const value = Number((event.target as HTMLSelectElement).value)
  if (Number.isFinite(value)) {
    void store.setLogLines(value)
  }
}

onMounted(() => {
  void store.initialize()
})
</script>

<style scoped lang="scss">
.wm-main {
  --wm-accent: #1f6f78;
  --wm-accent-soft: #e8f7f8;
  --wm-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --wm-muted: #66707d;

  width: min(100%, 1180px);
  margin: 0 auto;
  color: var(--color-text);
}

.wm-hero {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 0.75rem;

  &__eyebrow {
    margin: 0 0 0.25rem;
    color: var(--wm-accent);
    font-size: 0.64rem;
    font-weight: 800;
    letter-spacing: 0.16em;
    text-transform: uppercase;
  }

  h1 {
    margin: 0;
    color: var(--color-heading);
    font-size: clamp(1.55rem, 2.8vw, 2.25rem);
    line-height: 1.1;
    letter-spacing: -0.045em;
  }

  &__subtitle {
    max-width: 44rem;
    margin: 0.45rem 0 0;
    color: var(--color-text);
    opacity: 0.68;
    font-size: 0.78rem;
    line-height: 1.65;
  }
}

.wm-button {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.48rem 0.8rem;
  border: 1px solid var(--wm-line);
  border-radius: 0.55rem;
  background: var(--color-background);
  color: var(--color-text);
  font-size: 0.75rem;
  font-weight: 700;
  cursor: pointer;

  &:disabled {
    opacity: 0.55;
    cursor: default;
  }

  &--primary {
    border-color: color-mix(in srgb, var(--wm-accent) 55%, transparent);
    background: var(--wm-accent);
    color: #fff;
  }
}

.wm-readonly {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  margin: 0 0 0.85rem;
  padding: 0.5rem 0.65rem;
  border: 1px dashed color-mix(in srgb, var(--wm-accent) 38%, var(--wm-line));
  border-radius: 0.55rem;
  background: color-mix(in srgb, var(--wm-accent-soft) 45%, var(--color-background));
  color: var(--wm-muted);
  font-size: 0.7rem;
  line-height: 1.55;
}

.wm-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 2.4rem 1rem;
  color: var(--wm-muted);
  font-size: 0.78rem;

  &--error {
    flex-direction: column;
    color: #a33d3d;
  }
}

.wm-spinner {
  width: 1rem;
  height: 1rem;
  border: 2px solid color-mix(in srgb, var(--wm-accent) 25%, transparent);
  border-top-color: var(--wm-accent);
  border-radius: 50%;
  animation: wm-spin 0.8s linear infinite;
}

@keyframes wm-spin {
  to {
    transform: rotate(360deg);
  }
}

.wm-notice {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  margin-bottom: 0.7rem;
  padding: 0.55rem 0.7rem;
  border-radius: 0.55rem;
  font-size: 0.72rem;
  line-height: 1.55;

  &--warning {
    border: 1px solid #e5c07b;
    background: #fff8e8;
    color: #7a5512;
  }

  &--error {
    border: 1px solid #e3a5a5;
    background: #fff1f1;
    color: #8f2f2f;
  }
}

.wm-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 0.65rem;
  margin-bottom: 0.7rem;
}

.wm-card {
  padding: 0.7rem 0.75rem;
  border: 1px solid var(--wm-line);
  border-radius: 0.65rem;
  background: var(--color-background);

  &--daily {
    grid-column: span 2;

    @media (max-width: 760px) {
      grid-column: span 1;
    }
  }

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin-bottom: 0.5rem;

    h2 {
      display: flex;
      align-items: center;
      gap: 0.35rem;
      margin: 0;
      color: var(--color-heading);
      font-size: 0.78rem;
      font-weight: 800;
    }
  }

  &__note {
    margin: 0.45rem 0 0;
    color: var(--wm-muted);
    font-size: 0.62rem;
    line-height: 1.5;
  }
}

.wm-pill {
  display: inline-flex;
  align-items: center;
  padding: 0.16rem 0.45rem;
  border-radius: 999px;
  background: #eef1f5;
  color: #4d5866;
  font-size: 0.6rem;
  font-weight: 800;
  white-space: nowrap;

  &.is-done {
    background: #e6f5ec;
    color: #1f7a56;
  }

  &.is-running {
    background: #e7f3fb;
    color: #1f6391;
  }

  &.is-failed {
    background: #fde9e9;
    color: #a33d3d;
  }

  &.is-not_started {
    background: #f3f0e3;
    color: #7a6a2f;
  }
}

.wm-big {
  color: var(--color-heading);
  font-size: 1.75rem;
  font-weight: 800;
  line-height: 1.1;
}

.wm-kv {
  display: grid;
  gap: 0.3rem;
  margin: 0;

  div {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.75rem;
  }

  dt {
    color: var(--wm-muted);
    font-size: 0.64rem;
  }

  dd {
    margin: 0;
    color: var(--color-text);
    font-size: 0.7rem;
    font-weight: 600;
    text-align: right;
    overflow-wrap: anywhere;
  }

  &--wide {
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    column-gap: 1.2rem;
  }
}

.wm-quota {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  margin-bottom: 0.45rem;

  &__value {
    color: var(--wm-accent);
    font-size: 1.9rem;
    font-weight: 800;
    line-height: 1;

    small {
      color: var(--wm-muted);
      font-size: 0.8rem;
      font-weight: 700;
    }
  }

  &__label {
    color: var(--wm-muted);
    font-size: 0.66rem;
    font-weight: 700;
  }
}

.wm-mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.62rem;
  font-weight: 500;
}

.wm-panel {
  margin-bottom: 0.7rem;
  padding: 0.7rem 0.75rem;
  border: 1px solid var(--wm-line);
  border-radius: 0.65rem;
  background: var(--color-background);

  &--alert {
    border-color: #e3b06b;
    background: color-mix(in srgb, #fff8e8 55%, var(--color-background));
  }

  &__head {
    margin-bottom: 0.45rem;

    h2 {
      display: flex;
      align-items: center;
      gap: 0.35rem;
      margin: 0;
      color: var(--color-heading);
      font-size: 0.82rem;
      font-weight: 800;
    }

    &--split {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.6rem;
      flex-wrap: wrap;
    }
  }
}

.wm-alert-title {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  margin: 0 0 0.25rem;
  color: #8a5510;
  font-size: 0.76rem;
  font-weight: 800;
}

.wm-alert-hint,
.wm-ok {
  margin: 0 0 0.55rem;
  font-size: 0.68rem;
  line-height: 1.6;
}

.wm-alert-hint {
  color: #7a5512;
}

.wm-ok {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  margin: 0;
  color: #1f7a56;
  font-weight: 700;
}

.wm-lines {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  color: var(--wm-muted);
  font-size: 0.64rem;
  font-weight: 700;

  select {
    padding: 0.2rem 0.35rem;
    border: 1px solid var(--wm-line);
    border-radius: 0.4rem;
    background: var(--color-background);
    color: var(--color-text);
    font-size: 0.68rem;
  }
}

.wm-log {
  margin-top: 0.5rem;
  border: 1px solid var(--wm-line);
  border-radius: 0.5rem;
  background: color-mix(in srgb, var(--wm-accent-soft) 24%, var(--color-background));

  summary {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    padding: 0.45rem 0.55rem;
    cursor: pointer;
    font-size: 0.7rem;
    font-weight: 700;

    small {
      color: var(--wm-muted);
      font-size: 0.62rem;
      font-weight: 600;
    }
  }

  &__meta {
    padding: 0.3rem 0.55rem 0;
    color: #8a5510;
    font-size: 0.62rem;
  }

  &__empty {
    margin: 0;
    padding: 0.55rem;
    color: var(--wm-muted);
    font-size: 0.68rem;
  }

  &__pre {
    max-height: 22rem;
    margin: 0.35rem 0 0;
    padding: 0.55rem;
    overflow: auto;
    border-top: 1px solid var(--wm-line);
    border-radius: 0 0 0.5rem 0.5rem;
    background: #111821;
    color: #d7e6ee;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.64rem;
    line-height: 1.55;
    white-space: pre-wrap;
    word-break: break-word;
  }
}
</style>
