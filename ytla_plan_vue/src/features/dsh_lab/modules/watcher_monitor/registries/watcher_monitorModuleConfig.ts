import { defineAsyncComponent } from 'vue'
import type { ModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { watcher_monitorModuleFlowManager } from '@/features/dsh_lab/modules/watcher_monitor/flows/watcher_monitorFlowManager'

export const watcher_monitorModuleConfig = <ModuleRegistry> {
  moduleType: 'dsh_lab',
  moduleSubType: 'watcher_monitor',
  moduleConcept: 'definition',
  mainComponent: defineAsyncComponent(() =>
    import('@/features/dsh_lab/modules/watcher_monitor/components/Watcher_monitorMain.vue')
  ),
  subComponent: defineAsyncComponent(() =>
    import('@/features/dsh_lab/modules/watcher_monitor/components/Watcher_monitorSub.vue')
  ),
  displayMode: 7,
  flowManager: watcher_monitorModuleFlowManager
}
