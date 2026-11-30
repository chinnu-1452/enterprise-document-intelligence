from pathlib import Path
from typing import Dict, Any, Tuple
import cv2
import numpy as np
from PIL import Image

from backend.app.utils.logging import logger


class ImagePreprocessor:
    """Provides OpenCV-powered image enhancement and normalisation for OCR and VLM processing."""

    @staticmethod
    def calculate_skew_angle(image_gray: np.ndarray) -> float:
        """
        Calculate skew angle of the text lines in degrees using minAreaRect on binary text pixels.
        """
        # Invert colors: text becomes white, background black
        thresh = cv2.threshold(image_gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]

        # Find all white pixels (text coordinates)
        coords = np.column_stack(np.where(thresh > 0))
        if coords.shape[0] < 50:
            return 0.0  # Not enough text pixels to reliably estimate skew

        # Fit minimum area rectangle around text pixels
        angle = cv2.minAreaRect(coords)[-1]

        # Determine true skew angle
        if angle < -45:
            angle = -(90 + angle)
        elif angle > 45:
            angle = 90 - angle
        else:
            angle = -angle

        # If angle is negligible, return 0.0
        if abs(angle) < 0.2:
            return 0.0
        # If angle is excessively large (> 45 deg), it is likely non-skew (e.g. vertical layout)
        if abs(angle) > 45.0:
            return 0.0

        return float(angle)

    @classmethod
    def deskew(cls, image_bgr: np.ndarray) -> Tuple[np.ndarray, float]:
        """Rotate the image to correct skew."""
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        angle = cls.calculate_skew_angle(gray)

        if abs(angle) < 0.2:
            return image_bgr, 0.0

        (h, w) = image_bgr.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        deskewed = cv2.warpAffine(
            image_bgr, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )
        return deskewed, angle

    @staticmethod
    def denoise(image_bgr: np.ndarray) -> np.ndarray:
        """
        Apply fast bilateral filtering to smooth background noise while preserving sharp text edges.
        """
        return cv2.bilateralFilter(image_bgr, d=7, sigmaColor=50, sigmaSpace=50)

    @staticmethod
    def enhance_contrast(image_bgr: np.ndarray) -> np.ndarray:
        """
        Apply CLAHE (Contrast Limited Adaptive Histogram Equalization) in LAB color space
        to normalize lighting and sharpen faded text on scanned pages.
        """
        lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_clahe = clahe.apply(l)
        enhanced_lab = cv2.merge((l_clahe, a, b))
        return cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

    @classmethod
    def process_file(cls, input_image_path: Path, output_image_path: Path) -> Dict[str, Any]:
        """
        Execute full preprocessing pipeline on an image file and write processed version.
        Returns preprocessing metrics and metadata.
        """
        img_bgr = cv2.imread(str(input_image_path))
        if img_bgr is None:
            raise ValueError(f"Could not read image at: {input_image_path}")

        orig_h, orig_w = img_bgr.shape[:2]

        # 1. Deskew
        deskewed, skew_angle = cls.deskew(img_bgr)

        # 2. Denoise
        denoised = cls.denoise(deskewed)

        # 3. Contrast enhancement
        enhanced = cls.enhance_contrast(denoised)

        # Ensure output directory exists and save
        output_image_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_image_path), enhanced)

        logger.debug(
            f"Preprocessed image {input_image_path.name} -> {output_image_path.name} "
            f"(size: {orig_w}x{orig_h}, skew: {skew_angle:.2f} deg)"
        )

        return {
            "original_width": orig_w,
            "original_height": orig_h,
            "processed_width": orig_w,
            "processed_height": orig_h,
            "skew_angle_deg": round(skew_angle, 2),
            "denoised": True,
            "contrast_enhanced": True,
            "output_path": str(output_image_path),
        }
