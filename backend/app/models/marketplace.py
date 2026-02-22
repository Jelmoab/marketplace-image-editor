"""
Pydantic models for marketplace configurations
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict


# Predefined product categories
VALID_CATEGORIES = ["dresses", "jeans", "tops", "hats", "shoes", "accessories"]


class GeminiAnalysisResult(BaseModel):
    """Result from Gemini 2.5 Pro vision analysis of a reference or processed image"""
    aspect_ratio: str = Field(..., description="Aspect ratio e.g. '3:4'")
    cropping_place: Optional[str] = Field(None, description="Where face is cropped, e.g. 'between eyes and nose'")
    product_categories: List[str] = Field(default_factory=list, description="Suggested categories from predefined list")
    image_width: int = Field(..., description="Image width in pixels")
    image_height: int = Field(..., description="Image height in pixels")
    resolution_dpi: Optional[int] = Field(None, description="Resolution in DPI")
    jpg_quality: Optional[int] = Field(None, description="Estimated JPEG quality (1-100)")
    background_color_r: int = Field(..., description="Background red channel (0-255)")
    background_color_g: int = Field(..., description="Background green channel (0-255)")
    background_color_b: int = Field(..., description="Background blue channel (0-255)")
    file_format: str = Field(..., description="File format: 'JPG', 'PNG', or 'WEBP'")
    bottom_pixels: Optional[int] = Field(None, description="Pixels from bottom to model's feet (front model only)")


class AnalyzeReferenceResponse(BaseModel):
    """Response from Gemini reference image analysis"""
    success: bool
    message: str
    analysis: Optional[GeminiAnalysisResult] = None


class ConfigCreateRequest(BaseModel):
    """Request to save a config after user has reviewed/edited the analysis"""
    marketplace_name: str
    category: str
    image_type: str
    reference_image_path: str
    # Editable fields (from GeminiAnalysisResult, user may have modified)
    aspect_ratio: str
    cropping_place: Optional[str] = None
    image_width: int
    image_height: int
    resolution_dpi: Optional[int] = None
    jpg_quality: Optional[int] = 95
    background_color_r: int
    background_color_g: int
    background_color_b: int
    file_format: str = "JPG"
    bottom_pixels: Optional[int] = None
