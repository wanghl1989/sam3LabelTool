"""
Video Mode API routes for SAM3 Label Tool.

Provides multi-object video annotation using text, point, and box prompts (Sam3VideoPredictor).

Video mode supports:
- Text prompts: Auto-detect and assign object IDs
- Point prompts: Refine existing objects (requires obj_id)
- Box prompts: Refine existing objects (requires obj_id)

Endpoints:
- POST /api/video/inference - Initialize and run inference on a frame
- POST /api/video/propagate - Propagate annotations to subsequent frames
- POST /api/video/clear - Clear inference state
"""

import json
import os
import shutil
import tempfile

import cv2
import numpy as np
import torch
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from loguru import logger
from models.requests import (
    ClearInferenceRequest,
    InferenceRequest,
    PropagateRequest,
    RemoveObjectRequest,
    ResetRequest,
)
from models.responses import FrameAnnotation
from sam3.model.sam3_video_predictor import (
    Sam3VideoPredictorMultiGPU,
)
from sam3.model_builder import build_sam3_video_predictor
from services import session_manager
from services.exception import dict_get_throw, throw_http_exception
from utils.config import get_checkpoint_path
from utils.masks import mask_to_annotation
from utils.process import decode_image

router = APIRouter(prefix="/api/video", tags=["video"])

# Global predictor
_video_predictor: Sam3VideoPredictorMultiGPU | None = None




def get_video_predictor() -> Sam3VideoPredictorMultiGPU:
    """Get or create the video predictor instance."""
    global _video_predictor
    if _video_predictor is None:
        checkpoint_path = get_checkpoint_path()
        if torch.cuda.is_available():
            gpus_to_use = range(torch.cuda.device_count())
        else:
            gpus_to_use = []
        _video_predictor = build_sam3_video_predictor(
            gpus_to_use=gpus_to_use,
            checkpoint_path=str(checkpoint_path) if checkpoint_path else None
        )
    return _video_predictor


def create_temp_path():
    import uuid

    temp_name = str(uuid.uuid4())
    temp_dir = tempfile.mkdtemp(prefix=f"sam3_video_{temp_name}")
    return temp_dir

def process_video_output(outputs):
    objects = []
    if "out_obj_ids" in outputs and "out_binary_masks" in outputs:
        logger.info("Processing video mode response with flat arrays")
        obj_ids = outputs["out_obj_ids"]
        probs = outputs.get("out_probs", [])
        boxes = outputs.get("out_boxes_xywh", [])
        masks = outputs["out_binary_masks"]

        logger.info(f"Found {len(obj_ids)} objects in response")
        logger.info(f"obj_ids type: {type(obj_ids)}, shape: {obj_ids.shape if hasattr(obj_ids, 'shape') else 'N/A'}")
        logger.info(f"masks type: {type(masks)}, shape: {masks.shape if hasattr(masks, 'shape') else 'N/A'}")

        for i in range(len(obj_ids)):
            obj_id = obj_ids[i]
            obj_id_int = int(obj_id)

            if i < len(masks):
                mask = masks[i]
                score = float(probs[i]) if i < len(probs) else 1.0

                if i < len(boxes):
                    bbox = boxes[i].tolist()
                else:
                    rows = np.any(mask, axis=0)
                    cols = np.any(mask, axis=1)
                    if rows.any() and cols.any():
                        x_min, x_max = np.where(rows)[0][[0, -1]]
                        y_min, y_max = np.where(cols)[0][[0, -1]]
                        bbox = [float(x_min), float(y_min), float(x_max - x_min), float(y_max - y_min)]
                    else:
                        bbox = [0.0, 0.0, 0.0, 0.0]

                annotation = mask_to_annotation(mask, obj_id_int, score)
                annotation.bbox = bbox

                logger.info(f"Object {obj_id_int}: contour points = {len(annotation.contour)}, bbox = {annotation.bbox}")
                objects.append(annotation)

    else:
        logger.warning(f"Expected 'out_obj_ids' and 'out_binary_masks' in outputs, got keys: {list(outputs.keys())}")
        # Log more details for debugging
        for key, value in outputs.items():
            if hasattr(value, 'shape'):
                logger.info(f"  {key}: shape={value.shape}, dtype={value.dtype}")
            elif hasattr(value, 'keys'):
                logger.info(f"  {key}: keys={list(value.keys())}")
            else:
                logger.info(f"  {key}: type={type(value)}")
    return objects


@router.post("/inference")
async def run_inference(request: InferenceRequest):
    """
    Run inference on a frame with prompts (video mode).

    Video mode supports:
    - Text prompts: Auto-detect objects and assign unique IDs (initial inference)
    - Point prompts: Refine existing objects (requires obj_id)
    - Box prompts: Refine existing objects (requires obj_id)

    For the first inference on a session, use text prompt to auto-detect objects.
    Then use point/box prompts with obj_id to refine specific objects.

    Returns annotations for the current frame along with a session_id.
    """
    # Decode image

    logger.info(f"Track inference request - session: {request.session_id or 'empty'} ")


    if request.session_id is None and len(request.frames) == 0:
       throw_http_exception(400,"New Inference should uploads images.")


    has_text = request.text is not None and request.text.strip() != ""
    has_boxes = request.boxes is not None and len(request.boxes) > 0
    has_points = request.points is not None and len(request.points) > 0
    if has_points:
        if request.obj_id is None or  request.point_labels is None or len(request.point_labels) != len(request.points):
            throw_http_exception(
                status_code=400,
                detail="Points and points label number should be equal."
            )
    has_text_or_box = has_text or has_boxes

    if has_text_or_box and has_points:
        throw_http_exception(
            status_code=400,
            detail="Text/Box or point can not be provided both."
        )


    if not has_text_or_box and not has_points:
        throw_http_exception(
            status_code=400,
            detail="At least one prompt type (text, points, or boxes) must be provided"
        )


    predictor = get_video_predictor()

    if request.session_id is None:
        if session_manager.is_session_limit_exceeded():
            throw_http_exception(500, "Backend busy.")

        temp_dir = create_temp_path()

        for i, img_bs64 in enumerate(request.frames):
            frame_path = os.path.join(temp_dir, f"{i}.jpg")
            img = decode_image(img_bs64)
            cv2.imwrite(frame_path, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))

        start_response = predictor.handle_request({
            "type": "start_session",
            "resource_path": temp_dir,  # Use temp directory as resource path
        })
        session_id = dict_get_throw(start_response, "session_id")
        # inference_state = dict_get_throw(dict_get_throw(_sessions, session_id) , "state")
        shutil.rmtree(temp_dir, ignore_errors=True)
    else:
        session_id = request.session_id
        session = session_manager.get_video_session(session_id)
        if session is None :
            throw_http_exception(400,"Session is despired, please retry.")


    frame_idx = request.frame_index
    session_manager.update_last_op_time("video", session_id)

    try:
        # Build add_prompt request
        prompt_request = {
            "type": "add_prompt",
            "session_id": session_id,
            "frame_index": frame_idx
        }

        # Add text prompt if provided
        if has_text:
            prompt_request["text"] = request.text
        # Add box prompts if provided
        elif has_boxes:
            boxes_tensor = torch.tensor(request.boxes, dtype=torch.float32)
            prompt_request["bounding_boxes"] = boxes_tensor
            prompt_request["bounding_box_labels"] = torch.tensor(list(range(len(request.boxes))), dtype=torch.int32) #todo： editable boxes
            prompt_request["obj_id"] = request.obj_id
        else:
            points = torch.tensor(request.points, dtype=torch.float32)
            labels = torch.tensor(request.point_labels, dtype=torch.int32)
            prompt_request["points"] = points
            prompt_request["point_labels"] = labels
            prompt_request["obj_id"] = request.obj_id
        logger.info(f"{prompt_request}")

        response = predictor.handle_request(prompt_request)

        outputs = response.get("outputs", {})
        logger.info(f"{outputs}")
        objects  = process_video_output(outputs)


        logger.info(f"Total objects processed: {len(objects)}")

        result = FrameAnnotation(
            frame_index=request.frame_index,  # Return original frame index
            objects=objects
        )

        # Return result with session_id
        response_data = result.model_dump()
        response_data["session_id"] = session_id

        prompt_info = []

        if has_text:
            prompt_info.append(f"text='{request.text}'")
        if has_boxes:
            prompt_info.append(f"{len(request.boxes)} boxes")

        logger.info(f"Video inference success - session: {session_id}, prompts: {', '.join(prompt_info)}, objects: {len(objects)}")

        return JSONResponse(
            content=response_data,
            headers={"X-Session-ID": session_id}
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        logger.error(f"Video inference failed: {traceback.format_exc()}")
        throw_http_exception(status_code=500, detail=f"Video inference failed: {str(e)}")


@router.post("/propagate")
async def propagate_inference(request: PropagateRequest):
    """
    Propagate annotations to subsequent frames (video mode).

    This endpoint takes the inference state from a previous /inference call
    and propagates the annotations to the specified frame range.

    Frames should be provided as base64 encoded JPEG images in the request.
    """
    session = session_manager.get_video_session(request.session_id)
    if session is None:
        throw_http_exception(status_code=404, detail="Session not found")

    predictor = get_video_predictor()

    session_manager.update_last_op_time("video", request.session_id)

    async def generate():
        """Generate streaming response."""
        try:
            start_frame = request.start_frame
            session_id = request.session_id

            logger.info(f"Video propagate started - session: {request.session_id}, start_frame: {start_frame}")

            # Propagate through video using handle_stream_request
            for response in predictor.handle_stream_request({
                "type": "propagate_in_video",
                "session_id": session_id,
                "start_frame_index": start_frame
            }):
                frame_idx = response.get("frame_index", -1)

                if frame_idx == -1 or response.get("completed"):
                    break

                # Skip frames before start_frame
                if frame_idx < start_frame:
                    continue

                objects = []
                logger.info(f"Processing propagated frame {frame_idx}, response keys: {list(response.keys())}")

                # Process outputs - video mode returns nested structure:
                # {'frame_index': X, 'outputs': {'out_obj_ids': [...], 'out_binary_masks': [...], ...}}
                outputs = response.get("outputs", {})
                objects = process_video_output(outputs)
                logger.info(f"Propagated frame {frame_idx}: {len(objects)} objects")
                yield json.dumps({
                    "frame_index": int(frame_idx),
                    "objects": [o.model_dump() for o in objects],
                    "completed": False
                }) + "\n"

            # Final completion signal
            logger.info(f"Video propagate completed - session: {request.session_id}")
            yield json.dumps({"frame_index": -1, "objects": [], "completed": True}) + "\n"

        except Exception as e:
            import traceback
            exc_info = str(e)
            error_details = {
                "error": exc_info if exc_info not in ("1", "") else f"Unknown error: {type(e).__name__}",
                "error_type": type(e).__name__,
                "completed": True
            }
            logger.error(f"Video propagate error: {e}")
            logger.error(f"Video propagate error type: {type(e)}")
            traceback.print_exc()
            yield json.dumps(error_details) + "\n"

    return StreamingResponse(generate(), media_type="text/plain")


@router.post("/clear")
async def clear_inference(request: ClearInferenceRequest):
    """
    Clear the inference state for a session (video mode).

    This frees up GPU memory and removes all stored prompts and results.
    """
    session = session_manager.get_video_session(request.session_id)
    if session is None:
        return {"status": "cleared", "session_id": request.session_id}


    # Remove session
    session_manager.remove_video_session(request.session_id)
    logger.info(f"Video session cleared: {request.session_id}")
    return {"status": "cleared", "session_id": request.session_id}


@router.post("/reset")
async def reset_inference(request: ResetRequest):
    session = session_manager.get_video_session(request.session_id)
    if session is None:
        throw_http_exception(404, "Session not found")

    predictor = get_video_predictor()
    response = predictor.handle_request(
        {
            "type": "reset_session",
            "session_id": request.session_id
        }
    )
    if response.get("is_success", False):
        logger.info(f"Track session cleared: {request.session_id}")
        return {"status": "cleared", "session_id": request.session_id}
    else:
        throw_http_exception(404, "Reset Failed")





@router.post("/remove")
async def remove_object(request: RemoveObjectRequest):
    session = session_manager.get_video_session(request.session_id)
    if session is None:
        throw_http_exception(status_code=404, detail="Session not found")

    predictor = get_video_predictor()

    session_manager.update_last_op_time("video", request.session_id)

    reponse = predictor.handle_request(request={
        "type": "remove_object",
        "session_id": request.session_id,
        "obj_id": request.obj_id,
    })
    if not reponse.get("is_success", False):
        throw_http_exception(404, "Reset Failed")

    async def generate():
        """Generate streaming response."""
        try:
            session_id = request.session_id

            logger.info(f"Video propagate after object removed - session: {request.session_id}")

            # Propagate through video using handle_stream_request
            for response in predictor.handle_stream_request({
                "type": "propagate_in_video",
                "session_id": session_id,
            }):
                frame_idx = response.get("frame_index", -1)

                if frame_idx == -1 or response.get("completed"):
                    break

                objects = []
                logger.info(f"Processing propagated frame {frame_idx}, response keys: {list(response.keys())}")

                # Process outputs - video mode returns nested structure:
                # {'frame_index': X, 'outputs': {'out_obj_ids': [...], 'out_binary_masks': [...], ...}}
                outputs = response.get("outputs", {})
                objects = process_video_output(outputs)
                logger.info(f"Propagated frame {frame_idx}: {len(objects)} objects")
                yield json.dumps({
                    "frame_index": int(frame_idx),
                    "objects": [o.model_dump() for o in objects],
                    "completed": False
                }) + "\n"

            # Final completion signal
            logger.info(f"Video propagate completed - session: {request.session_id}")
            yield json.dumps({"frame_index": -1, "objects": [], "completed": True}) + "\n"

        except Exception as e:
            import traceback
            exc_info = str(e)
            error_details = {
                "error": exc_info if exc_info not in ("1", "") else f"Unknown error: {type(e).__name__}",
                "error_type": type(e).__name__,
                "completed": True
            }
            logger.error(f"Video propagate error: {e}")
            logger.error(f"Video propagate error type: {type(e)}")
            traceback.print_exc()
            yield json.dumps(error_details) + "\n"

    return StreamingResponse(generate(), media_type="text/plain")
