<template>
  <div class="harness-main">
    <ReturnToPlanDashboardButton />
    <header class="hero">
      <div class="hero__copy">
        <div class="hero__eyebrow">
          <span class="hero__eyebrow-mark">DH</span>
          {{ $t('deepseek_harness.modules.harness_guide.main.eyebrow') }}
        </div>
        <h1>{{ $t('deepseek_harness.modules.harness_guide.main.title') }}</h1>
        <p>{{ $t('deepseek_harness.modules.harness_guide.main.subtitle') }}</p>
      </div>

      <div class="hero__meta" aria-live="polite">
        <div class="hero__meta-item">
          <span class="hero__meta-value">{{ store.documents.length }}</span>
          <span class="hero__meta-label">{{ $t('deepseek_harness.modules.harness_guide.main.documents') }}</span>
        </div>
        <div class="hero__meta-item">
          <span class="hero__meta-value">{{ store.categories.length }}</span>
          <span class="hero__meta-label">{{ $t('deepseek_harness.modules.harness_guide.main.categories') }}</span>
        </div>
        <span class="hero__badge">
          <i class="fa-solid fa-code-branch" aria-hidden="true"></i>
          classic / flask / vue3
        </span>
      </div>
    </header>

    <div class="workspace">
      <aside class="doc-nav">
        <div class="doc-nav__top">
          <div>
            <p class="doc-nav__kicker">{{ $t('deepseek_harness.modules.harness_guide.main.library') }}</p>
            <h2>{{ $t('deepseek_harness.modules.harness_guide.main.documents') }}</h2>
          </div>
          <button
            class="icon-button"
            type="button"
            :aria-label="$t('deepseek_harness.modules.harness_guide.main.refresh')"
            :title="$t('deepseek_harness.modules.harness_guide.main.refresh')"
            @click="store.refreshDocuments()"
          >
            <i class="fa-solid fa-rotate-right" aria-hidden="true"></i>
          </button>
        </div>

        <label class="search-box">
          <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
          <input
            v-model="searchQuery"
            type="search"
            :placeholder="$t('deepseek_harness.modules.harness_guide.main.search_placeholder')"
            :aria-label="$t('deepseek_harness.modules.harness_guide.main.search_placeholder')"
          />
        </label>

        <div v-if="store.listLoading" class="sidebar-state">
          <span class="spinner" aria-hidden="true"></span>
          {{ $t('deepseek_harness.modules.harness_guide.main.loading') }}
        </div>

        <div v-else-if="store.listError" class="sidebar-state sidebar-state--error">
          <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
          <span>{{ store.listError }}</span>
          <button type="button" class="text-button" @click="store.initialize()">
            {{ $t('deepseek_harness.modules.harness_guide.common.retry') }}
          </button>
        </div>

        <div v-else-if="!store.filteredDocuments.length" class="sidebar-state">
          <i class="fa-regular fa-folder-open" aria-hidden="true"></i>
          <span>{{ $t('deepseek_harness.modules.harness_guide.main.empty_search') }}</span>
        </div>

        <nav v-else class="doc-groups" :aria-label="$t('deepseek_harness.modules.harness_guide.main.documents')">
          <section v-for="(documents, category) in store.groupedDocuments" :key="category" class="doc-group">
            <h3>{{ category }}</h3>
            <button
              v-for="document in documents"
              :key="document.id"
              type="button"
              class="doc-item"
              :class="{ 'is-active': store.activeDocumentId === document.id }"
              @click="store.openDocument(document.id)"
            >
              <span class="doc-item__title">{{ document.title }}</span>
              <span class="doc-item__summary">{{ document.summary }}</span>
              <span class="doc-item__meta">
                {{ $t('deepseek_harness.modules.harness_guide.main.minutes', { count: document.reading_minutes }) }}
              </span>
            </button>
          </section>
        </nav>
      </aside>

      <section class="article-panel">
        <div v-if="store.documentLoading" class="article-state">
          <span class="spinner" aria-hidden="true"></span>
          {{ $t('deepseek_harness.modules.harness_guide.main.document_loading') }}
        </div>

        <div v-else-if="store.documentError" class="article-state article-state--error">
          <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
          <p>{{ store.documentError }}</p>
          <button type="button" class="text-button" @click="retryActiveDocument">
            {{ $t('deepseek_harness.modules.harness_guide.common.retry') }}
          </button>
        </div>

        <article v-else-if="store.activeDocument" class="document">
          <header class="document__header">
            <div class="document__meta">
              <span class="document__category">{{ store.activeDocument.category }}</span>
              <span>
                {{ $t('deepseek_harness.modules.harness_guide.main.minutes', { count: store.activeDocument.reading_minutes }) }}
              </span>
            </div>
            <h2>{{ store.activeDocument.title }}</h2>
            <p>{{ store.activeDocument.summary }}</p>
          </header>

          <MarkdownView :markdown="store.activeDocument.content" />
        </article>

        <div v-else class="article-state">
          <i class="fa-regular fa-file-lines" aria-hidden="true"></i>
          <p>{{ $t('deepseek_harness.modules.harness_guide.main.select_document') }}</p>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onActivated, onMounted } from 'vue'
import { useHarnessGuideStore } from '@/features/deepseek_harness/modules/harness_guide/stores/harnessGuideStore.ts'
import MarkdownView from '@/features/deepseek_harness/modules/harness_guide/components/MarkdownView.vue'
import ReturnToPlanDashboardButton from '@/features/planManage/modules/_type/ui/ReturnToPlanDashboardButton.vue'

const store = useHarnessGuideStore()

const searchQuery = computed({
  get: () => store.searchQuery,
  set: (value: string) => store.updateSearch(value),
})

async function load() {
  await store.initialize()
}

function retryActiveDocument() {
  if (store.activeDocumentId) {
    void store.openDocument(store.activeDocumentId)
  } else {
    void store.refreshDocuments()
  }
}

onMounted(load)
onActivated(load)
</script>

<style scoped lang="scss">
.harness-main {
  --harness-ink: #12263a;
  --harness-muted: #60758a;
  --harness-line: color-mix(in srgb, var(--color-border) 82%, transparent);
  --harness-panel: color-mix(in srgb, var(--color-background-soft) 90%, #e9f8f6);
  --harness-accent: #167d85;
  --harness-accent-deep: #0e4b64;

  width: min(100%, 1500px);
  margin: 0 auto;
  padding: clamp(1rem, 2vw, 1.8rem);
  color: var(--color-text);
}

.hero {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-end;
  gap: 1.5rem;
  margin-bottom: 1.15rem;
  padding: clamp(1.2rem, 2.6vw, 2rem);
  overflow: hidden;
  border-radius: 1.25rem;
  color: #edf8ff;
  background:
    radial-gradient(circle at 86% 16%, rgb(83 205 188 / 35%), transparent 28%),
    radial-gradient(circle at 12% 110%, rgb(46 129 190 / 40%), transparent 34%),
    linear-gradient(130deg, #0f263b 0%, #123a52 46%, #115e67 100%);
  box-shadow: 0 18px 50px rgb(6 33 48 / 18%);

  &::after {
    content: '';
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgb(255 255 255 / 5%) 1px, transparent 1px),
      linear-gradient(90deg, rgb(255 255 255 / 5%) 1px, transparent 1px);
    background-size: 36px 36px;
    mask-image: linear-gradient(to bottom right, black, transparent 76%);
    pointer-events: none;
  }

  &__copy,
  &__meta {
    position: relative;
    z-index: 1;
  }

  &__eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.6rem;
    margin-bottom: 0.8rem;
    color: #9ddcd7;
    font-size: 0.7rem;
    font-weight: 800;
    letter-spacing: 0.14em;
    text-transform: uppercase;
  }

  &__eyebrow-mark {
    display: inline-grid;
    place-items: center;
    width: 1.55rem;
    height: 1.55rem;
    border: 1px solid rgb(164 239 228 / 35%);
    border-radius: 0.45rem;
    color: #dffbf4;
    background: rgb(255 255 255 / 8%);
    font-size: 0.62rem;
    letter-spacing: 0.02em;
  }

  h1 {
    max-width: 15ch;
    margin: 0;
    color: #ffffff;
    font-size: clamp(1.65rem, 3.3vw, 2.7rem);
    line-height: 1.16;
    letter-spacing: -0.035em;
  }

  p {
    max-width: 58ch;
    margin: 0.8rem 0 0;
    color: rgb(223 244 252 / 75%);
    line-height: 1.7;
    font-size: 0.9rem;
  }

  &__meta {
    display: flex;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 0.85rem;
  }

  &__meta-item {
    min-width: 4.4rem;
    padding: 0.45rem 0.75rem;
    border-left: 1px solid rgb(255 255 255 / 18%);
  }

  &__meta-value {
    display: block;
    color: #ffffff;
    font-size: 1.25rem;
    font-weight: 700;
    line-height: 1.1;
  }

  &__meta-label {
    display: block;
    margin-top: 0.2rem;
    color: rgb(215 243 246 / 62%);
    font-size: 0.68rem;
    letter-spacing: 0.04em;
  }

  &__badge {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    margin-bottom: 0.15rem;
    padding: 0.35rem 0.65rem;
    border: 1px solid rgb(203 243 237 / 18%);
    border-radius: 999px;
    color: #b7e8e1;
    background: rgb(5 25 34 / 24%);
    font-family: 'Cascadia Code', 'Fira Code', Consolas, monospace;
    font-size: 0.65rem;
  }
}

.workspace {
  display: grid;
  grid-template-columns: minmax(245px, 0.32fr) minmax(0, 1fr);
  gap: 1rem;
  align-items: start;
}

.doc-nav,
.article-panel {
  border: 1px solid var(--harness-line);
  border-radius: 1rem;
  background: var(--harness-panel);
  box-shadow: 0 10px 30px rgb(17 49 64 / 5%);
}

.doc-nav {
  padding: 1rem;
  min-width: 0;

  &__top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 0.85rem;
  }

  &__kicker {
    margin: 0 0 0.25rem;
    color: var(--harness-accent);
    font-size: 0.63rem;
    font-weight: 800;
    letter-spacing: 0.13em;
    text-transform: uppercase;
  }

  h2 {
    margin: 0;
    color: var(--color-heading);
    font-size: 1.08rem;
    font-weight: 700;
  }
}

.icon-button {
  display: inline-grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  flex: 0 0 auto;
  border: 1px solid var(--harness-line);
  border-radius: 0.55rem;
  color: var(--harness-accent-deep);
  background: transparent;
  cursor: pointer;
  transition: background 0.18s ease, border-color 0.18s ease;

  &:hover {
    background: color-mix(in srgb, var(--harness-accent) 10%, transparent);
    border-color: color-mix(in srgb, var(--harness-accent) 35%, var(--harness-line));
  }
}

.search-box {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.58rem 0.65rem;
  margin-bottom: 1rem;
  border: 1px solid var(--harness-line);
  border-radius: 0.65rem;
  background: var(--color-background);
  color: var(--harness-muted);

  i {
    color: var(--harness-accent);
    font-size: 0.78rem;
  }

  input {
    width: 100%;
    min-width: 0;
    border: 0;
    outline: 0;
    background: transparent;
    color: var(--color-text);
    font: inherit;
    font-size: 0.8rem;
  }
}

.doc-group {
  margin-bottom: 0.85rem;

  h3 {
    margin: 0 0 0.35rem 0.25rem;
    color: var(--harness-muted);
    font-size: 0.64rem;
    font-weight: 800;
    letter-spacing: 0.08em;
  }
}

.doc-item {
  display: block;
  width: 100%;
  margin: 0.25rem 0;
  padding: 0.65rem 0.7rem;
  border: 1px solid transparent;
  border-radius: 0.65rem;
  background: transparent;
  color: inherit;
  text-align: left;
  cursor: pointer;
  transition: background 0.18s ease, border-color 0.18s ease, transform 0.18s ease;

  &:hover {
    background: color-mix(in srgb, var(--color-background-mute) 70%, transparent);
    border-color: var(--harness-line);
  }

  &.is-active {
    background: color-mix(in srgb, #c7f0ec 62%, var(--color-background-soft));
    border-color: color-mix(in srgb, var(--harness-accent) 40%, var(--harness-line));
    box-shadow: inset 3px 0 0 var(--harness-accent);
  }

  &__title {
    display: block;
    color: var(--color-heading);
    font-size: 0.82rem;
    font-weight: 700;
    line-height: 1.4;
  }

  &__summary {
    display: -webkit-box;
    margin-top: 0.22rem;
    overflow: hidden;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    color: var(--harness-muted);
    font-size: 0.72rem;
    line-height: 1.55;
  }

  &__meta {
    display: block;
    margin-top: 0.35rem;
    color: color-mix(in srgb, var(--harness-accent) 75%, var(--harness-muted));
    font-size: 0.64rem;
    letter-spacing: 0.02em;
  }
}

.article-panel {
  min-height: 34rem;
  padding: clamp(1rem, 2.6vw, 2rem);
  min-width: 0;
}

.document {
  max-width: 72ch;
  margin: 0 auto;

  &__meta {
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    align-items: center;
    color: var(--harness-muted);
    font-size: 0.7rem;
    letter-spacing: 0.03em;
    text-transform: uppercase;
  }

  &__category {
    display: inline-flex;
    padding: 0.25rem 0.55rem;
    border-radius: 999px;
    color: var(--harness-accent-deep);
    background: color-mix(in srgb, #c7f0ec 72%, transparent);
    font-weight: 800;
  }

  &__header {
    padding-bottom: 1.25rem;
    margin-bottom: 1.35rem;
    border-bottom: 1px solid var(--harness-line);

    h2 {
      margin: 0.75rem 0 0;
      color: var(--color-heading);
      font-size: clamp(1.5rem, 2.5vw, 2rem);
      line-height: 1.25;
      letter-spacing: -0.03em;
    }

    p {
      margin: 0.7rem 0 0;
      color: var(--harness-muted);
      font-size: 0.88rem;
      line-height: 1.7;
    }
  }
}

.sidebar-state,
.article-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.55rem;
  min-height: 6rem;
  color: var(--harness-muted);
  font-size: 0.82rem;
  text-align: center;

  i {
    color: var(--harness-accent);
  }

  &--error {
    color: #b65b5b;
  }
}

.article-state {
  flex-direction: column;
  min-height: 30rem;
  padding: 2rem;

  p {
    max-width: 48ch;
    margin: 0;
    line-height: 1.7;
  }

  i {
    font-size: 1.5rem;
  }
}

.text-button {
  padding: 0.3rem 0.55rem;
  border: 1px solid currentColor;
  border-radius: 0.45rem;
  color: inherit;
  background: transparent;
  font-size: 0.75rem;
  cursor: pointer;
}

.spinner {
  width: 0.9rem;
  height: 0.9rem;
  border: 2px solid color-mix(in srgb, var(--harness-accent) 25%, transparent);
  border-top-color: var(--harness-accent);
  border-radius: 50%;
  animation: harness-spin 0.8s linear infinite;
}

@keyframes harness-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 920px) {
  .workspace {
    grid-template-columns: 1fr;
  }

  .doc-nav {
    max-height: 24rem;
    overflow: auto;
  }
}

@media (prefers-color-scheme: dark) {
  .harness-main {
    --harness-ink: #e3f0fb;
    --harness-muted: #9bb0c3;
  }

  .doc-nav,
  .article-panel {
    background: color-mix(in srgb, var(--color-background-soft) 88%, #12303c);
  }

  .doc-item.is-active {
    background: color-mix(in srgb, #164c55 72%, var(--color-background-soft));
  }

  .search-box {
    background: var(--color-background);
  }
}
</style>
