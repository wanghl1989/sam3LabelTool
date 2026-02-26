<template>
  <div class="rounded-lg bg-gray-800 p-4">
    <h3 class="mb-4 text-sm font-medium text-gray-300">Inference Controls</h3>

    <!-- Propagation Settings -->
    <div class="mb-4 space-y-3">
      <div class="grid grid-cols-2 gap-4">
        <div>
          <label class="mb-1 block text-xs text-gray-400">Start Frame</label>
          <input
            type="number"
            :value="startFrame"
            @input="startFrame = parseInt($event.target.value)"
            min="0"
            :max="sessionStore.totalFrames - 1"
            class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white focus:border-primary-500 focus:outline-none"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs text-gray-400">End Frame</label>
          <input
            type="number"
            :value="endFrame"
            @input="endFrame = parseInt($event.target.value)"
            min="0"
            :max="sessionStore.totalFrames - 1"
            class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white focus:border-primary-500 focus:outline-none"
          />
        </div>
      </div>

      <div>
        <label class="mb-1 block text-xs text-gray-400">Direction</label>
        <select
          v-model="direction"
          class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white focus:border-primary-500 focus:outline-none"
        >
          <option value="both">Both directions</option>
          <option value="forward">Forward only</option>
          <option value="backward">Backward only</option>
        </select>
      </div>
    </div>

    <!-- Propagate Button -->
    <button
      :disabled="sam3.propagating || sam3.loading"
      class="w-full rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:bg-gray-600 disabled:text-gray-400"
      @click="handlePropagate"
    >
      <span v-if="sam3.propagating" class="flex items-center justify-center">
        <svg class="mr-2 h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
        </svg>
        Propagating... {{ Math.round(sam3.propagationProgress) }}%
      </span>
      <span v-else>Propagate Annotations</span>
    </button>

    <!-- Clear Button -->
    <button
      :disabled="sam3.loading"
      class="mt-2 w-full rounded-md border border-gray-600 px-4 py-2 text-sm font-medium text-gray-300 hover:bg-gray-700 disabled:cursor-not-allowed disabled:opacity-50"
      @click="handleClear"
    >
      Clear All Prompts
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useSessionStore } from '@/stores/session'
import { useSAM3 } from '@/composables/useSAM3'
import { toast } from 'vue-sonner'

const sessionStore = useSessionStore()
const sam3 = useSAM3()

const startFrame = ref(0)
const endFrame = ref(sessionStore.totalFrames - 1)
const direction = ref<'forward' | 'backward' | 'both'>('both')

async function handlePropagate() {
  try {
    for await (const result of sam3.propagate(startFrame.value, endFrame.value, direction.value)) {
      if (result.completed) {
        toast.success('Propagation complete')
      }
    }
  } catch (e: unknown) {
    const errorMsg = e instanceof Error ? e.message : 'Propagation failed'
    toast.error(errorMsg)
  }
}

async function handleClear() {
  try {
    await sam3.clearSession()
    toast.success('Session cleared')
  } catch (e: unknown) {
    const errorMsg = e instanceof Error ? e.message : 'Failed to clear session'
    toast.error(errorMsg)
  }
}
</script>
