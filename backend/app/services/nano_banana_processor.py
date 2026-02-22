"""
Nano Banana Pro Image Processing Service.
Uses Google Gemini's image generation to transform product images
to match marketplace styling from reference examples.
"""

from typing import Dict, List, Tuple
from PIL import Image
import numpy as np
from pathlib import Path
from google import genai
from google.genai import types
import io
import time
from app.config import settings


# Supported API aspect ratios mapped to their decimal values
ASPECT_RATIOS = {
    "1:1": 1.0,
    "4:5": 0.8,
    "3:4": 0.75,
    "2:3": 0.667,
    "9:16": 0.5625,
    "5:4": 1.25,
    "4:3": 1.333,
    "3:2": 1.5,
    "16:9": 1.778,
    "21:9": 2.333,
}


class NanoBananaProcessor:
    def __init__(self):
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY not set. Add it to .env")
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.model_name = "gemini-3-pro-image-preview"
        self.fallback_model_name = "gemini-2.5-flash-image"
        print("[NanoBananaProcessor] Initialized")

    def process_image(
        self,
        input_path: str,
        config: Dict,
        output_path: str,
        example_image_paths: List[str] = None,
    ) -> Dict:
        start_time = time.time()
        requirements = config.get("image_requirements", config)

        # Load product image
        product_img = Image.open(input_path).convert("RGB")
        print(f"[NanoBanana] Product image: {product_img.size}")

        # Load reference images
        if not example_image_paths:
            example_image_paths = config.get("example_images", [])
        reference_images = self._load_reference_images(example_image_paths)
        print(f"[NanoBanana] Loaded {len(reference_images)} reference images")

        if len(reference_images) < 1:
            raise ValueError("At least 1 reference image required")

        # Get target dimensions directly from reference images
        target_w, target_h = self._get_target_dimensions(reference_images)
        aspect_ratio, image_size = self._get_api_image_config(target_w, target_h)
        print(f"[NanoBanana] Target: {target_w}x{target_h}, API: {aspect_ratio} @ {image_size}")

        # Create background color swatch image from config
        target_bg = config.get("target_background_color")
        color_swatch = None
        if target_bg:
            color_swatch = Image.new("RGB", (64, 64), target_bg)
            print(f"[NanoBanana] Color swatch created: RGB{target_bg}")

        # Build prompt with reference image measurements
        prompt = self._build_prompt(config, reference_images, has_swatch=color_swatch is not None)

        # Generate via Nano Banana Pro
        generated_img, model_used = self._generate(
            reference_images, product_img, prompt, aspect_ratio, image_size,
            color_swatch=color_swatch,
        )
        print(f"[NanoBanana] Generated: {generated_img.size} (model: {model_used})")

        # Crop to exact target dimensions
        final_img = self._crop_to_exact(generated_img, target_w, target_h)
        print(f"[NanoBanana] Final: {final_img.size}")

        # Save
        format_config = requirements.get("format", {})
        self._save_output(final_img, output_path, format_config)

        processing_time = int((time.time() - start_time) * 1000)
        print(f"[NanoBanana] Done in {processing_time}ms -> {output_path}")

        return {
            "success": True,
            "output_path": str(output_path),
            "original_size": product_img.size,
            "final_size": final_img.size,
            "format": format_config.get("file_type", "JPEG"),
            "model_used": model_used,
            "processing_time_ms": processing_time,
        }

    def _load_reference_images(
        self, paths: List[str], max_count: int = 3
    ) -> List[Image.Image]:
        images = []
        for path in paths[:max_count]:
            p = Path(path)
            if p.exists():
                images.append(Image.open(str(p)).convert("RGB"))
        return images

    def _get_target_dimensions(
        self, reference_images: List[Image.Image]
    ) -> Tuple[int, int]:
        """Get target dimensions directly from the first reference image."""
        if reference_images:
            return reference_images[0].size
        return 1496, 2048  # Default

    def _get_api_image_config(
        self, target_w: int, target_h: int
    ) -> Tuple[str, str]:
        """Map target dimensions to closest API aspect ratio and resolution."""
        target_ratio = target_w / target_h

        # Find closest supported aspect ratio
        best_ratio = "3:4"
        best_diff = float("inf")
        for ratio_str, ratio_val in ASPECT_RATIOS.items():
            diff = abs(ratio_val - target_ratio)
            if diff < best_diff:
                best_diff = diff
                best_ratio = ratio_str

        # Pick resolution based on target size
        max_dim = max(target_w, target_h)
        if max_dim <= 1024:
            image_size = "1K"
        elif max_dim <= 2048:
            image_size = "2K"
        else:
            image_size = "4K"

        return best_ratio, image_size

    def _sample_bg_color(self, images: List[Image.Image]) -> str:
        """Sample corner pixels from all reference images, average for exact background color."""
        all_pixels = []
        for img in images:
            w, h = img.size
            for x, y in [(5, 5), (w-6, 5), (5, h-6), (w-6, h-6),
                          (15, 15), (w-16, 15), (15, h-16), (w-16, h-16)]:
                all_pixels.append(img.getpixel((x, y))[:3])
        r = round(sum(p[0] for p in all_pixels) / len(all_pixels))
        g = round(sum(p[1] for p in all_pixels) / len(all_pixels))
        b = round(sum(p[2] for p in all_pixels) / len(all_pixels))
        return "#{:02x}{:02x}{:02x}".format(r, g, b)

    def _build_prompt(self, config: Dict, reference_images: List[Image.Image], has_swatch: bool = False) -> str:
        image_type = config.get("image_type", "")
        bottom_pixels = config.get("bottom_pixels")
        num_references = len(reference_images)

        # Use background color from config (user-approved values) if available,
        # otherwise fall back to sampling from reference image corners
        target_bg = config.get("target_background_color")
        if target_bg:
            r, g, b = target_bg
        else:
            bg_hex = self._sample_bg_color(reference_images)
            r, g, b = int(bg_hex[1:3], 16), int(bg_hex[3:5], 16), int(bg_hex[5:7], 16)
        bg_hex = "#{:02x}{:02x}{:02x}".format(r, g, b)
        ref_w, ref_h = reference_images[0].size
        print(f"[NanoBanana] Config BG color: {bg_hex} (RGB: {r},{g},{b}), size: {ref_w}x{ref_h}")

        # Bottom pixels instruction for model front images
        bottom_instruction = ""
        if bottom_pixels and image_type == "model_front":
            bottom_instruction = f"\n- CRITICAL: There must be EXACTLY {bottom_pixels} pixels of empty background between the bottom of the model's feet/shoes and the bottom edge of the image."
            print(f"[NanoBanana] Bottom pixels target: {bottom_pixels}px")

        # Model vs flatlay specific instructions
        if "model" in image_type:
            type_section = f"""MODEL IMAGE RULES:
- Crop the model's head between the eyes and nose (mouth/chin visible, eyes NOT visible).
- The model's feet/shoes MUST be fully visible.{bottom_instruction}
- The model must be centered horizontally in the frame.
- Keep the model's full body, pose, clothing, and accessories exactly as in the product photo."""
        else:
            type_section = """FLAT-LAY RULES:
- Remove any existing background from the product image, keeping ONLY the garment.
- Center the garment horizontally and vertically."""

        total_images = 1 + (1 if has_swatch else 0)
        swatch_section = ""
        swatch_rule = ""
        if has_swatch:
            swatch_section = f"\nIMAGE 2 (SMALL IMAGE): A solid color swatch showing the EXACT background color to use."
            swatch_rule = f"\n   - IMAGE 2 is a solid color swatch — the background must match this swatch EXACTLY, pixel for pixel."

        prompt = f"""I am providing {total_images} image{"s" if total_images > 1 else ""}.

IMAGE 1: THE PRODUCT PHOTO to process. Extract the subject from this image and reframe it.{swatch_section}

INSTRUCTIONS:

1. BACKGROUND COLOR — THIS IS THE MOST IMPORTANT RULE:
   The background MUST be EXACTLY RGB({r}, {g}, {b}) which is hex {bg_hex}.{swatch_rule}
   - Every single background pixel must be EXACTLY R={r}, G={g}, B={b}. Not approximately, not close — EXACTLY these values.
   - Do NOT round, shift, or approximate. The EXACT decimal values are: Red={r}, Green={g}, Blue={b}.
   - The background must be one single flat solid color with ZERO variation, ZERO gradients, ZERO noise, ZERO texture.
   - If you sample any background pixel, it must read exactly ({r}, {g}, {b}).

2. RESOLUTION: Output must be {ref_w}x{ref_h} pixels.

3. FRAMING:
   - Center the subject horizontally in the frame.
   - The subject should occupy approximately 85-90% of the frame height.

4. {type_section}

5. LIGHTING & SHADOWS — VERY IMPORTANT:
   - Do NOT add any shadows anywhere — no floor shadows, no drop shadows, no cast shadows, no ambient shadows.
   - Do NOT add any studio lighting, side lighting, rim lighting, or highlights.
   - Do NOT brighten or add light to any side of the model/object. No bright edges, no light falloff.
   - If the original product photo has uneven lighting on the subject (e.g. one side brighter than the other, harsh highlights, strong directional light), normalize and balance it so the subject has even, neutral lighting across all sides.
   - The ENTIRE background must be the SAME flat color everywhere. No darker areas near the floor/bottom, no lighter areas near the top, no gradients of any kind.
   - Every single pixel of the background must be identical: RGB({r}, {g}, {b}). No exceptions.

CRITICAL REMINDERS:
- Preserve EVERY detail from the PRODUCT photo - color, pattern, texture, shape. If the subject has uneven or directional lighting, balance it to be even and neutral.
- The background is ONE single uniform color with NO variation whatsoever. No shadows on the floor. No gradients.
- BACKGROUND COLOR MUST BE EXACTLY RGB({r}, {g}, {b}). This is non-negotiable."""

        return prompt

    def _call_model(
        self,
        model_name: str,
        contents: list,
        aspect_ratio: str,
        image_size: str,
    ) -> Image.Image:
        response = self.client.models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                image_config=types.ImageConfig(
                    aspect_ratio=aspect_ratio,
                    image_size=image_size,
                ),
            ),
        )

        for part in response.candidates[0].content.parts:
            if part.inline_data is not None:
                img = Image.open(
                    io.BytesIO(part.inline_data.data)
                ).convert("RGB")
                return img

        raise ValueError("No image in API response")

    def _generate(
        self,
        reference_images: List[Image.Image],
        product_image: Image.Image,
        prompt: str,
        aspect_ratio: str,
        image_size: str,
        max_retries: int = 2,
        color_swatch: Image.Image = None,
    ) -> Image.Image:
        contents = []
        # Reference images are NOT sent — Gemini copies them instead of the product
        contents.append(product_image)
        if color_swatch:
            contents.append(color_swatch)
        contents.append(prompt)

        models_to_try = [self.model_name, self.fallback_model_name]

        for model in models_to_try:
            for attempt in range(max_retries + 1):
                try:
                    print(f"[NanoBanana] Trying {model} (attempt {attempt+1}/{max_retries+1})")
                    img = self._call_model(model, contents, aspect_ratio, image_size)
                    return img, model
                except Exception as e:
                    is_unavailable = "503" in str(e) or "UNAVAILABLE" in str(e) or "overloaded" in str(e).lower()
                    if is_unavailable and model != self.fallback_model_name:
                        print(f"[NanoBanana] {model} unavailable, falling back to {self.fallback_model_name}")
                        break  # skip remaining retries, jump to fallback model
                    if attempt < max_retries:
                        wait = 2 ** (attempt + 1)
                        print(f"[NanoBanana] Attempt {attempt+1} failed: {e}. Retrying in {wait}s...")
                        time.sleep(wait)
                    else:
                        last_error = e

        raise RuntimeError(f"All models failed. Last error: {last_error}")

    def _crop_to_exact(
        self, img: Image.Image, target_w: int, target_h: int
    ) -> Image.Image:
        """Resize down to fit, then minimal center crop to exact target dimensions."""
        w, h = img.size
        if w == target_w and h == target_h:
            return img

        # Scale down (or up) so the image just covers the target area
        # Use max scale to ensure both dimensions are >= target
        scale = max(target_w / w, target_h / h)
        new_w = int(w * scale)
        new_h = int(h * scale)
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

        # Minimal center crop (only a few pixels if aspect ratios are close)
        left = (new_w - target_w) // 2
        top = (new_h - target_h) // 2
        print(f"[NanoBanana] Resize {w}x{h} -> {new_w}x{new_h}, crop {left}px sides / {top}px top+bottom")
        return img.crop((left, top, left + target_w, top + target_h))

    def _snap_background_color(
        self, img: Image.Image, target_rgb: Tuple[int, int, int], tolerance: int = 15
    ) -> Image.Image:
        """Replace near-match background pixels with the exact target RGB color."""
        arr = np.array(img)
        target = np.array(target_rgb, dtype=np.uint8)
        diff = np.abs(arr.astype(np.int16) - target.astype(np.int16))
        mask = np.all(diff <= tolerance, axis=2)
        arr[mask] = target
        replaced = int(np.sum(mask))
        total = arr.shape[0] * arr.shape[1]
        print(f"[NanoBanana] Background snap: {replaced}/{total} pixels ({100*replaced/total:.1f}%) snapped to RGB{target_rgb}")
        return Image.fromarray(arr)

    def _save_output(self, img: Image.Image, output_path: str, format_config: Dict):
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        file_type = format_config.get("file_type", "JPEG").upper()
        quality = format_config.get("quality", 95)

        if file_type == "PNG":
            img.save(output_path, "PNG", optimize=True)
        elif file_type == "WEBP":
            img.save(output_path, "WEBP", quality=quality)
        else:  # JPEG or JPG — Pillow always uses "JPEG" as the format string
            img.convert("RGB").save(output_path, "JPEG", quality=quality)


# Singleton
_instance = None


def get_nano_banana_processor() -> NanoBananaProcessor:
    global _instance
    if _instance is None:
        _instance = NanoBananaProcessor()
    return _instance
