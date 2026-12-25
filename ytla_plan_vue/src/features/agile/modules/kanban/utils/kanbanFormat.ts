import type {
  KanbanAgentDraft,
  KanbanAgentPayload,
  KanbanInstanceType,
  KanbanProvider,
} from '@/features/agile/modules/kanban/definitions/kanbanTypes.ts'

export const COLLABORATION_PERMISSIONS = [
  'read_board',
  'comment',
  'respond',
  'create_idea',
  'move_item',
  'join_waiting_queue',
] as const

export const RESERVED_IDENTITIES = ['human', 'system']

export function formatKanbanTime(value: string | null | undefined): string {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function parseKanbanTags(tags: string): string[] {
  return tags
    .split(',')
    .map((tag) => tag.trim())
    .filter(Boolean)
}

export function authorLabel(
  author: string,
  t: (key: string) => string,
  agents: Array<{ identity: string; name?: string }> = [],
): string {
  if (author === 'human') return t('agile.modules.kanban.authors.human')
  if (author === 'deepseek_harness') return t('agile.modules.kanban.authors.deepseek_harness')
  const agent = agents.find((item) => item.identity === author)
  if (agent?.name) return agent.name
  return author
}

export function createAgentDraft(providers: KanbanProvider[]): KanbanAgentDraft {
  const provider = providers[0]
  return {
    name: '',
    identity: '',
    provider: provider?.name || 'deepseek',
    version: provider?.versions?.[0] || 'deepseek-chat',
    instance_type: 'api',
    prompt: '',
    trigger_mode: 'all_events',
    permissions: {
      collaboration: [...COLLABORATION_PERMISSIONS],
      workspace_execute: false,
    },
    credential_ref: '',
    enabled: true,
    is_default_responder: false,
    agent_id: null,
  }
}

export function normalizeAgentDraft(value: any): KanbanAgentDraft {
  const permissions = value?.permissions || {}
  const instanceType = value?.instance_type === 'harness' ? 'harness' : 'api'
  const collaboration = Array.isArray(permissions.collaboration)
    ? permissions.collaboration
    : [...COLLABORATION_PERMISSIONS]
  return {
    agent_id: value?.agent_id ?? null,
    name: value?.name || '',
    identity: value?.identity || '',
    provider: value?.provider || 'deepseek',
    version: value?.version || '',
    instance_type: instanceType,
    prompt: value?.prompt || '',
    trigger_mode: value?.trigger_mode || 'all_events',
    permissions: {
      collaboration,
      workspace_execute: instanceType === 'harness'
        ? Boolean(permissions.workspace_execute)
        : false,
    },
    credential_ref: value?.credential_ref || '',
    enabled: value?.enabled !== false,
    is_default_responder: Boolean(value?.is_default_responder),
  }
}

export function agentPayloadFromDraft(draft: KanbanAgentDraft): KanbanAgentPayload {
  const instanceType: KanbanInstanceType = draft.instance_type === 'harness' ? 'harness' : 'api'
  return {
    name: draft.name.trim(),
    identity: draft.identity.trim(),
    provider: draft.provider.trim(),
    version: draft.version.trim(),
    instance_type: instanceType,
    prompt: draft.prompt,
    trigger_mode: draft.trigger_mode,
    permissions: {
      collaboration: [...draft.permissions.collaboration],
      workspace_execute: instanceType === 'harness'
        ? Boolean(draft.permissions.workspace_execute)
        : false,
    },
    credential_ref: draft.credential_ref.trim(),
    enabled: draft.enabled,
    is_default_responder: draft.is_default_responder,
  }
}
