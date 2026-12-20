import { defineStore } from 'pinia'
import { IdeaIncubatorService } from '@/features/dsh_lab/modules/idea_incubator/services/ideaIncubatorService.ts'
import type {
  IdeaIncubatorForm,
  IdeaIncubatorIdea,
  IdeaIncubatorImportResult,
  IdeaIncubatorOption,
  IdeaIncubatorPayload,
  IdeaIncubatorStats,
} from '@/features/dsh_lab/modules/idea_incubator/definitions/ideaIncubatorTypes.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const ideaIncubatorService = new IdeaIncubatorService(API_BASE)

type SubMode = 'home' | 'new' | 'detail' | 'edit'

function emptyForm(): IdeaIncubatorForm {
  return {
    title: '',
    category: 'feature',
    status: 'proposed',
    board_card_id: '',
    target_feature: '',
    notes: '',
  }
}

function formFromIdea(idea: IdeaIncubatorIdea): IdeaIncubatorForm {
  return {
    title: idea.title,
    category: idea.category,
    status: idea.status,
    board_card_id: idea.board_card_id === null ? '' : String(idea.board_card_id),
    target_feature: idea.target_feature,
    notes: idea.notes,
  }
}

export const useIdeaIncubatorStore = defineStore('ideaIncubator', {
  state: () => ({
    items: [] as IdeaIncubatorIdea[],
    statuses: [] as IdeaIncubatorOption[],
    categories: [] as IdeaIncubatorOption[],
    stats: { total: 0, by_status: {}, by_category: {} } as IdeaIncubatorStats,

    loading: false,
    initialized: false,
    initializing: false,
    error: null as string | null,

    statusFilter: 'all',
    categoryFilter: 'all',
    searchQuery: '',
    selectedItemId: null as number | null,
    subMode: 'home' as SubMode,

    form: emptyForm(),
    saving: false,
    saveError: null as string | null,

    transitioning: false,
    transitionError: null as string | null,

    deleting: false,
    deleteError: null as string | null,

    importing: false,
    importResult: null as IdeaIncubatorImportResult | null,
    importError: null as string | null,
  }),

  getters: {
    selectedItem(state): IdeaIncubatorIdea | null {
      if (state.selectedItemId === null) return null
      return state.items.find((item) => item.idea_id === state.selectedItemId) || null
    },

    statusOptions(state): IdeaIncubatorOption[] {
      return [...state.statuses].sort((left, right) => left.order - right.order)
    },

    categoryOptions(state): IdeaIncubatorOption[] {
      return [...state.categories].sort((left, right) => left.order - right.order)
    },

    filteredItems(state): IdeaIncubatorIdea[] {
      const query = state.searchQuery.trim().toLowerCase()
      return state.items.filter((item) => {
        if (state.statusFilter !== 'all' && item.status !== state.statusFilter) return false
        if (state.categoryFilter !== 'all' && item.category !== state.categoryFilter) return false
        if (!query) return true
        const boardCardText = item.board_card_id === null ? '' : String(item.board_card_id)
        return [item.title, item.notes, item.target_feature, boardCardText]
          .join(' ')
          .toLowerCase()
          .includes(query)
      })
    },

    statusCounts(state): Record<string, number> {
      const counts: Record<string, number> = { all: state.items.length }
      for (const option of state.statuses) {
        counts[option.key] = state.stats.by_status[option.key] ?? 0
      }
      return counts
    },

    categoryCounts(state): Record<string, number> {
      const counts: Record<string, number> = { all: state.items.length }
      for (const option of state.categories) {
        counts[option.key] = state.stats.by_category[option.key] ?? 0
      }
      return counts
    },
  },

  actions: {
    errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },

    async fetchIdeas(showLoading = true) {
      if (showLoading) this.loading = true
      this.error = null
      try {
        const data = await ideaIncubatorService.getIdeas()
        this.items = data.items
        this.statuses = data.statuses
        this.categories = data.categories
        this.stats = data.stats
        this.initialized = true
        if (
          this.selectedItemId !== null &&
          !this.items.some((item) => item.idea_id === this.selectedItemId)
        ) {
          this.selectedItemId = null
          if (this.subMode === 'detail' || this.subMode === 'edit') {
            this.subMode = 'home'
          }
        }
      } catch (error) {
        this.error = this.errorMessage(error, '点子孵化器加载失败')
        throw error
      } finally {
        if (showLoading) this.loading = false
      }
    },

    async initialize() {
      if (this.initialized || this.initializing) return
      this.initializing = true
      try {
        await this.fetchIdeas(true)
      } catch {
        // The component renders `error`; initialization can be retried.
      } finally {
        this.initializing = false
      }
    },

    async refresh() {
      try {
        await this.fetchIdeas(true)
      } catch {
        // The top-level error state handles this.
      }
    },

    async importFromBoard(): Promise<boolean> {
      this.importing = true
      this.importResult = null
      this.importError = null
      try {
        const result = await ideaIncubatorService.importFromBoard()
        this.importResult = result
        try {
          await this.fetchIdeas(false)
        } catch {
          // fetchIdeas records the list error; the import itself succeeded.
        }
        return true
      } catch (error) {
        this.importError = this.errorMessage(error, '从看板导入失败')
        return false
      } finally {
        this.importing = false
      }
    },

    clearImportNotice() {
      this.importResult = null
      this.importError = null
    },

    setStatusFilter(filter: string) {
      this.statusFilter = filter
    },

    setCategoryFilter(filter: string) {
      this.categoryFilter = filter
    },

    updateSearch(value: string) {
      this.searchQuery = value
    },

    selectIdea(ideaId: number) {
      if (!this.items.some((item) => item.idea_id === ideaId)) return
      this.selectedItemId = ideaId
      this.subMode = 'detail'
      this.saveError = null
      this.transitionError = null
      this.deleteError = null
    },

    startHome() {
      this.selectedItemId = null
      this.subMode = 'home'
      this.saveError = null
      this.transitionError = null
      this.deleteError = null
    },

    startNew() {
      this.form = emptyForm()
      this.selectedItemId = null
      this.subMode = 'new'
      this.saveError = null
      this.transitionError = null
      this.deleteError = null
    },

    startEdit() {
      const idea = this.selectedItem
      if (!idea) return
      this.form = formFromIdea(idea)
      this.subMode = 'edit'
      this.saveError = null
      this.transitionError = null
      this.deleteError = null
    },

    cancelForm() {
      this.saveError = null
      if (this.selectedItemId !== null) {
        this.subMode = 'detail'
      } else {
        this.subMode = 'home'
        this.form = emptyForm()
      }
    },

    formPayload(): IdeaIncubatorPayload | null {
      const title = this.form.title.trim()
      if (!title) {
        this.saveError = '标题不能为空'
        return null
      }
      const rawBoardCardId = this.form.board_card_id.trim()
      let boardCardId: number | null = null
      if (rawBoardCardId) {
        if (!/^\d+$/.test(rawBoardCardId)) {
          this.saveError = '关联看板卡片 ID 必须是正整数'
          return null
        }
        boardCardId = Number(rawBoardCardId)
        if (!Number.isSafeInteger(boardCardId) || boardCardId <= 0) {
          this.saveError = '关联看板卡片 ID 必须是正整数'
          return null
        }
      }
      return {
        title,
        category: this.form.category,
        status: this.form.status,
        board_card_id: boardCardId,
        target_feature: this.form.target_feature.trim(),
        notes: this.form.notes,
      }
    },

    async saveForm(): Promise<boolean> {
      if (this.subMode === 'new') return this.createIdea()
      if (this.subMode === 'edit') return this.updateIdea()
      return false
    },

    async createIdea(): Promise<boolean> {
      const payload = this.formPayload()
      if (!payload) return false
      this.saving = true
      this.saveError = null
      try {
        const created = await ideaIncubatorService.createIdea(payload)
        this.statusFilter = 'all'
        this.categoryFilter = 'all'
        this.searchQuery = ''
        await this.fetchIdeas(false)
        this.selectedItemId = created.idea_id
        this.subMode = 'detail'
        this.form = emptyForm()
        return true
      } catch (error) {
        this.saveError = this.errorMessage(error, '创建点子失败')
        return false
      } finally {
        this.saving = false
      }
    },

    async updateIdea(): Promise<boolean> {
      if (this.selectedItemId === null) return false
      const payload = this.formPayload()
      if (!payload) return false
      this.saving = true
      this.saveError = null
      try {
        const updated = await ideaIncubatorService.updateIdea(this.selectedItemId, payload)
        await this.fetchIdeas(false)
        this.selectedItemId = updated.idea_id
        this.subMode = 'detail'
        return true
      } catch (error) {
        this.saveError = this.errorMessage(error, '保存修改失败')
        return false
      } finally {
        this.saving = false
      }
    },

    async transitionStatus(status: string): Promise<boolean> {
      if (this.selectedItemId === null) return false
      const current = this.selectedItem
      if (current && current.status === status) return false
      this.transitioning = true
      this.transitionError = null
      try {
        const updated = await ideaIncubatorService.updateIdea(this.selectedItemId, { status })
        await this.fetchIdeas(false)
        this.selectedItemId = updated.idea_id
        this.subMode = 'detail'
        return true
      } catch (error) {
        this.transitionError = this.errorMessage(error, '更新状态失败')
        return false
      } finally {
        this.transitioning = false
      }
    },

    async deleteIdea(): Promise<boolean> {
      if (this.selectedItemId === null) return false
      this.deleting = true
      this.deleteError = null
      try {
        await ideaIncubatorService.deleteIdea(this.selectedItemId)
        this.selectedItemId = null
        this.subMode = 'home'
        this.form = emptyForm()
        await this.fetchIdeas(false)
        return true
      } catch (error) {
        this.deleteError = this.errorMessage(error, '删除点子失败')
        return false
      } finally {
        this.deleting = false
      }
    },
  },
})
