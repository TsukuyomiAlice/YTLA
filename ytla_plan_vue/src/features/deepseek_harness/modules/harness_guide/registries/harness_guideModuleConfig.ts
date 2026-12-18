import { defineAsyncComponent } from 'vue'
import type { ModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { harness_guideModuleFlowManager } from '@/features/deepseek_harness/modules/harness_guide/flows/harness_guideFlowManager'

export const harness_guideModuleConfig = <ModuleRegistry> {
  moduleType: 'deepseek_harness',
  moduleSubType: 'harness_guide',
  moduleConcept: 'definition',
  mainComponent: defineAsyncComponent(() => 
    import('@/features/deepseek_harness/modules/harness_guide/components/Harness_guideMain.vue')
  ),
  subComponent: defineAsyncComponent(() => 
    import('@/features/deepseek_harness/modules/harness_guide/components/Harness_guideSub.vue')
  ),
  displayMode: 7,
  flowManager: harness_guideModuleFlowManager
}
