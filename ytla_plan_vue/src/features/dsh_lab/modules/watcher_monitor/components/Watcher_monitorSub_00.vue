<template>
  <div class="wm-side">
    <header class="wm-side__head">
      <p class="wm-side__eyebrow">{{ $t('dsh_lab.modules.watcher_monitor.side.eyebrow') }}</p>
      <h2>{{ $t('dsh_lab.modules.watcher_monitor.side.title') }}</h2>
      <p>{{ $t('dsh_lab.modules.watcher_monitor.side.subtitle') }}</p>
    </header>

    <section class="wm-side__section">
      <h3>{{ $t('dsh_lab.modules.watcher_monitor.side.boundaries_title') }}</h3>
      <ul class="wm-side__list">
        <li>
          <i class="fa-solid fa-ban" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.watcher_monitor.side.boundary_board') }}
        </li>
        <li>
          <i class="fa-solid fa-file-shield" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.watcher_monitor.side.boundary_files') }}
        </li>
        <li>
          <i class="fa-solid fa-power-off" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.watcher_monitor.side.boundary_process') }}
        </li>
        <li>
          <i class="fa-solid fa-gauge-high" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.watcher_monitor.side.boundary_quota') }}
        </li>
      </ul>
    </section>

    <section class="wm-side__section">
      <h3>{{ $t('dsh_lab.modules.watcher_monitor.side.sources_title') }}</h3>
      <p class="wm-side__code">{{ $t('dsh_lab.modules.watcher_monitor.side.source_state') }}</p>
      <p class="wm-side__muted">{{ $t('dsh_lab.modules.watcher_monitor.side.source_log') }}</p>
    </section>

    <section class="wm-side__section">
      <h3>{{ $t('dsh_lab.modules.watcher_monitor.side.snapshot_title') }}</h3>
      <p class="wm-side__line">
        {{ $t('dsh_lab.modules.watcher_monitor.side.snapshot_state', { state: stateLabel }) }}
      </p>
      <p class="wm-side__line">
        {{ $t('dsh_lab.modules.watcher_monitor.side.snapshot_cursor', { event: eventLabel }) }}
      </p>
      <p class="wm-side__line">
        {{ $t('dsh_lab.modules.watcher_monitor.side.snapshot_quota', {
          remaining: quotaLabel,
          max: store.status?.daily_idea.max_daily_quota ?? 3,
        }) }}
      </p>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useWatcherMonitorStore } from '@/features/dsh_lab/modules/watcher_monitor/stores/watcherMonitorStore.ts'

const store = useWatcherMonitorStore()
const { t } = useI18n()

const stateLabel = computed(() => {
  if (!store.status) return '—'
  return store.status.exists
    ? t('dsh_lab.modules.watcher_monitor.main.state.exists')
    : t('dsh_lab.modules.watcher_monitor.main.state.missing')
})

const eventLabel = computed(() => {
  const value = store.status?.last_event_id
  return value === null || value === undefined ? '—' : String(value)
})

const quotaLabel = computed(() => {
  const value = store.status?.daily_idea.remaining_quota
  return value === null || value === undefined ? '—' : String(value)
})
</script>

<style scoped lang="scss">
.wm-side {
  --wm-accent: #1f6f78;
  --wm-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --wm-muted: #66707d;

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
      color: var(--wm-muted);
      font-size: 0.7rem;
      line-height: 1.6;
    }
  }

  &__eyebrow {
    color: var(--wm-accent) !important;
    font-size: 0.6rem !important;
    font-weight: 800;
    letter-spacing: 0.16em;
    text-transform: uppercase;
  }

  &__section {
    padding-top: 0.65rem;
    border-top: 1px solid var(--wm-line);

    h3 {
      margin: 0 0 0.45rem;
      color: var(--color-heading);
      font-size: 0.72rem;
      font-weight: 800;
    }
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
      color: var(--wm-muted);
      font-size: 0.68rem;
      line-height: 1.55;

      i {
        margin-top: 0.15rem;
        color: var(--wm-accent);
      }
    }
  }

  &__code,
  &__muted,
  &__line {
    margin: 0 0 0.35rem;
    font-size: 0.66rem;
    line-height: 1.55;
  }

  &__code {
    padding: 0.4rem 0.5rem;
    border: 1px solid var(--wm-line);
    border-radius: 0.45rem;
    background: color-mix(in srgb, #e8f7f8 40%, var(--color-background));
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    word-break: break-all;
  }

  &__muted {
    color: var(--wm-muted);
  }

  &__line {
    color: var(--color-text);
  }
}
</style>
