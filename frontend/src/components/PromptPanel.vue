<template>
  <div class="rounded-lg bg-gray-800 p-4">
    <h3 class="mb-4 text-sm font-medium text-gray-300">Add Prompts</h3>

    <!-- Video Annotation Mode (Text Prompts) -->
    <div v-if="sessionStore.mode === 'video'" class="space-y-3">
      <div>
        <label class="mb-1 block text-xs text-gray-400">Text Prompt</label>
        <input
          v-model="textPrompt"
          type="text"
          placeholder="e.g., 'person walking', 'red car'"
          class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-primary-500 focus:outline-none"
          @keyup.enter="handleAddTextPrompt"
        />
      </div>
      <button
        :disabled="!!sam3.loading || !textPrompt.trim()"
        class="w-full rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:bg-gray-600 disabled:text-gray-400"
        @click="handleAddTextPrompt"
      >
        Add Text Prompt
      </button>
    </div>

    <!-- Tracking Annotation Mode (Point/Box Prompts) -->
    <div v-else class="space-y-3">
      <!-- Prompt Type Toggle -->
      <div class="flex rounded-md border border-gray-600 p-1">
        <button
          :class="[
            'flex-1 rounded px-3 py-1 text-xs font-medium transition-colors',
            promptType === 'point'
              ? 'bg-primary-600 text-white'
              : 'text-gray-400 hover:text-white',
          ]"
          @click="promptType = 'point'"
        >
          Points
        </button>
        <button
          :class="[
            'flex-1 rounded px-3 py-1 text-xs font-medium transition-colors',
            promptType === 'box'
              ? 'bg-primary-600 text-white'
              : 'text-gray-400 hover:text-white',
          ]"
          @click="promptType = 'box'"
        >
          Box
        </button>
      </div>

      <!-- Point Prompts -->
      <div v-if="promptType === 'point'" class="space-y-2">
        <p class="text-xs text-gray-400">
          Click on the video to add points. Green = foreground, Red = background.
        </p>
        <div class="flex gap-2">
          <button
            :class="[
              'flex-1 rounded px-3 py-2 text-xs font-medium transition-colors',
              pointLabel === 1
                ? 'bg-green-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
            ]"
            @click="pointLabel = 1"
          >
            Foreground
          </button>
          <button
            :class="[
              'flex-1 rounded px-3 py-2 text-xs font-medium transition-colors',
              pointLabel === 0
                ? 'bg-red-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
            ]"
            @click="pointLabel = 0"
          >
            Background
          </button>
        </div>
        <div class="flex items-center justify-between text-xs text-gray-400">
          <span>{{ points.length }} points added</span>
          <button
            v-if="points.length > 0"
            class="text-red-400 hover:text-red-300"
            @click="points = []"
          >
            Clear
          </button>
        </div>
      </div>

      <!-- Box Prompts -->
      <div v-if="promptType === 'box'" class="space-y-2">
        <p class="text-xs text-gray-400">Drag on the video to draw a bounding box.</p>
        <div v-if="boxes.length > 0" class="flex items-center justify-between text-xs text-gray-400">
          <span>{{ boxes.length }} boxes added</span>
          <button class="text-red-400 hover:text-red-300" @click="boxes = []">
            Clear
          </button>
        </div>
      </div>

      <!-- Object ID Selection -->
      <div>
        <label class="mb-1 block text-xs text-gray-400">Object ID</label>
        <select
          v-model="selectedObjId"
          class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white focus:border-primary-500 focus:outline-none"
        >
          <option :value="null">Select or create new...</option>
          <option v-for="id in existingObjectIds" :key="id" :value="id">
            Object {{ id }}
          </option>
          <option :value="newObjectId">+ Create new ({{ newObjectId }})</option>
        </select>
      </div>

      <!-- Add Prompt Button -->
      <button
        :disabled="sam3.loading || (promptType === 'point' && points.length === 0)"
        class="w-full rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:bg-gray-600 disabled:text-gray-400"
        @click="handleAddTrackingPrompt"
      >
        Add {{ promptType === 'point' ? 'Point' : 'Box' }} Prompt
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useSAM3 } from '@/composables/useSAM3'
import { useAnnotationsStore } from '@/stores/annotations'
import { useSessionStore } from '@/stores/session'
import { computed, ref } from 'vue'
import { toast } from 'vue-sonner'

const sessionStore = useSessionStore()
const annotationsStore = useAnnotationsStore()
const sam3 = useSAM3()

// Text prompt state
const textPrompt = ref('')

// Tracking prompt state
const promptType = ref<'point' | 'box'>('point')
const pointLabel = ref<number>(1) // 1 = positive (foreground), 0 = negative (background)
const points = ref<{ x: number; y: number }[]>([])
const pointLabels = ref<number[]>([])
const boxes = ref<{ x: number; y: number; width: number; height: number }[]>([])
const selectedObjId = ref<number | null>(null)

const existingObjectIds = computed(() => annotationsStore.getAllObjectIds())
const newObjectId = computed(() => annotationsStore.getNextObjectId())

async function handleAddTextPrompt() {
  if (!textPrompt.value.trim()) return

  try {
    await sam3.addTextPrompt(textPrompt.value, sessionStore.currentFrame)
    textPrompt.value = ''
    toast.success('Text prompt added')
  } catch (e: unknown) {
    const errorMsg = e instanceof Error ? e.message : 'Failed to add text prompt'
    toast.error(errorMsg)
  }
}

async function handleAddTrackingPrompt() {
  const objId = selectedObjId.value ?? newObjectId.value

  try {
    if (promptType.value === 'point' && points.value.length > 0) {
      await sam3.addPointPrompt(
        points.value,
        pointLabels.value,
        sessionStore.currentFrame,
        objId
      )
      points.value = []
      pointLabels.value = []
      toast.success('Point prompt added')
    } else if (promptType.value === 'box' && boxes.value.length > 0) {
      await sam3.addBoxPrompt(
        boxes.value,
        sessionStore.currentFrame,
        objId
      )
      boxes.value = []
      toast.success('Box prompt added')
    }
  } catch (e: unknown) {
    const errorMsg = e instanceof Error ? e.message : 'Failed to add tracking prompt'
    toast.error(errorMsg)
  }
}

// Expose methods for VideoPlayer to call
defineExpose({
  addPoint: (x: number, y: number) => {
    points.value.push({ x, y })
    pointLabels.value.push(pointLabel.value)
  },
  addBox: (x: number, y: number, width: number, height: number) => {
    boxes.value.push({ x, y, width, height })
  },
})
</script>
