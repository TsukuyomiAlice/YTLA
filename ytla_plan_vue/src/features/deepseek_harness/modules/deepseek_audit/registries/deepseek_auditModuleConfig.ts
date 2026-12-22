import { defineAsyncComponent } from 'vue'
import type { ModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { deepseek_auditModuleFlowManager } from '@/features/deepseek_harness/modules/deepseek_audit/flows/deepseek_auditFlowManager'

export const deepseek_auditModuleConfig = <ModuleRegistry> {
  moduleType: 'deepseek_harness',
  moduleSubType: 'deepseek_audit',
  moduleConcept: 'definition',
  mainComponent: defineAsyncComponent(() =>
    import('@/features/deepseek_harness/modules/deepseek_audit/components/Deepseek_auditMain.vue')
  ),
  subComponent: defineAsyncComponent(() =>
    import('@/features/deepseek_harness/modules/deepseek_audit/components/Deepseek_auditSub.vue')
  ),
  displayMode: 7,
  flowManager: deepseek_auditModuleFlowManager
}
