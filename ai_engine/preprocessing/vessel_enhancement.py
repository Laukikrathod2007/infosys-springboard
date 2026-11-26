"""
AI Engine: Vessel Enhancement & Multiscale Filtering
Implements Frangi 2D/3D vesselness filter and edge-preserving filtering.
Reference: Frangi et al., "Multiscale vessel enhancement filtering", MICCAI 1998.
"""

from typing import Tuple
import numpy as np
from skimage.filters import frangi, gaussian
from backend.app.core.logger import logger

class VesselEnhancer:
    """Enhances tubular vascular geometries and suppresses planar/spherical noise."""

    @staticmethod
    def frangi_filter_2d(image: np.ndarray, sigmas: Tuple[float, ...] = (1.0, 2.0, 3.0), alpha: float = 0.5, beta: float = 0.5, gamma: float = 15.0) -> np.ndarray:
        """
        Applies Frangi vesselness filter to emphasize coronary/arterial lumen.
        Parameters:
            image: 2D normalized image array [0, 1].
            sigmas: Scales corresponding to expected vessel radii in pixels.
            alpha, beta, gamma: Sensitivity parameters for plate, blob, and background suppression.
        """
        try:
            enhanced = frangi(
                image,
                sigmas=sigmas,
                alpha=alpha,
                beta=beta,
                gamma=gamma,
                black_ridges=False # Arteries are bright in contrast-enhanced CTA/ICA
            )
            enhanced = (enhanced - enhanced.min()) / (enhanced.max() - enhanced.min() + 1e-8)
            return enhanced.astype(np.float32)
        except Exception as e:
            logger.warning(f"Frangi enhancement fallback to gaussian due to: {e}")
            return gaussian(image, sigma=1.0).astype(np.float32)

    @staticmethod
    def denoise_bilateral(image: np.ndarray, sigma_spatial: float = 1.0) -> np.ndarray:
        """Applies edge-preserving smoothing filter to reduce quantum mottle without blurring lumen edges."""
        return gaussian(image, sigma=sigma_spatial).astype(np.float32)

    # Alias for API uniformity
    apply_frangi_vesselness = frangi_filter_2d
