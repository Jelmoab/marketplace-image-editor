"""
API Routes for Marketplace Image Editor
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Form, Body, Request
from fastapi.responses import FileResponse
from typing import Optional

from app.rate_limit import limiter
import os
import json
from pathlib import Path
import shutil
from datetime import datetime

from app.config import settings
from app.services.gemini_analyzer import get_gemini_analyzer
from app.services.nano_banana_processor import get_nano_banana_processor
from app.models.marketplace import (
    VALID_CATEGORIES,
    GeminiAnalysisResult,
    AnalyzeReferenceResponse,
    ConfigCreateRequest,
)
from app.database import SessionLocal, ImageType, Configuration, Job

router = APIRouter()

# Storage directories
STORAGE_DIR = Path(__file__).parent.parent.parent / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
REFERENCES_DIR = STORAGE_DIR / "references"
PROCESSED_DIR = STORAGE_DIR / "processed"

# Ensure directories exist
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
REFERENCES_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def get_file_url(file_path: str) -> str:
    """Convert file path to accessible URL (relative path for same-origin serving)"""
    path_obj = Path(file_path)
    relative_path = path_obj.relative_to(STORAGE_DIR)
    return f"/storage/{relative_path.as_posix()}"


# ─── Health ───────────────────────────────────────────────────────────────────

@router.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "marketplace-image-editor-api",
        "version": "2.0.0"
    }


# ─── Categories (predefined list) ────────────────────────────────────────────

@router.get("/api/categories")
async def get_categories():
    """Return the predefined product category list."""
    return {
        "categories": [
            {"name": c, "display_name": c.capitalize()}
            for c in VALID_CATEGORIES
        ]
    }


# ─── Image Types ──────────────────────────────────────────────────────────────

@router.get("/api/image-types")
async def get_image_types():
    """Get all image types."""
    db = SessionLocal()
    try:
        image_types = db.query(ImageType).all()
        return {
            "image_types": [
                {
                    "id": it.id,
                    "name": it.name,
                    "display_name": it.display_name,
                    "description": it.description
                }
                for it in image_types
            ]
        }
    finally:
        db.close()


# ─── Config Creation Flow ────────────────────────────────────────────────────

@router.post("/api/configs/upload-reference")
async def upload_reference_image(
    marketplace_name: str = Form(...),
    category: str = Form(...),
    image_type_id: int = Form(...),
    file: UploadFile = File(...)
):
    """
    Upload a single reference image for Gemini analysis.
    Saves the file and returns the path + metadata.
    """
    # Validate category
    if category not in VALID_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Must be one of: {VALID_CATEGORIES}")

    db = SessionLocal()
    try:
        image_type = db.query(ImageType).filter(ImageType.id == image_type_id).first()
        if not image_type:
            raise HTTPException(status_code=404, detail="Image Type not found")

        # Save reference image
        marketplace_slug = marketplace_name.lower().replace(" ", "_").replace(".", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ref_dir = REFERENCES_DIR / f"{marketplace_slug}_{category}_{image_type.name}_{timestamp}"
        ref_dir.mkdir(parents=True, exist_ok=True)

        file_path = ref_dir / f"reference{Path(file.filename).suffix}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        return {
            "success": True,
            "reference_image_path": str(file_path),
            "reference_image_url": get_file_url(str(file_path)),
            "marketplace_name": marketplace_name,
            "category": category,
            "image_type": image_type.name,
            "image_type_display": image_type.display_name,
        }

    finally:
        db.close()


@router.post("/api/configs/analyze-reference", response_model=AnalyzeReferenceResponse)
@limiter.limit("5/minute")
async def analyze_reference(request: Request, body: dict = Body(...)):
    """
    Send the reference image to Gemini 2.5 Pro for analysis.
    Returns structured attributes that the user can edit.
    """
    reference_image_path = body.get("reference_image_path")
    image_type = body.get("image_type", "")

    if not reference_image_path or not Path(reference_image_path).exists():
        raise HTTPException(status_code=404, detail="Reference image not found")

    try:
        analyzer = get_gemini_analyzer()
        result = analyzer.analyze_reference_image(reference_image_path, image_type)

        return AnalyzeReferenceResponse(
            success=True,
            message="Analysis complete",
            analysis=result,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/api/configs/create")
async def create_config(config: ConfigCreateRequest = Body(...)):
    """
    Save a configuration after user has reviewed/edited the Gemini analysis.
    """
    # Validate category
    if config.category not in VALID_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Must be one of: {VALID_CATEGORIES}")

    db = SessionLocal()
    try:
        # Look up image type
        image_type = db.query(ImageType).filter(ImageType.name == config.image_type).first()
        if not image_type:
            raise HTTPException(status_code=404, detail="Image Type not found")

        # Generate config ID
        marketplace_slug = config.marketplace_name.lower().replace(" ", "_").replace(".", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        config_id = f"{marketplace_slug}_{config.category}_{config.image_type}_{timestamp}"

        # Check if config already exists
        existing = db.query(Configuration).filter(Configuration.id == config_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Configuration ID already exists")

        # Store the config fields as JSON
        config_data = config.model_dump()
        config_json = json.dumps(config_data)

        new_config = Configuration(
            id=config_id,
            marketplace_name=config.marketplace_name,
            category=config.category,
            image_type_id=image_type.id,
            reference_image_path=config.reference_image_path,
            config_json=config_json,
        )

        db.add(new_config)
        db.commit()

        return {
            "success": True,
            "message": "Configuration created successfully",
            "config_id": config_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create config: {str(e)}")
    finally:
        db.close()


# ─── Config Management ────────────────────────────────────────────────────────

@router.get("/api/configs")
async def get_configs(
    marketplace_name: Optional[str] = None,
    category: Optional[str] = None,
    image_type_id: Optional[int] = None,
):
    """Get all configurations with optional filtering."""
    db = SessionLocal()
    try:
        query = db.query(Configuration)

        if marketplace_name:
            query = query.filter(Configuration.marketplace_name == marketplace_name)
        if category:
            query = query.filter(Configuration.category == category)
        if image_type_id:
            query = query.filter(Configuration.image_type_id == image_type_id)

        configs = query.all()

        return {
            "configs": [
                {
                    "config_id": cfg.id,
                    "marketplace_name": cfg.marketplace_name,
                    "category": cfg.category,
                    "image_type": cfg.image_type.name,
                    "image_type_display": cfg.image_type.display_name,
                    "image_type_id": cfg.image_type_id,
                    "reference_image_url": get_file_url(cfg.reference_image_path),
                    "created_at": cfg.created_at.isoformat(),
                    "config": json.loads(cfg.config_json),
                }
                for cfg in configs
            ]
        }

    finally:
        db.close()


@router.get("/api/configs/{config_id}")
async def get_config(config_id: str):
    """Get a specific configuration by ID."""
    db = SessionLocal()
    try:
        config = db.query(Configuration).filter(Configuration.id == config_id).first()
        if not config:
            raise HTTPException(status_code=404, detail="Configuration not found")

        return {
            "config_id": config.id,
            "marketplace_name": config.marketplace_name,
            "category": config.category,
            "image_type": config.image_type.name,
            "image_type_display": config.image_type.display_name,
            "image_type_id": config.image_type_id,
            "reference_image_path": config.reference_image_path,
            "reference_image_url": get_file_url(config.reference_image_path),
            "created_at": config.created_at.isoformat(),
            "config": json.loads(config.config_json),
        }

    finally:
        db.close()


@router.put("/api/configs/{config_id}")
async def update_config(config_id: str, body: dict = Body(...)):
    """Update an existing configuration's editable fields."""
    db = SessionLocal()
    try:
        config = db.query(Configuration).filter(Configuration.id == config_id).first()
        if not config:
            raise HTTPException(status_code=404, detail="Configuration not found")

        # Load existing config, merge updates
        config_data = json.loads(config.config_json)
        editable_fields = [
            "aspect_ratio", "cropping_place", "image_width", "image_height",
            "resolution_dpi", "jpg_quality", "background_color_r",
            "background_color_g", "background_color_b", "file_format",
            "bottom_pixels",
        ]
        for field in editable_fields:
            if field in body:
                config_data[field] = body[field]

        config.config_json = json.dumps(config_data)
        config.updated_at = datetime.now()
        db.commit()

        return {
            "success": True,
            "message": f"Configuration '{config_id}' updated",
            "config_id": config_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update config: {str(e)}")
    finally:
        db.close()


@router.delete("/api/configs/{config_id}")
async def delete_config(config_id: str):
    """Delete a configuration and its reference image."""
    db = SessionLocal()
    try:
        config = db.query(Configuration).filter(Configuration.id == config_id).first()
        if not config:
            raise HTTPException(status_code=404, detail="Configuration not found")

        # Delete associated jobs first
        db.query(Job).filter(Job.config_id == config_id).delete()

        # Delete reference image file
        ref_path = Path(config.reference_image_path)
        if ref_path.exists():
            # Delete the parent directory (contains just this reference)
            shutil.rmtree(ref_path.parent, ignore_errors=True)

        db.delete(config)
        db.commit()

        return {"success": True, "message": f"Configuration '{config_id}' deleted"}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete config: {str(e)}")
    finally:
        db.close()


# ─── Image Processing ────────────────────────────────────────────────────────

@router.post("/api/process/single")
@limiter.limit("3/minute")
async def process_single_image(
    request: Request,
    file: UploadFile = File(...),
    config_id: str = Form(...)
):
    """
    Process a single image using nano-banana-pro, then analyze the output with Gemini 2.5 Pro.
    """
    db = SessionLocal()
    try:
        # Get configuration
        config = db.query(Configuration).filter(Configuration.id == config_id).first()
        if not config:
            raise HTTPException(status_code=404, detail="Configuration not found")

        config_data = json.loads(config.config_json)

        # Create job ID
        job_id = f"job_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"

        # Save uploaded file
        input_path = UPLOADS_DIR / f"{job_id}_input{Path(file.filename).suffix}"
        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Create output path
        file_format = config_data.get("file_format", "JPEG")
        output_ext = '.jpg' if file_format in ('JPEG', 'JPG') else f'.{file_format.lower()}'
        output_path = PROCESSED_DIR / f"{job_id}_output{output_ext}"

        # Create job record
        job = Job(
            id=job_id,
            config_id=config_id,
            original_filename=file.filename,
            status="processing",
            input_path=str(input_path)
        )
        db.add(job)
        db.commit()

        # Build config dict in the format nano_banana_processor expects
        processor_config = {
            "image_type": config.image_type.name,
            "image_requirements": {
                "dimensions": {
                    "width": config_data.get("image_width", 1496),
                    "height": config_data.get("image_height", 2048),
                    "aspect_ratio": config_data.get("aspect_ratio", "3:4"),
                },
                "format": {
                    "file_type": config_data.get("file_format", "JPEG"),
                    "quality": config_data.get("jpg_quality", 95),
                },
            },
            "bottom_pixels": config_data.get("bottom_pixels"),
            "target_background_color": (
                config_data.get("background_color_r", 255),
                config_data.get("background_color_g", 255),
                config_data.get("background_color_b", 255),
            ),
        }

        # Process image with nano-banana-pro
        start_time = datetime.now()
        processor = get_nano_banana_processor()
        result = processor.process_image(
            str(input_path),
            processor_config,
            str(output_path),
            example_image_paths=[config.reference_image_path],
        )
        end_time = datetime.now()
        processing_time_ms = int((end_time - start_time).total_seconds() * 1000)

        # Update job
        job.status = "completed"
        job.output_path = str(output_path)
        job.completed_at = end_time
        job.processing_time_ms = processing_time_ms
        db.commit()

        # Post-processing analysis with Gemini 2.5 Pro (temporarily disabled)
        # output_analysis = None
        # try:
        #     analyzer = get_gemini_analyzer()
        #     output_analysis = analyzer.analyze_processed_image(
        #         str(output_path), config.image_type.name
        #     )
        #     output_analysis = output_analysis.model_dump()
        # except Exception as e:
        #     print(f"[Warning] Post-processing analysis failed: {e}")

        return {
            "success": True,
            "job_id": job_id,
            "output_path": str(output_path),
            "output_url": get_file_url(str(output_path)),
            "processing_time_ms": processing_time_ms,
            "original_size": list(result["original_size"]),
            "final_size": list(result["final_size"]),
            "output_analysis": None,
            "config_used": config_data,
            "model_used": result.get("model_used"),
        }

    except HTTPException:
        raise
    except Exception as e:
        if 'job' in locals():
            job.status = "failed"
            job.error_message = str(e)
            db.commit()
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
    finally:
        db.close()


@router.post("/api/process/batch")
@limiter.limit("1/minute")
async def process_batch_images(
    request: Request,
    files: list[UploadFile] = File(...),
    config_id: str = Form(...)
):
    """Process multiple images using the same configuration."""
    db = SessionLocal()
    try:
        config = db.query(Configuration).filter(Configuration.id == config_id).first()
        if not config:
            raise HTTPException(status_code=404, detail="Configuration not found")

        config_data = json.loads(config.config_json)

        # Build config dict for nano_banana_processor
        processor_config = {
            "image_type": config.image_type.name,
            "image_requirements": {
                "dimensions": {
                    "width": config_data.get("image_width", 1496),
                    "height": config_data.get("image_height", 2048),
                    "aspect_ratio": config_data.get("aspect_ratio", "3:4"),
                },
                "format": {
                    "file_type": config_data.get("file_format", "JPEG"),
                    "quality": config_data.get("jpg_quality", 95),
                },
            },
            "bottom_pixels": config_data.get("bottom_pixels"),
            "target_background_color": (
                config_data.get("background_color_r", 255),
                config_data.get("background_color_g", 255),
                config_data.get("background_color_b", 255),
            ),
        }

        results = []
        for file in files:
            try:
                job_id = f"job_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{file.filename}"

                input_path = UPLOADS_DIR / f"{job_id}_input{Path(file.filename).suffix}"
                with open(input_path, "wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)

                file_format = config_data.get("file_format", "JPEG")
                output_ext = '.jpg' if file_format in ('JPEG', 'JPG') else f'.{file_format.lower()}'
                output_path = PROCESSED_DIR / f"{job_id}_output{output_ext}"

                job = Job(
                    id=job_id,
                    config_id=config_id,
                    original_filename=file.filename,
                    status="processing",
                    input_path=str(input_path)
                )
                db.add(job)
                db.commit()

                start_time = datetime.now()
                processor = get_nano_banana_processor()
                result = processor.process_image(
                    str(input_path),
                    processor_config,
                    str(output_path),
                    example_image_paths=[config.reference_image_path],
                )
                end_time = datetime.now()
                processing_time_ms = int((end_time - start_time).total_seconds() * 1000)

                job.status = "completed"
                job.output_path = str(output_path)
                job.completed_at = end_time
                job.processing_time_ms = processing_time_ms
                db.commit()

                # Post-processing analysis (temporarily disabled)
                # output_analysis = None
                # try:
                #     analyzer = get_gemini_analyzer()
                #     output_analysis = analyzer.analyze_processed_image(
                #         str(output_path), config.image_type.name
                #     )
                #     output_analysis = output_analysis.model_dump()
                # except Exception as e:
                #     print(f"[Warning] Post-processing analysis failed for {file.filename}: {e}")

                results.append({
                    "success": True,
                    "filename": file.filename,
                    "job_id": job_id,
                    "output_url": get_file_url(str(output_path)),
                    "processing_time_ms": processing_time_ms,
                    "output_analysis": None,
                    "model_used": result.get("model_used"),
                })

            except Exception as e:
                if 'job' in locals():
                    job.status = "failed"
                    job.error_message = str(e)
                    db.commit()

                results.append({
                    "success": False,
                    "filename": file.filename,
                    "error": str(e)
                })

        successful = sum(1 for r in results if r["success"])
        return {
            "total": len(results),
            "successful": successful,
            "failed": len(results) - successful,
            "results": results,
            "config_used": config_data,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch processing failed: {str(e)}")
    finally:
        db.close()


# ─── Jobs ─────────────────────────────────────────────────────────────────────

@router.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str):
    """Get status and details of a processing job."""
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        return {
            "job_id": job.id,
            "config_id": job.config_id,
            "original_filename": job.original_filename,
            "status": job.status,
            "created_at": job.created_at.isoformat(),
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "processing_time_ms": job.processing_time_ms,
            "input_path": job.input_path,
            "output_path": job.output_path,
            "output_url": get_file_url(job.output_path) if job.output_path else None,
            "error_message": job.error_message
        }

    finally:
        db.close()


@router.get("/api/download/{job_id}")
async def download_processed_image(job_id: str):
    """Download the processed image for a job."""
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.status != "completed":
            raise HTTPException(status_code=400, detail=f"Job is {job.status}, not completed")

        if not job.output_path or not os.path.exists(job.output_path):
            raise HTTPException(status_code=404, detail="Output file not found")

        original_name = Path(job.original_filename).stem
        output_ext = Path(job.output_path).suffix
        download_filename = f"{original_name}_processed{output_ext}"

        return FileResponse(
            path=job.output_path,
            media_type="application/octet-stream",
            filename=download_filename
        )

    finally:
        db.close()
