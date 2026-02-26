# SAM3 Video Labeling Tool - Backend API Documentation

## Base URL
```
http://localhost:8000
```

## Authentication
Currently no authentication required.

---

## Track Mode API (`/api/track/`)

### 1. Run Inference on a Frame

Initialize inference state and run segmentation on a frame with prompts.

**Endpoint:** `POST /api/track/inference`

**Request Body:**
```json
{
  "mode": "track",
  "frame_index": 0,
  "image_data": "base64_encoded_jpeg",
  "points": [[0.5, 0.5]],
  "point_labels": [1],
  "boxes": [[0.1, 0.1, 0.3, 0.3]],
  "obj_id": 1
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `mode` | string | Yes | Must be "track" |
| `frame_index` | int | Yes | Frame index |
| `image_data` | string | Yes | Base64 encoded JPEG image |
| `points` | array | No | Array of [x, y] points in relative (0-1) coords |
| `point_labels` | array | No | Array of labels: 1=positive, 0=negative |
| `boxes` | array | No | Array of [x, y, w, h] boxes in relative coords |
| `obj_id` | int | No | Object ID (default: 1) |

**Note:** Either `points` + `point_labels` OR `boxes` must be provided.

**Response:** `200 OK`
```json
{
  "frame_index": 0,
  "objects": [
    {
      "obj_id": 1,
      "score": 0.95,
      "bbox": [100.0, 150.0, 200.0, 180.0],
      "contour": [
        [0.15, 0.31],
        [0.16, 0.32]
      ]
    }
  ],
  "session_id": "uuid-string"
}
```

---

### 2. Propagate Annotations to Subsequent Frames

Propagate the annotations from the initial frame to subsequent frames.

**Endpoint:** `POST /api/track/propagate`

**Request Body:**
```json
{
  "session_id": "uuid-from-inference",
  "start_frame": 0,
  "max_frames": 100
}
```

**Response:** `200 OK` (Streaming)

Returns a stream of JSON lines, one per frame:

```
{"frame_index": 0, "objects": [...], "completed": false}
{"frame_index": 1, "objects": [...], "completed": false}
{"frame_index": 2, "objects": [...], "completed": false}
...
{"frame_index": -1, "objects": [], "completed": true}
```

---

### 3. Clear Inference State

Clear the inference state and free GPU memory.

**Endpoint:** `POST /api/track/clear`

**Request Body:**
```json
{
  "session_id": "uuid"
}
```

**Response:** `200 OK`
```json
{
  "status": "cleared",
  "session_id": "uuid"
}
```

---

## Video Mode API (`/api/video/`)

### 1. Run Inference on a Frame

Initialize inference state and run segmentation on a frame with prompts.

**Endpoint:** `POST /api/video/inference`

**Request Body:**
```json
{
  "mode": "video",
  "frame_index": 0,
  "image_data": "base64_encoded_jpeg",
  "text": "person",
  "points": [[0.5, 0.5]],
  "point_labels": [1],
  "boxes": [[0.1, 0.1, 0.3, 0.3]]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `mode` | string | Yes | Must be "video" |
| `frame_index` | int | Yes | Frame index |
| `image_data` | string | Yes | Base64 encoded JPEG image |
| `text` | string | No | Text prompt for video mode |
| `points` | array | No | Array of [x, y] points |
| `point_labels` | array | No | Array of labels |
| `boxes` | array | No | Array of boxes |

**Note:** Video mode with individual frames is not yet fully implemented.

---

### 2. Propagate Annotations to Subsequent Frames

**Endpoint:** `POST /api/video/propagate`

**Request Body:**
```json
{
  "session_id": "uuid-from-inference",
  "start_frame": 0,
  "max_frames": 100
}
```

**Note:** Video mode propagation is not yet fully implemented.

---

### 3. Clear Inference State

**Endpoint:** `POST /api/video/clear`

**Request Body:**
```json
{
  "session_id": "uuid"
}
```

**Note:** Video mode is not yet fully implemented.

---

## Data Structures

### AnnotationObject
```typescript
interface AnnotationObject {
  obj_id: number;           // Unique object identifier
  score: number;            // Confidence score (0-1)
  bbox: [number, number, number, number];  // [x, y, w, h] in pixels
  contour: [number, number][];             // Contour points (relative 0-1)
}
```

### FrameAnnotation
```typescript
interface FrameAnnotation {
  frame_index: number;
  objects: AnnotationObject[];
}
```

---

## Coordinate Systems

- **Input Coordinates (points, boxes):** Relative (0-1)
  - Point: [x, y] where x, y ∈ [0, 1]
  - Box: [x, y, w, h] where all values ∈ [0, 1]
  - Origin: top-left corner

- **Output Coordinates (bbox):** Absolute pixels
  - BBox: [x, y, w, h] in pixels

- **Output Coordinates (contour):** Relative (0-1)
  - Contour: Array of [x, y] points where x, y ∈ [0, 1]

---

## Error Responses

All endpoints may return error responses:

```json
{
  "error": "Error type",
  "detail": "Detailed error message"
}
```

**HTTP Status Codes:**
- `200` - Success
- `400` - Bad Request (invalid input)
- `404` - Not Found (session not found)
- `500` - Internal Server Error
- `501` - Not Implemented

---

## Usage Flow (Track Mode)

```javascript
// 1. Run inference on first frame
const initResponse = await fetch('/api/track/inference', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    mode: 'track',
    frame_index: 0,
    image_data: base64Image,
    points: [[0.5, 0.5]],
    point_labels: [1],
    obj_id: 1
  })
});
const initData = await initResponse.json();
const sessionId = initData.session_id;

// 2. Propagate to subsequent frames
const propagateResponse = await fetch('/api/track/propagate', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    session_id: sessionId,
    start_frame: 0,
    max_frames: 100
  })
});

// 3. Read streaming results
const reader = propagateResponse.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;

  const chunk = decoder.decode(value);
  const lines = chunk.split('\n');

  for (const line of lines) {
    if (!line.trim()) continue;
    const data = JSON.parse(line);

    if (data.completed) break;

    console.log(`Frame ${data.frame_index}:`, data.objects);
  }
}

// 4. Clean up
await fetch('/api/track/clear', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ session_id: sessionId })
});
```

---

## Notes

### Track Mode vs Video Mode

| Feature | Track Mode | Video Mode |
|---------|-----------|------------|
| Predictor | `Sam3TrackerPredictor` | `Sam3VideoPredictor` |
| Use Case | Single object tracking | Multi-object detection |
| Prompts | Points, Boxes | Text, Points, Boxes |
| Implementation Status | ✅ Implemented | ⚠️ Not yet implemented |

### Session IDs

- Each `/inference` call creates a new session
- Session ID is returned in the response body
- Use the session ID for `/propagate` and `/clear`

### GPU Memory

- Always call `/clear` when done to free GPU memory
