<template>
  <div class="planner">
    <header class="planner__header">
      <p class="planner__eyebrow">{{ $t('deepseek_harness.modules.harness_guide.planner.eyebrow') }}</p>
      <h2>{{ $t('deepseek_harness.modules.harness_guide.planner.title') }}</h2>
      <p>{{ $t('deepseek_harness.modules.harness_guide.planner.subtitle') }}</p>
    </header>

    <div class="planner__quick-actions">
      <button type="button" class="button button--ghost" @click="store.fillExample()">
        <i class="fa-solid fa-wand-magic-sparkles" aria-hidden="true"></i>
        {{ $t('deepseek_harness.modules.harness_guide.planner.example') }}
      </button>
      <span class="planner__note">
        <i class="fa-solid fa-circle-info" aria-hidden="true"></i>
        {{ $t('deepseek_harness.modules.harness_guide.planner.only_plan') }}
      </span>
    </div>

    <form class="plan-form" @submit.prevent="submit">
      <section class="form-section">
        <div class="section-heading">
          <h3>{{ $t('deepseek_harness.modules.harness_guide.planner.naming_title') }}</h3>
          <p>{{ $t('deepseek_harness.modules.harness_guide.planner.naming_hint') }}</p>
        </div>

        <div class="field-grid">
          <label class="field">
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.fields.feature_name') }} <em>*</em></span>
            <input
              v-model="store.planForm.featureName"
              required
              maxlength="48"
              autocomplete="off"
              spellcheck="false"
              placeholder="home_inventory"
              aria-describedby="feature-name-hint"
            />
            <small id="feature-name-hint">{{ $t('deepseek_harness.modules.harness_guide.planner.naming_rule') }}</small>
          </label>

          <label class="field">
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.fields.feature_display_name') }}</span>
            <input v-model="store.planForm.featureDisplayName" maxlength="80" placeholder="家庭物品" />
          </label>

          <label class="field">
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.fields.module_subtype') }} <em>*</em></span>
            <input
              v-model="store.planForm.moduleSubtype"
              required
              maxlength="48"
              autocomplete="off"
              spellcheck="false"
              placeholder="item_tracker"
            />
            <small>{{ $t('deepseek_harness.modules.harness_guide.planner.unique_hint') }}</small>
          </label>

          <label class="field">
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.fields.module_display_name') }}</span>
            <input v-model="store.planForm.moduleDisplayName" maxlength="80" placeholder="物品台账" />
          </label>
        </div>
      </section>

      <section class="form-section form-section--compact">
        <div class="switch-row">
          <label class="switch">
            <input v-model="store.planForm.genBackend" type="checkbox" />
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.generate_backend') }}</span>
          </label>
          <label class="switch">
            <input v-model="store.planForm.genFrontend" type="checkbox" />
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.generate_frontend') }}</span>
          </label>
          <label class="switch">
            <input v-model="store.planForm.needCard" type="checkbox" />
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.need_card') }}</span>
          </label>
        </div>

        <div v-if="store.planForm.needCard" class="field-grid field-grid--card">
          <label class="field">
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.fields.card_subtype') }} <em>*</em></span>
            <input
              v-model="store.planForm.cardSubtype"
              required
              maxlength="48"
              autocomplete="off"
              spellcheck="false"
              placeholder="expiry_reminder"
            />
          </label>
          <label class="field">
            <span>{{ $t('deepseek_harness.modules.harness_guide.planner.fields.card_display_name') }}</span>
            <input v-model="store.planForm.cardDisplayName" maxlength="80" placeholder="临期提醒" />
          </label>
        </div>
      </section>

      <div class="form-actions">
        <button type="submit" class="button button--primary" :disabled="store.planLoading">
          <i
            class="fa-solid"
            :class="store.planLoading ? 'fa-spinner fa-spin' : 'fa-diagram-project'"
            aria-hidden="true"
          ></i>
          {{ store.planLoading ? $t('deepseek_harness.modules.harness_guide.planner.generating') : $t('deepseek_harness.modules.harness_guide.planner.generate') }}
        </button>
        <button type="button" class="button button--ghost" @click="store.resetPlan()">
          {{ $t('deepseek_harness.modules.harness_guide.common.reset') }}
        </button>
      </div>
    </form>

    <div v-if="store.planError" class="alert alert--error" role="alert">
      <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
      <span>{{ store.planError }}</span>
    </div>

    <section v-if="store.planResult" class="result" aria-live="polite">
      <div class="result__status" :class="{ 'is-blocked': !store.planResult.ready }">
        <div class="result__status-icon">
          <i
            class="fa-solid"
            :class="store.planResult.ready ? 'fa-circle-check' : 'fa-ban'"
            aria-hidden="true"
          ></i>
        </div>
        <div>
          <strong>
            {{ store.planResult.ready
              ? $t('deepseek_harness.modules.harness_guide.planner.ready')
              : $t('deepseek_harness.modules.harness_guide.planner.not_ready') }}
          </strong>
          <p>
            {{ store.planResult.ready
              ? $t('deepseek_harness.modules.harness_guide.planner.ready_hint')
              : $t('deepseek_harness.modules.harness_guide.planner.not_ready_hint') }}
          </p>
        </div>
      </div>

      <div v-if="store.planResult.conflicts.length" class="result__issues result__issues--conflict">
        <h3>{{ $t('deepseek_harness.modules.harness_guide.planner.conflicts') }}</h3>
        <ul>
          <li v-for="conflict in store.planResult.conflicts" :key="conflict">{{ conflict }}</li>
        </ul>
      </div>

      <div v-if="store.planResult.warnings.length" class="result__issues">
        <h3>{{ $t('deepseek_harness.modules.harness_guide.planner.warnings') }}</h3>
        <ul>
          <li v-for="warning in store.planResult.warnings" :key="warning">{{ warning }}</li>
        </ul>
      </div>

      <section class="result__section">
        <div class="result__section-head">
          <h3>{{ $t('deepseek_harness.modules.harness_guide.planner.scaffold_requests') }}</h3>
          <button type="button" class="mini-button" @click="copy(requestJson, 'requests')">
            <i class="fa-solid" :class="copiedKey === 'requests' ? 'fa-check' : 'fa-copy'" aria-hidden="true"></i>
            {{ copiedKey === 'requests' ? $t('deepseek_harness.modules.harness_guide.planner.copied') : $t('deepseek_harness.modules.harness_guide.planner.copy') }}
          </button>
        </div>
        <pre class="result__code">{{ requestJson }}</pre>
      </section>

      <section class="result__section">
        <h3>{{ $t('deepseek_harness.modules.harness_guide.planner.paths') }}</h3>
        <dl class="path-list">
          <template v-for="row in pathRows" :key="row.label">
            <dt>{{ row.label }}</dt>
            <dd><code>{{ row.value }}</code></dd>
          </template>
        </dl>
      </section>

      <section class="result__section">
        <h3>{{ $t('deepseek_harness.modules.harness_guide.planner.registration') }}</h3>
        <ol class="step-list">
          <li v-for="step in store.planResult.registration" :key="step">{{ step }}</li>
        </ol>
      </section>

      <section class="result__section">
        <div class="result__section-head">
          <h3>{{ $t('deepseek_harness.modules.harness_guide.planner.prd') }}</h3>
          <button type="button" class="mini-button" @click="copy(store.planResult.prd_markdown, 'prd')">
            <i class="fa-solid" :class="copiedKey === 'prd' ? 'fa-check' : 'fa-copy'" aria-hidden="true"></i>
            {{ copiedKey === 'prd' ? $t('deepseek_harness.modules.harness_guide.planner.copied') : $t('deepseek_harness.modules.harness_guide.planner.copy') }}
          </button>
        </div>
        <pre class="result__code result__code--prd">{{ store.planResult.prd_markdown }}</pre>
      </section>

      <section class="result__section">
        <h3>{{ $t('deepseek_harness.modules.harness_guide.planner.checklist') }}</h3>
        <ul class="check-list">
          <li v-for="item in store.planResult.checklist" :key="item">
            <i class="fa-regular fa-square-check" aria-hidden="true"></i>
            <span>{{ item }}</span>
          </li>
        </ul>
      </section>

      <p v-if="copyErrorKey" class="copy-error" role="status">
        {{ $t('deepseek_harness.modules.harness_guide.planner.copy_failed') }}
      </p>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useHarnessGuideStore } from '@/features/deepseek_harness/modules/harness_guide/stores/harnessGuideStore.ts'
import { copyToClipboard } from '@/features/deepseek_harness/modules/harness_guide/composables/useClipboard.ts'

const store = useHarnessGuideStore()

const copiedKey = ref('')
const copyErrorKey = ref('')

const requestJson = computed(() => {
  if (!store.planResult) return ''
  return JSON.stringify(store.planResult.scaffold_requests, null, 2)
})

const pathRows = computed(() => {
  const paths = store.planResult?.paths
  if (!paths) return []
  const rows = [
    { label: 'backend feature', value: paths.backend_feature },
    { label: 'frontend feature', value: paths.frontend_feature },
    { label: 'backend module', value: paths.backend_module },
    { label: 'frontend module', value: paths.frontend_module },
  ]
  if (paths.backend_card) rows.push({ label: 'backend card', value: paths.backend_card })
  if (paths.frontend_card) rows.push({ label: 'frontend card', value: paths.frontend_card })
  return rows
})

async function submit() {
  await store.generatePlan()
}

async function copy(text: string, key: string) {
  copiedKey.value = ''
  copyErrorKey.value = ''
  try {
    await copyToClipboard(text)
    copiedKey.value = key
    window.setTimeout(() => {
      if (copiedKey.value === key) copiedKey.value = ''
    }, 1800)
  } catch {
    copyErrorKey.value = key
  }
}
</script>

<style scoped lang="scss">
.planner {
  min-width: 0;
  color: var(--color-text);

  &__header {
    margin-bottom: 1rem;

    h2 {
      margin: 0.45rem 0 0;
      color: var(--color-heading);
      font-size: 1.35rem;
      line-height: 1.25;
      letter-spacing: -0.03em;
    }

    p:last-child {
      margin: 0.55rem 0 0;
      color: var(--color-text);
      opacity: 0.74;
      font-size: 0.82rem;
      line-height: 1.65;
    }
  }

  &__eyebrow {
    margin: 0;
    color: #167d85;
    font-size: 0.66rem;
    font-weight: 800;
    letter-spacing: 0.13em;
    text-transform: uppercase;
  }

  &__quick-actions {
    display: flex;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 0.65rem;
    margin-bottom: 1rem;
  }

  &__note {
    display: inline-flex;
    align-items: flex-start;
    gap: 0.35rem;
    padding-top: 0.3rem;
    color: var(--color-text);
    opacity: 0.64;
    font-size: 0.7rem;
    line-height: 1.5;

    i {
      color: #167d85;
      margin-top: 0.15rem;
    }
  }
}

.button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  padding: 0.58rem 0.8rem;
  border: 1px solid var(--color-border);
  border-radius: 0.6rem;
  font: inherit;
  font-size: 0.76rem;
  font-weight: 700;
  cursor: pointer;
  transition: transform 0.16s ease, background 0.16s ease, border-color 0.16s ease;

  &:hover:not(:disabled) {
    transform: translateY(-1px);
  }

  &:disabled {
    cursor: wait;
    opacity: 0.65;
  }

  &--primary {
    color: #ffffff;
    border-color: #0f6f78;
    background: linear-gradient(135deg, #0f596f 0%, #168c87 100%);
    box-shadow: 0 8px 18px rgb(15 111 120 / 22%);
  }

  &--ghost {
    color: var(--color-text);
    background: transparent;
  }
}

.plan-form {
  display: grid;
  gap: 0.8rem;
  padding: 0.95rem;
  border: 1px solid var(--color-border);
  border-radius: 0.85rem;
  background: color-mix(in srgb, var(--color-background-soft) 80%, transparent);
}

.form-section {
  padding-bottom: 0.85rem;
  border-bottom: 1px solid var(--color-border);

  &:last-of-type {
    padding-bottom: 0;
    border-bottom: 0;
  }

  &--compact {
    display: grid;
    gap: 0.75rem;
  }
}

.section-heading {
  margin-bottom: 0.65rem;

  h3 {
    margin: 0;
    color: var(--color-heading);
    font-size: 0.82rem;
  }

  p {
    margin: 0.25rem 0 0;
    font-size: 0.7rem;
    line-height: 1.55;
    opacity: 0.65;
  }
}

.field-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.7rem;

  &--card {
    padding-top: 0.1rem;
  }
}

.field {
  display: grid;
  gap: 0.3rem;
  min-width: 0;
  font-size: 0.72rem;

  > span {
    color: var(--color-heading);
    font-weight: 700;

    em {
      color: #c75a5a;
      font-style: normal;
    }
  }

  input {
    width: 100%;
    min-width: 0;
    padding: 0.5rem 0.6rem;
    border: 1px solid var(--color-border);
    border-radius: 0.5rem;
    outline: none;
    color: var(--color-text);
    background: var(--color-background);
    font: inherit;
    font-family: 'Cascadia Code', 'Fira Code', Consolas, monospace;
    font-size: 0.73rem;
    transition: border-color 0.16s ease, box-shadow 0.16s ease;

    &:focus {
      border-color: #1c8a8c;
      box-shadow: 0 0 0 3px rgb(28 138 140 / 12%);
    }

    &::placeholder {
      opacity: 0.45;
    }
  }

  small {
    color: var(--color-text);
    opacity: 0.55;
    font-size: 0.64rem;
    line-height: 1.45;
  }
}

.switch-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 0.85rem;
}

.switch {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  color: var(--color-text);
  font-size: 0.72rem;
  cursor: pointer;
  user-select: none;

  input {
    accent-color: #1b8b8c;
  }
}

.form-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
}

.alert {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  margin-top: 0.85rem;
  padding: 0.65rem 0.75rem;
  border-radius: 0.55rem;
  font-size: 0.76rem;
  line-height: 1.5;

  &--error {
    color: #a13f3f;
    background: rgb(189 74 74 / 10%);
    border: 1px solid rgb(189 74 74 / 20%);
  }
}

.result {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;

  &__status {
    display: flex;
    align-items: flex-start;
    gap: 0.65rem;
    padding: 0.75rem;
    border: 1px solid rgb(34 144 119 / 26%);
    border-radius: 0.7rem;
    background: rgb(43 154 128 / 8%);

    &.is-blocked {
      border-color: rgb(185 81 81 / 28%);
      background: rgb(185 81 81 / 8%);
    }

    strong {
      color: var(--color-heading);
      font-size: 0.82rem;
    }

    p {
      margin: 0.2rem 0 0;
      font-size: 0.7rem;
      line-height: 1.5;
      opacity: 0.7;
    }
  }

  &__status-icon {
    color: #1e9275;
    font-size: 1.15rem;
    line-height: 1;

    .is-blocked & {
      color: #b55858;
    }
  }

  &__issues {
    padding: 0.7rem 0.75rem;
    border: 1px solid var(--color-border);
    border-radius: 0.6rem;

    &--conflict {
      border-color: rgb(185 81 81 / 24%);
      background: rgb(185 81 81 / 4%);
    }

    h3 {
      margin: 0 0 0.35rem;
      color: var(--color-heading);
      font-size: 0.75rem;
    }

    ul {
      margin: 0;
      padding-left: 1.1rem;
      font-size: 0.7rem;
      line-height: 1.55;
    }
  }

  &__section {
    min-width: 0;
    padding-top: 0.2rem;

    h3 {
      margin: 0 0 0.4rem;
      color: var(--color-heading);
      font-size: 0.78rem;
    }
  }

  &__section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.6rem;
    margin-bottom: 0.4rem;

    h3 {
      margin: 0;
    }
  }

  &__code {
    margin: 0;
    padding: 0.75rem;
    overflow-x: auto;
    border: 1px solid var(--color-border);
    border-radius: 0.55rem;
    color: #dcebf6;
    background: #132235;
    font-family: 'Cascadia Code', 'Fira Code', Consolas, monospace;
    font-size: 0.68rem;
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;

    &--prd {
      max-height: 22rem;
      overflow-y: auto;
    }
  }
}

.mini-button {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.25rem 0.45rem;
  border: 1px solid var(--color-border);
  border-radius: 0.4rem;
  color: var(--color-text);
  background: transparent;
  font-size: 0.65rem;
  cursor: pointer;

  i {
    color: #188c87;
  }
}

.path-list {
  display: grid;
  grid-template-columns: max-content minmax(0, 1fr);
  gap: 0.35rem 0.65rem;
  margin: 0;
  font-size: 0.68rem;

  dt {
    color: var(--color-text);
    opacity: 0.55;
  }

  dd {
    min-width: 0;
    margin: 0;
  }

  code {
    padding: 0.1rem 0.3rem;
    border-radius: 0.3rem;
    background: color-mix(in srgb, var(--color-background-mute) 75%, transparent);
    font-family: 'Cascadia Code', 'Fira Code', Consolas, monospace;
    overflow-wrap: anywhere;
  }
}

.step-list,
.check-list {
  margin: 0;
  padding-left: 1.15rem;
  font-size: 0.7rem;
  line-height: 1.55;
}

.step-list li {
  margin: 0.35rem 0;
}

.check-list {
  display: grid;
  gap: 0.35rem;
  padding-left: 0;

  li {
    display: flex;
    align-items: flex-start;
    gap: 0.4rem;
    list-style: none;
  }

  i {
    margin-top: 0.15rem;
    color: #1b8d7e;
  }
}

.copy-error {
  margin: 0;
  color: #b65b5b;
  font-size: 0.7rem;
}

@media (max-width: 620px) {
  .field-grid {
    grid-template-columns: 1fr;
  }

  .path-list {
    grid-template-columns: 1fr;
    gap: 0.15rem;

    dt {
      margin-top: 0.45rem;
    }
  }
}
</style>
