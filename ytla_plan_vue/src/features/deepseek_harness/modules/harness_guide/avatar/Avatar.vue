<template>
  <div class="harness-guide-avatar" aria-hidden="true">
    <svg viewBox="0 0 48 48" role="presentation">
      <path d="M11 10.5h17.5a6 6 0 0 1 6 6V38H17a6 6 0 0 1-6-6V10.5Z" fill="currentColor" opacity=".16" />
      <path d="M16 15.5h12M16 21h14.5M16 26.5h9.5M16 32h11.5" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" />
      <path d="M35.5 10.5v27.5M35.5 10.5l3.5 3.5-3.5 3.5" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" opacity=".72" />
    </svg>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.harness-guide-avatar {
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  display: grid;
  place-items: center;
  padding: 0.2rem;
  border-radius: 0.9rem;
  color: #0f4c6e;
  background: linear-gradient(145deg, #e6f5ff 0%, #d9f7ed 100%);

  svg {
    width: 80%;
    height: 80%;
  }
}
</style>
