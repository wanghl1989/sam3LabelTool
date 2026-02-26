/**
 * Session store - manages active labeling session state
 */

import type {
  AnnotationMode,
  ExtractedFrames,
  FrameData,
  SessionInfo,
  VideoInfo,
} from "@/api/types";
import { defineStore } from "pinia";
import { computed, ref } from "vue";

export const useSessionStore = defineStore("session", () => {
  // State
  const sessionId = ref<string | null>(null);
  const mode = ref<AnnotationMode>("video");
  const videoInfo = ref<VideoInfo | null>(null);
  const currentFrame = ref(0);
  const isLoading = ref(false);
  const error = ref<string | null>(null);

  // Current frame data
  const frameData = ref<FrameData | null>(null);

  // Extracted frames data
  const extractedFrames = ref<ExtractedFrames | null>(null);
  const stride = ref(1);
  const startTime = ref(0); // Video start time in seconds for frame extraction

  // Video preview URL (local, before upload)
  const videoPreviewUrl = ref<string | null>(null);

  // Computed
  const hasSession = computed(() => sessionId.value !== null);
  const totalFrames = computed(() => videoInfo.value?.num_frames || 0);
  const extractedFramesCount = computed(
    () => extractedFrames.value?.total_frames || frames.value.length || 0,
  );
  const canGoBack = computed(() => currentFrame.value > 0);
  const canGoForward = computed(
    () => currentFrame.value < extractedFramesCount.value - 1,
  );
  const progress = computed(() => {
    const count = extractedFramesCount.value;
    if (count === 0) return 0;
    return ((currentFrame.value + 1) / count) * 100;
  });
  const frames = computed(() => extractedFrames.value?.frames || []);

  // Actions
  function setSession(info: SessionInfo) {
    sessionId.value = info.session_id;
    mode.value = info.mode;
    videoInfo.value = info.video_info;
    currentFrame.value = 0;
    error.value = null;
  }

  function setExtractedFrames(data: ExtractedFrames) {
    extractedFrames.value = data;
    stride.value = data.stride;
    // Update videoInfo if not set or if the new data has more info
    if (!videoInfo.value || data.video_info) {
      videoInfo.value = data.video_info;
    }
    // Reset to first frame
    currentFrame.value = 0;
  }

  function setVideoPreview(url: string) {
    videoPreviewUrl.value = url;
  }

  function clearVideoPreview() {
    if (videoPreviewUrl.value) {
      URL.revokeObjectURL(videoPreviewUrl.value);
    }
    videoPreviewUrl.value = null;
  }

  function clearSession() {
    sessionId.value = null;
    mode.value = "video";
    videoInfo.value = null;
    currentFrame.value = 0;
    frameData.value = null;
    extractedFrames.value = null;
    stride.value = 1;
    startTime.value = 0;
    if (videoPreviewUrl.value) {
      URL.revokeObjectURL(videoPreviewUrl.value);
    }
    videoPreviewUrl.value = null;
    error.value = null;
  }

  function setFrame(index: number) {
    const count = extractedFramesCount.value;
    if (index >= 0 && index < count) {
      currentFrame.value = index;
    }
  }

  function goForward() {
    if (canGoForward.value) {
      currentFrame.value++;
    }
  }

  function goBack() {
    if (canGoBack.value) {
      currentFrame.value--;
    }
  }

  function goToStart() {
    currentFrame.value = 0;
  }

  function goToEnd() {
    const count = extractedFramesCount.value;
    if (count > 0) {
      currentFrame.value = count - 1;
    }
  }

  function setFrameData(data: FrameData) {
    frameData.value = data;
  }

  function setLoading(loading: boolean) {
    isLoading.value = loading;
  }

  function setError(err: string | null) {
    error.value = err;
  }

  function setStartTime(time: number) {
    startTime.value = time;
  }

  return {
    // State
    sessionId,
    mode,
    videoInfo,
    currentFrame,
    isLoading,
    error,
    frameData,
    extractedFrames,
    stride,
    startTime,
    videoPreviewUrl,

    // Computed
    hasSession,
    totalFrames,
    canGoBack,
    canGoForward,
    progress,
    frames,

    // Actions
    setSession,
    setExtractedFrames,
    setVideoPreview,
    clearVideoPreview,
    clearSession,
    setFrame,
    goForward,
    goBack,
    goToStart,
    goToEnd,
    setFrameData,
    setLoading,
    setError,
    setStartTime,
  };
});
