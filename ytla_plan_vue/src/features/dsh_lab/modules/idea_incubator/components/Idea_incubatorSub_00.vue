<template>
  <div class="inc-side">
    <!-- Workbench home -->
    <template v-if="store.subMode === 'home'">
      <header class="side-head">
        <p class="side-head__eyebrow">{{ $t('dsh_lab.modules.idea_incubator.side.eyebrow') }}</p>
        <h2>{{ $t('dsh_lab.modules.idea_incubator.side.home.title') }}</h2>
        <p>{{ $t('dsh_lab.modules.idea_incubator.side.home.subtitle') }}</p>
      </header>

      <div class="side-actions">
        <button type="button" class="side-button side-button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.idea_incubator.side.home.new') }}
        </button>
      </div>

      <section class="recent">
        <h3>{{ $t('dsh_lab.modules.idea_incubator.side.home.recent') }}</h3>
        <div v-if="store.loading && !store.items.length" class="side-state">
          <span class="side-spinner" aria-hidden="true"></span>
          {{ $t('dsh_lab.modules.idea_incubator.side.home.loading') }}
        </div>
        <div v-else-if="recentIdeas.length" class="recent__list">
          <button
            v-for="idea in recentIdeas"
            :key="idea.idea_id"
            type="button"
            class="recent__item"
            @click="store.selectIdea(idea.idea_id)"
          >
            <span class="recent__title">{{ idea.title }}</span>
            <small>
              {{ statusLabel(idea.status) }} · {{ categoryLabel(idea.category) }} · {{ formatIdeaTime(idea.updated_at) }}
            </small>
          </button>
        </div>
        <p v-else class="recent__empty">{{ $t('dsh_lab.modules.idea_incubator.side.home.empty') }}</p>
      </section>
    </template>

    <!-- New / edit form -->
    <template v-else-if="store.subMode === 'new' || store.subMode === 'edit'">
      <header class="side-head">
        <p class="side-head__eyebrow">{{ $t('dsh_lab.modules.idea_incubator.side.eyebrow') }}</p>
        <h2>
          {{ store.subMode === 'new'
            ? $t('dsh_lab.modules.idea_incubator.side.form.new_title')
            : $t('dsh_lab.modules.idea_incubator.side.form.edit_title') }}
        </h2>
        <p>
          {{ store.subMode === 'new'
            ? $t('dsh_lab.modules.idea_incubator.side.form.new_subtitle')
            : $t('dsh_lab.modules.idea_incubator.side.form.edit_subtitle') }}
        </p>
      </header>

      <form class="editor" @submit.prevent="save">
        <label class="editor__field">
          <span>{{ $t('dsh_lab.modules.idea_incubator.side.form.title_label') }}</span>
          <input
            v-model="store.form.title"
            type="text"
            maxlength="120"
            :placeholder="$t('dsh_lab.modules.idea_incubator.side.form.title_placeholder')"
          />
        </label>

        <div class="editor__row">
          <label class="editor__field">
            <span>{{ $t('dsh_lab.modules.idea_incubator.side.form.category_label') }}</span>
            <select v-model="store.form.category">
              <option v-for="option in store.categoryOptions" :key="option.key" :value="option.key">
                {{ categoryLabel(option.key) }}
              </option>
            </select>
          </label>

          <label class="editor__field">
            <span>{{ $t('dsh_lab.modules.idea_incubator.side.form.status_label') }}</span>
            <select v-model="store.form.status">
              <option v-for="option in store.statusOptions" :key="option.key" :value="option.key">
                {{ statusLabel(option.key) }}
              </option>
            </select>
          </label>
        </div>

        <div class="editor__row">
          <label class="editor__field">
            <span>{{ $t('dsh_lab.modules.idea_incubator.side.form.board_card_label') }}</span>
            <input
              v-model="store.form.board_card_id"
              type="number"
              min="1"
              step="1"
              :placeholder="$t('dsh_lab.modules.idea_incubator.side.form.board_card_placeholder')"
            />
          </label>

          <label class="editor__field">
            <span>{{ $t('dsh_lab.modules.idea_incubator.side.form.target_feature_label') }}</span>
            <input
              v-model="store.form.target_feature"
              type="text"
              maxlength="120"
              :placeholder="$t('dsh_lab.modules.idea_incubator.side.form.target_feature_placeholder')"
            />
          </label>
        </div>

        <label class="editor__field">
          <span>{{ $t('dsh_lab.modules.idea_incubator.side.form.notes_label') }}</span>
          <textarea
            v-model="store.form.notes"
            maxlength="20000"
            spellcheck="false"
            :placeholder="$t('dsh_lab.modules.idea_incubator.side.form.notes_placeholder')"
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
              ? $t('dsh_lab.modules.idea_incubator.side.form.saving')
              : store.subMode === 'new'
                ? $t('dsh_lab.modules.idea_incubator.side.form.save_new')
                : $t('dsh_lab.modules.idea_incubator.side.form.save_edit') }}
          </button>
          <button type="button" class="side-button" :disabled="store.saving" @click="store.cancelForm()">
            {{ $t('dsh_lab.modules.idea_incubator.side.form.cancel') }}
          </button>
        </div>
      </form>
    </template>

    <!-- Detail -->
    <template v-else-if="store.subMode === 'detail' && store.selectedItem">
      <header class="side-head">
        <p class="side-head__eyebrow">{{ $t('dsh_lab.modules.idea_incubator.side.detail.eyebrow') }}</p>
        <div class="detail-badges">
          <span class="detail-status" :class="`status--${store.selectedItem.status}`">
            <i></i>
            {{ statusLabel(store.selectedItem.status) }}
          </span>
          <span class="detail-category">{{ categoryLabel(store.selectedItem.category) }}</span>
        </div>
        <h2>{{ store.selectedItem.title }}</h2>
      </header>

      <div class="detail-meta">
        <span>
          <i class="fa-regular fa-clock" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.idea_incubator.side.detail.created') }} {{ formatIdeaTime(store.selectedItem.created_at) }}
        </span>
        <span>
          <i class="fa-solid fa-pen" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.idea_incubator.side.detail.updated') }} {{ formatIdeaTime(store.selectedItem.updated_at) }}
        </span>
      </div>

      <dl class="detail-facts">
        <div class="detail-fact">
          <dt>{{ $t('dsh_lab.modules.idea_incubator.side.detail.category') }}</dt>
          <dd>{{ categoryLabel(store.selectedItem.category) }}</dd>
        </div>
        <div class="detail-fact">
          <dt>{{ $t('dsh_lab.modules.idea_incubator.side.detail.board_card') }}</dt>
          <dd>
            <template v-if="store.selectedItem.board_card_id !== null">#{{ store.selectedItem.board_card_id }}</template>
            <template v-else>{{ $t('dsh_lab.modules.idea_incubator.side.detail.no_board_card') }}</template>
          </dd>
        </div>
        <div class="detail-fact">
          <dt>{{ $t('dsh_lab.modules.idea_incubator.side.detail.target_feature') }}</dt>
          <dd :class="{ 'is-empty': !store.selectedItem.target_feature.trim() }">
            {{ store.selectedItem.target_feature.trim() || $t('dsh_lab.modules.idea_incubator.side.detail.no_target_feature') }}
          </dd>
        </div>
      </dl>

      <section class="detail-flow">
        <h3>{{ $t('dsh_lab.modules.idea_incubator.side.detail.status_flow') }}</h3>
        <div class="transition-row">
          <button
            v-for="option in transitionOptions"
            :key="option.key"
            type="button"
            class="side-button side-button--transition"
            :disabled="store.transitioning"
            @click="transition(option.key)"
          >
            <i class="fa-solid fa-arrow-right-arrow-left" aria-hidden="true"></i>
            {{ transitionLabel(option.key) }}
          </button>
        </div>
        <p v-if="store.transitioning" class="status">
          <i class="fa-solid fa-spinner fa-spin" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.idea_incubator.side.detail.transitioning') }}
        </p>
      </section>

      <p v-if="store.transitionError" class="status status--error">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        {{ store.transitionError }}
      </p>

      <div class="detail-body">
        <p v-if="store.selectedItem.notes.trim()">{{ store.selectedItem.notes }}</p>
        <p v-else class="detail-body__empty">{{ $t('dsh_lab.modules.idea_incubator.side.detail.no_notes') }}</p>
      </div>

      <p v-if="store.deleteError" class="status status--error">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        {{ store.deleteError }}
      </p>

      <div class="editor__actions">
        <button type="button" class="side-button side-button--primary" @click="store.startEdit()">
          <i class="fa-solid fa-pen" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.idea_incubator.side.detail.edit') }}
        </button>
        <button
          type="button"
          class="side-button side-button--danger"
          :disabled="store.deleting"
          @click="removeSelected"
        >
          <i class="fa-solid" :class="store.deleting ? 'fa-spinner fa-spin' : 'fa-trash-can'" aria-hidden="true"></i>
          {{ store.deleting
            ? $t('dsh_lab.modules.idea_incubator.side.detail.deleting')
            : $t('dsh_lab.modules.idea_incubator.side.detail.delete') }}
        </button>
        <button type="button" class="side-button" @click="store.startHome()">
          {{ $t('dsh_lab.modules.idea_incubator.side.detail.back') }}
        </button>
      </div>
    </template>

    <template v-else>
      <div class="side-state">
        <i class="fa-solid fa-lightbulb" aria-hidden="true"></i>
        <p>{{ $t('dsh_lab.modules.idea_incubator.side.states.empty') }}</p>
        <button type="button" class="side-button side-button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.idea_incubator.side.home.new') }}
        </button>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useIdeaIncubatorStore } from '@/features/dsh_lab/modules/idea_incubator/stores/ideaIncubatorStore.ts'
import { formatIdeaTime } from '@/features/dsh_lab/modules/idea_incubator/utils/ideaIncubatorFormat.ts'

const store = useIdeaIncubatorStore()
const { t } = useI18n()

const recentIdeas = computed(() => store.items.slice(0, 5))

const transitionOptions = computed(() => {
  const idea = store.selectedItem
  if (!idea) return []
  return store.statusOptions.filter((option) => option.key !== idea.status)
})

function statusLabel(status: string) {
  return t(`dsh_lab.modules.idea_incubator.statuses.${status}`)
}

function categoryLabel(category: string) {
  return t(`dsh_lab.modules.idea_incubator.categories.${category}`)
}

function transitionLabel(status: string) {
  return t(`dsh_lab.modules.idea_incubator.transitions.${status}`)
}

async function save() {
  await store.saveForm()
}

async function transition(status: string) {
  await store.transitionStatus(status)
}

async function removeSelected() {
  if (store.selectedItemId === null) return
  if (!window.confirm(t('dsh_lab.modules.idea_incubator.side.detail.delete_confirm'))) return
  await store.deleteIdea()
}

onMounted(() => {
  void store.initialize()
})
</script>

<style scoped lang="scss">
.inc-side {
  --side-accent: #5b5fc7;
  --side-accent-deep: #4146a6;
  --side-muted: #6d7284;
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
        box-shadow: 0 0 0 3px rgb(91 95 199 / 12%);
      }
    }

    textarea {
      min-height: 13rem;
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
    background: linear-gradient(135deg, var(--side-accent-deep) 0%, #7a7fe0 100%);
  }

  &--danger {
    color: #a13d3d;
    border-color: color-mix(in srgb, #a13d3d 35%, var(--side-line));
  }

  &--transition {
    border-color: color-mix(in srgb, var(--side-accent) 35%, var(--side-line));
    color: var(--side-accent-deep);
  }
}

.status {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  margin: 0;
  color: var(--side-muted);
  font-size: 0.61rem;
  line-height: 1.4;

  &--error {
    color: #ad4848;
  }
}

.detail-badges {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
  margin-top: 0.15rem;
}

.detail-status {
  display: inline-flex;
  align-items: center;
  gap: 0.28rem;
  color: var(--side-muted);
  font-size: 0.58rem;
  font-weight: 800;

  i {
    width: 0.4rem;
    height: 0.4rem;
    border-radius: 50%;
    background: currentColor;
  }

  &.status--proposed {
    color: #b67812;
  }

  &.status--incubating {
    color: var(--side-accent);
  }

  &.status--promoted {
    color: #1f7a56;
  }
}

.detail-category {
  padding: 0.12rem 0.36rem;
  border-radius: 999px;
  color: var(--side-accent-deep);
  background: #ebeaff;
  font-size: 0.55rem;
  font-weight: 700;
}

.detail-meta {
  display: grid;
  gap: 0.22rem;
  margin-bottom: 0.5rem;
  color: var(--side-muted);
  font-size: 0.58rem;

  span {
    display: inline-flex;
    align-items: center;
    gap: 0.28rem;
  }
}

.detail-facts {
  display: grid;
  gap: 0.32rem;
  margin: 0 0 0.6rem;
}

.detail-fact {
  display: grid;
  grid-template-columns: minmax(0, 0.8fr) minmax(0, 1.2fr);
  gap: 0.4rem;
  padding: 0.36rem 0.45rem;
  border: 1px solid var(--side-line);
  border-radius: 0.4rem;
  background: color-mix(in srgb, var(--color-background-soft) 55%, transparent);
  font-size: 0.61rem;

  dt {
    color: var(--side-muted);
    font-weight: 700;
  }

  dd {
    margin: 0;
    color: var(--color-heading);
    overflow-wrap: anywhere;

    &.is-empty {
      color: var(--side-muted);
      font-style: italic;
      font-weight: 400;
    }
  }
}

.detail-flow {
  margin-bottom: 0.55rem;
  padding: 0.5rem 0.55rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;

  h3 {
    margin: 0 0 0.4rem;
    color: var(--color-heading);
    font-size: 0.62rem;
    font-weight: 800;
  }
}

.transition-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin-bottom: 0.25rem;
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
  .inc-side {
    --side-muted: #a3a8bd;
  }

  .detail-category {
    color: #d6d8ff;
    background: #262a55;
  }
}
</style>
