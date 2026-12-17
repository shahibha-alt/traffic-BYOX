"""FastAPI application for CampusFlow Traffic and Parking Analytics."""

from __future__ import annotations
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
# Resolve the repository root so API imports work when launched from the project directory.
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from src.api import functions  # noqa: E402


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Create or migrate the local database once when the service starts.
    functions.init_db()
    yield


# FastAPI metadata also supplies the interactive schema at /docs.
app = FastAPI(
    title="CampusFlow API",
    description="AI-Powered Traffic and Parking Analytics Backend",
    version="1.0.0",
    lifespan=lifespan,
)

# The web app runs on a different local port; restrict origins before public deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Basic service status endpoints.
@app.get("/")
def root() -> dict[str, str]:
    """Basic service metadata endpoint."""
    return {
        "service": "CampusFlow Backend",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


# Video upload, metadata, download, and analysis endpoints.
@app.post("/videos/upload")
def upload_video(
    file: UploadFile = File(...),
    category: Optional[str] = Form(default=None),
) -> dict[str, Any]:
    """Upload a traffic or parking video file and save metadata to SQLite."""
    try:
        return functions.save_uploaded_video(file, category=category)
    except ValueError as exc:
        # Invalid file types or categories are client errors.
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/videos")
def get_videos(
    category: Optional[str] = Query(default=None),
) -> dict[str, Any]:
    """Retrieve all uploaded videos."""
    try:
        videos = functions.list_videos(category=category)
        return {"count": len(videos), "videos": videos}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/videos/{video_id}")
def get_video(video_id: int) -> dict[str, Any]:
    """Retrieve details and latest analytics for a single video."""
    video = functions.get_video_details(video_id)
    if video is None:
        raise HTTPException(status_code=404, detail=f"Video {video_id} not found")
    return video


@app.get("/videos/{video_id}/file")
def get_video_file(video_id: int) -> FileResponse:
    """Stream or download the uploaded video file by ID."""
    try:
        video_path = functions.get_video_file_path(video_id)
    except FileNotFoundError as exc:
        # A missing database record or missing local file both make the resource unavailable.
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if video_path is None:
        raise HTTPException(status_code=404, detail=f"Video {video_id} not found")
    return FileResponse(video_path)


@app.post("/traffic/process/{video_id}")
def process_traffic_video(video_id: int) -> dict[str, Any]:
    """Run traffic analytics on an uploaded video."""
    try:
        return functions.process_traffic(video_id)
    except LookupError as exc:
        # Unknown IDs are not found; invalid or missing media cannot be processed.
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/parking/process/{video_id}")
def process_parking_video(
    video_id: int,
    total_spaces: int = Query(default=10, ge=1),
) -> dict[str, Any]:
    """Run parking occupancy analytics on an uploaded video."""
    try:
        return functions.process_parking(video_id, total_spaces=total_spaces)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Image upload, metadata, original/annotated file, and analysis endpoints.
@app.post("/images/upload")
async def upload_image(
    file: UploadFile = File(...),
    category: Optional[str] = Form(default=None),
) -> dict[str, Any]:
    """Upload a JPG, JPEG, or PNG image (max 10 MB) and save metadata to SQLite."""
    try:
        return await functions.save_uploaded_image(file, category=category)
    except functions.ImageTooLargeError as exc:
        # Use 413 to distinguish the configured upload-size limit from other invalid input.
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/images/upload-batch")
async def upload_images_batch(
    files: list[UploadFile] = File(...),
    category: Optional[str] = Form(default=None),
) -> dict[str, Any]:
    """Upload multiple JPG, JPEG, or PNG image samples (max 10 MB each)."""
    try:
        return await functions.save_uploaded_images(files, category=category)
    except functions.ImageTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/images")
def get_images(
    category: Optional[str] = Query(default=None),
) -> dict[str, Any]:
    """List all uploaded images."""
    try:
        images = functions.list_images(category=category)
        return {"count": len(images), "images": images}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/images/{image_id}")
def get_image(image_id: str) -> dict[str, Any]:
    """Retrieve metadata and latest analytics for a single uploaded image."""
    image = functions.get_image_details(image_id)
    if image is None:
        raise HTTPException(status_code=404, detail=f"Image {image_id} not found")
    return image


@app.get("/images/{image_id}/file")
def get_image_file(image_id: str) -> FileResponse:
    """View or download the uploaded image file by ID."""
    try:
        image_path = functions.get_image_file_path(image_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if image_path is None:
        raise HTTPException(status_code=404, detail=f"Image {image_id} not found")
    return FileResponse(image_path)


@app.get("/images/{image_id}/annotated")
def get_annotated_image(image_id: str) -> FileResponse:
    """Serve the uploaded image with per-class bounding boxes drawn."""
    try:
        image_path = functions.get_annotated_image_path(image_id)
    except (FileNotFoundError, ValueError) as exc:
        # The annotated representation may be unavailable even when the image record exists.
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if image_path is None:
        raise HTTPException(status_code=404, detail=f"Image {image_id} not found")
    return FileResponse(image_path)


# Computed cross-media summary for the dashboard's charts and KPIs.
@app.get("/analytics/summary")
def analytics_summary() -> dict[str, Any]:
    """Return actual computed traffic and parking analytics across uploaded media."""
    return functions.get_analytics_summary()


# On-demand traffic and parking processing endpoints for uploaded images.
@app.post("/traffic/process-image/{image_id}")
def process_traffic_image(image_id: str) -> dict[str, Any]:
    """Run YOLO vehicle detection on an uploaded image."""
    try:
        return functions.process_traffic_image(image_id)
    except LookupError as exc:
        # Keep not-found responses distinct from processing/input errors.
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/parking/process-image/{image_id}")
def process_parking_image(
    image_id: str,
    total_spaces: int = Query(default=10, ge=1),
) -> dict[str, Any]:
    """Run parking occupancy analytics on an uploaded image."""
    try:
        return functions.process_parking_image(image_id, total_spaces=total_spaces)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
