import type { Component } from 'vue'
import { defineAsyncComponent } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'

export class Harness_boardModuleFlowManager implements ModuleFlowManager {
  private flows = new Map<string, Component[]>()
  initialStep: Component | null = null

  registerFlow(flowName: string, steps: Component[]): void {
    this.flows.set(flowName, steps)
  }

  getSteps(flowName: string): Component[] {
    return this.flows.get(flowName) || []
  }
}

export const harness_boardModuleFlowManager = new Harness_boardModuleFlowManager()

harness_boardModuleFlowManager.registerFlow('harness_board-main-steps', [
  defineAsyncComponent(() => import('@/features/deepseek_harness/modules/harness_board/components/Harness_boardMain_00.vue')),
])

harness_boardModuleFlowManager.registerFlow('harness_board-sub-steps', [
  defineAsyncComponent(() => import('@/features/deepseek_harness/modules/harness_board/components/Harness_boardSub_00.vue')),
])
