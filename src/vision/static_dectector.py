"""Static image object detection for CampusFlow P1.

Implements Phase 1 static image detection for the six classes required in
docs/20_ACTIVE_SPECS/prd.md:
    people, gates, roads, cars, motorbikes, scooters

Outputs annotated images with per-class BGR bounding boxes plus structured
JSON records consumed by src/analytics/congestion_model.py.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import cv2
import numpy as np

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}

TARGET_CLASSES: Tuple[str, ...] = (
    "people",
    "gates",
    "roads",
    "cars",
    "motorbikes",
    "scooters",
)

# Exact BGR color contract from docs/20_ACTIVE_SPECS/prd.md Section 3.
CLASS_COLORS: Dict[str, Tuple[int, int, int]] = {
    "people": (0, 255, 255),      # Yellow
    "gates": (255, 0, 255),       # Magenta
    "roads": (128, 128, 128),     # Gray
    "cars": (255, 0, 0),          # Blue
    "motorbikes": (0, 165, 255),  # Orange
    "scooters": (0, 255, 0),      # Green
}

# Optional Haar cascade filenames if provided under models/cascades/.
DEFAULT_CASCADE_FILES: Dict[str, str] = {
    "people": "haarcascade_fullbody.xml",
    "cars": "haarcascade_cars.xml",
    "motorbikes": "haarcascade_motorbikes.xml",
    "scooters": "haarcascade_scooters.xml",
}


@dataclass(frozen=True)
class Detection:
    """Single detected object or configured scene region in pixel coordinates."""

    label: str
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    confidence: float
    source: str

    @property
    def area_px(self) -> int:
        return max(0, self.bbox[2]) * max(0, self.bbox[3])

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["bbox"] = list(self.bbox)
        payload["area_px"] = self.area_px
        return payload


def _sigmoid(score: float) -> float:
    """Map raw SVM decision margins to a bounded (0, 1) confidence score."""
    clamped = max(-20.0, min(20.0, float(score)))
    return round(1.0 / (1.0 + math.exp(-clamped)), 4)


def _clip_bbox(x: int, y: int, w: int, h: int, img_w: int, img_h: int) -> Tuple[int, int, int, int]:
    """Clamp bounding box coordinates strictly within image dimensions."""
    x0 = max(0, min(int(x), img_w))
    y0 = max(0, min(int(y), img_h))
    x1 = max(x0, min(int(x + w), img_w))
    y1 = max(y0, min(int(y + h), img_h))
    return (x0, y0, x1 - x0, y1 - y0)


class StaticObjectDetector:
    """Offline OpenCV static image detector with per-class color rendering."""

    def __init__(
        self,
        cascade_dir: Optional[str | Path] = None,
        roi_config: Optional[Dict[str, List[float]]] = None,
        enable_hog_people: bool = True,
    ) -> None:
        """Initialize OpenCV detectors and optional static gate/road ROIs.

        Args:
            cascade_dir: Optional directory containing Haar cascade XML files.
            roi_config: Optional normalized [x, y, w, h] ratios for static
                ``gates`` and ``roads`` scene regions on fixed camera views.
            enable_hog_people: Enable built-in OpenCV HOG+SVM pedestrian detector.
        """
        self.hog = None
        if enable_hog_people:
            hog = cv2.HOGDescriptor()
            hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
            self.hog = hog

        self.cascades: Dict[str, cv2.CascadeClassifier] = {}
        if cascade_dir is not None:
            self._load_cascades(Path(cascade_dir))

        # Default fixed-view ROIs cover lower road area and upper-center gate throat.
        self.roi_config: Dict[str, List[float]] = roi_config or {
            "roads": [0.05, 0.40, 0.90, 0.55],
            "gates": [0.35, 0.25, 0.30, 0.20],
        }

    def _load_cascades(self, cascade_dir: Path) -> None:
        if not cascade_dir.is_dir():
            return
        for label, filename in DEFAULT_CASCADE_FILES.items():
            xml_path = cascade_dir / filename
            if xml_path.is_file():
                classifier = cv2.CascadeClassifier(str(xml_path))
                if not classifier.empty():
                    self.cascades[label] = classifier

    def detect_frame(self, frame: np.ndarray) -> List[Detection]:
        """Run static OpenCV detection on a single BGR image array."""
        if frame is None or frame.size == 0:
            raise ValueError("Input frame is empty or invalid")

        img_h, img_w = frame.shape[:2]
        detections: List[Detection] = []

        # 1. Static scene regions for fixed gate/road infrastructure classes.
        for infra_label in ("roads", "gates"):
            ratio = self.roi_config.get(infra_label)
            if ratio and len(ratio) == 4:
                rx, ry, rw, rh = ratio
                bbox = _clip_bbox(
                    int(rx * img_w),
                    int(ry * img_h),
                    int(rw * img_w),
                    int(rh * img_h),
                    img_w,
                    img_h,
                )
                if bbox[2] > 0 and bbox[3] > 0:
                    detections.append(
                        Detection(
                            label=infra_label,
                            bbox=bbox,
                            confidence=1.0,
                            source="configured_roi",
                        )
                    )

        # 2. Built-in OpenCV HOG + SVM people detector (works offline without XMLs).
        if self.hog is not None and img_w >= 64 and img_h >= 128:
            rects, weights = self.hog.detectMultiScale(
                frame,
                winStride=(8, 8),
                padding=(8, 8),
                scale=1.05,
            )
            for (x, y, w, h), raw_weight in zip(rects, weights):
                bbox = _clip_bbox(x, y, w, h, img_w, img_h)
                if bbox[2] > 0 and bbox[3] > 0:
                    detections.append(
                        Detection(
                            label="people",
                            bbox=bbox,
                            confidence=_sigmoid(float(raw_weight)),
                            source="opencv_hog",
                        )
                    )

        # 3. Optional local Haar cascade XML detectors (cars, motorbikes, scooters, people).
        if self.cascades:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            for label, classifier in self.cascades.items():
                boxes = classifier.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(24, 24))
                for (x, y, w, h) in boxes:
                    bbox = _clip_bbox(x, y, w, h, img_w, img_h)
                    if bbox[2] > 0 and bbox[3] > 0:
                        detections.append(
                            Detection(
                                label=label,
                                bbox=bbox,
                                confidence=0.75,
                                source="opencv_haar",
                            )
                        )

        return detections

    @staticmethod
    def annotate_frame(frame: np.ndarray, detections: Sequence[Detection]) -> np.ndarray:
        """Draw class-colored bounding boxes and labels on a copy of ``frame``."""
        annotated = frame.copy()
        for det in detections:
            x, y, w, h = det.bbox
            color = CLASS_COLORS.get(det.label, (255, 255, 255))
            thickness = 2 if det.label not in ("roads", "gates") else 1
            cv2.rectangle(annotated, (x, y), (x + w, y + h), color, thickness)

            caption = f"{det.label} {det.confidence:.2f}"
            (text_w, text_h), baseline = cv2.getTextSize(caption, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            label_y = max(text_h + 4, y)
            cv2.rectangle(
                annotated,
                (x, label_y - text_h - baseline - 4),
                (x + text_w + 4, label_y),
                color,
                cv2.FILLED,
            )
            cv2.putText(
                annotated,
                caption,
                (x + 2, label_y - 3),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 0),
                1,
                cv2.LINE_AA,
            )
        return annotated

    def process_image(self, image_path: str | Path, output_dir: str | Path) -> Dict[str, Any]:
        """Detect objects in one image, save annotated image + JSON, and return record."""
        source = Path(image_path)
        if not source.is_file():
            raise FileNotFoundError(f"Image file not found: {source}")

        frame = cv2.imread(str(source))
        if frame is None:
            raise ValueError(f"OpenCV could not decode image: {source}")

        detections = self.detect_frame(frame)
        annotated = self.annotate_frame(frame, detections)

        dest_dir = Path(output_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)
        annotated_path = dest_dir / f"{source.stem}_annotated.jpg"
        cv2.imwrite(str(annotated_path), annotated)

        counts_by_class: Dict[str, int] = {cls: 0 for cls in TARGET_CLASSES}
        road_area_px = 0
        occupied_area_px = 0

        for det in detections:
            if det.label in counts_by_class:
                counts_by_class[det.label] += 1
            if det.label == "roads":
                road_area_px += det.area_px
            elif det.label != "gates":
                occupied_area_px += det.area_px

        record: Dict[str, Any] = {
            "image": source.name,
            "annotated_image": annotated_path.name,
            "width": int(frame.shape[1]),
            "height": int(frame.shape[0]),
            "available_road_area_px": road_area_px,
            "occupied_area_px": occupied_area_px,
            "counts_by_class": counts_by_class,
            "detections": [det.to_dict() for det in detections],
        }

        json_path = dest_dir / f"{source.stem}_detections.json"
        json_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
        return record

    def process_batch(
        self,
        input_dir: str | Path,
        output_dir: str | Path,
        limit: int = 10,
    ) -> Dict[str, Any]:
        """Process up to ``limit`` static images and save ``batch_summary.json``."""
        src_dir = Path(input_dir)
        if not src_dir.is_dir():
            raise FileNotFoundError(f"Input directory not found: {src_dir}")

        image_paths = sorted(
            p for p in src_dir.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        )[:limit]

        if not image_paths:
            raise FileNotFoundError(f"No supported images found in {src_dir}")

        records = [self.process_image(path, output_dir) for path in image_paths]
        summary = {
            "total_images": len(records),
            "class_colors_bgr": {k: list(v) for k, v in CLASS_COLORS.items()},
            "images": records,
        }
        dest_dir = Path(output_dir)
        (dest_dir / "batch_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary


def generate_demo_images(output_dir: str | Path, count: int = 10) -> List[Path]:
    """Create ``count`` synthetic gate-scene test images for offline pipeline verification."""
    dest = Path(output_dir)
    dest.mkdir(parents=True, exist_ok=True)
    generated: List[Path] = []

    for idx in range(count):
        canvas = np.full((480, 640, 3), (210, 220, 215), dtype=np.uint8)
        # Draw road surface and gate pillars
        cv2.rectangle(canvas, (30, 190), (610, 455), (90, 90, 95), cv2.FILLED)
        cv2.rectangle(canvas, (220, 115), (420, 200), (150, 110, 150), 3)
        # Draw simple varying car/two-wheeler shapes across the 10 demo frames
        for k in range((idx % 4) + 1):
            x = 80 + k * 115
            cv2.rectangle(canvas, (x, 270), (x + 70, 330), (180, 90, 60), cv2.FILLED)
        out_path = dest / f"demo_gate_{idx + 1:02d}.jpg"
        cv2.imwrite(str(out_path), canvas)
        generated.append(out_path)

    return generated


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CampusFlow Phase 1 OpenCV static image detector")
    parser.add_argument("--input-dir", default="data/sample_images", help="Folder with up to 10 sample images")
    parser.add_argument("--output-dir", default="outputs/detections", help="Folder for annotated images & JSON")
    parser.add_argument("--cascade-dir", default="models/cascades", help="Optional folder with Haar cascade XMLs")
    parser.add_argument("--limit", type=int, default=10, help="Max number of images to process")
    parser.add_argument(
        "--generate-demo",
        action="store_true",
        help="Generate 10 synthetic demo images into --input-dir before running detection",
    )
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    if args.generate_demo:
        generate_demo_images(args.input_dir, count=args.limit)

    detector = StaticObjectDetector(cascade_dir=args.cascade_dir)
    summary = detector.process_batch(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        limit=args.limit,
    )
    print(f"Processed {summary['total_images']} image(s). Summary saved to {args.output_dir}/batch_summary.json")


if __name__ == "__main__":
    main()
