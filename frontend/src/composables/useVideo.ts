/**
 * Video composable - handles video loading and frame management
 */

import { ref, computed } from 'vue'
import { useSessionStore } from '@/stores/session'
import { useSAM3 } from './useSAM3'

export function useVideo() {
  const sessionStore = useSessionStore()
  const sam3 = useSAM3()

  const videoFile = ref<File | null>(null)
  const videoUrl = ref<string | null>(null)
  const videoElement = ref<HTMLVideoElement | null>(null)

  // Computed
  const hasVideo = computed(() => videoFile.value !== null)
  const videoDuration = computed(() => {
    if (!videoElement.value) return 0
    return videoElement.value.duration
  })

  // Load video file from input
  async function selectVideo(file: File) {
    videoFile.value = file

    // Create object URL for preview
    if (videoUrl.value) {
      URL.revokeObjectURL(videoUrl.value)
    }
    videoUrl.value = URL.createObjectURL(file)
  }

  // Clear selected video
  function clearVideo() {
    videoFile.value = null
    if (videoUrl.value) {
      URL.revokeObjectURL(videoUrl.value)
      videoUrl.value = null
    }
  }

  // Load video into SAM3 session
  async function loadVideoForSession(mode: 'video' | 'tracking' = 'video') {
    if (!videoFile.value) {
      throw new Error('No video selected')
    }

    return await sam3.loadVideo(videoFile.value, mode)
  }

  // Seek to specific frame in video element
  function seekToFrame(frameIndex: number) {
    if (!videoElement.value || !sessionStore.videoInfo) return

    const fps = sessionStore.videoInfo.fps || 30
    const time = frameIndex / fps
    videoElement.value.currentTime = time
  }

  // Get current frame from video element
  function getCurrentFrame(): number {
    if (!videoElement.value || !sessionStore.videoInfo) return 0

    const fps = sessionStore.videoInfo.fps || 30
    return Math.floor(videoElement.value.currentTime * fps)
  }

  // Capture current frame as image
  function captureFrame(): string {
    if (!videoElement.value) return ''

    const canvas = document.createElement('canvas')
    const video = videoElement.value

    canvas.width = video.videoWidth
    canvas.height = video.videoHeight

    const ctx = canvas.getContext('2d')
    if (!ctx) return ''

    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    return canvas.toDataURL('image/jpeg')
  }

  return {
    // State
    videoFile,
    videoUrl,
    videoElement,

    // Computed
    hasVideo,
    videoDuration,

    // Methods
    selectVideo,
    clearVideo,
    loadVideoForSession,
    seekToFrame,
    getCurrentFrame,
    captureFrame,
  }
}
