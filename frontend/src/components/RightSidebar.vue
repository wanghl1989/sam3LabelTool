<template>
  <div class="flex h-full flex-col border-l border-gray-700 bg-gray-800">
    <!-- Header -->
    <div class="border-b border-gray-700 p-4">
      <h2 class="text-lg font-semibold text-white">Tools & Annotations</h2>
    </div>

    <div class="flex-1 overflow-y-auto">
      <!-- Prompt Tools Section -->
      <!-- Mode Selection -->
      <div class="border-b border-gray-700 p-4">
        <h3 class="mb-3 text-sm font-medium text-gray-300">Mode</h3>
        <div class="flex gap-2">
          <button
            :class="[
              'flex-1 rounded-md px-3 py-2 text-sm font-medium transition-all',
              selectedMode === 'tracking'
                ? 'bg-primary-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
            ]"
            :disabled="!canChangeMode"
            @click="setMode('tracking')"
          >
            Track
          </button>
          <button
            :class="[
              'flex-1 rounded-md px-3 py-2 text-sm font-medium transition-all',
              selectedMode === 'video'
                ? 'bg-primary-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
            ]"
            :disabled="!canChangeMode"
            @click="setMode('video')"
          >
            Video
          </button>
        </div>
      </div>
      <div
        class="border-b border-gray-700 p-4"
        :class="{ 'opacity-50 pointer-events-none': annotationEditMode }"
      >
        <h3 class="mb-3 text-sm font-medium text-gray-300">Prompt Tools</h3>

        <!-- Video Mode: Text + Point + Box Tools -->
        <div v-if="selectedMode === 'video'">
          <!-- Tool Selection (for refining objects) -->
          <div class="mb-2">
            <div class="grid grid-cols-4 gap-2">
              <button
                :class="[
                  'flex flex-col items-center rounded-lg p-2 transition-all',
                  selectedTool === 'none'
                    ? 'bg-gray-500 text-white'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
                ]"
                :disabled="annotationEditMode"
                @click="selectTool('none')"
              >
                <svg
                  class="h-5 w-5"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                  />
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
                  />
                </svg>
                <span class="mt-1 text-xs">View</span>
              </button>

              <button
                :class="[
                  'flex flex-col items-center rounded-lg p-2 transition-all',
                  selectedTool === 'point_pos'
                    ? 'bg-green-600 text-white'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
                ]"
                :disabled="annotationEditMode"
                @click="selectTool('point_pos')"
              >
                <svg class="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                  <circle cx="10" cy="10" r="3" />
                </svg>
                <span class="mt-1 text-xs">Point +</span>
              </button>
              <button
                :class="[
                  'flex flex-col items-center rounded-lg p-2 transition-all',
                  selectedTool === 'point_neg'
                    ? 'bg-red-600 text-white'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
                ]"
                :disabled="annotationEditMode"
                @click="selectTool('point_neg')"
              >
                <svg
                  class="h-5 w-5"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <circle cx="12" cy="12" r="8" stroke-width="2" />
                  <line x1="8" y1="8" x2="16" y2="16" stroke-width="2" />
                </svg>
                <span class="mt-1 text-xs">Point -</span>
              </button>
              <button
                :class="[
                  'flex flex-col items-center rounded-lg p-2 transition-all',
                  selectedTool === 'box'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
                ]"
                :disabled="annotationEditMode"
                @click="selectTool('box')"
              >
                <svg
                  class="h-5 w-5"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <rect
                    x="3"
                    y="3"
                    width="18"
                    height="18"
                    rx="2"
                    stroke-width="2"
                  />
                </svg>
                <span class="mt-1 text-xs">Box</span>
              </button>
            </div>
          </div>

          <!-- Text Prompt (for initial auto-detection) -->
          <div class="mb-2">
            <label class="mb-1 block text-xs text-gray-400"
              >Text Prompt
              <span class="text-gray-500">(auto-detect objects)</span></label
            >
            <input
              v-model="textPrompt"
              type="text"
              placeholder="e.g., 'person', 'car', 'dog'"
              class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-purple-500 focus:outline-none disabled:opacity-50 disabled:cursor-not-allowed"
              :disabled="annotationEditMode"
              @change="handleAddTextPrompt"
            />
            <p class="mt-1 text-xs text-gray-500">
              Press Enter or click Inference to auto-detect objects
            </p>
          </div>

          <!-- Object ID (shown for point/box tools) -->
          <div class="mb-4">
            <label class="mb-1 block text-xs text-gray-400">Object ID</label>
            <input
              v-model.number="objectId"
              type="number"
              min="1"
              class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white focus:border-primary-500 focus:outline-none"
            />
          </div>
        </div>

        <!-- Track Mode: Point + Box Tools only -->
        <div v-else>
          <!-- Tool Selection -->
          <div class="mb-4 grid grid-cols-4 gap-2">
            <button
              :class="[
                'flex flex-col items-center rounded-lg p-2 transition-all',
                selectedTool === 'none'
                  ? 'bg-gray-500 text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
              ]"
              :disabled="annotationEditMode"
              @click="selectTool('none')"
            >
              <svg
                class="h-5 w-5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                />
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
                />
              </svg>
              <span class="mt-1 text-xs">View</span>
            </button>
            <button
              :class="[
                'flex flex-col items-center rounded-lg p-2 transition-all',
                selectedTool === 'point_pos'
                  ? 'bg-green-600 text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
              ]"
              :disabled="annotationEditMode"
              @click="selectTool('point_pos')"
            >
              <svg class="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                <circle cx="10" cy="10" r="3" />
              </svg>
              <span class="mt-1 text-xs">Point +</span>
            </button>
            <button
              :class="[
                'flex flex-col items-center rounded-lg p-2 transition-all',
                selectedTool === 'point_neg'
                  ? 'bg-red-600 text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
              ]"
              :disabled="annotationEditMode"
              @click="selectTool('point_neg')"
            >
              <svg
                class="h-5 w-5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <circle cx="12" cy="12" r="8" stroke-width="2" />
                <line x1="8" y1="8" x2="16" y2="16" stroke-width="2" />
              </svg>
              <span class="mt-1 text-xs">Point -</span>
            </button>
            <button
              :class="[
                'flex flex-col items-center rounded-lg p-2 transition-all',
                selectedTool === 'box'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
              ]"
              :disabled="annotationEditMode"
              @click="selectTool('box')"
            >
              <svg
                class="h-5 w-5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <rect
                  x="3"
                  y="3"
                  width="18"
                  height="18"
                  rx="2"
                  stroke-width="2"
                />
              </svg>
              <span class="mt-1 text-xs">Box</span>
            </button>
          </div>
        </div>

        <!-- Clear Prompts Button -->
        <button
          class="w-full rounded-md border border-gray-600 px-3 py-2 text-sm text-gray-300 hover:bg-gray-700"
          @click="clearPrompts"
        >
          Clear Prompts
        </button>
      </div>

      <!-- Auto Annotation Buttons -->
      <div class="border-b border-gray-700 p-4">
        <h3 class="mb-3 text-sm font-medium text-gray-300">Auto Annotation</h3>
        <div class="space-y-2">
          <!-- Inference Button -->
          <button
            :disabled="isInferencing || !canAnnotate"
            class="w-full rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            @click="handleInference"
          >
            <svg
              class="h-4 w-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
              />
            </svg>
            <span>{{ isInferencing ? "Inferencing..." : "Inference" }}</span>
          </button>

          <!-- Propagate Button -->
          <button
            :disabled="isPropagating || !canPropagate"
            class="w-full rounded-md bg-green-600 px-3 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            @click="handlePropagate"
          >
            <svg
              class="h-4 w-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"
              />
            </svg>
            <span>{{ isPropagating ? "Propagating..." : "Propagate" }}</span>
          </button>

          <!-- Remove Button -->
          <button
            v-if="selectedMode === 'video'"
            :disabled="isPropagating || !canPropagate"
            class="w-full rounded-md bg-yellow-600 px-3 py-2 text-sm font-medium text-white hover:bg-yellow-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            @click="handleRemoveObject"
          >
            <svg
              class="h-4 w-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M8 12H16M12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12C21 16.9706 16.9706 21 12 21Z"
              />
            </svg>
            <span>{{
              isInferencing ? "Removing Object..." : "Remove Object"
            }}</span>
          </button>

          <!-- Reset Button -->
          <button
            v-if="selectedMode === 'video'"
            :disabled="isPropagating || !canPropagate"
            class="w-full rounded-md bg-orange-600 px-3 py-2 text-sm font-medium text-white hover:bg-orange-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            @click="handleReset"
          >
            <svg
              class="h-4 w-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <g
                fill="none"
                fill-rule="evenodd"
                stroke="currentColor"
                stroke-linecap="round"
                stroke-linejoin="round"
                transform="matrix(0 1 1 0 2.5 2.5)"
              >
                <path
                  d="m3.98652376 1.07807068c-2.38377179 1.38514556-3.98652376 3.96636605-3.98652376 6.92192932 0 4.418278 3.581722 8 8 8s8-3.581722 8-8-3.581722-8-8-8"
                />

                <path d="m4 1v4h-4" transform="matrix(1 0 0 -1 0 6)" />
              </g>
            </svg>
            <span>{{ isClearing ? "Reset..." : "Reset" }}</span>
          </button>
          <!-- Clear Button -->
          <button
            :disabled="isClearing"
            class="w-full rounded-md bg-red-600 px-3 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            @click="handleClear"
          >
            <svg
              class="h-4 w-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
              />
            </svg>
            <span>{{ isClearing ? "Clearing..." : "Clear" }}</span>
          </button>
        </div>
      </div>

      <!-- Annotations List -->
      <div class="p-4">
        <div class="mb-3 flex items-center justify-between">
          <h3 class="text-sm font-medium text-gray-300">Annotations</h3>
          <button
            :disabled="isExporting || !canExport"
            class="rounded-md bg-indigo-600 px-2 py-1 text-xs font-medium text-white hover:bg-indigo-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-all flex items-center gap-1"
            @click="handleExport"
            title="Export annotations"
          >
            <svg
              class="h-3 w-3"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
              />
            </svg>
            <span>Export</span>
          </button>
        </div>
        <div class="mb-3 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <!-- Edit Mode Toggle -->
            <button
              :class="[
                'rounded-md px-2 py-1 text-xs font-medium transition-all',
                annotationEditMode
                  ? 'bg-purple-600 text-white hover:bg-purple-700'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600',
              ]"
              @click="toggleAnnotationEditMode"
              title="Toggle annotation edit mode"
            >
              {{ annotationEditMode ? "Edit On" : "Edit Off" }}
            </button>
            <button
              :disabled="!annotationEditMode || isDrawingAnnotation"
              class="rounded-md bg-green-600 px-2 py-1 text-xs font-medium text-white hover:bg-green-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed"
              @click="startNewAnnotation"
            >
              + New
            </button>
          </div>
        </div>

        <!-- Drawing Mode Indicator -->
        <div
          v-if="isDrawingAnnotation"
          class="mb-4 rounded-md bg-green-900/30 border border-green-600/50 p-3"
        >
          <div class="flex items-center justify-between mb-2">
            <span class="text-xs font-medium text-green-400"
              >Drawing Polygon</span
            >
            <button
              class="text-xs text-gray-400 hover:text-white"
              @click="cancelDrawing"
            >
              Cancel
            </button>
          </div>
          <p class="text-xs text-gray-400">
            Click on image to add points. Double-click to finish.
          </p>
          <p class="text-xs text-gray-500 mt-1">
            Points: {{ drawingPoints.length }}
          </p>
          <div class="mt-2 flex gap-2">
            <button
              v-if="drawingPoints.length >= 3"
              class="flex-1 rounded-md bg-blue-600/80 px-2 py-1 text-xs text-white hover:bg-blue-600"
              @click="finishDrawing"
            >
              Finish
            </button>
          </div>
        </div>

        <!-- Selected Annotation Editor -->
        <div
          v-if="
            annotationsStore.currentSelectedAnnotation && !isDrawingAnnotation
          "
          class="mb-4 rounded-md bg-yellow-900/30 border border-yellow-600/50 p-3"
        >
          <div class="flex items-center justify-between mb-2">
            <span class="text-xs font-medium text-yellow-400"
              >Object
              {{ annotationsStore.currentSelectedAnnotation.obj_id }}</span
            >
            <button
              class="text-xs text-gray-400 hover:text-white"
              @click="annotationsStore.clearSelection()"
            >
              Done
            </button>
          </div>
          <div class="flex items-center gap-2">
            <label class="text-xs text-gray-400">Object ID:</label>
            <input
              v-model.number="editingObjectId"
              type="number"
              min="1"
              class="w-20 rounded-md border border-gray-600 bg-gray-700 px-2 py-1 text-sm text-white focus:border-yellow-500 focus:outline-none"
              @change="handleObjectIdChange"
            />
          </div>
          <div class="mt-2 flex gap-2">
            <button
              class="flex-1 rounded-md bg-red-600/80 px-2 py-1 text-xs text-white hover:bg-red-600"
              @click="deleteSelectedAnnotation"
            >
              Delete
            </button>
          </div>
        </div>

        <!-- Annotations List -->
        <div
          v-if="annotations.length === 0"
          class="py-4 text-center text-sm text-gray-500"
        >
          No annotations yet
        </div>
        <div v-else class="space-y-2">
          <div
            v-for="annotation in annotations"
            :key="annotation.obj_id"
            :class="[
              'flex items-center justify-between rounded-md px-3 py-2 cursor-pointer transition-colors',
              annotationsStore.selectedAnnotation?.objId === annotation.obj_id
                ? 'bg-yellow-600/30 border border-yellow-500/50'
                : 'bg-gray-700 hover:bg-gray-600',
            ]"
            @click="selectAnnotation(annotation.obj_id)"
          >
            <div class="flex items-center gap-2">
              <div
                class="h-3 w-3 rounded-full"
                :style="{
                  backgroundColor: getColorForObjId(annotation.obj_id),
                }"
              />
              <!-- Show input when editing, otherwise show label -->
              <input
                v-if="editingAnnotationId === annotation.obj_id"
                :ref="(el) => setAnnotationInputRef(annotation.obj_id, el)"
                v-model.number="tempAnnotationId"
                type="number"
                min="1"
                class="w-16 rounded-md border border-gray-600 bg-gray-700 px-2 py-1 text-sm text-white focus:border-yellow-500 focus:outline-none"
                @click.stop
                @dblclick.stop
                @keydown.enter="finishEditingAnnotationId(annotation.obj_id)"
                @keydown.escape="cancelEditingAnnotationId"
                @blur="finishEditingAnnotationId(annotation.obj_id)"
              />
              <span
                v-else
                class="text-sm text-white select-none"
                @dblclick.stop="startEditingAnnotationId(annotation.obj_id)"
              >
                Object {{ annotation.obj_id }}
              </span>
            </div>
            <button
              class="text-red-400 hover:text-red-300"
              @click.stop="deleteAnnotation(annotation.obj_id)"
            >
              <svg
                class="h-4 w-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, ref, computed, watch, toRefs } from "vue";
import { useSessionStore } from "@/stores/session";
import { useAnnotationsStore } from "@/stores/annotations";
import { getColorForObjId } from "@/utils/annotations";

const emit = defineEmits<{
  startAnnotation: [];
  setTool: [tool: "none" | "point_pos" | "point_neg" | "box"];
  clearPrompts: [];
  textChange: [text: string];
  startDrawingAnnotation: [objId: number];
  finishDrawingAnnotation: [objId: number, segment: number[]];
  cancelDrawingAnnotation: [];
  inference: [];
  propagate: [];
  removeObject: [];
  resetSession: [];
  clearBackendPrompts: [];
  export: [];
}>();

// Props from parent (loading states)
interface RightSidebarProps {
  isInferencing?: boolean;
  canChangeMode?: boolean;
  isPropagating?: boolean;
  canPropagate?: boolean;
}

const props = defineProps<RightSidebarProps>();

const { canChangeMode } = toRefs(props);

const sessionStore = useSessionStore();
const annotationsStore = useAnnotationsStore();

const selectedTool = ref<"none" | "point_pos" | "point_neg" | "box">("none");
const selectedMode = ref<"video" | "tracking">("tracking"); // Default to tracking mode (supports point/box prompts)
const objectId = ref(1);
const textPrompt = ref("");

// Auto annotation states - combine props with local state
const _isInferencing = ref(false);
const _isPropagating = ref(false);
const isClearing = ref(false);
const isExporting = ref(false);

// Computed that uses prop value if provided, otherwise local state
const isInferencing = computed(
  () => props.isInferencing || _isInferencing.value,
);
const isPropagating = computed(
  () => props.isPropagating || _isPropagating.value,
);

// Computed for canPropagate - combines local check and prop from parent
const canPropagate = computed<boolean>(
  () => props.canPropagate || _canPropagate.value,
);

// Annotation edit mode toggle
const annotationEditMode = ref(false);

// Toggle annotation edit mode
function toggleAnnotationEditMode() {
  annotationEditMode.value = !annotationEditMode.value;
  // When turning off edit mode, cancel any ongoing drawing
  if (!annotationEditMode.value && isDrawingAnnotation.value) {
    cancelDrawing();
  }
  // When turning on edit mode, switch to 'none' tool to disable prompt tools
  if (annotationEditMode.value) {
    selectedTool.value = "none";
    emit("setTool", "none");
  }
}

// Annotation drawing state
const isDrawingAnnotation = ref(false);
const drawingPoints = ref<{ x: number; y: number }[]>([]);
const drawingObjId = ref(1);

// Editing object ID state
const editingObjectId = ref(1);

// Inline annotation ID editing state
const editingAnnotationId = ref<number | null>(null);
const tempAnnotationId = ref(1);
const annotationInputRefs = new Map<number, HTMLInputElement>();

// Set input element ref
function setAnnotationInputRef(objId: number, el: any) {
  if (el) {
    annotationInputRefs.set(objId, el);
    // Focus and select the input
    nextTick(() => {
      el.focus();
      el.select();
    });
  } else {
    annotationInputRefs.delete(objId);
  }
}

// Start editing annotation ID
function startEditingAnnotationId(objId: number) {
  editingAnnotationId.value = objId;
  tempAnnotationId.value = objId;
}

// Finish editing annotation ID
function finishEditingAnnotationId(originalObjId: number) {
  if (editingAnnotationId.value !== originalObjId) return;

  const newId = tempAnnotationId.value;
  if (newId > 0 && !isNaN(newId) && newId !== originalObjId) {
    // Update the annotation's object ID
    annotationsStore.updateObjectId(
      currentFrameIndex.value,
      originalObjId,
      newId,
    );
  }

  editingAnnotationId.value = null;
}

// Cancel editing annotation ID
function cancelEditingAnnotationId() {
  editingAnnotationId.value = null;
}

const currentFrameIndex = computed(() => sessionStore.currentFrame);
const annotations = computed(() => {
  return annotationsStore.getFrameAnnotations(currentFrameIndex.value);
});

const canAnnotate = computed(() => {
  return sessionStore.frames.length > 0;
});

// Can propagate only after inference has results or when parent says so
const _canPropagate = computed(() => {
  return canAnnotate.value && annotations.value.length > 0;
});

// Can export only when there are annotations
const canExport = computed(() => {
  return annotationsStore.totalAnnotations > 0;
});

function selectTool(tool: "none" | "point_pos" | "point_neg" | "box") {
  // Don't allow switching to prompt tools when annotation edit mode is on
  if (annotationEditMode.value && tool !== "none") {
    return;
  }
  selectedTool.value = tool;
  emit("setTool", tool);
}

function handleAddTextPrompt() {
  if (!textPrompt.value.trim()) return;
  emit("textChange", textPrompt.value);
}

function setMode(mode: "video" | "tracking") {
  selectedMode.value = mode;
}

function clearPrompts() {
  // Only clear prompts, not annotations
  textPrompt.value = "";
  emit("clearPrompts");
}

function deleteAnnotation(objId: number) {
  annotationsStore.removeObject(currentFrameIndex.value, objId);
}

// Select an annotation for editing
function selectAnnotation(objId: number) {
  annotationsStore.selectAnnotation(currentFrameIndex.value, objId);
}

// Handle object ID change
function handleObjectIdChange(event: Event) {
  const input = event.target as HTMLInputElement;
  const newObjId = parseInt(input.value);
  if (newObjId > 0 && !isNaN(newObjId)) {
    annotationsStore.updateSelectedObjectId(newObjId);
  }
}

// Sync editingObjectId when selection changes
watch(
  () => annotationsStore.currentSelectedAnnotation,
  (annotation) => {
    if (annotation) {
      editingObjectId.value = annotation.obj_id;
    }
  },
  { immediate: true },
);

// Delete the currently selected annotation
function deleteSelectedAnnotation() {
  if (annotationsStore.selectedAnnotation) {
    annotationsStore.removeObject(
      annotationsStore.selectedAnnotation.frameIndex,
      annotationsStore.selectedAnnotation.objId,
    );
  }
}

function setPromptText(text: string) {
  textPrompt.value = text;
}

// Start drawing a new annotation
function startNewAnnotation() {
  drawingObjId.value = annotationsStore.getNextObjectId();
  drawingPoints.value = [];
  isDrawingAnnotation.value = true;
  emit("startDrawingAnnotation", drawingObjId.value);
}

// Cancel drawing
function cancelDrawing() {
  isDrawingAnnotation.value = false;
  drawingPoints.value = [];
  emit("cancelDrawingAnnotation");
}

// Finish drawing and create the annotation
function finishDrawing() {
  if (drawingPoints.value.length < 3) return;

  // Convert points to segment array
  const segment: number[] = [];
  for (const point of drawingPoints.value) {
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

  // Create the new annotation
  const newAnnotation = {
    obj_id: drawingObjId.value,
    score: 1.0,
    bbox,
    segment,
  };

  // Add to store
  annotationsStore.addAnnotation(currentFrameIndex.value, newAnnotation);

  // Emit event
  emit("finishDrawingAnnotation", drawingObjId.value, segment);

  // Reset state
  isDrawingAnnotation.value = false;
  drawingPoints.value = [];

  // Auto-select the new annotation
  annotationsStore.selectAnnotation(
    currentFrameIndex.value,
    drawingObjId.value,
  );
}

// Handle inference - process current frame with prompts
async function handleInference() {
  _isInferencing.value = true;
  try {
    emit("inference");
  } finally {
    setTimeout(() => {
      _isInferencing.value = false;
    }, 1000);
  }
}

// Handle propagate - propagate annotations to subsequent frames
async function handlePropagate() {
  _isPropagating.value = true;
  try {
    // Wait for parent to complete the propagation
    emit("propagate");
  } finally {
    _isPropagating.value = false;
  }
}

async function handleRemoveObject() {
  _isInferencing.value = true;
  try {
    // Wait for parent to complete the propagation
    emit("removeObject");
  } finally {
    _isPropagating.value = false;
  }
}

// Handle reset
async function handleReset() {
  isClearing.value = true;
  try {
    emit("resetSession");
  } finally {
    setTimeout(() => {
      isClearing.value = false;
    }, 500);
  }
}

// Handle clear - clear prompts from backend
async function handleClear() {
  isClearing.value = true;
  try {
    emit("clearBackendPrompts");
  } finally {
    setTimeout(() => {
      isClearing.value = false;
    }, 500);
  }
}

// Handle export - export annotations with optional images
async function handleExport() {
  isExporting.value = true;
  try {
    emit("export");
  } finally {
    setTimeout(() => {
      isExporting.value = false;
    }, 1000);
  }
}

// Watch for tool changes in parent (if needed)
watch(selectedTool, (newTool) => {
  emit("setTool", newTool);
});

// Watch for annotations count changes to cancel drawing mode
watch(
  () => annotationsStore.totalAnnotations,
  (newCount, oldCount) => {
    // If a new annotation was added (count increased) while drawing, cancel drawing mode
    if (
      oldCount !== undefined &&
      newCount > oldCount &&
      isDrawingAnnotation.value
    ) {
      isDrawingAnnotation.value = false;
      drawingPoints.value = [];
    }
  },
);

// Expose annotationEditMode for parent components
defineExpose({
  annotationEditMode,
  selectedMode,
  setPromptText,
  objectId,
});
</script>
