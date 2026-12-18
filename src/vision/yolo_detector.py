
"""Vehicle detection module using YOLO with an OpenCV motion-contour fallback."""

from __future__ import annotations

from typing import Any, Sequence

import cv2
import numpy as np

from src.vision.static_detector import (
    CLASS_COLORS,
    StaticObjectDetector,
    _split_merged_contour_boxes,
)


# COCO vehicle class IDs mapped to CampusFlow categories
VEHICLE_CLASS_MAP: dict[int, str] = {
    2: "cars",
    3: "motorcycles",
    5: "buses",
    7: "trucks",
}


VEHICLE_DRAW_COLORS: dict[str, tuple[int, int, int]] = {
    "cars": CLASS_COLORS["cars"],
    "motorcycles": CLASS_COLORS["motorbikes"],
    "scooters": CLASS_COLORS["scooters"],
    "buses": (0, 255, 255),
    "trucks": (255, 0, 255),
    "people": CLASS_COLORS["people"],
}


_STATIC_TO_TRAFFIC_CATEGORY: dict[str, str] = {
    "cars": "cars",
    "motorbikes": "motorcycles",
    "scooters": "motorcycles",
}


def _clip_bbox(
    bbox: Sequence[float],
    img_w: int,
    img_h: int,
) -> list[float] | None:
    """Clip bounding-box coordinates to image boundaries."""

    if len(bbox) != 4:
        return None

    x1, y1, x2, y2 = map(float, bbox)

    x1 = max(0.0, min(x1, float(img_w)))
    y1 = max(0.0, min(y1, float(img_h)))
    x2 = max(0.0, min(x2, float(img_w)))
    y2 = max(0.0, min(y2, float(img_h)))

    if x2 <= x1 or y2 <= y1:
        return None

    return [x1, y1, x2, y2]


def draw_vehicle_detections(
    frame: np.ndarray,
    detections: Sequence[dict[str, Any]],
) -> np.ndarray:
    """Draw bounding boxes, index tags, and labels."""

    annotated = frame.copy()

    for idx, det in enumerate(detections, start=1):

        bbox = det.get("bbox") or [0, 0, 0, 0]

        if len(bbox) != 4:
            continue

        x1, y1, x2, y2 = [
            int(round(v)) for v in bbox
        ]

        img_h, img_w = annotated.shape[:2]

        clipped = _clip_bbox(
            [x1, y1, x2, y2],
            img_w,
            img_h,
        )

        if clipped is None:
            continue

        x1, y1, x2, y2 = map(int, clipped)

        category = str(
            det.get("category") or det.get("label") or "vehicle"
        )

        conf = float(det.get("confidence", 0.0))

        color = VEHICLE_DRAW_COLORS.get(
            category,
            (0, 255, 0),
        )

        cv2.rectangle(
            annotated,
            (x1, y1),
            (x2, y2),
            color,
            2,
        )

        caption = f"#{idx} {category} {conf:.2f}"

        (tw, th), baseline = cv2.getTextSize(
            caption,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            1,
        )

        label_y = max(th + 6, y1)

        cv2.rectangle(
            annotated,
            (
                x1,
                label_y - th - baseline - 4,
            ),
            (
                min(img_w - 1, x1 + tw + 6),
                label_y,
            ),
            color,
            cv2.FILLED,
        )

        cv2.putText(
            annotated,
            caption,
            (x1 + 3, label_y - 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 0),
            1,
            cv2.LINE_AA,
        )

    return annotated


class VehicleDetector:
    """Detect and classify vehicles in video frames and static images."""

    def __init__(
        self,
        model_path: str = "yolo11n.pt",
        confidence: float = 0.15,
        iou: float = 0.50,
        image_size: int = 1280,
    ) -> None:

        self.model_path = model_path

        self.confidence = confidence
        self.iou = iou
        self.image_size = image_size

        self.model: Any = None

        self.engine = "opencv_fallback"

        self._bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=200,
            varThreshold=36,
            detectShadows=True,
        )

        self._static_detector = StaticObjectDetector(
            enable_hog_people=False
        )

        self._try_load_yolo()

    def _try_load_yolo(self) -> None:
        """Load Ultralytics YOLO model when available."""

        try:
            from ultralytics import YOLO

            self.model = YOLO(self.model_path)

            self.engine = "yolo"

            print(
                f"YOLO model loaded successfully: {self.model_path}"
            )

        except Exception as exc:

            self.model = None

            self.engine = "opencv_fallback"

            print(
                f"YOLO unavailable. Using OpenCV fallback: {exc}"
            )

    def _is_valid_vehicle(
        self,
        bbox: list[float],
        img_h: int,
        img_w: int,
    ) -> bool:
        """Validate vehicle bounding-box dimensions and position."""

        if len(bbox) != 4:
            return False

        x1, y1, x2, y2 = bbox

        width = x2 - x1
        height = y2 - y1

        if width <= 0 or height <= 0:
            return False

        if width < 8 or height < 8:
            return False

        if width * height < 100:
            return False

        if x1 < 0 or y1 < 0:
            return False

        if x2 > img_w or y2 > img_h:
            return False

        return True

    def detect(
        self,
        frame: np.ndarray,
        is_static: bool = False,
    ) -> list[dict[str, Any]]:
        """Return vehicle detections with bbox, category and confidence."""

        if frame is None or frame.size == 0:
            return []

        if self.model is not None:
            return self._detect_yolo(frame)

        if is_static:
            return self._detect_static_opencv(frame)

        return self._detect_opencv(frame)

    def _detect_yolo(
        self,
        frame: np.ndarray,
    ) -> list[dict[str, Any]]:
        """Detect vehicles using YOLO."""

        img_h, img_w = frame.shape[:2]

        results = self.model.predict(
            source=frame,
            conf=self.confidence,
            iou=self.iou,
            imgsz=self.image_size,
            classes=list(VEHICLE_CLASS_MAP.keys()),
            max_det=1000,
            verbose=False,
        )

        detections: list[dict[str, Any]] = []

        if not results or results[0].boxes is None:
            return detections

        for box in results[0].boxes:

            if box.cls is None or len(box.cls) == 0:
                continue

            cls_id = int(box.cls[0])

            if cls_id not in VEHICLE_CLASS_MAP:
                continue

            raw_bbox = box.xyxy[0].cpu().tolist()

            bbox = _clip_bbox(
                raw_bbox,
                img_w,
                img_h,
            )

            if bbox is None:
                continue

            if not self._is_valid_vehicle(
                bbox,
                img_h,
                img_w,
            ):
                continue

            detections.append({
                "bbox": bbox,
                "category": VEHICLE_CLASS_MAP[cls_id],
                "confidence": float(box.conf[0]),
            })

        return detections

    def _detect_static_opencv(
        self,
        frame: np.ndarray,
    ) -> list[dict[str, Any]]:
        """Detect vehicles in static images using the static detector."""

        static_dets = self._static_detector.detect_frame(frame)

        img_h, img_w = frame.shape[:2]

        frame_area = max(1, img_w * img_h)

        detections: list[dict[str, Any]] = []

        for det in static_dets:

            category = _STATIC_TO_TRAFFIC_CATEGORY.get(
                det.label
            )

            if category is None:
                continue

            x, y, w, h = det.bbox

            if det.source == "opencv_road_contour":
                category = self._classify_by_area_ratio(
                    (w * h) / frame_area
                )

            bbox = _clip_bbox(
                [x, y, x + w, y + h],
                img_w,
                img_h,
            )

            if bbox is None:
                continue

            if not self._is_valid_vehicle(
                bbox,
                img_h,
                img_w,
            ):
                continue

            detections.append({
                "bbox": bbox,
                "category": category,
                "raw_label": det.label,
                "confidence": float(det.confidence),
            })

        return detections

    def _detect_opencv(
        self,
        frame: np.ndarray,
    ) -> list[dict[str, Any]]:
        """Detect moving objects using OpenCV motion contours."""

        fg_raw = self._bg_subtractor.apply(frame)

        # Remove MOG2 shadow pixels.
        fg_mask = np.where(
            fg_raw == 255,
            np.uint8(255),
            np.uint8(0),
        )

        open_kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE,
            (3, 3),
        )

        close_kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE,
            (5, 5),
        )

        cleaned = cv2.morphologyEx(
            fg_mask,
            cv2.MORPH_OPEN,
            open_kernel,
        )

        cleaned = cv2.morphologyEx(
            cleaned,
            cv2.MORPH_CLOSE,
            close_kernel,
        )

        img_h, img_w = frame.shape[:2]

        frame_area = max(1, img_w * img_h)

        min_area = max(
            400,
            int(frame_area * 0.0012),
        )

        max_single_area = max(
            8000,
            int(frame_area * 0.055),
        )

        contours, _ = cv2.findContours(
            cleaned,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )

        detections: list[dict[str, Any]] = []

        for contour in contours:

            area = cv2.contourArea(contour)

            if area < min_area:
                continue

            if area > frame_area * 0.45:
                continue

            split_boxes = _split_merged_contour_boxes(
                cleaned,
                contour,
                0,
                0,
                min_area=min_area,
                max_single_area=max_single_area,
            )

            for x, y, w, h in split_boxes:

                box_area = w * h

                if box_area < min_area:
                    continue

                bbox = _clip_bbox(
                    [x, y, x + w, y + h],
                    img_w,
                    img_h,
                )

                if bbox is None:
                    continue

                category = self._classify_by_area_ratio(
                    box_area / frame_area
                )

                detections.append({
                    "bbox": bbox,
                    "category": category,
                    "confidence": 0.58,
                })

        return detections

    @staticmethod
    def _classify_by_area_ratio(
        area_ratio: float,
    ) -> str:
        """Estimate category using bounding-box area."""

        if area_ratio < 0.008:
            return "motorcycles"

        if area_ratio < 0.045:
            return "cars"

        if area_ratio < 0.095:
            return "trucks"

        return "buses"
