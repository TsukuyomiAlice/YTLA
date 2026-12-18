<template>
  <div class="memory-avatar" aria-hidden="true">
    <span class="memory-avatar__sheet memory-avatar__sheet--back"></span>
    <span class="memory-avatar__sheet memory-avatar__sheet--front">
      <i class="memory-avatar__fold"></i>
      <i class="memory-avatar__line"></i>
      <i class="memory-avatar__line memory-avatar__line--short"></i>
    </span>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.memory-avatar {
  position: relative;
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  border-radius: 0.9rem;
  background: linear-gradient(145deg, #f0edff 0%, #e3f4ff 100%);
  overflow: hidden;

  &__sheet {
    position: absolute;
    width: 48%;
    height: 58%;
    border-radius: 0.28rem;
    box-shadow: 0 0.1rem 0.22rem rgb(64 48 150 / 18%);
    transform: rotate(-8deg);
  }

  &__sheet--back {
    top: 19%;
    left: 21%;
    background: #b8aef4;
    transform: rotate(-14deg);
  }

  &__sheet--front {
    top: 23%;
    left: 31%;
    border: 1px solid #d6cffb;
    background: #fdfcff;
    display: flex;
    flex-direction: column;
    gap: 0.22rem;
    padding: 0.5rem 0.3rem 0.25rem;
    box-sizing: border-box;
  }

  &__fold {
    position: absolute;
    top: 0;
    right: 0;
    width: 0.55rem;
    height: 0.55rem;
    border-left: 1px solid #d6cffb;
    border-bottom: 1px solid #d6cffb;
    background: #e8e3ff;
    clip-path: polygon(0 0, 100% 100%, 0 100%);
  }

  &__line {
    display: block;
    width: 78%;
    height: 0.13rem;
    margin-left: 0.12rem;
    border-radius: 999px;
    background: #8a7bd7;

    &--short {
      width: 52%;
    }
  }
}
</style>
