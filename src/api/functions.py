"""Database and processing helpers for the CampusFlow FastAPI backend."""

from __future__ import annotations
import json
import os
import shutil
import sqlite3
import sys
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from fastapi import UploadFile

API_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = API_DIR.parents[1]
DB_PATH = PROJECT_ROOT / "data" / "campusflow.db"
UPLOADS_DIR = PROJECT_ROOT / "data" / "uploads"
IMAGES_DIR = UPLOADS_DIR / "images"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.vision.parking_analyzer import (  # noqa: E402
    analyze_parking_image,
    analyze_parking_video,
)
from src.vision.traffic_analyzer import (  # noqa: E402
    analyze_traffic_image,
    analyze_traffic_video,
)
from src.vision.yolo_detector import draw_vehicle_detections  # noqa: E402

VALID_CATEGORIES = {"traffic", "parking"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024


class ImageTooLargeError(ValueError):
    """Raised when an uploaded image exceeds MAX_IMAGE_BYTES."""


def _utc_now_iso() -> str:
    """Return a timezone-aware timestamp for upload and processing records."""
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection to campusflow.db with row access by column name."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    # Allow callers to access query columns by name instead of numeric position.
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        # Keep partially completed database operations from being persisted.
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create database tables and upload directories if they do not exist."""
    # Keep stored media separate by category; images use their own shared folder.
    (UPLOADS_DIR / "traffic").mkdir(parents=True, exist_ok=True)
    (UPLOADS_DIR / "parking").mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
        # Store media metadata separately from repeatable analytics results.
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                category TEXT NOT NULL CHECK(category IN ('traffic', 'parking')),
                file_path TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'uploaded',
                uploaded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS traffic_analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                total_unique_vehicles INTEGER NOT NULL,
                incoming_count INTEGER NOT NULL,
                outgoing_count INTEGER NOT NULL,
                vehicle_classification TEXT NOT NULL,
                traffic_density REAL NOT NULL,
                congestion_level TEXT NOT NULL,
                frames_processed INTEGER NOT NULL,
                engine TEXT NOT NULL,
                processed_at TEXT NOT NULL,
                FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS parking_analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                total_spaces INTEGER NOT NULL,
                occupied_spaces INTEGER NOT NULL,
                available_spaces INTEGER NOT NULL,
                occupancy_percentage REAL NOT NULL,
                frames_processed INTEGER NOT NULL,
                engine TEXT NOT NULL,
                processed_at TEXT NOT NULL,
                FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_id TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                category TEXT NOT NULL CHECK(category IN ('traffic', 'parking')),
                file_path TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'uploaded',
                uploaded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS image_analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_id TEXT NOT NULL,
                total_vehicles INTEGER NOT NULL,
                vehicle_classification TEXT NOT NULL,
                traffic_density REAL NOT NULL,
                congestion_level TEXT NOT NULL,
                detections TEXT NOT NULL,
                engine TEXT NOT NULL,
                processed_at TEXT NOT NULL,
                FOREIGN KEY (image_id) REFERENCES images(image_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS image_parking_analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_id TEXT NOT NULL,
                total_spaces INTEGER NOT NULL,
                occupied_spaces INTEGER NOT NULL,
                available_spaces INTEGER NOT NULL,
                occupancy_percentage REAL NOT NULL,
                frames_processed INTEGER NOT NULL,
                engine TEXT NOT NULL,
                processed_at TEXT NOT NULL,
                FOREIGN KEY (image_id) REFERENCES images(image_id) ON DELETE CASCADE
            );
            """
        )
        # Safely migrate existing tables to store extended congestion & queue metrics.
        for table in ("traffic_analytics", "image_analytics"):
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN extra_metrics TEXT DEFAULT '{{}}'")
            except sqlite3.OperationalError:
                # Existing databases may already have this column from an earlier startup.
                pass


def resolve_category(filename: str, category: str | None = None) -> str:
    """Validate or infer whether a video belongs to traffic or parking."""
    if category is not None and category.strip():
        # Normalize explicit user input before checking the allowed values.
        normalized = category.strip().lower()
        if normalized not in VALID_CATEGORIES:
            raise ValueError("category must be 'traffic' or 'parking'")
        return normalized
    # Infer a default from the filename when the caller does not specify a category.
    return "parking" if "parking" in filename.lower() else "traffic"


def save_uploaded_video(
    upload_file: UploadFile, category: str | None = None
) -> dict[str, Any]:
    """Save an uploaded video to disk and record its metadata in SQLite."""
    # Strip any client-supplied path so uploads are stored under the server's own directory.
    raw_name = upload_file.filename or "video.mp4"
    safe_name = os.path.basename(raw_name).strip() or "video.mp4"
    extension = Path(safe_name).suffix.lower()
    if extension not in ALLOWED_VIDEO_EXTENSIONS:
        raise ValueError("Only MP4, AVI, MOV, MKV, or WEBM video files are allowed")
    resolved_category = resolve_category(safe_name, category)
    target_dir = UPLOADS_DIR / resolved_category
    target_dir.mkdir(parents=True, exist_ok=True)
    # Prefix with a random token to avoid collisions between same-named uploads.
    unique_name = f"{uuid.uuid4().hex[:8]}_{safe_name}"
    target_path = target_dir / unique_name
    with target_path.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)
    if target_path.stat().st_size <= 0:
        target_path.unlink(missing_ok=True)
        raise ValueError("Uploaded video file is empty")
    # Store a project-relative path so records do not depend on the machine's absolute path.
    rel_path = target_path.relative_to(PROJECT_ROOT).as_posix()
    uploaded_at = _utc_now_iso()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO videos (filename, category, file_path, status, uploaded_at)
            VALUES (?, ?, ?, 'uploaded', ?)
            """,
            (safe_name, resolved_category, rel_path, uploaded_at),
        )
        # Return the generated database ID for later processing and retrieval requests.
        video_id = int(cursor.lastrowid)
    return {
        "id": video_id,
        "video_id": video_id,
        "filename": safe_name,
        "category": resolved_category,
        "file_path": rel_path,
        "file_url": f"/videos/{video_id}/file",
        "status": "uploaded",
        "uploaded_at": uploaded_at,
        "message": "Video uploaded successfully",
    }


def list_videos(category: str | None = None) -> list[dict[str, Any]]:
    """Retrieve all uploaded video records, optionally filtered by category."""
    # Bind any category filter as a SQL parameter rather than interpolating user input.
    query = "SELECT id, filename, category, file_path, status, uploaded_at FROM videos"
    params: tuple[Any, ...] = ()
    if category is not None and category.strip():
        normalized = category.strip().lower()
        if normalized not in VALID_CATEGORIES:
            raise ValueError("category must be 'traffic' or 'parking'")
        query += " WHERE category = ?"
        params = (normalized,)
    query += " ORDER BY id DESC"
    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        # Provide a stable API download route for client requests.
        item["file_url"] = f"/videos/{item['id']}/file"
        items.append(item)
    return items


def _unpack_extra_metrics(data: dict[str, Any]) -> dict[str, Any]:
    raw_extra = data.pop("extra_metrics", None)
    if isinstance(raw_extra, str) and raw_extra.strip():
        try:
            # Flatten optional JSON metrics into the main response for dashboard compatibility.
            extra = json.loads(raw_extra)
            if isinstance(extra, dict):
                data.update(extra)
        except json.JSONDecodeError:
            # Malformed optional metrics should not prevent returning the core analytics row.
            pass
    return data


def _serialize_traffic_row(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    # Store JSON in SQLite as text and decode it for the API response.
    data["vehicle_classification"] = json.loads(data["vehicle_classification"])
    return _unpack_extra_metrics(data)


def get_video_details(video_id: int) -> dict[str, Any] | None:
    """Retrieve a single video and its latest traffic/parking analytics."""
    with get_connection() as conn:
        video_row = conn.execute(
            "SELECT id, filename, category, file_path, status, uploaded_at FROM videos WHERE id = ?",
            (video_id,),
        ).fetchone()
        if video_row is None:
            return None
        # Analytics can be rerun, so return only the most recent result for each kind.
        traffic_row = conn.execute(
            """
            SELECT id, video_id, total_unique_vehicles, incoming_count, outgoing_count,
                   vehicle_classification, traffic_density, congestion_level,
                   frames_processed, engine, processed_at, extra_metrics
            FROM traffic_analytics
            WHERE video_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (video_id,),
        ).fetchone()
        parking_row = conn.execute(
            """
            SELECT id, video_id, total_spaces, occupied_spaces, available_spaces,
                   occupancy_percentage, frames_processed, engine, processed_at
            FROM parking_analytics
            WHERE video_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (video_id,),
        ).fetchone()
    result = dict(video_row)
    # Provide stable API URLs and explicit nulls when analysis has not run yet.
    result["file_url"] = f"/videos/{video_id}/file"
    result["traffic_analytics"] = (
        _serialize_traffic_row(traffic_row) if traffic_row is not None else None
    )
    result["parking_analytics"] = (
        dict(parking_row) if parking_row is not None else None
    )
    return result


def _resolve_video_path(file_path: str) -> Path:
    path = Path(file_path)
    if not path.is_absolute():
        # Database records use project-relative paths; resolve them at the repository root.
        path = PROJECT_ROOT / path
    return path


def get_video_file_path(video_id: int) -> Path | None:
    """Resolve the absolute file path for an uploaded video ID."""
    video = get_video_details(video_id)
    if video is None:
        return None
    abs_path = _resolve_video_path(video["file_path"])
    # Distinguish a missing media file from an unknown database ID.
    if not abs_path.exists():
        raise FileNotFoundError(f"Video file missing on disk: {video['file_path']}")
    return abs_path


def process_traffic(video_id: int) -> dict[str, Any]:
    """Run traffic detection/tracking on a stored video and save analytics."""
    video = get_video_details(video_id)
    if video is None:
        raise LookupError(f"Video {video_id} not found")
    abs_path = _resolve_video_path(video["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Video file missing on disk: {video['file_path']}")
    # Run vision processing before opening the write transaction.
    metrics = analyze_traffic_video(str(abs_path))
    processed_at = _utc_now_iso()
    extra_keys = (
        "weighted_demand_pcu",
        "congestion_index",
        "peak_congestion_index",
        "queue_length_pcu",
        "queue_length_vehicles",
        "queue_length_meters",
        "timeline",
        "sampling_interval_sec",
    )
    extra_metrics = {k: metrics[k] for k in extra_keys if k in metrics}
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO traffic_analytics (
                video_id, total_unique_vehicles, incoming_count, outgoing_count,
                vehicle_classification, traffic_density, congestion_level,
                frames_processed, engine, processed_at, extra_metrics
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                video_id,
                metrics["total_unique_vehicles"],
                metrics["incoming_count"],
                metrics["outgoing_count"],
                json.dumps(metrics["vehicle_classification"]),
                metrics["traffic_density"],
                metrics["congestion_level"],
                metrics["frames_processed"],
                metrics["engine"],
                processed_at,
                json.dumps(extra_metrics),
            ),
        )
        conn.execute(
            "UPDATE videos SET status = 'processed' WHERE id = ?", (video_id,)
        )
        analytics_id = int(cursor.lastrowid)

    return {
        "analytics_id": analytics_id,
        "video_id": video_id,
        "filename": video["filename"],
        "processed_at": processed_at,
        **metrics,
    }


def process_parking(video_id: int, total_spaces: int = 10) -> dict[str, Any]:
    """Run parking occupancy analysis on a stored video and save analytics."""
    # Validate the configured parking capacity before doing media processing.
    if total_spaces <= 0:
        raise ValueError("total_spaces must be greater than 0")

    video = get_video_details(video_id)
    if video is None:
        raise LookupError(f"Video {video_id} not found")

    abs_path = _resolve_video_path(video["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Video file missing on disk: {video['file_path']}")

    # Analyze first, then persist a timestamped result for this video.
    metrics = analyze_parking_video(str(abs_path), total_spaces=total_spaces)
    processed_at = _utc_now_iso()

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO parking_analytics (
                video_id, total_spaces, occupied_spaces, available_spaces,
                occupancy_percentage, frames_processed, engine, processed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                video_id,
                metrics["total_spaces"],
                metrics["occupied_spaces"],
                metrics["available_spaces"],
                metrics["occupancy_percentage"],
                metrics["frames_processed"],
                metrics["engine"],
                processed_at,
            ),
        )
        conn.execute(
            "UPDATE videos SET status = 'processed' WHERE id = ?", (video_id,)
        )
        analytics_id = int(cursor.lastrowid)

    return {
        "analytics_id": analytics_id,
        "video_id": video_id,
        "filename": video["filename"],
        "processed_at": processed_at,
        **metrics,
    }


def _normalize_optional_category(category: str | None) -> str | None:
    if category is None or not category.strip():
        return None
    # Share the same category validation rules between single and batch image uploads.
    normalized = category.strip().lower()
    if normalized not in VALID_CATEGORIES:
        raise ValueError("category must be 'traffic' or 'parking'")
    return normalized


async def save_uploaded_image(
    upload_file: UploadFile, category: str | None = None
) -> dict[str, Any]:
    """Validate and save an uploaded JPG/JPEG/PNG image and record metadata in SQLite."""
    # Keep only the client filename, never a path supplied as part of the upload name.
    raw_name = upload_file.filename or ""
    safe_name = os.path.basename(raw_name).strip()
    extension = Path(safe_name).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Only JPG, JPEG and PNG images are allowed")

    # Read once so both empty-file and configured size-limit checks inspect exact bytes.
    contents = await upload_file.read()
    if not contents:
        raise ValueError("Uploaded image is empty")
    if len(contents) > MAX_IMAGE_BYTES:
        raise ImageTooLargeError("Image size must be below 10 MB")

    resolved_category = resolve_category(safe_name, category)
    # A UUID gives image endpoints a stable ID without revealing the original filename.
    image_id = str(uuid.uuid4())

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    target_path = IMAGES_DIR / f"{image_id}{extension}"
    target_path.write_bytes(contents)

    # Persist a relative path and metadata so the API can find the stored image later.
    rel_path = target_path.relative_to(PROJECT_ROOT).as_posix()
    uploaded_at = _utc_now_iso()

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO images (image_id, filename, category, file_path, status, uploaded_at)
            VALUES (?, ?, ?, ?, 'uploaded', ?)
            """,
            (image_id, safe_name, resolved_category, rel_path, uploaded_at),
        )

    return {
        "message": "Image uploaded successfully",
        "image_id": image_id,
        "filename": safe_name,
        "category": resolved_category,
        "image_path": rel_path,
        "file_url": f"/images/{image_id}/file",
        "status": "uploaded",
        "uploaded_at": uploaded_at,
    }


async def save_uploaded_images(
    upload_files: list[UploadFile], category: str | None = None
) -> dict[str, Any]:
    """Validate and save multiple uploaded images, returning saved records and any per-file errors."""
    if not upload_files:
        raise ValueError("At least one image file is required")

    # Validate explicit category upfront so invalid category fails consistently.
    _normalize_optional_category(category)

    uploaded: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for upload_file in upload_files:
        try:
            # Reuse the single-image validation and persistence path for every item.
            saved = await save_uploaded_image(upload_file, category=category)
            uploaded.append(saved)
        except ValueError as exc:
            # Keep processing the remaining files and report this file's validation error.
            errors.append(
                {
                    "filename": os.path.basename(upload_file.filename or "unknown"),
                    "detail": str(exc),
                }
            )

    if not uploaded and errors:
        # Surface a request-level error when the entire batch failed.
        raise ValueError(errors[0]["detail"])

    return {
        "message": f"Uploaded {len(uploaded)} image(s) successfully",
        "uploaded_count": len(uploaded),
        "error_count": len(errors),
        "images": uploaded,
        "errors": errors,
    }


def list_images(category: str | None = None) -> list[dict[str, Any]]:
    """Retrieve all uploaded image records, optionally filtered by category."""
    # Apply the same validated, parameterized filter used by video listing.
    query = "SELECT id, image_id, filename, category, file_path, status, uploaded_at FROM images"
    params: tuple[Any, ...] = ()

    normalized = _normalize_optional_category(category)
    if normalized is not None:
        query += " WHERE category = ?"
        params = (normalized,)

    query += " ORDER BY id DESC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    results = []
    for row in rows:
        item = dict(row)
        # Clients retrieve image bytes through the API endpoint, not the database path.
        item["file_url"] = f"/images/{item['image_id']}/file"
        results.append(item)
    return results


def _serialize_image_analytics_row(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    # Decode JSON-valued columns and supply the route for the annotated image.
    data["vehicle_classification"] = json.loads(data["vehicle_classification"])
    data["detections"] = json.loads(data["detections"])
    data["annotated_url"] = f"/images/{data['image_id']}/annotated"
    return _unpack_extra_metrics(data)


def get_image_details(image_id: str) -> dict[str, Any] | None:
    """Retrieve metadata and latest analytics for a single uploaded image."""
    with get_connection() as conn:
        image_row = conn.execute(
            """
            SELECT id, image_id, filename, category, file_path, status, uploaded_at
            FROM images WHERE image_id = ?
            """,
            (image_id,),
        ).fetchone()
        if image_row is None:
            return None

        # Fetch the newest traffic and parking results because each analysis may be rerun.
        analytics_row = conn.execute(
            """
            SELECT id, image_id, total_vehicles, vehicle_classification,
                   traffic_density, congestion_level, detections, engine, processed_at, extra_metrics
            FROM image_analytics
            WHERE image_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (image_id,),
        ).fetchone()

        parking_row = conn.execute(
            """
            SELECT id, image_id, total_spaces, occupied_spaces, available_spaces,
                   occupancy_percentage, frames_processed, engine, processed_at
            FROM image_parking_analytics
            WHERE image_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (image_id,),
        ).fetchone()

    result = dict(image_row)
    # Include file routes and explicit nulls when the corresponding analysis is absent.
    result["file_url"] = f"/images/{image_id}/file"
    result["annotated_url"] = f"/images/{image_id}/annotated"
    result["traffic_analytics"] = (
        _serialize_image_analytics_row(analytics_row)
        if analytics_row is not None
        else None
    )
    result["parking_analytics"] = (
        dict(parking_row) if parking_row is not None else None
    )
    return result


def get_image_file_path(image_id: str) -> Path | None:
    """Resolve the absolute file path for an uploaded image ID."""
    image = get_image_details(image_id)
    if image is None:
        return None
    # Use the shared resolver because image and video paths are stored in the same format.
    abs_path = _resolve_video_path(image["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Image file missing on disk: {image['file_path']}")
    return abs_path


def _write_annotated_image(source_path: Path, image_id: str, detections: list[dict[str, Any]]) -> Path:
    import cv2

    frame = cv2.imread(str(source_path))
    if frame is None:
        raise ValueError(f"Unable to open image file: {source_path}")
    # Draw analytics detections on the original pixels and save a separate preview file.
    annotated = draw_vehicle_detections(frame, detections)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = IMAGES_DIR / f"{image_id}_annotated.jpg"
    cv2.imwrite(str(out_path), annotated)
    return out_path


def get_annotated_image_path(image_id: str) -> Path | None:
    """Return path to bounding-box annotated image, generating it on demand if needed."""
    image = get_image_details(image_id)
    if image is None:
        return None
    abs_path = _resolve_video_path(image["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Image file missing on disk: {image['file_path']}")
    out_path = IMAGES_DIR / f"{image_id}_annotated.jpg"
    # Rebuild if no preview exists or if fresh detections are available from the latest run.
    detections = (image.get("traffic_analytics") or {}).get("detections") or []
    if not out_path.exists() or detections:
        return _write_annotated_image(abs_path, image_id, detections)
    return out_path


def process_traffic_image(image_id: str) -> dict[str, Any]:
    """Run vehicle detection on a stored image, render boxes, and persist analytics."""
    image = get_image_details(image_id)
    if image is None:
        raise LookupError(f"Image {image_id} not found")

    abs_path = _resolve_video_path(image["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Image file missing on disk: {image['file_path']}")

    # Produce one-frame traffic metrics and retain optional extended fields separately.
    metrics = analyze_traffic_image(str(abs_path))
    processed_at = _utc_now_iso()
    extra_keys = (
        "image_width",
        "image_height",
        "weighted_demand_pcu",
        "congestion_index",
        "area_occupancy_ratio",
        "queue_pressure_ratio",
        "dominant_class",
        "queue_length_pcu",
        "queue_length_vehicles",
        "queue_length_meters",
    )
    extra_metrics = {k: metrics[k] for k in extra_keys if k in metrics}

    try:
        # Annotation is auxiliary; this existing flow still persists metrics if rendering fails.
        _write_annotated_image(abs_path, image_id, metrics.get("detections", []))
    except Exception:
        pass

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO image_analytics (
                image_id, total_vehicles, vehicle_classification,
                traffic_density, congestion_level, detections, engine, processed_at, extra_metrics
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                image_id,
                metrics["total_vehicles"],
                json.dumps(metrics["vehicle_classification"]),
                metrics["traffic_density"],
                metrics["congestion_level"],
                json.dumps(metrics["detections"]),
                metrics["engine"],
                processed_at,
                json.dumps(extra_metrics),
            ),
        )
        conn.execute(
            "UPDATE images SET status = 'processed' WHERE image_id = ?",
            (image_id,),
        )
        analytics_id = int(cursor.lastrowid)

    return {
        "analytics_id": analytics_id,
        "image_id": image_id,
        "filename": image["filename"],
        "annotated_url": f"/images/{image_id}/annotated",
        "processed_at": processed_at,
        **metrics,
    }


def get_analytics_summary() -> dict[str, Any]:
    """Return actual computed traffic & parking analytics across processed images and videos."""
    # Combine stored metadata with each item's latest persisted analytics result.
    videos = [get_video_details(v["id"]) for v in list_videos()]
    images = [get_image_details(i["image_id"]) for i in list_images()]

    # Uploaded but unprocessed media is not part of computed analytics summaries.
    processed_images = [
        img for img in images if img and img.get("traffic_analytics") is not None
    ]
    processed_videos = [
        vid for vid in videos if vid and vid.get("traffic_analytics") is not None
    ]

    # Reverse newest-first database rows so timeline consumers receive chronological order.
    image_timeline = [
        {
            "image_id": img["image_id"],
            "filename": img["filename"],
            "uploaded_at": img["uploaded_at"],
            "total_vehicles": img["traffic_analytics"]["total_vehicles"],
            "vehicle_classification": img["traffic_analytics"]["vehicle_classification"],
            "weighted_demand_pcu": img["traffic_analytics"].get(
                "weighted_demand_pcu", img["traffic_analytics"]["traffic_density"]
            ),
            "congestion_index": img["traffic_analytics"].get("congestion_index", 0.0),
            "congestion_level": img["traffic_analytics"]["congestion_level"],
            "queue_length_pcu": img["traffic_analytics"].get("queue_length_pcu", 0.0),
            "queue_length_meters": img["traffic_analytics"].get("queue_length_meters", 0.0),
        }
        for img in reversed(processed_images)
    ]

    video_timeline = [
        {
            "video_id": vid["id"],
            "filename": vid["filename"],
            "uploaded_at": vid["uploaded_at"],
            "total_unique_vehicles": vid["traffic_analytics"]["total_unique_vehicles"],
            "weighted_demand_pcu": vid["traffic_analytics"].get(
                "weighted_demand_pcu", vid["traffic_analytics"]["traffic_density"]
            ),
            "congestion_index": vid["traffic_analytics"].get("congestion_index", 0.0),
            "congestion_level": vid["traffic_analytics"]["congestion_level"],
            "queue_length_pcu": vid["traffic_analytics"].get("queue_length_pcu", 0.0),
            "timeline": vid["traffic_analytics"].get("timeline", []),
        }
        for vid in reversed(processed_videos)
    ]

    # Aggregate only available congestion values; empty datasets return null metrics.
    ci_values = [
        *[pt["congestion_index"] for pt in image_timeline if pt["congestion_index"] is not None],
        *[pt["congestion_index"] for pt in video_timeline if pt["congestion_index"] is not None],
    ]
    queue_values = [
        *[pt["queue_length_pcu"] for pt in image_timeline],
        *[pt["queue_length_pcu"] for pt in video_timeline],
    ]

    # Return both summary statistics and per-media timelines for dashboard charts.
    return {
        "data_source": "computed",
        "processed_image_count": len(processed_images),
        "processed_video_count": len(processed_videos),
        "avg_congestion_index": round(sum(ci_values) / len(ci_values), 4) if ci_values else None,
        "peak_congestion_index": round(max(ci_values), 4) if ci_values else None,
        "peak_queue_pcu": round(max(queue_values), 2) if queue_values else None,
        "image_timeline": image_timeline,
        "video_timeline": video_timeline,
    }


def process_parking_image(image_id: str, total_spaces: int = 10) -> dict[str, Any]:
    """Run parking occupancy analysis on a stored image and persist analytics."""
    # Reject invalid lot capacity before looking up or processing the image.
    if total_spaces <= 0:
        raise ValueError("total_spaces must be greater than 0")

    image = get_image_details(image_id)
    if image is None:
        raise LookupError(f"Image {image_id} not found")

    abs_path = _resolve_video_path(image["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Image file missing on disk: {image['file_path']}")

    # Calculate occupancy for this image, then store a timestamped analytics record.
    metrics = analyze_parking_image(str(abs_path), total_spaces=total_spaces)
    processed_at = _utc_now_iso()

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO image_parking_analytics (
                image_id, total_spaces, occupied_spaces, available_spaces,
                occupancy_percentage, frames_processed, engine, processed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                image_id,
                metrics["total_spaces"],
                metrics["occupied_spaces"],
                metrics["available_spaces"],
                metrics["occupancy_percentage"],
                metrics["frames_processed"],
                metrics["engine"],
                processed_at,
            ),
        )
        conn.execute(
            "UPDATE images SET status = 'processed' WHERE image_id = ?",
            (image_id,),
        )
        analytics_id = int(cursor.lastrowid)

    return {
        "analytics_id": analytics_id,
        "image_id": image_id,
        "filename": image["filename"],
        "processed_at": processed_at,
        **metrics,
    }
