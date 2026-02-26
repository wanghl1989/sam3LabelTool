<template>
  <div class="space-y-2 rounded-lg bg-gray-800 p-4">
    <h3 class="mb-4 text-sm font-medium text-gray-300">Actions</h3>

    <!-- Export Button -->
    <div class="space-y-2">
      <select
        v-model="exportFormat"
        class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white focus:border-primary-500 focus:outline-none"
      >
        <option value="json">JSON</option>
        <option value="coco">COCO</option>
        <option value="youtube_vis">YouTube-VIS</option>
      </select>
      <button
        :disabled="sam3.loading"
        class="w-full rounded-md border border-primary-500 px-4 py-2 text-sm font-medium text-primary-400 hover:bg-primary-500/10 disabled:cursor-not-allowed disabled:opacity-50"
        @click="handleExport"
      >
        Export Annotations
      </button>
    </div>

    <!-- Close Session Button -->
    <button
      :disabled="sam3.loading"
      class="w-full rounded-md border border-red-500 px-4 py-2 text-sm font-medium text-red-400 hover:bg-red-500/10 disabled:cursor-not-allowed disabled:opacity-50"
      @click="handleCloseSession"
    >
      Close Session
    </button>

    <!-- Session Info -->
    <div class="mt-4 rounded-md bg-gray-900 p-3 text-xs text-gray-400">
      <div class="flex justify-between">
        <span>Session ID:</span>
        <span class="font-mono">{{ sessionStore.sessionId?.slice(0, 8) }}...</span>
      </div>
      <div class="mt-1 flex justify-between">
        <span>Mode:</span>
        <span>{{ sessionStore.mode }}</span>
      </div>
      <div class="mt-1 flex justify-between">
        <span>Video:</span>
        <span>{{ sessionStore.videoInfo?.width }}x{{ sessionStore.videoInfo?.height }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useSessionStore } from '@/stores/session'
import { useSAM3 } from '@/composables/useSAM3'
import { toast } from 'vue-sonner'

const sessionStore = useSessionStore()
const sam3 = useSAM3()

const exportFormat = ref<'json' | 'coco' | 'youtube_vis'>('json')

async function handleExport() {
  try {
    const result = await sam3.exportAnnotations(exportFormat.value)

    // Create download link
    const blob = new Blob([result.data], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `annotations_${sessionStore.sessionId?.slice(0, 8)}.${exportFormat.value}`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    toast.success('Export completed successfully')
  } catch (e: unknown) {
    const errorMsg = e instanceof Error ? e.message : 'Export failed'
    toast.error(errorMsg)
  }
}

async function handleCloseSession() {
  const confirmed = await new Promise<boolean>((resolve) => {
    toast.warning('Are you sure you want to close this session? All unsaved annotations will be lost.', {
      action: {
        label: 'Close Session',
        onClick: () => resolve(true)
      },
      cancel: {
        label: 'Cancel',
        onClick: () => resolve(false)
      }
    })
  })

  if (confirmed) {
    try {
      await sam3.closeSession()
      toast.success('Session closed')
    } catch (e: unknown) {
      const errorMsg = e instanceof Error ? e.message : 'Failed to close session'
      toast.error(errorMsg)
    }
  }
}
</script>
