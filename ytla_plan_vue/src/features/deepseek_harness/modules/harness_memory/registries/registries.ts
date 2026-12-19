import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { harness_memoryModuleFlowManager } from '@/features/deepseek_harness/modules/harness_memory/flows/harness_memoryFlowManager.ts'
createModuleFlowRegistry('deepseek_harness', 'harness_memory', harness_memoryModuleFlowManager)
import { harness_memoryModuleConfig } from '@/features/deepseek_harness/modules/harness_memory/registries/harness_memoryModuleConfig.ts'
createModuleRegistry('deepseek_harness', 'harness_memory', harness_memoryModuleConfig)

