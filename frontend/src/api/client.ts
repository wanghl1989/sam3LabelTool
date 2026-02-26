/**
 * API client for SAM3 Label Tool Backend
 */

import { toast } from "vue-sonner";
import axios, {
  type AxiosInstance,
  type AxiosResponse,
  type AxiosError,
} from "axios";
import type {
  InferenceRequest,
  TrackVideoFrameAnnotation,
  TrackPropagateRequest,
  TrackPropagateResult,
  ClearInferenceRequest,
  ClearInferenceResponse,
  VideoPropagateRequest,
  VideoPropagateResult,
  ResponseErrorObj,
  RemoveObjectRequest,
} from "./types";

const API_BASE_URL = import.meta.env.VITE_API_URL || "/api";

export class SAM3ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 300000, // 5 minutes for long-running operations
    });

    // Response interceptor - only log errors
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError<ResponseErrorObj>) => {
        // Only log errors, suppress for production
        if (import.meta.env.DEV) {
          console.error(
            "[API] Response error:",
            error.response?.data || error.message,
          );
        }
        const errorMsg = error.response?.data.detail || "unknown error";
        toast.error(`Inference failed: ${errorMsg}`);
        return Promise.reject(errorMsg);
      },
    );
  }

  // ========== Track Mode API Methods ==========

  /**
   * Run inference on a frame with prompts (track mode)
   */
  async runInference(
    request: InferenceRequest,
  ): Promise<TrackVideoFrameAnnotation> {
    const response = await this.client.post<TrackVideoFrameAnnotation>(
      "/track/inference",
      request,
    );
    // Extract session_id from response headers if available
    const sessionId =
      response.headers["x-session-id"] || response.data.session_id;
    if (sessionId) {
      response.data.session_id = sessionId;
    }
    return response.data;
  }

  /**
   * Propagate annotations to subsequent frames (track mode, streaming)
   */
  async *propagateTrackVideo(
    request: TrackPropagateRequest,
  ): AsyncGenerator<TrackPropagateResult> {
    const response = await fetch(`${API_BASE_URL}/track/propagate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) {
      throw new Error("No response body");
    }

    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // Process JSON lines (not SSE format - plain JSON lines)
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (line.trim()) {
          try {
            const result: TrackPropagateResult = JSON.parse(line);
            yield result;
          } catch {
            // Silently skip invalid JSON lines
          }
        }
      }
    }
  }

  /**
   * Clear inference state (track mode)
   */
  async clearInference(
    request: ClearInferenceRequest,
  ): Promise<ClearInferenceResponse> {
    const response = await this.client.post<ClearInferenceResponse>(
      "/track/clear",
      request,
    );
    return response.data;
  }

  // ========== Video Mode API Methods ==========

  /**
   * Run inference on a frame with text prompt (video mode)
   */
  async runVideoInference(
    request: InferenceRequest,
  ): Promise<TrackVideoFrameAnnotation> {
    const response = await this.client.post<TrackVideoFrameAnnotation>(
      "/video/inference",
      request,
    );

    // Extract session_id from response headers if available
    const sessionId =
      response.headers["x-session-id"] || response.data.session_id;
    if (sessionId) {
      (response.data as any).session_id = sessionId;
    }
    return response.data;
  }

  /**
   * Propagate annotations to subsequent frames (video mode, streaming)
   */
  async *propagateVideo(
    request: VideoPropagateRequest,
  ): AsyncGenerator<VideoPropagateResult> {
    const response = await fetch(`${API_BASE_URL}/video/propagate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) {
      throw new Error("No response body");
    }

    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // Process JSON lines
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (line.trim()) {
          try {
            const result: VideoPropagateResult = JSON.parse(line);
            yield result;
          } catch {
            // Silently skip invalid JSON lines
          }
        }
      }
    }
  }

  /**
   * Clear inference state (video mode)
   */
  async clearVideoInference(
    request: ClearInferenceRequest,
  ): Promise<ClearInferenceResponse> {
    const response = await this.client.post<ClearInferenceResponse>(
      "/video/clear",
      request,
    );
    return response.data;
  }

  async resetVideoInference(
    request: ClearInferenceRequest,
  ): Promise<ClearInferenceResponse> {
    const response = await this.client.post<ClearInferenceResponse>(
      "/video/reset",
      request,
    );
    return response.data;
  }

  async *removeVideoObject(
    request: RemoveObjectRequest,
  ): AsyncGenerator<VideoPropagateResult> {
    const response = await fetch(`${API_BASE_URL}/video/remove`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) {
      throw new Error("No response body");
    }

    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // Process JSON lines
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (line.trim()) {
          try {
            const result: VideoPropagateResult = JSON.parse(line);
            yield result;
          } catch {
            // Silently skip invalid JSON lines
          }
        }
      }
    }
  }

  /**
   * Health check
   */
  async healthCheck(): Promise<{ status: string }> {
    const response = await this.client.get("/health");
    return response.data;
  }
}

// Export singleton instance
export const apiClient = new SAM3ApiClient();
