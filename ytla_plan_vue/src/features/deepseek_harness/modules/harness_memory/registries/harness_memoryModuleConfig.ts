import { defineAsyncComponent } from 'vue'
import type { ModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { harness_memoryModuleFlowManager } from '@/features/deepseek_harness/modules/harness_memory/flows/harness_memoryFlowManager'

export const harness_memoryModuleConfig = <ModuleRegistry> {
  moduleType: 'deepseek_harness',
  moduleSubType: 'harness_memory',
  moduleConcept: 'definition',
  mainComponent: defineAsyncComponent(() => 
    import('@/features/deepseek_harness/modules/harness_memory/components/Harness_memoryMain.vue')
  ),
  subComponent: defineAsyncComponent(() => 
    import('@/features/deepseek_harness/modules/harness_memory/components/Harness_memorySub.vue')
  ),
  displayMode: 7,
  flowManager: harness_memoryModuleFlowManager
}
