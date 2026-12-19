import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { idea_incubatorModuleFlowManager } from '@/features/dsh_lab/modules/idea_incubator/flows/idea_incubatorFlowManager.ts'
createModuleFlowRegistry('dsh_lab', 'idea_incubator', idea_incubatorModuleFlowManager)
import { idea_incubatorModuleConfig } from '@/features/dsh_lab/modules/idea_incubator/registries/idea_incubatorModuleConfig.ts'
createModuleRegistry('dsh_lab', 'idea_incubator', idea_incubatorModuleConfig)
