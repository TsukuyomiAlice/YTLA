import { shallowReactive, watch } from 'vue'
import { defineStore } from 'pinia'
import { usePlanCardStore } from '@/core/classic/plans/planCard/stores/planCardStore.ts'
import { getModuleConfig } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { resolveModuleIdentity } from '@/core/classic/modules/moduleCard/definitions/moduleTypes.ts'

import { type PanelContentState, usePersistence } from '@/core/classic/frame/persistence/composables/usePersistence.ts'
import { useModuleCardStore } from '@/core/classic/modules/moduleCard/stores/moduleCardStore.ts'

const { getPersistence, setPersistence } = usePersistence()

export const usePanelStore = defineStore('panel', {
  state: () => ({
    contentStates: shallowReactive(new Map<string, Map<string, PanelContentState>>()),

    activePanel: 'plan_manage',
    activeModuleId: 'planManage',
    activeModuleType: 'planManage',
    activeModuleSubType: 'planManager'
  }),

  actions: {
    // 初始化面板模块状态
    initializeModuleState(panel: string, moduleIdentifier: any, moduleType?: string, moduleSubType?: string) {
      if (!this.contentStates.has(panel)) {
        this.contentStates.set(panel, new Map())
      }
      const panelModules = this.contentStates.get(panel)!
      if (!panelModules.has(moduleIdentifier)) {
        panelModules.set(
          moduleIdentifier,
          this.loadPersistedState(panel, moduleIdentifier, moduleType, moduleSubType)
        )
      }
    },

    // 加载持久化状态
    loadPersistedState(
      panel: string,
      moduleIdentifier: any,
      moduleType?: string,
      moduleSubType?: string
    ): PanelContentState {
      const resolvedType = moduleType || this.activeModuleType
      const resolvedSubType = moduleSubType || this.activeModuleSubType
      const moduleConfig = getModuleConfig(resolvedType, resolvedSubType)
      const defaultState = {
        displayMode: moduleConfig?.displayMode || 1,
        moduleType: resolvedType,
        moduleSubType: resolvedSubType,
        globalFrame: { currentStep: 0, componentState: {} },
        mainFrame: { currentStep: 0, componentState: {} },
        subFrame: { currentStep: 0, componentState: {} }
      }

      // 处理计划管理模块
      if (panel === 'plan_manage') {
        const persisted = getPersistence('plans', 'plan_manage')
        return persisted?.modules[moduleIdentifier] || persisted?.modules['planManage'] || defaultState
      }

      // 处理具体计划模块
      if (panel.startsWith('plan_')) {
        const planKey = panel as `plan_${number}`
        const persisted = getPersistence('plans', planKey)
        return persisted?.modules[moduleIdentifier] || defaultState
      }

      return defaultState
    },

    createDefaultPanelState(moduleType: string, moduleSubType: string) {
      const moduleConfig = getModuleConfig(moduleType, moduleSubType)
      return {
        displayMode: moduleConfig?.displayMode || 1,
        moduleType: moduleType,
        moduleSubType: moduleSubType,
        globalFrame: { currentStep: 0, componentState: {} },
        mainFrame: { currentStep: 0, componentState: {} },
        subFrame: { currentStep: 0, componentState: {} }
      } as PanelContentState
    },

    // 持久化当前模块状态
    persistCurrentModule() {
      const panel = this.activePanel
      const moduleId = this.activeModuleId
      const moduleType = this.activeModuleType
      const moduleSubType = this.activeModuleSubType
      const state = this.getCurrentState() || this.createDefaultPanelState(moduleType, moduleSubType)

      if (panel === 'plan_manage') {
        const current = getPersistence('plans', 'plan_manage') || { modules: {} }
        setPersistence('plans', {
          plan_manage: {
            ...current,
            currentModule: moduleId,
            modules: {
              ...current.modules,
              [moduleId]: state
            }
          }
        })
      } else if (panel.startsWith('plan_')) {
        const planKey = panel as `plan_${number}`
        const current = getPersistence('plans', planKey) || { modules: {} }
        setPersistence('plans', {
          [planKey]: {
            ...current,
            currentModuleId: moduleId,
            modules: {
              ...current.modules,
              [moduleId]: state
            }
          }
        })
      }
    },

    // 获取当前状态
    getCurrentState(): PanelContentState | null {
      const panel = this.activePanel
      const moduleId = this.activeModuleId
      return this.contentStates.get(panel)?.get(moduleId) || null
    },

    // 切换面板
    switchPanel(panel: string, moduleId: string | number, moduleType?: string, moduleSubType?: string) {
      const moduleStore = useModuleCardStore()

      this.persistCurrentModule()

      const identity = resolveModuleIdentity(moduleId, moduleStore.modules, moduleType, moduleSubType)
      const targetModuleId = moduleId.toString()
      this.initializeModuleState(panel, targetModuleId, identity.moduleType, identity.moduleSubType)

      // 获取目标模块的持久化状态
      const persistedState = this.contentStates.get(panel)?.get(targetModuleId)

      // 更新当前状态
      this.activePanel = panel
      this.activeModuleId = targetModuleId
      this.activeModuleType = identity.moduleType
      this.activeModuleSubType = identity.moduleSubType

      // 新增：同步框架步骤状态
      if (persistedState) {
        const normalizedState = {
          ...persistedState,
          moduleType: persistedState.moduleType || identity.moduleType,
          moduleSubType: persistedState.moduleSubType || identity.moduleSubType
        }
        this.contentStates.get(panel)?.set(targetModuleId, normalizedState)

        this.$forceUpdate();

        // 触发框架组件重新渲染
        this.updateFrameState('main', {
          step: normalizedState.mainFrame?.currentStep ?? 0,
          state: normalizedState.mainFrame?.componentState
        })
        this.updateFrameState('sub', {
          step: normalizedState.subFrame?.currentStep ?? 0,
          state: normalizedState.subFrame?.componentState
        })
      }
      this.persistCurrentModule()
    },

    // 新增方法：获取指定frame的当前步骤
    getFrameStep(panel: string, moduleId: string, frameType: 'global' | 'main' | 'sub'): number {
      const state = this.contentStates.get(panel)?.get(moduleId)
      return state?.[`${frameType}Frame`]?.currentStep || 0
    },

    // 统一更新方法
    updateFrameState(
      frameType: 'global' | 'main' | 'sub',
      payload: {
        step?: number
        state?: Record<string, unknown>
      }
    ) {
      const currentPanel = this.activePanel
      const currentModule = this.activeModuleId
      const panelStates = this.contentStates.get(currentPanel)

      if (!panelStates) return

      const currentState = panelStates.get(currentModule) || {
        displayMode: 7,
        moduleType: this.activeModuleType || 'planManage',
        moduleSubType: this.activeModuleSubType || 'planDashboard',
        globalFrame: { currentStep: 0, componentState: {} },
        mainFrame: { currentStep: 0, componentState: {} },
        subFrame: { currentStep: 0, componentState: {} }
      }

      const updatedState = {
        ...currentState,
        [`${frameType}Frame`]: {
          currentStep: payload.step ?? currentState[`${frameType}Frame`].currentStep,
          componentState: {
            ...currentState[`${frameType}Frame`].componentState,
            ...(payload.state || {})
          }
        }
      }
      panelStates.set(currentModule, updatedState)
      this.persistCurrentModule()
    },

    // this only can be used in main.ts
    async initializeAllPlans() {
      const persisted = getPersistence('plans') || {}
      Object.keys(persisted)
        .filter(key => key.startsWith('plan_'))
        .forEach(panelKey => {
          if (!this.contentStates.has(panelKey)) {
            this.contentStates.set(panelKey, new Map())
          }
        })
    },

    removePlanPanel(planKey: string) {
      // 从状态中移除
      this.contentStates.delete(planKey)

      // 如果当前激活的是该面板，则切换回管理面板
      if (this.activePanel === planKey) {
        this.switchPanel('plan_manage', 'planManage')
      }
    },

    // this only can be used in main.ts
    watchPlanStatus() {
      const planCardStore = usePlanCardStore()
      watch(
        () => planCardStore.hasPlan,
        () => {
          this.switchPanel('plan_manage', planCardStore.hasPlan ? 'planManage' : 'welcome')
        }
      )
    },

    $forceUpdate() {

    }
  },
  getters: {
    planPanels: (state) => {
      // 获取所有持久化计划键
      const persistedPlans = getPersistence('plans') || {}
      const planKeys = Object.keys(persistedPlans).filter(key =>
        key.startsWith('plan_') && key !== 'plan_manage'
      )

      // 合并当前状态和持久化状态
      const currentPlans = Array.from(state.contentStates.keys())
        .filter(key => key.startsWith('plan_') && key !== 'plan_manage' && state.contentStates.get(key)?.size)

      // 去重合并并过滤 active_flag
      const planCardStore = usePlanCardStore()
      const merged = [...new Set([...currentPlans, ...planKeys])]
        .filter(planKey => {
          const planId = parseInt(planKey.split('_')[1])
          const plan = planCardStore.plans.find(p => p.plan_id === planId)
          return plan?.active_flag === '1'
        })
        .sort((a, b) => parseInt(a.split('_')[1]) - parseInt(b.split('_')[1]))

      return merged.map(id => ({ id }))
    }
  }
})
