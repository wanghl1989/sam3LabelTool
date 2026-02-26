<template>
  <div class="overflow-hidden rounded-lg bg-black">
    <!-- Canvas for video frame display and annotation overlay -->
    <div
      ref="containerRef"
      class="relative aspect-video w-full"
      @mousedown="handleMouseDown"
      @mousemove="handleMouseMove"
      @mouseup="handleMouseUp"
      @mouseleave="handleMouseUp"
    >
      <!-- Video Frame Image -->
      <img
        v-if="frameImage"
        :src="frameImage"
        alt="Video frame"
        class="h-full w-full object-contain"
      />

      <!-- Annotation Overlay Canvas -->
      <canvas
        ref="overlayRef"
        :width="canvasWidth"
        :height="canvasHeight"
        class="absolute inset-0 cursor-crosshair"
        @click="handleCanvasClick"
      />

      <!-- Loading Indicator -->
      <div
        v-if="sam3.loading"
        class="absolute inset-0 flex items-center justify-center bg-black/50"
      >
        <div class="text-center">
          <div class="mb-2 h-8 w-8 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
          <p class="text-sm text-white">{{ loadingMessage }}</p>
        </div>
      </div>

      <!-- Error Display -->
      <div
        v-if="sam3.error && !sam3.loading"
        class="absolute bottom-4 left-4 right-4 rounded-md bg-red-500/90 px-4 py-2 text-sm text-white"
      >
        {{ sam3.error }}
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useSessionStore } from '@/stores/session'
import { useAnnotationsStore } from '@/stores/annotations'
import { useSAM3 } from '@/composables/useSAM3'

const sessionStore = useSessionStore()
const annotationsStore = useAnnotationsStore()
const sam3 = useSAM3()

const containerRef = ref<HTMLDivElement | null>(null)
const overlayRef = ref<HTMLCanvasElement | null>(null)

const loadingMessage = ref('')
const isDragging = ref(false)
const dragStart = ref<{ x: number; y: number } | null>(null)

// Canvas dimensions
const canvasWidth = ref(1920)
const canvasHeight = ref(1080)

// Frame image data URL
const frameImage = computed(() => {
  return sessionStore.frameData?.image
    ? `data:image/jpeg;base64,${sessionStore.frameData.image}`
    : null
})

// Get canvas context
const ctx = computed(() => {
  if (!overlayRef.value) return null
  return overlayRef.value.getContext('2d')
})

// Draw annotations on canvas
function drawAnnotations() {
  const context = ctx.value
  if (!context) return

  // Clear canvas
  context.clearRect(0, 0, canvasWidth.value, canvasHeight.value)

  // Get annotations for current frame
  const annotations = annotationsStore.getFrameAnnotations(sessionStore.currentFrame)

  // Set scale based on container size
  if (containerRef.value) {
    const rect = containerRef.value.getBoundingClientRect()
    canvasWidth.value = rect.width
    canvasHeight.value = rect.height
  }

  // Draw each annotation
  const colors = [
    'rgba(59, 130, 246, 0.5)',  // Blue
    'rgba(239, 68, 68, 0.5)',   // Red
    'rgba(34, 197, 94, 0.5)',   // Green
    'rgba(234, 179, 8, 0.5)',   // Yellow
    'rgba(168, 85, 247, 0.5)',  // Purple
  ]

  for (let i = 0; i < annotations.length; i++) {
    const ann = annotations[i]
    const color = colors[i % colors.length]

    // Draw bounding box
    const [x, y, w, h] = ann.bbox
    context.strokeStyle = color.replace('0.5', '1')
    context.lineWidth = 2
    context.strokeRect(x, y, w, h)

    // Draw label
    context.fillStyle = color.replace('0.5', '1')
    context.font = '14px sans-serif'
    context.fillText(`Object ${ann.obj_id}`, x, y - 5)

    // TODO: Draw mask if available (need to decode RLE)
  }

  // Draw prompts (if any)
  // TODO: Draw point prompts and box prompts
}

// Handle canvas click (for adding point/box prompts)
function handleCanvasClick(event: MouseEvent) {
  if (!overlayRef.value) return

  const rect = overlayRef.value.getBoundingClientRect()
  const x = (event.clientX - rect.left) / rect.width
  const y = (event.clientY - rect.top) / rect.height

  // Emit event for parent component to handle
  // This will be handled by PromptPanel
  emit('canvasClick', { x, y })
}

const emit = defineEmits<{
  canvasClick: [{ x: number; y: number }]
}>()

// Mouse handlers for drag interactions
function handleMouseDown(event: MouseEvent) {
  isDragging.value = true
  const rect = overlayRef.value?.getBoundingClientRect()
  if (rect) {
    dragStart.value = {
      x: event.clientX - rect.left,
      y: event.clientY - rect.top,
    }
  }
}

function handleMouseMove(event: MouseEvent) {
  if (!isDragging.value || !dragStart.value || !overlayRef.value) return

  const rect = overlayRef.value.getBoundingClientRect()
  const currentX = event.clientX - rect.left
  const currentY = event.clientY - rect.top

  // Draw preview box
  const context = ctx.value
  if (context) {
    drawAnnotations() // Clear and redraw existing
    context.strokeStyle = 'rgba(255, 255, 255, 0.8)'
    context.setLineDash([5, 5])
    context.lineWidth = 2
    context.strokeRect(
      dragStart.value.x,
      dragStart.value.y,
      currentX - dragStart.value.x,
      currentY - dragStart.value.y
    )
    context.setLineDash([])
  }
}

function handleMouseUp(event: MouseEvent) {
  if (!isDragging.value || !dragStart.value || !overlayRef.value) {
    isDragging.value = false
    dragStart.value = null
    return
  }

  const rect = overlayRef.value.getBoundingClientRect()
  const endX = event.clientX - rect.left
  const endY = event.clientY - rect.top

  // Calculate box in relative coordinates
  const x = Math.min(dragStart.value.x, endX) / rect.width
  const y = Math.min(dragStart.value.y, endY) / rect.height
  const width = Math.abs(endX - dragStart.value.x) / rect.width
  const height = Math.abs(endY - dragStart.value.y) / rect.height

  // Emit box selection event
  if (width > 0.01 && height > 0.01) {
    emit('boxSelect', { x, y, width, height })
  }

  isDragging.value = false
  dragStart.value = null
  drawAnnotations()
}

// Watch for changes to redraw
watch(
  () => [sessionStore.currentFrame, annotationsStore.annotations],
  () => {
    requestAnimationFrame(drawAnnotations)
  },
  { deep: true }
)

onMounted(() => {
  drawAnnotations()
  window.addEventListener('resize', drawAnnotations)
})

onUnmounted(() => {
  window.removeEventListener('resize', drawAnnotations)
})

defineExpose({
  drawAnnotations,
})
</script>
