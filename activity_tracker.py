import cv2
import mediapipe as mp
import math
import time


class ActivityTracker:

    def __init__(self):

        self.face_mesh = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6
        )

        self.baseline = None

        self.status = "Idle"

        self.last_status_time = time.time()


    # -----------------------------
    # Calculate head movement
    # -----------------------------
    def calculate_head_position(self, landmarks, width, height):

        nose = landmarks[1]

        left_eye = landmarks[33]

        right_eye = landmarks[263]


        nose_x = nose.x * width
        nose_y = nose.y * height


        left_x = left_eye.x * width
        right_x = right_eye.x * width


        eye_center_x = (left_x + right_x) / 2


        face_width = max(abs(right_x - left_x), 1)


        dx = (nose_x - eye_center_x) / face_width


        return dx, nose_y / height



    # -----------------------------
    # Detect focus
    # -----------------------------
    def process_frame(self, frame):

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )


        results = self.face_mesh.process(rgb)


        if not results.multi_face_landmarks:

            self.status = "No Face"

            return frame, self.status



        landmarks = results.multi_face_landmarks[0].landmark


        h, w, _ = frame.shape


        dx, dy = self.calculate_head_position(
            landmarks,
            w,
            h
        )



        # First frame calibration
        if self.baseline is None:

            self.baseline = (
                dx,
                dy
            )


        base_dx, base_dy = self.baseline



        yaw_difference = abs(dx - base_dx)

        vertical_difference = abs(dy - base_dy)



        # Detection threshold

        if yaw_difference > 0.18:

            self.status = "Looking Away"


        elif vertical_difference > 0.12:

            self.status = "Head Movement"


        else:

            self.status = "Focused"



        # Draw face mesh

        for face_landmarks in results.multi_face_landmarks:

            mp.solutions.drawing_utils.draw_landmarks(
                frame,
                face_landmarks,
                mp.solutions.face_mesh.FACEMESH_CONTOURS
            )


        return frame, self.status



    # -----------------------------
    # Manual calibration
    # -----------------------------
    def recalibrate(self):

        self.baseline = None