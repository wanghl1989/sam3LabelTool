"""
Track Mode API routes for SAM3 Label Tool.

Provides single object tracking using point/box prompts (Sam3TrackerPredictor).

Endpoints:
- POST /api/track/inference - Initialize and run inference on a frame
- POST /api/track/propagate - Propagate annotations to subsequent frames
- POST /api/track/clear - Clear inference state
"""

import json
import time
import uuid

import torch
from fastapi import APIRouter
from fastapi.responses import JSONResponse, StreamingResponse
from loguru import logger
from models.requests import (
    ClearInferenceRequest,
    InferenceRequest,
    PropagateRequest,
    ResetRequest,
)
from models.responses import FrameAnnotation
from sam3.model.sam3_tracking_predictor import Sam3TrackerPredictor
from sam3.model_builder import build_sam3_video_model
from services import session_manager
from services.exception import dict_get_throw, throw_http_exception
from utils.config import get_checkpoint_path
from utils.masks import mask_to_annotation
from utils.process import decode_image, sam3_process_image

router = APIRouter(prefix="/api/track", tags=["track"])

# Global predictor
_tracker_predictor: Sam3TrackerPredictor | None = None




def get_tracker_predictor() -> Sam3TrackerPredictor:
    """Get or create the tracker predictor instance."""
    global _tracker_predictor
    if _tracker_predictor is None:
        checkpoint_path = get_checkpoint_path()
        sam3_model = build_sam3_video_model(checkpoint_path=str(checkpoint_path))
        _tracker_predictor = sam3_model.tracker
        _tracker_predictor.backbone = sam3_model.detector.backbone
    return _tracker_predictor


def process_track_output(outputs):
    if len(outputs) == 4:
        _out_frame_idx, out_obj_ids, _low_res_masks, video_res_masks = outputs
        obj_scores = None
    elif len(outputs) == 5:
        _out_frame_idx, out_obj_ids, _low_res_masks, video_res_masks, obj_scores = outputs
    else:
        return []
    objects = []

    # Convert to annotations
    if video_res_masks.dim() == 4:
        video_res_masks = video_res_masks.squeeze(0)  # Remove batch dim

    for i in range(video_res_masks.shape[0]):
        mask = video_res_masks[i]
        mask_np = (mask > 0.0).cpu().numpy()
        oid = out_obj_ids[i].item() if torch.is_tensor(out_obj_ids[i]) else out_obj_ids[i]
        if obj_scores is None:
            score = 1.0
        else:
            score = float(obj_scores[i]) if obj_scores is not None and i < len(obj_scores) else 1.0
        objects.append(mask_to_annotation(mask_np, oid, score))
    return objects






@router.post("/inference")
async def run_inference(request: InferenceRequest):
    """
    Run inference on a frame with prompts (track mode).

    This endpoint initializes the inference state and adds prompts.
    Supports point and box prompts for single object tracking.

    Returns annotations for the current frame along with a session_id.
    """

    logger.info(f"Track inference request - session: {request.session_id or 'empty'}")

    if request.session_id is None and len(request.frames) == 0:
       throw_http_exception(400,"New Inference should uploads images.")




    predictor = get_tracker_predictor()

    if request.session_id is None:
        if session_manager.is_session_limit_exceeded():
            throw_http_exception(500,"Backend is busy.")
        session_id = str(uuid.uuid4())
        # Initialize inference state
        inference_state = predictor.init_state(
            offload_video_to_cpu=False,
            offload_state_to_cpu=False,

        )
        images = [decode_image(idata) for idata in request.frames]

        video_height, video_width = images[0].shape[:2]
        inference_state["images"] = [sam3_process_image(im) for im in images]
        inference_state["num_frames"] = len(images)
        inference_state["video_height"] = video_height
        inference_state["video_width"] = video_width

        session_manager.add_track_session(session_id, start_time = time.time(), inference_state=inference_state)


    else:
        session = session_manager.get_track_session(request.session_id)
        if session is None:
            throw_http_exception(400,"Session is despired, please retry.")
        inference_state = dict_get_throw(session, "inference_state")


    frame_idx = request.frame_index
    if frame_idx >= inference_state["num_frames"]:
        throw_http_exception(400, f"Frame idx {frame_idx} large than frames num {inference_state['num_frames']}")


    obj_id = 1
    # Store image in inference_state["images"] dictionary (key: frame_idx, value: image tensor)
    session_manager.update_last_op_time("track", session_id)

    objects = []
    try:
        if request.points and request.point_labels is not None:
            # Point prompts
            points = torch.tensor(request.points, dtype=torch.float32)
            labels = torch.tensor(request.point_labels, dtype=torch.int32)
        else:
            points = None
            labels = None


        if request.boxes:
            # Box prompts - convert from [x, y, w, h] to [x_min, y_min, x_max, y_max]
            boxes_np = []
            for box in request.boxes:
                x, y, w, h = box
                boxes_np.append([x, y, x + w, y + h])
            boxes = torch.tensor(boxes_np, dtype=torch.float32)
        else:
            boxes = None

        outputs = predictor.add_new_points_or_box(
            inference_state=inference_state,
            frame_idx=frame_idx,
            obj_id=obj_id,
            points=points,
            labels=labels,
            box=boxes,
        )
        objects = process_track_output(outputs)



        result = FrameAnnotation(
            frame_index=frame_idx,
            objects=objects
        )

        # Return result with session_id in header and body
        response_data = result.model_dump()
        response_data["session_id"] = session_id
        logger.info(f"Track inference success - session: {session_id}, objects: {len(objects)}")


        return JSONResponse(
            content=response_data,
            headers={"X-Session-ID": session_id}
        )

    except Exception as e:
        import traceback
        logger.error(traceback.format_exc())
        throw_http_exception(500, f"Track inference failed: {str(e)}")


@router.post("/propagate")
async def propagate_inference(request: PropagateRequest):
    """
    Propagate annotations to subsequent frames (track mode).

    This endpoint takes the inference state from a previous /inference call
    and propagates the annotations to the specified frame range.

    Returns a stream of frame annotations as they are computed.
    """
    session = session_manager.get_track_session(request.session_id)
    if session is None:
        throw_http_exception(404, "Session not found")


    inference_state = session.get("inference_state")

    if inference_state is None:
        throw_http_exception(400, "No inference state found. Run /inference first.")

    if request.start_frame >= inference_state["num_frames"] - 1:
        throw_http_exception(400, "No Images Left to Propagate")

    session_manager.update_last_op_time("track", request.session_id)


    predictor = get_tracker_predictor()

    async def generate():
        """Generate streaming response."""
        try:
            start_frame = request.start_frame
            max_frames = inference_state["num_frames"]

            logger.info(f"Track propagate started - session: {request.session_id}, start from frame {start_frame} to frame {max_frames - 1}")

            # Check if we have objects to track
            obj_ids = inference_state.get("obj_ids", [])
            if not obj_ids:
                yield json.dumps({"error": "No objects to track. Please add prompts first.", "completed": True}) + "\n"
                return

            # Propagate through frames
            for outputs in predictor.propagate_in_video(
                inference_state,
                start_frame_idx=start_frame,
                max_frame_num_to_track=max_frames,
                reverse=False,
                propagate_preflight=True
            ):
                frame_idx = outputs[0]
                if frame_idx < 0:
                    break
                objects = process_track_output(outputs)

                # Yield JSON line
                logger.info(f"Propagated frame {frame_idx}: {len(objects)} objects")
                yield json.dumps({
                    "frame_index": int(frame_idx),
                    "objects": [o.model_dump() for o in objects],
                    "completed": False
                }) + "\n"

            # Final completion signal
            logger.info(f"Track propagate completed - session: {request.session_id}")
            yield json.dumps({"frame_index": -1, "objects": [], "completed": True}) + "\n"

        except Exception as e:
            import traceback
            exc_info = str(e)
            error_details = {
                "error": exc_info if exc_info not in ("1", "") else f"Unknown error: {type(e).__name__}",
                "error_type": type(e).__name__,
                "completed": True
            }
            # Log full traceback for debugging
            logger.error(f"Track propagate error: {e}")
            logger.error(f"{traceback.format_exc()}")
            yield json.dumps(error_details) + "\n"

    return StreamingResponse(generate(), media_type="text/plain")


@router.post("/clear")
async def clear_inference(request: ClearInferenceRequest):
    """
    Clear the inference state for a session (track mode).

    This frees up GPU memory and removes all stored prompts and results.
    """
    session = session_manager.get_track_session(request.session_id)
    if session is None:
        return {"status": "cleared", "session_id": request.session_id}


    inference_state = session.get("inference_state", None)

    if inference_state is not None:
        try:
            predictor = get_tracker_predictor()
            predictor.clear_all_points_in_video(inference_state)
        except Exception:
            pass  # Ignore cleanup errors

    # Remove session
    session_manager.remove_track_session(request.session_id)
    logger.info(f"Track session cleared: {request.session_id}")
    return {"status": "cleared", "session_id": request.session_id}

@router.post("/reset")
async def reset_inference(request: ResetRequest):
    session = session_manager.get_track_session(request.session_id)
    if session is None:
        throw_http_exception(404, "Session not found")
    inference_state = session.get("inference_state", None)

    if inference_state is None:
        session_manager.remove_track_session(request.session_id)
        throw_http_exception(404, "Session data missing, please retry.")


    session_manager.update_last_op_time('track', request.session_id)

    try:
        predictor = get_tracker_predictor()
        predictor.clear_all_points_in_video(inference_state)
    except Exception:
        pass  # Ignore cleanup errors

    logger.info(f"Track session cleared: {request.session_id}")
    return {"status": "cleared", "session_id": request.session_id}
