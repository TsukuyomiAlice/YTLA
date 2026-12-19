import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { sphereModuleFlowManager } from '@/features/mathematics/modules/sphere/flows/sphereFlowManager'
createModuleFlowRegistry('mathematics', 'sphere', sphereModuleFlowManager)
import { sphereModuleConfig } from '@/features/mathematics/modules/sphere/registries/sphereModuleConfig.ts'
createModuleRegistry('mathematics', 'sphere', sphereModuleConfig)
