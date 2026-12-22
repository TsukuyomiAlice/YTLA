import type { Component } from 'vue'
import { defineAsyncComponent } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'

export class Transaction_managementModuleFlowManager implements ModuleFlowManager {
  private flows = new Map<string, Component[]>()
  initialStep: Component | null = null

  registerFlow(flowName: string, steps: Component[]): void {
    this.flows.set(flowName, steps)
  }

  getSteps(flowName: string): Component[] {
    return this.flows.get(flowName) || []
  }
}

export const transaction_managementModuleFlowManager = new Transaction_managementModuleFlowManager()

transaction_managementModuleFlowManager.registerFlow('transaction_management-main-steps', [
  defineAsyncComponent(() => import('@/features/investment/modules/transaction_management/components/Transaction_managementMain_00.vue')),
])

transaction_managementModuleFlowManager.registerFlow('transaction_management-sub-steps', [
  defineAsyncComponent(() => import('@/features/investment/modules/transaction_management/components/Transaction_managementSub_00.vue')),
])
