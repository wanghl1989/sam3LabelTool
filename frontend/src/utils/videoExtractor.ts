/**
 * Video frame extraction utility for frontend
 */

export interface ExtractedFrame {
  index: number;
  image: string; // base64 encoded JPEG
}

export interface ExtractionResult {
  frames: ExtractedFrame[];
  totalFrames: number;
  stride: number;
  videoInfo: {
    width: number;
    height: number;
    duration: number;
    fps?: number;
  };
}
export function getVideoFPS(file: File): Promise<number> {
  return new Promise((resolve, reject) => {
    if (!file.type.startsWith("video/")) {
      return reject(
        new Error(
          "传入的文件不是视频文件，请选择合法的视频格式（如 mp4、webm 等）",
        ),
      );
    }

    const video: HTMLVideoElement = document.createElement("video");
    video.style.display = "none";
    video.preload = "metadata";
    document.body.appendChild(video);

    const cleanUp = () => {
      document.body.removeChild(video);
      URL.revokeObjectURL(video.src);
    };

    try {
      const videoUrl: string = URL.createObjectURL(file);
      video.src = videoUrl;

      const onLoadedMetadata = () => {
        video.removeEventListener("loadedmetadata", onLoadedMetadata);
        video.removeEventListener("error", onError);

        const canvas: HTMLCanvasElement = document.createElement("canvas");
        const ctx: CanvasRenderingContext2D | null = canvas.getContext("2d");

        if (!ctx) {
          cleanUp();
          return reject(new Error("Error when create canvas context"));
        }

        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;

        calculateFPS(video, ctx)
          .then((fps) => {
            cleanUp();
            resolve(fps);
          })
          .catch((err) => {
            cleanUp();
            reject(err);
          });
      };

      const onError = () => {
        video.removeEventListener("loadedmetadata", onLoadedMetadata);
        video.removeEventListener("error", onError);
        cleanUp();
        reject(new Error("Video metadata load failed."));
      };

      video.addEventListener("loadedmetadata", onLoadedMetadata);
      video.addEventListener("error", onError);
    } catch (unexpectedError) {
      cleanUp();
      reject(
        new Error(
          `Error when calculate video fps：${(unexpectedError as Error).message}`,
        ),
      );
    }
  });
}

function calculateFPS(
  video: HTMLVideoElement,
  ctx: CanvasRenderingContext2D,
): Promise<number> {
  return new Promise<number>((resolve) => {
    let frameCount: number = 0;
    let startTime: number | null = null;
    const duration: number = 1000;

    video.play().catch((err) => {
      console.warn(
        "视频自动播放失败（浏览器策略限制），但不影响 FPS 计算",
        err,
      );
    });

    const renderFrame = (timestamp: number) => {
      if (!startTime) {
        startTime = timestamp;
      }

      ctx.drawImage(video, 0, 0);
      frameCount++;

      const elapsed: number = timestamp - startTime;

      if (elapsed >= duration) {
        const fps: number = (frameCount * 1000) / elapsed;
        video.pause();
        resolve(fps);
      } else {
        requestAnimationFrame(renderFrame);
      }
    };

    // 启动帧统计
    requestAnimationFrame(renderFrame);
  });
}

export async function extractFramesFromVideo(
  file: File,
  stride: number = 1,
  onProgress?: (current: number, total: number) => void,
): Promise<ExtractionResult> {
  return new Promise((resolve, reject) => {
    const video = document.createElement("video");
    video.preload = "metadata";

    video.onloadedmetadata = async () => {
      const width = video.videoWidth;
      const height = video.videoHeight;
      const duration = video.duration;
      const fps = 30; // Estimate, will be calculated more precisely below

      // Calculate total frames based on fps
      video.currentTime = 0;

      // Create canvas for frame extraction
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");

      if (!ctx) {
        reject(new Error("Failed to get canvas context"));
        return;
      }

      const frames: ExtractedFrame[] = [];
      const totalFramesToExtract = Math.floor((duration * fps) / stride);

      // Extract frames
      let currentTime = 0;
      const timeStep = stride / fps;

      const extractNextFrame = async () => {
        if (currentTime >= duration) {
          // Done extracting
          resolve({
            frames,
            totalFrames: frames.length,
            stride,
            videoInfo: {
              width,
              height,
              duration,
              fps,
            },
          });
          return;
        }

        video.currentTime = currentTime;
      };

      video.onseeked = () => {
        // Draw current frame to canvas
        ctx.drawImage(video, 0, 0, width, height);

        // Convert to base64 JPEG
        const imageData = canvas.toDataURL("image/jpeg", 0.85);

        // Remove the data URL prefix to get just the base64 data
        const base64Data = imageData.split(",")[1];

        frames.push({
          index: Math.floor(currentTime * fps),
          image: base64Data!,
        });

        // Notify progress
        if (onProgress) {
          onProgress(frames.length, totalFramesToExtract);
        }

        // Move to next frame
        currentTime += timeStep;

        // Use setTimeout to avoid blocking the UI
        setTimeout(extractNextFrame, 0);
      };

      video.onerror = () => {
        reject(new Error("Failed to load video"));
      };

      // Start extraction
      extractNextFrame();
    };

    video.onerror = () => {
      reject(new Error("Failed to load video metadata"));
    };

    // Set video source to trigger loading
    video.src = URL.createObjectURL(file);
  });
}

/**
 * Simple version that extracts frames at regular intervals
 * This is more reliable but less precise
 */
export async function extractFramesSimple(
  file: File,
  stride: number = 1,
  maxFrames: number = 100,
  onProgress?: (current: number, total: number) => void,
  startTime: number = 0,
  endTime?: number,
): Promise<ExtractionResult> {
  return new Promise((resolve, reject) => {
    const video = document.createElement("video");
    video.preload = "metadata";

    video.onloadedmetadata = async () => {
      const width = video.videoWidth;
      const height = video.videoHeight;
      const duration =
        endTime !== undefined
          ? Math.min(endTime, video.duration)
          : video.duration;
      const actualStartTime = Math.min(startTime, duration);

      // Estimate fps (most videos are 24, 30, or 60 fps)
      const fps = 30;
      const effectiveDuration = duration - actualStartTime;

      // Calculate total frames in the time range
      const estimatedTotalFrames = Math.floor(effectiveDuration * fps);

      // Calculate how many frames we'll actually extract
      const framesToExtract = Math.min(
        Math.floor(estimatedTotalFrames / stride),
        maxFrames,
      );

      // Create canvas
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");

      if (!ctx) {
        reject(new Error("Failed to get canvas context"));
        return;
      }

      const frames: ExtractedFrame[] = [];

      // Extract frames at regular time intervals within the specified range
      const timeInterval = effectiveDuration / framesToExtract;

      let currentIndex = 0;

      const extractFrame = () => {
        if (currentIndex >= framesToExtract) {
          // Clean up
          URL.revokeObjectURL(video.src);
          resolve({
            frames,
            totalFrames: frames.length,
            stride,
            videoInfo: {
              width,
              height,
              duration: video.duration,
              fps,
            },
          });
          return;
        }

        // Calculate current time within the specified range
        const currentTime = actualStartTime + currentIndex * timeInterval;
        video.currentTime = currentTime;
      };

      video.onseeked = () => {
        // Draw frame
        ctx.drawImage(video, 0, 0, width, height);

        // Convert to base64
        const imageData = canvas.toDataURL("image/jpeg", 0.85);
        const base64Data = imageData.split(",")[1];

        frames.push({
          index: actualStartTime * fps + currentIndex * stride,
          image: base64Data!,
        });

        // Notify progress
        if (onProgress) {
          onProgress(frames.length, framesToExtract);
        }

        currentIndex++;
        setTimeout(extractFrame, 10); // Small delay to avoid blocking
      };

      video.onerror = () => {
        URL.revokeObjectURL(video.src);
        reject(new Error("Failed to seek in video"));
      };

      // Start extraction
      extractFrame();
    };

    video.onerror = () => {
      reject(new Error("Failed to load video metadata"));
    };

    video.src = URL.createObjectURL(file);
  });
}

/**
 * Extract specific frames by frame ID
 */
export async function extractSpecificFrames(
  file: File,
  frameIds: number[],
  fps: number = 30,
  onProgress?: (current: number, total: number) => void,
): Promise<ExtractionResult> {
  return new Promise((resolve, reject) => {
    const video = document.createElement("video");
    video.preload = "metadata";

    video.onloadedmetadata = async () => {
      const width = video.videoWidth;
      const height = video.videoHeight;
      const duration = video.duration;
      video.currentTime = 0;

      // Create canvas
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");

      if (!ctx) {
        reject(new Error("Failed to get canvas context"));
        return;
      }

      const frames: ExtractedFrame[] = [];
      const totalFramesNumber = video.duration * fps;
      const sortedTimes = frameIds
        .filter((x) => x <= totalFramesNumber)
        .map((f) => {
          return f / fps;
        });

      let currentIndex = 0;

      const extractFrame = async () => {
        if (
          currentIndex >= sortedTimes.length ||
          sortedTimes[currentIndex]! > video.duration
        ) {
          // Done extracting
          URL.revokeObjectURL(video.src);
          resolve({
            frames,
            totalFrames: frames.length,
            stride: 1,
            videoInfo: {
              width,
              height,
              duration,
              fps,
            },
          });
          return;
        }

        video.currentTime = sortedTimes[currentIndex] as number;
      };

      video.onseeked = () => {
        // Draw frame
        ctx.drawImage(video, 0, 0, width, height);

        // Convert to base64
        const imageData = canvas.toDataURL("image/jpeg", 0.85);
        const base64Data = imageData.split(",")[1];

        frames.push({
          index: frameIds[currentIndex]!,
          image: base64Data!,
        });

        // Notify progress
        if (onProgress) {
          onProgress(currentIndex, frameIds.length);
        }

        currentIndex++;
        setTimeout(extractFrame, 10); // Small delay to avoid blocking
      };

      video.onerror = () => {
        URL.revokeObjectURL(video.src);
        reject(new Error("Failed to seek in video"));
      };
      extractFrame();
    };

    video.onerror = () => {
      reject(new Error("Failed to load video metadata"));
    };

    video.src = URL.createObjectURL(file);
  });
}
