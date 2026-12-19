import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { harness_boardModuleFlowManager } from '@/features/deepseek_harness/modules/harness_board/flows/harness_boardFlowManager.ts'
createModuleFlowRegistry('deepseek_harness', 'harness_board', harness_boardModuleFlowManager)
import { harness_boardModuleConfig } from '@/features/deepseek_harness/modules/harness_board/registries/harness_boardModuleConfig.ts'
createModuleRegistry('deepseek_harness', 'harness_board', harness_boardModuleConfig)

