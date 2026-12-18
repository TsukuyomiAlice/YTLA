import { defineAsyncComponent } from 'vue'
import type { ModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { harness_boardModuleFlowManager } from '@/features/deepseek_harness/modules/harness_board/flows/harness_boardFlowManager'

export const harness_boardModuleConfig = <ModuleRegistry> {
  moduleType: 'deepseek_harness',
  moduleSubType: 'harness_board',
  moduleConcept: 'interaction',
  mainComponent: defineAsyncComponent(() => 
    import('@/features/deepseek_harness/modules/harness_board/components/Harness_boardMain.vue')
  ),
  subComponent: defineAsyncComponent(() => 
    import('@/features/deepseek_harness/modules/harness_board/components/Harness_boardSub.vue')
  ),
  displayMode: 7,
  flowManager: harness_boardModuleFlowManager
}
