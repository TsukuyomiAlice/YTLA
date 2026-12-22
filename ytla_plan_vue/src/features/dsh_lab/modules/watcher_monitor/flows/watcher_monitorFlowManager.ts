import type { Component } from 'vue'
import { defineAsyncComponent } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'

export class Watcher_monitorModuleFlowManager implements ModuleFlowManager {
  private flows = new Map<string, Component[]>()
  initialStep: Component | null = null

  registerFlow(flowName: string, steps: Component[]): void {
    this.flows.set(flowName, steps)
  }

  getSteps(flowName: string): Component[] {
    return this.flows.get(flowName) || []
  }
}

export const watcher_monitorModuleFlowManager = new Watcher_monitorModuleFlowManager()

watcher_monitorModuleFlowManager.registerFlow('watcher_monitor-main-steps', [
  defineAsyncComponent(() => import('@/features/dsh_lab/modules/watcher_monitor/components/Watcher_monitorMain_00.vue')),
])

watcher_monitorModuleFlowManager.registerFlow('watcher_monitor-sub-steps', [
  defineAsyncComponent(() => import('@/features/dsh_lab/modules/watcher_monitor/components/Watcher_monitorSub_00.vue')),
])
