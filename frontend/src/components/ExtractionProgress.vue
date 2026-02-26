<template>
  <Transition name="fade">
    <div
      v-if="show"
      class="fixed inset-0 z-[9999] flex flex-col items-center justify-center bg-gray-900/90 backdrop-blur-md"
    >
      <!-- Spinner -->
      <div
        class="mb-8 h-20 w-20 animate-spin rounded-full border-4 border-gray-700 border-t-primary-500"
      ></div>

      <!-- Title -->
      <h2 class="mb-6 text-2xl font-bold text-white">Extracting Frames</h2>

      <!-- Progress Container -->
      <div class="w-full max-w-md px-8">
        <!-- Progress Bar -->
        <div class="mb-4">
          <div class="mb-3 flex items-center justify-between text-lg">
            <span class="text-gray-300">Progress</span>
            <span class="font-bold text-white"
              >{{ Math.round(safeProgress) }}%</span
            >
          </div>
          <div
            class="h-4 w-full overflow-hidden rounded-full bg-gray-700 shadow-inner"
          >
            <div
              class="h-full bg-linear-to-r from-primary-600 via-primary-500 to-green-500 transition-all duration-300 ease-out"
              :style="{ width: `${safeProgress}%` }"
            ></div>
          </div>
        </div>

        <!-- Frame Info -->
        <div
          v-if="safeCurrent > 0"
          class="flex items-center justify-center gap-2 text-lg text-gray-300"
        >
          <svg
            class="h-5 w-5"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
            />
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
            />
          </svg>
          <span>Frame {{ safeCurrent }} / {{ safeTotal }}</span>
        </div>

        <!-- Info Text -->
        <p class="mt-6 text-center text-sm text-gray-400">
          Please wait while we extract frames from your video...
        </p>
      </div>
    </div>
  </Transition>
</template>

<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    show: boolean;
    progress: number;
    current: number;
    total: number;
  }>(),
  {
    show: false,
    progress: 0,
    current: 0,
    total: 0,
  },
);

// Computed properties to handle NaN
const safeProgress = computed(() => {
  return isNaN(props.progress) ? 0 : props.progress;
});

const safeCurrent = computed(() => {
  return isNaN(props.current) ? 0 : props.current;
});

const safeTotal = computed(() => {
  return isNaN(props.total) ? 0 : props.total;
});
</script>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
