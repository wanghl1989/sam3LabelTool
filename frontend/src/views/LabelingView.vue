<template>
  <div class="w-full h-full">
    <!-- Global Extraction Progress Overlay -->
    <ExtractionProgress
      :show="isExtracting"
      :progress="extractionProgress"
      :current="extractionCurrent"
      :total="extractionTotal"
    />

    <!-- Inference Loading Overlay -->
    <div
      v-if="isInferencing"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm"
    >
      <div
        class="flex flex-col items-center gap-4 rounded-lg bg-gray-800 p-8 shadow-xl"
      >
        <div
          class="h-12 w-12 animate-spin rounded-full border-4 border-primary-500 border-t-transparent"
        ></div>
        <p class="text-lg font-medium text-white">Running inference...</p>
        <p class="text-sm text-gray-400">
          Please wait while SAM3 processes the frame
        </p>
      </div>
    </div>

    <!-- Propagation Progress Dialog -->
    <PropagationProgress
      :open="isPropagating"
      :progress="propagateProgressPercent"
      :current-frame="propagateFrameCount"
      :total-frames="propagateTotalFrames"
    />

    <div
      class="flex w-full h-full min-h-0"
      :class="{
        'pointer-events-none opacity-50': isInferencing || isPropagating,
      }"
    >
      <!-- Left Sidebar -->
      <div class="flex-1 shrink-0">
        <LeftSidebar
          ref="leftSidebarRef"
          @file-selected="handleFileSelected"
          @extract-frames="handleExtractFrames"
          @images-selected="handleImagesSelected"
          @import-annotation="handleImportAnnotation"
        />
      </div>

      <!-- Center Preview -->
      <div class="flex-4 min-w-0 overflow-hidden">
        <CenterPreview
          ref="centerPreviewRef"
          :annotation-edit-mode="rightSidebarRef?.annotationEditMode"
          @frame-change="handleFrameChange"
          @image-click.prevent="handleImageClick"
          @mouse-move.prevent="handleMouseMove"
          @finish-drawing-annotation="handleFinishDrawingAnnotationFromCenter"
        />
      </div>

      <!-- Right Sidebar -->
      <div class="flex-1 shrink-0">
        <RightSidebar
          ref="rightSidebarRef"
          :is-inferencing="isInferencing"
          :is-propagating="isPropagating"
          :can-propagate="canPropagate"
          :can-change-mode="canChangeMode"
          @set-tool="handleSetTool"
          @start-annotation="handleStartAnnotation"
          @clear-prompts="handleClearPrompts"
          @text-change="handleTextPrompt"
          @start-drawing-annotation="handleStartDrawingAnnotation"
          @finish-drawing-annotation="handleFinishDrawingAnnotation"
          @cancel-drawing-annotation="handleCancelDrawingAnnotation"
          @inference="handleInference"
          @propagate="handlePropagate"
          @remove-object="handleRemoveObject"
          @clear-backend-prompts="handleClearBackend"
          @reset-session="handleResetBackend"
          @export="handleExport"
        />
      </div>
    </div>

    <!-- Export Dialog -->
    <Dialog v-model:open="showExportDialog">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Export Annotations</DialogTitle>
          <DialogDescription>
            Choose export options for your annotations.
          </DialogDescription>
        </DialogHeader>

        <div class="flex items-center space-x-2 py-4">
          <input
            id="include-images"
            v-model="includeImages"
            type="checkbox"
            class="h-4 w-4 rounded border-gray-600 bg-gray-700 text-primary-500 focus:ring-2 focus:ring-primary-500 focus:ring-offset-gray-900"
          />
          <label
            for="include-images"
            class="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 text-gray-200"
          >
            Include frame images in export
          </label>
        </div>

        <DialogFooter>
          <DialogClose as-child>
            <button
              type="button"
              class="inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-400 focus-visible:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none ring-offset-gray-900 bg-gray-700 hover:bg-gray-600 h-10 py-2 px-4 text-gray-100"
            >
              Cancel
            </button>
          </DialogClose>
          <button
            type="button"
            @click="doExport"
            class="inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-400 focus-visible:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none ring-offset-gray-900 bg-primary-600 hover:bg-primary-700 h-10 py-2 px-4 text-white"
          >
            Export
          </button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { apiClient } from "@/api/client";
import type { TrackVideoAnnotationObject } from "@/api/types";
import CenterPreview from "@/components/CenterPreview.vue";
import ExtractionProgress from "@/components/ExtractionProgress.vue";
import LeftSidebar from "@/components/LeftSidebar.vue";
import PropagationProgress from "@/components/PropagationProgress.vue";
import RightSidebar from "@/components/RightSidebar.vue";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useSAM3 } from "@/composables/useSAM3";
import { useAnnotationsStore } from "@/stores/annotations";
import { useSessionStore } from "@/stores/session";
import { computed, ref } from "vue";
import { toast } from "vue-sonner";

const sessionStore = useSessionStore();
const annotationsStore = useAnnotationsStore();
const sam3 = useSAM3();

const selectedFile = ref<File | null>(null);
const videoDuration = ref<number>(0); // Store video duration
const trackSessionId = ref<string | null>(null); // Store track session ID
const videoSessionId = ref<string | null>(null); // Store video session ID
const leftSidebarRef = ref<InstanceType<typeof LeftSidebar> | null>(null);
const centerPreviewRef = ref<InstanceType<typeof CenterPreview> | null>(null);
const rightSidebarRef = ref<InstanceType<typeof RightSidebar> | null>(null);

// Loading states
const isInferencing = ref(false);
const isPropagating = ref(false);
const propagateFrameCount = ref(0);
const propagateTotalFrames = ref(0);

// Computed properties for progress
const isExtracting = computed(() => sam3.loading.value);
const extractionProgress = computed(() => sam3.extractionProgress.value);
const extractionCurrent = computed(() => sam3.extractionCurrent.value);
const extractionTotal = computed(() => sam3.extractionTotal.value);
const canChangeMode = computed(
  () => !(trackSessionId.value || videoSessionId.value),
);

const canPropagate = computed(() => {
  return !!trackSessionId.value || !!videoSessionId.value;
});

// Propagation progress percentage
const propagateProgressPercent = computed(() => {
  if (propagateTotalFrames.value === 0) return 0;
  return Math.round(
    (propagateFrameCount.value / propagateTotalFrames.value) * 100,
  );
});

function handleFileSelected(file: File, duration: number) {
  selectedFile.value = file;
  videoDuration.value = duration; // Store video duration
  // Create local preview URL without uploading
  const url = URL.createObjectURL(file);
  // Store for later use
  sessionStore.setVideoPreview(url);
  toast.success(`File selected: ${file.name}`);
}

async function handleExtractFrames(
  file: File,
  stride: number,
  startTime: number,
  endTime: number,
) {
  if (!file) {
    toast.error("No file provided");
    return;
  }

  if (!stride || stride < 1) {
    toast.error("Invalid stride value");
    return;
  }

  try {
    toast.info("Starting frame extraction...");
    // Extract frames locally in the browser with progress callback
    // No maxFrames limit - frames determined by startTime, endTime, and stride
    await sam3.loadVideoLocal(
      file,
      stride,
      Number.MAX_SAFE_INTEGER, // No frame limit
      startTime,
      endTime,
    );

    // Clear the video preview after extraction
    sessionStore.clearVideoPreview();
    annotationsStore.clearAll();

    // Reset extracting state
    if (leftSidebarRef.value) {
      leftSidebarRef.value.setExtracting(false);
    }
    toast.success("Frames extracted successfully");
  } catch (e: unknown) {
    const errorMsg =
      e instanceof Error ? e.message : "Failed to extract frames";
    toast.error(`Extraction failed: ${errorMsg}`);

    // Reset extracting state
    if (leftSidebarRef.value) {
      leftSidebarRef.value.setExtracting(false);
    }
  }
}

async function handleImagesSelected(files: File[]) {
  if (!files || files.length === 0) {
    toast.error("No files provided");
    return;
  }

  try {
    toast.info(`Loading ${files.length} image(s)...`);
    // Load images locally
    await sam3.loadImagesLocal(files);

    // Reset extracting state
    if (leftSidebarRef.value) {
      leftSidebarRef.value.setExtracting(false);
    }
    toast.success("Images loaded successfully");
  } catch (e: unknown) {
    const errorMsg = e instanceof Error ? e.message : "Failed to load images";
    toast.error(`Loading failed: ${errorMsg}`);

    // Reset extracting state
    if (leftSidebarRef.value) {
      leftSidebarRef.value.setExtracting(false);
    }
  }
}

function handleImageClick(_event: MouseEvent, _x: number, _y: number) {
  // Handled by CenterPreview
}

function handleMouseMove(_e: MouseEvent, _x: number, _y: number) {
  // Mouse move handling
}

const parseVideoAnnotation = async (data: ExportData) => {
  // Collect all unique frame_ids from annotations
  const frameIds = new Set<number>();
  for (const ann of data.annotations) {
    if (ann.frame_id !== undefined) {
      frameIds.add(ann.frame_id);
    }
  }
  if (frameIds.size === 0) {
    toast.error("Annotations have no frame id to extract video frames.");
    return;
  }
  const sortedFrameIds = Array.from(frameIds).sort((a, b) => a - b);

  // For video mode with matching name: auto-extract frames based on annotation frame_ids
  // Need to extract frames first

  toast.info(`Extracting ${sortedFrameIds.length} frame(s) from video...`);

  // Use fps from annotation file
  const fps = data.video_info?.fps || 30;

  // Extract specific frames by ID
  await sam3.loadSpecificVideoFrames(selectedFile.value!, sortedFrameIds, fps);

  // Clear of video preview after extraction
  sessionStore.clearVideoPreview();

  // Reset extracting state
  if (leftSidebarRef.value) {
    leftSidebarRef.value.setExtracting(false);
  }
  setTimeout(() => {
    let count = 0;
    for (const ann of data.annotations) {
      const frameId = ann.frame_id;
      if (frameId === undefined) {
        continue;
      }

      // Check if this frame exists in our frames
      const i = sessionStore.frames.findIndex((f) => f.index === ann.frame_id);
      if (i < 0) {
        console.warn(
          `Frame index ${frameId} (frame_id ${frameId}) not found in loaded frames, skipping`,
        );
        continue;
      }
      parseAnnotation(i, ann.annotation);
      count++;
    }

    toast.info(
      `Successfully import annotations ${count}/${sessionStore.frames.length} for video`,
    );
  }, 10);
};

const parseImagesAnnotation = (data: ExportData) => {
  if (data.annotations.length === 0) {
    toast.warning("No annotations in this json file.");
    return;
  }
  let count = 0;
  for (const ann of data.annotations) {
    if (!ann.image_name) continue;
    const i = sessionStore.frames.findIndex((f) => f.name === ann.image_name);
    if (i < 0) continue;
    const frameId = sessionStore.frames[i]!.index;
    parseAnnotation(i, ann.annotation);
    count++;
  }
  toast.info(
    `Successfully import annotations ${count}/${sessionStore.frames.length} for images`,
  );
};

const parseAnnotation = (frameId: number, ann: ExportAnnotation[]) => {
  for (const obj of ann) {
    // Convert segment array to AnnotationObject format
    const annotationObject = {
      obj_id: obj.object_id,
      score: 1.0, // Default score
      bbox: [0, 0, 0, 0] as [number, number, number, number], // Placeholder
      segment: obj.segment,
    };

    // Calculate bbox from segment if available
    if (obj.segment && obj.segment.length >= 4) {
      const xs = obj.segment.filter((_, i) => i % 2 === 0);
      const ys = obj.segment.filter((_, i) => i % 2 === 1);
      const minX = Math.min(...xs);
      const maxX = Math.max(...xs);
      const minY = Math.min(...ys);
      const maxY = Math.max(...ys);
      annotationObject.bbox = [minX, minY, maxX - minX, maxY - minY];
    }

    annotationsStore.addAnnotation(frameId, annotationObject);
  }
};

async function handleImportAnnotation(
  file: File,
  videoName: string | null,
  imageNames: string[],
) {
  try {
    const text = await file.text();
    const data = JSON.parse(text) as ExportData;

    // Validate annotation file structure
    if (!data.annotations || !Array.isArray(data.annotations)) {
      toast.error(
        "Invalid annotation file: missing or invalid 'annotations' field",
      );
      return;
    }

    // For video mode: validate video name
    if (videoName !== null) {
      const annotationVideoName = data.video_info?.video_name;
      if (annotationVideoName !== videoName) {
        toast.error(
          `Annotation file name mismatch.\nExpected: ${videoName}\nFound: ${annotationVideoName}`,
        );
        return;
      }
      parseVideoAnnotation(data);
    } else if (imageNames.length > 0) {
      parseImagesAnnotation(data);
    } else toast.error("No video or images to import annotations");
  } catch (e: unknown) {
    const errorMsg =
      e instanceof Error ? e.message : "Failed to import annotations";
    toast.error(`Import failed: ${errorMsg}`);
  }
}

function handleSetTool(
  tool: "none" | "text" | "point_pos" | "point_neg" | "box",
) {
  if (centerPreviewRef.value) {
    centerPreviewRef.value.setTool(tool);
  }
}

function handleTextPrompt(s: string) {
  centerPreviewRef.value!.setCurrentTextPrompt(s);
}
function handleFrameChange() {
  const prompts = centerPreviewRef.value!.getFramePrompts(
    sessionStore.currentFrame,
  );

  const textPrompt = prompts.text || "";
  rightSidebarRef.value!.setPromptText(textPrompt);
}

function handleClearPrompts() {
  if (centerPreviewRef.value) {
    centerPreviewRef.value.clearPrompts();
  }
}

function handleStartDrawingAnnotation(objId: number) {
  if (centerPreviewRef.value) {
    centerPreviewRef.value.startDrawingAnnotation(objId);
  }
}

function handleFinishDrawingAnnotation(objId: number, segment: number[]) {
  // The annotation is already created in RightSidebar
  // Just need to exit drawing mode in CenterPreview
  if (centerPreviewRef.value) {
    centerPreviewRef.value.cancelDrawingAnnotation();
  }
}

function handleCancelDrawingAnnotation() {
  if (centerPreviewRef.value) {
    centerPreviewRef.value.cancelDrawingAnnotation();
  }
}

// Handle drawing completion from CenterPreview
function handleFinishDrawingAnnotationFromCenter(
  points: { x: number; y: number }[],
) {
  // Convert points to segment array
  const segment: number[] = [];
  for (const point of points) {
    segment.push(point.x, point.y);
  }

  // Calculate bbox from segment
  const xs = segment.filter((_, i) => i % 2 === 0);
  const ys = segment.filter((_, i) => i % 2 === 1);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);

  const bbox: [number, number, number, number] = [
    minX,
    minY,
    maxX - minX,
    maxY - minY,
  ];

  // Get the next object ID
  const newObjId = annotationsStore.getNextObjectId();

  // Create the new annotation
  const newAnnotation = {
    obj_id: newObjId,
    score: 1.0,
    bbox,
    segment,
  };

  // Add to store
  annotationsStore.addAnnotation(sessionStore.currentFrame, newAnnotation);

  // Auto-select the new annotation
  annotationsStore.selectAnnotation(sessionStore.currentFrame, newObjId);
}

function handleStartAnnotation() {
  // Handle auto annotation
}

// Helper function to convert TrackVideoAnnotationObject to AnnotationObject
function convertToAnnotationObject(obj: TrackVideoAnnotationObject) {
  // Convert contour from [x, y] pairs to flat segment array [x0, y0, x1, y1, ...]
  const segment: number[] = [];
  for (const point of obj.contour) {
    segment.push(point[0], point[1]);
  }

  console.log("[DEBUG] convertToAnnotationObject:", {
    obj_id: obj.obj_id,
    contour_length: obj.contour.length,
    segment_length: segment.length,
    bbox: obj.bbox,
    first_3_contour_points: obj.contour.slice(0, 3),
  });

  return {
    obj_id: obj.obj_id,
    score: obj.score,
    bbox: obj.bbox,
    segment,
  };
}

async function handleInference() {
  if (!centerPreviewRef.value) {
    toast.error("Preview not available");
    return;
  }

  // Get current frame data
  const currentFrame = centerPreviewRef.value.getCurrentFrameData();
  if (!currentFrame || !currentFrame.image) {
    toast.error("Please load a video first");
    return;
  }

  // Get mode from RightSidebar
  const selectedMode = rightSidebarRef.value?.selectedMode || "tracking";
  isInferencing.value = true;

  selectedMode === "video"
    ? await handleVideoInference()
    : await handleTrackInference();
  isInferencing.value = false;
}

const handleTrackInference = async () => {
  // Track mode: Use point/box prompts only (no text)
  if (!centerPreviewRef.value) return;

  const prompts = centerPreviewRef.value.getFramePrompts(
    sessionStore.currentFrame,
  );
  const hasPositivePoints = prompts.positivePoints.length > 0;
  const hasNegativePoints = prompts.negativePoints.length > 0;
  const hasBoxes = prompts.boxes.length > 0;

  if (!hasPositivePoints && !hasNegativePoints && !hasBoxes) {
    toast.error(
      "Please add at least one prompt (point or box) before running inference",
    );
    return;
  }

  // Build inference request
  const points: [number, number][] = [];
  const labels: number[] = [];

  // Add positive points
  for (const p of prompts.positivePoints) {
    points.push([p.x, p.y]);
    labels.push(1);
  }

  // Add negative points
  for (const p of prompts.negativePoints) {
    points.push([p.x, p.y]);
    labels.push(0);
  }

  const boxes: [number, number, number, number][] = [];
  for (const b of prompts.boxes) {
    if (b.width !== undefined && b.height !== undefined) {
      boxes.push([b.x, b.y, b.width, b.height]);
    }
  }

  // upload images when first inference
  const request = {
    frame_index: sessionStore.currentFrame,
    ...(points.length > 0 && { points, point_labels: labels }),
    ...(boxes.length > 0 && { boxes }),
    frames: trackSessionId.value ? [] : sessionStore.frames.map((f) => f.image),
  };
  if (trackSessionId.value)
    Object.assign(request, {
      session_id: trackSessionId.value,
    });

  try {
    const result = await apiClient.runInference(request);

    if (result.session_id) {
      trackSessionId.value = result.session_id;

      // Convert and store results

      if (result.objects) annotationsStore.removeAnnotation(result.frame_index);
      for (const obj of result.objects) {
        const annotation = convertToAnnotationObject(obj);
        annotationsStore.addAnnotation(result.frame_index, annotation);
      }

      // Auto-select the first annotation
      if (result.objects.length > 0) {
        annotationsStore.selectAnnotation(
          result.frame_index,
          result.objects[0]!.obj_id,
        );
      }
    }
  } catch (error) {
    toast.error(`Inference failed: ${error}`);
  }
};

const handleVideoInference = async () => {
  // Video mode: Support text, point, and box prompts
  if (!centerPreviewRef.value) return;

  const objectId = rightSidebarRef.value?.objectId || 0;
  const prompts = centerPreviewRef.value.getFramePrompts(
    sessionStore.currentFrame,
  );

  const textPrompt = (prompts.text || "").trim();

  // Check what prompts are available
  const hasText = textPrompt !== "";
  const hasBoxes = prompts.boxes.length > 0;
  const hasTextOrBoxes = hasText || hasBoxes;

  const hasPositivePoints = prompts.positivePoints.length > 0;
  const hasNegativePoints = prompts.negativePoints.length > 0;
  const hasPoints = hasNegativePoints || hasPositivePoints;

  if (hasTextOrBoxes && hasPoints) {
    toast.error("Box/text or points only support for once inference");
    return;
  }

  if (!hasTextOrBoxes && !hasPoints) {
    toast.error(
      "Please add at least one prompt (text/box or points) before running inference",
    );
    return;
  }

  // Build inference request
  const request: any = {
    frame_index: sessionStore.currentFrame,
    frames: videoSessionId.value ? [] : sessionStore.frames.map((f) => f.image),
  };

  if (videoSessionId.value) request.session_id = videoSessionId.value;

  if (hasPoints) {
    const points: [number, number][] = [];
    const labels: number[] = [];

    // Add positive points
    for (const p of prompts.positivePoints) {
      points.push([p.x, p.y]);
      labels.push(1);
    }

    // Add negative points
    for (const p of prompts.negativePoints) {
      points.push([p.x, p.y]);
      labels.push(0);
    }
    request.points = points;
    request.point_labels = labels;
    request.obj_id = objectId;
  } else {
    if (hasText) {
      request.text = textPrompt;
    }

    // Add box prompts if provided
    if (hasBoxes) {
      const boxes: [number, number, number, number][] = [];
      for (const b of prompts.boxes) {
        if (b.width !== undefined && b.height !== undefined) {
          boxes.push([b.x, b.y, b.width, b.height]);
        }
      }
      request.boxes = boxes;
    }
  }

  try {
    const result = await apiClient.runVideoInference(request);

    if (result.session_id) {
      videoSessionId.value = result.session_id;
    }

    // Convert and store results
    if (result.objects) annotationsStore.removeAnnotation(result.frame_index);
    for (const obj of result.objects) {
      const annotation = convertToAnnotationObject(obj);
      annotationsStore.addAnnotation(result.frame_index, annotation);
    }

    // Auto-select the first annotation
    if (result.objects.length > 0) {
      annotationsStore.selectAnnotation(
        result.frame_index,
        result.objects[1]!.obj_id,
      );
    }
  } catch (error) {
    toast.error(`Inference failed: ${error}`);
  }
};

async function handlePropagate() {
  // Get mode from RightSidebar
  const selectedMode = rightSidebarRef.value?.selectedMode || "tracking";

  isPropagating.value = true;

  selectedMode === "video"
    ? await handlePropagateVideo()
    : await handlePropagateTrack();

  isPropagating.value = false;
}

const handlePropagateVideo = async () => {
  if (!videoSessionId.value) {
    toast.error(
      "Session despired, run inference in prompted frame to restart session",
    );
    return;
  }

  propagateFrameCount.value = 0;
  propagateTotalFrames.value =
    sessionStore.frames.length - sessionStore.currentFrame;
  const request = {
    session_id: videoSessionId.value,
    start_frame: sessionStore.currentFrame,
  };

  // Process streaming results
  try {
    for await (const result of apiClient.propagateVideo(request)) {
      if (result.error) {
        toast.error(`Propagate error: ${result.error}`);
        break;
      }

      if (result.completed || result.frame_index === -1) {
        break;
      }

      // Convert and store results
      for (const obj of result.objects) {
        const annotation = convertToAnnotationObject(obj);
        annotationsStore.addAnnotation(result.frame_index, annotation);
      }

      propagateFrameCount.value++;
    }
  } catch (error) {
    toast.error(`Propagate video failed: ${error}`);
  }
};

async function handleRemoveObject() {
  if (!videoSessionId.value) return;
  const objectId = rightSidebarRef.value?.objectId;
  if (objectId === undefined) return;
  const request = {
    obj_id: objectId,
    session_id: videoSessionId.value,
  };
  try {
    propagateFrameCount.value = 0;
    propagateTotalFrames.value = sessionStore.frames.length;
    for await (const result of apiClient.removeVideoObject(request)) {
      if (result.error) {
        toast.error(`Propagate error: ${result.error}`);
        break;
      }

      if (result.completed || result.frame_index === -1) {
        break;
      }

      // Convert and store results
      if (result.objects) annotationsStore.removeAnnotation(result.frame_index);
      for (const obj of result.objects) {
        const annotation = convertToAnnotationObject(obj);
        annotationsStore.addAnnotation(result.frame_index, annotation);
      }

      propagateFrameCount.value++;
    }
  } catch (error) {
    toast.error(`Remove Object in video failed: ${error}`);
  }
}

const handlePropagateTrack = async () => {
  propagateFrameCount.value = 0;
  propagateTotalFrames.value =
    sessionStore.frames.length - sessionStore.currentFrame;
  if (!trackSessionId.value) {
    toast.error(
      "Session despired, run inference in prompted frame to restart session",
    );
    return;
  }
  // Track mode: Use track propagate API (requires frames)
  const request = {
    session_id: trackSessionId.value,
    start_frame: sessionStore.currentFrame,
  };

  // Process streaming results
  try {
    for await (const result of apiClient.propagateTrackVideo(request)) {
      if (result.error) {
        toast.error(`Propagate error: ${result.error}`);
        break;
      }

      if (result.completed || result.frame_index === -1) {
        break;
      }

      // Convert and store results
      for (const obj of result.objects) {
        const annotation = convertToAnnotationObject(obj);
        annotationsStore.addAnnotation(result.frame_index, annotation);
      }

      propagateFrameCount.value++;
    }
  } catch (error) {
    toast.error(`Propagate video failed: ${error}`);
  }
};

async function handleClearBackend() {
  const selectedMode = rightSidebarRef.value?.selectedMode || "tracking";
  try {
    if (selectedMode === "video") {
      if (!videoSessionId.value) return;
      await apiClient.clearVideoInference({ session_id: videoSessionId.value });
      videoSessionId.value = null;
    } else {
      if (!trackSessionId.value) return;
      await apiClient.clearInference({ session_id: trackSessionId.value });
      trackSessionId.value = null;
    }
    toast.success("Backend session cleared successfully");
  } catch (error) {
    toast.error(`Clear failed: ${error}`);
  }
}

async function handleResetBackend() {
  if (!videoSessionId.value) {
    return;
  }

  await apiClient.resetVideoInference({ session_id: videoSessionId.value });
  annotationsStore.annotations.clear();
  setTimeout(() => {
    toast.success("Session reset successfully");
  }, 100);
}

// Export dialog state
const showExportDialog = ref(false);
const includeImages = ref(false);

async function handleExport() {
  showExportDialog.value = true;
}

interface ExportAnnotation {
  object_id: number;
  segment: number[];
}

interface ExportData {
  video_info: {
    video_name?: string;
    duration?: number;
    fps?: number;
  };
  annotations: Array<{
    frame_id?: number;
    image_name?: string;
    annotation: Array<ExportAnnotation>;
  }>;
}

async function doExport() {
  showExportDialog.value = false;

  try {
    // Get video info
    const videoInfo = sessionStore.videoInfo;
    const frames = sessionStore.frames;

    // Get video name from selected file
    const videoFullName = selectedFile.value?.name || "";
    const videoName = videoFullName.split(".")[0] || "video";

    // Prepare export data
    const exportData: ExportData = {
      video_info: {
        video_name: videoFullName,
        duration: videoDuration.value || 0,
        fps: videoInfo?.fps || 0,
      },
      annotations: [],
    };

    // Collect annotations from all frames
    const fps = videoInfo?.fps || 30;
    const startFrameOffset = Math.floor(sessionStore.startTime * fps);
    for (const [i, frame] of frames.entries()) {
      const frameAnnotations = annotationsStore.getFrameAnnotations(i) || [];
      // Calculate original frame ID in the video

      exportData.annotations.push({
        frame_id: frame.index,
        annotation: frameAnnotations.map((ann) => ({
          object_id: ann.obj_id,
          segment: ann.segment || [],
        })),
      });
    }

    // Create JSON blob

    if (includeImages.value) {
      toast.info("Creating ZIP archive with images...");
      // Import JSZip dynamically
      const JSZip = (await import("jszip")).default;
      const zip = new JSZip();

      // Add images to zip
      for (const [i, frame] of frames.entries()) {
        const originalFrameId = startFrameOffset + frame.index;
        const imageName = `${videoName}_frame_${originalFrameId}.jpg`;
        exportData.annotations[i]!.image_name = imageName;
        // Convert base64 to blob
        try {
          const imageBlob = dataURLtoBlob(frame.image);
          zip.file(imageName, imageBlob);
        } catch (err) {
          toast.warning(`Failed to process frame ${frame.index}`);
        }
      }

      const jsonBlob = new Blob([JSON.stringify(exportData, null, 2)], {
        type: "application/json",
      });

      // Add JSON file to zip
      zip.file("annotations.json", jsonBlob);
      // Generate zip file
      const zipBlob = await zip.generateAsync({ type: "blob" });
      downloadBlob(zipBlob, `${videoName}_annotations.zip`);
    } else {
      const jsonBlob = new Blob([JSON.stringify(exportData, null, 2)], {
        type: "application/json",
      });
      // Download just the JSON file
      downloadBlob(jsonBlob, `${videoName}_annotations.json`);
    }

    toast.success("Export completed successfully");
  } catch (error: unknown) {
    const errorMsg = error instanceof Error ? error.message : "Unknown error";
    toast.error(`Export failed: ${errorMsg}`);
  }
}

// Helper function to convert data URL to blob
function dataURLtoBlob(dataURL: string): Blob {
  let base64Data: string;
  let mime = "image/jpeg";

  // Check if it's a proper data URL with prefix
  if (dataURL.startsWith("data:")) {
    const parts = dataURL.split(",");
    if (parts.length !== 2) {
      throw new Error("Invalid data URL format");
    }
    // Extract mime type from the prefix
    const mimeMatch = parts[0]!.match(/:(.*?);/);
    if (mimeMatch) {
      mime = mimeMatch[1]!;
    }
    base64Data = parts[1]!;
  } else {
    // It's raw base64 string without prefix
    base64Data = dataURL;
  }

  const bstr = atob(base64Data);
  let n = bstr.length;
  const u8arr = new Uint8Array(n);
  while (n--) {
    u8arr[n] = bstr.charCodeAt(n);
  }
  return new Blob([u8arr], { type: mime });
}

// Helper function to download blob
function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
</script>
