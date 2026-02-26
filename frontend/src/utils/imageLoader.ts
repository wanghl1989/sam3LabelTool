/**
 * Image loading utility for frontend
 */

export interface ImageFile {
  file: File;
  index: number; // Parsed index from filename or computed order
  originalName: string;
}

export interface LoadedFrame {
  index: number;
  image: string; // base64 encoded
  width: number;
  height: number;
  name?: string;
}

export interface ImageLoadResult {
  frames: LoadedFrame[];
  totalFrames: number;
  videoInfo: {
    width: number;
    height: number;
    fps?: number;
  };
}

/**
 * Parse index from filename using pattern .*_{index}
 * Returns the index if found, otherwise returns null
 * Examples:
 *   "image_001.jpg" -> 1
 *   "photo_123.png" -> 123
 *   "frame_42.jpeg" -> 42
 *   "no-index.jpg" -> null
 */
function parseIndexFromFilename(filename: string): number | null {
  // Match pattern: anything followed by _{number} before extension
  // Supports both _001 and _1 formats
  const name = filename.split(".")[0] || "";
  const match = name.match(/_(\d+)/);
  if (match && match[1]) {
    return parseInt(match[1], 10);
  }
  return null;
}

/**
 * Sort image files by filename pattern
 * Priority:
 * 1. Files with parsed index (.*_{index}) - sorted by index numerically
 * 2. Files without parsed index - sorted alphabetically by filename
 * Files with index always come before files without index
 */
export function sortImageFiles(files: File[]): ImageFile[] {
  const withIndex: ImageFile[] = [];
  const withoutIndex: ImageFile[] = [];

  for (const file of files) {
    const parsedIndex = parseIndexFromFilename(file.name);
    if (parsedIndex !== null) {
      withIndex.push({
        file,
        index: parsedIndex,
        originalName: file.name,
      });
    } else {
      withoutIndex.push({
        file,
        index: -1,
        originalName: file.name,
      });
    }
  }

  // Sort files with index by their parsed index (ascending)
  withIndex.sort((a, b) => a.index - b.index);

  if (withIndex.length > 0) {
    // Sort files without index alphabetically
    withoutIndex.sort((a, b) => a.originalName.localeCompare(b.originalName));
    const maxIndex = withIndex ? withIndex[withIndex.length - 1]!.index + 1 : 0;
    withoutIndex.map((f, i) => {
      f.index = maxIndex + i;
    });
  }

  // Combine: files with index first, then alphabetical
  const allFiles = [...withIndex, ...withoutIndex];

  // Reassign sequential indices starting from 0
  return allFiles;
}

/**
 * Convert a File to base64 string
 */
function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = reader.result as string;
      // Remove data URL prefix (e.g., "data:image/jpeg;base64,")
      const base64Data = result.split(",")[1] as string;
      resolve(base64Data);
    };
    reader.onerror = () =>
      reject(new Error(`Failed to read file: ${file.name}`));
    reader.readAsDataURL(file);
  });
}

/**
 * Load image dimensions from a base64 string
 */
function getImageDimensions(
  base64: string,
): Promise<{ width: number; height: number }> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      resolve({ width: img.width, height: img.height });
    };
    img.onerror = () =>
      reject(new Error("Failed to load image for dimension detection"));
    img.src = `data:image/jpeg;base64,${base64}`;
  });
}

/**
 * Load multiple images and convert to frame data format
 */
export async function loadImagesAsFrames(
  files: File[],
  onProgress?: (current: number, total: number) => void,
): Promise<ImageLoadResult> {
  // Sort files first
  const sortedFiles = sortImageFiles(files);

  if (sortedFiles.length === 0) {
    return {
      frames: [],
      totalFrames: 0,
      videoInfo: { width: 0, height: 0 },
    };
  }

  const frames: LoadedFrame[] = [];

  // Process each file
  for (let i = 0; i < sortedFiles.length; i++) {
    const imageFile = sortedFiles[i];

    try {
      // Convert to base64
      if (!imageFile) throw Error("file is empty.");
      const base64 = await fileToBase64(imageFile!.file);

      // Get dimensions
      const dimensions = await getImageDimensions(base64);

      frames.push({
        index: imageFile.index,
        image: base64,
        width: dimensions.width,
        height: dimensions.height,
        name: imageFile!.originalName,
      });

      // Notify progress
      if (onProgress) {
        onProgress(i + 1, sortedFiles.length);
      }
    } catch (error) {
      console.error(
        `Failed to load image: ${imageFile!.originalName || "unKonwn"}`,
        error,
      );
      // Continue with next file
    }
  }

  // Use dimensions from first frame as video info
  const firstFrame = frames[0];

  return {
    frames,
    totalFrames: frames.length,
    videoInfo: {
      width: firstFrame?.width || 0,
      height: firstFrame?.height || 0,
    },
  };
}
