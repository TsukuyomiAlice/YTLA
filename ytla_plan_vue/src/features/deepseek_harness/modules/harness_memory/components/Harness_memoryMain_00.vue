<template>
  <div class="memory-main">
    <ReturnToPlanDashboardButton />
    <header class="memory-hero">
      <div class="memory-hero__copy">
        <p class="memory-hero__eyebrow">{{ $t('deepseek_harness.modules.harness_memory.main.eyebrow') }}</p>
        <h1>{{ $t('deepseek_harness.modules.harness_memory.main.title') }}</h1>
        <p class="memory-hero__subtitle">{{ $t('deepseek_harness.modules.harness_memory.main.subtitle') }}</p>
      </div>
      <button
        type="button"
        class="memory-button"
        :disabled="store.loading"
        @click="handleRefresh"
      >
        <i class="fa-solid fa-rotate" :class="{ 'fa-spin': store.loading }" aria-hidden="true"></i>
        {{ $t('deepseek_harness.modules.harness_memory.main.refresh') }}
      </button>
    </header>

    <aside class="read-order">
      <div class="read-order__label">
        <i class="fa-solid fa-list-ol" aria-hidden="true"></i>
        {{ $t('deepseek_harness.modules.harness_memory.main.read_order.title') }}
      </div>
      <ol>
        <li>{{ $t('deepseek_harness.modules.harness_memory.main.read_order.handoff') }}</li>
        <li>{{ $t('deepseek_harness.modules.harness_memory.main.read_order.protocol') }}</li>
        <li>{{ $t('deepseek_harness.modules.harness_memory.main.read_order.board') }}</li>
        <li>{{ $t('deepseek_harness.modules.harness_memory.main.read_order.git') }}</li>
      </ol>
    </aside>

    <section v-if="store.loading && !store.handoff" class="memory-state">
      <span class="memory-spinner" aria-hidden="true"></span>
      {{ $t('deepseek_harness.modules.harness_memory.main.loading') }}
    </section>

    <section v-else-if="store.error" class="memory-state memory-state--error">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <p>{{ store.error }}</p>
      <button type="button" class="memory-button" @click="handleRefresh">
        {{ $t('deepseek_harness.modules.harness_memory.common.retry') }}
      </button>
    </section>

    <section v-else-if="store.handoff" class="memory-document">
      <div class="memory-document__bar">
        <span class="memory-file">
          <i class="fa-solid fa-file-lines" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_memory.main.file_label') }}
        </span>
        <button
          type="button"
          class="memory-file-path"
          :title="store.handoff.path"
          @click="copyPath"
        >
          {{ store.handoff.path }}
          <i class="fa-solid fa-copy" aria-hidden="true"></i>
        </button>
      </div>

      <div class="memory-document__meta">
        <span>
          <i class="fa-regular fa-clock" aria-hidden="true"></i>
          {{ formatMemoryTime(store.handoff.updated_at) }}
        </span>
        <span>
          <i class="fa-solid fa-box-archive" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_memory.main.archive_count', { count: store.handoff.archive_count }) }}
        </span>
      </div>

      <div class="memory-document__body">
        <MarkdownView v-if="store.handoff.content.trim()" :markdown="store.handoff.content" />
        <p v-else class="memory-empty">{{ $t('deepseek_harness.modules.harness_memory.main.empty') }}</p>
      </div>
    </section>

    <section v-else class="memory-state">
      <i class="fa-solid fa-file-circle-question" aria-hidden="true"></i>
      <p>{{ $t('deepseek_harness.modules.harness_memory.main.empty') }}</p>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useHarnessMemoryStore } from '@/features/deepseek_harness/modules/harness_memory/stores/harnessMemoryStore.ts'
import { formatMemoryTime } from '@/features/deepseek_harness/modules/harness_memory/utils/memoryFormat.ts'
import MarkdownView from '@/features/deepseek_harness/modules/harness_guide/components/MarkdownView.vue'
import ReturnToPlanDashboardButton from '@/features/planManage/modules/_type/ui/ReturnToPlanDashboardButton.vue'

const store = useHarnessMemoryStore()
const { t } = useI18n()

async function handleRefresh() {
  if (store.isDirty) {
    const confirmed = window.confirm(t('deepseek_harness.modules.harness_memory.main.refresh_confirm'))
    if (!confirmed) return
  }
  await store.refresh()
}

async function copyPath() {
  if (!store.handoff?.path) return
  try {
    await navigator.clipboard.writeText(store.handoff.path)
  } catch {
    // Clipboard access is optional; the title still exposes the path.
  }
}

onMounted(() => {
  void store.initialize()
})
</script>

<style scoped lang="scss">
.memory-main {
  --memory-accent: #6657c7;
  --memory-accent-soft: #efecff;
  --memory-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --memory-muted: #718092;

  width: min(100%, 1180px);
  margin: 0 auto;
  color: var(--color-text);

  :deep(.markdown-body) {
    font-size: 0.84rem;
    line-height: 1.75;
  }
}

.memory-hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 0.85rem;

  &__eyebrow {
    margin: 0 0 0.25rem;
    color: var(--memory-accent);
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
    max-width: 42rem;
    margin: 0.45rem 0 0;
    color: var(--color-text);
    opacity: 0.68;
    font-size: 0.78rem;
    line-height: 1.65;
  }
}

.memory-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
  flex: 0 0 auto;
  padding: 0.45rem 0.65rem;
  border: 1px solid var(--memory-line);
  border-radius: 0.5rem;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.68rem;
  font-weight: 700;
  cursor: pointer;

  &:hover:not(:disabled) {
    border-color: color-mix(in srgb, var(--memory-accent) 35%, var(--memory-line));
  }

  &:disabled {
    cursor: wait;
    opacity: 0.55;
  }
}

.read-order {
  display: flex;
  align-items: flex-start;
  gap: 0.8rem;
  margin-bottom: 0.9rem;
  padding: 0.65rem 0.75rem;
  border: 1px solid color-mix(in srgb, var(--memory-accent) 16%, var(--memory-line));
  border-radius: 0.65rem;
  background: color-mix(in srgb, var(--memory-accent-soft) 45%, var(--color-background));

  &__label {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    flex: 0 0 auto;
    color: var(--memory-accent);
    font-size: 0.64rem;
    font-weight: 800;
    white-space: nowrap;
  }

  ol {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem 0.8rem;
    margin: 0;
    padding-left: 0;
    list-style: none;
    color: var(--memory-muted);
    font-size: 0.65rem;
    line-height: 1.5;
  }

  li {
    position: relative;
    padding-left: 0.75rem;

    &::before {
      content: '';
      position: absolute;
      top: 0.55em;
      left: 0.15rem;
      width: 0.3rem;
      height: 0.3rem;
      border-radius: 50%;
      background: var(--memory-accent);
    }
  }
}

.memory-document {
  overflow: hidden;
  border: 1px solid var(--memory-line);
  border-radius: 0.8rem;
  background: var(--color-background);

  &__bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.6rem;
    padding: 0.55rem 0.75rem;
    border-bottom: 1px solid var(--memory-line);
    background: color-mix(in srgb, var(--memory-accent-soft) 30%, var(--color-background));
  }

  &__meta {
    display: flex;
    flex-wrap: wrap;
    gap: 0.35rem 0.85rem;
    padding: 0.45rem 0.75rem;
    border-bottom: 1px solid var(--memory-line);
    color: var(--memory-muted);
    font-size: 0.62rem;

    span {
      display: inline-flex;
      align-items: center;
      gap: 0.28rem;
    }
  }

  &__body {
    padding: 1rem clamp(0.8rem, 2.4vw, 1.8rem) 1.4rem;
  }
}

.memory-file {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  color: var(--color-heading);
  font-size: 0.66rem;
  font-weight: 800;

  i {
    color: var(--memory-accent);
  }
}

.memory-file-path {
  min-width: 0;
  overflow: hidden;
  padding: 0;
  border: 0;
  color: var(--memory-muted);
  background: transparent;
  font: inherit;
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.58rem;
  text-overflow: ellipsis;
  white-space: nowrap;
  cursor: copy;

  i {
    margin-left: 0.25rem;
    color: var(--memory-accent);
  }
}

.memory-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 18rem;
  padding: 1rem;
  border: 1px dashed var(--memory-line);
  border-radius: 0.8rem;
  color: var(--memory-muted);
  font-size: 0.75rem;
  text-align: center;

  i {
    color: var(--memory-accent);
    font-size: 1.35rem;
  }

  p {
    margin: 0;
  }

  &--error {
    color: #b65b5b;
  }
}

.memory-spinner {
  width: 1rem;
  height: 1rem;
  border: 2px solid color-mix(in srgb, var(--memory-accent) 20%, transparent);
  border-top-color: var(--memory-accent);
  border-radius: 50%;
  animation: memory-spin 0.8s linear infinite;
}

@keyframes memory-spin {
  to {
    transform: rotate(360deg);
  }
}

.memory-empty {
  margin: 0;
  color: var(--memory-muted);
  font-size: 0.78rem;
}

@media (max-width: 700px) {
  .memory-hero {
    flex-direction: column;
  }

  .read-order {
    flex-direction: column;
    gap: 0.35rem;
  }
}

@media (prefers-color-scheme: dark) {
  .memory-main {
    --memory-accent-soft: #34305c;
    --memory-muted: #a4afc2;
  }

  .read-order {
    background: color-mix(in srgb, var(--memory-accent) 10%, var(--color-background));
  }
}
</style>
