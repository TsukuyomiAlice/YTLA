<template>
  <!-- 渲染当前步骤组件 -->
  <component :is="currentStep()" />
</template>

<script setup lang="ts">
import { type Component, computed } from 'vue'
import { type FrameType } from '@/core/classic/modules/moduleCard/composables/useModuleStepManager.ts'
const props = withDefaults(defineProps<{
  moduleType?: string
  moduleSubType?: string
  flowName?: string
  frameType?: FrameType
}>(), {
  moduleType: '',
  moduleSubType: '',
  flowName: '',
  frameType: 'main'
})

import { getModuleConfig } from '@/core/classic/modules/moduleCard/factories/moduleRegistry.ts'
const moduleConfig = computed(() => getModuleConfig(props.moduleType, props.moduleSubType))
const stepConfig = computed(() => {
  return (moduleConfig.value?.flowManager?.getSteps(props.flowName) || []) as Component[]
})

import { useModuleStepManager } from '@/core/classic/modules/moduleCard/composables/useModuleStepManager.ts'
const { currentStep, handleJump, handleNext, handlePrev } = useModuleStepManager(
  stepConfig.value, props.frameType
)

defineExpose({
  handleJump,
  handleNext,
  handlePrev
})
</script>

<style scoped lang="scss">

</style>
