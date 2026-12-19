import type { Component } from 'vue'
import { defineAsyncComponent } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'

export class Idea_incubatorModuleFlowManager implements ModuleFlowManager {
  private flows = new Map<string, Component[]>()
  initialStep: Component | null = null

  registerFlow(flowName: string, steps: Component[]): void {
    this.flows.set(flowName, steps)
  }

  getSteps(flowName: string): Component[] {
    return this.flows.get(flowName) || []
  }
}

export const idea_incubatorModuleFlowManager = new Idea_incubatorModuleFlowManager()

idea_incubatorModuleFlowManager.registerFlow('idea_incubator-main-steps', [
  defineAsyncComponent(() => import('@/features/dsh_lab/modules/idea_incubator/components/Idea_incubatorMain_00.vue')),
])

idea_incubatorModuleFlowManager.registerFlow('idea_incubator-sub-steps', [
  defineAsyncComponent(() => import('@/features/dsh_lab/modules/idea_incubator/components/Idea_incubatorSub_00.vue')),
])
