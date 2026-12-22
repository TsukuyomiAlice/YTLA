import { createModuleFlowRegistry } from '@/core/classic/modules/moduleCard/flows/moduleFlowRegistry.ts'
import { createModuleRegistry } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'

import { watcher_monitorModuleFlowManager } from '@/features/dsh_lab/modules/watcher_monitor/flows/watcher_monitorFlowManager.ts'
createModuleFlowRegistry('dsh_lab', 'watcher_monitor', watcher_monitorModuleFlowManager)
import { watcher_monitorModuleConfig } from '@/features/dsh_lab/modules/watcher_monitor/registries/watcher_monitorModuleConfig.ts'
createModuleRegistry('dsh_lab', 'watcher_monitor', watcher_monitorModuleConfig)
