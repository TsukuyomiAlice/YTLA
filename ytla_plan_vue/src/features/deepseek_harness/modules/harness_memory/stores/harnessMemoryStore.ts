import { defineStore } from 'pinia'
import { HarnessMemoryService } from '@/features/deepseek_harness/modules/harness_memory/services/harnessMemoryService.ts'
import type {
  HarnessHandoff,
  HarnessMemoryHistoryItem,
  HarnessMemoryProtocol,
} from '@/features/deepseek_harness/modules/harness_memory/definitions/harnessMemoryTypes.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const memoryService = new HarnessMemoryService(API_BASE)

export const useHarnessMemoryStore = defineStore('harnessMemory', {
  state: () => ({
    handoff: null as HarnessHandoff | null,
    editContent: '',
    history: [] as HarnessMemoryHistoryItem[],
    protocol: null as HarnessMemoryProtocol | null,

    loading: false,
    initialized: false,
    initializing: false,
    error: null as string | null,

    saving: false,
    saveError: null as string | null,

    protocolLoading: false,
    protocolError: null as string | null,
  }),

  getters: {
    isDirty(state): boolean {
      return state.handoff !== null && state.editContent !== state.handoff.content
    },
    canSave(state): boolean {
      return (
        state.handoff !== null &&
        state.editContent !== state.handoff.content &&
        state.editContent.trim().length > 0 &&
        !state.saving
      )
    },
  },

  actions: {
    async initialize() {
      if (this.initialized || this.initializing) return
      this.initializing = true
      this.loading = true
      this.error = null
      try {
        const [handoff, history] = await Promise.all([
          memoryService.getHandoff(),
          memoryService.getHistory(),
        ])
        this.handoff = handoff
        this.editContent = handoff.content
        this.history = history.items
        this.initialized = true
      } catch (error) {
        this.error = error instanceof Error ? error.message : '记忆交接读取失败'
      } finally {
        this.loading = false
        this.initializing = false
      }
    },

    async refresh() {
      this.loading = true
      this.error = null
      try {
        const [handoff, history] = await Promise.all([
          memoryService.getHandoff(),
          memoryService.getHistory(),
        ])
        this.handoff = handoff
        this.editContent = handoff.content
        this.history = history.items
        this.initialized = true
      } catch (error) {
        this.error = error instanceof Error ? error.message : '记忆交接读取失败'
      } finally {
        this.loading = false
      }
    },

    async save() {
      if (!this.handoff || this.saving || !this.editContent.trim()) return false
      this.saving = true
      this.saveError = null
      try {
        const result = await memoryService.saveHandoff(this.editContent)
        this.handoff = result.handoff
        this.editContent = result.handoff.content
        try {
          this.history = (await memoryService.getHistory()).items
        } catch {
          // The save itself succeeded; keep the previous history list visible
          // until the next refresh.
        }
        return true
      } catch (error) {
        this.saveError = error instanceof Error ? error.message : '保存失败'
        return false
      } finally {
        this.saving = false
      }
    },

    resetEdit() {
      if (this.handoff) this.editContent = this.handoff.content
      this.saveError = null
    },

    async loadProtocol() {
      if (this.protocol || this.protocolLoading) return
      this.protocolLoading = true
      this.protocolError = null
      try {
        this.protocol = await memoryService.getProtocol()
      } catch (error) {
        this.protocolError = error instanceof Error ? error.message : '记忆协议读取失败'
      } finally {
        this.protocolLoading = false
      }
    },
  },
})
