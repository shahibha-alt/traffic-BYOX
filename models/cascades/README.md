# Optional Haar Cascade XMLs (`models/cascades/`)

Place OpenCV Haar cascade `.xml` files here if you want `src/vision/static_detector.py` to run cascade-based object detection on static gate images.

Expected filenames (matching `DEFAULT_CASCADE_FILES` in `src/vision/static_detector.py`):
- `haarcascade_fullbody.xml` (`people`)
- `haarcascade_cars.xml` (`cars`)
- `haarcascade_motorbikes.xml` (`motorbikes`)
- `haarcascade_scooters.xml` (`scooters`)

> **Notes:**
> - Requires OpenCV `<5.0` (e.g., `pip install "opencv-python>=4.8,<5.0"`) so `cv2.CascadeClassifier` and `cv2.HOGDescriptor` are available.
> - Do **not** commit large binary model weights (`*.pt`, `*.onnx`) to Git.
