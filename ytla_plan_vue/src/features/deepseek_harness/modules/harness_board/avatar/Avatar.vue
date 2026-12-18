<template>
  <div class="board-avatar" aria-hidden="true">
    <span class="board-avatar__col board-avatar__col--one"></span>
    <span class="board-avatar__col board-avatar__col--two"></span>
    <span class="board-avatar__col board-avatar__col--three"></span>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.board-avatar {
  width: 100%;
  height: 100%;
  min-width: 2.4rem;
  min-height: 2.4rem;
  display: flex;
  align-items: stretch;
  justify-content: center;
  gap: 0.16rem;
  padding: 0.45rem 0.38rem;
  border-radius: 0.9rem;
  background: linear-gradient(145deg, #e5f4ff 0%, #d7f5ed 100%);
  box-sizing: border-box;

  &__col {
    flex: 1;
    border-radius: 0.2rem;
    background: rgb(15 76 110 / 26%);
  }

  &__col--one {
    height: 58%;
    background: #2e7bbf;
  }

  &__col--two {
    height: 82%;
    background: #168c87;
  }

  &__col--three {
    height: 40%;
    background: #d49a32;
  }
}
</style>
