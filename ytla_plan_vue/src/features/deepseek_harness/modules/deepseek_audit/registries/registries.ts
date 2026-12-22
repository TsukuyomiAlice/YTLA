import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { deepseek_auditModuleFlowManager } from '@/features/deepseek_harness/modules/deepseek_audit/flows/deepseek_auditFlowManager.ts'
createModuleFlowRegistry('deepseek_harness', 'deepseek_audit', deepseek_auditModuleFlowManager)
import { deepseek_auditModuleConfig } from '@/features/deepseek_harness/modules/deepseek_audit/registries/deepseek_auditModuleConfig.ts'
createModuleRegistry('deepseek_harness', 'deepseek_audit', deepseek_auditModuleConfig)
