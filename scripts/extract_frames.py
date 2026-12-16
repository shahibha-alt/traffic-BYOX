import os
import cv2

video_path = "data/uploads/traffic/sample1.mp4"
output_folder = "outputs/extracted_frames"

os.makedirs(output_folder, exist_ok=True)

video = cv2.VideoCapture(video_path)

if not video.isOpened():
    print("Unable to open video")
    exit()

frame_count = 0

while True:
    success, frame = video.read()
    if not success:
        break

    if frame_count % 10 == 0:
        filename = os.path.join(output_folder, f"frame_{frame_count}.jpg")
        cv2.imwrite(filename, frame)

    frame_count += 1

video.release()

print("Frame extraction completed")
print("Total frames read:", frame_count)
