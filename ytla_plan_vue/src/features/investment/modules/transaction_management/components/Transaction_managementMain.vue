<template>
  <ModuleFlowNavigator
    ref="flowNavigator"
    module-type="investment"
    module-sub-type="transaction_management"
    flow-name="transaction_management-main-steps"
    frame-type="main"
    @next-step="handleNext"
    @prev-step="handlePrev"
  />
</template>

<script setup lang="ts">
import { ref } from 'vue'
import ModuleFlowNavigator from '@/core/classic/modules/moduleCard/layouts/ModuleFlowNavigator.vue'

const flowNavigator = ref<InstanceType<typeof ModuleFlowNavigator>>()

const handleNext = () => {
  flowNavigator.value?.handleNext()
}
const handlePrev = () => {
  flowNavigator.value?.handlePrev()
}
</script>
<style scoped lang="scss">

</style>
