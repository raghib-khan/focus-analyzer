import os
import time
import cv2
import pandas as pd
import streamlit as st
import mediapipe as mp

from face_detection import FaceDetector
from window_tracker import ActiveWindowTracker
from focus_logic import FocusEngine
from data_logger import SessionLogger, save_session, load_history
from utils.helpers import load_config, save_config

# -------------------- CONFIG --------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
HISTORY_CSV = os.path.join(BASE_DIR, "data", "history.csv")

st.set_page_config(page_title="Focus Analyzer", page_icon="🎯", layout="wide")

# -------------------- TIME FORMAT FIX --------------------
def format_time(seconds):
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60

    if h > 0:
        return f"{h}h {m}m {s}s"
    return f"{m}m {s}s"

# -------------------- CSS --------------------
st.markdown("""
<style>
body {
    background: linear-gradient(135deg, #0f172a, #020617);
    color: white;
}
.stButton>button {
    background: linear-gradient(135deg, #22c55e, #16a34a);
    color: white;
    border-radius: 12px;
    height: 50px;
    font-weight: 600;
}
.status-box {
    padding: 15px;
    border-radius: 12px;
    font-size: 20px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

# -------------------- STATE --------------------
def init_state():
    if "config" not in st.session_state:
        st.session_state.config = load_config(CONFIG_PATH)

    if "engine" not in st.session_state:
        st.session_state.engine = FocusEngine(st.session_state.config)

    if "detector" not in st.session_state:
        st.session_state.detector = FaceDetector()

    if "window_tracker" not in st.session_state:
        st.session_state.window_tracker = ActiveWindowTracker()

    if "logger" not in st.session_state:
        st.session_state.logger = SessionLogger()

    if "running" not in st.session_state:
        st.session_state.running = False

    if "cap" not in st.session_state:
        st.session_state.cap = None

    if "face_mesh" not in st.session_state:
        mp_face_mesh = mp.solutions.face_mesh
        st.session_state.face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

init_state()

# -------------------- SESSION --------------------
def start_session():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        st.error("Camera not detected")
        return

    st.session_state.cap = cap
    st.session_state.logger.start()
    st.session_state.running = True


def stop_session():
    st.session_state.running = False

    if st.session_state.cap:
        st.session_state.cap.release()

    save_session(HISTORY_CSV, st.session_state.logger)

# -------------------- LIVE VIEW --------------------
def live_view():
    if not st.session_state.running:
        st.info("Start session to begin")
        return

    cap = st.session_state.cap
    ok, frame = cap.read()

    if not ok:
        st.error("Camera error")
        return

    h, w, _ = frame.shape
    detector = st.session_state.detector

    faces = detector.detect_faces(frame)
    face_detected = detector.face_present(faces)

    status = "Idle"

    if face_detected:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = st.session_state.face_mesh.process(rgb)

        if results.multi_face_landmarks:
            for lm in results.multi_face_landmarks:
                landmarks = lm.landmark

                nose = landmarks[1]
                left_eye = landmarks[33]
                right_eye = landmarks[263]

                nose_x, nose_y = int(nose.x * w), int(nose.y * h)
                left_x, left_y = int(left_eye.x * w), int(left_eye.y * h)
                right_x, right_y = int(right_eye.x * w), int(right_eye.y * h)

                eye_center_x = (left_x + right_x) / 2
                eye_center_y = (left_y + right_y) / 2

                dx = nose_x - eye_center_x
                dy = nose_y - eye_center_y

                face_width = max(abs(right_x - left_x), 1e-6)

                dx_ratio = dx / face_width
                dy_ratio = dy / face_width

                # Recalibrate
                if st.button("Recalibrate", key="recal"):
                    st.session_state.baseline = (dx_ratio, dy_ratio)

                if "baseline" not in st.session_state:
                    st.session_state.baseline = (dx_ratio, dy_ratio)

                base_dx, base_dy = st.session_state.baseline

                if abs(dx_ratio - base_dx) > 0.25 or (dy_ratio - base_dy) > 0.35:
                    status = "Distracted"
                else:
                    window_title = st.session_state.window_tracker.get_active_window_title()
                    status = st.session_state.engine.classify(True, window_title)

    st.session_state.logger.update(status)

    frame = detector.annotate_frame(frame, faces, status)
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    st.image(frame, use_container_width=True)

    color = {
        "Focused": "#22c55e",
        "Distracted": "#ef4444",
        "Idle": "#eab308"
    }.get(status, "white")

    st.markdown(
        f"<div class='status-box' style='background:{color}20'>Status: {status}</div>",
        unsafe_allow_html=True
    )

    snap = st.session_state.logger.snapshot()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Focused", format_time(snap["focus_time"]))
    col2.metric("Distracted", format_time(snap["distracted_time"]))
    col3.metric("Idle", format_time(snap["idle_time"]))
    col4.metric("Score", f"{snap['focus_score']}%")

# -------------------- UI --------------------
st.title("🎯 AI Focus Analyzer")

col1, col2 = st.columns(2)

with col1:
    if st.button("▶ Start", disabled=st.session_state.running):
        start_session()

with col2:
    if st.button("⏹ Stop", disabled=not st.session_state.running):
        stop_session()

live_view()