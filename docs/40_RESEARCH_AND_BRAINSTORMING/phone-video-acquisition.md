# Situation 1 – Phone-Based Video Acquisition and Data Collection

## 1. Overview

Since a physical CCTV or IP camera is not available, mobile phone recordings will be used as the primary source of traffic and parking video data.

Traffic videos will be recorded using a mobile phone, transferred to a laptop and processed using Python, OpenCV and the CampusFlow backend.

The objective is to simulate the video input required by the system and extract useful traffic and parking analytics.

## 2. System Workflow

```text
Mobile Phone
     |
     | Record Traffic Videos
     v
Video Transfer
     |
     | USB Cable / Google Drive
     v
Laptop
     |
     | Store Video Files
     v
Python + OpenCV
     |
     | Extract Video Frames
     v
YOLO Vehicle Detection
     |
     v
ByteTrack Vehicle Tracking
     |
     v
Traffic and Parking Analytics
     |
     v
FastAPI + SQLite
     |
     v
CampusFlow Dashboard
```

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Mobile Phone Camera | Record traffic and parking videos |
| USB / Google Drive | Transfer videos to the laptop |
| Python | Implement video acquisition |
| OpenCV | Read videos and extract frames |
| FastAPI | Receive and manage uploaded videos |
| SQLite | Store video details and analytics |
| YOLO | Detect and classify vehicles |
| ByteTrack | Track vehicles across video frames |
| React | Display collected analytics |

## 4. Video Recording

Traffic videos will be recorded using a mobile phone at suitable locations.

The recordings should capture:
- Vehicles entering and leaving a monitored area.
- Different vehicle categories such as cars, motorcycles, buses and trucks.
- Different traffic densities.
- Vehicle movement along a visible road section.
- Parking areas with vehicles entering and leaving.

### Recommended Recording Specifications

| Parameter | Recommended Setting |
|---|---|
| Video Format | MP4 |
| Orientation | Landscape |
| Resolution | 1080p |
| Duration | 1–3 minutes per initial sample |
| Camera Position | Stable and fixed |
| Recording Type | Continuous video |

Record from a safe location and obtain permission where necessary. Avoid capturing identifiable personal information.

## 5. Video Transfer and Storage

After recording, videos will be transferred from the mobile phone to the laptop using a USB cable or Google Drive.

The videos will be organised into separate folders based on their purpose.

### Project Folder Structure

```text
CampusFlow/
│
├── backend/
│   ├── main.py
│   ├── functions.py
│   └── campusflow.db
│
├── uploads/
│   ├── traffic/
│   │   ├── phone_video_1.mp4
│   │   ├── phone_video_2.mp4
│   │   └── phone_video_3.mp4
│   │
│   └── parking/
│       ├── parking_video_1.mp4
│       └── parking_video_2.mp4
│
├── camera/
│   ├── read_video.py
│   ├── extract_frames.py
│   ├── upload_video.py
│   ├── upload_parking.py
│   └── test_detection.py
│
├── ai_engine/
│   ├── detection.py
│   ├── tracking.py
│   ├── traffic.py
│   └── parking.py
│
├── extracted_frames/
├── requirements.txt
└── README.md
```

## 6. Video Acquisition Using OpenCV

OpenCV will be used to access the transferred video files and extract individual frames.

Install the required package:

```bash
pip install opencv-python
```

Create a Python file named `read_video.py`.

```python
import cv2

video = cv2.VideoCapture("uploads/traffic/phone_video_1.mp4")

if not video.isOpened():
    print("Unable to open video")
    exit()

while True:
    success, frame = video.read()

    if not success:
        break

    cv2.imshow("CampusFlow Traffic Video", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

video.release()
cv2.destroyAllWindows()
```

### Working

1. `VideoCapture()` opens the transferred video file.
2. `read()` extracts individual frames.
3. `imshow()` displays the extracted frames.
4. `waitKey()` allows the user to stop playback.
5. `release()` releases the video resource.

## 7. FastAPI Backend Integration

After validating the video, it will be uploaded to the CampusFlow backend using the video upload endpoint.

Start the backend server:

```bash
cd backend
uvicorn main:app --reload --port 8001
```

**API Endpoint:**

```text
POST /videos/upload
```

### Processing Workflow

1. Select the recorded video from the laptop.
2. Send the video file to the FastAPI backend.
3. Receive the uploaded file.
4. Store it in the appropriate traffic or parking folder.
5. Save the video details in the SQLite database.
6. Generate a video ID for further processing.

The video can then be processed using the endpoints:

| Endpoint | Purpose |
|---|---|
| POST `/videos/upload` | Upload recorded videos |
| GET `/videos` | Retrieve uploaded videos |
| GET `/videos/{id}` | Retrieve video details |
| POST `/traffic/process/{id}` | Process traffic videos |
| POST `/parking/process/{id}` | Process parking videos |

## 8. Data Extraction and Analysis

The uploaded videos will be processed using the computer vision pipeline.

### Vehicle Detection
YOLO will identify and classify vehicles into categories:
- Cars
- Motorcycles
- Buses
- Trucks

### Vehicle Tracking
ByteTrack will assign tracking IDs to detected vehicles and maintain their identities across consecutive frames.

### Traffic Analytics

The system will collect:
- Total unique vehicle count.
- Incoming and outgoing vehicle counts.
- Vehicle classification.
- Traffic density.
- Congestion level.

### Parking Analytics

The system will collect:
- Total parking spaces.
- Occupied parking spaces.
- Available parking spaces.
- Parking occupancy percentage.

Parking occupancy will be calculated using:

```text
Occupancy Percentage =
(Occupied Spaces / Total Spaces) * 100
```

## 9. Limitations

- The system depends on the quality of mobile phone recordings.
- Camera movement may affect detection and tracking accuracy.
- Poor lighting and vehicle obstruction may reduce detection performance.
- Pre-recorded videos do not provide continuously changing live camera input.
- Accurate speed estimation requires camera calibration.
- Parking occupancy requires predefined parking-space regions.
