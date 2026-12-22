import { defineAsyncComponent } from 'vue'
import type { ModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { transaction_managementModuleFlowManager } from '@/features/investment/modules/transaction_management/flows/transaction_managementFlowManager'

export const transaction_managementModuleConfig = <ModuleRegistry> {
  moduleType: 'investment',
  moduleSubType: 'transaction_management',
  moduleConcept: 'space',
  mainComponent: defineAsyncComponent(() =>
    import('@/features/investment/modules/transaction_management/components/Transaction_managementMain.vue')
  ),
  subComponent: defineAsyncComponent(() =>
    import('@/features/investment/modules/transaction_management/components/Transaction_managementSub.vue')
  ),
  displayMode: 7,
  flowManager: transaction_managementModuleFlowManager
}
