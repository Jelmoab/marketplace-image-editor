"""
Proof of concept: Nano Banana Pro for marketplace image processing.
Tests consistency by running the same image 3 times with the same prompt + examples.
"""
import os
import sys
from pathlib import Path
from PIL import Image
from google import genai
from google.genai import types

# --- CONFIG ---
API_KEY = os.environ.get("GEMINI_API_KEY", "")
if not API_KEY:
    print("ERROR: Set GEMINI_API_KEY environment variable")
    print("  export GEMINI_API_KEY='your-key-here'")
    sys.exit(1)

# Latest product image to process
PRODUCT_IMAGE = "storage/uploads/job_20260215_190752_cos.avif_input.avif"

# Latest marketplace example images (reference for styling)
EXAMPLE_DIR = None
# Find the most recent example directory
examples_root = Path("storage/examples")
if examples_root.exists():
    dirs = sorted(examples_root.iterdir(), key=lambda d: d.name, reverse=True)
    for d in dirs:
        pngs = list(d.glob("*.png"))
        webps = list(d.glob("*.webp"))
        if pngs or webps:
            EXAMPLE_DIR = d
            break

if not EXAMPLE_DIR:
    print("ERROR: No example images found")
    sys.exit(1)

print(f"Product image: {PRODUCT_IMAGE}")
print(f"Example dir: {EXAMPLE_DIR}")

# Load images
product_img = Image.open(PRODUCT_IMAGE)
print(f"Product image size: {product_img.size}")

example_images = []
for f in sorted(EXAMPLE_DIR.iterdir()):
    if f.suffix.lower() in ('.png', '.webp', '.jpg', '.jpeg'):
        img = Image.open(f)
        example_images.append(img)
        print(f"Example image: {f.name} ({img.size})")

if not example_images:
    print("ERROR: No example images loaded")
    sys.exit(1)

# Use first 2 examples as reference (API supports up to 14 images)
reference_images = example_images[:2]

# --- BUILD PROMPT ---
prompt = """You are a professional fashion e-commerce image editor.

I am providing 3 images:
- Image 1 and Image 2 are STYLE REFERENCE images. They show the layout, background color, positioning, and framing style I want. DO NOT copy the garments from these images.
- Image 3 is my PRODUCT photo. It shows the ACTUAL garment I need you to process. This is a completely different garment from the reference images.

Your task:
1. Look at Image 3 (the product photo) and identify the garment being worn/shown. PRESERVE this exact garment - its color, texture, shape, and all details.
2. Remove the background and any model/mannequin from Image 3, keeping ONLY the garment.
3. Place this EXACT garment (from Image 3) onto a clean background, using the STYLE from Images 1 and 2:
   - Same background color as the reference images
   - Same positioning and framing (how much space above, below, left, right)
   - Same shadow style if present
   - Same overall composition

CRITICAL RULES:
- The OUTPUT must show the garment from Image 3, NOT the garments from Images 1 or 2
- Preserve every detail of the original garment: color, pattern, texture, shape
- Only copy the STYLE (background, layout, framing) from the reference images
- Output dimensions: 1496x2048 pixels"""

# --- INITIALIZE CLIENT ---
client = genai.Client(api_key=API_KEY)

# --- RUN 3 TIMES FOR CONSISTENCY TEST ---
output_dir = Path("storage/processed/poc_nanobanana")
output_dir.mkdir(parents=True, exist_ok=True)

for run in range(1, 4):
    print(f"\n{'='*50}")
    print(f"Run {run}/3")
    print(f"{'='*50}")

    try:
        # Build content: reference images + product image + prompt
        contents = []
        for i, ref_img in enumerate(reference_images):
            contents.append(ref_img)
        contents.append(product_img)
        contents.append(prompt)

        response = client.models.generate_content(
            model="nano-banana-pro-preview",
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
            ),
        )

        # Extract the generated image
        image_saved = False
        for part in response.candidates[0].content.parts:
            if part.inline_data is not None:
                # Save the image
                import base64
                img_data = part.inline_data.data
                img = Image.open(__import__('io').BytesIO(img_data))
                output_path = output_dir / f"run_{run}.png"
                img.save(str(output_path))
                print(f"Saved: {output_path} ({img.size})")
                image_saved = True
            elif part.text is not None:
                print(f"Model response: {part.text[:200]}")

        if not image_saved:
            print(f"WARNING: Run {run} did not produce an image")

    except Exception as e:
        print(f"ERROR in run {run}: {e}")

print(f"\nDone! Check outputs in: {output_dir}")
print("Compare the 3 images to assess consistency.")
