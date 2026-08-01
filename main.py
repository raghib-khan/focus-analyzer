"""
main.py
--------
Standalone command-line runner for the AI Focus & Distraction Analyzer.

Opens the webcam directly via cv2.imshow and prints/overlays live status.
This is a lightweight alternative to the Streamlit dashboard (app.py) -
useful if you just want the raw OpenCV window, or want to see all the
modules wired together in the simplest possible way.

Run:
    python main.py

Press 'q' in the video window to stop and save the session to
data/history.csv.
"""

import os
import time

import cv2

from face_detection import FaceDetector
from activity_tracker import ActiveWindowTracker
from focus_logic import FocusEngine
from data_logger import SessionLogger, save_session
from utils.helpers import load_config, format_seconds, play_alert_sound

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
HISTORY_CSV = os.path.join(BASE_DIR, "data", "history.csv")


def run():
    config = load_config(CONFIG_PATH)
    detector = FaceDetector()
    window_tracker = ActiveWindowTracker()
    engine = FocusEngine(config)
    logger = SessionLogger()
    logger.start()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: could not open webcam (index 0). Check camera connection/permissions.")
        return

    print("AI Focus & Distraction Analyzer running. Press 'q' in the video window to stop.")

    distracted_since = None
    alert_threshold = config.get("distraction_alert_seconds", 30)

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("ERROR: failed to read frame from webcam.")
                break

            faces = detector.detect_faces(frame)
            face_detected = detector.face_present(faces)
            window_title = window_tracker.get_active_window_title()
            status = engine.classify(face_detected, window_title)
            logger.update(status)

            # Bonus: alert sound if distracted for too long without a break.
            if status == "Distracted":
                if distracted_since is None:
                    distracted_since = time.time()
                elif time.time() - distracted_since > alert_threshold:
                    play_alert_sound()
                    distracted_since = time.time()
            else:
                distracted_since = None

            frame = detector.annotate_frame(frame, faces, status)

            snap = logger.snapshot()
            hud = (
                f"Status: {status} | Window: {window_title[:40]} | "
                f"Focus: {format_seconds(snap['focus_time'])} "
                f"Distracted: {format_seconds(snap['distracted_time'])} "
                f"Idle: {format_seconds(snap['idle_time'])} "
                f"Score: {snap['focus_score']}%"
            )
            cv2.putText(
                frame, hud, (10, frame.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1, cv2.LINE_AA
            )

            cv2.imshow("AI Focus & Distraction Analyzer", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        row = save_session(HISTORY_CSV, logger)
        print("Session saved:", row)


if __name__ == "__main__":
    run()
