<template>
  <div class="lab-notes-avatar" aria-hidden="true">
    <span class="lab-notes-avatar__tab"></span>
    <span class="lab-notes-avatar__sheet">
      <i class="lab-notes-avatar__line"></i>
      <i class="lab-notes-avatar__line lab-notes-avatar__line--short"></i>
      <i class="lab-notes-avatar__dot"></i>
    </span>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.lab-notes-avatar {
  position: relative;
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  border-radius: 0.9rem;
  background: linear-gradient(145deg, #f1ffe8 0%, #dff6ee 100%);
  overflow: hidden;

  &__tab {
    position: absolute;
    top: 15%;
    left: 25%;
    width: 32%;
    height: 16%;
    border-radius: 0.22rem 0.22rem 0 0;
    background: #55b489;
  }

  &__sheet {
    position: absolute;
    top: 25%;
    left: 20%;
    width: 60%;
    height: 58%;
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    padding: 0.42rem 0.34rem;
    box-sizing: border-box;
    border: 1px solid #bfe5d0;
    border-radius: 0.26rem;
    background: #fbfffc;
    box-shadow: 0 0.1rem 0.22rem rgb(31 122 86 / 14%);
  }

  &__line {
    display: block;
    width: 82%;
    height: 0.12rem;
    border-radius: 999px;
    background: #5aa985;

    &--short {
      width: 54%;
    }
  }

  &__dot {
    display: block;
    width: 0.42rem;
    height: 0.42rem;
    margin-top: 0.08rem;
    border-radius: 50%;
    background: #f0a43c;
  }
}
</style>
