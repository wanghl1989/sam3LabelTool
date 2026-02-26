<template>
  <div class="max-h-64 overflow-hidden rounded-lg bg-gray-800">
    <div class="border-b border-gray-700 p-4">
      <h3 class="text-sm font-medium text-gray-300">Objects</h3>
    </div>

    <div class="max-h-52 overflow-y-auto p-2">
      <div v-if="objectIds.length === 0" class="py-4 text-center text-sm text-gray-500">
        No objects yet. Add prompts to start annotating.
      </div>

      <div v-else class="space-y-2">
        <div
          v-for="objId in objectIds"
          :key="objId"
          :class="[
            'flex items-center justify-between rounded-md px-3 py-2 transition-colors',
            selectedObjId === objId ? 'bg-gray-700' : 'hover:bg-gray-750',
          ]"
          @click="selectedObjId = objId"
        >
          <div class="flex items-center gap-2">
            <!-- Color indicator -->
            <div
              class="h-3 w-3 rounded-full"
              :style="{ backgroundColor: getObjectColor(objId) }"
            />
            <span class="text-sm text-gray-300">Object {{ objId }}</span>
          </div>

          <!-- Frame count -->
          <span class="text-xs text-gray-500">
            {{ getFrameCount(objId) }} frames
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useAnnotationsStore } from '@/stores/annotations'

const annotationsStore = useAnnotationsStore()

const selectedObjId = ref<number | null>(null)

const objectIds = computed(() => annotationsStore.getAllObjectIds())

const colors = [
  '#3b82f6', // Blue
  '#ef4444', // Red
  '#22c55e', // Green
  '#eab308', // Yellow
  '#a855f7', // Purple
  '#06b6d4', // Cyan
  '#f97316', // Orange
  '#ec4899', // Pink
]

function getObjectColor(objId: number): string {
  return colors[(objId - 1) % colors.length]
}

function getFrameCount(objId: number): number {
  return annotationsStore.getFramesForObject(objId).length
}
</script>
