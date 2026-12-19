import type { Component } from 'vue'
import { defineAsyncComponent } from 'vue'
import type { ModuleFlowManager } from '@/core/classic/frame/main/definitions/flowManagerTypes.ts'

export class Lab_notesModuleFlowManager implements ModuleFlowManager {
  private flows = new Map<string, Component[]>()
  initialStep: Component | null = null

  registerFlow(flowName: string, steps: Component[]): void {
    this.flows.set(flowName, steps)
  }

  getSteps(flowName: string): Component[] {
    return this.flows.get(flowName) || []
  }
}

export const lab_notesModuleFlowManager = new Lab_notesModuleFlowManager()

lab_notesModuleFlowManager.registerFlow('lab_notes-main-steps', [
  defineAsyncComponent(() => import('@/features/dsh_lab/modules/lab_notes/components/Lab_notesMain_00.vue')),
])

lab_notesModuleFlowManager.registerFlow('lab_notes-sub-steps', [
  defineAsyncComponent(() => import('@/features/dsh_lab/modules/lab_notes/components/Lab_notesSub_00.vue')),
])
