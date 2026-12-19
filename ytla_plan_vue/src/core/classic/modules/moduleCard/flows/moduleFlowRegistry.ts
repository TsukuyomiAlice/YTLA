import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'
import { createModuleKey, type ModuleType, type ModuleSubType } from '@/core/classic/modules/moduleCard/definitions/moduleTypes.ts'

const flowModuleManagers = new Map<string, ModuleFlowManager>()

export function createModuleFlowRegistry (
  moduleType: ModuleType,
  moduleSubType: ModuleSubType,
  manager: ModuleFlowManager
) {
  flowModuleManagers.set(createModuleKey(moduleType, moduleSubType), manager)
}

export function getModuleFlowManager(moduleType: ModuleType, moduleSubType: ModuleSubType): ModuleFlowManager | undefined {
  return flowModuleManagers.get(createModuleKey(moduleType, moduleSubType))
}

export function getDefaultModuleFlowManager(): ModuleFlowManager {
  return <ModuleFlowManager>flowModuleManagers.values().next().value
}
