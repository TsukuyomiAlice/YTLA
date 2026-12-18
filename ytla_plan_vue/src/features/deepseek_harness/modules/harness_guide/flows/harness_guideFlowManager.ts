import type { Component } from 'vue'
import { defineAsyncComponent } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'

export class Harness_guideModuleFlowManager implements ModuleFlowManager {
  private flows = new Map<string, Component[]>()
  initialStep: Component | null = null

  registerFlow(flowName: string, steps: Component[]): void {
    this.flows.set(flowName, steps)
  }

  getSteps(flowName: string): Component[] {
    return this.flows.get(flowName) || []
  }
}

export const harness_guideModuleFlowManager = new Harness_guideModuleFlowManager()

harness_guideModuleFlowManager.registerFlow('harness_guide-main-steps', [
  defineAsyncComponent(() => import('@/features/deepseek_harness/modules/harness_guide/components/Harness_guideMain_00.vue')),
])

harness_guideModuleFlowManager.registerFlow('harness_guide-sub-steps', [
  defineAsyncComponent(() => import('@/features/deepseek_harness/modules/harness_guide/components/Harness_guideSub_00.vue')),
])
