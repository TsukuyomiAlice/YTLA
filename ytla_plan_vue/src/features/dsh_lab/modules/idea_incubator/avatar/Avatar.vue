<template>
  <div class="idea-incubator-avatar" aria-hidden="true">
    <svg viewBox="0 0 48 48" role="presentation">
      <path d="M24 7a11 11 0 0 0-6.7 19.7c1.1.9 1.7 2.2 1.7 3.6V32h10v-1.7c0-1.4.6-2.7 1.7-3.6A11 11 0 0 0 24 7Z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round" />
      <path d="M19 35.5h10M20.5 40h7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" />
      <path d="M24 13.5v5M21.5 16h5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" opacity=".75" />
      <circle cx="24" cy="24" r="2.4" fill="currentColor" opacity=".55" />
    </svg>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.idea-incubator-avatar {
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  display: grid;
  place-items: center;
  padding: 0.22rem;
  box-sizing: border-box;
  border-radius: 0.9rem;
  color: #4b4fc0;
  background: linear-gradient(145deg, #f0f1ff 0%, #e3e6ff 55%, #f3edff 100%);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 60%);

  svg {
    width: 82%;
    height: 82%;
  }
}
</style>
