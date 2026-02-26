/** API request and response types for SAM3 Label Tool */

// Common types
export type PromptType = "text" | "point" | "box";
export type PropagationDirection = "forward" | "backward" | "both";
export type AnnotationMode = "video" | "tracking";

// Coordinate types
export interface Point {
  x: number;
  y: number;
}

export interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface RelativePoint {
  x: number; // 0-1 range
  y: number; // 0-1 range
}

export interface RelativeBox {
  x: number; // 0-1 range
  y: number; // 0-1 range
  width: number; // 0-1 range
  height: number; // 0-1 range
}

// Annotation types
export interface AnnotationObject {
  obj_id: number;
  score: number;
  bbox: [number, number, number, number]; // [x, y, w, h]
  mask?: string; // Base64 encoded RLE (optional, for backward compatibility)
  segment?: number[]; // [x0, y0, x1, y1, ...] polygon points (optional)
}

export interface FrameAnnotation {
  frame_index: number;
  objects: AnnotationObject[];
}

// Video types
export interface VideoInfo {
  num_frames: number;
  width: number;
  height: number;
  fps?: number;
}

// Session types
export interface SessionInfo {
  session_id: string;
  mode: AnnotationMode;
  video_info: VideoInfo;
  created_at: string;
}

// API Request types
export interface TextPromptRequest {
  session_id: string;
  text: string;
  frame_index: number;
}

export interface PointPromptRequest {
  session_id: string;
  points: RelativePoint[];
  labels: number[]; // 1=positive, 0=negative
  frame_index: number;
  obj_id: number;
}

export interface BoxPromptRequest {
  session_id: string;
  boxes: RelativeBox[];
  frame_index: number;
  obj_id: number;
}

export interface PropagateRequest {
  session_id: string;
  start_frame: number;
  end_frame?: number;
  direction: PropagationDirection;
}

export interface ClearSessionRequest {
  session_id: string;
}

export interface UpdateAnnotationRequest {
  session_id: string;
  frame_index: number;
  obj_id: number;
  mask_data: string;
  bbox: [number, number, number, number];
}

// API Response types
export interface PropagationResult {
  frame_index: number;
  annotations: FrameAnnotation;
  completed: boolean;
}

export interface ExportResponse {
  format: string;
  data: string;
  num_frames: number;
  num_objects: number;
}

// Frame data
export interface FrameData {
  index: number;
  image: string; // Base64 encoded
  format?: string;
  height?: number;
  width?: number;
  name?: string; // Original file name (for image mode)
  annotations?: FrameAnnotation;
}

// Extracted frames response
export interface ExtractedFrames {
  frames: FrameData[];
  total_frames: number;
  stride: number;
  video_info: VideoInfo;
}

// Error types
export interface ApiError {
  error: string;
  detail?: string;
}

// Progress types
export interface PropagationProgress {
  current_frame: number;
  total_frames: number;
  percent: number;
  status: "running" | "completed" | "error";
  error?: string;
}

// UI State types
export interface PromptState {
  text: string;
  points: Map<number, RelativePoint[]>; // obj_id -> points
  pointLabels: Map<number, number[]>; // obj_id -> labels
  boxes: Map<number, RelativeBox[]>; // obj_id -> boxes
}

export interface ViewportState {
  scale: number;
  offsetX: number;
  offsetY: number;
}

// Track/Video API types
export interface TrackVideoAnnotationObject {
  obj_id: number;
  score: number;
  bbox: [number, number, number, number]; // [x, y, w, h] in absolute pixels
  contour: [number, number][]; // Contour points in relative (0-1) coordinates
}

export interface TrackVideoFrameAnnotation {
  frame_index: number;
  objects: TrackVideoAnnotationObject[];
  session_id?: string; // Session ID returned by the API
}

export interface InferenceRequest {
  session_id?: string;
  frame_index: number;
  text?: string; // Text prompt (video mode only)
  points?: [number, number][]; // [x, y] points in relative (0-1) coordinates
  point_labels?: number[]; // 1=positive, 0=negative
  boxes?: [number, number, number, number][]; // [x, y, w, h] boxes in relative (0-1) coordinates
  obj_id?: number; // Object ID (track mode, required for point/box prompts)
  frames: string[]; // Array of base64 encoded JPEG images
}

export interface TrackPropagateRequest {
  session_id: string;
  start_frame: number;
}

export interface TrackPropagateResult {
  frame_index: number;
  objects: TrackVideoAnnotationObject[];
  completed: boolean;
  error?: string;
}

export interface VideoPropagateRequest {
  session_id: string;
  start_frame: number;
}

export interface VideoPropagateResult {
  frame_index: number;
  objects: TrackVideoAnnotationObject[];
  completed: boolean;
  error?: string;
}

export interface ClearInferenceRequest {
  session_id: string;
}

export interface RemoveObjectRequest {
  session_id: string;
  obj_id: number;
}

export interface TrackSessionInfo {
  session_id: string;
  mode: "track" | "video";
  frames: number;
  width: number;
  height: number;
}

export interface SessionsResponse {
  sessions: TrackSessionInfo[];
}

export interface ClearInferenceResponse {
  status: string;
  session_id: string;
}

export interface ResponseErrorObj {
  detail: string;
}
