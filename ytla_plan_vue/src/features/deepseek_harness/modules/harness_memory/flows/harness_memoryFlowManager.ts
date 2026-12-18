import type { Component } from 'vue'
import { defineAsyncComponent } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'

export class Harness_memoryModuleFlowManager implements ModuleFlowManager {
  private flows = new Map<string, Component[]>()
  initialStep: Component | null = null

  registerFlow(flowName: string, steps: Component[]): void {
    this.flows.set(flowName, steps)
  }

  getSteps(flowName: string): Component[] {
    return this.flows.get(flowName) || []
  }
}

export const harness_memoryModuleFlowManager = new Harness_memoryModuleFlowManager()

harness_memoryModuleFlowManager.registerFlow('harness_memory-main-steps', [
  defineAsyncComponent(() => import('@/features/deepseek_harness/modules/harness_memory/components/Harness_memoryMain_00.vue')),
])

harness_memoryModuleFlowManager.registerFlow('harness_memory-sub-steps', [
  defineAsyncComponent(() => import('@/features/deepseek_harness/modules/harness_memory/components/Harness_memorySub_00.vue')),
])
