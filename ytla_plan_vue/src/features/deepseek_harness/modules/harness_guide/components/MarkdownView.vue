<template>
  <div class="markdown-body">
    <template v-for="(block, index) in blocks" :key="index">
      <component
        :is="headingTag(block.level)"
        v-if="block.type === 'heading'"
        class="markdown-heading"
        v-html="inline(block.text)"
      />

      <p
        v-else-if="block.type === 'paragraph'"
        class="markdown-paragraph"
        v-html="inline(block.text)"
      />

      <div v-else-if="block.type === 'code'" class="code-block">
        <div class="code-block__bar">
          <span class="code-block__lang">{{ block.lang || 'text' }}</span>
          <button
            class="code-block__copy"
            type="button"
            @click="handleCopy(block.code, index)"
          >
            <i
              class="fa-solid"
              :class="copiedIndex === index ? 'fa-check' : 'fa-copy'"
              aria-hidden="true"
            ></i>
            {{ copiedIndex === index ? $t('deepseek_harness.modules.harness_guide.markdown.copied') : $t('deepseek_harness.modules.harness_guide.markdown.copy_code') }}
          </button>
        </div>
        <pre><code>{{ block.code }}</code></pre>
        <p v-if="copyErrorIndex === index" class="code-block__error">
          {{ $t('deepseek_harness.modules.harness_guide.markdown.copy_failed') }}
        </p>
      </div>

      <component
        :is="block.ordered ? 'ol' : 'ul'"
        v-else-if="block.type === 'list'"
        class="markdown-list"
      >
        <li v-for="(item, itemIndex) in block.items" :key="itemIndex" v-html="inline(item)" />
      </component>

      <blockquote
        v-else-if="block.type === 'quote'"
        class="markdown-quote"
        v-html="inline(block.text)"
      />

      <hr v-else-if="block.type === 'hr'" class="markdown-hr" />
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { parseMarkdown, renderInlineMarkdown } from '@/features/deepseek_harness/modules/harness_guide/composables/useMarkdownParser.ts'
import { copyToClipboard } from '@/features/deepseek_harness/modules/harness_guide/composables/useClipboard.ts'

const props = defineProps<{ markdown: string }>()

const copiedIndex = ref<number | null>(null)
const copyErrorIndex = ref<number | null>(null)

const blocks = computed(() => parseMarkdown(props.markdown))

function inline(value: string): string {
  return renderInlineMarkdown(value)
}

function headingTag(level: number): string {
  return `h${Math.min(6, Math.max(1, level))}`
}

async function handleCopy(code: string, index: number) {
  copiedIndex.value = null
  copyErrorIndex.value = null
  try {
    await copyToClipboard(code)
    copiedIndex.value = index
    window.setTimeout(() => {
      if (copiedIndex.value === index) copiedIndex.value = null
    }, 1800)
  } catch {
    copyErrorIndex.value = index
  }
}
</script>

<style scoped lang="scss">
.markdown-body {
  color: var(--color-text);
  line-height: 1.8;
  font-size: 0.96rem;

  :deep(code) {
    padding: 0.12rem 0.38rem;
    border: 1px solid var(--color-border);
    border-radius: 0.35rem;
    background: color-mix(in srgb, var(--color-background-mute) 78%, transparent);
    font-family: 'Cascadia Code', 'Fira Code', Consolas, monospace;
    font-size: 0.86em;
  }

  :deep(a) {
    color: #117a8b;
    text-decoration: underline;
    text-underline-offset: 0.18em;
    padding: 0;
  }
}

.markdown-heading {
  color: var(--color-heading);
  line-height: 1.35;
  text-wrap: balance;
  margin: 1.8rem 0 0.8rem;
  font-weight: 700;
  letter-spacing: -0.015em;

  &:first-child {
    margin-top: 0;
  }

  &.markdown-heading:first-child {
    margin-top: 0;
  }
}

h1.markdown-heading {
  font-size: clamp(1.45rem, 2.4vw, 2.1rem);
}

h2.markdown-heading {
  font-size: 1.35rem;
}

h3.markdown-heading {
  font-size: 1.12rem;
}

h4.markdown-heading,
h5.markdown-heading,
h6.markdown-heading {
  font-size: 1rem;
}

.markdown-paragraph {
  margin: 0.72rem 0;
  color: var(--color-text);
}

.markdown-list {
  margin: 0.75rem 0 1rem;
  padding-left: 1.35rem;
  color: var(--color-text);

  li {
    margin: 0.35rem 0;
    padding-left: 0.18rem;
  }

  li::marker {
    color: #1c7c87;
    font-weight: 700;
  }
}

.markdown-quote {
  margin: 1rem 0;
  padding: 0.75rem 1rem;
  border-left: 3px solid #38a4a1;
  border-radius: 0 0.6rem 0.6rem 0;
  background: color-mix(in srgb, #c9eff0 35%, var(--color-background-soft));
  color: var(--color-text);
}

.markdown-hr {
  border: 0;
  border-top: 1px solid var(--color-border);
  margin: 1.6rem 0;
}

.code-block {
  margin: 1rem 0 1.25rem;
  overflow: hidden;
  border: 1px solid var(--color-border);
  border-radius: 0.75rem;
  background: #132235;
  color: #dce8f5;
  box-shadow: 0 12px 30px rgb(5 22 35 / 10%);

  &__bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.45rem 0.7rem 0.45rem 0.9rem;
    background: #0f1b2b;
    border-bottom: 1px solid rgb(255 255 255 / 8%);
  }

  &__lang {
    color: #8fb7cc;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    font-weight: 700;
  }

  &__copy {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    border: 1px solid rgb(255 255 255 / 14%);
    border-radius: 0.4rem;
    padding: 0.25rem 0.55rem;
    color: #d6e7f4;
    background: rgb(255 255 255 / 6%);
    font-size: 0.72rem;
    cursor: pointer;
    transition: background 0.18s ease, border-color 0.18s ease;

    &:hover {
      background: rgb(255 255 255 / 12%);
      border-color: rgb(255 255 255 / 25%);
    }

    i {
      color: #77ddd0;
    }
  }

  pre {
    margin: 0;
    padding: 0.95rem 1rem;
    overflow-x: auto;
    font-family: 'Cascadia Code', 'Fira Code', Consolas, monospace;
    font-size: 0.82rem;
    line-height: 1.65;
    tab-size: 2;
  }

  code {
    color: inherit;
    background: transparent;
    border: 0;
    padding: 0;
    font-family: inherit;
    font-size: inherit;
  }

  &__error {
    margin: 0;
    padding: 0 0.95rem 0.65rem;
    color: #f0a7a7;
    font-size: 0.72rem;
  }
}
</style>
