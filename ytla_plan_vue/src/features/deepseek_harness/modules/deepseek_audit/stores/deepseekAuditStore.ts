import { defineStore } from 'pinia'
import { DeepseekAuditService } from '@/features/deepseek_harness/modules/deepseek_audit/services/deepseekAuditService.ts'
import type {
  DeepseekAuditFilterState,
  DeepseekAuditOverview,
  DeepseekAuditRun,
  DeepseekAuditRunDetail,
  DeepseekAuditSyncSummary,
} from '@/features/deepseek_harness/modules/deepseek_audit/definitions/deepseekAuditTypes.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const auditService = new DeepseekAuditService(API_BASE)

function defaultFilters(): DeepseekAuditFilterState {
  return {
    source: '',
    status: '',
    model: '',
    user: '',
    item_id: '',
    started_after: '',
    started_before: '',
    q: '',
    limit: 50,
    offset: 0,
  }
}

export const useDeepseekAuditStore = defineStore('deepseekAudit', {
  state: () => ({
    overview: null as DeepseekAuditOverview | null,
    runs: [] as DeepseekAuditRun[],
    total: 0,
    filters: defaultFilters(),
    selectedRunId: null as string | null,
    detail: null as DeepseekAuditRunDetail | null,
    loading: false,
    runsLoading: false,
    detailLoading: false,
    syncing: false,
    initialized: false,
    initializing: false,
    error: null as string | null,
    syncError: null as string | null,
    lastSync: null as DeepseekAuditSyncSummary | null,
  }),

  getters: {
    hasFilters(state): boolean {
      return Boolean(
        state.filters.source ||
          state.filters.status ||
          state.filters.model ||
          state.filters.user ||
          state.filters.item_id ||
          state.filters.started_after ||
          state.filters.started_before ||
          state.filters.q,
      )
    },
    selectedRun(state): DeepseekAuditRun | null {
      if (!state.detail) return null
      return state.detail.run
    },
  },

  actions: {
    errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },

    buildQuery() {
      return {
        source: this.filters.source,
        status: this.filters.status,
        model: this.filters.model,
        user: this.filters.user,
        item_id: this.filters.item_id,
        started_after: this.filters.started_after,
        started_before: this.filters.started_before,
        q: this.filters.q,
        limit: this.filters.limit,
        offset: this.filters.offset,
      }
    },

    async fetchOverview() {
      this.error = null
      try {
        this.overview = await auditService.getOverview()
      } catch (error) {
        this.error = this.errorMessage(error, '审计概览加载失败')
        throw error
      }
    },

    async fetchRuns() {
      this.runsLoading = true
      this.error = null
      try {
        const result = await auditService.getRuns(this.buildQuery())
        this.runs = result.items
        this.total = result.total
      } catch (error) {
        this.error = this.errorMessage(error, '审计记录加载失败')
        throw error
      } finally {
        this.runsLoading = false
      }
    },

    async fetchAll(showLoading = true) {
      if (showLoading) this.loading = true
      this.error = null
      try {
        await Promise.all([this.fetchOverview(), this.fetchRuns()])
        this.initialized = true
      } finally {
        if (showLoading) this.loading = false
      }
    },

    async syncSessions(force = false) {
      this.syncing = true
      this.syncError = null
      try {
        const summary = await auditService.syncSessions(force)
        this.lastSync = summary
        return summary
      } catch (error) {
        this.syncError = this.errorMessage(error, '会话同步失败')
        throw error
      } finally {
        this.syncing = false
      }
    },

    async initialize() {
      if (this.initialized || this.initializing) return
      this.initializing = true
      this.loading = true
      try {
        await this.syncSessions(false)
      } catch {
        // The page can still show existing audit rows if sync fails.
      }
      try {
        await this.fetchAll(true)
      } catch {
        // Top-level error state handles this.
      } finally {
        this.loading = false
        this.initializing = false
      }
    },

    async refresh() {
      try {
        await this.fetchAll(true)
        if (this.selectedRunId) {
          if (this.runs.some((run) => run.run_id === this.selectedRunId)) {
            await this.selectRun(this.selectedRunId)
          } else {
            this.clearSelectedRun()
          }
        }
      } catch {
        // Top-level error state handles this.
      }
    },

    async syncAndRefresh(force = false) {
      try {
        await this.syncSessions(force)
      } catch {
        // Keep current data visible; syncError is shown in the banner.
      }
      await this.refresh()
      if (this.lastSync && this.lastSync.errors > 0) {
        this.syncError = `同步遇到 ${this.lastSync.errors} 个错误`
      }
    },

    clearSelectedRun() {
      this.selectedRunId = null
      this.detail = null
      this.detailLoading = false
    },

    async setFilter(patch: Partial<DeepseekAuditFilterState>) {
      this.filters = { ...this.filters, ...patch, offset: 0 }
      this.clearSelectedRun()
      await this.refresh()
    },

    async resetFilters() {
      this.filters = defaultFilters()
      this.clearSelectedRun()
      await this.refresh()
    },

    async changePage(offset: number) {
      this.filters = { ...this.filters, offset: Math.max(0, offset) }
      this.clearSelectedRun()
      await this.refresh()
    },

    async selectRun(runId: string) {
      this.selectedRunId = runId
      this.detailLoading = true
      this.error = null
      try {
        this.detail = await auditService.getRun(runId)
      } catch (error) {
        this.error = this.errorMessage(error, '审计详情加载失败')
        this.clearSelectedRun()
      } finally {
        this.detailLoading = false
      }
    },
  },
})
