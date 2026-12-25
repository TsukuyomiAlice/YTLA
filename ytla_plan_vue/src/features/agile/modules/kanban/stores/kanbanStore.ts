import { defineStore } from 'pinia'
import { KanbanService } from '@/features/agile/modules/kanban/services/kanbanService.ts'
import type {
  KanbanAgent,
  KanbanAgentDraft,
  KanbanBoardChoice,
  KanbanBoardData,
  KanbanDiscoveryOptions,
  KanbanEvent,
  KanbanFilter,
  KanbanForm,
  KanbanItem,
  KanbanItemDetail,
  KanbanLaneView,
  KanbanPriority,
  KanbanProvider,
  KanbanScopeType,
  KanbanStatus,
  KanbanTransferAudit,
  KanbanTransferMode,
  KanbanTransferResult,
} from '@/features/agile/modules/kanban/definitions/kanbanTypes.ts'
import {
  agentPayloadFromDraft,
  createAgentDraft,
  normalizeAgentDraft,
  parseKanbanTags,
} from '@/features/agile/modules/kanban/utils/kanbanFormat.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const kanbanService = new KanbanService(API_BASE)

type SubMode = 'home' | 'detail' | 'new' | 'edit' | 'settings' | 'transfer'

function emptyForm(): KanbanForm {
  return {
    title: '',
    body: '',
    kind: 'request',
    priority: 'medium',
    tags: '',
    needsResponse: true,
    assignedAgent: '',
  }
}

function formFromItem(item: KanbanItemDetail): KanbanForm {
  return {
    title: item.title,
    body: item.body,
    kind: item.kind,
    priority: item.priority,
    tags: item.tags,
    needsResponse: false,
    assignedAgent: item.assigned_agent || '',
  }
}

function priorityRank(priority: string): number {
  const weights: Record<string, number> = { low: 1, medium: 2, high: 3, urgent: 4 }
  return weights[priority] || 0
}

export function boardChoiceKey(choice: KanbanBoardChoice): string {
  if (choice.kind === 'harness_board') return 'harness_board'
  return `kanban:${choice.board_id}`
}

export const useKanbanStore = defineStore('kanban', {
  state: () => ({
    planId: 0,
    moduleId: 0,
    contextReady: false,
    initializing: false,
    loading: false,
    error: null as string | null,

    initialized: false,
    board: null as KanbanBoardData['board'] | null,
    scope: null as KanbanBoardData['scope'] | null,
    lanes: [] as KanbanBoardData['lanes'],
    kinds: [] as KanbanBoardData['kinds'],
    priorities: [] as KanbanBoardData['priorities'],
    items: [] as KanbanItem[],
    summary: null as KanbanBoardData['summary'] | null,
    aiAgents: [] as KanbanAgent[],
    aiProviders: [] as KanbanProvider[],
    options: null as KanbanDiscoveryOptions | null,
    optionsLoading: false,

    filter: 'all' as KanbanFilter,
    searchQuery: '',
    selectedIds: [] as number[],

    // Wizard
    wizardSeeded: false,
    wizardName: '',
    wizardDescription: '',
    wizardScopeType: 'generic' as KanbanScopeType,
    wizardScopeFeature: '',
    wizardScopeSubtype: '',
    wizardAgents: [] as KanbanAgentDraft[],
    wizardSaving: false,
    wizardError: null as string | null,

    // Sub panel
    subMode: 'home' as SubMode,
    selectedItemId: null as number | null,
    selectedItem: null as KanbanItemDetail | null,
    detailLoading: false,
    detailError: null as string | null,
    form: emptyForm(),
    saving: false,
    saveError: null as string | null,

    // Settings
    settingsName: '',
    settingsDescription: '',
    settingsSaving: false,
    settingsError: null as string | null,
    settingsSavedAt: null as string | null,
    providerEditingId: null as number | null,
    providerName: '',
    providerDisplayName: '',
    providerVersions: '',
    providerSaving: false,
    providerError: null as string | null,
    agentEditingId: null as number | null,
    agentDraft: null as KanbanAgentDraft | null,
    agentSaving: false,
    agentError: null as string | null,

    // Transfer
    transferTargets: [] as KanbanBoardChoice[],
    transferTargetKey: '',
    transferMode: 'copy' as KanbanTransferMode,
    transferSelectedIds: [] as number[],
    transferLoading: false,
    transferBusy: false,
    transferError: null as string | null,
    transferResult: null as KanbanTransferResult | null,
    transfers: [] as KanbanTransferAudit[],
    transfersLoading: false,
  }),

  getters: {
    filteredItems(state): KanbanItem[] {
      const query = state.searchQuery.trim().toLowerCase()
      return state.items.filter((item) => {
        let matchesFilter = true
        if (state.filter === 'agent') {
          matchesFilter = item.waiting_on === 'agent' && item.status !== 'done'
        } else if (state.filter === 'human') {
          matchesFilter = item.waiting_on === 'human' && item.status !== 'done'
        } else if (state.filter === 'ai_ideas') {
          matchesFilter = item.kind === 'idea' && item.author !== 'human'
        }
        if (!matchesFilter) return false
        if (!query) return true
        return [item.title, item.body, item.tags, item.author, item.kind, item.assigned_agent]
          .join(' ')
          .toLowerCase()
          .includes(query)
      })
    },

    boardLanes(state): KanbanLaneView[] {
      return [...state.lanes]
        .sort((left, right) => left.order - right.order)
        .map((lane) => ({
          lane,
          items: this.filteredItems.filter((item) => item.status === lane.key),
        }))
    },

    filterCounts(state): Record<KanbanFilter, number> {
      return {
        all: state.items.length,
        agent: state.items.filter(
          (item) => item.waiting_on === 'agent' && item.status !== 'done',
        ).length,
        human: state.items.filter(
          (item) => item.waiting_on === 'human' && item.status !== 'done',
        ).length,
        ai_ideas: state.items.filter(
          (item) => item.kind === 'idea' && item.author !== 'human',
        ).length,
      }
    },

    agentQueue(state): KanbanItem[] {
      return state.items
        .filter((item) => item.waiting_on === 'agent' && item.status !== 'done')
        .sort((left, right) => {
          const delta = priorityRank(right.priority) - priorityRank(left.priority)
          return delta !== 0 ? delta : right.item_id - left.item_id
        })
    },

    humanQueue(state): KanbanItem[] {
      return state.items
        .filter((item) => item.waiting_on === 'human' && item.status !== 'done')
        .sort((left, right) => {
          const delta = priorityRank(right.priority) - priorityRank(left.priority)
          return delta !== 0 ? delta : right.item_id - left.item_id
        })
    },

    aiIdeas(state): KanbanItem[] {
      return state.items
        .filter((item) => item.kind === 'idea' && item.author !== 'human')
        .sort((left, right) => right.item_id - left.item_id)
    },

    enabledAgents(state): KanbanAgent[] {
      return state.aiAgents.filter((agent) => agent.enabled)
    },

    features(state) {
      return state.options?.features || []
    },

    moduleSubtypes(state) {
      return state.options?.module_subtypes || []
    },

    cardTypes(state) {
      return state.options?.card_types || []
    },

    cardSubtypes(state) {
      return state.options?.card_subtypes || []
    },

    wizardModuleSubtypeOptions(state): string[] {
      return state.options?.module_subtypes
        .filter((item) => item.module_type === state.wizardScopeFeature)
        .map((item) => item.module_sub_type) || []
    },

    wizardCardSubtypeOptions(state): string[] {
      return state.options?.card_subtypes
        .filter((item) => item.card_type === state.wizardScopeFeature)
        .map((item) => item.card_sub_type) || []
    },

    transferCandidates(state): KanbanBoardChoice[] {
      return state.transferTargets.filter(
        (choice) =>
          choice.initialized &&
          !choice.is_source &&
          (choice.kind === 'harness_board' || choice.board_id !== state.board?.board_id),
      )
    },
  },

  actions: {
    errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },

    setContext(planId: number, moduleId: number) {
      const changed = this.planId !== planId || this.moduleId !== moduleId
      this.planId = planId
      this.moduleId = moduleId
      if (!changed) return
      this.contextReady = false
      this.initialized = false
      this.board = null
      this.scope = null
      this.lanes = []
      this.kinds = []
      this.priorities = []
      this.items = []
      this.summary = null
      this.aiAgents = []
      this.aiProviders = []
      this.options = null
      this.filter = 'all'
      this.searchQuery = ''
      this.selectedIds = []
      this.selectedItemId = null
      this.selectedItem = null
      this.subMode = 'home'
      this.form = emptyForm()
      this.error = null
      this.detailError = null
      this.saveError = null
      this.wizardSeeded = false
      this.wizardName = ''
      this.wizardDescription = ''
      this.wizardScopeType = 'generic'
      this.wizardScopeFeature = ''
      this.wizardScopeSubtype = ''
      this.wizardAgents = []
      this.wizardError = null
      this.transferTargets = []
      this.transferTargetKey = ''
      this.transferSelectedIds = []
      this.transferResult = null
      this.transferError = null
      this.transfers = []
      this.resetProviderForm()
      this.resetAgentForm()
    },

    assignBoardData(data: KanbanBoardData) {
      this.initialized = data.initialized
      this.board = data.board
      this.scope = data.scope
      this.lanes = data.lanes
      this.kinds = data.kinds
      this.priorities = data.priorities
      this.items = data.items
      this.summary = data.summary
      this.aiAgents = data.ai_agents
      this.aiProviders = data.ai_providers
    },

    async loadOptions(force = false) {
      if (this.optionsLoading) return
      if (this.options && !force) return
      this.optionsLoading = true
      try {
        this.options = await kanbanService.getOptions()
      } catch (error) {
        this.error = this.errorMessage(error, '加载范围/供应商选项失败')
      } finally {
        this.optionsLoading = false
      }
    },

    async fetchBoard(showLoading = true) {
      if (showLoading) this.loading = true
      this.error = null
      try {
        const data = await kanbanService.getBoard(this.planId, this.moduleId)
        this.assignBoardData(data)
        if (!data.initialized && !this.wizardSeeded) {
          this.wizardName = data.board.name || ''
          this.wizardDescription = data.board.description || ''
          this.wizardScopeType = 'generic'
          this.wizardScopeFeature = ''
          this.wizardScopeSubtype = ''
          this.wizardAgents = []
          this.wizardSeeded = true
        }
      } catch (error) {
        this.error = this.errorMessage(error, '看板加载失败')
        throw error
      } finally {
        if (showLoading) this.loading = false
      }
    },

    async initialize(force = false) {
      if (this.initializing) return
      if (this.contextReady && !force) return
      if (!this.planId || !this.moduleId) {
        this.error = '无法识别当前 Plan 或 Module 上下文'
        return
      }
      this.initializing = true
      this.loading = true
      this.error = null
      try {
        await this.fetchBoard(false)
        if (!this.initialized) {
          await this.loadOptions()
        }
        this.contextReady = true
      } catch {
        // error already recorded
      } finally {
        this.loading = false
        this.initializing = false
      }
    },

    async refresh() {
      if (!this.contextReady) {
        await this.initialize(true)
        return
      }
      try {
        await this.fetchBoard(true)
        if (this.selectedItemId !== null && this.initialized) {
          await this.selectItem(this.selectedItemId, false)
        }
      } catch {
        // error banner handles
      }
    },

    updateFilter(filter: KanbanFilter) {
      this.filter = filter
    },

    updateSearch(value: string) {
      this.searchQuery = value
    },

    toggleSelected(itemId: number) {
      if (this.selectedIds.includes(itemId)) {
        this.selectedIds = this.selectedIds.filter((id) => id !== itemId)
      } else {
        this.selectedIds = [...this.selectedIds, itemId]
      }
    },

    clearSelection() {
      this.selectedIds = []
    },

    // ---- Wizard ----
    setWizardScopeType(scopeType: KanbanScopeType) {
      this.wizardScopeType = scopeType
      this.wizardScopeFeature = ''
      this.wizardScopeSubtype = ''
      if (scopeType === 'feature' && this.features.length) {
        this.wizardScopeFeature = this.features[0].key
      } else if (scopeType === 'module_subtype') {
        this.wizardScopeFeature = this.features[0]?.key || ''
        this.wizardScopeSubtype = this.features[0]?.module_subtypes?.[0] || ''
      } else if (scopeType === 'card_type' && this.cardTypes.length) {
        this.wizardScopeFeature = this.cardTypes[0].key
      } else if (scopeType === 'card_subtype') {
        this.wizardScopeFeature = this.cardTypes[0]?.key || ''
        this.wizardScopeSubtype = this.cardTypes[0]?.subtypes?.[0] || ''
      }
    },

    setWizardScopeFeature(value: string) {
      this.wizardScopeFeature = value
      if (this.wizardScopeType === 'module_subtype') {
        this.wizardScopeSubtype = this.wizardModuleSubtypeOptions[0] || ''
      } else if (this.wizardScopeType === 'card_subtype') {
        this.wizardScopeSubtype = this.wizardCardSubtypeOptions[0] || ''
      }
    },

    addWizardAgent() {
      const providers = this.options?.providers.map((item) => ({
        provider_id: 0,
        board_id: 0,
        name: item.name,
        display_name: item.display_name,
        versions: item.versions,
      })) || []
      this.wizardAgents = [...this.wizardAgents, createAgentDraft(providers)]
    },

    updateWizardAgent(index: number, value: KanbanAgentDraft) {
      const next = [...this.wizardAgents]
      if (value.is_default_responder) {
        for (let i = 0; i < next.length; i += 1) {
          if (i === index) continue
          next[i] = { ...next[i], is_default_responder: false }
        }
      }
      next[index] = value
      this.wizardAgents = next
    },

    removeWizardAgent(index: number) {
      this.wizardAgents = this.wizardAgents.filter((_, i) => i !== index)
    },

    async submitWizard(): Promise<boolean> {
      if (this.wizardSaving) return false
      this.wizardError = null
      if (!this.wizardName.trim()) {
        this.wizardError = '请填写看板名称'
        return false
      }
      let feature = ''
      let subtype = ''
      const scopeType = this.wizardScopeType
      if (scopeType === 'feature' || scopeType === 'module_subtype') {
        feature = this.wizardScopeFeature
      } else if (scopeType === 'card_type' || scopeType === 'card_subtype') {
        feature = this.wizardScopeFeature
      }
      if (scopeType === 'module_subtype' || scopeType === 'card_subtype') {
        subtype = this.wizardScopeSubtype
      }
      if (!['generic'].includes(scopeType) && !feature) {
        this.wizardError = '请选择范围目标'
        return false
      }
      if ((scopeType === 'module_subtype' || scopeType === 'card_subtype') && !subtype) {
        this.wizardError = '请选择 type-subtype'
        return false
      }
      this.wizardSaving = true
      try {
        const data = await kanbanService.initializeBoard(this.planId, this.moduleId, {
          name: this.wizardName.trim(),
          description: this.wizardDescription,
          scope_type: scopeType,
          scope_feature: feature,
          scope_subtype: subtype,
          ai_agents: this.wizardAgents.map(agentPayloadFromDraft),
        })
        this.assignBoardData(data)
        this.wizardError = null
        this.subMode = 'home'
        await this.loadOptions()
        return true
      } catch (error) {
        this.wizardError = this.errorMessage(error, '初始化看板失败')
        return false
      } finally {
        this.wizardSaving = false
      }
    },

    // ---- Items ----
    async selectItem(itemId: number, switchMode = true) {
      this.selectedItemId = itemId
      if (switchMode) {
        this.subMode = 'detail'
        this.selectedItem = null
      }
      this.detailError = null
      this.saveError = null
      this.detailLoading = true
      try {
        this.selectedItem = await kanbanService.getItem(this.planId, this.moduleId, itemId)
      } catch (error) {
        this.detailError = this.errorMessage(error, '条目加载失败')
      } finally {
        this.detailLoading = false
      }
    },

    startHome() {
      this.selectedItemId = null
      this.selectedItem = null
      this.detailError = null
      this.saveError = null
      this.subMode = 'home'
    },

    startNew() {
      if (!this.initialized) return
      this.form = emptyForm()
      this.selectedItemId = null
      this.selectedItem = null
      this.detailError = null
      this.saveError = null
      this.subMode = 'new'
    },

    startEdit() {
      if (!this.selectedItem) return
      this.form = formFromItem(this.selectedItem)
      this.saveError = null
      this.subMode = 'edit'
    },

    cancelForm() {
      this.saveError = null
      this.subMode = this.selectedItem ? 'detail' : 'home'
    },

    async createItem(): Promise<boolean> {
      this.saving = true
      this.saveError = null
      try {
        const created = await kanbanService.createItem(this.planId, this.moduleId, this.form)
        this.filter = 'all'
        this.searchQuery = ''
        await this.fetchBoard(false)
        await this.selectItem(created.item_id)
        return true
      } catch (error) {
        this.saveError = this.errorMessage(error, '创建条目失败')
        return false
      } finally {
        this.saving = false
      }
    },

    async updateItem(): Promise<boolean> {
      if (this.selectedItemId === null) return false
      this.saving = true
      this.saveError = null
      try {
        this.selectedItem = await kanbanService.updateItem(
          this.planId,
          this.moduleId,
          this.selectedItemId,
          this.form,
        )
        this.subMode = 'detail'
        await this.fetchBoard(false)
        return true
      } catch (error) {
        this.saveError = this.errorMessage(error, '更新条目失败')
        return false
      } finally {
        this.saving = false
      }
    },

    async saveForm(): Promise<boolean> {
      if (this.subMode === 'new') return this.createItem()
      if (this.subMode === 'edit') return this.updateItem()
      return false
    },

    async moveItem(itemId: number, status: KanbanStatus): Promise<boolean> {
      this.error = null
      try {
        const item = await kanbanService.moveItem(this.planId, this.moduleId, itemId, status)
        if (this.selectedItemId === itemId) {
          this.selectedItem = item
        }
        await this.fetchBoard(false)
        return true
      } catch (error) {
        this.error = this.errorMessage(error, '移动条目失败')
        return false
      }
    },

    async addComment(body: string, notifyAgent: boolean): Promise<boolean> {
      if (this.selectedItemId === null) return false
      this.saving = true
      this.saveError = null
      try {
        const result = await kanbanService.addComment(
          this.planId,
          this.moduleId,
          this.selectedItemId,
          body,
          notifyAgent,
        )
        this.selectedItem = result.item
        await this.fetchBoard(false)
        return true
      } catch (error) {
        this.saveError = this.errorMessage(error, '回复失败')
        return false
      } finally {
        this.saving = false
      }
    },

    async assignAgent(identity: string): Promise<boolean> {
      if (this.selectedItemId === null) return false
      this.error = null
      try {
        this.selectedItem = await kanbanService.assignAgent(
          this.planId,
          this.moduleId,
          this.selectedItemId,
          identity,
        )
        await this.fetchBoard(false)
        return true
      } catch (error) {
        this.error = this.errorMessage(error, '指派 AI 失败')
        return false
      }
    },

    // ---- Settings ----
    async startSettings() {
      this.subMode = 'settings'
      this.settingsName = this.board?.name || ''
      this.settingsDescription = this.board?.description || ''
      this.settingsError = null
      this.settingsSavedAt = null
      this.resetProviderForm()
      this.resetAgentForm()
      await this.loadTransferAudits()
    },

    async saveSettings(): Promise<boolean> {
      this.settingsSaving = true
      this.settingsError = null
      try {
        const data = await kanbanService.updateSettings(this.planId, this.moduleId, {
          name: this.settingsName.trim(),
          description: this.settingsDescription,
        })
        this.assignBoardData(data)
        this.settingsSavedAt = new Date().toISOString()
        return true
      } catch (error) {
        this.settingsError = this.errorMessage(error, '保存看板设置失败')
        return false
      } finally {
        this.settingsSaving = false
      }
    },

    resetProviderForm() {
      this.providerEditingId = null
      this.providerName = ''
      this.providerDisplayName = ''
      this.providerVersions = ''
      this.providerError = null
    },

    editProvider(provider: KanbanProvider) {
      this.providerEditingId = provider.provider_id
      this.providerName = provider.name
      this.providerDisplayName = provider.display_name
      this.providerVersions = provider.versions.join(', ')
      this.providerError = null
    },

    async saveProvider(): Promise<boolean> {
      if (this.providerSaving) return false
      this.providerError = null
      const name = this.providerName.trim()
      if (!name) {
        this.providerError = '请填写供应商标识'
        return false
      }
      const versions = this.providerVersions
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean)
      this.providerSaving = true
      try {
        if (this.providerEditingId !== null) {
          await kanbanService.updateProvider(this.planId, this.moduleId, this.providerEditingId, {
            display_name: this.providerDisplayName.trim() || name,
            versions,
          })
        } else {
          await kanbanService.createProvider(this.planId, this.moduleId, {
            name,
            display_name: this.providerDisplayName.trim() || name,
            versions,
          })
        }
        await this.fetchBoard(false)
        this.resetProviderForm()
        return true
      } catch (error) {
        this.providerError = this.errorMessage(error, '保存供应商失败')
        return false
      } finally {
        this.providerSaving = false
      }
    },

    async deleteProvider(providerId: number): Promise<boolean> {
      this.providerError = null
      try {
        await kanbanService.deleteProvider(this.planId, this.moduleId, providerId)
        await this.fetchBoard(false)
        if (this.providerEditingId === providerId) this.resetProviderForm()
        return true
      } catch (error) {
        this.providerError = this.errorMessage(error, '删除供应商失败')
        return false
      }
    },

    resetAgentForm() {
      this.agentEditingId = null
      this.agentDraft = null
      this.agentError = null
    },

    startNewAgent() {
      this.agentEditingId = null
      this.agentDraft = createAgentDraft(this.aiProviders)
      this.agentError = null
    },

    startEditAgent(agent: KanbanAgent) {
      this.agentEditingId = agent.agent_id
      this.agentDraft = normalizeAgentDraft(agent)
      this.agentError = null
    },

    updateAgentDraft(value: KanbanAgentDraft) {
      this.agentDraft = value
    },

    async saveAgent(): Promise<boolean> {
      if (!this.agentDraft || this.agentSaving) return false
      this.agentError = null
      const payload = agentPayloadFromDraft(this.agentDraft)
      if (!payload.name || !payload.identity || !payload.provider || !payload.version) {
        this.agentError = '请填写 AI 名称、身份、供应商和版本'
        return false
      }
      this.agentSaving = true
      try {
        if (this.agentEditingId !== null) {
          await kanbanService.updateAgent(this.planId, this.moduleId, this.agentEditingId, payload)
        } else {
          await kanbanService.createAgent(this.planId, this.moduleId, payload)
        }
        await this.fetchBoard(false)
        this.resetAgentForm()
        return true
      } catch (error) {
        this.agentError = this.errorMessage(error, '保存 AI 配置失败')
        return false
      } finally {
        this.agentSaving = false
      }
    },

    async deleteAgent(agentId: number): Promise<boolean> {
      this.agentError = null
      try {
        await kanbanService.deleteAgent(this.planId, this.moduleId, agentId)
        await this.fetchBoard(false)
        if (this.agentEditingId === agentId) this.resetAgentForm()
        return true
      } catch (error) {
        this.agentError = this.errorMessage(error, '删除 AI 配置失败')
        return false
      }
    },

    async loadTransferAudits() {
      this.transfersLoading = true
      try {
        this.transfers = await kanbanService.getTransfers(this.planId, this.moduleId, 50)
      } catch {
        this.transfers = []
      } finally {
        this.transfersLoading = false
      }
    },

    // ---- Transfer ----
    async loadTransferTargets() {
      this.transferLoading = true
      this.transferError = null
      try {
        const targets = await kanbanService.getBoards(
          this.planId,
          this.moduleId,
          'kanban',
          this.board?.board_id ?? null,
        )
        const seen = new Set<string>()
        this.transferTargets = targets.filter((choice) => {
          const key = boardChoiceKey(choice)
          if (seen.has(key)) return false
          seen.add(key)
          return true
        })
        if (!this.transferCandidates.some((b) => boardChoiceKey(b) === this.transferTargetKey)) {
          const preferred =
            this.transferCandidates.find(
              (choice) => choice.kind === 'kanban' && choice.plan_id === this.planId,
            ) || this.transferCandidates[0]
          this.transferTargetKey = preferred ? boardChoiceKey(preferred) : ''
        }
      } catch (error) {
        this.transferError = this.errorMessage(error, '加载迁移目标失败')
      } finally {
        this.transferLoading = false
      }
    },

    async startTransfer(itemIds?: number[]) {
      this.subMode = 'transfer'
      this.transferResult = null
      this.transferError = null
      if (itemIds && itemIds.length) {
        this.transferSelectedIds = [...new Set(itemIds)]
      } else if (this.selectedIds.length) {
        this.transferSelectedIds = [...this.selectedIds]
      } else if (this.selectedItemId !== null) {
        this.transferSelectedIds = [this.selectedItemId]
      } else {
        this.transferSelectedIds = []
      }
      await this.loadTransferTargets()
    },

    toggleTransferItem(itemId: number) {
      if (this.transferSelectedIds.includes(itemId)) {
        this.transferSelectedIds = this.transferSelectedIds.filter((id) => id !== itemId)
      } else {
        this.transferSelectedIds = [...this.transferSelectedIds, itemId]
      }
    },

    setTransferMode(mode: KanbanTransferMode) {
      this.transferMode = mode
    },

    setTransferTarget(key: string) {
      this.transferTargetKey = key
    },

    async submitTransfer(): Promise<boolean> {
      if (this.transferBusy) return false
      this.transferError = null
      if (!this.transferSelectedIds.length) {
        this.transferError = '请至少选择一条要迁移的数据'
        return false
      }
      if (!this.transferTargetKey) {
        this.transferError = '请选择目标看板'
        return false
      }
      const target = this.transferTargetKey === 'harness_board'
        ? { kind: 'harness_board' }
        : { kind: 'kanban', board_id: Number(this.transferTargetKey.split(':')[1]) }
      this.transferBusy = true
      try {
        const result = await kanbanService.transfer({
          source: { kind: 'kanban', plan_id: this.planId, module_id: this.moduleId },
          target,
          item_ids: [...this.transferSelectedIds],
          mode: this.transferMode,
          actor: 'human',
        })
        this.transferResult = result
        this.selectedIds = []
        this.transferSelectedIds = []
        await this.fetchBoard(false)
        if (this.selectedItemId !== null && this.initialized) {
          await this.selectItem(this.selectedItemId, false)
        }
        await this.loadTransferAudits()
        return true
      } catch (error) {
        this.transferError = this.errorMessage(error, '迁移失败')
        return false
      } finally {
        this.transferBusy = false
      }
    },

    cancelTransfer() {
      this.transferResult = null
      this.transferError = null
      this.subMode = this.selectedItem ? 'detail' : 'home'
    },

    // Utility for detail events
    eventDetailText(event: KanbanEvent): string {
      try {
        return JSON.stringify(event.detail)
      } catch {
        return ''
      }
    },

    parseTags(tags: string): string[] {
      return parseKanbanTags(tags)
    },

    priorityValue(priority: KanbanPriority | string): number {
      return priorityRank(priority)
    },
  },
})
