"""
Model input preparation shared by training, evaluation and inference.

The ARCADE checkpoint was trained on grayscale images resized to a fixed square and scaled
by 1/255. Inference must use the same transform or predictions degrade silently.
"""

from typing import Tuple

import cv2
import numpy as np

DEFAULT_MODEL_SIZE = 256


def to_uint8_gray(image: np.ndarray) -> np.ndarray:
    """Converts any 2D image (float [0,1], HU-windowed, uint16, ...) to uint8 grayscale."""
    arr = np.asarray(image, dtype=np.float32)
    if arr.ndim == 3:
        arr = arr.mean(axis=-1)
    lo, hi = float(arr.min()), float(arr.max())
    if hi - lo < 1e-8:
        return np.zeros(arr.shape, dtype=np.uint8)
    if arr.dtype == np.uint8 or (lo >= 0.0 and hi <= 255.0 and hi > 1.0):
        return np.clip(arr, 0, 255).astype(np.uint8)
    return ((arr - lo) / (hi - lo) * 255.0).astype(np.uint8)


def prepare_model_input(image: np.ndarray, image_size: int = DEFAULT_MODEL_SIZE) -> Tuple[np.ndarray, Tuple[int, int]]:
    """
    Resizes to the training resolution and scales to [0,1].
    Returns (float32 array [image_size, image_size], original (height, width)).
    """
    gray = to_uint8_gray(image)
    original_hw = (gray.shape[0], gray.shape[1])
    resized = cv2.resize(gray, (image_size, image_size), interpolation=cv2.INTER_AREA)
    return (resized.astype(np.float32) / 255.0), original_hw
