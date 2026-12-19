export type ModuleType = string;

export type ModuleSubType = string;

export interface ModuleIdentity {
  moduleType: ModuleType;
  moduleSubType: ModuleSubType;
}

export function createModuleKey(moduleType: ModuleType, moduleSubType: ModuleSubType): string {
  return `${moduleType}::${moduleSubType}`
}

export function isNumericModuleId(moduleId: string | number): boolean {
  return typeof moduleId === 'number' || /^\d+$/.test(moduleId)
}

export function getBuiltInModuleIdentity(moduleId: string): ModuleIdentity {
  if (moduleId === 'planManage') {
    return { moduleType: 'planManage', moduleSubType: 'planManager' }
  }
  return { moduleType: 'planManage', moduleSubType: moduleId }
}


export interface BaseModule<T = never> {
  module_id: number;
  belong_plan_id: number;
  belong_group_name: string;
  name: string;
  module_type: ModuleType;
  module_sub_type: ModuleSubType;
  tags: string;
  description: string;
  message: string;
  icon_path?: string;
  background_path?: string;
  delete_flag: string;
  active_flag: string;
  _type?: T;
}

export function resolveModuleIdentity(
  moduleId: string | number,
  modules: BaseModule[],
  explicitModuleType?: string,
  explicitModuleSubType?: string
): ModuleIdentity {
  if (explicitModuleType && explicitModuleSubType) {
    return { moduleType: explicitModuleType, moduleSubType: explicitModuleSubType }
  }
  if (isNumericModuleId(moduleId)) {
    const numericId = Number(moduleId)
    const module = modules.find(m => m.module_id === numericId)
    if (module) {
      return { moduleType: module.module_type, moduleSubType: module.module_sub_type }
    }
  } else if (typeof moduleId === 'string') {
    return getBuiltInModuleIdentity(moduleId)
  }
  return {
    moduleType: explicitModuleType || '',
    moduleSubType: explicitModuleSubType || ''
  }
}

export function parseTags(tagString: string): string[] {
  return tagString.split(',').map(t => t.trim()).filter(Boolean);
}
