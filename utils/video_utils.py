"""
Video Utilities
Helper functions for video processing.
"""

import cv2
import os


def get_video_info(video_path):
    """Get basic information about a video file.

    Returns:
        dict with fps, frame_count, duration, width, height
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video: {video_path}")

    info = {
        'fps': cap.get(cv2.CAP_PROP_FPS),
        'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
    }
    info['duration'] = info['frame_count'] / info['fps'] if info['fps'] > 0 else 0

    cap.release()
    return info


def extract_thumbnail(video_path, output_path=None, timestamp=1.0):
    """Extract a thumbnail frame from a video.

    Args:
        video_path: Path to video file
        output_path: Path for output image (auto-generated if None)
        timestamp: Time in seconds to capture the thumbnail

    Returns:
        Path to the saved thumbnail
    """
    if output_path is None:
        base = os.path.splitext(video_path)[0]
        output_path = base + '_thumbnail.jpg'

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    target_frame = int(timestamp * fps)

    cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
    ret, frame = cap.read()
    cap.release()

    if ret:
        cv2.imwrite(output_path, frame)
        return output_path

    return None


def allowed_file(filename, allowed_extensions):
    """Check if a filename has an allowed extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions
