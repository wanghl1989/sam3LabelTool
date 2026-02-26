<template>
  <div class="rounded-lg border border-gray-700 bg-gray-800 p-4">
    <div class="mb-4 flex items-center justify-between">
      <h3 class="text-lg font-medium text-white">Extracted Frames</h3>
      <div class="flex items-center gap-4 text-sm text-gray-400">
        <span>Total: {{ frames.length }} frames</span>
        <span>Stride: {{ stride }}</span>
      </div>
    </div>

    <div v-if="frames.length === 0" class="py-8 text-center text-gray-500">
      No frames extracted yet
    </div>

    <div v-else class="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
      <div
        v-for="(frame, index) in frames"
        :key="frame.index"
        class="group relative aspect-video cursor-pointer overflow-hidden rounded-lg border-2 transition-all"
        :class="selectedIndex === index ? 'border-primary-500' : 'border-gray-700 hover:border-gray-500'"
        @click="selectFrame(index)"
      >
        <img
          :src="`data:image/jpeg;base64,${frame.image}`"
          :alt="`Frame ${frame.index}`"
          class="h-full w-full object-cover"
        />

        <!-- Frame number overlay -->
        <div class="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 to-transparent p-2">
          <span class="text-sm font-medium text-white">Frame {{ frame.index }}</span>
        </div>

        <!-- Selected indicator -->
        <div
          v-if="selectedIndex === index"
          class="absolute right-2 top-2 flex h-6 w-6 items-center justify-center rounded-full bg-primary-500 text-white"
        >
          <svg class="h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
            <path
              fill-rule="evenodd"
              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
              clip-rule="evenodd"
            />
          </svg>
        </div>
      </div>
    </div>

    <!-- Frame info when selected -->
    <div v-if="selectedFrame" class="mt-4 rounded-md bg-gray-900 p-3">
      <div class="flex items-center justify-between">
        <div>
          <span class="text-sm font-medium text-white">Selected: Frame {{ selectedFrame.index }}</span>
          <span class="ml-4 text-sm text-gray-400">Size: {{ videoInfo?.width }}x{{ videoInfo?.height }}</span>
        </div>
        <button
          class="rounded-md bg-primary-600 px-3 py-1 text-sm font-medium text-white hover:bg-primary-700"
          @click="useSelectedFrame"
        >
          Use This Frame
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useSessionStore } from '@/stores/session'
import type { FrameData } from '@/api'

const sessionStore = useSessionStore()

const selectedIndex = ref<number | null>(null)

const frames = computed(() => sessionStore.frames)
const stride = computed(() => sessionStore.stride)
const videoInfo = computed(() => sessionStore.videoInfo)

const selectedFrame = computed(() => {
  if (selectedIndex.value === null) return null
  return frames.value[selectedIndex.value]
})

function selectFrame(index: number) {
  selectedIndex.value = index
}

function useSelectedFrame() {
  if (selectedFrame.value) {
    sessionStore.setFrameData(selectedFrame.value)
    sessionStore.setFrame(selectedFrame.value.index)
  }
}
</script>
