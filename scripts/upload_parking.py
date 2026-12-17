import requests

url = "http://127.0.0.1:8001/videos/upload"
video_path = "data/uploads/parking/parking_video_1.mp4"

with open(video_path, "rb") as video:
    files = {
        "file": ("parking_video_1.mp4", video, "video/mp4")
    }
    response = requests.post(url, files=files, data={"category": "parking"})

if response.ok:
    print("Parking video uploaded successfully")
    print(response.json())
else:
    print("Upload failed")
    print(response.status_code)
    print(response.text)
