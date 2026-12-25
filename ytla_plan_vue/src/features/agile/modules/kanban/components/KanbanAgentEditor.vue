<template>
  <div class="agent-editor">
    <div class="agent-editor__grid">
      <label class="field">
        <span>{{ $t('agile.modules.kanban.agent_editor.name') }}</span>
        <input
          :value="modelValue.name"
          type="text"
          maxlength="120"
          :placeholder="$t('agile.modules.kanban.agent_editor.name_placeholder')"
          @input="onTextInput('name', $event)"
        />
      </label>
      <label class="field">
        <span>{{ $t('agile.modules.kanban.agent_editor.identity') }}</span>
        <input
          :value="modelValue.identity"
          type="text"
          maxlength="64"
          placeholder="deepseek_harness"
          @input="onTextInput('identity', $event)"
        />
      </label>
      <label class="field">
        <span>{{ $t('agile.modules.kanban.agent_editor.provider') }}</span>
        <select
          :value="modelValue.provider"
          @change="onProviderChangeEvent"
        >
          <option v-for="option in providerOptions" :key="option.name" :value="option.name">
            {{ option.display_name || option.name }} ({{ option.name }})
          </option>
        </select>
      </label>
      <label class="field">
        <span>{{ $t('agile.modules.kanban.agent_editor.version') }}</span>
        <input
          :value="modelValue.version"
          type="text"
          maxlength="80"
          list="kanban-provider-versions"
          placeholder="deepseek-chat"
          @input="onTextInput('version', $event)"
        />
        <small v-if="currentProviderVersions.length" class="field__hint">
          {{ $t('agile.modules.kanban.agent_editor.available_versions') }}:
          {{ currentProviderVersions.join(', ') }}
        </small>
      </label>
      <label class="field">
        <span>{{ $t('agile.modules.kanban.agent_editor.instance_type') }}</span>
        <select
          :value="modelValue.instance_type"
          @change="onInstanceTypeChangeEvent"
        >
          <option v-for="option in instanceTypes" :key="option.key" :value="option.key">
            {{ option.title || option.key }}
          </option>
        </select>
      </label>
      <label class="field">
        <span>{{ $t('agile.modules.kanban.agent_editor.trigger_mode') }}</span>
        <select
          :value="modelValue.trigger_mode"
          @change="onTriggerModeChangeEvent"
        >
          <option v-for="option in triggerModes" :key="option.key" :value="option.key">
            {{ option.title || option.key }}
          </option>
        </select>
      </label>
    </div>

    <label class="field">
      <span>{{ $t('agile.modules.kanban.agent_editor.prompt') }}</span>
      <textarea
        :value="modelValue.prompt"
        rows="4"
        maxlength="20000"
        :placeholder="$t('agile.modules.kanban.agent_editor.prompt_placeholder')"
        @input="onTextInput('prompt', $event)"
      ></textarea>
    </label>

    <div class="agent-editor__grid">
      <label class="field">
        <span>{{ $t('agile.modules.kanban.agent_editor.credential_ref') }}</span>
        <input
          :value="modelValue.credential_ref"
          type="text"
          maxlength="200"
          :placeholder="$t('agile.modules.kanban.agent_editor.credential_ref_placeholder')"
          @input="onTextInput('credential_ref', $event)"
        />
        <small class="field__hint">{{ $t('agile.modules.kanban.agent_editor.credential_ref_hint') }}</small>
      </label>
    </div>

    <div class="agent-editor__checks">
      <label class="check">
        <input
          :checked="modelValue.enabled"
          type="checkbox"
          @change="onEnabledChange"
        />
        <span>{{ $t('agile.modules.kanban.agent_editor.enabled') }}</span>
      </label>
      <label class="check">
        <input
          :checked="modelValue.is_default_responder"
          type="checkbox"
          @change="onDefaultResponderChange"
        />
        <span>{{ $t('agile.modules.kanban.agent_editor.default_responder') }}</span>
      </label>
    </div>

    <div class="agent-editor__permissions">
      <p class="agent-editor__label">{{ $t('agile.modules.kanban.agent_editor.permissions') }}</p>
      <div class="permission-grid">
        <label v-for="permission in collaborationPermissions" :key="permission" class="check check--permission">
          <input
            :checked="modelValue.permissions.collaboration.includes(permission)"
            type="checkbox"
            @change="onPermissionChange(permission, $event)"
          />
          <span>{{ $t(`agile.modules.kanban.permissions.${permission}`) }}</span>
        </label>
        <label class="check check--permission" :class="{ 'is-disabled': modelValue.instance_type !== 'harness' }">
          <input
            :checked="modelValue.instance_type === 'harness' && modelValue.permissions.workspace_execute"
            type="checkbox"
            :disabled="modelValue.instance_type !== 'harness'"
            @change="onWorkspaceChange"
          />
          <span>{{ $t('agile.modules.kanban.permissions.workspace_execute') }}</span>
        </label>
      </div>
      <p class="agent-editor__hint">{{ $t('agile.modules.kanban.agent_editor.permission_hint') }}</p>
    </div>

    <div v-if="removable" class="agent-editor__footer">
      <button type="button" class="danger-button" @click="$emit('remove')">
        <i class="fa-solid fa-trash" aria-hidden="true"></i>
        {{ $t('agile.modules.kanban.agent_editor.remove') }}
      </button>
    </div>
    <datalist id="kanban-provider-versions">
      <option v-for="version in currentProviderVersions" :key="version" :value="version" />
    </datalist>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type {
  KanbanAgentDraft,
  KanbanInstanceType,
  KanbanTriggerMode,
} from '@/features/agile/modules/kanban/definitions/kanbanTypes.ts'
import { COLLABORATION_PERMISSIONS } from '@/features/agile/modules/kanban/utils/kanbanFormat.ts'

const props = defineProps<{
  modelValue: KanbanAgentDraft
  providers: Array<{ name: string; display_name?: string; versions: string[] }>
  triggerModes: Array<{ key: string; title: string; description?: string }>
  instanceTypes: Array<{ key: string; title: string; description?: string }>
  removable?: boolean
}>()

const emit = defineEmits<{
  (event: 'update:modelValue', value: KanbanAgentDraft): void
  (event: 'remove'): void
}>()

const collaborationPermissions = COLLABORATION_PERMISSIONS

const providerOptions = computed(() => {
  const options = props.providers.map((provider) => ({
    name: provider.name,
    display_name: provider.display_name || provider.name,
    versions: provider.versions || [],
  }))
  if (props.modelValue.provider && !options.some((item) => item.name === props.modelValue.provider)) {
    options.push({
      name: props.modelValue.provider,
      display_name: props.modelValue.provider,
      versions: [],
    })
  }
  return options
})

const currentProviderVersions = computed(() => {
  const provider = providerOptions.value.find((item) => item.name === props.modelValue.provider)
  return provider?.versions || []
})

function patch(fields: Partial<KanbanAgentDraft>) {
  emit('update:modelValue', { ...props.modelValue, ...fields })
}

function targetValue(event: Event): string {
  const target = event.target as HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement | null
  return target ? target.value : ''
}

function targetChecked(event: Event): boolean {
  const target = event.target as HTMLInputElement | null
  return Boolean(target?.checked)
}

function onTextInput(field: 'name' | 'identity' | 'version' | 'prompt' | 'credential_ref', event: Event) {
  patch({ [field]: targetValue(event) } as Partial<KanbanAgentDraft>)
}

function onProviderChangeEvent(event: Event) {
  const provider = targetValue(event)
  const found = providerOptions.value.find((item) => item.name === provider)
  const version = found?.versions?.length ? found.versions[0] : props.modelValue.version
  patch({ provider, version })
}

function onInstanceTypeChangeEvent(event: Event) {
  const instanceType = targetValue(event) === 'harness' ? 'harness' : 'api'
  patch({
    instance_type: instanceType as KanbanInstanceType,
    permissions: {
      ...props.modelValue.permissions,
      workspace_execute: instanceType === 'harness',
    },
  })
}

function onTriggerModeChangeEvent(event: Event) {
  patch({ trigger_mode: targetValue(event) as KanbanTriggerMode })
}

function onEnabledChange(event: Event) {
  patch({ enabled: targetChecked(event) })
}

function onDefaultResponderChange(event: Event) {
  patch({ is_default_responder: targetChecked(event) })
}

function onPermissionChange(permission: string, event: Event) {
  const checked = targetChecked(event)
  const current = props.modelValue.permissions.collaboration
  const collaboration = checked
    ? Array.from(new Set([...current, permission]))
    : current.filter((item) => item !== permission)
  patch({
    permissions: { ...props.modelValue.permissions, collaboration },
  })
}

function onWorkspaceChange(event: Event) {
  if (props.modelValue.instance_type !== 'harness') return
  patch({
    permissions: { ...props.modelValue.permissions, workspace_execute: targetChecked(event) },
  })
}
</script>

<style scoped lang="scss">
.agent-editor {
  display: grid;
  gap: 0.65rem;
  padding: 0.75rem;
  border: 1px solid var(--color-border);
  border-radius: 0.65rem;
  background: color-mix(in srgb, var(--color-background-soft) 72%, transparent);

  &__grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 0.55rem;
  }

  &__checks {
    display: flex;
    flex-wrap: wrap;
    gap: 0.9rem;
  }

  &__permissions {
    display: grid;
    gap: 0.35rem;
  }

  &__label {
    margin: 0;
    color: var(--color-heading);
    font-size: 0.68rem;
    font-weight: 700;
  }

  &__hint {
    margin: 0;
    color: var(--color-text);
    opacity: 0.65;
    font-size: 0.6rem;
    line-height: 1.45;
  }

  &__footer {
    display: flex;
    justify-content: flex-end;
  }
}

.field {
  display: grid;
  gap: 0.25rem;
  min-width: 0;
  color: var(--color-text);
  font-size: 0.66rem;

  > span {
    color: var(--color-heading);
    font-weight: 700;
  }

  input,
  select,
  textarea {
    width: 100%;
    min-width: 0;
    padding: 0.42rem 0.5rem;
    border: 1px solid var(--color-border);
    border-radius: 0.45rem;
    outline: none;
    color: var(--color-text);
    background: var(--color-background);
    font: inherit;
    font-size: 0.68rem;
    line-height: 1.45;
    box-sizing: border-box;

    &:focus {
      border-color: #168c87;
      box-shadow: 0 0 0 3px rgb(22 140 135 / 12%);
    }
  }

  textarea {
    resize: vertical;
  }

  &__hint {
    color: var(--color-text);
    opacity: 0.6;
    font-size: 0.58rem;
    line-height: 1.4;
  }
}

.permission-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 0.3rem 0.6rem;
}

.check {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  color: var(--color-text);
  font-size: 0.66rem;
  cursor: pointer;

  input {
    accent-color: #168c87;
  }

  &--permission {
    font-size: 0.62rem;
  }

  &.is-disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
}

.danger-button {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.35rem 0.55rem;
  border: 1px solid rgb(190 72 72 / 35%);
  border-radius: 0.45rem;
  color: #a13f3f;
  background: transparent;
  font: inherit;
  font-size: 0.64rem;
  cursor: pointer;
}
</style>
