"""
data_logger.py
----------------
Session time tracking (Focused / Distracted / Idle) and persistence of
daily session summaries to a CSV history file, plus a helper to load
that history back for the analytics dashboard.
"""

import os
import csv
import time
from datetime import datetime

import pandas as pd

CSV_FIELDS = ["date", "timestamp", "focus_time", "distracted_time", "idle_time", "focus_score"]


class SessionLogger:
    """Accumulates wall-clock time spent in each status during a live session."""

    def __init__(self):
        self.times = {"Focused": 0.0, "Distracted": 0.0, "Idle": 0.0}
        self._last_status = None
        self._last_time = None

    def start(self):
        """Reset all counters and begin a fresh session."""
        self.times = {"Focused": 0.0, "Distracted": 0.0, "Idle": 0.0}
        self._last_status = None
        self._last_time = time.time()

    def update(self, status: str):
        """
        Call this on every tick/frame with the freshly classified status.
        Adds the elapsed time since the previous call to the *previous*
        status bucket, then remembers the new status.
        """
        now = time.time()
        if self._last_status is not None and self._last_time is not None:
            elapsed = now - self._last_time
            if elapsed > 0:
                self.times[self._last_status] = self.times.get(self._last_status, 0.0) + elapsed
        self._last_status = status
        self._last_time = now

    def total_time(self) -> float:
        return sum(self.times.values())

    def focus_score(self) -> float:
        total = self.total_time()
        if total <= 0:
            return 0.0
        return round((self.times["Focused"] / total) * 100, 2)

    def snapshot(self) -> dict:
        """Return current totals + focus score, rounded for display/storage."""
        return {
            "focus_time": round(self.times["Focused"], 2),
            "distracted_time": round(self.times["Distracted"], 2),
            "idle_time": round(self.times["Idle"], 2),
            "focus_score": self.focus_score(),
        }


def save_session(csv_path: str, logger: SessionLogger) -> dict:
    """Append the finished session's totals as one row in the CSV history."""
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    file_exists = os.path.isfile(csv_path) and os.path.getsize(csv_path) > 0

    snap = logger.snapshot()
    row = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "focus_time": snap["focus_time"],
        "distracted_time": snap["distracted_time"],
        "idle_time": snap["idle_time"],
        "focus_score": snap["focus_score"],
    }

    with open(csv_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)

    return row


def load_history(csv_path: str) -> pd.DataFrame:
    """Load the CSV history into a DataFrame for the analytics page."""
    if not os.path.isfile(csv_path):
        return pd.DataFrame(columns=CSV_FIELDS)
    try:
        df = pd.read_csv(csv_path)
        if df.empty:
            return pd.DataFrame(columns=CSV_FIELDS)
        return df
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=CSV_FIELDS)
