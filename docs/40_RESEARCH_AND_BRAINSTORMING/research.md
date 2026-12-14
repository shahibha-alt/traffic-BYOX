# Research & Technical Notes — CampusFlow (`traffic-BYOX`)

## 1. Image Sampling Debate: 15 Images/Min vs. Continuous Video (30–60 FPS)

Mentors raised a critical signal-processing constraint: **signals should be sampled only at the rate required**.

### Sampling Interval Comparison
- **Continuous Video (30–60 FPS = 1,800–3,600 frames/min):**
  - *Oversampling defects:* Adjacent frames separated by 16–33 ms show virtually identical vehicle positions at a slow-moving college gate. Processing 30–60 FPS wastes ~99% of CPU/storage, inflates duplicate detections of stagnant cars, and amplifies frame-to-frame bounding-box jitter into noisy false trend spikes.
- **Timestamped Snapshot Sampling (~15 images/minute = 1 frame every 4 s; 3–4 s range):**
  - *Note on arithmetic:* `60 s / 4 s = 15 images/minute` (whereas `60 s / 3 s = 20 images/minute`). Both fall in the low-rate snapshot regime mentors recommended—saving >99% compute/storage while giving clean **5–10 s** comparison pairs (`2 frames = 8 s`) and **7–30 samples** across a `30 s–2 min` trend window.
- **Edge Cases & Failure Modes to Watch:**
  1. *Fast scooter pass-through:* A fast two-wheeler crossing the gate in `< 3 s` might appear in only 1 snapshot (under-counted in single snapshots, though true congestion depends on lingering occupancy, not fast pass-throughs!).
  2. *Constant-density ambiguity:* Seeing 8 vehicles at `t = 0 s` and 8 vehicles at `t = 8 s` could mean smooth `STEADY_FLOW` (8 left, 8 arrived) or total `STAGNANT` gridlock (same 8 stuck). Solved by checking placement displacement across 2–3 snapshots.
  3. *Transient occlusion / lighting drop:* One blurry or occluded frame at a `4 s` cadence affects 1/15th of a minute; mitigated by evaluating trends over a `30 s–2 min` window rather than reacting to a single outlier frame.

---

## 2. Why Fixed-Viewport Density Beats Distance Measurement

- Measuring pixel-to-meter distance between cars or from cars to the gate requires full camera homography calibration and breaks whenever camera tilt/angle shifts slightly.
- With a **fixed camera viewport**, the monitored area is constant, so counting detected objects (weighted by class footprint) gives **density directly** without fragile perspective distance math.

---

## 3. OpenCV Vocabulary: Detection vs. Segmentation vs. Identification

| Term | What It Does | Typical Output | Example Algorithms |
|---|---|---|---|
| **Detection** | Locates *where* objects are in an image and assigns a class label. | Bounding box `(x, y, w, h)` + class + score | Haar Cascades, HOG + SVM, YOLO, SSD |
| **Segmentation** | Classifies *every pixel* belonging to an object/region. | Pixel mask / polygon | Thresholding, GrabCut, Watershed, U-Net |
| **Identification / Re-ID** | Distinguishes a *specific instance* across views (out of scope for P1 privacy). | Instance ID / embedding match | Feature descriptors, tracker Re-ID |

---

## 4. Haar Cascades & Offline OpenCV Notes

- Haar Cascades use **Integral Images**, **Haar-like edge/line features**, **AdaBoost**, and a **Cascade of Stages** tuned via `scaleFactor`, `minNeighbors`, and `minSize`.
- In this environment (`opencv-python 5.0.0.93`), `cv2.data.haarcascades` contains no bundled `.xml` files, so `src/vision/static_detector.py` uses built-in `cv2.HOGDescriptor` (`getDefaultPeopleDetector()`) for offline `people` detection and optionally loads custom `.xml` cascades from `models/cascades/`.

---

## 5. Fast "Type One" Models for Gate Decisions

Deterministic rule/scoring evaluation takes `< 1 ms` per snapshot and pairs cleanly with low-rate `15 images/minute` density/trend metrics without LLM latency.
