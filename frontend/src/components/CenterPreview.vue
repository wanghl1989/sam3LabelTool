<template>
  <div class="flex h-full flex-col bg-gray-900">
    <!-- Header -->
    <div class="border-b border-gray-700 bg-gray-800 px-6 py-4">
      <div class="flex items-center justify-between">
        <h2 class="text-lg font-semibold text-white">
          {{ previewTitle }}
        </h2>
        <div
          v-if="videoInfo"
          class="flex items-center gap-4 text-sm text-gray-400"
        >
          <span>{{ videoInfo.width }}x{{ videoInfo.height }}</span>
          <span>{{ videoInfo.num_frames }} frames</span>
          <span v-if="videoInfo.fps">{{ Math.round(videoInfo.fps) }} fps</span>
        </div>
      </div>
    </div>

    <!-- Preview Area -->
    <div class="min-h-0 flex-1 overflow-hidden">
      <!-- No Content State -->
      <div
        v-if="!currentFrame && !videoPreview"
        class="flex h-full items-center justify-center"
      >
        <div class="text-center">
          <Video class="mx-auto h-24 w-24 text-gray-700" />
          <p class="mt-4 text-gray-500">No video loaded</p>
          <p class="mt-2 text-sm text-gray-600">
            Select a video from the left sidebar to get started
          </p>
        </div>
      </div>

      <!-- Video Preview (before extraction) -->
      <div
        v-else-if="videoPreview"
        class="flex h-full items-center justify-center p-6"
      >
        <video
          ref="videoRef"
          :src="videoPreview"
          class="max-h-full max-w-full rounded-lg shadow-lg"
          controls
        />
      </div>

      <!-- Frame Display (after extraction) -->
      <div v-else-if="currentFrame" class="flex h-full w-full flex-col">
        <!-- Frame Canvas Area -->
        <div class="relative flex-1 min-h-0 overflow-hidden p-6">
          <div class="relative mx-auto inline-block h-full w-full max-h-full">
            <img
              ref="imageRef"
              :src="`data:image/jpeg;base64,${currentFrame.image}`"
              :alt="`Frame ${currentFrame.index}`"
              class="max-h-full w-full max-w-full rounded-lg shadow-lg"
              @click="handleImageClick"
              @dblclick="handleImageDoubleClick"
              @mousemove.prevent="handleMouseMove"
              :draggable="false"
            />

            <!-- Prompts Overlay - use percentage-based coordinates -->
            <svg
              v-if="
                imageRef &&
                (displayPrompts.length > 0 || displayAnnotations.length > 0)
              "
              class="pointer-events-none absolute inset-0"
              :viewBox="`0 0 ${imageRef.offsetWidth} ${imageRef.offsetHeight}`"
            >
              <!-- Annotations (segments) -->
              <g
                v-for="annotation in displayAnnotations"
                :key="`ann-${annotation.obj_id}`"
              >
                <!-- Bounding box rectangle (calculated from segment) -->
                <rect
                  v-if="annotation.segmentBbox"
                  :x="annotation.segmentBbox[0]"
                  :y="annotation.segmentBbox[1]"
                  :width="annotation.segmentBbox[2]"
                  :height="annotation.segmentBbox[3]"
                  fill="none"
                  :stroke="annotation.color"
                  stroke-width="2"
                  stroke-dasharray="5,5"
                  :class="{
                    'stroke-yellow-400 stroke-4': annotation.isSelected,
                  }"
                  :style="
                    annotationEditMode
                      ? 'pointer-events: auto;'
                      : 'pointer-events: none;'
                  "
                  @click.stop="handleAnnotationClick(annotation.obj_id)"
                />
                <!-- Segment polygon -->
                <polygon
                  v-if="annotation.points && annotation.points.length >= 6"
                  :points="annotation.pointsString"
                  :fill="`${annotation.color}40`"
                  :stroke="annotation.color"
                  stroke-width="2"
                  stroke-dasharray="5,5"
                  class="cursor-pointer"
                  :class="{
                    'stroke-yellow-400 stroke-4': annotation.isSelected,
                  }"
                  :style="
                    annotationEditMode
                      ? 'pointer-events: auto;'
                      : 'pointer-events: none;'
                  "
                  @click.stop="handleAnnotationClick(annotation.obj_id)"
                />
                <!-- Editable points (shown when selected and edit mode is on) -->
                <g
                  v-if="
                    annotationEditMode &&
                    annotation.isSelected &&
                    annotation.pointList
                  "
                >
                  <!-- Segment lines (invisible hit targets for adding points) -->
                  <line
                    v-for="(point, idx) in annotation.pointList"
                    :key="`line-${annotation.obj_id}-${idx}`"
                    :x1="point[0]"
                    :y1="point[1]"
                    :x2="
                      annotation.pointList[
                        (idx + 1) % annotation.pointList.length
                      ]![0]
                    "
                    :y2="
                      annotation.pointList[
                        (idx + 1) % annotation.pointList.length
                      ]![1]
                    "
                    stroke="transparent"
                    stroke-width="12"
                    class="cursor-crosshair"
                    style="pointer-events: auto"
                    @dblclick.stop="
                      handleLineDoubleClick($event, annotation.obj_id, idx)
                    "
                  />
                  <!-- Editable points -->
                  <circle
                    v-for="(point, idx) in annotation.pointList"
                    :key="`point-${annotation.obj_id}-${idx}`"
                    :cx="point[0]"
                    :cy="point[1]"
                    r="6"
                    fill="#fbbf24"
                    stroke="white"
                    stroke-width="2"
                    class="cursor-move"
                    style="pointer-events: auto"
                    @mousedown.stop="
                      handlePointMouseDown($event, annotation.obj_id, idx)
                    "
                  />
                </g>
                <!-- Object ID label -->
                <text
                  v-if="annotation.segmentBbox"
                  :x="annotation.segmentBbox[0]"
                  :y="annotation.segmentBbox[1] - 5"
                  fill="white"
                  font-size="12"
                  font-weight="bold"
                  :class="{ 'fill-yellow-400': annotation.isSelected }"
                  style="pointer-events: none"
                >
                  {{ annotation.obj_id }}
                </text>
              </g>

              <!-- Positive Points -->
              <circle
                v-for="(prompt, i) in displayPrompts"
                :key="`prompt-${i}`"
                :cx="prompt.x"
                :cy="prompt.y"
                r="6"
                :fill="prompt.type === 'point_pos' ? '#22c55e' : '#ef4444'"
                stroke="white"
                stroke-width="2"
              />
              <!-- Boxes -->
              <rect
                v-for="(prompt, i) in displayPrompts.filter(
                  (p) => p.type === 'box',
                )"
                :key="`box-${i}`"
                :x="prompt.x"
                :y="prompt.y"
                :width="prompt.width"
                :height="prompt.height"
                fill="none"
                stroke="#3b82f6"
                stroke-width="2"
              />
            </svg>

            <!-- Drawing Preview Layer (shown during annotation drawing) -->
            <svg
              v-if="imageRef && isDrawingAnnotation"
              class="pointer-events-none absolute inset-0"
              :viewBox="`0 0 ${imageRef.offsetWidth} ${imageRef.offsetHeight}`"
            >
              <!-- Drawing Preview (when drawing annotation polygon) -->
              <g v-if="drawingAnnotationPoints.length > 0">
                <!-- Lines connecting points (closed polygon with preview to cursor) -->
                <polygon
                  v-if="drawingAnnotationPoints.length >= 3"
                  :points="drawingAnnotationPolygonWithCursor"
                  fill="#22c55e20"
                  stroke="#22c55e"
                  stroke-width="2"
                  stroke-dasharray="5,5"
                />
                <polyline
                  v-else
                  :points="drawingAnnotationPointsString"
                  fill="none"
                  stroke="#22c55e"
                  stroke-width="2"
                  stroke-dasharray="5,5"
                />
                <!-- Points -->
                <circle
                  v-for="(point, idx) in drawingAnnotationPoints"
                  :key="`drawing-point-${idx}`"
                  :cx="point.x * (imageRef?.offsetWidth || 0)"
                  :cy="point.y * (imageRef?.offsetHeight || 0)"
                  r="5"
                  fill="#22c55e"
                  stroke="white"
                  stroke-width="2"
                />
                <!-- Cursor preview point -->
                <circle
                  v-if="drawingAnnotationPoints.length >= 2"
                  :cx="drawingCurrent.x * (imageRef?.offsetWidth || 0)"
                  :cy="drawingCurrent.y * (imageRef?.offsetHeight || 0)"
                  r="3"
                  fill="#22c55e"
                  opacity="0.5"
                />
              </g>
            </svg>

            <!-- Frame Info Overlay -->
            <div class="absolute left-4 top-4 rounded-md bg-black/70 px-3 py-2">
              <p class="text-sm font-medium text-white">
                Frame {{ currentFrame.index }} / {{ frames.length }}
                <span v-if="hasPrompts" class="ml-2 text-green-400">
                  ({{ promptCount }} prompts)
                </span>
              </p>
            </div>

            <!-- Drawing Preview (when drawing box) -->
            <div
              v-if="isDrawing && drawingStart && imageRef"
              class="absolute pointer-events-none border-2 border-blue-500"
              :style="{
                left: `${Math.min(drawingStart.x, drawingCurrent?.x || 0) * imageRef.offsetWidth}px`,
                top: `${Math.min(drawingStart.y, drawingCurrent?.y || 0) * imageRef.offsetHeight}px`,
                width: `${Math.abs(drawingCurrent.x - drawingStart.x) * imageRef.offsetWidth}px`,
                height: `${Math.abs(drawingCurrent.y - drawingStart.y) * imageRef.offsetHeight}px`,
              }"
            />
          </div>
        </div>

        <!-- Frame Carousel -->
        <div
          class="border-t border-gray-700 bg-gray-800 p-4 flex-shrink-0 max-h-[30vh] overflow-hidden"
        >
          <FrameCarousel
            v-if="frames.length > 0"
            :frames="frames"
            :current-index="currentFrameIndex"
            @update:current-index="selectFrame"
          >
            <template #item="{ index, isSelected }">
              <div class="relative h-full w-full">
                <img
                  v-if="frames[index]?.image"
                  :src="`data:image/jpeg;base64,${frames[index].image}`"
                  :alt="`Frame ${frames[index].index}`"
                  :class="
                    cn(
                      'h-full w-full object-cover rounded-md',
                      isSelected && 'ring-2 ring-primary-500 ring-inset',
                    )
                  "
                />
                <div
                  :class="
                    cn(
                      'absolute bottom-0 left-0 right-0 bg-black/70 px-2 py-1 text-xs font-medium text-white rounded-b-md',
                      isSelected && 'bg-primary-600',
                    )
                  "
                >
                  {{ frames[index]?.index ?? index }}
                </div>
                <!-- Prompt indicator -->
                <div
                  v-if="hasFramePrompts(index)"
                  class="absolute right-1 top-1 h-3 w-3 rounded-full bg-green-500"
                />
              </div>
            </template>
          </FrameCarousel>
        </div>
      </div>

      <!-- Loading State -->
      <div v-else class="flex h-full items-center justify-center">
        <div class="text-center">
          <div
            class="mx-auto h-12 w-12 animate-spin rounded-full border-4 border-gray-600 border-t-primary-500"
          ></div>
          <p class="mt-4 text-gray-500">Loading...</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import FrameCarousel from "@/components/ui/carousel/FrameCarousel.vue";
import { cn } from "@/lib/utils";
import { useAnnotationsStore } from "@/stores/annotations";
import { useSessionStore } from "@/stores/session";
import { Video } from "lucide-vue-next";
import { computed, onMounted, onUnmounted, ref, watch, watchEffect } from "vue";
import { getColorForObjId } from "@/utils/annotations";

interface Point {
  x: number;
  y: number;
}

interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

interface PromptData {
  type: "point_pos" | "point_neg" | "box";
  x: number; // relative 0-1
  y: number; // relative 0-1
  width?: number; // for boxes, relative 0-1
  height?: number; // for boxes, relative 0-1
}

interface FramePrompts {
  positivePoints: PromptData[];
  negativePoints: PromptData[];
  boxes: PromptData[];
  text: string;
}

const emit = defineEmits<{
  imageClick: [event: MouseEvent, x: number, y: number];
  mouseMove: [event: MouseEvent, x: number, y: number];
  promptsChanged: [frameIndex: number, prompts: FramePrompts];
  finishDrawingAnnotation: [points: { x: number; y: number }[]];
  frameChange: [];
}>();

// Props
const props = defineProps<{
  annotationEditMode?: boolean;
}>();

const sessionStore = useSessionStore();
const annotationsStore = useAnnotationsStore();
const videoRef = ref<HTMLVideoElement | null>(null);
const imageRef = ref<HTMLImageElement | null>(null);

// Image size tracking - trigger recompute when image size changes
const imageSizeTrigger = ref(0);

// Color palette for different objects

// Computed property for current frame annotations
const currentFrameAnnotations = computed(() => {
  return annotationsStore.getFrameAnnotations(currentFrameIndex.value);
});

// Computed property to convert annotations to display format
const displayAnnotations = computed(() => {
  // Depend on imageSizeTrigger to recompute when image size changes
  if (!imageRef.value) return [];
  // Access imageSizeTrigger to establish dependency
  void imageSizeTrigger.value;

  const width = imageRef.value.offsetWidth;
  const height = imageRef.value.offsetHeight;

  return currentFrameAnnotations.value.map((ann) => {
    const isSelected =
      annotationsStore.selectedAnnotation?.frameIndex ===
        currentFrameIndex.value &&
      annotationsStore.selectedAnnotation?.objId === ann.obj_id;

    let points: number[] | null = null;
    let pointsString = "";
    let pointList: [number, number][] | null = null;
    let segmentBbox: [number, number, number, number] | null = null;

    if (ann.segment && ann.segment.length >= 6) {
      // Convert segment [x0, y0, x1, y1, ...] to display coordinates
      points = [];
      pointList = [];
      const pointsStrArray: string[] = [];
      let minX = Infinity,
        minY = Infinity,
        maxX = -Infinity,
        maxY = -Infinity;

      for (let i = 0; i < ann.segment.length; i += 2) {
        const x = ann.segment[i]! * width;
        const y = ann.segment[i + 1]! * height;
        points.push(x, y);
        pointList.push([x, y]);
        pointsStrArray.push(`${x},${y}`);

        // Calculate bounding box
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x);
        maxY = Math.max(maxY, y);
      }

      pointsString = pointsStrArray.join(" ");

      // Calculate bounding box [x, y, width, height]
      segmentBbox = [minX, minY, maxX - minX, maxY - minY];
    }

    // Convert bbox to display coordinates (fallback)
    const bbox = ann.bbox
      ? [
          ann.bbox[0] * width,
          ann.bbox[1] * height,
          ann.bbox[2] * width,
          ann.bbox[3] * height,
        ]
      : null;

    return {
      obj_id: ann.obj_id,
      points,
      pointList,
      pointsString,
      bbox,
      segmentBbox,
      color: getColorForObjId(ann.obj_id),
      isSelected,
    };
  });
});

const videoPreview = computed(() => sessionStore.videoPreviewUrl);
const frames = computed(() => sessionStore.frames);
const currentFrameIndex = computed(() => sessionStore.currentFrame);
const videoInfo = computed(() => sessionStore.videoInfo);

const currentFrame = computed(() => {
  if (frames.value.length === 0) return null;
  return frames.value[currentFrameIndex.value] || frames.value[0] || null;
});

const previewTitle = computed(() => {
  if (frames.value.length > 0) return "Frame Preview";
  if (videoPreview.value) return "Video Preview";
  return "Preview";
});

// Store prompts for each frame: frameIndex -> FramePrompts
// Coordinates are stored as relative (0-1) to handle image resizing
const framePromptsMap = ref<Map<number, FramePrompts>>(new Map());

// Current frame's prompts (stored as relative coordinates 0-1)
const currentFrameData = ref<FramePrompts>({
  positivePoints: [],
  negativePoints: [],
  boxes: [],
  text: "",
});

// Image size tracking for coordinate conversion
const imageOriginalWidth = ref(0);
const imageOriginalHeight = ref(0);

// Computed property to convert relative coordinates to display coordinates
const displayPrompts = computed(() => {
  // Depend on imageSizeTrigger to recompute when image size changes
  if (!imageRef.value) return [];
  // Access imageSizeTrigger to establish dependency
  void imageSizeTrigger.value;

  const width = imageRef.value.offsetWidth;
  const height = imageRef.value.offsetHeight;

  const result: Array<{
    type: string;
    x: number;
    y: number;
    width?: number;
    height?: number;
  }> = [];

  // Convert points
  for (const point of currentFrameData.value.positivePoints) {
    result.push({
      type: "point_pos",
      x: point.x * width,
      y: point.y * height,
    });
  }
  for (const point of currentFrameData.value.negativePoints) {
    result.push({
      type: "point_neg",
      x: point.x * width,
      y: point.y * height,
    });
  }

  // Convert boxes
  for (const box of currentFrameData.value.boxes) {
    result.push({
      type: "box",
      x: box.x * width,
      y: box.y * height,
      width: box.width! * width,
      height: box.height! * height,
    });
  }

  return result;
});

// Computed properties for current frame
const hasPrompts = computed(() => {
  return (
    currentFrameData.value.positivePoints.length > 0 ||
    currentFrameData.value.negativePoints.length > 0 ||
    currentFrameData.value.boxes.length > 0
  );
});

const promptCount = computed(() => {
  return (
    currentFrameData.value.positivePoints.length +
    currentFrameData.value.negativePoints.length +
    currentFrameData.value.boxes.length
  );
});

// Check if a frame has prompts
function hasFramePrompts(frameIndex: number): boolean {
  const prompts = framePromptsMap.value.get(frameIndex);
  if (!prompts) return false;
  return (
    prompts.positivePoints.length > 0 ||
    prompts.negativePoints.length > 0 ||
    prompts.boxes.length > 0 ||
    prompts.text !== ""
  );
}

function setCurrentTextPrompt(text: string) {
  currentFrameData.value.text = text;
  saveCurrentPrompts();
}

// Get or create prompts for a frame
function getFramePrompts(frameIndex: number): FramePrompts {
  if (!framePromptsMap.value.has(frameIndex)) {
    framePromptsMap.value.set(frameIndex, {
      positivePoints: [],
      negativePoints: [],
      boxes: [],
      text: "",
    });
  }
  return framePromptsMap.value.get(frameIndex)!;
}

// Save prompts for a specific frame
function savePromptsForFrame(frameIndex: number, prompts: FramePrompts) {
  framePromptsMap.value.set(frameIndex, {
    positivePoints: [...prompts.positivePoints],
    negativePoints: [...prompts.negativePoints],
    boxes: [...prompts.boxes],
    text: prompts.text,
  });
  emit("promptsChanged", frameIndex, prompts);
}

// Save current frame's prompts
function saveCurrentPrompts() {
  const index = currentFrameIndex.value;
  const data = {
    positivePoints: [...currentFrameData.value.positivePoints],
    negativePoints: [...currentFrameData.value.negativePoints],
    boxes: [...currentFrameData.value.boxes],
    text: currentFrameData.value.text,
  };
  framePromptsMap.value.set(index, data);
  emit("promptsChanged", index, currentFrameData.value);
}

// Load prompts for a frame
function loadFramePrompts(frameIndex: number) {
  const prompts = getFramePrompts(frameIndex);
  currentFrameData.value = {
    positivePoints: [...prompts.positivePoints],
    negativePoints: [...prompts.negativePoints],
    boxes: [...prompts.boxes],
    text: prompts.text,
  };
}

// Watch for frame changes
watch(
  currentFrameIndex,
  (newIndex, oldIndex) => {
    if (oldIndex !== undefined && oldIndex !== newIndex) {
      // Save old frame's prompts BEFORE currentFrameIndex changes
      const oldFramePrompts = {
        positivePoints: [...currentFrameData.value.positivePoints],
        negativePoints: [...currentFrameData.value.negativePoints],
        boxes: [...currentFrameData.value.boxes],
        text: currentFrameData.value.text,
      };
      savePromptsForFrame(oldIndex, oldFramePrompts);
      emit("frameChange");
    }
    // Load new frame's prompts
    loadFramePrompts(newIndex);
  },
  { immediate: true },
);

// Watch for image ref changes to get original image size
watchEffect(() => {
  if (imageRef.value && currentFrame.value) {
    // Update original image size from video info
    imageOriginalWidth.value =
      currentFrame.value?.width || videoInfo.value?.width || 0;
    imageOriginalHeight.value =
      currentFrame.value?.height || videoInfo.value?.height || 0;
  }
});

// Drawing state
const isDrawing = ref(false);
const drawingStart = ref<{ x: number; y: number } | null>(null);
const drawingCurrent = ref<{ x: number; y: number }>({ x: 0, y: 0 });
const selectedTool = ref<"none" | "text" | "point_pos" | "point_neg" | "box">(
  "none",
);

// Annotation drawing state (polygon drawing mode)
const isDrawingAnnotation = ref(false);
const drawingAnnotationPoints = ref<{ x: number; y: number }[]>([]);
const drawingAnnotationObjId = ref(1);

// Computed property for drawing preview points string
const drawingAnnotationPointsString = computed(() => {
  if (!imageRef.value) return "";
  // Depend on imageSizeTrigger to recompute when image size changes
  void imageSizeTrigger.value;
  return drawingAnnotationPoints.value
    .map(
      (p) =>
        `${p.x * imageRef.value!.offsetWidth},${p.y * imageRef.value!.offsetHeight}`,
    )
    .join(" ");
});

// Computed property for drawing polygon with cursor preview (shows closed polygon)
const drawingAnnotationPolygonWithCursor = computed(() => {
  if (!imageRef.value) return "";
  // Depend on imageSizeTrigger to recompute when image size changes
  void imageSizeTrigger.value;
  const points = [...drawingAnnotationPoints.value];
  // Add cursor position as preview of next point
  points.push(drawingCurrent.value);
  return points
    .map(
      (p) =>
        `${p.x * imageRef.value!.offsetWidth},${p.y * imageRef.value!.offsetHeight}`,
    )
    .join(" ");
});

function selectFrame(index: number) {
  sessionStore.setFrame(index);
  // Prompts will be loaded automatically by the watcher
}

function getRelativePosition(event: MouseEvent): Point {
  if (!imageRef.value) return { x: 0, y: 0 };

  const rect = imageRef.value.getBoundingClientRect();
  // Convert to relative coordinates (0-1)
  return {
    x: (event.clientX - rect.left) / rect.width,
    y: (event.clientY - rect.top) / rect.height,
  };
}

function handleImageClick(event: MouseEvent) {
  const pos = getRelativePosition(event);

  // If drawing annotation polygon
  if (isDrawingAnnotation.value) {
    // Add point to polygon
    drawingAnnotationPoints.value.push(pos);
    return;
  }

  // If 'none' tool is selected, don't do anything
  if (selectedTool.value === "none") {
    return;
  }

  if (selectedTool.value.startsWith("point")) {
    const label = selectedTool.value === "point_pos" ? 1 : 0;
    // Store as relative coordinates
    const promptData: PromptData = {
      type: selectedTool.value === "point_pos" ? "point_pos" : "point_neg",
      x: pos.x,
      y: pos.y,
    };

    if (label === 1) {
      currentFrameData.value.positivePoints.push(promptData);
    } else {
      currentFrameData.value.negativePoints.push(promptData);
    }
    // Save immediately
    saveCurrentPrompts();
  } else if (selectedTool.value === "box") {
    if (!isDrawing.value) {
      // Start drawing
      isDrawing.value = true;
      drawingStart.value = pos;
      drawingCurrent.value = pos;
    } else {
      // Finish drawing - calculate relative coordinates
      isDrawing.value = false;
      const startX = Math.min(pos.x, drawingStart.value?.x || 0);
      const startY = Math.min(pos.y, drawingStart.value?.y || 0);
      const endX = Math.max(pos.x, drawingStart.value?.x || 0);
      const endY = Math.max(pos.y, drawingStart.value?.y || 0);

      const boxData: PromptData = {
        type: "box",
        x: startX,
        y: startY,
        width: endX - startX,
        height: endY - startY,
      };

      // Only add if box is large enough (in relative coordinates)
      if ((boxData.width ?? 0) > 0.01 || (boxData.height ?? 0) > 0.01) {
        currentFrameData.value.boxes.push(boxData);
        // Save immediately
        saveCurrentPrompts();
      }
      drawingStart.value = null;
    }
  }

  emit(
    "imageClick",
    event,
    pos.x * imageOriginalWidth.value,
    pos.y * imageOriginalHeight.value,
  );
}

// Handle double click to finish drawing polygon
function handleImageDoubleClick(_event: MouseEvent) {
  if (!isDrawingAnnotation.value) return;
  if (drawingAnnotationPoints.value.length < 3) return;

  // Emit the points to parent for creating the annotation
  emit("finishDrawingAnnotation", [...drawingAnnotationPoints.value]);

  // Reset state
  isDrawingAnnotation.value = false;
  drawingAnnotationPoints.value = [];
}

function handleMouseMove(event: MouseEvent) {
  const pos = getRelativePosition(event);
  drawingCurrent.value = pos;
  emit(
    "mouseMove",
    event,
    pos.x * imageOriginalWidth.value,
    pos.y * imageOriginalHeight.value,
  );
}

function setTool(tool: "none" | "text" | "point_pos" | "point_neg" | "box") {
  selectedTool.value = tool;
}

function clearPrompts() {
  // Clear only current frame's prompts
  currentFrameData.value = {
    positivePoints: [],
    negativePoints: [],
    boxes: [],
    text: "",
  };
  saveCurrentPrompts();
}

function clearAllPrompts() {
  // Clear all frames' prompts
  framePromptsMap.value.clear();
  currentFrameData.value = {
    positivePoints: [],
    negativePoints: [],
    boxes: [],
    text: "",
  };
}

// Handle annotation click (selection)
function handleAnnotationClick(objId: number) {
  // Only allow selection when annotation edit mode is on
  if (!props.annotationEditMode) return;

  const currentAnn = currentFrameAnnotations.value.find(
    (a) => a.obj_id === objId,
  );
  if (currentAnn) {
    if (
      annotationsStore.selectedAnnotation?.frameIndex ===
        currentFrameIndex.value &&
      annotationsStore.selectedAnnotation?.objId === objId
    ) {
      // Deselect if already selected
      annotationsStore.clearSelection();
    } else {
      // Select this annotation
      annotationsStore.selectAnnotation(currentFrameIndex.value, objId);
    }
  }
}

// Annotation point editing state
const draggingPoint = ref<{ objId: number; pointIndex: number } | null>(null);

// Handle point mouse down (start dragging)
function handlePointMouseDown(
  _event: MouseEvent,
  objId: number,
  pointIndex: number,
) {
  draggingPoint.value = { objId, pointIndex };

  // Add global mouse event listeners for dragging
  document.addEventListener("mousemove", handlePointDrag);
  document.addEventListener("mouseup", handlePointMouseUp);
}

// Handle point dragging
function handlePointDrag(event: MouseEvent) {
  if (!draggingPoint.value || !imageRef.value) return;

  const { objId, pointIndex } = draggingPoint.value;
  const rect = imageRef.value.getBoundingClientRect();

  // Convert to relative coordinates
  const relX = (event.clientX - rect.left) / rect.width;
  const relY = (event.clientY - rect.top) / rect.height;

  // Clamp to [0, 1]
  const clampedX = Math.max(0, Math.min(1, relX));
  const clampedY = Math.max(0, Math.min(1, relY));

  // Get the current annotation
  const annotation = annotationsStore.getAnnotation(
    currentFrameIndex.value,
    objId,
  );
  if (!annotation || !annotation.segment) return;

  // Update the point in the segment
  const newSegment = [...annotation.segment];
  newSegment[pointIndex * 2] = clampedX;
  newSegment[pointIndex * 2 + 1] = clampedY;

  // Update the annotation
  annotationsStore.updateSegment(currentFrameIndex.value, objId, newSegment);
}

// Handle point mouse up (end dragging)
function handlePointMouseUp() {
  draggingPoint.value = null;
  document.removeEventListener("mousemove", handlePointDrag);
  document.removeEventListener("mouseup", handlePointMouseUp);
}

// Handle double click on a line segment to add a point between two existing points
function handleLineDoubleClick(
  event: MouseEvent,
  objId: number,
  pointIndex: number,
) {
  if (!imageRef.value) return;

  const rect = imageRef.value.getBoundingClientRect();
  const relX = (event.clientX - rect.left) / rect.width;
  const relY = (event.clientY - rect.top) / rect.height;

  // Get the current annotation
  const annotation = annotationsStore.getAnnotation(
    currentFrameIndex.value,
    objId,
  );
  if (!annotation || !annotation.segment) return;

  // Insert the new point between the two existing points
  const newSegment = [...annotation.segment];
  const insertIndex = (pointIndex + 1) * 2;
  newSegment.splice(insertIndex, 0, relX, relY);

  annotationsStore.updateSegment(currentFrameIndex.value, objId, newSegment);
}

// Watch for frame changes to clear selection when changing frames
watch(currentFrameIndex, (newIndex, oldIndex) => {
  if (oldIndex !== undefined && newIndex !== oldIndex) {
    annotationsStore.clearSelection();
  }
});

// Annotation drawing functions (called from parent)
function startDrawingAnnotation(objId: number) {
  isDrawingAnnotation.value = true;
  drawingAnnotationPoints.value = [];
  drawingAnnotationObjId.value = objId;
}

function cancelDrawingAnnotation() {
  isDrawingAnnotation.value = false;
  drawingAnnotationPoints.value = [];
}

function addDrawingPoint(x: number, y: number) {
  drawingAnnotationPoints.value.push({ x, y });
}

// Handle keyboard events
function handleKeyDown(event: KeyboardEvent) {
  // ESC key to finish drawing annotation
  if (event.key === "Escape" && isDrawingAnnotation.value) {
    if (drawingAnnotationPoints.value.length >= 3) {
      // Emit the points to parent for creating the annotation
      emit("finishDrawingAnnotation", [...drawingAnnotationPoints.value]);
    }
    // Reset state
    isDrawingAnnotation.value = false;
    drawingAnnotationPoints.value = [];
  }
}

// Set up keyboard listener and resize observer on mount
onMounted(() => {
  document.addEventListener("keydown", handleKeyDown);

  // Set up ResizeObserver to detect image size changes
  if (imageRef.value) {
    const resizeObserver = new ResizeObserver(() => {
      // Trigger recompute by updating a ref value
      imageSizeTrigger.value++;
    });
    resizeObserver.observe(imageRef.value);

    // Store observer for cleanup
    (imageRef.value as any)._resizeObserver = resizeObserver;
  }
});

// Clean up keyboard listener and resize observer on unmount
onUnmounted(() => {
  document.removeEventListener("keydown", handleKeyDown);

  // Clean up ResizeObserver
  if (imageRef.value && (imageRef.value as any)._resizeObserver) {
    (imageRef.value as any)._resizeObserver.disconnect();
    delete (imageRef.value as any)._resizeObserver;
  }
});

// Expose methods for parent components
defineExpose({
  setTool,
  clearPrompts,
  clearAllPrompts,
  startDrawingAnnotation,
  setCurrentTextPrompt,
  cancelDrawingAnnotation,
  getFramePrompts,
  getCurrentFrameData: () => currentFrame.value,
});
</script>
