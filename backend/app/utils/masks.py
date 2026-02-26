"""Mask encoding/decoding utilities for SAM3 Label Tool."""

import base64
import json
import zlib

import numpy as np
from models.responses import AnnotationObject


def mask_to_rle_base64(mask: np.ndarray) -> str:
    """
    Convert a binary mask to base64 encoded RLE format.

    Args:
        mask: Binary mask as numpy array (H, W) with values 0 or 1

    Returns:
        Base64 encoded RLE string
    """
    # Convert mask to binary
    binary_mask = (mask > 0).astype(np.uint8)

    # Run-length encode
    rle = _run_length_encode(binary_mask)

    # Convert to JSON and compress
    rle_json = json.dumps({
        "counts": rle["counts"].tolist(),
        "size": rle["size"]
    })
    compressed = zlib.compress(rle_json.encode("utf-8"))

    # Base64 encode
    return base64.b64encode(compressed).decode("utf-8")


def rle_base64_to_mask(encoded: str) -> np.ndarray:
    """
    Decode a base64 encoded RLE mask to binary mask.

    Args:
        encoded: Base64 encoded RLE string

    Returns:
        Binary mask as numpy array (H, W)
    """
    # Base64 decode
    compressed = base64.b64decode(encoded.encode("utf-8"))

    # Decompress
    rle_json = zlib.decompress(compressed).decode("utf-8")
    rle = json.loads(rle_json)

    # Run-length decode
    mask = _run_length_decode(
        np.array(rle["counts"], dtype=np.int32),
        rle["size"]
    )

    return mask


def _run_length_encode(mask: np.ndarray) -> dict:
    """
    Run-length encode a binary mask.

    Args:
        mask: Binary mask (H, W) with values 0 or 1

    Returns:
        Dictionary with "counts" and "size" keys (COCO RLE format)
    """
    h, w = mask.shape
    flattened = mask.flatten(order="F")

    # Find transitions
    diff = np.diff(flattened)
    starts = np.where(diff != 0)[0] + 1

    # Handle edge cases
    if flattened[0] == 1:
        starts = np.concatenate([[0], starts])
    if flattened[-1] == 1:
        starts = np.concatenate([starts, [len(flattened)]])

    # Compute counts
    if len(starts) == 0:
        counts = [0]
    else:
        counts = []
        prev_start = 0
        for i, start in enumerate(starts):
            if i % 2 == 0:
                counts.append(start - prev_start)
            else:
                counts.append(start - prev_start)
            prev_start = start

        if len(starts) % 2 == 1:
            counts.append(len(flattened) - prev_start)

    return {
        "counts": np.array(counts, dtype=np.int32),
        "size": [h, w]
    }


def _run_length_decode(counts: np.ndarray, size: list[int]) -> np.ndarray:
    """
    Run-length decode to binary mask.

    Args:
        counts: RLE counts array
        size: [height, width] of output mask

    Returns:
        Binary mask (H, W)
    """
    h, w = size
    mask = np.zeros(h * w, dtype=np.uint8)

    pos = 0
    current_val = 0
    for count in counts:
        if count == 0:
            current_val = 1 - current_val
        else:
            mask[pos:pos + count] = current_val
            pos += count
            current_val = 1 - current_val

    return mask.reshape((h, w), order="F")


def masks_to_coco_annotations(
    masks: list[np.ndarray],
    obj_ids: list[int],
    image_id: int
) -> list[dict]:
    """
    Convert a list of masks to COCO annotation format.

    Args:
        masks: List of binary masks
        obj_ids: List of object IDs corresponding to masks
        image_id: COCO image ID

    Returns:
        List of COCO annotation dictionaries
    """
    annotations = []

    for _idx, (mask, obj_id) in enumerate(zip(masks, obj_ids, strict=True)):
        # Get bounding box from mask
        rows = np.any(mask, axis=1)
        cols = np.any(mask, axis=0)
        rmin, rmax = np.where(rows)[0][[0, -1]]
        cmin, cmax = np.where(cols)[0][[0, -1]]

        # Calculate area
        area = np.sum(mask)

        # Create COCO annotation
        annotations.append({
            "id": obj_id,
            "image_id": image_id,
            "category_id": 1,  # Default category
            "segmentation": {
                "size": mask.shape,
                "counts": _run_length_encode(mask.astype(np.uint8))
            },
            "area": int(area),
            "bbox": [int(cmin), int(rmin), int(cmax - cmin), int(rmax - rmin)],
            "iscrowd": 0
        })

    return annotations


def mask_to_contour_points(mask: np.ndarray) -> list[list[float]]:
    """
    Extract contour points from a binary mask.

    Args:
        mask: Binary mask as numpy array (H, W) with values 0 or 1

    Returns:
        List of [x, y] contour points in absolute pixel coordinates
    """
    try:
        import cv2
    except ImportError:
        raise ImportError("opencv-python (cv2) is required for contour extraction")

    # Convert mask to uint8
    binary_mask = (mask > 0).astype(np.uint8) * 255

    # Find contours
    contours, _ = cv2.findContours(
        binary_mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    # Get the largest contour
    if not contours:
        return []

    largest_contour = max(contours, key=cv2.contourArea)

    # Simplify contour using Douglas-Peucker algorithm
    epsilon = 0.002 * cv2.arcLength(largest_contour, True)
    simplified = cv2.approxPolyDP(largest_contour, epsilon, True)

    # Convert to list of points [[x, y], ...]
    points = simplified.reshape(-1, 2).tolist()

    return points


def mask_to_contour_points_relative(mask: np.ndarray) -> list[list[float]]:
    """
    Extract contour points from a binary mask and return in relative coordinates (0-1).

    Args:
        mask: Binary mask as numpy array (H, W) with values 0 or 1

    Returns:
        List of [x, y] contour points in relative (0-1) coordinates
    """
    h, w = mask.shape
    points = mask_to_contour_points(mask)

    # Convert to relative coordinates
    return [[x / w, y / h] for x, y in points]

def mask_to_annotation(
    mask: np.ndarray,
    obj_id: int,
    score: float = 1.0
) -> AnnotationObject:
    """Convert a mask numpy array to an AnnotationObject.

    Args:
        mask: Mask numpy array (H, W)
        obj_id: Object ID
        score: Confidence score

    Returns:
        AnnotationObject with contour points
    """
    # Extract contour points
    contour = mask_to_contour_points_relative(mask)

    # Get bounding box from mask
    rows = np.any(mask, axis=0)
    cols = np.any(mask, axis=1)
    if rows.any() and cols.any():
        x_min, x_max = np.where(rows)[0][[0, -1]]
        y_min, y_max = np.where(cols)[0][[0, -1]]
        bbox = [float(x_min), float(y_min), float(x_max - x_min), float(y_max - y_min)]
    else:
        bbox = [0.0, 0.0, 0.0, 0.0]

    return AnnotationObject(
        obj_id=obj_id,
        score=score,
        bbox=bbox,
        contour=contour
    )


