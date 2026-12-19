<template>
  <div class="dsh-lab-type-avatar" aria-hidden="true">
    <svg viewBox="0 0 48 48" role="presentation">
      <path d="M18 7h12M19 7v7.5L11.2 31A6 6 0 0 0 16.6 40h14.8a6 6 0 0 0 5.4-9L29 14.5V7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />
      <path d="M14.8 29.5h18.4" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" />
      <circle cx="21" cy="34" r="1.7" fill="currentColor" opacity=".72" />
      <circle cx="27" cy="32" r="1.2" fill="currentColor" opacity=".55" />
      <circle cx="28" cy="36" r="1" fill="currentColor" opacity=".45" />
    </svg>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.dsh-lab-type-avatar {
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  display: grid;
  place-items: center;
  padding: 0.22rem;
  box-sizing: border-box;
  border-radius: 0.9rem;
  color: #1f7a56;
  background: linear-gradient(145deg, #efffe6 0%, #dcf6e8 55%, #e9f3ff 100%);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 60%);

  svg {
    width: 82%;
    height: 82%;
  }
}
</style>
