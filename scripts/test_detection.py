import cv2
from ultralytics import YOLO

model = YOLO("models/yolo11n.pt")
video = cv2.VideoCapture("data/uploads/traffic/sample1.mp4")

if not video.isOpened():
    print("Unable to open video")
    exit()

while True:
    success, frame = video.read()
    if not success:
        break

    results = model(frame)
    output_frame = results[0].plot()

    cv2.imshow("CampusFlow Vehicle Detection", output_frame)

    if cv2.waitKey(25) & 0xFF == ord("q"):
        break

video.release()
cv2.destroyAllWindows()
