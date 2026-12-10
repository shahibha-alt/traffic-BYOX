---
name: opencv-static-detection
description: Conventions and debugging rules for Phase 1 static OpenCV object detection in CampusFlow.
---

# OpenCV Static Detection Skill

1. **Follow `prd.md` Class & Color Contract:** Always import `CLASS_COLORS` from `src/vision/static_detector.py` so `people`, `gates`, `roads`, `cars`, `motorbikes`, and `scooters` keep exact BGR colors.
2. **Vocabulary Precision:** Keep **detection** (`(x, y, w, h)` boxes), **segmentation** (pixel masks), and **identification** (tracking/instance IDs) separate.
3. **Offline Reliability:** OpenCV 5.0.0 in this workspace has no XMLs in `cv2.data.haarcascades`. Use `cv2.HOGDescriptor_getDefaultPeopleDetector()` for built-in `people` detection, load custom `.xml` cascades from `models/cascades/` when present, and never crash if optional cascade weights are absent.
4. **Structured Output:** Always emit both annotated images and machine-readable JSON (`bbox`, `area_px`, `confidence`, `class`) so `src/analytics/congestion_model.py` consumes detections directly.
