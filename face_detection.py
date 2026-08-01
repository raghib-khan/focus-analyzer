"""
face_detection.py
------------------
Handles real-time face detection using OpenCV's Haar Cascade classifier.

Provides the FaceDetector class, which:
  - Detects faces in a BGR video frame.
  - Draws a colored bounding box + status label on top of the frame
    (green = Focused, red = Distracted/Idle).
"""

import os
import cv2


class FaceDetector:
    """Wraps OpenCV Haar Cascade face detection with drawing helpers."""

    def __init__(self, scale_factor: float = 1.1, min_neighbors: int = 5, min_size=(60, 60)):
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        if not os.path.exists(cascade_path):
            raise FileNotFoundError(
                f"Haar cascade file not found at {cascade_path}. "
                "Make sure opencv-python is installed correctly."
            )
        self.classifier = cv2.CascadeClassifier(cascade_path)
        self.scale_factor = scale_factor
        self.min_neighbors = min_neighbors
        self.min_size = min_size

    def detect_faces(self, frame):
        """Detect faces in a BGR frame. Returns a list of (x, y, w, h) boxes."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        faces = self.classifier.detectMultiScale(
            gray,
            scaleFactor=self.scale_factor,
            minNeighbors=self.min_neighbors,
            minSize=self.min_size,
        )
        return faces

    def face_present(self, faces) -> bool:
        """Return True if at least one face box was detected."""
        return len(faces) > 0

    def annotate_frame(self, frame, faces, status: str):
        """
        Draw bounding boxes + a status label on the frame.
        Green box  -> Focused
        Red box    -> Distracted / Idle
        """
        color = (0, 200, 0) if status == "Focused" else (0, 0, 255)

        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            label = status
            (text_w, text_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
            top = max(y - text_h - 12, 0)
            cv2.rectangle(frame, (x, top), (x + text_w + 6, y), color, -1)
            cv2.putText(
                frame, label, (x + 3, y - 6 if y - 6 > 0 else y + text_h),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA
            )

        if len(faces) == 0:
            cv2.putText(
                frame, "No face detected - Idle", (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2, cv2.LINE_AA
            )
        return frame
