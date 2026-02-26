"""Request models for SAM3 Label Tool API.

Only includes models needed for track and video inference modes.
"""


from pydantic import BaseModel, Field


class InferenceRequest(BaseModel):
    """Request to run inference on a frame with prompts."""
    frame_index: int = Field(0, description="Frame index")
    session_id: str | None = Field(None, description="Session identifier")
    # Prompts
    text: str | None = Field(None, description="Text prompt (video mode only)")
    points: list[list[float]] | None = Field(None, description="List of [x, y] points in relative (0-1) coordinates")
    point_labels: list[int] | None = Field(None, description="List of point labels (1=positive, 0=negative)")
    boxes: list[list[float]] | None = Field(None, description="List of [x, y, w, h] boxes in relative (0-1) coordinates")
    obj_id: int | None = Field(None, description="Object ID (track mode, required for point/box prompts)")
    frames: list[str] = Field(default_factory=list, description="List of base64 encoded frame images (JPEG)")


class PropagateRequest(BaseModel):
    """Request to propagate annotations to subsequent frames."""
    session_id: str = Field(..., description="Session identifier")
    start_frame: int = Field(0, description="Starting frame index")


class ClearInferenceRequest(BaseModel):
    """Request to clear inference state."""
    session_id: str = Field(..., description="Session identifier")

class ResetRequest(BaseModel):
    """Request to clear inference state."""
    session_id: str = Field(..., description="Session identifier")

class RemoveObjectRequest(BaseModel):
    session_id: str = Field(..., description="Session identifier")
    obj_id: int | None = Field(None, description="Object ID (track mode, required for point/box prompts)")

