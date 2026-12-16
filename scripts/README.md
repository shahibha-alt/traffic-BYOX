# Utility Scripts (`scripts/`)

## Purpose
Standalone CLI helper scripts for testing camera/video playback, extracting frames, running YOLO preview detection, and uploading sample clips to the FastAPI backend (`http://127.0.0.1:8001`).

## Contents
- `extract_frames.py` — samples every 10th frame from `data/uploads/traffic/sample1.mp4` into `outputs/extracted_frames/`
- `read_video.py` — previews `data/uploads/traffic/sample1.mp4` in an OpenCV window
- `test_detection.py` — runs live YOLO preview (`models/yolo11n.pt`) on `data/uploads/traffic/sample1.mp4`
- `upload_video.py` — uploads a traffic clip via `POST /videos/upload`
- `upload_parking.py` — uploads a parking clip via `POST /videos/upload`

## Usage
Run from the repository root with your virtual environment activated:

```powershell
python scripts/extract_frames.py
```
