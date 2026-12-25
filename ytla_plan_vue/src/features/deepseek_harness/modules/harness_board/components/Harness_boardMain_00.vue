<template>
  <div class="board-page">
    <ReturnToPlanDashboardButton />
    <header class="hero">
      <div class="hero__copy">
        <p class="hero__eyebrow">
          <span class="hero__mark">HB</span>
          {{ $t('deepseek_harness.modules.harness_board.main.eyebrow') }}
        </p>
        <h1>{{ $t('deepseek_harness.modules.harness_board.main.title') }}</h1>
        <p>{{ $t('deepseek_harness.modules.harness_board.main.subtitle') }}</p>
      </div>

      <div class="hero__stats">
        <div class="stat">
          <strong>{{ store.summary?.total ?? 0 }}</strong>
          <span>{{ $t('deepseek_harness.modules.harness_board.main.stats.total') }}</span>
        </div>
        <div class="stat">
          <strong>{{ store.summary?.by_waiting.agent ?? 0 }}</strong>
          <span>{{ $t('deepseek_harness.modules.harness_board.main.stats.needs_agent') }}</span>
        </div>
        <div class="stat">
          <strong>{{ store.summary?.by_waiting.human ?? 0 }}</strong>
          <span>{{ $t('deepseek_harness.modules.harness_board.main.stats.needs_human') }}</span>
        </div>
        <div class="stat">
          <strong>{{ store.summary?.deepseek_ideas ?? 0 }}</strong>
          <span>{{ $t('deepseek_harness.modules.harness_board.main.stats.ideas') }}</span>
        </div>
        <span class="global-badge">
          <i class="fa-solid fa-database" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.main.global_db') }}
        </span>
      </div>
    </header>

    <section class="toolbar" :aria-busy="store.loading">
      <div class="filter-row" role="group" :aria-label="$t('deepseek_harness.modules.harness_board.main.filters.label')">
        <button
          v-for="option in filterOptions"
          :key="option.key"
          type="button"
          class="filter-chip"
          :class="{ 'is-active': store.filter === option.key }"
          @click="store.updateFilter(option.key)"
        >
          {{ $t(option.labelKey) }}
          <span>{{ filterCounts[option.key] }}</span>
        </button>
      </div>

      <div class="toolbar__tools">
        <label class="search-box">
          <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
          <input
            v-model="searchQuery"
            type="search"
            :placeholder="$t('deepseek_harness.modules.harness_board.main.search_placeholder')"
            :aria-label="$t('deepseek_harness.modules.harness_board.main.search_placeholder')"
          />
        </label>

        <button
          type="button"
          class="icon-button"
          :title="$t('deepseek_harness.modules.harness_board.main.refresh')"
          :aria-label="$t('deepseek_harness.modules.harness_board.main.refresh')"
          @click="store.refresh()"
        >
          <i class="fa-solid fa-rotate-right" aria-hidden="true"></i>
        </button>

        <button type="button" class="button button--ghost" @click="store.startProtocol()">
          <i class="fa-solid fa-robot" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.main.protocol') }}
        </button>

        <button type="button" class="button button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.main.new') }}
        </button>
      </div>
    </section>

    <div v-if="store.error" class="alert alert--error" role="alert">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <span>{{ store.error }}</span>
      <button type="button" class="text-button" @click="store.refresh()">
        {{ $t('deepseek_harness.modules.harness_board.common.retry') }}
      </button>
    </div>

    <div v-if="store.loading && !store.initialized" class="board-state">
      <span class="spinner" aria-hidden="true"></span>
      {{ $t('deepseek_harness.modules.harness_board.main.loading') }}
    </div>

    <div v-else-if="!store.initialized" class="board-state board-state--error">
      <i class="fa-solid fa-plug-circle-xmark" aria-hidden="true"></i>
      <p>{{ $t('deepseek_harness.modules.harness_board.main.load_error') }}</p>
      <button type="button" class="text-button" @click="store.refresh()">
        {{ $t('deepseek_harness.modules.harness_board.common.retry') }}
      </button>
    </div>

    <div v-else-if="!store.filteredItems.length" class="empty-board">
      <i class="fa-regular fa-square-plus" aria-hidden="true"></i>
      <h2>
        {{ store.items.length
          ? $t('deepseek_harness.modules.harness_board.main.empty_filter')
          : $t('deepseek_harness.modules.harness_board.main.empty_board') }}
      </h2>
      <p>
        {{ store.items.length
          ? $t('deepseek_harness.modules.harness_board.main.empty_filter_hint')
          : $t('deepseek_harness.modules.harness_board.main.empty_board_hint') }}
      </p>
      <button type="button" class="button button--primary" @click="store.startNew()">
        <i class="fa-solid fa-plus" aria-hidden="true"></i>
        {{ $t('deepseek_harness.modules.harness_board.main.new') }}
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
              <h2>{{ $t(`deepseek_harness.modules.harness_board.main.lanes.${laneView.lane.key}`) }}</h2>
              <p>{{ $t(`deepseek_harness.modules.harness_board.main.lane_hints.${laneView.lane.key}`) }}</p>
            </div>
            <span class="lane__count">{{ laneView.items.length }}</span>
          </header>

          <div class="lane__body">
            <article
              v-for="item in laneView.items"
              :key="item.item_id"
              class="card"
              :class="[`card--${item.kind}`, `priority--${item.priority}`]"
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
                <span class="kind-badge">{{ $t(`deepseek_harness.modules.harness_board.main.kinds.${item.kind}`) }}</span>
                <span class="priority-badge">{{ $t(`deepseek_harness.modules.harness_board.main.priorities.${item.priority}`) }}</span>
              </div>

              <h3>{{ item.title }}</h3>
              <p v-if="item.body" class="card__body">{{ item.body }}</p>

              <div v-if="item.tags" class="card__tags">
                <span v-for="tag in tagsOf(item.tags)" :key="tag">{{ tag }}</span>
              </div>
              <div v-if="item.source_board_kind" class="card__source">
                <i class="fa-solid fa-right-left" aria-hidden="true"></i>
                {{ $t('deepseek_harness.modules.harness_board.main.source_from', {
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
                <span class="meta-item">
                  <i class="fa-regular fa-message" aria-hidden="true"></i>
                  {{ item.comment_count }}
                </span>
                <span class="meta-item">{{ formatTime(item.updated_at) }}</span>
              </div>

              <div v-if="item.waiting_on !== 'none'" class="waiting-badge" :class="`waiting--${item.waiting_on}`">
                <i class="fa-solid fa-circle-dot" aria-hidden="true"></i>
                {{ $t(`deepseek_harness.modules.harness_board.main.waiting.${item.waiting_on}`) }}
              </div>
            </article>

            <div v-if="!laneView.items.length" class="lane__empty">
              {{ $t('deepseek_harness.modules.harness_board.main.lane_empty') }}
            </div>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onActivated, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useHarnessBoardStore } from '@/features/deepseek_harness/modules/harness_board/stores/harnessBoardStore.ts'
import type {
  BoardFilter,
  BoardItem,
  BoardStatus,
} from '@/features/deepseek_harness/modules/harness_board/definitions/harnessBoardTypes.ts'
import { formatBoardTime, parseBoardTags } from '@/features/deepseek_harness/modules/harness_board/utils/boardFormat.ts'
import ReturnToPlanDashboardButton from '@/features/planManage/modules/_type/ui/ReturnToPlanDashboardButton.vue'

const store = useHarnessBoardStore()
const { t } = useI18n()

function authorName(author: string): string {
  if (author === 'human') return t('deepseek_harness.modules.harness_board.main.authors.human')
  if (author === 'deepseek_harness') {
    return t('deepseek_harness.modules.harness_board.main.authors.deepseek_harness')
  }
  return author
}

const filterOptions: Array<{ key: BoardFilter; labelKey: string }> = [
  { key: 'all', labelKey: 'deepseek_harness.modules.harness_board.main.filters.all' },
  { key: 'agent', labelKey: 'deepseek_harness.modules.harness_board.main.filters.agent' },
  { key: 'human', labelKey: 'deepseek_harness.modules.harness_board.main.filters.human' },
  { key: 'ideas', labelKey: 'deepseek_harness.modules.harness_board.main.filters.ideas' },
]

const searchQuery = computed({
  get: () => store.searchQuery,
  set: (value: string) => store.updateSearch(value),
})

const filterCounts = computed(() => store.filterCounts)

const draggingId = ref<number | null>(null)
const dragOverLane = ref<BoardStatus | null>(null)
const suppressClick = ref(false)

function formatTime(value: string): string {
  return formatBoardTime(value)
}

function tagsOf(tags: string): string[] {
  return parseBoardTags(tags)
}

function handleDragStart(event: DragEvent, item: BoardItem) {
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

function handleDragOver(laneKey: BoardStatus) {
  if (draggingId.value !== null) {
    dragOverLane.value = laneKey
  }
}

function handleDragLeave(event: DragEvent, laneKey: BoardStatus) {
  const current = event.currentTarget as HTMLElement | null
  const related = event.relatedTarget as Node | null
  if (current && related && current.contains(related)) return
  if (dragOverLane.value === laneKey) dragOverLane.value = null
}

async function handleDrop(event: DragEvent, laneKey: BoardStatus) {
  const rawId = event.dataTransfer?.getData('text/plain')
  const itemId = rawId ? Number(rawId) : draggingId.value
  draggingId.value = null
  dragOverLane.value = null
  if (!itemId || Number.isNaN(itemId)) return
  await store.moveItem(itemId, laneKey)
}

function handleCardClick(item: BoardItem) {
  if (suppressClick.value) return
  void store.selectItem(item.item_id)
}

async function load() {
  await store.initialize()
}

onMounted(load)
onActivated(load)
</script>

<style scoped lang="scss">
.board-page {
  --board-accent: #167d85;
  --board-accent-deep: #0e4b64;
  --board-muted: #60758a;
  --board-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --board-panel: color-mix(in srgb, var(--color-background-soft) 94%, #e6f7f4);

  width: min(100%, 1560px);
  margin: 0 auto;
  padding: clamp(1rem, 2vw, 1.7rem);
  color: var(--color-text);
}

.hero {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.25rem;
  margin-bottom: 0.85rem;
  padding: clamp(1rem, 2.2vw, 1.65rem);
  overflow: hidden;
  border-radius: 1.15rem;
  color: #edf8ff;
  background:
    radial-gradient(circle at 84% 22%, rgb(235 171 76 / 26%), transparent 24%),
    radial-gradient(circle at 10% 115%, rgb(43 154 145 / 34%), transparent 35%),
    linear-gradient(125deg, #111f34 0%, #17374b 48%, #1d5960 100%);
  box-shadow: 0 16px 44px rgb(6 33 48 / 16%);

  &::after {
    content: '';
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgb(255 255 255 / 5%) 1px, transparent 1px),
      linear-gradient(90deg, rgb(255 255 255 / 5%) 1px, transparent 1px);
    background-size: 34px 34px;
    mask-image: linear-gradient(to bottom right, black, transparent 72%);
    pointer-events: none;
  }

  &__copy,
  &__stats {
    position: relative;
    z-index: 1;
  }

  &__eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.55rem;
    margin: 0 0 0.65rem;
    color: #9ddcd7;
    font-size: 0.66rem;
    font-weight: 800;
    letter-spacing: 0.14em;
    text-transform: uppercase;
  }

  &__mark {
    display: inline-grid;
    place-items: center;
    width: 1.55rem;
    height: 1.55rem;
    border: 1px solid rgb(164 239 228 / 35%);
    border-radius: 0.45rem;
    color: #dffbf4;
    background: rgb(255 255 255 / 8%);
    font-size: 0.6rem;
    letter-spacing: 0.02em;
  }

  h1 {
    max-width: 22ch;
    margin: 0;
    color: #ffffff;
    font-size: clamp(1.45rem, 2.8vw, 2.2rem);
    line-height: 1.2;
    letter-spacing: -0.035em;
  }

  &__copy > p:last-child {
    max-width: 58ch;
    margin: 0.55rem 0 0;
    color: rgb(223 244 252 / 75%);
    font-size: 0.84rem;
    line-height: 1.65;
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
    color: rgb(219 242 245 / 65%);
    font-size: 0.63rem;
  }
}

.global-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  margin-bottom: 0.1rem;
  padding: 0.32rem 0.55rem;
  border: 1px solid rgb(203 243 237 / 18%);
  border-radius: 999px;
  color: #b7e8e1;
  background: rgb(5 25 34 / 24%);
  font-family: 'Cascadia Code', 'Fira Code', Consolas, monospace;
  font-size: 0.62rem;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.85rem;
  padding: 0.6rem 0.65rem;
  border: 1px solid var(--board-line);
  border-radius: 0.85rem;
  background: var(--board-panel);
  box-shadow: 0 8px 22px rgb(17 49 64 / 5%);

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
  transition: background 0.18s ease, border-color 0.18s ease;

  span {
    min-width: 1.1rem;
    padding: 0.05rem 0.28rem;
    border-radius: 999px;
    color: var(--board-accent-deep);
    background: color-mix(in srgb, #c7f0ec 68%, transparent);
    font-size: 0.6rem;
    font-weight: 700;
    text-align: center;
  }

  &:hover {
    background: color-mix(in srgb, var(--color-background-mute) 65%, transparent);
  }

  &.is-active {
    border-color: color-mix(in srgb, var(--board-accent) 35%, var(--board-line));
    background: color-mix(in srgb, #c7f0ec 60%, var(--color-background-soft));
    color: var(--board-accent-deep);
    font-weight: 700;
  }
}

.search-box {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  min-width: 12rem;
  padding: 0.42rem 0.55rem;
  border: 1px solid var(--board-line);
  border-radius: 0.55rem;
  color: var(--board-muted);
  background: var(--color-background);

  i {
    color: var(--board-accent);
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
  border: 1px solid var(--board-line);
  border-radius: 0.55rem;
  color: var(--board-accent-deep);
  background: transparent;
  cursor: pointer;

  &:hover {
    background: color-mix(in srgb, var(--board-accent) 10%, transparent);
  }
}

.button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
  padding: 0.48rem 0.72rem;
  border: 1px solid var(--board-line);
  border-radius: 0.55rem;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.72rem;
  font-weight: 700;
  cursor: pointer;
  transition: transform 0.16s ease, background 0.16s ease;

  &:hover {
    transform: translateY(-1px);
  }

  &--primary {
    color: #ffffff;
    border-color: #0f6f78;
    background: linear-gradient(135deg, #0f596f 0%, #168c87 100%);
    box-shadow: 0 7px 16px rgb(15 111 120 / 20%);
  }

  &--ghost {
    color: var(--color-text);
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
  min-height: 20rem;
  padding: 2rem;
  border: 1px dashed var(--board-line);
  border-radius: 0.9rem;
  color: var(--board-muted);
  text-align: center;
  background: color-mix(in srgb, var(--board-panel) 55%, transparent);

  &--error {
    color: #b65b5b;
  }

  i {
    color: var(--board-accent);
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

.empty-board .button {
  margin-top: 0.45rem;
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
  border: 1px solid var(--board-line);
  border-radius: 0.85rem;
  background: var(--board-panel);
  box-shadow: 0 8px 22px rgb(17 49 64 / 4%);
  transition: border-color 0.16s ease, box-shadow 0.16s ease, background 0.16s ease;

  &.is-drop-target {
    border-color: color-mix(in srgb, var(--board-accent) 55%, var(--board-line));
    background: color-mix(in srgb, #c7f0ec 28%, var(--board-panel));
    box-shadow: 0 0 0 3px rgb(22 125 133 / 10%);
  }

  &__head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.5rem;
    padding: 0.75rem 0.75rem 0.55rem;
    border-bottom: 1px solid var(--board-line);

    h2 {
      margin: 0;
      color: var(--color-heading);
      font-size: 0.82rem;
    }

    p {
      margin: 0.2rem 0 0;
      color: var(--board-muted);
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
    color: var(--board-accent-deep);
    background: color-mix(in srgb, #c7f0ec 72%, transparent);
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
    border: 1px dashed var(--board-line);
    border-radius: 0.6rem;
    color: var(--board-muted);
    font-size: 0.68rem;
    text-align: center;
    opacity: 0.76;
  }
}

.card {
  position: relative;
  padding: 0.7rem;
  border: 1px solid var(--board-line);
  border-left: 3px solid #8ba7b8;
  border-radius: 0.65rem;
  background: var(--color-background);
  cursor: grab;
  box-shadow: 0 3px 10px rgb(17 49 64 / 4%);
  transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;

  &:hover {
    transform: translateY(-1px);
    border-color: color-mix(in srgb, var(--board-accent) 30%, var(--board-line));
    box-shadow: 0 8px 18px rgb(17 49 64 / 8%);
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
    justify-content: space-between;
    gap: 0.35rem;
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
      color: var(--board-accent-deep);
      background: color-mix(in srgb, #c7f0ec 68%, transparent);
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
    color: var(--board-muted);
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
  color: var(--board-accent-deep);
  background: color-mix(in srgb, #c7f0ec 70%, transparent);
}

.priority-badge {
  color: var(--board-muted);
  background: color-mix(in srgb, var(--color-background-mute) 75%, transparent);
}

.priority--high .priority-badge,
.priority--urgent .priority-badge {
  color: #9b5d08;
  background: rgb(225 162 59 / 16%);
}

.priority--urgent {
  box-shadow: 0 0 0 2px rgb(215 120 55 / 8%);
}

.author-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  color: var(--board-muted);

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
  border: 2px solid color-mix(in srgb, var(--board-accent) 25%, transparent);
  border-top-color: var(--board-accent);
  border-radius: 50%;
  animation: board-spin 0.8s linear infinite;
}

@keyframes board-spin {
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

@media (prefers-color-scheme: dark) {
  .board-page {
    --board-muted: #9bb0c3;
  }

  .lane {
    background: color-mix(in srgb, var(--color-background-soft) 90%, #12303c);
  }

  .toolbar {
    background: color-mix(in srgb, var(--color-background-soft) 90%, #12303c);
  }

  .filter-chip.is-active {
    border-color: rgb(65 177 171 / 38%);
    background: rgb(31 110 111 / 34%);
    color: #c8f3ec;
  }
}
</style>
