import cv2
import numpy as np
import torch
from PIL import Image

sam3_target_size = 1008

def decode_image(image_data: str) -> np.ndarray:
    """Decode base64 encoded image data.

    Args:
        image_data: Base64 encoded JPEG image

    Returns:
        Tuple of (numpy_array, width, height)
    """
    # Remove data URL prefix if present
    if "," in image_data:
        image_data = image_data.split(",", 1)[1]

    # Decode base64
    import base64
    import io
    image_bytes = base64.b64decode(image_data)

    # Load image
    image = Image.open(io.BytesIO(image_bytes))
    image_array = np.array(image.convert("RGB"))

    return image_array

def sam3_process_image(image_np: np.ndarray) -> torch.Tensor:
    image_resized = cv2.resize(image_np, (sam3_target_size, sam3_target_size), interpolation=cv2.INTER_LINEAR)
    # Convert to tensor
    image_tensor = torch.from_numpy(image_resized).permute(2, 0, 1).float() / 255.0
    return image_tensor



