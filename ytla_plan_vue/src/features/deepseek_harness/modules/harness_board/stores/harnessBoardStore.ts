import { defineStore } from 'pinia'
import { HarnessBoardService } from '@/features/deepseek_harness/modules/harness_board/services/harnessBoardService.ts'
import type {
  BoardData,
  BoardForm,
  BoardItem,
  BoardItemDetail,
  BoardLaneView,
  BoardProtocol,
  BoardStatus,
  BoardFilter,
  BoardTransferResult,
  BoardTransferTarget,
} from '@/features/deepseek_harness/modules/harness_board/definitions/harnessBoardTypes.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const boardService = new HarnessBoardService(API_BASE)

type SubMode = 'home' | 'detail' | 'new' | 'edit' | 'protocol' | 'transfer'

function emptyForm(): BoardForm {
  return {
    title: '',
    body: '',
    kind: 'request',
    priority: 'medium',
    tags: '',
    needsResponse: true,
  }
}

function formFromItem(item: BoardItemDetail): BoardForm {
  return {
    title: item.title,
    body: item.body,
    kind: item.kind,
    priority: item.priority,
    tags: item.tags,
    needsResponse: false,
  }
}

function priorityRank(priority: string): number {
  const weights: Record<string, number> = { low: 1, medium: 2, high: 3, urgent: 4 }
  return weights[priority] || 0
}

export const useHarnessBoardStore = defineStore('harnessBoard', {
  state: () => ({
    meta: null as BoardData['meta'] | null,
    lanes: [] as BoardData['lanes'],
    kinds: [] as BoardData['kinds'],
    priorities: [] as BoardData['priorities'],
    items: [] as BoardItem[],
    summary: null as BoardData['summary'] | null,
    loading: false,
    initialized: false,
    initializing: false,
    error: null as string | null,
    searchQuery: '',
    filter: 'all' as BoardFilter,
    selectedItemId: null as number | null,
    selectedItem: null as BoardItemDetail | null,
    detailLoading: false,
    detailError: null as string | null,
    subMode: 'home' as SubMode,
    form: emptyForm(),
    saving: false,
    saveError: null as string | null,
    protocol: null as BoardProtocol | null,
    protocolLoading: false,
    protocolError: null as string | null,
    transferTargets: [] as BoardTransferTarget[],
    transferLoading: false,
    transferSelectedIds: [] as number[],
    transferTargetKey: '',
    transferMode: 'copy' as 'copy' | 'move',
    transferBusy: false,
    transferError: null as string | null,
    transferResult: null as BoardTransferResult | null,
  }),

  getters: {
    filteredItems(state): BoardItem[] {
      const query = state.searchQuery.trim().toLowerCase()
      return state.items.filter((item) => {
        let matchesFilter = true
        if (state.filter === 'agent') {
          matchesFilter = item.waiting_on === 'agent' && item.status !== 'done'
        } else if (state.filter === 'human') {
          matchesFilter = item.waiting_on === 'human' && item.status !== 'done'
        } else if (state.filter === 'ideas') {
          matchesFilter = item.author === 'deepseek_harness' && item.kind === 'idea'
        }

        if (!matchesFilter) return false
        if (!query) return true
        return [item.title, item.body, item.tags, item.author, item.kind]
          .join(' ')
          .toLowerCase()
          .includes(query)
      })
    },

    boardLanes(): BoardLaneView[] {
      return [...this.lanes]
        .sort((left, right) => left.order - right.order)
        .map((lane) => ({
          lane,
          items: this.filteredItems.filter((item) => item.status === lane.key),
        }))
    },

    filterCounts(state): Record<BoardFilter, number> {
      return {
        all: state.items.length,
        agent: state.items.filter(
          (item) => item.waiting_on === 'agent' && item.status !== 'done',
        ).length,
        human: state.items.filter(
          (item) => item.waiting_on === 'human' && item.status !== 'done',
        ).length,
        ideas: state.items.filter(
          (item) => item.author === 'deepseek_harness' && item.kind === 'idea',
        ).length,
      }
    },

    agentQueue(state): BoardItem[] {
      return state.items
        .filter((item) => item.waiting_on === 'agent' && item.status !== 'done')
        .sort((left, right) => {
          const delta = priorityRank(right.priority) - priorityRank(left.priority)
          return delta !== 0 ? delta : right.item_id - left.item_id
        })
    },

    humanQueue(state): BoardItem[] {
      return state.items
        .filter((item) => item.waiting_on === 'human' && item.status !== 'done')
        .sort((left, right) => {
          const delta = priorityRank(right.priority) - priorityRank(left.priority)
          return delta !== 0 ? delta : right.item_id - left.item_id
        })
    },

    myIdeas(state): BoardItem[] {
      return state.items
        .filter(
          (item) => item.author === 'deepseek_harness' && item.kind === 'idea',
        )
        .sort((left, right) => right.item_id - left.item_id)
    },

    selectedItemTitle(state): string {
      return state.selectedItem?.title || ''
    },
  },

  actions: {
    errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },

    async fetchBoard(showLoading = true) {
      if (showLoading) this.loading = true
      this.error = null
      try {
        const data: BoardData = await boardService.getBoard()
        this.meta = data.meta
        this.lanes = data.lanes
        this.kinds = data.kinds
        this.priorities = data.priorities
        this.items = data.items
        this.summary = data.summary
        this.initialized = true
      } catch (error) {
        this.error = this.errorMessage(error, '看板加载失败')
        throw error
      } finally {
        if (showLoading) this.loading = false
      }
    },

    async initialize() {
      if (this.initialized || this.initializing) return
      this.initializing = true
      try {
        await this.fetchBoard(true)
      } catch {
        // The component renders `error`; initialization can be retried.
      } finally {
        this.initializing = false
      }
    },

    async refresh() {
      try {
        await this.fetchBoard(true)
        if (this.selectedItemId !== null) {
          await this.selectItem(this.selectedItemId)
        }
      } catch {
        // The top-level error banner handles this.
      }
    },

    updateFilter(filter: BoardFilter) {
      this.filter = filter
    },

    updateSearch(value: string) {
      this.searchQuery = value
    },

    clearError() {
      this.error = null
    },

    async selectItem(itemId: number) {
      this.selectedItemId = itemId
      this.subMode = 'detail'
      this.selectedItem = null
      this.detailError = null
      this.saveError = null
      this.detailLoading = true
      try {
        this.selectedItem = await boardService.getItem(itemId)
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
      this.transferError = null
      this.transferResult = null
      this.subMode = 'home'
    },

    startNew() {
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
      if (this.selectedItem) {
        this.subMode = 'detail'
      } else {
        this.subMode = 'home'
      }
    },

    async createItem(): Promise<boolean> {
      this.saving = true
      this.saveError = null
      try {
        const created = await boardService.createItem(this.form)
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
        this.selectedItem = await boardService.updateItem(this.selectedItemId, this.form)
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

    async moveItem(itemId: number, status: BoardStatus): Promise<boolean> {
      this.error = null
      try {
        const item = await boardService.moveItem(itemId, status)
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
        const result = await boardService.addComment(this.selectedItemId, {
          body,
          notify_agent: notifyAgent,
        })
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

    async loadProtocol() {
      this.protocolLoading = true
      this.protocolError = null
      try {
        this.protocol = await boardService.getProtocol()
      } catch (error) {
        this.protocolError = this.errorMessage(error, 'Agent 协议加载失败')
      } finally {
        this.protocolLoading = false
      }
    },

    async startProtocol() {
      this.selectedItemId = null
      this.selectedItem = null
      this.detailError = null
      this.saveError = null
      this.subMode = 'protocol'
      if (!this.protocol) {
        await this.loadProtocol()
      }
    },

    cancelProtocol() {
      this.subMode = 'home'
    },

    async loadTransferTargets() {
      this.transferLoading = true
      this.transferError = null
      try {
        const targets = await boardService.getTransferTargets()
        const seen = new Set<string>()
        this.transferTargets = targets.filter((target) => {
          const key =
            target.kind === 'harness_board' ? 'harness_board' : `kanban:${target.board_id}`
          if (!target.initialized || target.is_source || seen.has(key)) return false
          seen.add(key)
          return true
        })
        if (
          !this.transferTargets.some(
            (target) =>
              (target.kind === 'harness_board' ? 'harness_board' : `kanban:${target.board_id}`) ===
              this.transferTargetKey,
          )
        ) {
          const first = this.transferTargets[0]
          this.transferTargetKey = first
            ? first.kind === 'harness_board'
              ? 'harness_board'
              : `kanban:${first.board_id}`
            : ''
        }
      } catch (error) {
        this.transferError = this.errorMessage(error, '加载迁移目标失败')
      } finally {
        this.transferLoading = false
      }
    },

    async startTransfer(itemIds?: number[]) {
      this.transferResult = null
      this.transferError = null
      this.transferSelectedIds = itemIds && itemIds.length ? [...new Set(itemIds)] : []
      this.selectedItemId = null
      this.selectedItem = null
      this.subMode = 'transfer'
      await this.loadTransferTargets()
    },

    toggleTransferItem(itemId: number) {
      if (this.transferSelectedIds.includes(itemId)) {
        this.transferSelectedIds = this.transferSelectedIds.filter((id) => id !== itemId)
      } else {
        this.transferSelectedIds = [...this.transferSelectedIds, itemId]
      }
    },

    setTransferTarget(key: string) {
      this.transferTargetKey = key
    },

    setTransferMode(mode: 'copy' | 'move') {
      this.transferMode = mode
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
        ? { kind: 'harness_board' as const }
        : {
            kind: 'kanban' as const,
            board_id: Number(this.transferTargetKey.split(':')[1]),
          }
      this.transferBusy = true
      try {
        this.transferResult = await boardService.transferItems({
          item_ids: [...this.transferSelectedIds],
          target,
          mode: this.transferMode,
        })
        this.transferSelectedIds = []
        await this.fetchBoard(false)
        return true
      } catch (error) {
        this.transferError = this.errorMessage(error, '迁移失败')
        return false
      } finally {
        this.transferBusy = false
      }
    },

    cancelTransfer() {
      this.transferError = null
      this.transferResult = null
      this.subMode = 'home'
    },
  },
})
