import { defineStore } from 'pinia'
import { HarnessGuideService } from '@/features/deepseek_harness/modules/harness_guide/services/harnessGuideService.ts'
import type {
  HarnessDocument,
  HarnessDocumentSummary,
  HarnessGuidePlanForm,
  HarnessPlanRequest,
  HarnessPlanResult,
} from '@/features/deepseek_harness/modules/harness_guide/definitions/harnessGuideTypes.ts'

const API_BASE = import.meta.env.VITE_API_BASE
const harnessGuideService = new HarnessGuideService(API_BASE)

function emptyPlanForm(): HarnessGuidePlanForm {
  return {
    featureName: '',
    featureDisplayName: '',
    moduleSubtype: '',
    moduleDisplayName: '',
    needCard: false,
    cardSubtype: '',
    cardDisplayName: '',
    genBackend: true,
    genFrontend: true,
  }
}

export const useHarnessGuideStore = defineStore('harnessGuide', {
  state: () => ({
    documents: [] as HarnessDocumentSummary[],
    categories: [] as string[],
    activeDocumentId: '',
    activeDocument: null as HarnessDocument | null,
    documentCache: {} as Record<string, HarnessDocument>,
    searchQuery: '',
    initialized: false,
    listLoading: false,
    documentLoading: false,
    listError: null as string | null,
    documentError: null as string | null,
    planForm: emptyPlanForm(),
    planLoading: false,
    planResult: null as HarnessPlanResult | null,
    planError: null as string | null,
  }),

  getters: {
    filteredDocuments(state): HarnessDocumentSummary[] {
      const query = state.searchQuery.trim().toLowerCase()
      if (!query) return state.documents
      return state.documents.filter((document) => {
        return [document.title, document.summary, document.category]
          .join(' ')
          .toLowerCase()
          .includes(query)
      })
    },
    groupedDocuments(): Record<string, HarnessDocumentSummary[]> {
      const groups: Record<string, HarnessDocumentSummary[]> = {}
      for (const category of this.categories) {
        const group = this.filteredDocuments.filter((document) => document.category === category)
        if (group.length) groups[category] = group
      }
      return groups
    },
    activeDocumentMeta(state): HarnessDocumentSummary | null {
      return state.documents.find((document) => document.id === state.activeDocumentId) || null
    },
  },

  actions: {
    async initialize() {
      if (this.initialized) return
      this.listLoading = true
      this.listError = null
      try {
        const result = await harnessGuideService.listDocuments()
        this.documents = result.documents
        this.categories = result.categories
        this.initialized = true
        if (this.documents.length) {
          const initialId = this.activeDocumentId || this.documents[0].id
          await this.openDocument(initialId)
        }
      } catch (error) {
        this.listError = this.errorMessage(error, '知识库加载失败')
      } finally {
        this.listLoading = false
      }
    },

    async refreshDocuments() {
      this.initialized = false
      this.activeDocument = null
      this.activeDocumentId = ''
      this.documentCache = {}
      await this.initialize()
    },

    async openDocument(documentId: string) {
      this.activeDocumentId = documentId
      this.documentError = null

      const cached = this.documentCache[documentId]
      if (cached) {
        this.activeDocument = cached
        return
      }

      this.documentLoading = true
      try {
        const document = await harnessGuideService.getDocument(documentId)
        this.documentCache = { ...this.documentCache, [documentId]: document }
        this.activeDocument = document
      } catch (error) {
        this.activeDocument = null
        this.documentError = this.errorMessage(error, '文档加载失败')
      } finally {
        this.documentLoading = false
      }
    },

    updateSearch(value: string) {
      this.searchQuery = value
    },

    async generatePlan() {
      this.planLoading = true
      this.planError = null
      this.planResult = null

      const form = this.planForm
      const payload: HarnessPlanRequest = {
        feature_name: form.featureName.trim(),
        feature_display_name: form.featureDisplayName.trim(),
        module_subtype: form.moduleSubtype.trim(),
        module_display_name: form.moduleDisplayName.trim(),
        need_card: form.needCard,
        card_subtype: form.needCard ? form.cardSubtype.trim() : '',
        card_display_name: form.needCard ? form.cardDisplayName.trim() : '',
        gen_backend: form.genBackend,
        gen_frontend: form.genFrontend,
      }

      try {
        this.planResult = await harnessGuideService.buildPlan(payload)
      } catch (error) {
        this.planError = this.errorMessage(error, '生成计划失败')
      } finally {
        this.planLoading = false
      }
    },

    fillExample() {
      this.planForm = {
        featureName: 'home_inventory',
        featureDisplayName: '家庭物品',
        moduleSubtype: 'item_tracker',
        moduleDisplayName: '物品台账',
        needCard: true,
        cardSubtype: 'expiry_reminder',
        cardDisplayName: '临期提醒',
        genBackend: true,
        genFrontend: true,
      }
      this.planResult = null
      this.planError = null
    },

    resetPlan() {
      this.planForm = emptyPlanForm()
      this.planResult = null
      this.planError = null
    },

    errorMessage(error: unknown, fallback: string): string {
      return error instanceof Error ? error.message : fallback
    },
  },
})
