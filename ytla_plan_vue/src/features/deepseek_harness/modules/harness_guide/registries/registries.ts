import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { harness_guideModuleFlowManager } from '@/features/deepseek_harness/modules/harness_guide/flows/harness_guideFlowManager.ts'
createModuleFlowRegistry('deepseek_harness', 'harness_guide', harness_guideModuleFlowManager)
import { harness_guideModuleConfig } from '@/features/deepseek_harness/modules/harness_guide/registries/harness_guideModuleConfig.ts'
createModuleRegistry('deepseek_harness', 'harness_guide', harness_guideModuleConfig)

