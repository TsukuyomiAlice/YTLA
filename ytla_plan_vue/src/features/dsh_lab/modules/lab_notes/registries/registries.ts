import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { lab_notesModuleFlowManager } from '@/features/dsh_lab/modules/lab_notes/flows/lab_notesFlowManager.ts'
createModuleFlowRegistry('dsh_lab', 'lab_notes', lab_notesModuleFlowManager)
import { lab_notesModuleConfig } from '@/features/dsh_lab/modules/lab_notes/registries/lab_notesModuleConfig.ts'
createModuleRegistry('dsh_lab', 'lab_notes', lab_notesModuleConfig)

