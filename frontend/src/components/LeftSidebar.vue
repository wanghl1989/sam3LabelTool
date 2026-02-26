<template>
  <div class="flex h-full flex-col border-r border-gray-700 bg-gray-800">
    <!-- Header -->
    <div class="border-b border-gray-700 p-4">
      <h2 class="text-lg font-semibold text-white">Media Controls</h2>
    </div>

    <!-- Upload Section -->
    <div class="p-4 space-y-3">
      <!-- Video Upload Button -->
      <button
        :disabled="isExtracting || hasImages"
        class="w-full rounded-lg bg-primary-600 px-4 py-3 text-sm font-medium text-white hover:bg-primary-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-colors"
        @click="triggerVideoInput"
      >
        <svg
          class="mx-auto h-6 w-6"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
          />
        </svg>
        <span class="mt-2 block">Upload Video</span>
      </button>
      <input
        ref="videoInputRef"
        type="file"
        accept="video/*"
        class="sr-only"
        :disabled="isExtracting || hasImages"
        @change="handleVideoSelect"
      />
    </div>

    <!-- Selected File Info -->
    <div v-if="selectedFile" class="px-4 pb-4">
      <div class="rounded-lg bg-gray-700 p-3">
        <p class="mb-1 text-sm font-medium text-gray-300">Selected File:</p>
        <p class="text-sm text-gray-400 truncate">{{ selectedFile.name }}</p>
        <p class="text-xs text-gray-500">
          {{ formatFileSize(selectedFile.size) }}
        </p>
      </div>
    </div>

    <!-- Stride Input -->
    <div class="px-4 pb-4">
      <label class="mb-2 block text-sm font-medium text-gray-300">
        Frame Stride
        <span class="text-xs text-gray-500">(~{{ videoFps }} fps)</span>
      </label>
      <input
        :value="stride"
        :disabled="isExtracting"
        @input="
          (e) => updateStride(Number((e.target as HTMLInputElement).value))
        "
        type="number"
        min="1"
        max="100"
        class="w-full rounded-md border border-gray-600 bg-gray-700 px-3 py-2 text-white placeholder-gray-400 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 disabled:bg-gray-800 disabled:cursor-not-allowed"
        placeholder="Enter stride (1-100)"
      />
      <p class="mt-2 text-xs text-gray-500">
        Extract every {{ stride || 1 }} frame(s)
      </p>
    </div>
    <div class="px-4 pb-4">
      <label class="mb-2 block text-sm font-medium text-gray-300">
        Time from {{ Math.round(timeRange[0]) }}s to
        {{ Math.round(timeRange[1]) }}s
        <span v-if="videoDuration > 0" class="text-xs text-gray-500"
          >(Total: {{ Math.round(videoDuration) }}s)</span
        >
      </label>
      <Slider
        class="relative flex h-10 w-full touch-none select-none items-center"
        :disabled="isExtracting || videoDuration === 0"
        v-model="timeRange"
        :min="0"
        :max="videoDuration || 100"
        :step="1"
      />
    </div>

    <!-- Extract Frames Button -->
    <div class="px-4 pb-4">
      <button
        :disabled="!selectedFile || !stride || stride < 1 || isExtracting"
        class="w-full rounded-lg bg-green-600 px-4 py-3 text-sm font-medium text-white hover:bg-green-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-colors"
        @click="handleExtractFrames"
      >
        <svg
          v-if="!isExtracting"
          class="mx-auto h-6 w-6"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
          />
        </svg>
        <span class="mt-2 block">{{
          isExtracting ? "Extracting..." : "Extract Frames"
        }}</span>
      </button>
    </div>

    <!-- Image Upload Section -->
    <div class="px-4 pb-4">
      <button
        :disabled="isExtracting || hasVideo"
        class="w-full rounded-lg bg-blue-600 px-4 py-3 text-sm font-medium text-white hover:bg-blue-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-colors"
        @click="triggerImageInput"
      >
        <svg
          class="mx-auto h-6 w-6"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
          />
        </svg>
        <span class="mt-2 block">Upload Images</span>
      </button>
      <input
        ref="imageInputRef"
        type="file"
        accept="image/*"
        multiple
        class="sr-only"
        :disabled="isExtracting || hasVideo"
        @change="handleImageSelect"
      />
    </div>

    <!-- Selected Images List -->
    <div v-if="selectedImages.length > 0" class="px-4 pb-4">
      <div class="rounded-lg bg-gray-700 p-3">
        <div class="mb-2 flex items-center justify-between">
          <p class="text-sm font-medium text-gray-300">
            Uploaded Images: {{ selectedImages.length }}
          </p>
          <button
            @click="clearImages"
            class="text-xs text-red-400 hover:text-red-300 transition-colors"
          >
            Clear
          </button>
        </div>
        <div class="max-h-40 space-y-1 overflow-y-auto">
          <div
            v-for="(img, idx) in selectedImages"
            :key="idx"
            class="flex items-center justify-between text-xs"
          >
            <span class="text-gray-400 truncate flex-1">{{
              img.originalName
            }}</span>
            <span v-if="img.parsedIndex !== null" class="ml-2 text-gray-500"
              >#{{ img.parsedIndex }}</span
            >
          </div>
        </div>
        <!-- Load Images Button -->
      </div>
    </div>

    <!-- Spacer -->
    <div class="flex-1"></div>

    <!-- Import Annotation Button -->
    <div class="px-4 pb-4">
      <button
        :disabled="!hasVideo && !hasImages"
        class="w-full rounded-lg bg-purple-600 px-4 py-3 text-sm font-medium text-white hover:bg-purple-700 disabled:bg-gray-600 disabled:text-gray-400 disabled:cursor-not-allowed transition-colors"
        @click="triggerAnnotationInput"
      >
        <svg
          class="mx-auto h-6 w-6"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"
          />
        </svg>
        <span class="mt-2 block">Import Annotation</span>
      </button>
      <input
        ref="annotationInputRef"
        type="file"
        accept=".json"
        class="sr-only"
        :disabled="!hasVideo && !hasImages"
        @change="handleAnnotationSelect"
      />
    </div>

    <!-- Status -->
    <div class="border-t border-gray-700 p-4">
      <div class="text-center">
        <p class="text-sm text-gray-400">
          {{ statusText }}
        </p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Slider } from "@/components/ui/slider";
import { computed, ref } from "vue";
import { toast } from "vue-sonner";

const emit = defineEmits<{
  fileSelected: [file: File, duration: number];
  extractFrames: [
    file: File,
    stride: number,
    startTime: number,
    endTime: number,
  ];
  imagesSelected: [files: File[]];
  importAnnotation: [
    file: File,
    videoName: string | null,
    imageNames: string[],
  ];
}>();

const videoInputRef = ref<HTMLInputElement | null>(null);
const imageInputRef = ref<HTMLInputElement | null>(null);
const annotationInputRef = ref<HTMLInputElement | null>(null);
const selectedFile = ref<File | null>(null);
const selectedImages = ref<
  Array<{ file: File; originalName: string; parsedIndex: number | null }>
>([]);
const stride = ref<number>(1);
const videoDuration = ref<number>(0);
const videoFps = ref<number>(30); // Default to 30 fps
const timeRange = ref<[number, number]>([0, 2]);

const isExtracting = ref(false);

// Computed properties for mutual exclusion
const hasVideo = computed(() => selectedFile.value !== null);
const hasImages = computed(() => selectedImages.value.length > 0);

// Ensure stride is never null or 0
function updateStride(value: number | null) {
  stride.value = value && value >= 1 ? value : 1;
}

const statusText = computed(() => {
  if (isExtracting.value) return "Processing...";
  if (selectedImages.value.length > 0)
    return `${selectedImages.value.length} image(s) selected`;
  if (selectedFile.value) return "Ready to extract frames";
  return "No media selected";
});

function triggerVideoInput() {
  videoInputRef.value?.click();
}

function triggerImageInput() {
  imageInputRef.value?.click();
}

function triggerAnnotationInput() {
  annotationInputRef.value?.click();
}

async function handleAnnotationSelect(event: Event) {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0];
  if (file) {
    // Get video name from selected file (if video) or null (if images)
    const videoName = selectedFile.value?.name || null;
    const imageNames = selectedImages.value.map((f) => f.originalName);
    emit("importAnnotation", file, videoName, imageNames);
  }
  // Reset input so same file can be selected again
  target.value = "";
}

async function handleVideoSelect(event: Event) {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0];
  if (file) {
    selectedFile.value = file;
    // Clear images when video is selected
    selectedImages.value = [];

    // Get video duration
    const duration = await getVideoDuration(file);
    videoDuration.value = duration;

    // Set initial time range to first 2 seconds or full duration if shorter
    const endTime = Math.min(2, Math.floor(duration));
    timeRange.value = [0, endTime];

    emit("fileSelected", file, duration);
  }
}

/**
 * Parse index from filename using pattern .*_{index}
 */
function parseIndexFromFilename(filename: string): number | null {
  const match = filename.match(/_(\d+)\.[a-zA-Z]{3,4}$/);
  if (match && match[1]) {
    return parseInt(match[1], 10);
  }
  return null;
}

/**
 * Sort files by parsed index or alphabetically
 */
function sortFiles(
  files: File[],
): Array<{ file: File; originalName: string; parsedIndex: number | null }> {
  const withIndex: Array<{
    file: File;
    originalName: string;
    parsedIndex: number;
    sortOrder: number;
  }> = [];
  const withoutIndex: Array<{
    file: File;
    originalName: string;
    parsedIndex: null;
    sortOrder: number;
  }> = [];

  for (let i = 0; i < files.length; i++) {
    const file = files[i] as File;
    const parsedIndex = parseIndexFromFilename(file.name);
    if (parsedIndex !== null) {
      withIndex.push({
        file,
        originalName: file.name,
        parsedIndex,
        sortOrder: i,
      });
    } else {
      withoutIndex.push({
        file,
        originalName: file.name,
        parsedIndex: null,
        sortOrder: i,
      });
    }
  }

  // Sort with index by parsed index
  withIndex.sort((a, b) => a.parsedIndex - b.parsedIndex);

  // Sort without index alphabetically
  withoutIndex.sort((a, b) => a.originalName.localeCompare(b.originalName));

  return [...withIndex, ...withoutIndex];
}

async function handleImageSelect(event: Event) {
  const target = event.target as HTMLInputElement;
  const files = target.files;
  if (files && files.length > 0) {
    // Convert FileList to array
    const fileArray = Array.from(files);

    // Sort files
    selectedImages.value = sortFiles(fileArray);

    // Clear video selection when images are selected
    selectedFile.value = null;
    videoDuration.value = 0;

    // Emit event
    emit("imagesSelected", fileArray);
  }

  // Reset input so same files can be selected again
  target.value = "";
}

function clearImages() {
  selectedImages.value = [];
  if (imageInputRef.value) {
    imageInputRef.value.value = "";
  }
}

/**
 * Get the duration of a video file
 * Note: FPS cannot be reliably detected in browsers, so we use a default of 30
 */
async function getVideoDuration(file: File): Promise<number> {
  return new Promise((resolve, reject) => {
    const video = document.createElement("video");
    video.preload = "metadata";

    video.onloadedmetadata = () => {
      const duration = video.duration;
      // Set default FPS since browsers don't provide reliable FPS information
      videoFps.value = 30;
      URL.revokeObjectURL(video.src);
      resolve(duration);
    };

    video.onerror = () => {
      URL.revokeObjectURL(video.src);
      reject(new Error("Failed to load video metadata"));
    };

    video.src = URL.createObjectURL(file);
  });
}

async function handleExtractFrames() {
  if (!selectedFile.value || !stride.value) return;

  isExtracting.value = true;
  try {
    emit(
      "extractFrames",
      selectedFile.value,
      stride.value,
      timeRange.value[0],
      timeRange.value[1],
    );
  } catch (e: unknown) {
    const errorMsg = e instanceof Error ? e.message : "Extraction error";
    toast.error(errorMsg);
    isExtracting.value = false;
  }
}

function formatFileSize(bytes: number): string {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + " " + sizes[i];
}

// Allow parent to reset extracting state
function setExtracting(value: boolean) {
  isExtracting.value = value;
}

defineExpose({
  setExtracting,
});
</script>
