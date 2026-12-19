import { defineAsyncComponent } from 'vue'
import type { ModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { idea_incubatorModuleFlowManager } from '@/features/dsh_lab/modules/idea_incubator/flows/idea_incubatorFlowManager'

export const idea_incubatorModuleConfig = <ModuleRegistry> {
  moduleType: 'dsh_lab',
  moduleSubType: 'idea_incubator',
  moduleConcept: 'definition',
  mainComponent: defineAsyncComponent(() =>
    import('@/features/dsh_lab/modules/idea_incubator/components/Idea_incubatorMain.vue')
  ),
  subComponent: defineAsyncComponent(() =>
    import('@/features/dsh_lab/modules/idea_incubator/components/Idea_incubatorSub.vue')
  ),
  displayMode: 7,
  flowManager: idea_incubatorModuleFlowManager
}
