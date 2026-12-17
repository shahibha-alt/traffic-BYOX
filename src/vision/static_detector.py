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

TARGET_CLASSES: Tuple[str, ...] = ("people","gates","roads","cars","motorbikes","scooters",)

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


def _bbox_iou(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]) -> float:
    """Compute Intersection-over-Union for two (x, y, w, h) bounding boxes."""
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx2, by2 = bx1 + bw, by1 + bh
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


def _nms_boxes(
    detections: Sequence[Detection],
    iou_threshold: float = 0.45,
) -> List[Detection]:
    """Suppress duplicate overlapping detections of the same label via greedy NMS."""
    kept: List[Detection] = []
    by_label: Dict[str, List[Detection]] = {}
    for det in detections:
        by_label.setdefault(det.label, []).append(det)
    for label, group in by_label.items():
        if label in ("roads", "gates"):
            kept.extend(group)
            continue
        ordered = sorted(group, key=lambda d: (d.confidence, d.area_px), reverse=True)
        selected: List[Detection] = []
        for cand in ordered:
            if any(_bbox_iou(cand.bbox, prev.bbox) > iou_threshold for prev in selected):
                continue
            selected.append(cand)
        kept.extend(selected)
    return kept


def _split_merged_contour_boxes(
    mask: np.ndarray,
    contour: np.ndarray,
    offset_x: int,
    offset_y: int,
    min_area: int,
    max_single_area: int,
) -> List[Tuple[int, int, int, int]]:
    """Split an oversized contour into distinct vehicle boxes when multiple peaks exist."""
    x, y, w, h = cv2.boundingRect(contour)
    area = w * h
    if area <= max_single_area or w < 30 or h < 20:
        return [(x + offset_x, y + offset_y, w, h)]

    roi_mask = np.zeros((h, w), dtype=np.uint8)
    shifted = contour.copy()
    shifted[:, 0, 0] -= x
    shifted[:, 0, 1] -= y
    cv2.drawContours(roi_mask, [shifted], -1, 255, cv2.FILLED)

    dist = cv2.distanceTransform(roi_mask, cv2.DIST_L2, 5)
    max_dist = float(dist.max()) if dist.size else 0.0
    if max_dist < 6.0:
        return [(x + offset_x, y + offset_y, w, h)]

    # Local peaks above 58% of peak radius indicate distinct adjacent objects.
    peaks = np.where(dist >= 0.58 * max_dist, np.uint8(255), np.uint8(0))
    peaks = cv2.morphologyEx(peaks, cv2.MORPH_OPEN, np.ones((3, 3), dtype=np.uint8))
    num_labels, labels = cv2.connectedComponents(peaks)
    if num_labels <= 2:
        return [(x + offset_x, y + offset_y, w, h)]

    # Partition foreground pixels to nearest peak marker.
    markers = labels.astype(np.int32) + 1
    markers[roi_mask == 0] = 0
    roi_bgr = cv2.cvtColor(roi_mask, cv2.COLOR_GRAY2BGR)
    markers = cv2.watershed(roi_bgr, markers)

    boxes: List[Tuple[int, int, int, int]] = []
    for label_id in range(2, num_labels + 1):
        ys, xs = np.where(markers == label_id)
        if xs.size == 0 or ys.size == 0:
            continue
        bx0, bx1 = int(xs.min()), int(xs.max()) + 1
        by0, by1 = int(ys.min()), int(ys.max()) + 1
        bw, bh = bx1 - bx0, by1 - by0
        if bw * bh >= min_area:
            boxes.append((x + bx0 + offset_x, y + by0 + offset_y, bw, bh))
    return boxes or [(x + offset_x, y + offset_y, w, h)]


def _merge_occluded_fragments(
    boxes: List[Tuple[int, int, int, int]],
    occluders: Sequence[Tuple[int, int, int, int]],
    max_gap_px: int = 45,
) -> List[Tuple[int, int, int, int]]:
    """Rejoin vehicle fragments split by an overlapping foreground object (e.g. pedestrian)."""
    if len(boxes) < 2 or not occluders:
        return boxes

    merged = list(boxes)
    changed = True
    while changed:
        changed = False
        next_list: List[Tuple[int, int, int, int]] = []
        used = [False] * len(merged)
        for i in range(len(merged)):
            if used[i]:
                continue
            ax, ay, aw, ah = merged[i]
            for j in range(i + 1, len(merged)):
                if used[j]:
                    continue
                bx, by, bw, bh = merged[j]
                # Check vertical alignment.
                inter_y = max(0, min(ay + ah, by + bh) - max(ay, by))
                min_h = max(1, min(ah, bh))
                if inter_y / min_h < 0.45:
                    continue
                left, right = ((ax, ay, aw, ah), (bx, by, bw, bh)) if ax <= bx else ((bx, by, bw, bh), (ax, ay, aw, ah))
                gap_x1 = left[0] + left[2]
                gap_x2 = right[0]
                gap = gap_x2 - gap_x1
                if not (-4 <= gap <= max_gap_px):
                    continue
                bridge_box = (
                    gap_x1 - 2,
                    min(left[1], right[1]),
                    max(4, gap + 4),
                    max(left[1] + left[3], right[1] + right[3]) - min(left[1], right[1]),
                )
                if any(_bbox_iou(bridge_box, occ) > 0.02 for occ in occluders):
                    nx0 = min(ax, bx)
                    ny0 = min(ay, by)
                    nx1 = max(ax + aw, bx + bw)
                    ny1 = max(ay + ah, by + bh)
                    ax, ay, aw, ah = nx0, ny0, nx1 - nx0, ny1 - ny0
                    used[j] = True
                    changed = True
            used[i] = True
            next_list.append((ax, ay, aw, ah))
        merged = next_list
    return merged


class StaticObjectDetector:
    """Offline OpenCV static image detector with per-class color rendering."""
    def __init__(
        self,
        cascade_dir: Optional[str | Path] = None,
        roi_config: Optional[Dict[str, List[float]]] = None,
        enable_hog_people: bool = True,
    ) -> None:
        self.hog = None
        if enable_hog_people and hasattr(cv2, "HOGDescriptor"):
            hog = cv2.HOGDescriptor()
            hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
            self.hog = hog
        self.cascades: Dict[str, Any] = {}
        if cascade_dir is not None and hasattr(cv2, "CascadeClassifier"):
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
        road_bbox: Optional[Tuple[int, int, int, int]] = None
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
                    if infra_label == "roads":
                        road_bbox = bbox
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

        # 4. Calibrated HSV road-object detection & anti-merged contour fallback.
        has_vehicle_cascade = any(
            cls in self.cascades for cls in ("cars", "motorbikes", "scooters")
        )
        if not has_vehicle_cascade:
            search_bbox = road_bbox or (0, int(0.35 * img_h), img_w, int(0.65 * img_h))
            # Slightly expand top edge so vehicles near the gate threshold are included.
            pad_top = min(search_bbox[1], int(0.05 * img_h))
            rx, ry, rw, rh = _clip_bbox(
                search_bbox[0],
                search_bbox[1] - pad_top,
                search_bbox[2],
                search_bbox[3] + pad_top,
                img_w,
                img_h,
            )
            if rw > 16 and rh > 16:
                roi_detections = self._detect_calibrated_color_objects(
                    frame, (rx, ry, rw, rh), existing=detections
                )
                if not roi_detections:
                    roi_detections = self._detect_road_contours_fallback(
                        frame, (rx, ry, rw, rh), existing=detections
                    )
                detections.extend(roi_detections)

        return _nms_boxes(detections, iou_threshold=0.45)

    def _detect_calibrated_color_objects(
        self,
        frame: np.ndarray,
        roi_bbox: Tuple[int, int, int, int],
        existing: Sequence[Detection],
    ) -> List[Detection]:
        """Detect calibrated color-coded road objects without merging across classes."""
        rx, ry, rw, rh = roi_bbox
        img_h, img_w = frame.shape[:2]
        roi = frame[ry : ry + rh, rx : rx + rw]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        road_area = max(1, rw * rh)

        # Detect pedestrians first so occluded vehicle fragments can be re-bridged.
        people_boxes: List[Tuple[int, int, int, int]] = [
            d.bbox for d in existing if d.label == "people"
        ]
        results: List[Detection] = []

        yellow_mask = cv2.inRange(
            hsv, np.array([21, 110, 130], dtype=np.uint8), np.array([36, 255, 255], dtype=np.uint8)
        )
        yellow_mask = cv2.morphologyEx(yellow_mask, cv2.MORPH_OPEN, np.ones((3, 3), dtype=np.uint8))
        y_contours, _ = cv2.findContours(yellow_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in y_contours:
            if cv2.contourArea(cnt) < 160:
                continue
            for bx, by, bw, bh in _split_merged_contour_boxes(
                yellow_mask, cnt, rx, ry, min_area=160, max_single_area=int(road_area * 0.04)
            ):
                clipped = _clip_bbox(bx, by, bw, bh, img_w, img_h)
                if clipped[2] >= 8 and clipped[3] >= 16:
                    people_boxes.append(clipped)
                    results.append(
                        Detection(
                            label="people",
                            bbox=clipped,
                            confidence=0.90,
                            source="opencv_color_contour",
                        )
                    )

        class_specs = [
            ("cars", (95, 75, 65), (132, 255, 255), 1100, int(road_area * 0.08), 0.93),
            ("motorbikes", (6, 115, 120), (20, 255, 255), 420, int(road_area * 0.04), 0.90),
            ("scooters", (38, 95, 90), (85, 255, 255), 320, int(road_area * 0.03), 0.89),
        ]
        for label, lower, upper, min_area, max_single_area, conf in class_specs:
            mask = cv2.inRange(hsv, np.array(lower, dtype=np.uint8), np.array(upper, dtype=np.uint8))
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), dtype=np.uint8))
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            raw_boxes: List[Tuple[int, int, int, int]] = []
            for cnt in contours:
                c_area = cv2.contourArea(cnt)
                if c_area < 80:
                    continue
                split_boxes = _split_merged_contour_boxes(
                    mask,
                    cnt,
                    rx,
                    ry,
                    min_area=80,
                    max_single_area=max(min_area * 2, max_single_area),
                )
                raw_boxes.extend(split_boxes)

            # Rejoin vehicle halves if a pedestrian overlaps the middle of a single vehicle.
            rejoined = _merge_occluded_fragments(raw_boxes, people_boxes, max_gap_px=45)
            for bx, by, bw, bh in rejoined:
                clipped = _clip_bbox(bx, by, bw, bh, img_w, img_h)
                if clipped[2] * clipped[3] >= min_area and clipped[2] >= 18 and clipped[3] >= 14:
                    results.append(
                        Detection(
                            label=label,
                            bbox=clipped,
                            confidence=conf,
                            source="opencv_color_contour",
                        )
                    )

        return results

    def _detect_road_contours_fallback(
        self,
        frame: np.ndarray,
        roi_bbox: Tuple[int, int, int, int],
        existing: Sequence[Detection],
    ) -> List[Detection]:
        """Real-photo fallback: isolate non-asphalt foreground blobs and split merged objects."""
        rx, ry, rw, rh = roi_bbox
        img_h, img_w = frame.shape[:2]
        roi = frame[ry : ry + rh, rx : rx + rw]
        lab = cv2.cvtColor(roi, cv2.COLOR_BGR2LAB).astype(np.float32)
        median_lab = np.median(lab.reshape(-1, 3), axis=0)
        dist = np.linalg.norm(lab - median_lab, axis=2)

        fg_mask = np.where(dist > 28.0, np.uint8(255), np.uint8(0))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, np.ones((3, 3), dtype=np.uint8))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, np.ones((5, 5), dtype=np.uint8))

        road_area = max(1, rw * rh)
        min_area = max(350, int(road_area * 0.002))
        max_single_area = max(3500, int(road_area * 0.06))
        existing_people = [d.bbox for d in existing if d.label == "people"]

        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections: List[Detection] = []
        for cnt in contours:
            if cv2.contourArea(cnt) < min_area:
                continue
            for bx, by, bw, bh in _split_merged_contour_boxes(
                fg_mask, cnt, rx, ry, min_area=min_area, max_single_area=max_single_area
            ):
                clipped = _clip_bbox(bx, by, bw, bh, img_w, img_h)
                cx, cy, cw, ch = clipped
                area = cw * ch
                # Skip thin lane dashes and oversized background artifacts.
                if ch < 14 or cw < 14 or area > int(road_area * 0.35):
                    continue
                if any(_bbox_iou(clipped, p) > 0.40 for p in existing_people):
                    continue
                area_ratio = area / road_area
                aspect = cw / max(1, ch)
                if area_ratio < 0.012 and aspect < 1.1:
                    label = "scooters"
                elif area_ratio < 0.022:
                    label = "motorbikes"
                else:
                    label = "cars"
                detections.append(
                    Detection(
                        label=label,
                        bbox=clipped,
                        confidence=0.62,
                        source="opencv_road_contour",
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
