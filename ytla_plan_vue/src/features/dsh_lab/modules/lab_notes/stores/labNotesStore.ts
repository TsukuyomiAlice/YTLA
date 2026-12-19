import { defineStore } from 'pinia'
import { LabNotesService } from '@/features/dsh_lab/modules/lab_notes/services/labNotesService.ts'
import type {
  LabNote,
  LabNotePayload,
  LabNoteStatusOption,
  LabNotesStats,
} from '@/features/dsh_lab/modules/lab_notes/definitions/labNotesTypes.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const labNotesService = new LabNotesService(API_BASE)

type SubMode = 'home' | 'new' | 'detail' | 'edit'

function emptyForm(): LabNotePayload {
  return {
    title: '',
    body: '',
    status: 'spark',
    tags: '',
  }
}

function formFromNote(note: LabNote): LabNotePayload {
  return {
    title: note.title,
    body: note.body,
    status: note.status,
    tags: note.tags,
  }
}

export const useLabNotesStore = defineStore('labNotes', {
  state: () => ({
    items: [] as LabNote[],
    statuses: [] as LabNoteStatusOption[],
    stats: { total: 0, by_status: {} } as LabNotesStats,

    loading: false,
    initialized: false,
    initializing: false,
    error: null as string | null,

    filter: 'all',
    searchQuery: '',
    selectedItemId: null as number | null,
    subMode: 'home' as SubMode,

    form: emptyForm(),
    saving: false,
    saveError: null as string | null,

    deleting: false,
    deleteError: null as string | null,
  }),

  getters: {
    selectedItem(state): LabNote | null {
      if (state.selectedItemId === null) return null
      return state.items.find((item) => item.note_id === state.selectedItemId) || null
    },

    statusOptions(state): LabNoteStatusOption[] {
      return [...state.statuses].sort((left, right) => left.order - right.order)
    },

    filteredItems(state): LabNote[] {
      const query = state.searchQuery.trim().toLowerCase()
      return state.items.filter((item) => {
        if (state.filter !== 'all' && item.status !== state.filter) return false
        if (!query) return true
        return [item.title, item.body, item.tags].join(' ').toLowerCase().includes(query)
      })
    },

    filterCounts(state): Record<string, number> {
      const counts: Record<string, number> = { all: state.items.length }
      for (const option of state.statuses) {
        counts[option.key] = state.stats.by_status[option.key] ?? 0
      }
      return counts
    },
  },

  actions: {
    errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },

    async fetchNotes(showLoading = true) {
      if (showLoading) this.loading = true
      this.error = null
      try {
        const data = await labNotesService.getNotes()
        this.items = data.items
        this.statuses = data.statuses
        this.stats = data.stats
        this.initialized = true
        if (this.selectedItemId !== null && !this.items.some((item) => item.note_id === this.selectedItemId)) {
          this.selectedItemId = null
          if (this.subMode === 'detail' || this.subMode === 'edit') {
            this.subMode = 'home'
          }
        }
      } catch (error) {
        this.error = this.errorMessage(error, '实验笔记加载失败')
        throw error
      } finally {
        if (showLoading) this.loading = false
      }
    },

    async initialize() {
      if (this.initialized || this.initializing) return
      this.initializing = true
      try {
        await this.fetchNotes(true)
      } catch {
        // The component renders `error`; initialization can be retried.
      } finally {
        this.initializing = false
      }
    },

    async refresh() {
      try {
        await this.fetchNotes(true)
      } catch {
        // The top-level error state handles this.
      }
    },

    setFilter(filter: string) {
      this.filter = filter
    },

    updateSearch(value: string) {
      this.searchQuery = value
    },

    selectNote(noteId: number) {
      if (!this.items.some((item) => item.note_id === noteId)) return
      this.selectedItemId = noteId
      this.subMode = 'detail'
      this.saveError = null
      this.deleteError = null
    },

    startHome() {
      this.selectedItemId = null
      this.subMode = 'home'
      this.saveError = null
      this.deleteError = null
    },

    startNew() {
      this.form = emptyForm()
      this.selectedItemId = null
      this.subMode = 'new'
      this.saveError = null
      this.deleteError = null
    },

    startEdit() {
      const note = this.selectedItem
      if (!note) return
      this.form = formFromNote(note)
      this.subMode = 'edit'
      this.saveError = null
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

    async saveForm(): Promise<boolean> {
      if (this.subMode === 'new') return this.createNote()
      if (this.subMode === 'edit') return this.updateNote()
      return false
    },

    async createNote(): Promise<boolean> {
      if (!this.form.title.trim()) {
        this.saveError = '标题不能为空'
        return false
      }
      this.saving = true
      this.saveError = null
      try {
        const created = await labNotesService.createNote(this.form)
        this.filter = 'all'
        this.searchQuery = ''
        await this.fetchNotes(false)
        this.selectedItemId = created.note_id
        this.subMode = 'detail'
        this.form = emptyForm()
        return true
      } catch (error) {
        this.saveError = this.errorMessage(error, '创建笔记失败')
        return false
      } finally {
        this.saving = false
      }
    },

    async updateNote(): Promise<boolean> {
      if (this.selectedItemId === null) return false
      if (!this.form.title.trim()) {
        this.saveError = '标题不能为空'
        return false
      }
      this.saving = true
      this.saveError = null
      try {
        const updated = await labNotesService.updateNote(this.selectedItemId, this.form)
        await this.fetchNotes(false)
        this.selectedItemId = updated.note_id
        this.subMode = 'detail'
        return true
      } catch (error) {
        this.saveError = this.errorMessage(error, '保存修改失败')
        return false
      } finally {
        this.saving = false
      }
    },

    async deleteNote(): Promise<boolean> {
      if (this.selectedItemId === null) return false
      this.deleting = true
      this.deleteError = null
      try {
        await labNotesService.deleteNote(this.selectedItemId)
        this.selectedItemId = null
        this.subMode = 'home'
        this.form = emptyForm()
        await this.fetchNotes(false)
        return true
      } catch (error) {
        this.deleteError = this.errorMessage(error, '删除笔记失败')
        return false
      } finally {
        this.deleting = false
      }
    },
  },
})
