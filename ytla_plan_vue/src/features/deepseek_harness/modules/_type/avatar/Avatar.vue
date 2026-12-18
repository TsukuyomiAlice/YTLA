<template>
  <div class="harness-type-avatar" aria-hidden="true">
    <span class="harness-type-avatar__mark">DH</span>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.harness-type-avatar {
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  display: grid;
  place-items: center;
  border-radius: 0.85rem;
  background: linear-gradient(135deg, #0f3b68 0%, #1b6c93 55%, #2fb8a6 100%);
  color: #f7fbff;
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 18%);

  &__mark {
    font-size: 0.76rem;
    font-weight: 800;
    letter-spacing: 0.06em;
  }
}
</style>
