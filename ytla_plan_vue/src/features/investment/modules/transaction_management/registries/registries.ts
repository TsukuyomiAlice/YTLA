import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { transaction_managementModuleFlowManager } from '@/features/investment/modules/transaction_management/flows/transaction_managementFlowManager.ts'
createModuleFlowRegistry('investment', 'transaction_management', transaction_managementModuleFlowManager)
import { transaction_managementModuleConfig } from '@/features/investment/modules/transaction_management/registries/transaction_managementModuleConfig.ts'
createModuleRegistry('investment', 'transaction_management', transaction_managementModuleConfig)
