import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'
import { useModuleCardStore } from '@/core/classic/modules/moduleCard/stores/moduleCardStore.ts'
import { getModuleConfig } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { resolveModuleIdentity } from '@/core/classic/modules/moduleCard/definitions/moduleTypes.ts'

export function useModuleLoader() {
  const panelStore = usePanelStore()

  const loadModule = async (panel: string, moduleId: string | number) => {

    panelStore.persistCurrentModule()

    try {
      const moduleStore = useModuleCardStore()
      const identity = resolveModuleIdentity(moduleId, moduleStore.modules)

      panelStore.switchPanel(panel, moduleId, identity.moduleType, identity.moduleSubType)

      // 获取模块配置
      const config = getModuleConfig(identity.moduleType, identity.moduleSubType)

      // 初始化框架状态
      if (!panelStore.contentStates.get(panel)?.has(moduleId.toString())) {
        const currentStep = panelStore.getFrameStep(panel, moduleId.toString(), 'main')

        panelStore.updateFrameState('main', {
          step: currentStep,
          state: {
            displayMode: config?.displayMode || 1,
            moduleType: identity.moduleType,
            moduleSubType: identity.moduleSubType
          }
        })

        const subStep = panelStore.getFrameStep(panel, moduleId.toString(), 'sub')
        panelStore.updateFrameState('sub', {
          step: subStep
        })
      }
    } catch (error) {
      console.error('Module loading failed:', error)
      panelStore.switchPanel('plan_manage', 'planManage')
      throw error
    }
  }

  return { loadModule }
}
