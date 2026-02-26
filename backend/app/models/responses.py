"""Response models for SAM3 Label Tool API.

Only includes models needed for track and video inference modes.
"""

from pydantic import BaseModel, Field


class AnnotationObject(BaseModel):
    """Represents a single annotated object in a frame."""
    obj_id: int = Field(..., description="Object identifier")
    score: float = Field(..., description="Confidence score (0-1)")
    bbox: list[float] = Field(..., description="Bounding box [x, y, w, h] in absolute pixels")
    mask: str = Field(default="", description="Base64 encoded RLE mask data (optional, for backward compatibility)")
    contour: list[list[float]] = Field(default_factory=list, description="Contour points in relative (0-1) coordinates")


class FrameAnnotation(BaseModel):
    """Annotation results for a single frame."""
    frame_index: int = Field(..., description="Frame index")
    objects: list[AnnotationObject] = Field(default_factory=list, description="List of annotated objects")
