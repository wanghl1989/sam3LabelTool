"""Coordinate conversion utilities for SAM3 Label Tool."""

import numpy as np


def relative_to_absolute(
    coords: list[list[float]],
    width: int,
    height: int
) -> list[list[float]]:
    """
    Convert relative coordinates (0-1) to absolute pixel coordinates.

    Args:
        coords: List of [x, y] coordinates in relative range
        width: Image width in pixels
        height: Image height in pixels

    Returns:
        List of [x, y] coordinates in absolute pixels
    """
    return [[x * width, y * height] for x, y in coords]


def absolute_to_relative(
    coords: list[list[float]],
    width: int,
    height: int
) -> list[list[float]]:
    """
    Convert absolute pixel coordinates to relative coordinates (0-1).

    Args:
        coords: List of [x, y] coordinates in absolute pixels
        width: Image width in pixels
        height: Image height in pixels

    Returns:
        List of [x, y] coordinates in relative range (0-1)
    """
    return [[x / width, y / height] for x, y in coords]


def normalize_points(points: np.ndarray) -> np.ndarray:
    """
    Normalize points to the range [0, 1] based on image size.

    Args:
        points: Array of shape (N, 2) with points in absolute pixels

    Returns:
        Normalized points array in range [0, 1]
    """
    if points.size == 0:
        return points
    # Assuming SAM3 image_size of 1008x1008
    return points / 1008.0


def denormalize_points(points: np.ndarray, width: int, height: int) -> np.ndarray:
    """
    Denormalize points from [0, 1] to absolute pixel coordinates.

    Args:
        points: Array of shape (N, 2) with normalized points
        width: Image width in pixels
        height: Image height in pixels

    Returns:
        Points in absolute pixel coordinates
    """
    if points.size == 0:
        return points
    return points * np.array([width, height])


def normalize_boxes(boxes: np.ndarray) -> np.ndarray:
    """
    Normalize boxes to the range [0, 1] based on image size.

    Args:
        boxes: Array of shape (N, 4) with boxes in format [x, y, w, h]

    Returns:
        Normalized boxes array in range [0, 1]
    """
    if boxes.size == 0:
        return boxes
    return boxes / 1008.0


def denormalize_boxes(boxes: np.ndarray, width: int, height: int) -> np.ndarray:
    """
    Denormalize boxes from [0, 1] to absolute pixel coordinates.

    Args:
        boxes: Array of shape (N, 4) with normalized boxes [x, y, w, h]
        width: Image width in pixels
        height: Image height in pixels

    Returns:
        Boxes in absolute pixel coordinates
    """
    if boxes.size == 0:
        return boxes
    return boxes * np.array([width, height, width, height])


def xywh_to_xyxy(boxes: np.ndarray) -> np.ndarray:
    """
    Convert boxes from [x, y, w, h] format to [x1, y1, x2, y2] format.

    Args:
        boxes: Array of shape (N, 4) with boxes in [x, y, w, h] format

    Returns:
        Array of shape (N, 4) with boxes in [x1, y1, x2, y2] format
    """
    if boxes.size == 0:
        return boxes
    result = boxes.copy()
    result[:, 2] = boxes[:, 0] + boxes[:, 2]  # x2 = x + w
    result[:, 3] = boxes[:, 1] + boxes[:, 3]  # y2 = y + h
    return result


def xyxy_to_xywh(boxes: np.ndarray) -> np.ndarray:
    """
    Convert boxes from [x1, y1, x2, y2] format to [x, y, w, h] format.

    Args:
        boxes: Array of shape (N, 4) with boxes in [x1, y1, x2, y2] format

    Returns:
        Array of shape (N, 4) with boxes in [x, y, w, h] format
    """
    if boxes.size == 0:
        return boxes
    result = boxes.copy()
    result[:, 2] = boxes[:, 2] - boxes[:, 0]  # w = x2 - x
    result[:, 3] = boxes[:, 3] - boxes[:, 1]  # h = y2 - y
    return result
