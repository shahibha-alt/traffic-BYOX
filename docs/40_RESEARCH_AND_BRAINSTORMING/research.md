# Research & Technical Notes — CampusFlow (`traffic-BYOX`)

## 1. OpenCV Vocabulary: Detection vs. Segmentation vs. Identification

Mentors highlighted that these three terms invoke distinct algorithms and should not be used interchangeably:

| Term | What It Does | Typical Output | Example Algorithms |
|---|---|---|---|
| **Detection** | Locates *where* objects are in an image and assigns a coarse class label. | Bounding box `(x, y, w, h)` + class + score | Haar Cascades, HOG + SVM, YOLO, SSD |
| **Segmentation** | Classifies *every pixel* belonging to an object/region (e.g., separating road surface from sidewalk). | Pixel mask / polygon | Thresholding, GrabCut, Watershed, U-Net, Mask R-CNN |
| **Identification / Re-ID** | Distinguishes a *specific instance* across views or matches an identity (out of scope for P1 privacy). | Instance ID / embedding match | Feature descriptors, metric learning, tracker Re-ID |

**P1 Decision:** Start with **static image object detection** (`people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`) outputting bounding boxes with per-class colors. **Multi-frame tracking** (arrays of tracked objects across frames) comes in P2.

---

## 2. Understanding Haar Cascades (for Debugging & Maintenance)

Haar Cascade classifiers (Viola–Jones) work by:
1. **Integral Image:** Precomputes summed pixel rectangles in $O(1)$ per lookup so rectangular edge/line/center features evaluate rapidly.
2. **Haar-Like Features:** Compute intensity differences between adjacent dark and light rectangular regions (useful for structured edges like pedestrians, car fronts/rears, or wheels).
3. **AdaBoost Feature Selection:** Picks a small set of informative features from tens of thousands of candidates.
4. **Cascade of Stages:** Evaluates easy-negative windows first and rejects background patches early, saving compute for candidate object windows.

**Key OpenCV Parameters (`detectMultiScale`):**
- `scaleFactor` (e.g., `1.1`): Image pyramid shrink ratio per scale step. Smaller values detect more sizes but run slower.
- `minNeighbors` (e.g., `3–6`): Minimum overlapping detections required to keep a box. Higher values cut false positives; lower values increase recall.
- `minSize`: Filters tiny noisy boxes.

**Important Environment Note (OpenCV 5.0.0):**
In this workspace (`opencv-python 5.0.0.93`), `cv2.data.haarcascades` contains no bundled `.xml` files. Therefore:
- Built-in `cv2.HOGDescriptor` (`getDefaultPeopleDetector()`) handles offline `people` detection out of the box.
- Custom/downloaded Haar `.xml` cascades can be dropped into `models/cascades/` and loaded automatically by `src/vision/static_detector.py`.

---

## 3. Mobile Phone Video Acquisition (Integrated from Yashwanth's `capture/data` Work)

- Since fixed CCTV access is not always available during development, prerecorded landscape mobile phone clips (`1080p`, `1–3 min`, fixed tripod/position, `.mp4`) are transferred via USB/Drive and stored locally (never committed to Git).
- `src/vision/video_reader.py` extracts static frames from prerecorded `.mp4` clips at configurable intervals so static object detection can be tested on 10+ representative frames before video tracking is added.

---

## 4. Fast "Type One" Models for Real-Time Gate Decisions

Mentors suggested pairing OpenCV detections with fast **Type One** (low-latency deterministic / lightweight ML) decision logic rather than slow LLM calls:
- Evaluating area occupancy, weighted counts, and queue growth with deterministic rules or a compact classifier takes `< 1 ms` per step and behaves predictably during live or simulated peak surges.
