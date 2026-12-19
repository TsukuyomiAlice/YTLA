import { defineAsyncComponent } from 'vue'
import type { ModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
import { lab_notesModuleFlowManager } from '@/features/dsh_lab/modules/lab_notes/flows/lab_notesFlowManager'

export const lab_notesModuleConfig = <ModuleRegistry> {
  moduleType: 'dsh_lab',
  moduleSubType: 'lab_notes',
  moduleConcept: 'definition',
  mainComponent: defineAsyncComponent(() => 
    import('@/features/dsh_lab/modules/lab_notes/components/Lab_notesMain.vue')
  ),
  subComponent: defineAsyncComponent(() => 
    import('@/features/dsh_lab/modules/lab_notes/components/Lab_notesSub.vue')
  ),
  displayMode: 7,
  flowManager: lab_notesModuleFlowManager
}
