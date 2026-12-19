import type { Component } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'
import { createModuleKey } from '@/core/classic/modules/moduleCard/definitions/moduleTypes.ts'

export interface ModuleRegistry<T extends string = string> {
  moduleType: string
  moduleSubType: string
  moduleConcept: 'system' | 'time' | 'space' | 'definition'  | 'relation' | 'interaction'
  mainComponent: Component
  subComponent?: Component
  displayMode: number
  flowManager?: ModuleFlowManager
}

const moduleRegistryStore = new Map<string, ModuleRegistry>()

export const createModuleRegistry = <T extends string>(
  moduleType: string,
  moduleSubType: string,
  config: ModuleRegistry<T>
): ModuleRegistry<T> => {
  moduleRegistryStore.set(createModuleKey(moduleType, moduleSubType), config)
  return config
}

export const getModuleConfig = (moduleType: string, moduleSubType: string): ModuleRegistry | undefined => {
  return moduleRegistryStore.get(createModuleKey(moduleType, moduleSubType))
}


export function getRegisteredModules(): ModuleRegistry[] {
  return Array.from(moduleRegistryStore.values())
}

export const getAllModuleRegistries = (): Map<string, ModuleRegistry> => {
  return moduleRegistryStore
}

export const clearAllModuleRegistries = (): void => {
  moduleRegistryStore.clear()
}
