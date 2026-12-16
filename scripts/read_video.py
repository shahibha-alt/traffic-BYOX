import cv2

video_path = "data/uploads/traffic/sample1.mp4"
video = cv2.VideoCapture(video_path)

if not video.isOpened():
    print("Unable to open video")
    exit()

print("Video opened successfully")

while True:
    success, frame = video.read()
    if not success:
        print("Video completed")
        break

    cv2.imshow("CampusFlow Traffic Video", frame)

    if cv2.waitKey(25) & 0xFF == ord("q"):
        break

video.release()
cv2.destroyAllWindows()
