<template>
  <div class="inc-main">
    <ReturnToPlanDashboardButton />
    <header class="inc-hero">
      <div class="inc-hero__copy">
        <p class="inc-hero__eyebrow">{{ $t('dsh_lab.modules.idea_incubator.main.eyebrow') }}</p>
        <h1>{{ $t('dsh_lab.modules.idea_incubator.main.title') }}</h1>
        <p class="inc-hero__subtitle">{{ $t('dsh_lab.modules.idea_incubator.main.subtitle') }}</p>
      </div>
      <div class="inc-hero__stats">
        <div class="inc-stat">
          <strong>{{ store.stats.total }}</strong>
          <span>{{ $t('dsh_lab.modules.idea_incubator.main.stats.total') }}</span>
        </div>
        <div class="inc-stat inc-stat--proposed">
          <strong>{{ store.stats.by_status.proposed ?? 0 }}</strong>
          <span>{{ $t('dsh_lab.modules.idea_incubator.main.stats.proposed') }}</span>
        </div>
        <div class="inc-stat inc-stat--incubating">
          <strong>{{ store.stats.by_status.incubating ?? 0 }}</strong>
          <span>{{ $t('dsh_lab.modules.idea_incubator.main.stats.incubating') }}</span>
        </div>
        <div class="inc-stat inc-stat--promoted">
          <strong>{{ store.stats.by_status.promoted ?? 0 }}</strong>
          <span>{{ $t('dsh_lab.modules.idea_incubator.main.stats.promoted') }}</span>
        </div>
        <div class="inc-stat inc-stat--archived">
          <strong>{{ store.stats.by_status.archived ?? 0 }}</strong>
          <span>{{ $t('dsh_lab.modules.idea_incubator.main.stats.archived') }}</span>
        </div>
      </div>
    </header>

    <section class="inc-toolbar" :aria-busy="store.loading">
      <div class="inc-filter-rows">
        <div class="inc-filter-row">
          <span class="inc-filter-label">{{ $t('dsh_lab.modules.idea_incubator.main.filter_status') }}</span>
          <div class="inc-filters" role="group">
            <button
              v-for="option in statusFilterOptions"
              :key="option.key"
              type="button"
              class="inc-chip"
              :class="{ 'is-active': store.statusFilter === option.key }"
              @click="store.setStatusFilter(option.key)"
            >
              {{ option.label }}
              <span>{{ store.statusCounts[option.key] ?? 0 }}</span>
            </button>
          </div>
        </div>

        <div class="inc-filter-row">
          <span class="inc-filter-label">{{ $t('dsh_lab.modules.idea_incubator.main.filter_category') }}</span>
          <div class="inc-filters" role="group">
            <button
              v-for="option in categoryFilterOptions"
              :key="option.key"
              type="button"
              class="inc-chip"
              :class="{ 'is-active': store.categoryFilter === option.key }"
              @click="store.setCategoryFilter(option.key)"
            >
              {{ option.label }}
              <span>{{ store.categoryCounts[option.key] ?? 0 }}</span>
            </button>
          </div>
        </div>
      </div>

      <div class="inc-tools">
        <label class="inc-search">
          <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
          <input
            v-model="searchText"
            type="search"
            :placeholder="$t('dsh_lab.modules.idea_incubator.main.search_placeholder')"
            :aria-label="$t('dsh_lab.modules.idea_incubator.main.search_placeholder')"
          />
        </label>

        <button
          type="button"
          class="inc-button"
          :disabled="store.loading"
          :title="$t('dsh_lab.modules.idea_incubator.main.refresh')"
          :aria-label="$t('dsh_lab.modules.idea_incubator.main.refresh')"
          @click="store.refresh()"
        >
          <i class="fa-solid fa-rotate" :class="{ 'fa-spin': store.loading }" aria-hidden="true"></i>
        </button>

        <button
          type="button"
          class="inc-button"
          :disabled="store.importing || store.loading"
          :title="$t('dsh_lab.modules.idea_incubator.main.import_board')"
          @click="store.importFromBoard()"
        >
          <i
            class="fa-solid fa-download"
            :class="{ 'fa-spin': store.importing }"
            aria-hidden="true"
          ></i>
          {{ store.importing
            ? $t('dsh_lab.modules.idea_incubator.main.importing')
            : $t('dsh_lab.modules.idea_incubator.main.import_board') }}
        </button>

        <button type="button" class="inc-button inc-button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('dsh_lab.modules.idea_incubator.main.new_idea') }}
        </button>
      </div>
    </section>

    <section v-if="store.importError" class="inc-notice inc-notice--error" role="alert">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <span>{{ $t('dsh_lab.modules.idea_incubator.main.import_error', { message: store.importError }) }}</span>
      <button
        type="button"
        class="inc-notice__close"
        :title="$t('dsh_lab.modules.idea_incubator.main.dismiss')"
        :aria-label="$t('dsh_lab.modules.idea_incubator.main.dismiss')"
        @click="store.clearImportNotice()"
      >
        <i class="fa-solid fa-xmark" aria-hidden="true"></i>
      </button>
    </section>

    <section v-else-if="store.importResult" class="inc-notice inc-notice--success" role="status">
      <i class="fa-solid fa-circle-check" aria-hidden="true"></i>
      <span>{{ $t('dsh_lab.modules.idea_incubator.main.import_success', {
        imported: store.importResult.imported_count,
        skipped: store.importResult.skipped_count,
      }) }}</span>
      <button
        type="button"
        class="inc-notice__close"
        :title="$t('dsh_lab.modules.idea_incubator.main.dismiss')"
        :aria-label="$t('dsh_lab.modules.idea_incubator.main.dismiss')"
        @click="store.clearImportNotice()"
      >
        <i class="fa-solid fa-xmark" aria-hidden="true"></i>
      </button>
    </section>

    <section v-if="store.loading && !store.items.length" class="inc-state">
      <span class="inc-spinner" aria-hidden="true"></span>
      {{ $t('dsh_lab.modules.idea_incubator.main.loading') }}
    </section>

    <section v-else-if="store.error && !store.items.length" class="inc-state inc-state--error">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <p>{{ store.error }}</p>
      <button type="button" class="inc-button" @click="store.refresh()">
        {{ $t('dsh_lab.modules.idea_incubator.common.retry') }}
      </button>
    </section>

    <section v-else-if="store.filteredItems.length" class="inc-grid">
      <button
        v-for="idea in store.filteredItems"
        :key="idea.idea_id"
        type="button"
        class="inc-card"
        :class="[`status--${idea.status}`, { 'is-active': store.selectedItemId === idea.idea_id }]"
        @click="store.selectIdea(idea.idea_id)"
      >
        <span class="inc-card__top">
          <span class="inc-card__status">
            <i class="inc-card__dot"></i>
            {{ statusLabel(idea.status) }}
          </span>
          <span class="inc-card__category">{{ categoryLabel(idea.category) }}</span>
        </span>
        <strong class="inc-card__title">{{ idea.title }}</strong>
        <span v-if="idea.notes.trim()" class="inc-card__excerpt">{{ excerpt(idea.notes) }}</span>
        <span v-else class="inc-card__excerpt inc-card__excerpt--empty">
          {{ $t('dsh_lab.modules.idea_incubator.side.detail.no_notes') }}
        </span>
        <span class="inc-card__meta">
          <span class="inc-card__meta-item">
            <i class="fa-regular fa-rectangle-list" aria-hidden="true"></i>
            {{ idea.board_card_id !== null
              ? $t('dsh_lab.modules.idea_incubator.main.board_card', { id: idea.board_card_id })
              : $t('dsh_lab.modules.idea_incubator.main.no_board_card') }}
          </span>
          <span v-if="idea.target_feature.trim()" class="inc-card__meta-item">
            <i class="fa-solid fa-share-nodes" aria-hidden="true"></i>
            {{ idea.target_feature }}
          </span>
        </span>
        <span class="inc-card__time">
          {{ $t('dsh_lab.modules.idea_incubator.main.updated_at', { time: formatIdeaTime(idea.updated_at) }) }}
        </span>
      </button>
    </section>

    <section v-else-if="store.items.length" class="inc-state">
      <i class="fa-solid fa-filter-circle-xmark" aria-hidden="true"></i>
      <p>{{ $t('dsh_lab.modules.idea_incubator.main.no_match') }}</p>
    </section>

    <section v-else class="inc-state inc-state--empty">
      <i class="fa-solid fa-lightbulb" aria-hidden="true"></i>
      <h2>{{ $t('dsh_lab.modules.idea_incubator.main.empty_title') }}</h2>
      <p>{{ $t('dsh_lab.modules.idea_incubator.main.empty_hint') }}</p>
      <button type="button" class="inc-button inc-button--primary" @click="store.startNew()">
        <i class="fa-solid fa-pen-nib" aria-hidden="true"></i>
        {{ $t('dsh_lab.modules.idea_incubator.main.empty_action') }}
      </button>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import ReturnToPlanDashboardButton from '@/features/planManage/modules/_type/ui/ReturnToPlanDashboardButton.vue'
import { useIdeaIncubatorStore } from '@/features/dsh_lab/modules/idea_incubator/stores/ideaIncubatorStore.ts'
import { formatIdeaTime } from '@/features/dsh_lab/modules/idea_incubator/utils/ideaIncubatorFormat.ts'

const store = useIdeaIncubatorStore()
const { t } = useI18n()

const searchText = computed({
  get: () => store.searchQuery,
  set: (value: string) => store.updateSearch(value),
})

const statusFilterOptions = computed(() => [
  { key: 'all', label: t('dsh_lab.modules.idea_incubator.main.filter_all') },
  ...store.statusOptions.map((option) => ({
    key: option.key,
    label: statusLabel(option.key),
  })),
])

const categoryFilterOptions = computed(() => [
  { key: 'all', label: t('dsh_lab.modules.idea_incubator.main.filter_all') },
  ...store.categoryOptions.map((option) => ({
    key: option.key,
    label: categoryLabel(option.key),
  })),
])

function statusLabel(status: string) {
  return t(`dsh_lab.modules.idea_incubator.statuses.${status}`)
}

function categoryLabel(category: string) {
  return t(`dsh_lab.modules.idea_incubator.categories.${category}`)
}

function excerpt(notes: string) {
  const text = notes.replace(/\s+/g, ' ').trim()
  return text.length > 140 ? `${text.slice(0, 140)}…` : text
}

onMounted(() => {
  void store.initialize()
})
</script>

<style scoped lang="scss">
.inc-main {
  --inc-accent: #5b5fc7;
  --inc-accent-deep: #4146a6;
  --inc-soft: #eef0ff;
  --inc-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --inc-muted: #6d7284;

  width: min(100%, 1180px);
  margin: 0 auto;
  color: var(--color-text);
}

.inc-hero {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 0.85rem;

  &__eyebrow {
    margin: 0 0 0.25rem;
    color: var(--inc-accent);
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

.inc-stat {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  min-width: 4.6rem;
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--inc-line);
  border-radius: 0.6rem;
  background: color-mix(in srgb, var(--inc-soft) 35%, var(--color-background));

  strong {
    color: var(--color-heading);
    font-size: 1.05rem;
    line-height: 1.1;
  }

  span {
    color: var(--inc-muted);
    font-size: 0.58rem;
    font-weight: 700;
  }

  &--proposed strong {
    color: #b67812;
  }

  &--incubating strong {
    color: var(--inc-accent);
  }

  &--promoted strong {
    color: #1f7a56;
  }

  &--archived strong {
    color: #5b6b82;
  }
}

.inc-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.6rem;
  margin-bottom: 0.85rem;
  padding: 0.55rem 0.65rem;
  border: 1px solid var(--inc-line);
  border-radius: 0.7rem;
  background: color-mix(in srgb, var(--inc-soft) 28%, var(--color-background));
}

.inc-filter-rows {
  display: grid;
  gap: 0.4rem;
  min-width: 0;
}

.inc-filter-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
}

.inc-filter-label {
  color: var(--inc-muted);
  font-size: 0.56rem;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.inc-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.inc-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.3rem 0.48rem;
  border: 1px solid var(--inc-line);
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
    color: var(--inc-muted);
    background: color-mix(in srgb, var(--inc-line) 55%, transparent);
    font-size: 0.54rem;
  }

  &.is-active {
    color: #ffffff;
    border-color: var(--inc-accent-deep);
    background: linear-gradient(135deg, var(--inc-accent-deep) 0%, #7a7fe0 100%);

    span {
      color: var(--inc-accent-deep);
      background: #e4e5ff;
    }
  }
}

.inc-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
}

.inc-search {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.3rem 0.5rem;
  border: 1px solid var(--inc-line);
  border-radius: 0.45rem;
  color: var(--inc-muted);
  background: var(--color-background);
  font-size: 0.62rem;

  input {
    width: 12rem;
    max-width: 44vw;
    border: 0;
    outline: none;
    color: var(--color-text);
    background: transparent;
    font: inherit;
    font-size: 0.64rem;
  }
}

.inc-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.32rem;
  padding: 0.38rem 0.58rem;
  border: 1px solid var(--inc-line);
  border-radius: 0.45rem;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.65rem;
  font-weight: 700;
  cursor: pointer;

  &:hover:not(:disabled) {
    border-color: color-mix(in srgb, var(--inc-accent) 45%, var(--inc-line));
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.55;
  }

  &--primary {
    color: #ffffff;
    border-color: var(--inc-accent-deep);
    background: linear-gradient(135deg, var(--inc-accent-deep) 0%, #7a7fe0 100%);
    box-shadow: 0 0.15rem 0.45rem rgb(91 95 199 / 20%);
  }
}

.inc-notice {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin-bottom: 0.75rem;
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--inc-line);
  border-radius: 0.55rem;
  font-size: 0.66rem;
  line-height: 1.5;

  span {
    flex: 1;
    min-width: 0;
    overflow-wrap: anywhere;
  }

  &--success {
    color: #1f7a56;
    border-color: color-mix(in srgb, #1f7a56 32%, var(--inc-line));
    background: color-mix(in srgb, #1f7a56 8%, var(--color-background));
  }

  &--error {
    color: #b65b5b;
    border-color: color-mix(in srgb, #b65b5b 35%, var(--inc-line));
    background: color-mix(in srgb, #b65b5b 8%, var(--color-background));
  }

  &__close {
    display: inline-grid;
    place-items: center;
    flex: none;
    width: 1.35rem;
    height: 1.35rem;
    padding: 0;
    border: 0;
    border-radius: 0.35rem;
    color: inherit;
    background: transparent;
    cursor: pointer;

    &:hover {
      background: color-mix(in srgb, currentColor 12%, transparent);
    }
  }
}

.inc-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr));
  gap: 0.65rem;
}

.inc-card {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 0.38rem;
  padding: 0.7rem 0.75rem;
  border: 1px solid var(--inc-line);
  border-left: 3px solid var(--inc-line);
  border-radius: 0.65rem;
  color: var(--color-text);
  background: var(--color-background);
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s ease, box-shadow 0.15s ease, transform 0.15s ease;

  &:hover {
    border-color: color-mix(in srgb, var(--inc-accent) 35%, var(--inc-line));
    transform: translateY(-1px);
  }

  &.is-active {
    border-color: var(--inc-accent);
    box-shadow: 0 0 0 2px color-mix(in srgb, var(--inc-accent) 16%, transparent);
  }

  &.status--proposed {
    border-left-color: #e4a53c;
  }

  &.status--incubating {
    border-left-color: #5b5fc7;
  }

  &.status--promoted {
    border-left-color: #2d9b6c;
  }

  &.status--archived {
    border-left-color: #8a94a6;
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
    color: var(--inc-muted);
    font-size: 0.58rem;
    font-weight: 800;
  }

  &__dot {
    width: 0.38rem;
    height: 0.38rem;
    border-radius: 50%;
    background: currentColor;
  }

  &__category {
    padding: 0.12rem 0.36rem;
    border-radius: 999px;
    color: var(--inc-accent-deep);
    background: color-mix(in srgb, var(--inc-soft) 78%, var(--color-background));
    font-size: 0.54rem;
    font-weight: 700;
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

  &__meta {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
    margin-top: 0.05rem;
  }

  &__meta-item {
    display: inline-flex;
    align-items: center;
    gap: 0.22rem;
    padding: 0.1rem 0.32rem;
    border-radius: 0.35rem;
    color: var(--inc-muted);
    background: color-mix(in srgb, var(--inc-line) 42%, transparent);
    font-size: 0.54rem;
    overflow-wrap: anywhere;
  }

  &__time {
    color: var(--inc-muted);
    font-size: 0.54rem;
  }
}

.status--proposed .inc-card__status {
  color: #b67812;
}

.status--incubating .inc-card__status {
  color: var(--inc-accent);
}

.status--promoted .inc-card__status {
  color: #1f7a56;
}

.inc-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 16rem;
  padding: 1rem;
  border: 1px dashed var(--inc-line);
  border-radius: 0.8rem;
  color: var(--inc-muted);
  font-size: 0.72rem;
  text-align: center;

  i {
    color: var(--inc-accent);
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
    background: color-mix(in srgb, var(--inc-soft) 30%, var(--color-background));
  }
}

.inc-spinner {
  width: 1rem;
  height: 1rem;
  border: 2px solid color-mix(in srgb, var(--inc-accent) 20%, transparent);
  border-top-color: var(--inc-accent);
  border-radius: 50%;
  animation: inc-spin 0.8s linear infinite;
}

@keyframes inc-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 720px) {
  .inc-toolbar {
    align-items: stretch;
  }

  .inc-tools {
    width: 100%;
  }

  .inc-search {
    flex: 1;

    input {
      width: 100%;
      max-width: none;
    }
  }
}

@media (prefers-color-scheme: dark) {
  .inc-main {
    --inc-soft: #23264a;
    --inc-muted: #a3a8bd;
  }

  .inc-chip.is-active span {
    color: #1c1f45;
    background: #c8caff;
  }

  .inc-card__category {
    color: #d6d8ff;
    background: #262a55;
  }
}
</style>
