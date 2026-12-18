<template>
  <div class="memory-side">
    <header class="side-head">
      <p class="side-head__eyebrow">{{ $t('deepseek_harness.modules.harness_memory.side.eyebrow') }}</p>
      <h2>{{ $t('deepseek_harness.modules.harness_memory.side.title') }}</h2>
      <p>{{ $t('deepseek_harness.modules.harness_memory.side.subtitle') }}</p>
    </header>

    <div class="side-tabs" role="tablist">
      <button
        type="button"
        role="tab"
        :aria-selected="activeTab === 'edit'"
        :class="{ 'is-active': activeTab === 'edit' }"
        @click="activeTab = 'edit'"
      >
        <i class="fa-solid fa-pen" aria-hidden="true"></i>
        {{ $t('deepseek_harness.modules.harness_memory.side.tabs.edit') }}
      </button>
      <button
        type="button"
        role="tab"
        :aria-selected="activeTab === 'protocol'"
        :class="{ 'is-active': activeTab === 'protocol' }"
        @click="openProtocol"
      >
        <i class="fa-solid fa-scroll" aria-hidden="true"></i>
        {{ $t('deepseek_harness.modules.harness_memory.side.tabs.protocol') }}
      </button>
    </div>

    <template v-if="activeTab === 'edit'">
      <div v-if="store.loading && !store.handoff" class="side-state">
        <span class="side-spinner" aria-hidden="true"></span>
        {{ $t('deepseek_harness.modules.harness_memory.side.loading') }}
      </div>

      <div v-else-if="store.error && !store.handoff" class="side-state side-state--error">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <p>{{ store.error }}</p>
        <button type="button" class="side-button" @click="store.refresh()">
          {{ $t('deepseek_harness.modules.harness_memory.common.retry') }}
        </button>
      </div>

      <form v-else class="editor" @submit.prevent="save">
        <label class="editor__field">
          <span>{{ $t('deepseek_harness.modules.harness_memory.side.editor.label') }}</span>
          <textarea
            v-model="store.editContent"
            maxlength="200000"
            spellcheck="false"
            :placeholder="$t('deepseek_harness.modules.harness_memory.side.editor.placeholder')"
            @keydown.ctrl.s.prevent="save"
          ></textarea>
        </label>

        <div class="editor__status">
          <span v-if="store.saveError" class="status status--error">
            <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
            {{ store.saveError }}
          </span>
          <span v-else-if="store.saving" class="status">
            <i class="fa-solid fa-spinner fa-spin" aria-hidden="true"></i>
            {{ $t('deepseek_harness.modules.harness_memory.side.editor.saving') }}
          </span>
          <span v-else-if="store.isDirty" class="status status--dirty">
            <i class="fa-solid fa-circle" aria-hidden="true"></i>
            {{ $t('deepseek_harness.modules.harness_memory.side.editor.unsaved') }}
          </span>
          <span v-else-if="store.handoff" class="status status--saved">
            <i class="fa-solid fa-check" aria-hidden="true"></i>
            {{ $t('deepseek_harness.modules.harness_memory.side.editor.saved') }}
          </span>
        </div>

        <div class="editor__actions">
          <button type="submit" class="side-button side-button--primary" :disabled="!store.canSave">
            <i class="fa-solid" :class="store.saving ? 'fa-spinner fa-spin' : 'fa-floppy-disk'" aria-hidden="true"></i>
            {{ store.saving
              ? $t('deepseek_harness.modules.harness_memory.side.editor.saving')
              : $t('deepseek_harness.modules.harness_memory.side.editor.save') }}
          </button>
          <button type="button" class="side-button" :disabled="!store.isDirty" @click="handleReset">
            {{ $t('deepseek_harness.modules.harness_memory.side.editor.reset') }}
          </button>
        </div>

        <p class="editor__hint">{{ $t('deepseek_harness.modules.harness_memory.side.editor.save_hint') }}</p>

        <details class="history">
          <summary>
            <span>
              <i class="fa-solid fa-clock-rotate-left" aria-hidden="true"></i>
              {{ $t('deepseek_harness.modules.harness_memory.side.history.title') }}
            </span>
            <strong>{{ store.history.length }}</strong>
          </summary>
          <p class="history__hint">{{ $t('deepseek_harness.modules.harness_memory.side.history.hint') }}</p>
          <div v-if="store.history.length" class="history__list">
            <div v-for="item in store.history" :key="item.name" class="history__item" :title="item.name">
              <span>{{ formatMemoryTime(item.updated_at) }}</span>
              <small>{{ item.name }}</small>
            </div>
          </div>
          <p v-else class="history__empty">{{ $t('deepseek_harness.modules.harness_memory.side.history.empty') }}</p>
        </details>
      </form>
    </template>

    <template v-else>
      <div v-if="store.protocolLoading" class="side-state">
        <span class="side-spinner" aria-hidden="true"></span>
        {{ $t('deepseek_harness.modules.harness_memory.side.protocol.loading') }}
      </div>
      <div v-else-if="store.protocolError" class="side-state side-state--error">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <p>{{ store.protocolError }}</p>
        <button type="button" class="side-button" @click="store.loadProtocol()">
          {{ $t('deepseek_harness.modules.harness_memory.common.retry') }}
        </button>
      </div>
      <div v-else-if="store.protocol" class="protocol-body">
        <MarkdownView :markdown="store.protocol.content" />
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useHarnessMemoryStore } from '@/features/deepseek_harness/modules/harness_memory/stores/harnessMemoryStore.ts'
import { formatMemoryTime } from '@/features/deepseek_harness/modules/harness_memory/utils/memoryFormat.ts'
import MarkdownView from '@/features/deepseek_harness/modules/harness_guide/components/MarkdownView.vue'

const store = useHarnessMemoryStore()
const { t } = useI18n()

const activeTab = ref<'edit' | 'protocol'>('edit')

async function save() {
  await store.save()
}

function handleReset() {
  if (!store.isDirty) return
  if (!window.confirm(t('deepseek_harness.modules.harness_memory.side.editor.reset_confirm'))) return
  store.resetEdit()
}

function openProtocol() {
  activeTab.value = 'protocol'
  void store.loadProtocol()
}

onMounted(() => {
  void store.initialize()
})
</script>

<style scoped lang="scss">
.memory-side {
  --side-accent: #6657c7;
  --side-muted: #6d7d90;
  --side-line: color-mix(in srgb, var(--color-border) 82%, transparent);

  min-width: 0;
  color: var(--color-text);

  :deep(.markdown-body) {
    font-size: 0.78rem;
    line-height: 1.7;
  }
}

.side-head {
  margin-bottom: 0.7rem;

  &__eyebrow {
    margin: 0 0 0.3rem;
    color: var(--side-accent);
    font-size: 0.62rem;
    font-weight: 800;
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }

  h2 {
    margin: 0;
    color: var(--color-heading);
    font-size: 1.1rem;
    line-height: 1.35;
    letter-spacing: -0.02em;
  }

  p:last-child {
    margin: 0.4rem 0 0;
    color: var(--color-text);
    opacity: 0.65;
    font-size: 0.7rem;
    line-height: 1.55;
  }
}

.side-tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.25rem;
  margin-bottom: 0.7rem;
  padding: 0.2rem;
  border: 1px solid var(--side-line);
  border-radius: 0.55rem;
  background: color-mix(in srgb, var(--color-background-soft) 75%, transparent);

  button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.3rem;
    padding: 0.42rem 0.4rem;
    border: 0;
    border-radius: 0.4rem;
    color: var(--side-muted);
    background: transparent;
    font: inherit;
    font-size: 0.65rem;
    font-weight: 700;
    cursor: pointer;

    i {
      font-size: 0.58rem;
    }

    &.is-active {
      color: #ffffff;
      background: linear-gradient(135deg, #5143aa 0%, #7764d8 100%);
      box-shadow: 0 0.15rem 0.45rem rgb(78 63 166 / 22%);
    }
  }
}

.editor {
  display: grid;
  gap: 0.5rem;

  &__field {
    display: grid;
    gap: 0.3rem;
    color: var(--color-heading);
    font-size: 0.67rem;
    font-weight: 700;

    textarea {
      width: 100%;
      min-height: 21rem;
      max-height: 46vh;
      resize: vertical;
      padding: 0.6rem;
      border: 1px solid var(--side-line);
      border-radius: 0.5rem;
      outline: none;
      color: var(--color-text);
      background: var(--color-background);
      font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
      font-size: 0.66rem;
      line-height: 1.6;
      tab-size: 2;

      &:focus {
        border-color: var(--side-accent);
        box-shadow: 0 0 0 3px rgb(102 87 199 / 12%);
      }
    }
  }

  &__status {
    min-height: 1.05rem;
  }

  &__actions {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
  }

  &__hint {
    margin: 0;
    color: var(--side-muted);
    font-size: 0.59rem;
    line-height: 1.5;
  }
}

.status {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  color: var(--side-muted);
  font-size: 0.61rem;
  line-height: 1.4;

  i {
    font-size: 0.5rem;
  }

  &--dirty {
    color: #a46a0a;
  }

  &--saved {
    color: #287f67;
  }

  &--error {
    color: #ad4848;
  }
}

.side-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.3rem;
  padding: 0.42rem 0.6rem;
  border: 1px solid var(--side-line);
  border-radius: 0.45rem;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.65rem;
  font-weight: 700;
  cursor: pointer;

  &:disabled {
    cursor: not-allowed;
    opacity: 0.5;
  }

  &--primary {
    color: #ffffff;
    border-color: #5143aa;
    background: linear-gradient(135deg, #5143aa 0%, #7764d8 100%);
  }
}

.history {
  margin-top: 0.25rem;
  padding: 0.55rem 0.6rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;
  background: color-mix(in srgb, var(--color-background-soft) 65%, transparent);

  summary {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    color: var(--color-heading);
    font-size: 0.64rem;
    font-weight: 700;
    cursor: pointer;

    span {
      display: inline-flex;
      align-items: center;
      gap: 0.3rem;
    }

    i {
      color: var(--side-accent);
    }

    strong {
      display: inline-grid;
      place-items: center;
      min-width: 1.1rem;
      height: 1.1rem;
      border-radius: 999px;
      color: #473c98;
      background: #e7e2ff;
      font-size: 0.56rem;
    }
  }

  &__hint {
    margin: 0.4rem 0;
    color: var(--side-muted);
    font-size: 0.57rem;
    line-height: 1.45;
  }

  &__list {
    display: grid;
    gap: 0.25rem;
    max-height: 10rem;
    overflow: auto;
  }

  &__item {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.5rem;
    padding: 0.3rem 0.35rem;
    border-radius: 0.3rem;
    background: color-mix(in srgb, var(--color-background) 65%, transparent);
    font-size: 0.59rem;

    span {
      color: var(--color-text);
    }

    small {
      min-width: 0;
      overflow: hidden;
      color: var(--side-muted);
      font-size: 0.5rem;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  &__empty {
    margin: 0.3rem 0 0;
    color: var(--side-muted);
    font-size: 0.6rem;
  }
}

.side-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  min-height: 12rem;
  color: var(--side-muted);
  font-size: 0.7rem;
  text-align: center;

  &--error {
    color: #b65b5b;
  }

  p {
    margin: 0;
  }

  i {
    font-size: 1.1rem;
  }
}

.side-spinner {
  width: 0.85rem;
  height: 0.85rem;
  border: 2px solid color-mix(in srgb, var(--side-accent) 25%, transparent);
  border-top-color: var(--side-accent);
  border-radius: 50%;
  animation: side-spin 0.8s linear infinite;
}

@keyframes side-spin {
  to {
    transform: rotate(360deg);
  }
}

.protocol-body {
  padding-top: 0.35rem;
  border-top: 1px solid var(--side-line);
}

@media (prefers-color-scheme: dark) {
  .memory-side {
    --side-muted: #a4afc2;
  }

  .side-tabs button.is-active {
    background: linear-gradient(135deg, #5547ba 0%, #7c6ce2 100%);
  }

  .history summary strong {
    color: #e6e1ff;
    background: #403873;
  }
}
</style>
