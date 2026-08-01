# 🎯 AI Focus & Distraction Analyzer

A real-time desktop tool that tells you whether you're **Focused**, **Distracted**, or **Idle**
by combining webcam face detection with active-window/tab tracking against a list of
distracting websites/apps that *you* define.

---

## 1. Project Overview

The analyzer runs two things at once, several times per second:

1. **Face detection** on your webcam feed (OpenCV Haar Cascade) — are you actually in front of
   the screen?
2. **Active window/tab detection** on your OS — is the window you're looking at productive or
   one of your self-declared distractions (YouTube, Instagram, Netflix, ...)?

Those two signals are combined by a small **Focus Decision Engine**:

| Face detected? | Active window/tab            | Result         |
|-----------------|-------------------------------|----------------|
| No               | (any)                          | 🟡 Idle        |
| Yes              | Matches a distracting site     | 🔴 Distracted  |
| Yes              | Anything else                  | 🟢 Focused     |

Time spent in each state is tracked live, saved to a CSV history file at the end of every
session, and a **focus score** is computed:

```
focus_score = (focus_time / total_time) * 100
```

A Streamlit dashboard lets you start/stop sessions, edit your distraction list, watch the
live annotated webcam feed, and review historical trends.

---

## 2. Project Structure

```
focus-analyzer/
│
├── main.py               # CLI runner (plain OpenCV window, no browser needed)
├── app.py                # Streamlit dashboard (recommended way to run it)
├── face_detection.py     # FaceDetector: Haar Cascade detection + box/label drawing
├── activity_tracker.py   # ActiveWindowTracker: cross-platform active window title
├── focus_logic.py        # FocusEngine: the Focused/Distracted/Idle decision engine
├── data_logger.py        # SessionLogger + CSV save/load (history.csv)
├── config.json           # User-editable distracting sites / keywords / alert timing
├── data/
│   └── history.csv       # Appended session history (created automatically)
├── utils/
│   └── helpers.py        # config load/save, time formatting, alert beep
├── requirements.txt
└── README.md
```

Every module is imported and used by both `app.py` and `main.py` — there are no unused or
placeholder files. `data_logger.py`'s `SessionLogger`/`save_session`/`load_history` are the
same functions the Streamlit dashboard's Analytics page reads from.

---

## 3. Features

- 👁️ **Face detection** — OpenCV Haar Cascade, green box while Focused, red box while
  Distracted/Idle, status label drawn above the face.
- 🖥️ **Active window/tab tracking** — cross-platform: `pygetwindow` on Windows, `osascript`
  (AppleScript) on macOS, `xdotool`/`wmctrl` on Linux. Falls back to `"Unknown"` instead of
  crashing if none of these are available.
- 🚫 **User-defined distraction list** — enter comma-separated sites/apps in the sidebar
  (`youtube.com, instagram.com, netflix.com`), saved to `config.json`, used live by the
  detection logic. Matching also checks the bare site name (e.g. `youtube`) because real
  browser window titles usually show the page/site *name*, not the literal domain.
- 🧠 **Focus Decision Engine** — the rules table above, in `focus_logic.py`.
- ⏱️ **Session timers** — live Focused / Distracted / Idle counters (`data_logger.py`).
- 💾 **CSV history** — one row per finished session in `data/history.csv`
  (`date, timestamp, focus_time, distracted_time, idle_time, focus_score`).
- 📊 **Focus score** — `(focus_time / total_time) * 100`.
- 🌐 **Streamlit dashboard** — Start/Stop buttons, live status + timers + focus score,
  sidebar config editor for distracting sites/keywords/alert timing.
- 📁 **Config system** — `config.json` with `distracting_sites`, `productive_keywords`
  (optional whitelist that always overrides a distraction match), and
  `distraction_alert_seconds`.
- 📈 **Analytics page** — table of past sessions, focus/distracted/idle time per day, and
  focus-score trend line chart.
- 🔔 **Bonus: distraction alert** — plays a beep (`winsound` on Windows, terminal bell
  elsewhere) if you stay in the Distracted state longer than `distraction_alert_seconds`.

---

## 4. Installation

**Requirements:** Python 3.9+, a webcam, and (recommended) a real desktop session — this is a
local tool, not something meant to run on a headless server.

```bash
# 1. Clone/copy the project, then create a virtual environment
cd focus-analyzer
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install Python dependencies
pip install -r requirements.txt
```

**Linux only** — active window detection needs one system tool (pick one):

```bash
sudo apt install xdotool          # preferred
# or
sudo apt install wmctrl
```

**macOS** — active window detection uses the built-in `osascript`, nothing extra to install.
The first time you run it, macOS will prompt for **Accessibility** and **Camera** permissions
for your terminal/IDE — allow both.

**Windows** — `pygetwindow` (already in `requirements.txt`) handles active window detection;
no extra system tools needed.

---

## 5. How to Run

### Option A — Streamlit dashboard (recommended)

```bash
streamlit run app.py
```

This opens a browser dashboard where you can:
1. Type your distracting websites/apps into the sidebar and click **💾 Save config**.
2. Click **▶️ Start Session** to begin — the webcam feed, live status, and timers appear.
3. Click **⏹️ Stop Session** to end — the session is appended to `data/history.csv`.
4. Switch to the **Analytics** page in the sidebar to see history and charts.

> Note: "active window" always refers to the window that currently has OS-level focus on the
> machine running the script — if your browser tab showing the dashboard is itself the active
> window, that's what gets classified. For the most meaningful readings, run the dashboard in
> one monitor/window and do your work in another.

### Option B — Plain OpenCV window (no browser)

```bash
python main.py
```

Opens a single OpenCV window with the live annotated feed and an on-screen HUD showing status,
active window, timers, and focus score. Press **`q`** to stop — the session is saved to
`data/history.csv` automatically.

---

## 6. Configuration (`config.json`)

```json
{
  "distracting_sites": ["youtube.com", "instagram.com", "netflix.com", "facebook.com", "tiktok.com"],
  "productive_keywords": [],
  "distraction_alert_seconds": 30
}
```

- `distracting_sites` — any window/tab title containing one of these (or its bare name, e.g.
  `youtube`) counts as Distracted while a face is detected.
- `productive_keywords` — optional. If the window title contains one of these, it's always
  treated as productive, even if a distracting keyword also matches.
- `distraction_alert_seconds` — how long you can stay Distracted before the alert beep fires.

You can edit this file directly, or use the Streamlit sidebar (which writes back to it).

---

## 7. Future Improvements

- Keyboard/mouse inactivity detection as a second signal for "Idle" (bonus feature not yet
  wired in — `pynput` would be a natural fit).
- Swap Haar Cascade for MediaPipe Face Mesh for more robust detection and basic gaze/attention
  estimation (e.g. looking away from the screen vs. looking at it).
- Per-app/category breakdown in Analytics (which distracting site ate the most time).
- Package as a proper background/tray app instead of a foreground script.
- Multi-user support / login so shared machines can track separate histories.

---

## 8. Tech Stack

- Python 3
- OpenCV (`opencv-python`) — webcam capture + Haar Cascade face detection
- Streamlit — dashboard UI
- pandas — CSV history handling + analytics
- pygetwindow / osascript / xdotool — active window detection (platform-dependent)
