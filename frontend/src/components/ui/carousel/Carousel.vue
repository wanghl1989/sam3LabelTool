<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { cn } from '@/lib/utils'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    totalItems: number
    currentIndex?: number
    itemsPerView?: number
    gap?: string
  }>(),
  {
    currentIndex: 0,
    itemsPerView: 6,
    gap: '0.5rem'
  }
)

const emit = defineEmits<{
  'update:currentIndex': [value: number]
  'select-item': [index: number]
}>()

const containerRef = ref<HTMLElement>()
const scrollPosition = ref(0)

// Convert gap string to pixels (handles '0.5rem', '8px', etc.)
const gapInPixels = computed(() => {
  const gap = props.gap || '0.5rem'
  if (gap.endsWith('rem')) {
    return parseFloat(gap) * 16 // 1rem = 16px (assuming default)
  } else if (gap.endsWith('px')) {
    return parseFloat(gap)
  }
  return parseFloat(gap) || 8
})

const itemWidth = computed(() => {
  return `calc((100% - ${(props.itemsPerView - 1) * gapInPixels.value}px) / ${props.itemsPerView})`
})

const canScrollLeft = computed(() => scrollPosition.value > 0)
const canScrollRight = computed(() => {
  if (!containerRef.value) return false
  const maxScroll = containerRef.value.scrollWidth - containerRef.value.clientWidth
  return scrollPosition.value < maxScroll
})

const visibleStart = computed(() => {
  // Estimate item width percentage for visibility calculation
  const estimatedWidthPercent = 100 / props.itemsPerView
  return Math.floor(scrollPosition.value / (estimatedWidthPercent * containerRef.value?.clientWidth || 100))
})

const scroll = (direction: 'left' | 'right') => {
  if (!containerRef.value) return

  const scrollAmount = containerRef.value.clientWidth * 0.8
  const newScroll = direction === 'left'
    ? scrollPosition.value - scrollAmount
    : scrollPosition.value + scrollAmount

  containerRef.value.scrollTo({
    left: Math.max(0, newScroll),
    behavior: 'smooth'
  })
}

const scrollToIndex = (index: number) => {
  if (!containerRef.value) return

  const itemElements = containerRef.value.querySelectorAll('.carousel-item')
  const targetItem = itemElements[index] as HTMLElement

  if (targetItem) {
    targetItem.scrollIntoView({
      behavior: 'smooth',
      block: 'nearest',
      inline: 'center'
    })
  }
}

const handleScroll = () => {
  if (containerRef.value) {
    scrollPosition.value = containerRef.value.scrollLeft
  }
}

const selectItem = (index: number) => {
  emit('select-item', index)
  emit('update:currentIndex', index)
}

// Watch for index changes from outside
watch(() => props.currentIndex, (newIndex) => {
  scrollToIndex(newIndex)
})
</script>

<template>
  <div class="relative w-full">
    <!-- Scroll Buttons -->
    <button
      v-if="canScrollLeft"
      :class="cn(
        'absolute left-0 top-1/2 z-10 -translate-y-1/2 rounded-full bg-gray-900/80 p-2 text-white shadow-lg transition-all hover:bg-gray-800',
        'disabled:opacity-50 disabled:cursor-not-allowed'
      )"
      @click="scroll('left')"
    >
      <ChevronLeft :size="20" />
    </button>

    <button
      v-if="canScrollRight"
      :class="cn(
        'absolute right-0 top-1/2 z-10 -translate-y-1/2 rounded-full bg-gray-900/80 p-2 text-white shadow-lg transition-all hover:bg-gray-800',
        'disabled:opacity-50 disabled:cursor-not-allowed'
      )"
      @click="scroll('right')"
    >
      <ChevronRight :size="20" />
    </button>

    <!-- Carousel Container -->
    <div
      ref="containerRef"
      class="flex items-stretch gap-2 overflow-x-auto scroll-smooth px-1 py-2"
      :style="{ gap }"
      @scroll="handleScroll"
    >
      <div
        v-for="index in totalItems"
        :key="index"
        :class="cn(
          'carousel-item flex-shrink-0 cursor-pointer rounded-lg border-2 transition-all overflow-hidden',
          'hover:border-gray-500 hover:scale-105',
          currentIndex === index - 1
            ? 'border-primary-500 ring-2 ring-primary-500/50'
            : 'border-gray-600'
        )"
        :style="{ width: itemWidth, height: '100%' }"
        @click="selectItem(index - 1)"
      >
        <div class="relative h-full w-full">
          <slot name="item" :index="index - 1" :is-selected="currentIndex === index - 1">
            <div class="flex h-full w-full items-center justify-center bg-gray-800 text-gray-400">
              {{ index }}
            </div>
          </slot>
        </div>
      </div>
    </div>
  </div>
</template>
