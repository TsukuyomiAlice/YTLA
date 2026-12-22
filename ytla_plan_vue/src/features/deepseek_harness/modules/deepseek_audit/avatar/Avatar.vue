<template>
  <div class="deepseek-audit-avatar" aria-hidden="true">
    <svg viewBox="0 0 48 48" role="presentation">
      <rect x="7" y="8" width="34" height="32" rx="5" fill="none" stroke="currentColor" stroke-width="2.4" />
      <path d="M14 30V19M20 30V15M26 30V22M32 30V17" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" />
      <path d="M13 36h22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" opacity=".55" />
      <circle cx="35.5" cy="13.5" r="1.9" fill="currentColor" opacity=".7" />
    </svg>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.deepseek-audit-avatar {
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  display: grid;
  place-items: center;
  padding: 0.22rem;
  box-sizing: border-box;
  border-radius: 0.9rem;
  color: #6b4f9e;
  background: linear-gradient(145deg, #f4efff 0%, #eef3ff 55%, #f7f0ff 100%);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 60%);

  svg {
    width: 82%;
    height: 82%;
  }
}
</style>
