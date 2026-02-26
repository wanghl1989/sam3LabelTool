<script setup lang="ts">
import Carousel from './Carousel.vue';

const props = defineProps<{
  frames: Array<{ index: number; image: string }>
  currentIndex: number
}>()

const emit = defineEmits<{
  'update:currentIndex': [value: number]
}>()

const handleSelect = (index: number) => {
  emit('update:currentIndex', index)
}

</script>

<template>
  <Carousel
    :total-items="frames.length"
    :current-index="currentIndex"
    :items-per-view="8"
    @select-item="handleSelect"
  >
    <template #item="{ index, isSelected }">
      <slot name="item" :index="index" :is-selected="isSelected"></slot>
    </template>
  </Carousel>
</template>
