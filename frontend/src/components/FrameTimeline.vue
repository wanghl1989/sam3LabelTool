<template>
  <div class="space-y-2 rounded-lg bg-gray-800 p-4">
    <!-- Progress Bar -->
    <div class="relative h-2 overflow-hidden rounded-full bg-gray-700">
      <div
        class="absolute h-full bg-primary-500 transition-all duration-150"
        :style="{ width: `${sessionStore.progress}%` }"
      />
    </div>

    <!-- Frame Info & Controls -->
    <div class="flex items-center justify-between">
      <div class="flex items-center gap-2">
        <button
          :disabled="!sessionStore.canGoBack"
          class="rounded p-2 text-gray-400 hover:bg-gray-700 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
          @click="sessionStore.goBack"
          title="Previous frame"
        >
          <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
          </svg>
        </button>

        <button
          :disabled="!sessionStore.canGoForward"
          class="rounded p-2 text-gray-400 hover:bg-gray-700 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
          @click="sessionStore.goForward"
          title="Next frame"
        >
          <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
          </svg>
        </button>

        <span class="text-sm font-mono text-gray-300">
          Frame {{ sessionStore.currentFrame + 1 }} / {{ sessionStore.totalFrames }}
        </span>
      </div>

      <div class="flex items-center gap-2">
        <button
          class="rounded p-2 text-gray-400 hover:bg-gray-700 hover:text-white"
          @click="sessionStore.goToStart"
          title="Go to first frame"
        >
          <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
          </svg>
        </button>

        <button
          class="rounded p-2 text-gray-400 hover:bg-gray-700 hover:text-white"
          @click="sessionStore.goToEnd"
          title="Go to last frame"
        >
          <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 5l7 7-7 7M5 5l7 7-7 7" />
          </svg>
        </button>
      </div>
    </div>

    <!-- Frame Slider -->
    <input
      type="range"
      min="0"
      :max="Math.max(0, sessionStore.totalFrames - 1)"
      :value="sessionStore.currentFrame"
      @input="handleFrameChange"
      class="w-full cursor-pointer accent-primary-500"
    />

    <!-- Annotated Frames Indicator -->
    <div v-if="annotatedFrames.length > 0" class="flex items-center gap-2 text-xs text-gray-400">
      <svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
      <span>{{ annotatedFrames.length }} frames annotated</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useSessionStore } from '@/stores/session'
import { useAnnotationsStore } from '@/stores/annotations'
import { useSAM3 } from '@/composables/useSAM3'

const sessionStore = useSessionStore()
const annotationsStore = useAnnotationsStore()
const sam3 = useSAM3()

const annotatedFrames = computed(() => annotationsStore.annotatedFrames)

async function handleFrameChange(event: Event) {
  const target = event.target as HTMLInputElement
  const frameIndex = parseInt(target.value)

  if (frameIndex !== sessionStore.currentFrame) {
    sessionStore.setFrame(frameIndex)
    await sam3.loadFrame(frameIndex)
  }
}
</script>
