<template>
  <div class="kanban-page">
    <ReturnToPlanDashboardButton />

    <div v-if="store.loading && !store.contextReady" class="board-state">
      <span class="spinner" aria-hidden="true"></span>
      {{ $t('agile.modules.kanban.main.loading') }}
    </div>

    <div v-else-if="store.error && !store.contextReady" class="board-state board-state--error">
      <i class="fa-solid fa-plug-circle-xmark" aria-hidden="true"></i>
      <p>{{ store.error }}</p>
      <button type="button" class="button" @click="reload">
        {{ $t('agile.modules.kanban.common.retry') }}
      </button>
    </div>

    <!-- First-run initialization wizard -->
    <template v-else-if="!store.initialized">
      <section class="wizard">
        <header class="wizard__head">
          <p class="eyebrow">
            <span class="eyebrow__mark">AK</span>
            {{ $t('agile.modules.kanban.wizard.eyebrow') }}
          </p>
          <h1>{{ $t('agile.modules.kanban.wizard.title') }}</h1>
          <p>{{ $t('agile.modules.kanban.wizard.subtitle') }}</p>
        </header>

        <div class="wizard__section">
          <h2>{{ $t('agile.modules.kanban.wizard.board_title') }}</h2>
          <label class="field">
            <span>{{ $t('agile.modules.kanban.wizard.name') }} <em>*</em></span>
            <input
              v-model="store.wizardName"
              type="text"
              maxlength="120"
              :placeholder="$t('agile.modules.kanban.wizard.name_placeholder')"
            />
          </label>
          <label class="field">
            <span>{{ $t('agile.modules.kanban.wizard.description') }}</span>
            <textarea
              v-model="store.wizardDescription"
              rows="3"
              maxlength="4000"
              :placeholder="$t('agile.modules.kanban.wizard.description_placeholder')"
            ></textarea>
          </label>
        </div>

        <div class="wizard__section">
          <h2>{{ $t('agile.modules.kanban.wizard.scope_title') }}</h2>
          <p class="hint">{{ $t('agile.modules.kanban.wizard.scope_hint') }}</p>
          <div class="scope-grid">
            <button
              v-for="scope in store.options?.scope_types || []"
              :key="scope.key"
              type="button"
              class="scope-card"
              :class="{ 'is-active': store.wizardScopeType === scope.key }"
              @click="store.setWizardScopeType(scope.key)"
            >
              <strong>{{ $t(`agile.modules.kanban.scope_types.${scope.key}`) }}</strong>
              <span>{{ $t(`agile.modules.kanban.scope_descriptions.${scope.key}`) }}</span>
            </button>
          </div>

          <div class="scope-targets">
            <label
              v-if="store.wizardScopeType === 'feature' || store.wizardScopeType === 'module_subtype'"
              class="field"
            >
              <span>{{ $t('agile.modules.kanban.wizard.select_feature') }}</span>
              <select
                :value="store.wizardScopeFeature"
                @change="onWizardScopeFeatureChange"
              >
                <option v-for="feature in store.features" :key="feature.key" :value="feature.key">
                  {{ feature.key }}
                </option>
              </select>
            </label>
            <label
              v-if="store.wizardScopeType === 'module_subtype'"
              class="field"
            >
              <span>{{ $t('agile.modules.kanban.wizard.select_module_subtype') }}</span>
              <select v-model="store.wizardScopeSubtype">
                <option
                  v-for="subtype in store.wizardModuleSubtypeOptions"
                  :key="subtype"
                  :value="subtype"
                >
                  {{ subtype }}
                </option>
              </select>
            </label>
            <label
              v-if="store.wizardScopeType === 'card_type' || store.wizardScopeType === 'card_subtype'"
              class="field"
            >
              <span>{{ $t('agile.modules.kanban.wizard.select_card_type') }}</span>
              <select
                :value="store.wizardScopeFeature"
                @change="onWizardScopeFeatureChange"
              >
                <option v-for="cardType in store.cardTypes" :key="cardType.key" :value="cardType.key">
                  {{ cardType.key }}
                </option>
              </select>
            </label>
            <label
              v-if="store.wizardScopeType === 'card_subtype'"
              class="field"
            >
              <span>{{ $t('agile.modules.kanban.wizard.select_card_subtype') }}</span>
              <select v-model="store.wizardScopeSubtype">
                <option
                  v-for="subtype in store.wizardCardSubtypeOptions"
                  :key="subtype"
                  :value="subtype"
                >
                  {{ subtype }}
                </option>
              </select>
            </label>
          </div>
          <p class="warning">
            <i class="fa-solid fa-lock" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.wizard.scope_immutable') }}
          </p>
        </div>

        <div class="wizard__section">
          <div class="section-head">
            <div>
              <h2>{{ $t('agile.modules.kanban.wizard.ai_title') }}</h2>
              <p class="hint">{{ $t('agile.modules.kanban.wizard.ai_hint') }}</p>
            </div>
            <button type="button" class="button button--ghost" @click="store.addWizardAgent()">
              <i class="fa-solid fa-plus" aria-hidden="true"></i>
              {{ $t('agile.modules.kanban.wizard.add_ai') }}
            </button>
          </div>
          <p v-if="!store.wizardAgents.length" class="empty-note">
            {{ $t('agile.modules.kanban.wizard.no_ai') }}
          </p>
          <div v-else class="agent-list">
            <KanbanAgentEditor
              v-for="(agent, index) in store.wizardAgents"
              :key="index"
              :model-value="agent"
              :providers="wizardProviders"
              :trigger-modes="store.options?.trigger_modes || []"
              :instance-types="store.options?.instance_types || []"
              removable
              @update:model-value="store.updateWizardAgent(index, $event)"
              @remove="store.removeWizardAgent(index)"
            />
          </div>
        </div>

        <div v-if="store.wizardError || store.error" class="alert alert--error" role="alert">
          <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
          <span>{{ store.wizardError || store.error }}</span>
        </div>

        <div class="wizard__actions">
          <button
            type="button"
            class="button button--primary button--large"
            :disabled="store.wizardSaving"
            @click="finishWizard"
          >
            <i class="fa-solid" :class="store.wizardSaving ? 'fa-spinner fa-spin' : 'fa-check'" aria-hidden="true"></i>
            {{ store.wizardSaving
              ? $t('agile.modules.kanban.wizard.confirming')
              : $t('agile.modules.kanban.wizard.confirm') }}
          </button>
          <p class="hint">{{ $t('agile.modules.kanban.wizard.confirm_hint') }}</p>
        </div>
      </section>
    </template>

    <!-- Normal board -->
    <template v-else>
      <header class="hero">
        <div class="hero__copy">
          <p class="eyebrow">
            <span class="eyebrow__mark">AK</span>
            {{ $t('agile.modules.kanban.main.eyebrow') }}
          </p>
          <h1>{{ store.board?.name || $t('agile.modules.kanban.main.title') }}</h1>
          <p>{{ store.board?.description || $t('agile.modules.kanban.main.subtitle') }}</p>
          <div class="hero__badges">
            <span class="hero__badge">
              <i class="fa-solid fa-crosshairs" aria-hidden="true"></i>
              {{ store.scope?.display || $t('agile.modules.kanban.scope_types.generic') }}
            </span>
            <span class="hero__badge">
              <i class="fa-solid fa-robot" aria-hidden="true"></i>
              {{ $t('agile.modules.kanban.main.ai_count', { count: store.enabledAgents.length }) }}
            </span>
          </div>
        </div>
        <div class="hero__stats">
          <div class="stat">
            <strong>{{ store.summary?.total ?? 0 }}</strong>
            <span>{{ $t('agile.modules.kanban.main.stats.total') }}</span>
          </div>
          <div class="stat">
            <strong>{{ store.summary?.by_waiting.agent ?? 0 }}</strong>
            <span>{{ $t('agile.modules.kanban.main.stats.needs_agent') }}</span>
          </div>
          <div class="stat">
            <strong>{{ store.summary?.by_waiting.human ?? 0 }}</strong>
            <span>{{ $t('agile.modules.kanban.main.stats.needs_human') }}</span>
          </div>
          <div class="stat">
            <strong>{{ store.summary?.ai_ideas ?? 0 }}</strong>
            <span>{{ $t('agile.modules.kanban.main.stats.ai_ideas') }}</span>
          </div>
        </div>
      </header>

      <section class="toolbar" :aria-busy="store.loading">
        <div class="filter-row" role="group" :aria-label="$t('agile.modules.kanban.main.filters.label')">
          <button
            v-for="option in filterOptions"
            :key="option.key"
            type="button"
            class="filter-chip"
            :class="{ 'is-active': store.filter === option.key }"
            @click="store.updateFilter(option.key)"
          >
            {{ $t(option.labelKey) }}
            <span>{{ store.filterCounts[option.key] }}</span>
          </button>
        </div>

        <div class="toolbar__tools">
          <label class="search-box">
            <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
            <input
              v-model="searchQuery"
              type="search"
              :placeholder="$t('agile.modules.kanban.main.search_placeholder')"
              :aria-label="$t('agile.modules.kanban.main.search_placeholder')"
            />
          </label>

          <button
            type="button"
            class="icon-button"
            :title="$t('agile.modules.kanban.main.refresh')"
            :aria-label="$t('agile.modules.kanban.main.refresh')"
            @click="store.refresh()"
          >
            <i class="fa-solid fa-rotate-right" aria-hidden="true"></i>
          </button>

          <button type="button" class="button button--ghost" @click="store.startSettings()">
            <i class="fa-solid fa-sliders" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.main.settings') }}
          </button>

          <button
            type="button"
            class="button button--ghost"
            :disabled="!store.selectedIds.length"
            @click="store.startTransfer()"
          >
            <i class="fa-solid fa-right-left" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.main.batch_transfer') }}
            <span v-if="store.selectedIds.length">({{ store.selectedIds.length }})</span>
          </button>

          <button type="button" class="button button--primary" @click="store.startNew()">
            <i class="fa-solid fa-plus" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.main.new') }}
          </button>
        </div>
      </section>

      <div v-if="store.error" class="alert alert--error" role="alert">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <span>{{ store.error }}</span>
        <button type="button" class="text-button" @click="store.refresh()">
          {{ $t('agile.modules.kanban.common.retry') }}
        </button>
      </div>

      <div v-if="!store.filteredItems.length" class="empty-board">
        <i class="fa-regular fa-square-plus" aria-hidden="true"></i>
        <h2>
          {{ store.items.length
            ? $t('agile.modules.kanban.main.empty_filter')
            : $t('agile.modules.kanban.main.empty_board') }}
        </h2>
        <p>
          {{ store.items.length
            ? $t('agile.modules.kanban.main.empty_filter_hint')
            : $t('agile.modules.kanban.main.empty_board_hint') }}
        </p>
        <button type="button" class="button button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('agile.modules.kanban.main.new') }}
        </button>
      </div>

      <div v-else class="board-scroll">
        <div class="board-columns">
          <section
            v-for="laneView in store.boardLanes"
            :key="laneView.lane.key"
            class="lane"
            :class="{
              'is-drop-target': dragOverLane === laneView.lane.key,
              [`lane--${laneView.lane.key}`]: true,
            }"
            @dragover.prevent="handleDragOver(laneView.lane.key)"
            @dragleave="handleDragLeave($event, laneView.lane.key)"
            @drop.prevent="handleDrop($event, laneView.lane.key)"
          >
            <header class="lane__head">
              <div>
                <h2>{{ $t(`agile.modules.kanban.main.lanes.${laneView.lane.key}`) }}</h2>
                <p>{{ $t(`agile.modules.kanban.main.lane_hints.${laneView.lane.key}`) }}</p>
              </div>
              <span class="lane__count">{{ laneView.items.length }}</span>
            </header>

            <div class="lane__body">
              <article
                v-for="item in laneView.items"
                :key="item.item_id"
                class="card"
                :class="[
                  `card--${item.kind}`,
                  `priority--${item.priority}`,
                  { 'is-selected': store.selectedIds.includes(item.item_id) },
                ]"
                draggable="true"
                tabindex="0"
                role="button"
                :aria-label="item.title"
                @dragstart="handleDragStart($event, item)"
                @dragend="handleDragEnd"
                @click="handleCardClick(item)"
                @keydown.enter.prevent="handleCardClick(item)"
                @keydown.space.prevent="handleCardClick(item)"
              >
                <div class="card__top">
                  <label class="card__select" @click.stop>
                    <input
                      :checked="store.selectedIds.includes(item.item_id)"
                      type="checkbox"
                      :aria-label="$t('agile.modules.kanban.main.select_item')"
                      @change="store.toggleSelected(item.item_id)"
                    />
                  </label>
                  <span class="kind-badge">{{ $t(`agile.modules.kanban.main.kinds.${item.kind}`) }}</span>
                  <span class="priority-badge">{{ $t(`agile.modules.kanban.main.priorities.${item.priority}`) }}</span>
                </div>

                <h3>{{ item.title }}</h3>
                <p v-if="item.body" class="card__body">{{ item.body }}</p>

                <div v-if="item.tags" class="card__tags">
                  <span v-for="tag in tagsOf(item.tags)" :key="tag">{{ tag }}</span>
                </div>

                <div v-if="item.source_board_kind" class="card__source">
                  <i class="fa-solid fa-right-left" aria-hidden="true"></i>
                  {{ $t('agile.modules.kanban.main.source_from', {
                    name: item.source_board_name || item.source_board_kind,
                  }) }}
                </div>

                <div class="card__meta">
                  <span class="author-badge" :class="{ 'is-agent': item.author !== 'human' }">
                    <i
                      class="fa-solid"
                      :class="item.author === 'human' ? 'fa-user' : 'fa-microchip'"
                      aria-hidden="true"
                    ></i>
                    {{ authorName(item.author) }}
                  </span>
                  <span v-if="item.assigned_agent" class="meta-item">
                    <i class="fa-solid fa-user-gear" aria-hidden="true"></i>
                    {{ authorName(item.assigned_agent) }}
                  </span>
                  <span class="meta-item">
                    <i class="fa-regular fa-message" aria-hidden="true"></i>
                    {{ item.comment_count }}
                  </span>
                  <span class="meta-item">{{ formatTime(item.updated_at) }}</span>
                </div>

                <div v-if="item.waiting_on !== 'none'" class="waiting-badge" :class="`waiting--${item.waiting_on}`">
                  <i class="fa-solid fa-circle-dot" aria-hidden="true"></i>
                  {{ $t(`agile.modules.kanban.main.waiting.${item.waiting_on}`) }}
                </div>
              </article>

              <div v-if="!laneView.items.length" class="lane__empty">
                {{ $t('agile.modules.kanban.main.lane_empty') }}
              </div>
            </div>
          </section>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onActivated, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'
import { useKanbanStore } from '@/features/agile/modules/kanban/stores/kanbanStore.ts'
import type {
  KanbanFilter,
  KanbanItem,
  KanbanStatus,
} from '@/features/agile/modules/kanban/definitions/kanbanTypes.ts'
import {
  authorLabel,
  formatKanbanTime,
  parseKanbanTags,
} from '@/features/agile/modules/kanban/utils/kanbanFormat.ts'
import KanbanAgentEditor from '@/features/agile/modules/kanban/components/KanbanAgentEditor.vue'
import ReturnToPlanDashboardButton from '@/features/planManage/modules/_type/ui/ReturnToPlanDashboardButton.vue'

const panelStore = usePanelStore()
const store = useKanbanStore()
const { t } = useI18n()

const filterOptions: Array<{ key: KanbanFilter; labelKey: string }> = [
  { key: 'all', labelKey: 'agile.modules.kanban.main.filters.all' },
  { key: 'agent', labelKey: 'agile.modules.kanban.main.filters.agent' },
  { key: 'human', labelKey: 'agile.modules.kanban.main.filters.human' },
  { key: 'ai_ideas', labelKey: 'agile.modules.kanban.main.filters.ai_ideas' },
]

const searchQuery = computed({
  get: () => store.searchQuery,
  set: (value: string) => store.updateSearch(value),
})

const wizardProviders = computed(() => {
  const providers: Array<{ name: string; display_name?: string; versions: string[] }> =
    (store.options?.providers || []).map((item) => ({
      name: item.name,
      display_name: item.display_name,
      versions: item.versions || [],
    }))
  for (const agent of store.wizardAgents) {
    if (agent.provider && !providers.some((item) => item.name === agent.provider)) {
      providers.push({ name: agent.provider, display_name: agent.provider, versions: [] })
    }
  }
  return providers
})

const draggingId = ref<number | null>(null)
const dragOverLane = ref<KanbanStatus | null>(null)
const suppressClick = ref(false)

function getContext() {
  const planId = Number.parseInt(panelStore.activePanel.split('_')[1])
  const moduleId = Number.parseInt(panelStore.activeModuleId)
  return { planId, moduleId }
}

async function load() {
  const { planId, moduleId } = getContext()
  store.setContext(planId, moduleId)
  await store.initialize()
}

async function reload() {
  const { planId, moduleId } = getContext()
  store.setContext(planId, moduleId)
  await store.initialize(true)
}

function formatTime(value: string): string {
  return formatKanbanTime(value)
}

function tagsOf(tags: string): string[] {
  return parseKanbanTags(tags)
}

function authorName(author: string): string {
  return authorLabel(author, t, store.aiAgents)
}

function finishWizard() {
  void store.submitWizard()
}

function onWizardScopeFeatureChange(event: Event) {
  const target = event.target as HTMLSelectElement | null
  if (target) store.setWizardScopeFeature(target.value)
}

function handleDragStart(event: DragEvent, item: KanbanItem) {
  draggingId.value = item.item_id
  suppressClick.value = true
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', String(item.item_id))
  }
}

function handleDragEnd() {
  draggingId.value = null
  dragOverLane.value = null
  window.setTimeout(() => {
    suppressClick.value = false
  }, 80)
}

function handleDragOver(laneKey: KanbanStatus) {
  if (draggingId.value !== null) {
    dragOverLane.value = laneKey
  }
}

function handleDragLeave(event: DragEvent, laneKey: KanbanStatus) {
  const current = event.currentTarget as HTMLElement | null
  const related = event.relatedTarget as Node | null
  if (current && related && current.contains(related)) return
  if (dragOverLane.value === laneKey) dragOverLane.value = null
}

async function handleDrop(event: DragEvent, laneKey: KanbanStatus) {
  const rawId = event.dataTransfer?.getData('text/plain')
  const itemId = rawId ? Number(rawId) : draggingId.value
  draggingId.value = null
  dragOverLane.value = null
  if (!itemId || Number.isNaN(itemId)) return
  await store.moveItem(itemId, laneKey)
}

function handleCardClick(item: KanbanItem) {
  if (suppressClick.value) return
  void store.selectItem(item.item_id)
}

onMounted(load)
onActivated(load)
</script>

<style scoped lang="scss">
.kanban-page {
  --kanban-accent: #5b5bd6;
  --kanban-accent-deep: #2b2b7a;
  --kanban-muted: #64708a;
  --kanban-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --kanban-panel: color-mix(in srgb, var(--color-background-soft) 94%, #eeeefc);

  width: min(100%, 1560px);
  margin: 0 auto;
  padding: clamp(1rem, 2vw, 1.7rem);
  color: var(--color-text);
}

.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  margin: 0 0 0.55rem;
  color: var(--kanban-accent);
  font-size: 0.66rem;
  font-weight: 800;
  letter-spacing: 0.14em;
  text-transform: uppercase;

  &__mark {
    display: inline-grid;
    place-items: center;
    width: 1.55rem;
    height: 1.55rem;
    border: 1px solid color-mix(in srgb, var(--kanban-accent) 35%, transparent);
    border-radius: 0.45rem;
    color: var(--kanban-accent-deep);
    background: color-mix(in srgb, var(--kanban-accent) 8%, transparent);
    font-size: 0.6rem;
    letter-spacing: 0.02em;
  }
}

/* Wizard */
.wizard {
  display: grid;
  gap: 1rem;
  padding: clamp(1rem, 2vw, 1.6rem);
  border: 1px solid var(--kanban-line);
  border-radius: 1rem;
  background: var(--kanban-panel);
  box-shadow: 0 12px 32px rgb(20 30 60 / 7%);

  &__head {
    h1 {
      margin: 0;
      color: var(--color-heading);
      font-size: clamp(1.3rem, 2.5vw, 1.9rem);
      letter-spacing: -0.03em;
    }

    > p:last-child {
      max-width: 70ch;
      margin: 0.5rem 0 0;
      color: var(--kanban-muted);
      font-size: 0.8rem;
      line-height: 1.65;
    }
  }

  &__section {
    display: grid;
    gap: 0.65rem;
    padding-top: 0.9rem;
    border-top: 1px solid var(--kanban-line);

    h2 {
      margin: 0;
      color: var(--color-heading);
      font-size: 0.92rem;
    }
  }

  &__actions {
    display: grid;
    gap: 0.45rem;
    padding-top: 0.9rem;
    border-top: 1px solid var(--kanban-line);
    justify-items: start;
  }
}

.section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.hint {
  margin: 0;
  color: var(--kanban-muted);
  font-size: 0.7rem;
  line-height: 1.55;
}

.warning {
  display: flex;
  align-items: flex-start;
  gap: 0.4rem;
  margin: 0;
  padding: 0.5rem 0.6rem;
  border: 1px solid rgb(212 154 50 / 30%);
  border-radius: 0.5rem;
  color: #8b5a0a;
  background: rgb(212 154 50 / 9%);
  font-size: 0.68rem;
  line-height: 1.5;
}

.scope-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 0.55rem;
}

.scope-card {
  display: grid;
  gap: 0.3rem;
  padding: 0.65rem;
  border: 1px solid var(--kanban-line);
  border-radius: 0.65rem;
  color: var(--color-text);
  background: var(--color-background);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.16s ease, box-shadow 0.16s ease, background 0.16s ease;

  strong {
    color: var(--color-heading);
    font-size: 0.76rem;
  }

  span {
    color: var(--kanban-muted);
    font-size: 0.63rem;
    line-height: 1.45;
  }

  &:hover {
    border-color: color-mix(in srgb, var(--kanban-accent) 40%, var(--kanban-line));
  }

  &.is-active {
    border-color: var(--kanban-accent);
    background: color-mix(in srgb, #e5e5fc 68%, var(--color-background));
    box-shadow: 0 0 0 3px rgb(91 91 214 / 12%);

    strong {
      color: var(--kanban-accent-deep);
    }
  }
}

.scope-targets {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 0.6rem;
}

.empty-note {
  margin: 0;
  padding: 0.7rem;
  border: 1px dashed var(--kanban-line);
  border-radius: 0.55rem;
  color: var(--kanban-muted);
  font-size: 0.7rem;
}

.agent-list {
  display: grid;
  gap: 0.65rem;
}

.field {
  display: grid;
  gap: 0.3rem;
  min-width: 0;
  color: var(--kanban-muted);
  font-size: 0.67rem;

  > span {
    color: var(--color-heading);
    font-weight: 700;

    em {
      color: #c75a5a;
      font-style: normal;
    }
  }

  input,
  select,
  textarea {
    width: 100%;
    min-width: 0;
    padding: 0.45rem 0.5rem;
    border: 1px solid var(--kanban-line);
    border-radius: 0.45rem;
    outline: none;
    color: var(--color-text);
    background: var(--color-background);
    font: inherit;
    font-size: 0.7rem;
    line-height: 1.5;
    box-sizing: border-box;

    &:focus {
      border-color: var(--kanban-accent);
      box-shadow: 0 0 0 3px rgb(91 91 214 / 12%);
    }
  }

  textarea {
    resize: vertical;
  }
}

/* Board */
.hero {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.25rem;
  margin-bottom: 0.85rem;
  padding: clamp(1rem, 2.2vw, 1.55rem);
  border-radius: 1.1rem;
  color: #f2f4ff;
  background:
    radial-gradient(circle at 86% 18%, rgb(131 170 255 / 28%), transparent 26%),
    radial-gradient(circle at 8% 116%, rgb(147 92 214 / 32%), transparent 36%),
    linear-gradient(124deg, #151b38 0%, #26265c 48%, #3d3f8f 100%);
  box-shadow: 0 16px 44px rgb(12 20 48 / 17%);

  &__copy {
    h1 {
      max-width: 24ch;
      margin: 0;
      color: #ffffff;
      font-size: clamp(1.45rem, 2.8vw, 2.15rem);
      line-height: 1.2;
      letter-spacing: -0.035em;
    }

    > p:nth-of-type(2) {
      max-width: 60ch;
      margin: 0.55rem 0 0;
      color: rgb(224 231 255 / 76%);
      font-size: 0.82rem;
      line-height: 1.65;
    }

    .eyebrow {
      color: #b5c4ff;
    }

    .eyebrow__mark {
      color: #eef2ff;
      border-color: rgb(198 212 255 / 35%);
      background: rgb(255 255 255 / 8%);
    }
  }

  &__badges {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-top: 0.65rem;
  }

  &__badge {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.22rem 0.5rem;
    border: 1px solid rgb(210 220 255 / 22%);
    border-radius: 999px;
    color: #dbe3ff;
    background: rgb(6 10 28 / 22%);
    font-size: 0.6rem;
  }

  &__stats {
    display: flex;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 0.75rem;
  }
}

.stat {
  min-width: 3.1rem;
  padding-left: 0.65rem;
  border-left: 1px solid rgb(255 255 255 / 18%);

  strong {
    display: block;
    color: #ffffff;
    font-size: 1.2rem;
    line-height: 1.1;
  }

  span {
    display: block;
    margin-top: 0.25rem;
    color: rgb(222 230 255 / 68%);
    font-size: 0.63rem;
  }
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.85rem;
  padding: 0.6rem 0.65rem;
  border: 1px solid var(--kanban-line);
  border-radius: 0.85rem;
  background: var(--kanban-panel);
  box-shadow: 0 8px 22px rgb(30 30 80 / 5%);

  &__tools {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.45rem;
  }
}

.filter-row {
  display: flex;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.4rem 0.6rem;
  border: 1px solid transparent;
  border-radius: 999px;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.7rem;
  cursor: pointer;

  span {
    min-width: 1.1rem;
    padding: 0.05rem 0.28rem;
    border-radius: 999px;
    color: var(--kanban-accent-deep);
    background: color-mix(in srgb, #dcdcff 68%, transparent);
    font-size: 0.6rem;
    font-weight: 700;
    text-align: center;
  }

  &:hover {
    background: color-mix(in srgb, var(--color-background-mute) 65%, transparent);
  }

  &.is-active {
    border-color: color-mix(in srgb, var(--kanban-accent) 35%, var(--kanban-line));
    background: color-mix(in srgb, #e2e2ff 62%, var(--color-background-soft));
    color: var(--kanban-accent-deep);
    font-weight: 700;
  }
}

.search-box {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  min-width: 11rem;
  padding: 0.42rem 0.55rem;
  border: 1px solid var(--kanban-line);
  border-radius: 0.55rem;
  color: var(--kanban-muted);
  background: var(--color-background);

  i {
    color: var(--kanban-accent);
    font-size: 0.72rem;
  }

  input {
    width: 100%;
    min-width: 0;
    border: 0;
    outline: 0;
    background: transparent;
    color: var(--color-text);
    font: inherit;
    font-size: 0.72rem;
  }
}

.icon-button {
  display: inline-grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border: 1px solid var(--kanban-line);
  border-radius: 0.55rem;
  color: var(--kanban-accent-deep);
  background: transparent;
  cursor: pointer;

  &:hover {
    background: color-mix(in srgb, var(--kanban-accent) 10%, transparent);
  }
}

.button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
  padding: 0.48rem 0.72rem;
  border: 1px solid var(--kanban-line);
  border-radius: 0.55rem;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.72rem;
  font-weight: 700;
  cursor: pointer;
  transition: transform 0.16s ease, background 0.16s ease;

  &:hover:not(:disabled) {
    transform: translateY(-1px);
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.5;
  }

  &--primary {
    color: #ffffff;
    border-color: #4b4bc4;
    background: linear-gradient(135deg, #4040a8 0%, #6a5cd6 100%);
    box-shadow: 0 7px 16px rgb(72 72 190 / 22%);
  }

  &--ghost {
    color: var(--color-text);
  }

  &--large {
    padding: 0.62rem 1rem;
    font-size: 0.78rem;
  }
}

.alert {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  margin-bottom: 0.8rem;
  padding: 0.55rem 0.65rem;
  border: 1px solid rgb(185 81 81 / 22%);
  border-radius: 0.55rem;
  color: #a13f3f;
  background: rgb(185 81 81 / 8%);
  font-size: 0.75rem;
}

.text-button {
  margin-left: auto;
  padding: 0.2rem 0.45rem;
  border: 1px solid currentColor;
  border-radius: 0.35rem;
  color: inherit;
  background: transparent;
  font-size: 0.66rem;
  cursor: pointer;
}

.board-state,
.empty-board {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 18rem;
  padding: 2rem;
  border: 1px dashed var(--kanban-line);
  border-radius: 0.9rem;
  color: var(--kanban-muted);
  text-align: center;
  background: color-mix(in srgb, var(--kanban-panel) 55%, transparent);

  &--error {
    color: #b65b5b;
  }

  i {
    color: var(--kanban-accent);
    font-size: 1.6rem;
  }

  h2 {
    margin: 0.2rem 0 0;
    color: var(--color-heading);
    font-size: 1.05rem;
  }

  p {
    max-width: 52ch;
    margin: 0;
    font-size: 0.8rem;
    line-height: 1.65;
  }
}

.board-scroll {
  overflow-x: auto;
  padding-bottom: 0.35rem;
}

.board-columns {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(260px, 1fr);
  gap: 0.7rem;
  align-items: start;
}

.lane {
  min-width: 0;
  border: 1px solid var(--kanban-line);
  border-radius: 0.85rem;
  background: var(--kanban-panel);
  box-shadow: 0 8px 22px rgb(30 30 80 / 4%);
  transition: border-color 0.16s ease, box-shadow 0.16s ease, background 0.16s ease;

  &.is-drop-target {
    border-color: color-mix(in srgb, var(--kanban-accent) 55%, var(--kanban-line));
    background: color-mix(in srgb, #e2e2ff 30%, var(--kanban-panel));
    box-shadow: 0 0 0 3px rgb(91 91 214 / 10%);
  }

  &__head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.5rem;
    padding: 0.75rem 0.75rem 0.55rem;
    border-bottom: 1px solid var(--kanban-line);

    h2 {
      margin: 0;
      color: var(--color-heading);
      font-size: 0.82rem;
    }

    p {
      margin: 0.2rem 0 0;
      color: var(--kanban-muted);
      font-size: 0.61rem;
      line-height: 1.4;
    }
  }

  &__count {
    display: inline-grid;
    place-items: center;
    min-width: 1.35rem;
    height: 1.35rem;
    border-radius: 999px;
    color: var(--kanban-accent-deep);
    background: color-mix(in srgb, #dcdcff 72%, transparent);
    font-size: 0.65rem;
    font-weight: 800;
  }

  &__body {
    display: grid;
    gap: 0.55rem;
    max-height: 63vh;
    padding: 0.65rem;
    overflow-y: auto;
  }

  &__empty {
    display: grid;
    place-items: center;
    min-height: 5.5rem;
    padding: 0.75rem;
    border: 1px dashed var(--kanban-line);
    border-radius: 0.6rem;
    color: var(--kanban-muted);
    font-size: 0.68rem;
    text-align: center;
    opacity: 0.76;
  }
}

.card {
  position: relative;
  padding: 0.7rem;
  border: 1px solid var(--kanban-line);
  border-left: 3px solid #8b94b8;
  border-radius: 0.65rem;
  background: var(--color-background);
  cursor: grab;
  box-shadow: 0 3px 10px rgb(30 30 80 / 4%);
  transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;

  &:hover {
    transform: translateY(-1px);
    border-color: color-mix(in srgb, var(--kanban-accent) 30%, var(--kanban-line));
    box-shadow: 0 8px 18px rgb(30 30 80 / 8%);
  }

  &.is-selected {
    box-shadow: 0 0 0 2px rgb(91 91 214 / 28%);
    border-color: var(--kanban-accent);
  }

  &:active {
    cursor: grabbing;
  }

  &--request {
    border-left-color: #2e7bbf;
  }

  &--idea {
    border-left-color: #d49a32;
  }

  &--task {
    border-left-color: #168c87;
  }

  &--question {
    border-left-color: #7e62b6;
  }

  &--note {
    border-left-color: #91a0ac;
  }

  h3 {
    margin: 0.45rem 0 0;
    color: var(--color-heading);
    font-size: 0.79rem;
    line-height: 1.4;
    font-weight: 700;
  }

  &__top {
    display: flex;
    align-items: center;
    gap: 0.35rem;
  }

  &__select {
    display: inline-flex;
    align-items: center;
    margin-right: auto;

    input {
      accent-color: #5b5bd6;
      cursor: pointer;
    }
  }

  &__body {
    display: -webkit-box;
    margin: 0.35rem 0 0;
    overflow: hidden;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    color: var(--color-text);
    opacity: 0.72;
    font-size: 0.68rem;
    line-height: 1.55;
    white-space: pre-line;
  }

  &__tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
    margin-top: 0.45rem;

    span {
      padding: 0.12rem 0.34rem;
      border-radius: 0.3rem;
      color: var(--kanban-accent-deep);
      background: color-mix(in srgb, #dcdcff 68%, transparent);
      font-size: 0.56rem;
    }
  }

  &__source {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    margin-top: 0.45rem;
    padding: 0.15rem 0.4rem;
    border-radius: 0.35rem;
    color: #7a5710;
    background: rgb(212 154 50 / 12%);
    font-size: 0.58rem;
  }

  &__meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.35rem 0.5rem;
    margin-top: 0.55rem;
    color: var(--kanban-muted);
    font-size: 0.58rem;
  }
}

.kind-badge,
.priority-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.16rem 0.38rem;
  border-radius: 0.3rem;
  font-size: 0.56rem;
  font-weight: 800;
  letter-spacing: 0.02em;
}

.kind-badge {
  color: var(--kanban-accent-deep);
  background: color-mix(in srgb, #dcdcff 72%, transparent);
}

.priority-badge {
  color: var(--kanban-muted);
  background: color-mix(in srgb, var(--color-background-mute) 75%, transparent);
}

.priority--high .priority-badge,
.priority--urgent .priority-badge {
  color: #9b5d08;
  background: rgb(225 162 59 / 16%);
}

.author-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  color: var(--kanban-muted);

  &.is-agent {
    color: #9b5d08;
    font-weight: 700;
  }
}

.meta-item {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
}

.waiting-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  margin-top: 0.55rem;
  padding: 0.18rem 0.4rem;
  border-radius: 999px;
  font-size: 0.57rem;
  font-weight: 700;

  &--agent {
    color: #96570b;
    background: rgb(221 159 57 / 14%);
  }

  &--human {
    color: #1b6a91;
    background: rgb(58 143 193 / 12%);
  }
}

.spinner {
  width: 0.9rem;
  height: 0.9rem;
  border: 2px solid color-mix(in srgb, var(--kanban-accent) 25%, transparent);
  border-top-color: var(--kanban-accent);
  border-radius: 50%;
  animation: kanban-spin 0.8s linear infinite;
}

@keyframes kanban-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 900px) {
  .toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .toolbar__tools {
    width: 100%;
  }

  .search-box {
    flex: 1 1 100%;
  }

  .lane__body {
    max-height: none;
  }
}
</style>
