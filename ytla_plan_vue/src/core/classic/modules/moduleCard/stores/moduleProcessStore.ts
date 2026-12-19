import { defineStore } from 'pinia'
import { useModuleCardStore } from '@/core/classic/modules/moduleCard/stores/moduleCardStore.ts'
import { resolveModuleIdentity } from '@/core/classic/modules/moduleCard/definitions/moduleTypes.ts'

export const useModuleProcessStore = defineStore('moduleProcessStore', {
  state: () => ({
    moduleId: null as number | string | null,
    belongPlanId: null as number | null,
    moduleType: '' as string | null,
    moduleSubType: '' as string | null,

    editingModuleId: null as number | null
  }),

  getters: {
    currentModuleType(state) {
      const moduleStore = useModuleCardStore()

      if (typeof state.moduleId === 'number' || (typeof state.moduleId === 'string' && /^\d+$/.test(state.moduleId))) {
        const found = moduleStore.modules.find(m => m.module_id === Number(state.moduleId))
        return found?.module_sub_type || state.moduleSubType || 'planDashboard'
      }

      // 字符串类型直接返回
      return state.moduleSubType || state.moduleId?.toString() || 'planDashboard'
    }
  },

  actions: {
    setModule(moduleId: number | string, belongPlanId?: number, moduleType?: string, moduleSubType?: string) {
      const moduleStore = useModuleCardStore()
      const identity = resolveModuleIdentity(moduleId, moduleStore.modules, moduleType, moduleSubType)

      this.moduleType = identity.moduleType
      this.moduleSubType = identity.moduleSubType
      this.moduleId = moduleId
      this.belongPlanId = belongPlanId || null
      this.editingModuleId = null
    },

    clearModule() {
      this.moduleId = null
      this.belongPlanId = null
      this.moduleType = ''
      this.moduleSubType = ''
      this.editingModuleId = null
    },

    switchToDashboard() {
      this.moduleId = 'planDashboard'
      this.moduleType = 'planManage'
      this.moduleSubType = 'planDashboard'
    },

    setEditingModule(moduleId: number) {
      this.editingModuleId = moduleId
    },

    clearEditingModule() {
      this.editingModuleId = null
    }
  }
})
