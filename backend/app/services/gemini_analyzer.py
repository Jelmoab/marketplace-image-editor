"""
Gemini 2.5 Pro Vision Analysis Service.
Analyzes reference images for config extraction and processed images for quality verification.
"""

from typing import Dict
from PIL import Image
from pathlib import Path
from google import genai
from google.genai import types
import json
import re
from math import gcd

from app.config import settings
from app.models.marketplace import GeminiAnalysisResult, VALID_CATEGORIES


class GeminiAnalyzer:
    def __init__(self):
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY not set. Add it to .env")
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.model_name = "gemini-2.5-pro"
        print("[GeminiAnalyzer] Initialized")

    @staticmethod
    def _normalize_format(fmt: str) -> str:
        """Normalize JPEG/JPG to JPG for consistent display."""
        fmt = fmt.upper()
        if fmt == "JPEG":
            return "JPG"
        return fmt

    def analyze_reference_image(self, image_path: str, image_type: str = "") -> GeminiAnalysisResult:
        """
        Analyze a single reference image to extract marketplace config attributes.
        Sends the image to Gemini 2.5 Pro with a structured prompt requesting JSON output.
        """
        img = Image.open(image_path).convert("RGB")
        width, height = img.size

        prompt = self._build_analysis_prompt(width, height, image_type)

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=[img, prompt],
            config=types.GenerateContentConfig(
                response_modalities=["TEXT"],
            ),
        )

        text = response.candidates[0].content.parts[0].text
        parsed = self._parse_json_response(text)

        # Build result, using PIL dimensions as ground truth
        return GeminiAnalysisResult(
            aspect_ratio=parsed.get("aspect_ratio", self._calc_aspect_ratio(width, height)),
            cropping_place=parsed.get("cropping_place"),
            product_categories=self._validate_categories(parsed.get("product_categories", [])),
            image_width=width,
            image_height=height,
            resolution_dpi=parsed.get("resolution_dpi"),
            jpg_quality=parsed.get("jpg_quality"),
            background_color_r=parsed.get("background_color_rgb", [255, 255, 255])[0],
            background_color_g=parsed.get("background_color_rgb", [255, 255, 255])[1],
            background_color_b=parsed.get("background_color_rgb", [255, 255, 255])[2],
            file_format=self._normalize_format(parsed.get("file_format", Path(image_path).suffix.upper().lstrip("."))),
            bottom_pixels=parsed.get("bottom_pixels"),
        )

    def analyze_processed_image(self, image_path: str, image_type: str = "") -> GeminiAnalysisResult:
        """
        Analyze a processed output image — same analysis as reference,
        used for quality comparison after nano-banana processing.
        """
        return self.analyze_reference_image(image_path, image_type)

    def _build_analysis_prompt(self, known_width: int, known_height: int, image_type: str) -> str:
        categories_str = ", ".join(VALID_CATEGORIES)

        bottom_pixels_instruction = ""
        if image_type == "model_front":
            bottom_pixels_instruction = (
                '"bottom_pixels": how many pixels from the bottom edge of the image '
                "to the lowest visible point of the model (feet/shoes). This is important for framing."
            )
        else:
            bottom_pixels_instruction = '"bottom_pixels": null (not a model front view image)'

        return f"""Analyze this product/fashion image and return a JSON object with these exact fields:

{{
  "aspect_ratio": "W:H simplified ratio, e.g. '3:4' or '1:1'",
  "cropping_place": "if a model's face is visible and partially cropped, describe exactly where the crop is (e.g. 'between eyes and nose', 'at forehead', 'above head'). If the face is fully visible or there is no face, set to null",
  "product_categories": ["list of matching categories from: {categories_str}. Pick all that apply."],
  "resolution_dpi": DPI as integer if detectable from EXIF or visual cues, otherwise null,
  "jpg_quality": estimated JPEG quality 1-100 based on compression artifacts, or null if not JPEG,
  "background_color_rgb": [R, G, B] as integers 0-255 representing the dominant background color,
  "file_format": "JPG" or "PNG" or "WEBP",
  {bottom_pixels_instruction}
}}

The image dimensions are {known_width}x{known_height} pixels.

IMPORTANT: Return ONLY the JSON object, no markdown code fences, no explanation."""

    def _parse_json_response(self, text: str) -> Dict:
        """Extract JSON from Gemini response, handling markdown code blocks."""
        cleaned = re.sub(r"```json\s*", "", text)
        cleaned = re.sub(r"```\s*", "", cleaned)
        cleaned = cleaned.strip()
        return json.loads(cleaned)

    def _calc_aspect_ratio(self, w: int, h: int) -> str:
        d = gcd(w, h)
        return f"{w // d}:{h // d}"

    def _validate_categories(self, categories: list) -> list:
        return [c for c in categories if c in VALID_CATEGORIES]


# Singleton
_instance = None


def get_gemini_analyzer() -> GeminiAnalyzer:
    global _instance
    if _instance is None:
        _instance = GeminiAnalyzer()
    return _instance
