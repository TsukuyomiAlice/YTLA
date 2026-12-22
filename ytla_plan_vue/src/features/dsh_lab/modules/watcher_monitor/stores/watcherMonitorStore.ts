import { defineStore } from 'pinia'
import { WatcherMonitorService } from '@/features/dsh_lab/modules/watcher_monitor/services/watcherMonitorService.ts'
import type { WatcherMonitorStatus } from '@/features/dsh_lab/modules/watcher_monitor/definitions/watcherMonitorTypes.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const watcherMonitorService = new WatcherMonitorService(API_BASE)
const DEFAULT_LOG_LINES = 50

export const useWatcherMonitorStore = defineStore('watcherMonitor', {
  state: () => ({
    status: null as WatcherMonitorStatus | null,
    loading: false,
    initialized: false,
    initializing: false,
    error: null as string | null,
    logLines: DEFAULT_LOG_LINES,
  }),

  getters: {
    inflightEvent(state) {
      return state.status?.inflight_event ?? null
    },
  },

  actions: {
    errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },

    async fetchStatus(showLoading = true) {
      if (showLoading) this.loading = true
      this.error = null
      try {
        this.status = await watcherMonitorService.getStatus(this.logLines)
        this.initialized = true
      } catch (error) {
        this.error = this.errorMessage(error, 'Watcher 状态加载失败')
        throw error
      } finally {
        if (showLoading) this.loading = false
      }
    },

    async initialize() {
      if (this.initialized || this.initializing) return
      this.initializing = true
      try {
        await this.fetchStatus(true)
      } catch {
        // The component renders `error`; initialization can be retried.
      } finally {
        this.initializing = false
      }
    },

    async refresh() {
      try {
        await this.fetchStatus(true)
      } catch {
        // The top-level error state handles this.
      }
    },

    async setLogLines(lines: number) {
      if (lines === this.logLines) return
      this.logLines = lines
      await this.refresh()
    },
  },
})
