import type { Component } from 'vue'
import { defineAsyncComponent } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'

export class Deepseek_auditModuleFlowManager implements ModuleFlowManager {
  private flows = new Map<string, Component[]>()
  initialStep: Component | null = null

  registerFlow(flowName: string, steps: Component[]): void {
    this.flows.set(flowName, steps)
  }

  getSteps(flowName: string): Component[] {
    return this.flows.get(flowName) || []
  }
}

export const deepseek_auditModuleFlowManager = new Deepseek_auditModuleFlowManager()

deepseek_auditModuleFlowManager.registerFlow('deepseek_audit-main-steps', [
  defineAsyncComponent(() => import('@/features/deepseek_harness/modules/deepseek_audit/components/Deepseek_auditMain_00.vue')),
])

deepseek_auditModuleFlowManager.registerFlow('deepseek_audit-sub-steps', [
  defineAsyncComponent(() => import('@/features/deepseek_harness/modules/deepseek_audit/components/Deepseek_auditSub_00.vue')),
])
