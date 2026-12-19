<template>
  <div class="lab-side">
    <!-- Workbench home -->
    <template v-if="store.subMode === 'home'">
      <header class="side-head">
        <p class="side-head__eyebrow">{{ $t('dsh_lab.modules.lab_notes.side.eyebrow') }}</p>
        <h2>{{ $t('dsh_lab.modules.lab_notes.side.home.title') }}</h2>
        <p>{{ $t('dsh_lab.modules.lab_notes.side.home.subtitle') }}</p>
      </header>

      <div class="side-actions">
        <button type="button" class="side-button side-button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.lab_notes.side.home.new') }}
        </button>
      </div>

      <section class="recent">
        <h3>{{ $t('dsh_lab.modules.lab_notes.side.home.recent') }}</h3>
        <div v-if="store.loading && !store.items.length" class="side-state">
          <span class="side-spinner" aria-hidden="true"></span>
          {{ $t('dsh_lab.modules.lab_notes.side.home.loading') }}
        </div>
        <div v-else-if="recentNotes.length" class="recent__list">
          <button
            v-for="note in recentNotes"
            :key="note.note_id"
            type="button"
            class="recent__item"
            @click="store.selectNote(note.note_id)"
          >
            <span class="recent__title">{{ note.title }}</span>
            <small>{{ statusLabel(note.status) }} · {{ formatLabTime(note.updated_at) }}</small>
          </button>
        </div>
        <p v-else class="recent__empty">{{ $t('dsh_lab.modules.lab_notes.side.home.empty') }}</p>
      </section>
    </template>

    <!-- New / edit form -->
    <template v-else-if="store.subMode === 'new' || store.subMode === 'edit'">
      <header class="side-head">
        <p class="side-head__eyebrow">{{ $t('dsh_lab.modules.lab_notes.side.eyebrow') }}</p>
        <h2>
          {{ store.subMode === 'new'
            ? $t('dsh_lab.modules.lab_notes.side.form.new_title')
            : $t('dsh_lab.modules.lab_notes.side.form.edit_title') }}
        </h2>
        <p>
          {{ store.subMode === 'new'
            ? $t('dsh_lab.modules.lab_notes.side.form.new_subtitle')
            : $t('dsh_lab.modules.lab_notes.side.form.edit_subtitle') }}
        </p>
      </header>

      <form class="editor" @submit.prevent="save">
        <label class="editor__field">
          <span>{{ $t('dsh_lab.modules.lab_notes.side.form.title_label') }}</span>
          <input
            v-model="store.form.title"
            type="text"
            maxlength="120"
            :placeholder="$t('dsh_lab.modules.lab_notes.side.form.title_placeholder')"
          />
        </label>

        <div class="editor__row">
          <label class="editor__field">
            <span>{{ $t('dsh_lab.modules.lab_notes.side.form.status_label') }}</span>
            <select v-model="store.form.status">
              <option v-for="option in store.statusOptions" :key="option.key" :value="option.key">
                {{ statusLabel(option.key) }}
              </option>
            </select>
          </label>

          <label class="editor__field">
            <span>{{ $t('dsh_lab.modules.lab_notes.side.form.tags_label') }}</span>
            <input
              v-model="store.form.tags"
              type="text"
              maxlength="240"
              :placeholder="$t('dsh_lab.modules.lab_notes.side.form.tags_placeholder')"
            />
          </label>
        </div>

        <label class="editor__field">
          <span>{{ $t('dsh_lab.modules.lab_notes.side.form.body_label') }}</span>
          <textarea
            v-model="store.form.body"
            maxlength="20000"
            spellcheck="false"
            :placeholder="$t('dsh_lab.modules.lab_notes.side.form.body_placeholder')"
          ></textarea>
        </label>

        <p v-if="store.saveError" class="status status--error">
          <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
          {{ store.saveError }}
        </p>

        <div class="editor__actions">
          <button
            type="submit"
            class="side-button side-button--primary"
            :disabled="store.saving || !store.form.title.trim()"
          >
            <i class="fa-solid" :class="store.saving ? 'fa-spinner fa-spin' : 'fa-floppy-disk'" aria-hidden="true"></i>
            {{ store.saving
              ? $t('dsh_lab.modules.lab_notes.side.form.saving')
              : store.subMode === 'new'
                ? $t('dsh_lab.modules.lab_notes.side.form.save_new')
                : $t('dsh_lab.modules.lab_notes.side.form.save_edit') }}
          </button>
          <button type="button" class="side-button" :disabled="store.saving" @click="store.cancelForm()">
            {{ $t('dsh_lab.modules.lab_notes.side.form.cancel') }}
          </button>
        </div>
      </form>
    </template>

    <!-- Detail -->
    <template v-else-if="store.subMode === 'detail' && store.selectedItem">
      <header class="side-head">
        <p class="side-head__eyebrow">{{ $t('dsh_lab.modules.lab_notes.side.detail.eyebrow') }}</p>
        <span class="detail-status" :class="`status--${store.selectedItem.status}`">
          <i></i>
          {{ statusLabel(store.selectedItem.status) }}
        </span>
        <h2>{{ store.selectedItem.title }}</h2>
      </header>

      <div class="detail-meta">
        <span>
          <i class="fa-regular fa-clock" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.lab_notes.side.detail.created') }} {{ formatLabTime(store.selectedItem.created_at) }}
        </span>
        <span>
          <i class="fa-solid fa-pen" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.lab_notes.side.detail.updated') }} {{ formatLabTime(store.selectedItem.updated_at) }}
        </span>
      </div>

      <div v-if="tagsOf(store.selectedItem.tags).length" class="detail-tags">
        <span v-for="tag in tagsOf(store.selectedItem.tags)" :key="tag" class="detail-tag">#{{ tag }}</span>
      </div>

      <div class="detail-body">
        <p v-if="store.selectedItem.body.trim()">{{ store.selectedItem.body }}</p>
        <p v-else class="detail-body__empty">{{ $t('dsh_lab.modules.lab_notes.side.detail.no_body') }}</p>
      </div>

      <p v-if="store.deleteError" class="status status--error">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        {{ store.deleteError }}
      </p>

      <div class="editor__actions">
        <button type="button" class="side-button side-button--primary" @click="store.startEdit()">
          <i class="fa-solid fa-pen" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.lab_notes.side.detail.edit') }}
        </button>
        <button
          type="button"
          class="side-button side-button--danger"
          :disabled="store.deleting"
          @click="removeSelected"
        >
          <i class="fa-solid" :class="store.deleting ? 'fa-spinner fa-spin' : 'fa-trash-can'" aria-hidden="true"></i>
          {{ store.deleting
            ? $t('dsh_lab.modules.lab_notes.side.detail.deleting')
            : $t('dsh_lab.modules.lab_notes.side.detail.delete') }}
        </button>
        <button type="button" class="side-button" @click="store.startHome()">
          {{ $t('dsh_lab.modules.lab_notes.side.detail.back') }}
        </button>
      </div>
    </template>

    <template v-else>
      <div class="side-state">
        <i class="fa-solid fa-flask" aria-hidden="true"></i>
        <p>{{ $t('dsh_lab.modules.lab_notes.side.states.empty') }}</p>
        <button type="button" class="side-button side-button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.lab_notes.side.home.new') }}
        </button>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useLabNotesStore } from '@/features/dsh_lab/modules/lab_notes/stores/labNotesStore.ts'
import { formatLabTime } from '@/features/dsh_lab/modules/lab_notes/utils/labNotesFormat.ts'

const store = useLabNotesStore()
const { t } = useI18n()

const recentNotes = computed(() => store.items.slice(0, 5))

function statusLabel(status: string) {
  return t(`dsh_lab.modules.lab_notes.statuses.${status}`)
}

function tagsOf(tags: string) {
  return tags
    .split(',')
    .map((tag) => tag.trim())
    .filter(Boolean)
}

async function save() {
  await store.saveForm()
}

async function removeSelected() {
  if (store.selectedItemId === null) return
  if (!window.confirm(t('dsh_lab.modules.lab_notes.side.detail.delete_confirm'))) return
  await store.deleteNote()
}

onMounted(() => {
  void store.initialize()
})
</script>

<style scoped lang="scss">
.lab-side {
  --side-accent: #1f7a56;
  --side-accent-deep: #145c40;
  --side-muted: #6d7d78;
  --side-line: color-mix(in srgb, var(--color-border) 82%, transparent);

  min-width: 0;
  color: var(--color-text);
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
    margin: 0.25rem 0 0;
    color: var(--color-heading);
    font-size: 1.1rem;
    line-height: 1.35;
    letter-spacing: -0.02em;
    overflow-wrap: anywhere;
  }

  p:last-child {
    margin: 0.4rem 0 0;
    color: var(--color-text);
    opacity: 0.65;
    font-size: 0.7rem;
    line-height: 1.55;
  }
}

.side-actions {
  display: flex;
  gap: 0.4rem;
  margin-bottom: 0.75rem;
}

.recent {
  margin-top: 0.3rem;

  h3 {
    margin: 0 0 0.4rem;
    color: var(--color-heading);
    font-size: 0.68rem;
    font-weight: 800;
  }

  &__list {
    display: grid;
    gap: 0.3rem;
  }

  &__item {
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
    padding: 0.45rem 0.55rem;
    border: 1px solid var(--side-line);
    border-radius: 0.45rem;
    color: var(--color-text);
    background: color-mix(in srgb, var(--color-background-soft) 65%, transparent);
    font: inherit;
    text-align: left;
    cursor: pointer;

    &:hover {
      border-color: color-mix(in srgb, var(--side-accent) 40%, var(--side-line));
    }
  }

  &__title {
    color: var(--color-heading);
    font-size: 0.68rem;
    font-weight: 700;
    overflow-wrap: anywhere;
  }

  &__item small {
    color: var(--side-muted);
    font-size: 0.55rem;
  }

  &__empty {
    margin: 0;
    color: var(--side-muted);
    font-size: 0.62rem;
  }
}

.editor {
  display: grid;
  gap: 0.55rem;

  &__field {
    display: grid;
    gap: 0.28rem;
    color: var(--color-heading);
    font-size: 0.64rem;
    font-weight: 700;

    input,
    select,
    textarea {
      width: 100%;
      box-sizing: border-box;
      padding: 0.48rem 0.55rem;
      border: 1px solid var(--side-line);
      border-radius: 0.45rem;
      outline: none;
      color: var(--color-text);
      background: var(--color-background);
      font: inherit;
      font-size: 0.68rem;
      font-weight: 400;

      &:focus {
        border-color: var(--side-accent);
        box-shadow: 0 0 0 3px rgb(31 122 86 / 12%);
      }
    }

    textarea {
      min-height: 15rem;
      max-height: 46vh;
      resize: vertical;
      font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
      font-size: 0.64rem;
      line-height: 1.6;
    }
  }

  &__row {
    display: grid;
    grid-template-columns: minmax(0, 0.8fr) minmax(0, 1.2fr);
    gap: 0.45rem;
  }

  &__actions {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-top: 0.2rem;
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
    border-color: var(--side-accent-deep);
    background: linear-gradient(135deg, var(--side-accent-deep) 0%, #2d9b6c 100%);
  }

  &--danger {
    color: #a13d3d;
    border-color: color-mix(in srgb, #a13d3d 35%, var(--side-line));
  }
}

.status {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  margin: 0;
  font-size: 0.61rem;
  line-height: 1.4;

  &--error {
    color: #ad4848;
  }
}

.detail-status {
  display: inline-flex;
  align-items: center;
  gap: 0.28rem;
  margin-top: 0.15rem;
  color: var(--side-muted);
  font-size: 0.58rem;
  font-weight: 800;

  i {
    width: 0.4rem;
    height: 0.4rem;
    border-radius: 50%;
    background: currentColor;
  }

  &.status--spark {
    color: #b67812;
  }

  &.status--running {
    color: var(--side-accent);
  }

  &.status--done {
    color: #5d6fc4;
  }
}

.detail-meta {
  display: grid;
  gap: 0.22rem;
  margin-bottom: 0.45rem;
  color: var(--side-muted);
  font-size: 0.58rem;

  span {
    display: inline-flex;
    align-items: center;
    gap: 0.28rem;
  }
}

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem;
  margin-bottom: 0.5rem;
}

.detail-tag {
  padding: 0.12rem 0.34rem;
  border-radius: 999px;
  color: var(--side-accent-deep);
  background: #e7f7ee;
  font-size: 0.55rem;
  font-weight: 700;
}

.detail-body {
  margin-bottom: 0.65rem;
  padding: 0.55rem 0.6rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;
  background: color-mix(in srgb, var(--color-background-soft) 55%, transparent);

  p {
    margin: 0;
    color: var(--color-text);
    font-size: 0.66rem;
    line-height: 1.7;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }

  &__empty {
    color: var(--side-muted);
    font-style: italic;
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

  i {
    color: var(--side-accent);
    font-size: 1.15rem;
  }

  p {
    margin: 0;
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

@media (prefers-color-scheme: dark) {
  .lab-side {
    --side-muted: #a2b5ad;
  }

  .detail-tag {
    color: #d5f5e2;
    background: #1d4a35;
  }
}
</style>
