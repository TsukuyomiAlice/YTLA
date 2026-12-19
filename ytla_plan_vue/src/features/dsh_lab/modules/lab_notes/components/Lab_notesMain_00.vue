<template>
  <div class="lab-main">
    <ReturnToPlanDashboardButton />
    <header class="lab-hero">
      <div class="lab-hero__copy">
        <p class="lab-hero__eyebrow">{{ $t('dsh_lab.modules.lab_notes.main.eyebrow') }}</p>
        <h1>{{ $t('dsh_lab.modules.lab_notes.main.title') }}</h1>
        <p class="lab-hero__subtitle">{{ $t('dsh_lab.modules.lab_notes.main.subtitle') }}</p>
      </div>
      <div class="lab-hero__stats">
        <div class="lab-stat">
          <strong>{{ store.stats.total }}</strong>
          <span>{{ $t('dsh_lab.modules.lab_notes.main.stats.total') }}</span>
        </div>
        <div class="lab-stat lab-stat--spark">
          <strong>{{ store.stats.by_status.spark ?? 0 }}</strong>
          <span>{{ $t('dsh_lab.modules.lab_notes.main.stats.spark') }}</span>
        </div>
        <div class="lab-stat lab-stat--running">
          <strong>{{ store.stats.by_status.running ?? 0 }}</strong>
          <span>{{ $t('dsh_lab.modules.lab_notes.main.stats.running') }}</span>
        </div>
        <div class="lab-stat lab-stat--done">
          <strong>{{ store.stats.by_status.done ?? 0 }}</strong>
          <span>{{ $t('dsh_lab.modules.lab_notes.main.stats.done') }}</span>
        </div>
      </div>
    </header>

    <section class="lab-toolbar" :aria-busy="store.loading">
      <div class="lab-filters" role="group">
        <button
          v-for="option in filterOptions"
          :key="option.key"
          type="button"
          class="lab-chip"
          :class="{ 'is-active': store.filter === option.key }"
          @click="store.setFilter(option.key)"
        >
          {{ option.label }}
          <span>{{ store.filterCounts[option.key] ?? 0 }}</span>
        </button>
      </div>

      <div class="lab-tools">
        <label class="lab-search">
          <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
          <input
            v-model="searchText"
            type="search"
            :placeholder="$t('dsh_lab.modules.lab_notes.main.search_placeholder')"
            :aria-label="$t('dsh_lab.modules.lab_notes.main.search_placeholder')"
          />
        </label>

        <button
          type="button"
          class="lab-button"
          :disabled="store.loading"
          :title="$t('dsh_lab.modules.lab_notes.main.refresh')"
          :aria-label="$t('dsh_lab.modules.lab_notes.main.refresh')"
          @click="store.refresh()"
        >
          <i class="fa-solid fa-rotate" :class="{ 'fa-spin': store.loading }" aria-hidden="true"></i>
        </button>

        <button type="button" class="lab-button lab-button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.lab_notes.main.new_note') }}
        </button>
      </div>
    </section>

    <section v-if="store.loading && !store.items.length" class="lab-state">
      <span class="lab-spinner" aria-hidden="true"></span>
      {{ $t('dsh_lab.modules.lab_notes.main.loading') }}
    </section>

    <section v-else-if="store.error && !store.items.length" class="lab-state lab-state--error">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <p>{{ store.error }}</p>
      <button type="button" class="lab-button" @click="store.refresh()">
        {{ $t('dsh_lab.modules.lab_notes.common.retry') }}
      </button>
    </section>

    <section v-else-if="store.filteredItems.length" class="notes-grid">
      <button
        v-for="note in store.filteredItems"
        :key="note.note_id"
        type="button"
        class="note-card"
        :class="[`status--${note.status}`, { 'is-active': store.selectedItemId === note.note_id }]"
        @click="store.selectNote(note.note_id)"
      >
        <span class="note-card__top">
          <span class="note-card__status">
            <i class="note-card__dot"></i>
            {{ statusLabel(note.status) }}
          </span>
          <span class="note-card__time">
            {{ $t('dsh_lab.modules.lab_notes.main.updated_at', { time: formatLabTime(note.updated_at) }) }}
          </span>
        </span>
        <strong class="note-card__title">{{ note.title }}</strong>
        <span v-if="note.body.trim()" class="note-card__excerpt">{{ excerpt(note.body) }}</span>
        <span v-else class="note-card__excerpt note-card__excerpt--empty">
          {{ $t('dsh_lab.modules.lab_notes.side.detail.no_body') }}
        </span>
        <span v-if="tagsOf(note.tags).length" class="note-card__tags">
          <span v-for="tag in tagsOf(note.tags)" :key="tag" class="note-tag">#{{ tag }}</span>
        </span>
      </button>
    </section>

    <section v-else-if="store.items.length" class="lab-state">
      <i class="fa-solid fa-filter-circle-xmark" aria-hidden="true"></i>
      <p>{{ $t('dsh_lab.modules.lab_notes.main.no_match') }}</p>
    </section>

    <section v-else class="lab-state lab-state--empty">
      <i class="fa-solid fa-flask" aria-hidden="true"></i>
      <h2>{{ $t('dsh_lab.modules.lab_notes.main.empty_title') }}</h2>
      <p>{{ $t('dsh_lab.modules.lab_notes.main.empty_hint') }}</p>
      <button type="button" class="lab-button lab-button--primary" @click="store.startNew()">
        <i class="fa-solid fa-pen-nib" aria-hidden="true"></i>
        {{ $t('dsh_lab.modules.lab_notes.main.empty_action') }}
      </button>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import ReturnToPlanDashboardButton from '@/features/planManage/modules/_type/ui/ReturnToPlanDashboardButton.vue'
import { useLabNotesStore } from '@/features/dsh_lab/modules/lab_notes/stores/labNotesStore.ts'
import { formatLabTime } from '@/features/dsh_lab/modules/lab_notes/utils/labNotesFormat.ts'

const store = useLabNotesStore()
const { t } = useI18n()

const searchText = computed({
  get: () => store.searchQuery,
  set: (value: string) => store.updateSearch(value),
})

const filterOptions = computed(() => [
  { key: 'all', label: t('dsh_lab.modules.lab_notes.main.filter_all') },
  ...store.statusOptions.map((option) => ({
    key: option.key,
    label: statusLabel(option.key),
  })),
])

function statusLabel(status: string) {
  return t(`dsh_lab.modules.lab_notes.statuses.${status}`)
}

function excerpt(body: string) {
  const text = body.replace(/\s+/g, ' ').trim()
  return text.length > 140 ? `${text.slice(0, 140)}…` : text
}

function tagsOf(tags: string) {
  return tags
    .split(',')
    .map((tag) => tag.trim())
    .filter(Boolean)
}

onMounted(() => {
  void store.initialize()
})
</script>

<style scoped lang="scss">
.lab-main {
  --lab-green: #1f7a56;
  --lab-green-deep: #145c40;
  --lab-soft: #eaf8ee;
  --lab-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --lab-muted: #6d7d78;

  width: min(100%, 1180px);
  margin: 0 auto;
  color: var(--color-text);
}

.lab-hero {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 0.85rem;

  &__eyebrow {
    margin: 0 0 0.25rem;
    color: var(--lab-green);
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

  &__stats {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
  }
}

.lab-stat {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  min-width: 4.6rem;
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--lab-line);
  border-radius: 0.6rem;
  background: color-mix(in srgb, var(--lab-soft) 35%, var(--color-background));

  strong {
    color: var(--color-heading);
    font-size: 1.05rem;
    line-height: 1.1;
  }

  span {
    color: var(--lab-muted);
    font-size: 0.58rem;
    font-weight: 700;
  }

  &--spark strong {
    color: #b67812;
  }

  &--running strong {
    color: var(--lab-green);
  }

  &--done strong {
    color: #5b6b82;
  }
}

.lab-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  margin-bottom: 0.85rem;
  padding: 0.55rem 0.65rem;
  border: 1px solid var(--lab-line);
  border-radius: 0.7rem;
  background: color-mix(in srgb, var(--lab-soft) 28%, var(--color-background));
}

.lab-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.lab-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.3rem 0.48rem;
  border: 1px solid var(--lab-line);
  border-radius: 999px;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.63rem;
  font-weight: 700;
  cursor: pointer;

  span {
    display: inline-grid;
    place-items: center;
    min-width: 1rem;
    height: 1rem;
    padding: 0 0.2rem;
    border-radius: 999px;
    color: var(--lab-muted);
    background: color-mix(in srgb, var(--lab-line) 55%, transparent);
    font-size: 0.54rem;
  }

  &.is-active {
    color: #ffffff;
    border-color: var(--lab-green-deep);
    background: linear-gradient(135deg, var(--lab-green-deep) 0%, #2d9b6c 100%);

    span {
      color: var(--lab-green-deep);
      background: #d9f5e4;
    }
  }
}

.lab-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
}

.lab-search {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.3rem 0.5rem;
  border: 1px solid var(--lab-line);
  border-radius: 0.45rem;
  color: var(--lab-muted);
  background: var(--color-background);
  font-size: 0.62rem;

  input {
    width: 11rem;
    max-width: 44vw;
    border: 0;
    outline: none;
    color: var(--color-text);
    background: transparent;
    font: inherit;
    font-size: 0.64rem;
  }
}

.lab-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.32rem;
  padding: 0.38rem 0.58rem;
  border: 1px solid var(--lab-line);
  border-radius: 0.45rem;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.65rem;
  font-weight: 700;
  cursor: pointer;

  &:hover:not(:disabled) {
    border-color: color-mix(in srgb, var(--lab-green) 45%, var(--lab-line));
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.55;
  }

  &--primary {
    color: #ffffff;
    border-color: var(--lab-green-deep);
    background: linear-gradient(135deg, var(--lab-green-deep) 0%, #2d9b6c 100%);
    box-shadow: 0 0.15rem 0.45rem rgb(31 122 86 / 20%);
  }
}

.notes-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr));
  gap: 0.65rem;
}

.note-card {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 0.38rem;
  padding: 0.7rem 0.75rem;
  border: 1px solid var(--lab-line);
  border-left: 3px solid var(--lab-line);
  border-radius: 0.65rem;
  color: var(--color-text);
  background: var(--color-background);
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s ease, box-shadow 0.15s ease, transform 0.15s ease;

  &:hover {
    border-color: color-mix(in srgb, var(--lab-green) 35%, var(--lab-line));
    transform: translateY(-1px);
  }

  &.is-active {
    border-color: var(--lab-green);
    box-shadow: 0 0 0 2px color-mix(in srgb, var(--lab-green) 16%, transparent);
  }

  &.status--spark {
    border-left-color: #e4a53c;
  }

  &.status--running {
    border-left-color: #2d9b6c;
  }

  &.status--parked {
    border-left-color: #8a94a6;
  }

  &.status--done {
    border-left-color: #5d6fc4;
  }

  &__top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.4rem;
  }

  &__status {
    display: inline-flex;
    align-items: center;
    gap: 0.28rem;
    color: var(--lab-muted);
    font-size: 0.58rem;
    font-weight: 800;
  }

  &__dot {
    width: 0.38rem;
    height: 0.38rem;
    border-radius: 50%;
    background: currentColor;
  }

  &__time {
    color: var(--lab-muted);
    font-size: 0.54rem;
    white-space: nowrap;
  }

  &__title {
    color: var(--color-heading);
    font-size: 0.82rem;
    line-height: 1.35;
    overflow-wrap: anywhere;
  }

  &__excerpt {
    display: -webkit-box;
    overflow: hidden;
    color: var(--color-text);
    opacity: 0.72;
    font-size: 0.64rem;
    line-height: 1.55;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;

    &--empty {
      font-style: italic;
      opacity: 0.5;
    }
  }

  &__tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
    margin-top: 0.1rem;
  }
}

.status--spark .note-card__status {
  color: #b67812;
}

.status--running .note-card__status {
  color: var(--lab-green);
}

.status--done .note-card__status {
  color: #5d6fc4;
}

.note-tag {
  padding: 0.12rem 0.32rem;
  border-radius: 999px;
  color: var(--lab-green-deep);
  background: color-mix(in srgb, var(--lab-soft) 75%, var(--color-background));
  font-size: 0.54rem;
  font-weight: 700;
}

.lab-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 16rem;
  padding: 1rem;
  border: 1px dashed var(--lab-line);
  border-radius: 0.8rem;
  color: var(--lab-muted);
  font-size: 0.72rem;
  text-align: center;

  i {
    color: var(--lab-green);
    font-size: 1.3rem;
  }

  h2 {
    margin: 0;
    color: var(--color-heading);
    font-size: 0.98rem;
  }

  p {
    max-width: 28rem;
    margin: 0;
    line-height: 1.6;
  }

  &--error {
    color: #b65b5b;
  }

  &--empty {
    border-style: solid;
    background: color-mix(in srgb, var(--lab-soft) 30%, var(--color-background));
  }
}

.lab-spinner {
  width: 1rem;
  height: 1rem;
  border: 2px solid color-mix(in srgb, var(--lab-green) 20%, transparent);
  border-top-color: var(--lab-green);
  border-radius: 50%;
  animation: lab-spin 0.8s linear infinite;
}

@keyframes lab-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 720px) {
  .lab-toolbar {
    align-items: stretch;
  }

  .lab-tools {
    width: 100%;
  }

  .lab-search {
    flex: 1;

    input {
      width: 100%;
      max-width: none;
    }
  }
}

@media (prefers-color-scheme: dark) {
  .lab-main {
    --lab-soft: #17382a;
    --lab-muted: #a2b5ad;
  }

  .lab-chip.is-active span {
    color: #0e2a1e;
    background: #b9ebcf;
  }
}
</style>
