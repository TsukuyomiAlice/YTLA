<template>
  <div class="watcher-monitor-avatar" aria-hidden="true">
    <svg viewBox="0 0 48 48" role="presentation">
      <rect x="7" y="10" width="34" height="24" rx="4.5" fill="none" stroke="currentColor" stroke-width="2.4" />
      <path d="M13 25h5l3-8 4 13 3-7h7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />
      <path d="M18 40h12M24 34v6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" />
      <circle cx="36.5" cy="15.5" r="1.8" fill="currentColor" opacity=".65" />
    </svg>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.watcher-monitor-avatar {
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  display: grid;
  place-items: center;
  padding: 0.22rem;
  box-sizing: border-box;
  border-radius: 0.9rem;
  color: #1f6f78;
  background: linear-gradient(145deg, #eafcff 0%, #dff4f4 55%, #eef1ff 100%);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 60%);

  svg {
    width: 82%;
    height: 82%;
  }
}
</style>
