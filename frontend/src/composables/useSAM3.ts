/**
 * SAM3 API composable - provides methods to interact with the backend
 */

import { useAnnotationsStore } from "@/stores/annotations";
import { useSAM3Store } from "@/stores/sam3";
import { useSessionStore } from "@/stores/session";
import {
  extractFramesSimple,
  extractSpecificFrames,
} from "@/utils/videoExtractor";
import { loadImagesAsFrames } from "@/utils/imageLoader";
import { storeToRefs } from "pinia";

export function useSAM3() {
  const sessionStore = useSessionStore();
  const annotationsStore = useAnnotationsStore();
  const sam3Store = useSAM3Store();

  // Return storeToRefs to unwrap state for template usage
  const {
    loading,
    error,
    propagating,
    propagationProgress,
    extractionProgress,
    extractionCurrent,
    extractionTotal,
  } = storeToRefs(sam3Store);

  /**
   * Load a video and extract frames locally (without backend)
   */
  async function loadVideoLocal(
    file: File,
    stride: number = 1,
    maxFrames: number = 100,
    startTime: number = 0,
    endTime?: number,
  ) {
    sam3Store.setLoading(true);
    sam3Store.setError(null);
    sam3Store.resetExtraction();

    try {
      // Extract frames locally using canvas
      const extractionResult = await extractFramesSimple(
        file,
        stride,
        maxFrames,
        (current, total) => {
          const progress = (current / total) * 100;
          sam3Store.setExtractionProgress(progress, current, total);
        },
        startTime,
        endTime,
      );

      // Store the extracted frames in session store
      sessionStore.setExtractedFrames({
        frames: extractionResult.frames,
        total_frames: extractionResult.totalFrames,
        stride: extractionResult.stride,
        video_info: {
          num_frames: extractionResult.totalFrames,
          width: extractionResult.videoInfo.width,
          height: extractionResult.videoInfo.height,
          fps: extractionResult.videoInfo.fps,
        },
      });

      // Store the start time for calculating original frame IDs
      sessionStore.setStartTime(startTime);

      // Create a minimal session info for the video
      sessionStore.setSession({
        session_id: "local-" + Date.now(),
        mode: "video",
        video_info: {
          num_frames: extractionResult.totalFrames,
          width: extractionResult.videoInfo.width,
          height: extractionResult.videoInfo.height,
          fps: extractionResult.videoInfo.fps,
        },
        created_at: new Date().toISOString(),
      });

      return extractionResult;
    } catch (e: any) {
      sam3Store.setError(e.message || "Failed to extract frames");
      throw e;
    } finally {
      sam3Store.setLoading(false);
    }
  }

  /**
   * Load images and create frames locally (without backend)
   */
  async function loadImagesLocal(
    files: File[],
    onProgress?: (current: number, total: number) => void,
  ) {
    sam3Store.setLoading(true);
    sam3Store.setError(null);
    sam3Store.resetExtraction();

    try {
      // Load images and convert to frame data
      const loadResult = await loadImagesAsFrames(files, (current, total) => {
        const progress = (current / total) * 100;
        sam3Store.setExtractionProgress(progress, current, total);
        if (onProgress) {
          onProgress(current, total);
        }
      });

      // Convert LoadedFrame[] to FrameData[] format
      const frames = loadResult.frames.map((frame) => ({
        index: frame.index,
        image: frame.image,
        width: frame.width,
        height: frame.height,
        name: frame.name,
      }));

      // Store the extracted frames in session store
      sessionStore.setExtractedFrames({
        frames: frames,
        total_frames: loadResult.totalFrames,
        stride: 1, // Images don't use stride concept
        video_info: {
          num_frames: loadResult.totalFrames,
          width: loadResult.videoInfo.width,
          height: loadResult.videoInfo.height,
          fps: undefined,
        },
      });

      // Create a minimal session info for the images
      sessionStore.setSession({
        session_id: "local-images-" + Date.now(),
        mode: "video",
        video_info: {
          num_frames: loadResult.totalFrames,
          width: loadResult.videoInfo.width,
          height: loadResult.videoInfo.height,
        },
        created_at: new Date().toISOString(),
      });

      return loadResult;
    } catch (e: any) {
      sam3Store.setError(e.message || "Failed to load images");
      throw e;
    } finally {
      sam3Store.setLoading(false);
    }
  }

  /**
   * Load specific frames from a video by frame IDs
   */
  async function loadSpecificVideoFrames(
    file: File,
    frameIds: number[],
    fps: number = 30,
  ) {
    sam3Store.setLoading(true);
    sam3Store.setError(null);
    sam3Store.resetExtraction();

    try {
      // Extract specific frames by ID
      const extractionResult = await extractSpecificFrames(
        file,
        frameIds,
        fps,
        (current, total) => {
          const progress = (current / total) * 100;
          sam3Store.setExtractionProgress(progress, current, total);
        },
      );

      // Store the extracted frames in session store
      sessionStore.setExtractedFrames({
        frames: extractionResult.frames,
        total_frames: extractionResult.totalFrames,
        stride: extractionResult.stride,
        video_info: {
          num_frames: extractionResult.totalFrames,
          width: extractionResult.videoInfo.width,
          height: extractionResult.videoInfo.height,
          fps: extractionResult.videoInfo.fps,
        },
      });

      // Store the start time (0 for specific frames)
      sessionStore.setStartTime(0);

      // Create a minimal session info for the video
      sessionStore.setSession({
        session_id: "local-" + Date.now(),
        mode: "video",
        video_info: {
          num_frames: extractionResult.totalFrames,
          width: extractionResult.videoInfo.width,
          height: extractionResult.videoInfo.height,
          fps: extractionResult.videoInfo.fps,
        },
        created_at: new Date().toISOString(),
      });

      return extractionResult;
    } catch (e: any) {
      sam3Store.setError(e.message || "Failed to extract frames");
      throw e;
    } finally {
      sam3Store.setLoading(false);
    }
  }

  return {
    // State
    loading,
    error,
    propagating,
    propagationProgress,
    extractionProgress,
    extractionCurrent,
    extractionTotal,

    // Methods
    loadVideoLocal,
    loadImagesLocal,
    loadSpecificVideoFrames,
  };
}
