<template>
  <Dialog :open="open">
    <DialogContent class="sm:max-w-md">
      <div class="flex flex-col items-center gap-4 py-4">
        <!-- Spinner -->
        <div class="h-16 w-16 animate-spin rounded-full border-4 border-gray-700 border-t-green-500"></div>

        <!-- Title -->
        <h2 class="text-xl font-bold text-white">Propagating Annotations</h2>

        <!-- Progress Bar -->
        <div class="w-full px-4">
          <div class="mb-2 flex items-center justify-between">
            <span class="text-sm text-gray-300">Progress</span>
            <span class="text-sm font-bold text-white">{{ progress }}%</span>
          </div>
          <Progress :model-value="progress" class="h-3" />
        </div>

        <!-- Frame Counter -->
        <div class="flex items-center gap-2 text-sm text-gray-300">
          <span>Frame {{ currentFrame }} / {{ totalFrames }}</span>
        </div>
      </div>
    </DialogContent>
  </Dialog>
</template>

<script setup lang="ts">
import { Dialog, DialogContent } from '@/components/ui/dialog'
import { Progress } from '@/components/ui/progress'

interface Props {
  open: boolean
  progress: number
  currentFrame: number
  totalFrames: number
}

defineProps<Props>()
</script>
