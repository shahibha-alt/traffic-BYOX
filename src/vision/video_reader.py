"""Prerecorded video frame extraction and local camera capture utilities.

Refactored from Yashwanth's capture/data prototype into src/vision/ so P1
supports extracting static sample frames from prerecorded MP4/AVI clips as
well as recording local test clips cleanly.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

import cv2


def extract_frames(
    video_path: str | Path,
    output_dir: str | Path,
    max_frames: int = 10,
    step_seconds: float = 2.0,
) -> List[Path]:
    """Extract up to ``max_frames`` static JPG frames from a prerecorded video.

    Args:
        video_path: Path to a local ``.mp4`` or ``.avi`` video file.
        output_dir: Directory where extracted ``.jpg`` frames are written.
        max_frames: Maximum number of frames to save (must be >= 1).
        step_seconds: Target time interval between sampled frames in seconds.

    Returns:
        List of saved image paths in chronological order.

    Raises:
        FileNotFoundError: If ``video_path`` does not exist.
        ValueError: If ``max_frames`` < 1 or OpenCV cannot open the video.
    """
    if max_frames < 1:
        raise ValueError("max_frames must be at least 1")

    source = Path(video_path)
    if not source.is_file():
        raise FileNotFoundError(f"Video file not found: {source}")

    dest_dir = Path(output_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        capture.release()
        raise ValueError(f"Unable to open video file: {source}")

    saved_paths: List[Path] = []
    try:
        fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
        # Fall back to every 15th frame when container metadata omits FPS.
        frame_step = max(1, int(round(fps * step_seconds))) if fps > 0 and step_seconds > 0 else 15

        frame_index = 0
        while len(saved_paths) < max_frames:
            success, frame = capture.read()
            if not success:
                break

            if frame_index % frame_step == 0:
                frame_name = f"{source.stem}_frame_{len(saved_paths) + 1:02d}.jpg"
                out_path = dest_dir / frame_name
                if cv2.imwrite(str(out_path), frame):
                    saved_paths.append(out_path)

            frame_index += 1
    finally:
        capture.release()

    return saved_paths


def record_camera_clip(
    output_path: str | Path = "recordings/traffic_video.mp4",
    camera_index: int = 0,
    fps: float = 20.0,
    window_name: str = "CampusFlow Camera",
) -> Path:
    """Record a local MP4 clip from an attached camera until 'q' is pressed.

    Preserves Yashwanth's local OpenCV camera-capture workflow with safe
    resource cleanup.
    """
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    camera = cv2.VideoCapture(camera_index)
    if not camera.isOpened():
        camera.release()
        raise RuntimeError(f"Camera at index {camera_index} not found or inaccessible")

    writer = None
    try:
        while True:
            ret, frame = camera.read()
            if not ret:
                break

            if writer is None:
                height, width = frame.shape[:2]
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                writer = cv2.VideoWriter(str(target), fourcc, fps, (width, height))

            writer.write(frame)
            cv2.imshow(window_name, frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.release()
        if writer is not None:
            writer.release()
        cv2.destroyAllWindows()

    return target


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CampusFlow prerecorded video frame extractor")
    parser.add_argument("--video", help="Path to prerecorded MP4/AVI video file")
    parser.add_argument("--output-dir", default="data/sample_images", help="Directory for extracted JPG frames")
    parser.add_argument("--max-frames", type=int, default=10, help="Maximum frames to extract")
    parser.add_argument("--step-seconds", type=float, default=2.0, help="Seconds between extracted frames")
    parser.add_argument("--record", action="store_true", help="Record from local webcam instead of reading a file")
    parser.add_argument("--record-output", default="recordings/traffic_video.mp4", help="Output path when --record is set")
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    if args.record:
        saved = record_camera_clip(output_path=args.record_output)
        print(f"Recorded clip saved to {saved}")
        return

    if not args.video:
        raise SystemExit("Provide --video <path> or --record")

    frames = extract_frames(
        video_path=args.video,
        output_dir=args.output_dir,
        max_frames=args.max_frames,
        step_seconds=args.step_seconds,
    )
    print(f"Extracted {len(frames)} frame(s) into {args.output_dir}")


if __name__ == "__main__":
    main()
