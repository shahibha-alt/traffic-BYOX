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

VALID_CATEGORIES = {"traffic", "parking"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024


class ImageTooLargeError(ValueError):
    """Raised when an uploaded image exceeds MAX_IMAGE_BYTES."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection to campusflow.db with row access by column name."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create database tables and upload directories if they do not exist."""
    (UPLOADS_DIR / "traffic").mkdir(parents=True, exist_ok=True)
    (UPLOADS_DIR / "parking").mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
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


def resolve_category(filename: str, category: str | None = None) -> str:
    """Validate or infer whether a video belongs to traffic or parking."""
    if category is not None and category.strip():
        normalized = category.strip().lower()
        if normalized not in VALID_CATEGORIES:
            raise ValueError("category must be 'traffic' or 'parking'")
        return normalized
    return "parking" if "parking" in filename.lower() else "traffic"


def save_uploaded_video(
    upload_file: UploadFile, category: str | None = None
) -> dict[str, Any]:
    """Save an uploaded MP4 to disk and record its metadata in SQLite."""
    raw_name = upload_file.filename or "video.mp4"
    safe_name = os.path.basename(raw_name).strip() or "video.mp4"
    resolved_category = resolve_category(safe_name, category)
    target_dir = UPLOADS_DIR / resolved_category
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / safe_name
    with target_path.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)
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
        video_id = int(cursor.lastrowid)
    return {
        "id": video_id,
        "video_id": video_id,
        "filename": safe_name,
        "category": resolved_category,
        "file_path": rel_path,
        "status": "uploaded",
        "uploaded_at": uploaded_at,
        "message": "Video uploaded successfully",
    }


def list_videos(category: str | None = None) -> list[dict[str, Any]]:
    """Retrieve all uploaded video records, optionally filtered by category."""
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
    return [dict(row) for row in rows]


def _serialize_traffic_row(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["vehicle_classification"] = json.loads(data["vehicle_classification"])
    return data


def get_video_details(video_id: int) -> dict[str, Any] | None:
    """Retrieve a single video and its latest traffic/parking analytics."""
    with get_connection() as conn:
        video_row = conn.execute(
            "SELECT id, filename, category, file_path, status, uploaded_at FROM videos WHERE id = ?",
            (video_id,),
        ).fetchone()
        if video_row is None:
            return None
        traffic_row = conn.execute(
            """
            SELECT id, video_id, total_unique_vehicles, incoming_count, outgoing_count,
                   vehicle_classification, traffic_density, congestion_level,
                   frames_processed, engine, processed_at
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
        path = PROJECT_ROOT / path
    return path


def process_traffic(video_id: int) -> dict[str, Any]:
    """Run traffic detection/tracking on a stored video and save analytics."""
    video = get_video_details(video_id)
    if video is None:
        raise LookupError(f"Video {video_id} not found")
    abs_path = _resolve_video_path(video["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Video file missing on disk: {video['file_path']}")
    metrics = analyze_traffic_video(str(abs_path))
    processed_at = _utc_now_iso()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO traffic_analytics (
                video_id, total_unique_vehicles, incoming_count, outgoing_count,
                vehicle_classification, traffic_density, congestion_level,
                frames_processed, engine, processed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
    if total_spaces <= 0:
        raise ValueError("total_spaces must be greater than 0")

    video = get_video_details(video_id)
    if video is None:
        raise LookupError(f"Video {video_id} not found")

    abs_path = _resolve_video_path(video["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Video file missing on disk: {video['file_path']}")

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
    normalized = category.strip().lower()
    if normalized not in VALID_CATEGORIES:
        raise ValueError("category must be 'traffic' or 'parking'")
    return normalized


async def save_uploaded_image(
    upload_file: UploadFile, category: str | None = None
) -> dict[str, Any]:
    """Validate and save an uploaded JPG/JPEG/PNG image and record metadata in SQLite."""
    raw_name = upload_file.filename or ""
    safe_name = os.path.basename(raw_name).strip()
    extension = Path(safe_name).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Only JPG, JPEG and PNG images are allowed")

    contents = await upload_file.read()
    if not contents:
        raise ValueError("Uploaded image is empty")
    if len(contents) > MAX_IMAGE_BYTES:
        raise ImageTooLargeError("Image size must be below 10 MB")

    resolved_category = resolve_category(safe_name, category)
    image_id = str(uuid.uuid4())

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    target_path = IMAGES_DIR / f"{image_id}{extension}"
    target_path.write_bytes(contents)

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
            saved = await save_uploaded_image(upload_file, category=category)
            uploaded.append(saved)
        except ValueError as exc:
            errors.append(
                {
                    "filename": os.path.basename(upload_file.filename or "unknown"),
                    "detail": str(exc),
                }
            )

    if not uploaded and errors:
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
        item["file_url"] = f"/images/{item['image_id']}/file"
        results.append(item)
    return results


def _serialize_image_analytics_row(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["vehicle_classification"] = json.loads(data["vehicle_classification"])
    data["detections"] = json.loads(data["detections"])
    return data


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

        analytics_row = conn.execute(
            """
            SELECT id, image_id, total_vehicles, vehicle_classification,
                   traffic_density, congestion_level, detections, engine, processed_at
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
    result["file_url"] = f"/images/{image_id}/file"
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
    abs_path = _resolve_video_path(image["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Image file missing on disk: {image['file_path']}")
    return abs_path


def process_traffic_image(image_id: str) -> dict[str, Any]:
    """Run YOLO vehicle detection on a stored image and persist analytics."""
    image = get_image_details(image_id)
    if image is None:
        raise LookupError(f"Image {image_id} not found")

    abs_path = _resolve_video_path(image["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Image file missing on disk: {image['file_path']}")

    metrics = analyze_traffic_image(str(abs_path))
    processed_at = _utc_now_iso()

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO image_analytics (
                image_id, total_vehicles, vehicle_classification,
                traffic_density, congestion_level, detections, engine, processed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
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


def process_parking_image(image_id: str, total_spaces: int = 10) -> dict[str, Any]:
    """Run parking occupancy analysis on a stored image and persist analytics."""
    if total_spaces <= 0:
        raise ValueError("total_spaces must be greater than 0")

    image = get_image_details(image_id)
    if image is None:
        raise LookupError(f"Image {image_id} not found")

    abs_path = _resolve_video_path(image["file_path"])
    if not abs_path.exists():
        raise FileNotFoundError(f"Image file missing on disk: {image['file_path']}")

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
